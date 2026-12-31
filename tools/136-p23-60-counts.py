#!/usr/bin/env python3
"""Read-only inventory of the 2sxc content type `Fallacy` in application 60 (P23-60, #136).

This program opens no database connection and reads no connection string.
All four commands work offline:

  sql      print, or write to --out-dir, six SELECT statements. An authorised
           operator runs them with a row-wise reader and saves one JSON object
           per output line (JSONL) in files named <query>.jsonl.
  keys     key statistics of the committed XML export, and where its GUIDs come
           from (kept from the 2021 import file, or derived from the CSV key,
           P24-204). No rowset needed.
  pk       check the join key the export writes on every block of every level-1
           entity (`Pk` for Fallacies 1408 and Virtues 223, `ScenarioGuid` for
           Scenarii 196) against the keys of the CSV: same distinct set, one
           value per entity on all its languages, no block missing it. The 29
           nodes of Scenarii that have no CSV row (the root, 7 categories, 21
           subcategories) must carry none. No rowset needed (#2581, P24-121 and
           P24-146).
  report   compare the rowsets with the export and print the counts the import
           plan depends on. With --lists, also write the entity lists.
  compare  tell whether two rowset directories hold the same rows.

Exit codes. report: 0 report printed, 1 inconsistent or unreadable input,
2 nothing measured (no entity of the type in the application). compare:
0 identical, 3 rows differ, 1 inconsistent input. pk: 0 every key check holds,
1 a check fails or the input is unreadable. sql and keys: 0, or 1
(2 only for an unknown argument, by the command line parser).

Names are compared as Unicode strings in Python. The SQL Server collation is
not reproduced: three keys are computed for the French name, and the report
says for each one what it approximates.
"""
import argparse
import collections
import csv
import hashlib
import json
import pathlib
import re
import sys
import unicodedata
import uuid
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
XML = ROOT / ('Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/'
              '2sxcContentExport_Argumentum_Fallacies_0.0.1.xml')
# The 2021 import file the exporter keeps the GUIDs of (two spaces in the name, as committed),
# and the CSV whose `path` column derives every other GUID (Dnn2sxcConfig.Fallacies).
FIXTURE = ROOT / ('Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/'
                  '2sxc Fallacy  Data 20210212131131.xml')
CSV = ROOT / 'Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv'
APP_ID = 60
TYPE_NAME = 'Fallacy'
# The element that carries the name of an entity, for the commands that read one export
# only (`keys`, `report`): the Fallacy export of application 60 writes `Name`.
# The three keyed taxonomies do not share it -- the Scenarii export writes `Title` -- so
# the `pk` command reads the name under the element its taxonomy carries (KEYED_TAXONOMIES),
# and the `names` statement of the `sql` command reads it under the element of the type it
# is aimed at. No other path reads a Scenario block: `read_export` refuses it (the type
# must be Fallacy), so `Name` is never read on a `Title` by mistake.
TITLE_ATTRIBUTE = 'Name'
KEY_LANGUAGE = 'fr-FR'
MASTER_LANGUAGE = 'en-US'
LANGS = ('ar-SA', 'en-US', 'es-ES', 'fa-IR', 'fr-FR', 'pt-BR', 'ru-RU', 'zh-CN')
IDENTITY_ELEMENTS = ('Guid', 'Language')

# SQL Server and the SQLite witness of the test share every join, filter and
# GROUP BY. Only these two scalar expressions differ.
DIALECTS = {
    'tsql': {'guid': 'CONVERT(nvarchar(64), e.EntityGuid)', 'value': 'CAST(v.Value AS nvarchar(max))'},
    'sqlite': {'guid': 'e.EntityGuid', 'value': 'v.Value'},
}

# Columns each rowset must carry (the aliases of the statement of the same name).
REQUIRED_COLUMNS = {
    'app': ('app_id', 'zone_id'),
    'dimensions': ('dimension_id', 'zone_id', 'external_key', 'active', 'parent_key'),
    'attributes': ('content_type_id', 'static_name', 'type_name', 'type_deleted_id', 'attribute_id',
                   'attribute_name', 'attribute_type', 'is_title', 'attribute_deleted_id'),
    'entities': ('entity_id', 'entity_guid', 'is_published'),
    'values': ('entity_id', 'attribute_name', 'dimension_id', 'dimension', 'value_count',
               'attribute_deleted_id'),
    'names': ('entity_id', 'dimension_id', 'dimension', 'name'),
}

# The only keyword a statement of this tool needs is SELECT. A match anywhere,
# comment or string literal included, is refused: strict is simpler to audit.
FORBIDDEN = re.compile(
    r'\b(insert|update|delete|merge|drop|alter|create|truncate|exec|execute|into|set|with|use|'
    r'backup|restore|grant|revoke|deny|shutdown|bulk|reconfigure|dbcc|openrowset|opendatasource)\b',
    re.IGNORECASE)

NULL_MARKER = '[]'
EMPTY_MARKER = '[""]'

# The SystemKey of the row the language rows of a zone hang under (2sxc
# EavConstants.CultureSystemKey, read at the revision the installed version was
# built from). A dimension row that hangs under it is a language of the zone.
CULTURE_ROOT_KEY = 'Culture'

VARIANTS = ('exact', 'casefold', 'loose')
VARIANT_MEANING = {
    'exact': 'Unicode NFC, characters as stored',
    'casefold': 'NFC then case folding: approximates a case-insensitive collation',
    'loose': 'casefold, apostrophes unified, whitespace collapsed: an upper bound, '
             'it can pair names that differ by punctuation',
}


class NothingMeasured(ValueError):
    """Exit code 2: the rowsets are coherent but hold nothing to measure."""


# ---------------------------------------------------------------- SQL

def sql_text(value):
    """A literal this tool embeds in its SQL: letters, digits, space, _ . - only."""
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_ .-]+', value):
        raise ValueError('not an acceptable name in SQL: %r' % (value,))
    return value


def title_element_of(type_name):
    """The element the type named writes the name of its entities under: the element of its
    taxonomy when a keyed taxonomy claims it (`Title` for the Scenario type, `Name` for the
    two others), `TITLE_ATTRIBUTE` for any other type. The `names` statement of the `sql`
    command filters on it: aimed at the Scenario type, it must not ask for a `Name` the type
    does not carry."""
    wanted = (type_name or '').strip().casefold()
    for config in KEYED_TAXONOMIES.values():
        if config['type'].casefold() == wanted:
            return config['title']
    return TITLE_ATTRIBUTE


def queries(dialect='tsql', app_id=APP_ID, type_name=TYPE_NAME, title=TITLE_ATTRIBUTE):
    """The six statements, in execution order (the cheapest and most diagnosing first)."""
    if dialect not in DIALECTS:
        raise ValueError('unknown dialect %r' % dialect)
    expr = DIALECTS[dialect]
    app = int(app_id)
    # A deleted content type can still carry the same name: the importer only
    # sees the live type, so the deleted ones stay out of the scope.
    # 2sxc does not always put the human name in StaticName: a content type created
    # through the administration of the installed version carries a GUID in StaticName
    # and its name in Name. The type is therefore looked for by either column.
    type_filter = ("ct.AppId = %d AND (ct.StaticName = '%s' OR ct.Name = '%s') "
                   "AND ct.TransDeletedId IS NULL" % (app, sql_text(type_name), sql_text(type_name)))
    from_entity = ("FROM TsDynDataEntity e\n"
                   "JOIN TsDynDataContentType ct ON ct.ContentTypeId = e.ContentTypeId\n")
    names_joins = ("JOIN TsDynDataValue v ON v.EntityId = e.EntityId\n"
                   "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId\n"
                   "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId\n"
                   "LEFT JOIN TsDynDataDimension d ON d.DimensionId = vd.DimensionId\n")
    return collections.OrderedDict([
        ('app', "SELECT AppId AS app_id, ZoneId AS zone_id\n"
                "FROM TsDynDataApp WHERE AppId = %d" % app),
        ('dimensions', "SELECT d.DimensionId AS dimension_id, d.ZoneId AS zone_id, d.ExternalKey AS external_key,\n"
                       "       d.Active AS active, p.SystemKey AS parent_key\n"
                       "FROM TsDynDataDimension d\n"
                       "LEFT JOIN TsDynDataDimension p ON p.DimensionId = d.Parent"),
        ('attributes', "SELECT ct.ContentTypeId AS content_type_id, ct.StaticName AS static_name, ct.Name AS type_name,\n"
                       "       ct.TransDeletedId AS type_deleted_id, a.AttributeId AS attribute_id,\n"
                       "       a.StaticName AS attribute_name, a.Type AS attribute_type, a.IsTitle AS is_title,\n"
                       "       a.TransDeletedId AS attribute_deleted_id\n"
                       "FROM TsDynDataContentType ct\n"
                       "LEFT JOIN TsDynDataAttribute a ON a.ContentTypeId = ct.ContentTypeId\n"
                       "WHERE ct.AppId = %d" % app),
        ('entities', "SELECT e.EntityId AS entity_id, %s AS entity_guid, e.IsPublished AS is_published\n%s"
                     "WHERE %s AND e.TransDeletedId IS NULL" % (expr['guid'], from_entity, type_filter)),
        ('values', "SELECT e.EntityId AS entity_id, a.StaticName AS attribute_name, vd.DimensionId AS dimension_id,\n"
                   "       d.ExternalKey AS dimension, COUNT(*) AS value_count,\n"
                   "       a.TransDeletedId AS attribute_deleted_id\n"
                   "FROM TsDynDataEntity e\n"
                   "JOIN TsDynDataContentType ct ON ct.ContentTypeId = e.ContentTypeId\n%s"
                   "WHERE %s AND e.TransDeletedId IS NULL\n"
                   "GROUP BY e.EntityId, a.StaticName, vd.DimensionId, d.ExternalKey, a.TransDeletedId"
                   % (names_joins, type_filter)),
        ('names', "SELECT e.EntityId AS entity_id, vd.DimensionId AS dimension_id, d.ExternalKey AS dimension,\n"
                  "       %s AS name\n%s"
                  "WHERE %s AND e.TransDeletedId IS NULL AND a.StaticName = '%s'"
                  % (expr['value'], from_entity + names_joins, type_filter, sql_text(title))),
    ])


def assert_select(sql):
    """Refuse anything but one plain SELECT: the only statement this tool emits."""
    text = sql.strip()
    if not re.match(r'select\s', text, re.IGNORECASE):
        raise ValueError('a statement must start with SELECT')
    if ';' in text or '--' in text or '/*' in text:
        raise ValueError('one statement, without separator or comment')
    hit = FORBIDDEN.search(text)
    if hit:
        raise ValueError('keyword refused in an emitted statement: %s' % hit.group(0))
    return text


# ---------------------------------------------------------------- rows and values

def read_rows(path):
    """JSONL (one object per line) or one JSON array. UTF-8, BOM tolerated."""
    with open(path, encoding='utf-8-sig') as handle:
        text = handle.read().strip()
    if not text:
        return []
    if text[0] == '[':
        rows = json.loads(text)
    else:
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError('%s: expected JSON objects' % path)
    return rows


def check_columns(name, rows):
    for index, row in enumerate(rows):
        missing = [column for column in REQUIRED_COLUMNS[name] if column not in row]
        if missing:
            raise ValueError('%s, row %d: missing column(s) %s'
                             % (name, index + 1, ', '.join(missing)))


def as_int(value, what):
    if value is None or isinstance(value, bool):
        raise ValueError('%s: expected an integer, got %r' % (what, value))
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError('%s: expected an integer, got %r' % (what, value))


def as_bool(value, what):
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str) and value.strip().lower() in ('true', 'false', '1', '0'):
        return value.strip().lower() in ('true', '1')
    raise ValueError('%s: expected true or false, got %r' % (what, value))


def norm_guid(value, what):
    try:
        return str(uuid.UUID(str(value).strip()))
    except (TypeError, ValueError):
        raise ValueError('%s: not a GUID: %r' % (what, value))


def clean_text(value):
    """NFC, edges stripped; None reads as the empty string."""
    return unicodedata.normalize('NFC', '' if value is None else str(value)).strip()


def loose_key(value):
    """The `loose` name key: casefold, typographic apostrophes to ', whitespace collapsed."""
    text = clean_text(value).casefold()
    for char in ('’', '‘', 'ʼ'):
        text = text.replace(char, "'")
    return ' '.join(text.replace(' ', ' ').split())


def name_key(value, variant):
    if variant == 'exact':
        return clean_text(value)
    if variant == 'casefold':
        return clean_text(value).casefold()
    if variant == 'loose':
        return loose_key(value)
    raise ValueError('unknown key variant %r' % variant)


def key_stats(counter):
    """counter: key -> number of entities carrying it."""
    return collections.OrderedDict([
        ('keys', len(counter)),
        ('colliding_keys', sum(1 for n in counter.values() if n > 1)),
        ('entities_in_excess', sum(n - 1 for n in counter.values() if n > 1)),
    ])


# ---------------------------------------------------------------- export

def block_of(node, language, guid):
    """{element: text} of one block. Strict: an element met twice raises ValueError. A block
    written `<Pk>999</Pk><Pk>0</Pk>` must not be read through its last element -- the C# side
    reads the first one (XElement.Element)."""
    block = {}
    for child in node:
        if child.tag in block:
            raise ValueError('two <%s> elements in the %s block of %s' % (child.tag, language, guid))
        block[child.tag] = child.text
    return block


def read_blocks(path, type_name=TYPE_NAME):
    """guid -> language -> {element: text}. Strict: any surprise raises ValueError."""
    root = ET.parse(path).getroot()
    if root.tag != 'SexyContentData':
        raise ValueError('XML root is %r, expected SexyContentData' % root.tag)
    items = collections.defaultdict(dict)
    for node in root:
        if node.tag != 'Entity' or node.get('Type') != type_name:
            raise ValueError('unexpected element under the root: %s' % node.tag)
        language = node.findtext('Language')
        if language not in LANGS:
            raise ValueError('unexpected language %r' % language)
        try:
            guid = str(uuid.UUID(node.findtext('Guid', '')))
        except ValueError:
            raise ValueError('a block of language %s carries no valid Guid' % language)
        if language in items[guid]:
            raise ValueError('two blocks for %s in %s' % (guid, language))
        items[guid][language] = block_of(node, language, guid)
    if not items or any(sorted(blocks) != sorted(LANGS) for blocks in items.values()):
        raise ValueError('empty export, or an entity without all %d languages' % len(LANGS))
    return dict(items)


def read_export(path):
    """The Fallacy export: guid -> language -> {element: text}."""
    return read_blocks(path, TYPE_NAME)


def fr_names(items):
    """guid -> French name ('' when absent)."""
    return {guid: (blocks[KEY_LANGUAGE].get(TITLE_ATTRIBUTE) or '') for guid, blocks in items.items()}


def deterministic_guid(type_name, suffix):
    """The GUID the exporter derives: MD5 of 'Dnn2sxc|<type>|<suffix>', read in the byte order
    of a .NET Guid (Dnn2sxcTaxonomyExporter.DeterministicGuid). `suffix` is the local path of a
    node without a CSV row, or 'key|<key>' for a row whose key is not itself a GUID (P24-204)."""
    digest = hashlib.md5(('Dnn2sxc|%s|%s' % (type_name, suffix)).encode('utf-8')).digest()
    return str(uuid.UUID(bytes_le=digest))


def guid_from_key(type_name, key):
    """The GUID the exporter gives the row of `key` (P24-204, Dnn2sxcTaxonomyExporter.EntityGuid):
    a key that is itself a GUID (a hyphen and it parses) is taken as is, any other key is derived
    from the key itself. Returns (guid, 'literal' | 'derived')."""
    if '-' in key:
        try:
            return str(uuid.UUID(key)), 'literal'
        except ValueError:
            pass
    return deterministic_guid(type_name, 'key|' + key), 'derived'


def guid_origin(items, fixture_path=None, csv_path=None):
    """Where the GUIDs of the export come from (P24-204). The exporter keeps the GUID of an
    entity it finds in the 2021 import file, takes a CSV key that is itself a GUID as is, and
    derives every other GUID from the CSV key of its row -- MD5 of 'Dnn2sxc|<type>|key|<key>'.
    No row of the Fallacy CSV is without a key, so no GUID of this export falls back to the
    path. A derived GUID never met a 2sxc database before a first import of this file: only a
    kept GUID can be the GUID of an entity that predates the export."""
    fixture_path = pathlib.Path(fixture_path or FIXTURE)
    csv_path = pathlib.Path(csv_path or CSV)
    for path in (fixture_path, csv_path):
        if not path.is_file():
            raise ValueError('file not found: %s' % path)
    kept, blocks = set(), 0
    for node in ET.parse(fixture_path).getroot():
        if node.tag == 'Entity' and node.get('Type') == TYPE_NAME:
            blocks += 1
            kept.add(str(uuid.UUID(node.findtext('Guid', ''))))
    keys = {key for key in csv_keys(csv_path, KEYED_TAXONOMIES['fallacies']['column']) if key}
    made = [guid_from_key(TYPE_NAME, key) for key in keys]
    derived = {guid for guid, kind in made if kind == 'derived'}
    literal = {guid for guid, kind in made if kind == 'literal'}
    guids = set(items)
    return collections.OrderedDict([
        ('fixture_blocks', blocks),
        ('fixture_guids', len(kept)),
        ('guids_kept_from_the_fixture', sorted(kept & guids)),
        ('csv_keys', len(keys)),
        ('guids_derived_from_the_key', len(derived & guids)),
        ('guids_taken_from_the_key_as_is', len(literal & guids)),
        ('guids_of_neither_origin', sorted(guids - kept - derived - literal)),
    ])


# The three taxonomies whose export writes a join key (#2581, P24-121 and P24-146): the element
# that carries it, the key column of their CSV and the entity count the export must hold. The CSV
# of Scenarii holds the leaves only: the exporter builds the nodes above them (`nodes_without_a_row`),
# and they carry no key. Rules carries no key at all.
# `title` is the element that carries the name of an entity of that taxonomy, read by the join
# check (key_join_report): `Title` for Scenarii, `Name` for the two others (measured on the
# committed exports: 1 568 Scenario blocks under `Title`, none under `Name`). Read once for all
# under `Name`, the join check of Scenarii found no name and skipped every entity.
KEYED_TAXONOMIES = collections.OrderedDict([
    ('fallacies', {
        'xml': XML,
        'csv': CSV,
        'type': 'Fallacy',
        'element': 'Pk',
        'column': 'PK',
        'entities': 1408,
        'title': 'Name',
    }),
    ('virtues', {
        'xml': ROOT / ('Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/'
                       '2sxcContentExport_Argumentum_Virtues_0.0.1.xml'),
        'csv': ROOT / 'Cards/Fallacies/Argumentum Virtues - Taxonomy.csv',
        'type': 'Virtue',
        'element': 'Pk',
        'column': 'pk',
        'entities': 223,
        'title': 'Name',
    }),
    ('scenarii', {
        'xml': ROOT / ('Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/'
                       '2sxcContentExport_Argumentum_Scenarii_0.0.1.xml'),
        'csv': ROOT / 'Cards/Scenarii/Argumentum Scenarii - Cards.csv',
        'type': 'Scenario',
        'element': 'ScenarioGuid',
        'column': 'guid',
        'entities': 196,
        'title': 'Title',
        'nodes_without_a_row': True,
    }),
])


def csv_table(path, column):
    """The CSV read for the join: the keys of `column` (stripped strings, file order; an empty
    one stays in the list so the caller can report it) and, in the same order, the rows."""
    path = pathlib.Path(path)
    if not path.is_file():
        raise ValueError('file not found: %s' % path)
    with open(path, encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or column not in reader.fieldnames:
            raise ValueError('column %r not found in %s' % (column, path))
        rows = list(reader)
    return [(row.get(column) or '').strip() for row in rows], rows


def csv_keys(path, column):
    """The keys of the CSV, read from `column`: stripped strings, file order. An empty one
    stays in the list so the caller can report it."""
    return csv_table(path, column)[0]


def nodes_without_a_row(rows, type_name):
    """The GUIDs of the nodes the exporter builds without a CSV row: every ancestor of a `path`
    that is not a row itself, and the root `0`. They have no row, so no key to join on."""
    paths = {(row.get('path') or '').strip() for row in rows} - {''}
    if not paths:
        raise ValueError('no path in the CSV: the nodes without a row cannot be told')
    nodes = {'0'}
    for path in paths:
        parts = path.split('.')
        nodes.update('.'.join(parts[:depth]) for depth in range(1, len(parts)))
    return {deterministic_guid(type_name, path) for path in nodes - paths}


def readable_name(block, title):
    """The name a block carries under `title`, '' when it carries none: the element absent,
    empty, or one of the markers of a missing value. Such a text is not a name a cell of
    the CSV can be confronted with."""
    if not block or title not in block:
        return ''
    value = block[title]
    if value is None or value in (NULL_MARKER, EMPTY_MARKER):
        return ''
    return clean_text(value)


def key_join_report(items, per_entity, keys, rows, title=TITLE_ATTRIBUTE):
    """The join of each entity on its key: (crossed, nowhere, unreadable, confronted), the
    three first ones lists of {guid, key, names}, the last one a count. All are empty when
    `rows` is None: the join is then not checked.

    An equal set of keys says nothing about the join -- two entities whose keys are swapped
    keep the set. The name of an entity in the key language and in the master language must be
    cells of the CSV row of its key. The name is read under `title`, the element the taxonomy
    writes (`Title` for Scenarii, `Name` for the two others): read under the wrong element, no
    name is found at all, every entity is skipped and the join passes without having been
    checked. Names met in the row of ANOTHER key mean a crossed join. Names met in no row are
    only counted, never a failure: the CSV moves more often than the export is regenerated, and
    that lag is not a defect of a key. An entity whose name is not readable at all is counted
    and is a failure: the join cannot be checked on it. Nodes whose name is also a cell of
    another row (a family, in the row of each of its members) cannot be told from that row by
    their names: a wrong key that lands on such a row stays unseen here."""
    crossed, nowhere, unreadable = [], [], []
    if rows is None:
        return crossed, nowhere, unreadable, 0
    if len(rows) != len(keys):
        raise ValueError('the join needs one row per key: %d rows, %d keys' % (len(rows), len(keys)))
    cells_by_key = {}
    for key, row in zip(keys, rows):
        cells_by_key.setdefault(key, []).append(
            {clean_text(cell) for cell in row.values() if isinstance(cell, str)})
    confronted = 0
    for guid, values in per_entity.items():
        if len(values) != 1:
            continue                            # absent, empty or divided: counted by the caller
        key = next(iter(values))
        names = {readable_name(items[guid][language], title)
                 for language in (KEY_LANGUAGE, MASTER_LANGUAGE) if language in items[guid]} - {''}
        if not names:
            # No name to confront the row with: the join cannot be checked on this entity.
            unreadable.append({'guid': str(guid), 'key': key, 'title_element': title})
            continue
        confronted += 1
        if any(names <= cells for cells in cells_by_key.get(key, [])):
            continue
        found = {'guid': str(guid), 'key': key, 'names': sorted(names)}
        if any(names <= cells for other, lists in cells_by_key.items() if other != key
               for cells in lists):
            crossed.append(found)
        else:
            nowhere.append(found)
    return crossed, nowhere, unreadable, confronted


def pk_report(items, keys, expected_entities, rows=None, element='Pk', without_a_row=frozenset(),
              title=TITLE_ATTRIBUTE):
    """Does every block carry one and the same non-empty key (`element`), and is the set of keys
    exactly the set of keys the CSV holds? `items` comes from read_blocks on the taxonomy's type.

    `without_a_row` holds the GUIDs of `nodes_without_a_row`: these entities must be in the
    export and carry no key on any block. Every other entity must carry one: an entity that lost
    its key is never taken for one of them.

    With `rows` -- the CSV rows `csv_table` read, in the order of `keys` -- the join itself is
    checked too (key_join_report): a crossed join fails the report, and so does an entity whose
    name cannot be read under `title`, the element that carries the names of this taxonomy. A
    key written with a space around it fails as well: the exporter writes the CSV value raw, so
    a reader that strips it would read a key the CSV does not hold."""
    blocks = sum(len(languages) for languages in items.values())
    missing = empty = null_marker = empty_marker = edge_whitespace = unexpected = 0
    absent_nodes = sorted(set(without_a_row) - set(items))
    per_entity = {}
    for guid, languages in items.items():
        if guid in without_a_row:
            unexpected += sum(1 for block in languages.values() if element in block)
            continue
        values = set()
        for block in languages.values():
            if element not in block:
                missing += 1
            elif block[element] is None or not block[element].strip():
                empty += 1
            elif block[element] == NULL_MARKER:
                null_marker += 1
            elif block[element] == EMPTY_MARKER:
                empty_marker += 1
            else:
                edge_whitespace += block[element] != block[element].strip()
                values.add(block[element].strip())
        per_entity[guid] = values
    crossed, nowhere, unreadable, confronted = key_join_report(items, per_entity, keys, rows, title)
    conflicting = sum(1 for values in per_entity.values() if len(values) > 1)
    export_keys = collections.Counter(key for values in per_entity.values() for key in values)
    csv_counter = collections.Counter(key for key in keys if key)
    csv_empty = sum(1 for key in keys if not key)
    only_export = sorted(set(export_keys) - set(csv_counter))
    only_csv = sorted(set(csv_counter) - set(export_keys))
    duplicates = sum(n - 1 for n in csv_counter.values() if n > 1)
    count_matches = (len(items) == expected_entities
                     and len(per_entity) == len(keys) == len(export_keys))
    ok = (not (missing or empty or null_marker or empty_marker or edge_whitespace or conflicting
               or unexpected or absent_nodes or csv_empty or duplicates or only_export or only_csv
               or crossed or unreadable) and count_matches)
    return collections.OrderedDict([
        ('key_element', element),
        ('title_element', title),
        ('blocks', blocks),
        ('entities', len(items)),
        ('expected_entities', expected_entities),
        ('nodes_without_a_csv_row', len(without_a_row)),
        ('nodes_without_a_csv_row_absent_from_export', absent_nodes),
        ('blocks_of_these_nodes_carrying_a_key', unexpected),
        ('blocks_without_the_key', missing),
        ('blocks_with_an_empty_key', empty),
        ('blocks_with_the_null_marker', null_marker),
        ('blocks_with_the_empty_marker', empty_marker),
        ('blocks_whose_key_has_edge_whitespace', edge_whitespace),
        ('entities_whose_key_differs_across_languages', conflicting),
        ('distinct_keys_in_export', len(export_keys)),
        ('keys_in_csv', len([key for key in keys if key])),
        ('distinct_keys_in_csv', len(csv_counter)),
        ('empty_keys_in_csv', csv_empty),
        ('duplicate_keys_in_csv', duplicates),
        ('keys_only_in_export', only_export),
        ('keys_only_in_csv', only_csv),
        ('join_checked', rows is not None),
        ('names_languages_checked', [KEY_LANGUAGE, MASTER_LANGUAGE]),
        ('entities_whose_join_is_checked', confronted),        # one key and a readable name
        ('entities_whose_names_are_unreadable', len(unreadable)),
        ('first_entities_whose_names_are_unreadable', unreadable[:5]),
        ('entities_whose_names_are_in_the_row_of_another_key', len(crossed)),
        ('first_entities_of_a_crossed_join', crossed[:5]),
        ('entities_whose_names_are_in_no_csv_row', len(nowhere)),    # counted, never a failure
        ('entities_match_expected_count', len(items) == expected_entities),
        ('ok', ok),
    ])


def export_report(items):
    """Key statistics of the export alone: the reproducible numbers of the plan."""
    elements = sorted({tag for blocks in items.values() for block in blocks.values() for tag in block})
    kinds = collections.OrderedDict((tag, collections.Counter()) for tag in elements)
    for blocks in items.values():
        for block in blocks.values():
            for tag in elements:
                if tag not in block:
                    kinds[tag]['element_absent'] += 1
                elif block[tag] in (None, ''):
                    kinds[tag]['element_empty'] += 1
                elif block[tag] == NULL_MARKER:
                    kinds[tag]['null_marker'] += 1
                elif block[tag] == EMPTY_MARKER:
                    kinds[tag]['empty_marker'] += 1
                else:
                    kinds[tag]['value'] += 1
    attributes = [tag for tag in elements if tag not in IDENTITY_ELEMENTS]

    parents = {guid: {(block.get('Parent') or '').strip().lower() for block in blocks.values()}
               for guid, blocks in items.items()}
    with_parent = {guid: sorted(p for p in values if p) for guid, values in parents.items()}
    with_parent = {guid: values for guid, values in with_parent.items() if values}

    def parent_key(guid, variant, language):
        return (tuple(with_parent.get(guid, ())), name_key(items[guid][language].get(TITLE_ATTRIBUTE), variant))

    names = fr_names(items)
    out = collections.OrderedDict([
        ('blocks', sum(len(blocks) for blocks in items.values())),
        ('entities', len(items)),
        ('languages', sorted({language for blocks in items.values() for language in blocks})),
        ('elements', kinds),
        ('elements_absent_from_export', sorted(tag for tag in ('Link', 'Order', 'pk', 'path')
                                               if tag not in elements)),
        ('parent', collections.OrderedDict([
            ('entities_with_a_parent', len(with_parent)),
            ('roots', sorted(guid for guid in items if guid not in with_parent)),
            ('entities_whose_parent_differs_across_languages',
             sum(1 for values in parents.values() if len(values - {''}) > 1)),
            ('references_to_a_guid_absent_from_the_export',
             sum(1 for values in with_parent.values() for parent in values if parent not in items)),
        ])),
        ('name_fr_quality', collections.OrderedDict([
            ('entities_without_a_name', sum(1 for name in names.values() if not name.strip())),
            ('names_not_nfc', sum(1 for name in names.values() if name and name != unicodedata.normalize('NFC', name))),
            ('names_with_edge_whitespace', sum(1 for name in names.values() if name != name.strip())),
            ('names_with_a_tab_or_a_newline', sum(1 for name in names.values() if re.search(r'[\t\r\n]', name))),
        ])),
    ])
    keys = collections.OrderedDict([('guid', key_stats(collections.Counter(items.keys())))])
    for variant in VARIANTS:
        keys[variant] = collections.OrderedDict([
            ('meaning', VARIANT_MEANING[variant]),
            ('name_fr', key_stats(collections.Counter(name_key(name, variant) for name in names.values()))),
            ('parent_and_name_fr', key_stats(collections.Counter(
                parent_key(guid, variant, KEY_LANGUAGE) for guid in items))),
            ('parent_and_name_en', key_stats(collections.Counter(
                parent_key(guid, variant, MASTER_LANGUAGE) for guid in items))),
            ('name_fr_and_name_en', key_stats(collections.Counter(
                (name_key(names[guid], variant), name_key(items[guid][MASTER_LANGUAGE].get(TITLE_ATTRIBUTE), variant))
                for guid in items))),
        ])
    out['keys'] = keys
    out['attributes_in_blocks'] = attributes
    out['guid_origin'] = guid_origin(items)
    return out


# ---------------------------------------------------------------- report

def unpublished_among(by_guid, guids):
    """Unpublished entities carried by these GUIDs.

    What was read in the 2sxc source of the installed revision (ImportListXml.AppendEntity,
    EntityAssembler.Create, EntitySaver.CreateMergedForSaving), and never exercised here: the
    importer builds every imported entity published and the merge takes that flag, so the
    publication state of a stored entity is not what decides. What the save does with a draft
    that has a published twin was not read."""
    return sum(1 for guid in guids for _entity_id, published in by_guid[guid] if not published)


def type_matches(entry, type_name):
    """Does this content type carry the wanted name?

    2sxc does not always put the human name in StaticName: a content type created
    through the administration of the installed version carries a GUID in StaticName
    and its name in Name (measured on the served installation, #136). Both columns
    are therefore read, and the report says which one carried the name."""
    wanted = type_name.casefold()
    return entry['static_name'].casefold() == wanted or entry['type_name'].casefold() == wanted


def build_report(items, rows, app_id=APP_ID, type_name=TYPE_NAME, title=TITLE_ATTRIBUTE):
    """The counts the import plan depends on. Raises NothingMeasured (exit 2) when the
    type has no entity in the application, ValueError (exit 1) on inconsistent rowsets."""
    for name in REQUIRED_COLUMNS:
        if name not in rows:
            raise ValueError('missing rowset %s' % name)
        check_columns(name, rows[name])
    warnings = []
    out = collections.OrderedDict()
    lists = collections.OrderedDict()

    # ---- scope: the application and its zone
    app_rows = rows['app']
    if not app_rows:
        raise NothingMeasured('application %d: no row in TsDynDataApp' % app_id)
    if len(app_rows) != 1:
        raise ValueError('application %d: %d rows in TsDynDataApp, expected exactly one'
                         % (app_id, len(app_rows)))
    if as_int(app_rows[0]['app_id'], 'app.app_id') != app_id:
        raise ValueError('the app rowset is not that of application %d' % app_id)
    zone_id = as_int(app_rows[0]['zone_id'], 'app.zone_id')

    # ---- languages of the zone, against the languages of the export
    if not rows['dimensions']:
        raise ValueError('the dimensions rowset is empty: not a measurement')
    # 2sxc names the languages of a zone its dimension rows whose parent carries the
    # SystemKey 'Culture' (EfcZoneLoaderService.LoadZones: d.ParentNavigation?.Key ==
    # EavConstants.CultureSystemKey). The root itself carries no ExternalKey: it is
    # no anomaly and no language. The comparison is exact, as it is in C#.
    active, inactive = collections.OrderedDict(), collections.OrderedDict()
    without_key = 0
    other_rows = 0
    for row in rows['dimensions']:
        if as_int(row['zone_id'], 'dimensions.zone_id') != zone_id:
            continue
        if row['parent_key'] != CULTURE_ROOT_KEY:
            other_rows += 1
            continue
        display = clean_text(row['external_key'])
        if not display:
            without_key += 1
            continue
        target = active if as_bool(row['active'], 'dimensions.active') else inactive
        target.setdefault(display.casefold(), display)
    export_languages = {language.casefold(): language for language in LANGS}
    not_active = sorted(language for key, language in export_languages.items() if key not in active)
    not_in_export = sorted(display for key, display in active.items() if key not in export_languages)
    refused = []
    if not_active:
        refused.append('export languages not active in the zone (the importer raises InvalidLanguage '
                       'on each of their blocks, and an error log means nothing is written): %s'
                       % ', '.join(not_active))
    if not_in_export:
        refused.append('zone languages missing from the export (the importer raises '
                       'MissingElementLanguage, and an error log means nothing is written): %s'
                       % ', '.join(not_in_export))
    out['languages'] = collections.OrderedDict([
        ('active_in_zone', sorted(active.values())),
        ('inactive_in_zone', sorted(inactive.values())),
        ('other_dimension_rows_in_zone', other_rows),
        ('export_languages_not_active', not_active),
        ('active_languages_not_in_export', not_in_export),
        ('import_would_be_refused_because', refused),
        ('basis', 'read in the 2sxc source of the content import (ContentImportApi, ImportListXml); '
                  'not tested on this installation'),
    ])

    # ---- the content type and its attributes
    types = collections.OrderedDict()
    for row in rows['attributes']:
        type_id = as_int(row['content_type_id'], 'attributes.content_type_id')
        entry = types.setdefault(type_id, {
            'static_name': str(row['static_name']), 'type_name': str(row['type_name']),
            'deleted': row['type_deleted_id'] is not None, 'rows': []})
        entry['rows'].append(row)
    wanted = [type_id for type_id, entry in types.items() if type_matches(entry, type_name)]
    alive = [type_id for type_id in wanted if not types[type_id]['deleted']]
    present = sorted('%s (StaticName) / %s%s' % (entry['static_name'], entry['type_name'],
                                                 ', deleted' if entry['deleted'] else '')
                     for entry in types.values())
    if len(alive) != 1:
        if not alive:
            raise NothingMeasured("content type '%s' is not in application %d by StaticName or Name. "
                                  "Types present: %s"
                                  % (type_name, app_id, '; '.join(present) or 'none'))
        raise ValueError('%d content types named %s are alive in application %d: %s'
                         % (len(alive), type_name, app_id, alive))
    if len(wanted) != 1:
        warnings.append('a deleted content type also carries the name %s' % type_name)
    entry = types[alive[0]]
    matched_by = ('StaticName' if entry['static_name'].casefold() == type_name.casefold() else 'Name')
    attributes = collections.OrderedDict()
    deleted_attributes = set()
    for row in entry['rows']:
        if row['attribute_id'] is None:
            continue
        name = str(row['attribute_name'])
        if row['attribute_deleted_id'] is not None:
            deleted_attributes.add(name)
            continue
        if name in attributes:
            raise ValueError('two alive attributes named %s on content type %d' % (name, alive[0]))
        attributes[name] = (str(row['attribute_type']), as_bool(row['is_title'], 'attributes.is_title'))
    export_elements = {tag for blocks in items.values() for block in blocks.values() for tag in block}
    export_elements -= set(IDENTITY_ELEMENTS)
    titles = sorted(name for name, (_type, is_title) in attributes.items() if is_title)
    if titles != [title]:
        warnings.append('the title attribute(s) of the type are %s; the name key uses %s'
                        % (', '.join(titles) or 'none', title))
    out['content_type'] = collections.OrderedDict([
        ('id', alive[0]), ('static_name', entry['static_name']), ('type_name', entry['type_name']),
        ('matched_by', matched_by),
        ('attributes', [collections.OrderedDict([('name', name), ('type', attributes[name][0]),
                                                 ('is_title', attributes[name][1])])
                        for name in sorted(attributes)]),
        ('deleted_attributes', sorted(deleted_attributes)),
        ('type_attributes_absent_from_export', sorted(set(attributes) - export_elements)),
        ('export_elements_absent_from_type', sorted(export_elements - set(attributes))),
    ])

    # ---- entities
    ids = collections.OrderedDict()
    for row in rows['entities']:
        entity_id = as_int(row['entity_id'], 'entities.entity_id')
        if entity_id in ids:
            raise ValueError('entity id %d is on two lines of the entities rowset' % entity_id)
        ids[entity_id] = (norm_guid(row['entity_guid'], 'entities.entity_guid'),
                          as_bool(row['is_published'], 'entities.is_published'))
    if not ids:
        raise NothingMeasured('no entity of type %s in application %d: verify the scope before reading '
                              'any count here' % (type_name, app_id))
    by_guid = collections.OrderedDict()
    for entity_id, (guid, published) in ids.items():
        by_guid.setdefault(guid, []).append((entity_id, published))
    carrier, ambiguous = {}, []
    for guid, members in by_guid.items():
        published = [entity_id for entity_id, is_published in members if is_published]
        if len(members) == 1:
            carrier[guid] = members[0][0]
        elif len(published) == 1:
            carrier[guid] = published[0]
        else:
            ambiguous.append(guid)
    if ambiguous:
        warnings.append('%d GUID(s) are carried by several entities with no single published one; '
                        'they are left out of the name key' % len(ambiguous))
    out['entities'] = collections.OrderedDict([
        ('count', len(ids)),
        ('published', sum(1 for _guid, published in ids.values() if published)),
        ('unpublished', sum(1 for _guid, published in ids.values() if not published)),
        ('distinct_guids', len(by_guid)),
        ('guids_on_several_entities', sum(1 for members in by_guid.values() if len(members) > 1)),
        ('guids_without_one_published_entity', len(ambiguous)),
    ])

    # ---- GUID key: the only one the importer joins on
    export_guids = set(items)
    common = sorted(set(by_guid) & export_guids)
    old_only = sorted(set(by_guid) - export_guids)
    out['guid_key'] = collections.OrderedDict([
        ('export_guids', len(export_guids)),
        ('common', len(common)),
        ('entities_to_update', sum(len(by_guid[guid]) for guid in common)),
        ('entities_to_create', len(export_guids) - len(common)),
        ('unpublished_entities_with_a_guid_in_the_export', unpublished_among(by_guid, common)),
        ('db_guids_not_in_export', len(old_only)),
        ('db_entities_that_clear_all_would_delete', sum(len(by_guid[guid]) for guid in old_only)),
        ('basis', 'read in the 2sxc source of the content import (XmlImportPreparations, '
                  'ImportService, EntitySaver); the dry run of the importer is the authority. '
                  'The preview of the importer counts GUIDs to delete, this report counts '
                  'entities: the difference is the GUIDs carried by more than one entity'),
    ])
    names = fr_names(items)
    cell = lambda text: str(text).replace('\t', ' ').replace('\r', ' ').replace('\n', ' ')
    lists['01-to-update-by-guid.txt'] = ['# entity_id<TAB>entity_guid<TAB>name_fr'] + [
        '%d\t%s\t%s' % (entity_id, guid, cell(names[guid])) for guid in common for entity_id, _p in by_guid[guid]]
    lists['02-to-create.txt'] = ['# entity_guid<TAB>name_fr'] + [
        '%s\t%s' % (guid, cell(names[guid])) for guid in sorted(export_guids - set(by_guid))]

    # ---- values per attribute and dimension
    if not rows['values']:
        raise ValueError('the values rowset is empty while %d entities exist: not a measurement' % len(ids))
    table = collections.OrderedDict()
    for row in rows['values']:
        entity_id = as_int(row['entity_id'], 'values.entity_id')
        if entity_id not in ids:
            raise ValueError('values: entity %d is not in the entities rowset (rowsets not taken '
                             'from the same state?)' % entity_id)
        count = as_int(row['value_count'], 'values.value_count')
        if count <= 0:
            raise ValueError('values: a count of %r is not a number of values' % row['value_count'])
        dimension_id = None if row['dimension_id'] is None else as_int(row['dimension_id'], 'values.dimension_id')
        dimension = clean_text(row['dimension'])
        kind = 'none' if dimension_id is None else ('dangling' if not dimension else 'language')
        key = (str(row['attribute_name']), kind, dimension, dimension_id, row['attribute_deleted_id'] is not None)
        cell_values = table.setdefault(key, [set(), 0])
        cell_values[0].add(entity_id)
        cell_values[1] += count
    out['attribute_dimensions'] = [collections.OrderedDict([
        ('attribute', key[0]), ('kind', key[1]),
        ('dimension', key[2] or None), ('dimension_id', key[3]),
        ('attribute_deleted', key[4]), ('entities', len(cell_values[0])), ('values', cell_values[1])])
        for key, cell_values in sorted(table.items(), key=lambda pair: (pair[0][0], pair[0][1], pair[0][2]))]
    with_values = {entity_id for cell_values in table.values() for entity_id in cell_values[0]}
    out['value_summary'] = collections.OrderedDict([
        ('entities_without_any_value', len(set(ids) - with_values)),
        ('values_on_a_deleted_attribute', sum(cell_values[1] for key, cell_values in table.items() if key[4])),
        ('values_on_a_dangling_dimension', sum(cell_values[1] for key, cell_values in table.items() if key[1] == 'dangling')),
    ])
    if out['value_summary']['values_on_a_dangling_dimension']:
        warnings.append('%d value(s) hang on a dimension row that has no dimension'
                        % out['value_summary']['values_on_a_dangling_dimension'])
    if without_key:
        warnings.append('%d language row(s) of the zone carry no ExternalKey: they name no language'
                        % without_key)

    # ---- French name key
    if title not in attributes:
        out['name_key'] = collections.OrderedDict([('measurable', False),
                                                   ('reason', 'the type has no alive attribute %s' % title)])
        warnings.append('the name key cannot be measured: no attribute %s on the type' % title)
    else:
        if attributes[title][0] != 'String':
            warnings.append('the attribute %s is %s, not String: names are read as stored text'
                            % (title, attributes[title][0]))
        unqualified = collections.defaultdict(list)
        by_dimension = collections.Counter()
        dangling = 0
        for row in rows['names']:
            entity_id = as_int(row['entity_id'], 'names.entity_id')
            if entity_id not in ids:
                raise ValueError('names: entity %d is not in the entities rowset (rowsets not taken '
                                 'from the same state?)' % entity_id)
            dimension = clean_text(row['dimension'])
            if row['dimension_id'] is None:
                unqualified[entity_id].append('' if row['name'] is None else str(row['name']))
            elif not dimension:
                dangling += 1
            else:
                by_dimension[dimension] += 1
        key_carriers, without, several = {}, [], []
        for guid, entity_id in carrier.items():
            values = unqualified.get(entity_id, [])
            if len(values) == 0:
                without.append(entity_id)
            elif len(values) > 1:
                several.append(entity_id)
            else:
                key_carriers[entity_id] = (guid, values[0])
        out['name_key'] = collections.OrderedDict([
            ('measurable', True),
            ('attribute', title),
            ('db', collections.OrderedDict([
                ('entities_with_the_key', len(key_carriers)),
                ('entities_without_an_unqualified_value', len(without) + len(ambiguous)),
                ('entities_with_several_unqualified_values', len(several)),
                ('values_by_dimension', collections.OrderedDict(sorted(by_dimension.items()))),
                ('values_on_a_dangling_dimension', dangling),
                ('entities_whose_key_is_on_an_unpublished_entity',
                 sum(1 for entity_id in key_carriers if not ids[entity_id][1])),
                ('entities_whose_stored_name_differs_from_its_key',
                 sum(1 for _guid, name in key_carriers.values() if name != name_key(name, 'exact'))),
            ])),
            ('variants', collections.OrderedDict()),
        ])
        unpublished = out['name_key']['db']['entities_whose_key_is_on_an_unpublished_entity']
        if unpublished:
            warnings.append('%d entity/entities carry the name key while unpublished: an unpublished '
                            'entity is not the live version (see also guid_key: an entity whose GUID '
                            'the export carries is saved again, published)' % unpublished)
        for variant in VARIANTS:
            db = collections.Counter()
            empty = 0
            for _guid, name in key_carriers.values():
                if name_key(name, variant):
                    db[name_key(name, variant)] += 1
                else:
                    empty += 1
            export = collections.Counter(name_key(name, variant) for name in names.values() if name_key(name, variant))
            shared = sorted(set(db) & set(export))
            out['name_key']['variants'][variant] = collections.OrderedDict([
                ('meaning', VARIANT_MEANING[variant]),
                ('db', key_stats(db)), ('export', key_stats(export)),
                ('db_entities_with_an_empty_name', empty),
                ('export_entities_with_an_empty_name', sum(1 for name in names.values() if not name_key(name, variant))),
                ('shared_keys', len(shared)),
                ('db_entities_sharing_a_key', sum(db[key] for key in shared)),
                ('export_entities_sharing_a_key', sum(export[key] for key in shared)),
                ('unique_pairs', sum(1 for key in shared if db[key] == 1 == export[key])),
                ('db_keys_only', len(set(db) - set(export))),
                ('export_keys_only', len(set(export) - set(db))),
            ])
            by_export = collections.defaultdict(list)
            for guid, name in names.items():
                by_export[name_key(name, variant)].append(guid)
            by_db = collections.defaultdict(list)
            for entity_id, (guid, name) in key_carriers.items():
                by_db[name_key(name, variant)].append((entity_id, guid, name))
            lists['04-name-pairs-%s.txt' % variant] = ['# export_guid<TAB>name<TAB>old_entity_id<TAB>old_guid'] + [
                '%s\t%s\t%d\t%s' % (by_export[key][0], cell(by_db[key][0][2]), by_db[key][0][0], by_db[key][0][1])
                for key in shared if db[key] == 1 == export[key]]
            lists['05-shared-colliding-names-%s.txt' % variant] = [
                '# name<TAB>db_entities<TAB>export_entities'] + [
                '%s\t%d\t%d' % (cell(by_db[key][0][2]), db[key], export[key])
                for key in shared if db[key] > 1 or export[key] > 1]
    old_name = {}
    for guid, entity_id in carrier.items():
        old_name[guid] = str(unqualified.get(entity_id, [''])[0]) if title in attributes else ''
    lists['03-old-not-in-export.txt'] = ['# entity_id<TAB>entity_guid<TAB>is_published<TAB>name'] + [
        '%d\t%s\t%s\t%s' % (entity_id, guid, '1' if published else '0', cell(old_name.get(guid, '')))
        for guid in old_only for entity_id, published in by_guid[guid]]
    # What the import replaces, value row by value row: every value of an entity
    # whose GUID is in the export (the entities of list 01).
    to_update = {entity_id for guid in common for entity_id, _p in by_guid[guid]}
    replaced = []
    for row in rows['values']:
        entity_id = as_int(row['entity_id'], 'values.entity_id')
        if entity_id not in to_update:
            continue
        dimension_id = None if row['dimension_id'] is None else as_int(row['dimension_id'], 'values.dimension_id')
        dimension = clean_text(row['dimension'])
        replaced.append((entity_id, str(row['attribute_name']), dimension_id is not None,
                         'dangling' if dimension_id is not None and not dimension else (dimension or 'none'), row))
    replaced.sort(key=lambda item: (item[0], item[1], item[3]))
    lists['06-values-of-entities-to-update.txt'] = [
        '# entity_id<TAB>attribute<TAB>dimension_or_none_or_dangling<TAB>value_count<TAB>attribute_deleted'] + [
            '%d\t%s\t%s\t%d\t%d' % (entity_id, cell(attribute), shown, int(row['value_count']),
                                    1 if row['attribute_deleted_id'] is not None else 0)
            for entity_id, attribute, _has_dimension, shown, row in replaced]
    out['warnings'] = warnings
    return out, lists


# ---------------------------------------------------------------- commands

def emit(text):
    sys.stdout.buffer.write(text.encode('utf-8'))


def command_sql(args):
    statements = queries('tsql', args.app_id, args.type_name, title_element_of(args.type_name))
    for statement in statements.values():
        assert_select(statement)
    if args.out_dir:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for name, statement in statements.items():
            with open(args.out_dir / (name + '.sql'), 'w', encoding='ascii', newline='\n') as handle:
                handle.write(statement + ';\n')
        emit('written to %s: %s\n' % (args.out_dir, ', '.join(name + '.sql' for name in statements)))
    elif args.name:
        emit(statements[args.name] + ';\n')
    else:
        emit('\n'.join(statement + ';' for statement in statements.values()) + '\n')
    return 0


def command_keys(args):
    emit(json.dumps(export_report(read_export(args.xml)), ensure_ascii=False, indent=2) + '\n')
    return 0


def parse_overrides(values, what):
    """['name=path', ...] -> {name: path}, refusing an unknown taxonomy name."""
    out = {}
    for value in values:
        name, sep, raw = value.partition('=')
        if not sep or not raw:
            raise ValueError('%s expects TAXONOMY=PATH, got %r' % (what, value))
        if name not in KEYED_TAXONOMIES:
            raise ValueError('unknown taxonomy %r (known: %s)' % (name, ', '.join(KEYED_TAXONOMIES)))
        out[name] = pathlib.Path(raw)
    return out


def parse_expected(values):
    """['name=N', ...] -> {name: N}, refusing an unknown name or a count that is not positive
    (an expected count of 0 would pass on an empty export)."""
    out = {}
    for value in values:
        name, sep, raw = value.partition('=')
        if not sep or name not in KEYED_TAXONOMIES:
            raise ValueError('--expected expects TAXONOMY=N with a known taxonomy, got %r' % (value,))
        try:
            count = int(raw)
        except ValueError:
            raise ValueError('--expected %s: %r is not an integer' % (name, raw))
        if count <= 0:
            raise ValueError('--expected %s: %d is not positive' % (name, count))
        out[name] = count
    return out


def command_pk(args):
    xml_overrides = parse_overrides(args.xml, '--xml')
    csv_overrides = parse_overrides(args.csv, '--csv')
    expected_overrides = parse_expected(args.expected)
    report = collections.OrderedDict()
    overall = True
    for name, config in KEYED_TAXONOMIES.items():
        items = read_blocks(xml_overrides.get(name, config['xml']), config['type'])
        keys, rows = csv_table(csv_overrides.get(name, config['csv']), config['column'])
        without = nodes_without_a_row(rows, config['type']) if config.get('nodes_without_a_row') else frozenset()
        report[name] = pk_report(items, keys, expected_overrides.get(name, config['entities']), rows,
                                 config['element'], without, config['title'])
        overall = overall and report[name]['ok']
    report['ok'] = overall
    emit(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return 0 if overall else 1


def load_rows(directory, names):
    rows = collections.OrderedDict()
    for name in names:
        path = pathlib.Path(directory) / (name + '.jsonl')
        if not path.is_file():
            raise ValueError('missing file %s' % path)
        rows[name] = read_rows(path)
    return rows


def command_report(args):
    rows = load_rows(args.rows, REQUIRED_COLUMNS)
    report, lists = build_report(read_export(args.xml), rows, args.app_id, args.type_name)
    if args.lists:
        args.lists.mkdir(parents=True, exist_ok=True)
        for name, lines in lists.items():
            with open(args.lists / name, 'w', encoding='utf-8', newline='\n') as handle:
                handle.write('\n'.join(lines) + '\n')
        report['lists'] = str(args.lists)
    emit(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return 0


def compare_rows(before, after):
    """Per rowset: same multiset of rows or not, with how many rows differ on each side."""
    result = collections.OrderedDict()
    identical = True
    for name in REQUIRED_COLUMNS:
        if name not in before or name not in after:
            raise ValueError('missing rowset %s' % name)
        check_columns(name, before[name])
        check_columns(name, after[name])
        canonical = lambda rows: collections.Counter(
            json.dumps(row, sort_keys=True, ensure_ascii=False) for row in rows)
        left, right = canonical(before[name]), canonical(after[name])
        only_before, only_after = sorted((left - right).elements()), sorted((right - left).elements())
        identical = identical and not only_before and not only_after
        result[name] = collections.OrderedDict([
            ('rows_before', sum(left.values())), ('rows_after', sum(right.values())),
            ('identical', not only_before and not only_after),
            ('rows_only_before', len(only_before)), ('rows_only_after', len(only_after)),
            ('samples_only_before', only_before[:3]), ('samples_only_after', only_after[:3]),
        ])
    return identical, result


def command_compare(args):
    identical, result = compare_rows(load_rows(args.before, REQUIRED_COLUMNS),
                                     load_rows(args.after, REQUIRED_COLUMNS))
    emit(json.dumps(collections.OrderedDict([('identical', identical), ('rowsets', result)]),
                    ensure_ascii=False, indent=2) + '\n')
    return 0 if identical else 3


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    sql = sub.add_parser('sql', help='the six SELECT statements')
    sql.add_argument('name', nargs='?', choices=list(REQUIRED_COLUMNS))
    sql.add_argument('--app-id', type=int, default=APP_ID)
    sql.add_argument('--type-name', default=TYPE_NAME)
    sql.add_argument('--out-dir', type=pathlib.Path)
    keys = sub.add_parser('keys', help='key statistics of the committed export')
    keys.add_argument('--xml', type=pathlib.Path, default=XML)
    pk = sub.add_parser('pk', help='the join key on every block equals the CSV keys')
    pk.add_argument('--xml', action='append', default=[], metavar='TAXONOMY=PATH')
    pk.add_argument('--csv', action='append', default=[], metavar='TAXONOMY=PATH')
    pk.add_argument('--expected', action='append', default=[], metavar='TAXONOMY=N',
                    help='expected entity count (default: the configured count)')
    report = sub.add_parser('report', help='counts from the rowsets')
    report.add_argument('--rows', required=True, type=pathlib.Path)
    report.add_argument('--xml', type=pathlib.Path, default=XML)
    report.add_argument('--app-id', type=int, default=APP_ID)
    report.add_argument('--type-name', default=TYPE_NAME)
    report.add_argument('--lists', type=pathlib.Path)
    compare = sub.add_parser('compare', help='two rowset directories, row for row')
    compare.add_argument('--before', required=True, type=pathlib.Path)
    compare.add_argument('--after', required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    try:
        return {'sql': command_sql, 'keys': command_keys, 'pk': command_pk,
                'report': command_report, 'compare': command_compare}[args.command](args)
    except NothingMeasured as exc:
        print('NOTHING MEASURED:', exc, file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, ET.ParseError) as exc:
        print('ERROR:', exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
