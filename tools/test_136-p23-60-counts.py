#!/usr/bin/env python3
"""Offline witnesses for tools/136-p23-60-counts.py (P23-60, #136): 38 cases, std-lib only.

Run without argument: the 38 cases (28 to 31 read the committed exports that carry a key and their
CSV: the `pk` command of #2581; 32 compares what the plan says of that key with them; 33 the
name of an entity read under the element its taxonomy writes; 34 the `names` statement of the
`sql` command, aimed at a type). Run with --self-test: the file turns
against the tool with 22 mutants (scope widened to deleted entities or types,
dimensions of another zone counted, every dimension row taken for a language,
publication forced, the publication state ignored on the GUID key, a name key
that reads like another, derived GUIDs read in the other byte order, the
SELECT-only guard blinded, the missing-column guard blinded, a lenient reader of the export, a blind comparison,
the key join not checked, the keys of the CSV read without their rows, the name of Scenarii read
under the element of the other taxonomies, a lenient reader of a block, the element of the type
aimed at not read by the `names` statement).
Each mutant must be caught by its detector, and
each detector must pass first on the healthy tool. Exit 0 when all are caught,
1 when one survives. The environment variable P2360_SELF_TEST_BLIND=1 blinds
one detector, so that the 1 is exercised too.

P24-204 (31/12/2026): the export now writes the relation and non-text values (`Parent`, `Card`,
`Order`) on the fr-FR block only, and derives the GUID of a row from its CSV key (`key|<Pk>`).
Cases 22, 24, 24b, 29 and 32 follow that export; the 1405 derived GUIDs of the committed export
are the ones of `MD5("Dnn2sxc|Fallacy|key|<Pk>")`.

Execution condition: no artefact, no database server, no network, no connection
string. The statements are played on an in-memory SQLite database built here,
with the same text as for SQL Server except two scalar expressions (DIALECTS in
the tool). The T-SQL syntax itself is NOT executed by this test: no SQL Server
is reachable offline, and the lane that wrote the tool opens no connection. The
names of tables and columns are anchored on the 2sxc source of the installed
version (docs/dnn/136-p23-60-import-plan.md, section "Instrument").

Every expected number below is written by hand from the fixture, never computed
by the code under test.

FIXTURE. Application 60, zone 3. Sixteen live entities of the live type Fallacy:

    id  guid  pub  unqualified Name
    1   0001  1    Meme
    2   0002  1    Doublon
    3   0003  1    Doublon                two entities, one name
    4   0004  1    Ancien                 one GUID carried by a published
    5   0004  0    Ancien (brouillon)     entity and a draft
    6   0006  1    none: the name is in en-US only
    7   0007  1    Sept a, Sept b         two unqualified names
    8   0008  1    "  Espaces  "
    10  000a  1    none
    11  000b  1    Onze
    12  000c  1    Pendu                  and a second name on a dimension row
                                       that does not exist
    13  000d  0    Brouillon              draft; a value on a deleted attribute
    14  000e  1    Ambigu                 one GUID, two published entities
    15  000e  1    Ambigu
    16  000f  1    ""                     empty name
    17  0010  1    L'homme de paille  double (curly apostrophe, two spaces)

Left out on purpose: id 9 (deleted entity), id 18 (entity of a deleted content
type still named Fallacy), id 30 (type Rule), id 31 (Fallacy of application 61).

EXPORT (synthetic, same elements as the committed one): eight GUIDs.
    0001 Meme, 0004 Renomme, 0005 Meme, 0006 Six, 000b Onze,
    0021 pendu (lower case), 0022 l'homme de paille double, 0023 Nouveau.
"""
import collections
import contextlib
import hashlib
import io
import itertools
import json
import os
import pathlib
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import uuid
import xml.etree.ElementTree as ET
from unittest import mock

TOOL = pathlib.Path(__file__).with_name('136-p23-60-counts.py')
PLAN = pathlib.Path(__file__).resolve().parent.parent / 'docs/dnn/136-p23-60-import-plan.md'
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location('counts136', TOOL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

FORMAT = '00000000-0000-0000-0000-00000000%s'
assert len(FORMAT % '0000') == 36, 'the fixture must build 36-character GUIDs'
DIMENSIONS = {'fr-FR': 6, 'en-US': 7, 'ru-RU': 8, 'pt-BR': 9, 'es-ES': 10,
              'ar-SA': 11, 'fa-IR': 12, 'zh-CN': 13}
SPARSE = ('Author', 'Card', 'Date', 'Difficulty', 'Family', 'Licence', 'Original',
          'Subfamily', 'SubsubFamily')
EXPORT = collections.OrderedDict([
    ('0001', 'Même'), ('0004', 'Renommé'), ('0005', 'Même'), ('0006', 'Six'),
    ('000b', 'Onze'), ('0021', 'pendu'), ('0022', "l'homme de paille double"), ('0023', 'Nouveau')])
EIGHT = ['ar-SA', 'en-US', 'es-ES', 'fa-IR', 'fr-FR', 'pt-BR', 'ru-RU', 'zh-CN']
KEY = lambda stats: (stats['keys'], stats['colliding_keys'], stats['entities_in_excess'])  # noqa: E731


def guid(tail):
    return FORMAT % tail


def plan_table(text, heading):
    """The Markdown table immediately after a named section, split on the exact delimiters."""
    at = text.index(heading)
    rest = text[at + len(heading):]
    header_at = rest.index('\n| ')
    lines = []
    for line in rest[header_at + 1:].splitlines():
        if not line.startswith('|') or not line.endswith('|'):
            break
        cells = [cell.strip() for cell in line[1:-1].split('|')]
        if lines and set(cells) <= {'---', '---:'}:
            lines.append(cells)
            continue
        if len(lines) == 1:
            break
        lines.append(cells)
    assert len(lines) >= 2 and set(lines[1]) <= {'---', '---:'}, (heading, lines[:2])
    return lines[0], lines[2:]


def plan_number(cell):
    assert re.fullmatch(r'\d{1,3}(?: \d{3})*|\d+', cell), 'not a printed count: %r' % cell
    return int(cell.replace(' ', ''))


def build_db(inactive=('de-DE',), extra_active=(), type_static_name='Fallacy'):
    """The fixture. One parameter per language state the plan has to tell apart.

    `type_static_name` reproduces the installed 2sxc, where a content type created through
    the administration carries a GUID in StaticName and its name in Name."""
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.executescript('''
    CREATE TABLE TsDynDataApp (AppId INTEGER PRIMARY KEY, ZoneId INTEGER NOT NULL, Name TEXT NOT NULL);
    CREATE TABLE TsDynDataDimension (DimensionId INTEGER PRIMARY KEY, Parent INTEGER, Name TEXT NOT NULL,
        SystemKey TEXT, ExternalKey TEXT, Active INTEGER NOT NULL, ZoneId INTEGER NOT NULL);
    CREATE TABLE TsDynDataContentType (ContentTypeId INTEGER PRIMARY KEY, StaticName TEXT NOT NULL,
        Name TEXT NOT NULL, AppId INTEGER NOT NULL, TransDeletedId INTEGER);
    CREATE TABLE TsDynDataAttribute (AttributeId INTEGER PRIMARY KEY, StaticName TEXT NOT NULL,
        Type TEXT NOT NULL, ContentTypeId INTEGER NOT NULL, SortOrder INTEGER NOT NULL,
        IsTitle INTEGER NOT NULL, TransDeletedId INTEGER);
    CREATE TABLE TsDynDataEntity (EntityId INTEGER PRIMARY KEY, EntityGuid TEXT NOT NULL,
        ContentTypeId INTEGER NOT NULL, IsPublished INTEGER NOT NULL, AppId INTEGER NOT NULL,
        TransDeletedId INTEGER);
    CREATE TABLE TsDynDataValue (ValueId INTEGER PRIMARY KEY, EntityId INTEGER NOT NULL,
        AttributeId INTEGER NOT NULL, Value TEXT);
    CREATE TABLE TsDynDataValueDimension (ValueId INTEGER NOT NULL, DimensionId INTEGER NOT NULL);
    ''')
    db.executemany('INSERT INTO TsDynDataApp VALUES (?,?,?)', [(60, 3, 'Fallacies'), (61, 3, 'Other')])
    # 2sxc keeps the languages of a zone under one row that carries no key, the
    # culture root. Row 50 is a dimension that is no language, row 51 hangs under
    # row 50: both carry keys, neither is a language.
    dimension = ('INSERT INTO TsDynDataDimension (DimensionId, Parent, Name, SystemKey, ExternalKey, Active, ZoneId) '
                 'VALUES (?,?,?,?,?,?,?)')
    db.executemany(dimension, [
        (1, None, 'Culture Root', 'Culture', None, 1, 3),
        (41, None, 'Culture Root', 'Culture', None, 1, 2),
        (50, None, 'User', 'user', 'user-5', 1, 3),
        (51, 50, 'Under the user', 'user', 'child', 1, 3),
        (40, 41, 'it-IT', None, 'it-IT', 1, 2)])            # another zone
    for language, dimension_id in DIMENSIONS.items():
        db.execute(dimension, (dimension_id, 1, language, None, language, 1, 3))
    for index, language in enumerate(inactive):
        db.execute(dimension, (20 + index, 1, language, None, language, 0, 3))
    for index, language in enumerate(extra_active):
        db.execute(dimension, (30 + index, 1, language, None, language, 1, 3))
    db.executemany('INSERT INTO TsDynDataContentType VALUES (?,?,?,?,?)', [
        (1, type_static_name, 'Fallacy', 60, None), (2, 'Rule', 'Rule', 60, None),
        (3, 'Fallacy', 'Fallacy', 61, None), (4, 'Memo', 'Memo', 60, None),
        (5, type_static_name, 'Fallacy', 60, 7)])
    db.executemany('INSERT INTO TsDynDataAttribute VALUES (?,?,?,?,0,?,?)', [
        (10, 'Name', 'String', 1, 1, None), (11, 'Description', 'String', 1, 0, None),
        (12, 'Parent', 'String', 1, 0, None), (13, 'Order', 'Number', 1, 0, None),
        (14, 'Card', 'Boolean', 1, 0, None), (15, 'Link', 'String', 1, 0, 99),
        (20, 'Name', 'String', 2, 1, None), (30, 'Name', 'String', 3, 1, None)])
    counter = itertools.count(1)

    def value(entity_id, attribute_id, text, dimension_id=None):
        value_id = next(counter)
        db.execute('INSERT INTO TsDynDataValue VALUES (?,?,?,?)', (value_id, entity_id, attribute_id, text))
        if dimension_id is not None:
            db.execute('INSERT INTO TsDynDataValueDimension VALUES (?,?)', (value_id, dimension_id))

    def entity(entity_id, tail, published=1, deleted=None, content_type=1, app=60):
        db.execute('INSERT INTO TsDynDataEntity VALUES (?,?,?,?,?,?)',
                   (entity_id, guid(tail), content_type, published, app, deleted))
        value(entity_id, 11, 'texte %d' % entity_id)

    for entity_id, tail in ((1, '0001'), (2, '0002'), (3, '0003'), (4, '0004'), (6, '0006'), (7, '0007'),
                            (8, '0008'), (10, '000a'), (11, '000b'), (12, '000c'), (14, '000e'), (15, '000e'),
                            (16, '000f'), (17, '0010'), (5, '0004'), (13, '000d')):
        entity(entity_id, tail, published=0 if entity_id in (5, 13) else 1)
    names = {1: ['Même'], 2: ['Doublon'], 3: ['Doublon'], 4: ['Ancien'],
             5: ['Ancien (brouillon)'], 7: ['Sept a', 'Sept b'], 8: ['  Espaces  '],
             11: ['Onze'], 12: ['Pendu'], 13: ['Brouillon'], 14: ['Ambigu'], 15: ['Ambigu'], 16: [''],
             17: ['L’homme de paille  double']}
    for entity_id, values in names.items():
        for text in values:
            value(entity_id, 10, text)
    value(6, 10, 'Six', 7)
    value(12, 10, 'Pendu, dimension perdue', 999)
    value(13, 15, 'http://example.invalid/13')
    entity(9, '0009', deleted=3)
    value(9, 10, 'Supprimé')
    entity(18, '0011', content_type=5)
    value(18, 10, 'Type supprimé')
    entity(30, '0102', content_type=2)
    value(30, 20, 'Règle')
    entity(31, '0103', content_type=3, app=61)
    value(31, 30, 'Hors app')
    return db


def rows_from(db):
    rows = collections.OrderedDict()
    for name, statement in m.queries('sqlite').items():
        rows[name] = [dict(row) for row in db.execute(statement)]
    return rows


def export_xml():
    parts = ['<?xml version="1.0" encoding="utf-8"?>', '<SexyContentData>']
    for tail, name in EXPORT.items():
        for language in m.LANGS:
            parts.append('<Entity Type="Fallacy"><Guid>%s</Guid><Language>%s</Language><Name>%s</Name>'
                         '<Description>texte</Description><Example>exemple</Example>' % (
                             guid(tail), language, name))
            parts.append('<Parent>%s</Parent>' % ('' if tail == '0001' else guid('0001')))
            if tail == '0001' and language in ('fr-FR', 'en-US'):
                for tag in SPARSE:
                    parts.append('<%s></%s>' % (tag, tag))
            parts.append('</Entity>')
    parts.append('</SexyContentData>')
    return ''.join(parts)


def run(*args):
    return subprocess.run([sys.executable, '-X', 'utf8', str(TOOL)] + [str(arg) for arg in args],
                          capture_output=True, text=True, encoding='utf-8')


def join_report(items, per_entity, keys, rows, title):
    """The join of the tool, the name read under `title`. The tool of 23/12 to 29/12 knows no
    per-taxonomy element: it reads the name under `Name`, which the Scenarii export does not
    carry, and it returns two lists where the fixed tool returns four values. The witness then
    sees no crossed join at all -- it is red for the fact, not for a signature."""
    try:
        result = tuple(m.key_join_report(items, per_entity, keys, rows, title))
    except TypeError:
        result = tuple(m.key_join_report(items, per_entity, keys, rows))
    return result + (0, 0) if len(result) == 2 else result


def pk_report(items, keys, expected, rows, element, without, title):
    """The report of the tool, the name read under `title` (see `join_report`)."""
    try:
        return m.pk_report(items, keys, expected, rows, element, without, title)
    except TypeError:
        return m.pk_report(items, keys, expected, rows, element, without)


STATE = {}


class Shared:
    """A temporary directory holding the synthetic export and the six rowsets.
    Each subclass gets its own (the compare tests append to theirs)."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        tmp = pathlib.Path(cls._tmp.name)
        STATE['xml'] = tmp / 'export.xml'
        STATE['xml'].write_text(export_xml(), encoding='utf-8')
        STATE['rows'] = tmp / 'rows'
        with database() as db:
            write_rows(STATE['rows'], db)
        STATE['items'] = m.read_export(STATE['xml'])

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()


def write_rows(directory, db, skip=()):
    directory.mkdir(parents=True, exist_ok=True)
    for name, rows in rows_from(db).items():
        if name in skip:
            continue
        with open(directory / (name + '.jsonl'), 'w', encoding='utf-8') as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')


@contextlib.contextmanager
def database(**kwargs):
    """The fixture, closed on exit: an unclosed connection would surface later as a warning."""
    db = build_db(**kwargs)
    try:
        yield db
    finally:
        db.close()


def fixture(**kwargs):
    with database(**kwargs) as db:
        return rows_from(db)


def report(rows=None, **kwargs):
    return m.build_report(STATE['items'], rows or fixture(), **kwargs)


def cells(report_out):
    return {(row['attribute'], row['kind'], row['dimension'], row['attribute_deleted'])
            for row in report_out['attribute_dimensions']}


def variant(report_out, name):
    block = report_out['name_key']['variants'][name]
    return (KEY(block['db']), KEY(block['export']), block['shared_keys'],
            block['db_entities_sharing_a_key'], block['export_entities_sharing_a_key'],
            block['unique_pairs'], block['db_keys_only'], block['export_keys_only'])


class Guard(unittest.TestCase):
    def test_01_statements_pass_the_guard(self):
        for dialect in m.DIALECTS:
            for statement in m.queries(dialect).values():
                self.assertEqual(m.assert_select(statement), statement.strip())

    def test_02_dialects_differ_by_two_expressions_only(self):
        tsql, sqlite = m.queries('tsql'), m.queries('sqlite')
        self.assertEqual(list(tsql), list(m.REQUIRED_COLUMNS))
        for name in tsql:
            same = tsql[name].replace(m.DIALECTS['tsql']['guid'], m.DIALECTS['sqlite']['guid'])
            same = same.replace(m.DIALECTS['tsql']['value'], m.DIALECTS['sqlite']['value'])
            self.assertEqual(same, sqlite[name], name)

    def test_03_guard_refuses_mutants(self):
        for sql in ['', 'SELECT', 'WITH x AS (SELECT 1) SELECT * FROM x', 'SELECT 1; DELETE FROM TsDynDataEntity',
                    'SELECT * FROM TsDynDataEntity; --', "SELECT * FROM t WHERE n = 'a'; DROP TABLE t; --",
                    'SELECT * FROM TsDynDataEntity WITH (NOLOCK)', 'SELECT 1 INTO t', 'SELECT 1 AS [update]',
                    'SELECT 1 /* delete */', 'select @@version; exec xp_cmdshell whoami',
                    'UPDATE TsDynDataEntity SET Name = 1', "SELECT 'backup'", 'SELECT 1 AS into',
                    'SELECT * FROM openrowset(x)', 'SELECT 1;\n']:
            with self.subTest(sql=sql):
                with self.assertRaises(ValueError):
                    m.assert_select(sql)
        self.assertEqual(m.assert_select('SELECT 1'), 'SELECT 1')
        self.assertEqual(m.assert_select('select AppId FROM TsDynDataApp WHERE Name = \'Fallacy\''),
                         'select AppId FROM TsDynDataApp WHERE Name = \'Fallacy\'')

    def test_04_blinded_guard_lets_the_mutants_through(self):
        never = re.compile(r'(?!)')
        for sql in ('SELECT 1 AS [update]', "SELECT 'backup'", 'SELECT 1 AS into'):
            with self.subTest(sql=sql), mock.patch.object(m, 'FORBIDDEN', never):
                self.assertEqual(m.assert_select(sql), sql)  # the guard is what refuses them

    def test_05_each_keyword_refused_at_three_positions(self):
        pattern = m.FORBIDDEN.pattern
        words = pattern[pattern.index('(') + 1:pattern.rindex(')')].split('|')
        self.assertEqual(len(words), 25)
        self.assertEqual(words[:2], ['insert', 'update'])
        statement = list(m.queries('tsql').values())[0]
        for word in words:
            for mutant in (word + ' ' + statement,
                           statement.replace('SELECT', "SELECT 'a', " + word + ',', 1),
                           statement + ' ' + word):
                self.assertNotEqual(mutant, statement)
                with self.subTest(word=word):
                    with self.assertRaises(ValueError):
                        m.assert_select(mutant)

    def test_06_names_embedded_in_sql_are_checked(self):
        self.assertEqual(m.sql_text('Fallacy'), 'Fallacy')
        for bad in ("Fallacy'; DROP TABLE a; --", 'Fallacy AND 1=1', 'a\nb', '', None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    m.sql_text(bad)
        with self.assertRaises(ValueError):
            m.queries('tsql', type_name="Fallacy' OR '1'='1")
        with self.assertRaises(ValueError):
            m.queries('pgsql')


class Scope(unittest.TestCase):
    def test_07_scope_excludes_what_must_stay_out(self):
        rows = fixture()
        self.assertEqual([row['app_id'] for row in rows['app']], [60])
        self.assertEqual(rows['app'][0]['zone_id'], 3)
        self.assertEqual(sorted(row['entity_id'] for row in rows['entities']),
                         [1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17])
        self.assertNotIn(9, [row['entity_id'] for row in rows['entities']])       # deleted entity
        self.assertNotIn(18, [row['entity_id'] for row in rows['entities']])      # deleted type
        self.assertEqual(len(rows['names']), 17)   # 15 unqualified, 1 in en-US, 1 on a lost dimension
        self.assertFalse({30, 31, 9, 18} & {row['entity_id'] for row in rows['names']})
        self.assertFalse({30, 31, 9, 18} & {row['entity_id'] for row in rows['values']})
        self.assertEqual(sorted({row['content_type_id'] for row in rows['attributes']}), [1, 2, 4, 5])
        deleted_type = [row for row in rows['attributes'] if row['content_type_id'] == 5]
        self.assertTrue(deleted_type and all(row['type_deleted_id'] == 7 for row in deleted_type))
        link = [row for row in rows['attributes'] if row['attribute_id'] == 15]
        self.assertEqual(link[0]['attribute_deleted_id'], 99)
        self.assertEqual(sorted(row['dimension_id'] for row in rows['dimensions']),
                         [1, 6, 7, 8, 9, 10, 11, 12, 13, 20, 40, 41, 50, 51])
        self.assertEqual([row['parent_key'] for row in rows['dimensions'] if row['dimension_id'] == 1], [None])
        self.assertEqual([row['parent_key'] for row in rows['dimensions'] if row['dimension_id'] == 13], ['Culture'])


class Report(Shared, unittest.TestCase):
    def test_08_entity_counts_and_guid_key(self):
        out, _lists = report()
        self.assertEqual(out['entities'], {
            'count': 16, 'published': 14, 'unpublished': 2, 'distinct_guids': 14,
            'guids_on_several_entities': 2, 'guids_without_one_published_entity': 1})
        guid_key = {key: value for key, value in out['guid_key'].items() if key != 'basis'}
        self.assertEqual(guid_key, {
            'export_guids': 8, 'common': 4, 'entities_to_update': 5, 'entities_to_create': 4,
            'unpublished_entities_with_a_guid_in_the_export': 1,   # id 5, the draft of GUID 0004
            'db_guids_not_in_export': 10, 'db_entities_that_clear_all_would_delete': 11})

    def test_09_languages_of_the_zone(self):
        out, _lists = report()
        languages = out['languages']
        self.assertEqual(languages['active_in_zone'], EIGHT)
        self.assertEqual(languages['inactive_in_zone'], ['de-DE'])
        self.assertEqual(languages['other_dimension_rows_in_zone'], 3)   # the culture root, rows 50 and 51
        self.assertEqual(languages['export_languages_not_active'], [])
        self.assertEqual(languages['active_languages_not_in_export'], [])
        self.assertEqual(languages['import_would_be_refused_because'], [])
        self.assertFalse([text for text in out['warnings'] if 'carry no ExternalKey' in text])   # the root is no anomaly

    def test_10b_a_language_is_a_row_under_the_culture_root(self):
        # 2sxc knows a language of the zone only under the culture root (EfcZoneLoaderService):
        # a row that keeps its key and its Active flag elsewhere is no language any more.
        with database() as db:
            db.execute('UPDATE TsDynDataDimension SET Parent = NULL WHERE DimensionId = 13')
            out, _lists = report(rows_from(db))
        self.assertEqual(out['languages']['export_languages_not_active'], ['zh-CN'])
        self.assertNotIn('zh-CN', out['languages']['active_in_zone'])
        self.assertEqual(len(out['languages']['import_would_be_refused_because']), 1)
        self.assertIn('InvalidLanguage', out['languages']['import_would_be_refused_because'][0])
        # A row under the root without a key names no language: said, not counted.
        with database() as db:
            db.execute('UPDATE TsDynDataDimension SET Parent = 1, ExternalKey = NULL WHERE DimensionId = 50')
            out, _lists = report(rows_from(db))
        self.assertEqual(out['languages']['active_in_zone'], EIGHT)
        self.assertEqual(out['languages']['other_dimension_rows_in_zone'], 2)
        self.assertEqual(sum('carry no ExternalKey' in text for text in out['warnings']), 1)

    def test_10_refusal_reasons_are_named(self):
        with database(inactive=(), extra_active=('de-DE',)) as db:
            db.execute('UPDATE TsDynDataDimension SET Active = 0 WHERE DimensionId = 13')
            out, _lists = report(rows_from(db))
        languages = out['languages']
        self.assertEqual(languages['export_languages_not_active'], ['zh-CN'])
        self.assertEqual(languages['active_languages_not_in_export'], ['de-DE'])
        self.assertEqual(len(languages['import_would_be_refused_because']), 2)
        self.assertIn('InvalidLanguage', languages['import_would_be_refused_because'][0])
        self.assertIn('MissingElementLanguage', languages['import_would_be_refused_because'][1])

    def test_11_content_type(self):
        out, _lists = report()
        content_type = out['content_type']
        self.assertEqual((content_type['id'], content_type['static_name'], content_type['type_name']),
                         (1, 'Fallacy', 'Fallacy'))
        self.assertEqual([(row['name'], row['type'], row['is_title']) for row in content_type['attributes']],
                         [('Card', 'Boolean', False), ('Description', 'String', False), ('Name', 'String', True),
                          ('Order', 'Number', False), ('Parent', 'String', False)])
        self.assertEqual(content_type['deleted_attributes'], ['Link'])
        self.assertEqual(content_type['type_attributes_absent_from_export'], ['Order'])   # Card is in the export
        self.assertEqual(content_type['export_elements_absent_from_type'],
                         sorted((set(SPARSE) - {'Card'}) | {'Example'}))
        self.assertTrue(any('deleted content type' in text for text in out['warnings']))

    def test_27_type_named_in_the_name_column(self):
        """The installed 2sxc carries a GUID in StaticName and the name in Name:
        the report must find the type all the same, and say which column carried it."""
        guid_static = 'ce2041a3-622e-428c-809a-9e0cff5648a2'
        out, _lists = report(rows=fixture(type_static_name=guid_static))
        content_type = out['content_type']
        self.assertEqual((content_type['id'], content_type['static_name'], content_type['type_name'],
                          content_type['matched_by']),
                         (1, guid_static, 'Fallacy', 'Name'))
        self.assertEqual(out['entities']['count'], 16)
        self.assertEqual(out['guid_key']['entities_to_update'], 5)
        classic, _lists = report()
        self.assertEqual(classic['content_type']['matched_by'], 'StaticName')

    def test_12_values_per_attribute_and_dimension(self):
        out, _lists = report()
        self.assertEqual(cells(out), {
            ('Description', 'none', None, False), ('Link', 'none', None, True),
            ('Name', 'dangling', None, False), ('Name', 'language', 'en-US', False), ('Name', 'none', None, False)})
        counts = {(row['attribute'], row['kind']): (row['entities'], row['values'])
                  for row in out['attribute_dimensions']}
        self.assertEqual(counts[('Description', 'none')], (16, 16))
        self.assertEqual(counts[('Name', 'none')], (14, 15))   # id 7 carries two names
        self.assertEqual(counts[('Name', 'language')], (1, 1))
        self.assertEqual(counts[('Name', 'dangling')], (1, 1))
        self.assertEqual(counts[('Link', 'none')], (1, 1))
        self.assertEqual(out['value_summary'], {
            'entities_without_any_value': 0, 'values_on_a_deleted_attribute': 1,
            'values_on_a_dangling_dimension': 1})

    def test_13_three_name_keys_pair_different_things(self):
        out, _lists = report()
        self.assertEqual(variant(out, 'exact'), ((8, 1, 1), (7, 1, 1), 2, 2, 3, 1, 6, 5))
        self.assertEqual(variant(out, 'casefold'), ((8, 1, 1), (7, 1, 1), 3, 3, 4, 2, 5, 4))
        self.assertEqual(variant(out, 'loose'), ((8, 1, 1), (7, 1, 1), 4, 4, 5, 3, 4, 3))
        shared = [out['name_key']['variants'][name]['shared_keys'] for name in m.VARIANTS]
        self.assertEqual(shared, [2, 3, 4])   # a key that saw nothing would read 0, 0, 0

    def test_14_name_key_db_side(self):
        out, _lists = report()
        db = out['name_key']['db']
        self.assertEqual(db['entities_with_the_key'], 10)
        self.assertEqual(db['entities_without_an_unqualified_value'], 3)   # ids 6, 10, and the ambiguous GUID
        self.assertEqual(db['entities_with_several_unqualified_values'], 1)
        self.assertEqual(db['values_by_dimension'], {'en-US': 1})
        self.assertEqual(db['values_on_a_dangling_dimension'], 1)
        self.assertEqual(db['entities_whose_key_is_on_an_unpublished_entity'], 1)
        self.assertEqual(db['entities_whose_stored_name_differs_from_its_key'], 1)
        for name in m.VARIANTS:
            block = out['name_key']['variants'][name]
            self.assertEqual(block['db_entities_with_an_empty_name'], 1)
            self.assertEqual(block['export_entities_with_an_empty_name'], 0)
        self.assertTrue(any('unpublished' in text for text in out['warnings']))
        self.assertTrue(any('dangling' in text or 'no dimension' in text for text in out['warnings']))

    def test_15_lists(self):
        _out, lists = report()
        lines = lambda name: lists[name][1:]
        update = lines('01-to-update-by-guid.txt')
        self.assertEqual([line.split('\t')[0] for line in update], ['1', '4', '5', '6', '11'])
        self.assertEqual(update[0], '1\t%s\tMême' % guid('0001'))
        self.assertEqual(update[1], '4\t%s\tRenommé' % guid('0004'))
        self.assertEqual([line.split('\t')[0][-4:] for line in lines('02-to-create.txt')],
                         ['0005', '0021', '0022', '0023'])   # sorted as GUID text
        self.assertEqual([line.split('\t')[0] for line in lines('03-old-not-in-export.txt')],
                         ['2', '3', '7', '8', '10', '12', '13', '14', '15', '16', '17'])
        self.assertEqual(lines('03-old-not-in-export.txt')[1], '3\t%s\t1\tDoublon' % guid('0003'))
        self.assertEqual(lines('04-name-pairs-exact.txt'),
                         ['%s\tOnze\t11\t%s' % (guid('000b'), guid('000b'))])
        self.assertEqual([line.split('\t')[1] for line in lines('04-name-pairs-casefold.txt')],
                         ['Onze', 'Pendu'])
        self.assertEqual([line.split('\t')[0][-4:] for line in lines('04-name-pairs-loose.txt')],
                         ['0022', '000b', '0021'])
        self.assertEqual(lines('05-shared-colliding-names-exact.txt'), ['Même\t1\t2'])
        # Every value row of the entities of list 01, and nothing else: id 12 (a
        # name on a lost dimension) and id 13 (a value on a deleted attribute) are
        # not among them and stay out.
        self.assertEqual(lines('06-values-of-entities-to-update.txt'), [
            '1\tDescription\tnone\t1\t0', '1\tName\tnone\t1\t0',
            '4\tDescription\tnone\t1\t0', '4\tName\tnone\t1\t0',
            '5\tDescription\tnone\t1\t0', '5\tName\tnone\t1\t0',
            '6\tDescription\tnone\t1\t0', '6\tName\ten-US\t1\t0',
            '11\tDescription\tnone\t1\t0', '11\tName\tnone\t1\t0'])

    def test_15b_replaced_values_name_the_lost_and_the_deleted_ones(self):
        with database() as db:
            db.execute("INSERT INTO TsDynDataValue VALUES (900,1,15,'ancien lien')")        # deleted attribute
            db.execute("INSERT INTO TsDynDataValue VALUES (901,1,11,'texte perdu')")
            db.execute('INSERT INTO TsDynDataValueDimension VALUES (901,999)')              # lost dimension
            _out, lists = report(rows_from(db))
        lines = lists['06-values-of-entities-to-update.txt'][1:]
        self.assertEqual([line for line in lines if line.startswith('1\t')], [
            '1\tDescription\tdangling\t1\t0', '1\tDescription\tnone\t1\t0',
            '1\tLink\tnone\t1\t1', '1\tName\tnone\t1\t0'])

    def test_25_title_absent_from_the_type_is_not_fatal(self):
        out, lists = report(title='Absent')
        self.assertEqual(out['name_key']['measurable'], False)
        self.assertIn('no alive attribute Absent', out['name_key']['reason'])
        self.assertEqual(out['entities']['count'], 16)       # the GUID key is still measured
        self.assertFalse([name for name in lists if name.startswith(('04', '05'))])
        self.assertEqual(len(lists['03-old-not-in-export.txt']), 12)


class ExitCodes(Shared, unittest.TestCase):
    def in_process(self, argv):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = m.main(argv)
        return code, errors.getvalue()

    def test_16_report_exit_0_and_json(self):
        done = run('report', '--rows', STATE['rows'], '--xml', STATE['xml'])
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        out = json.loads(done.stdout)
        self.assertEqual(out['entities']['count'], 16)
        self.assertEqual(out['guid_key']['common'], 4)

    def test_17_exit_2_nothing_measured(self):
        for argument in (['--type-name', 'Nope'],):   # another application is an inconsistent rowset: exit 1
            with self.subTest(argument=argument):
                done = run('report', '--rows', STATE['rows'], *argument)
                self.assertEqual(done.returncode, 2)
                self.assertTrue(done.stderr.startswith('NOTHING MEASURED:'), done.stderr)
                self.assertEqual(done.stdout, '')
        code, errors = self.in_process(['report', '--rows', str(STATE['rows']), '--type-name', 'Nope'])
        self.assertEqual((code, errors.startswith('NOTHING MEASURED: ')), (2, True), errors)
        self.assertIn('Fallacy', errors)       # the message names what it did find

    def test_18_exit_1_inconsistent_rowsets(self):
        good = fixture()
        base = STATE['rows'].parent / 'broken'
        cases = {}
        with database() as db:
            write_rows(base / 'missing', db, skip=('names',))
        cases['a missing rowset'] = base / 'missing'
        bad = json.loads(json.dumps(good))
        bad['entities'].append(dict(bad['entities'][0]))
        cases['one entity on two lines'] = bad
        bad = json.loads(json.dumps(good))
        bad['app'].append({'app_id': 60, 'zone_id': 4})
        cases['two rows for the application'] = bad
        bad = json.loads(json.dumps(good))
        bad['app'][0]['app_id'] = 61
        cases['rowset of another application'] = bad
        bad = json.loads(json.dumps(good))
        bad['values'].append({'entity_id': 999, 'attribute_name': 'Name', 'dimension_id': None,
                              'dimension': None, 'value_count': 1, 'attribute_deleted_id': None})
        cases['a value on an entity outside the rowsets'] = bad
        bad = json.loads(json.dumps(good))
        bad['values'][0]['value_count'] = 0
        cases['a count of zero values'] = bad
        bad = json.loads(json.dumps(good))
        del bad['names'][0]['dimension']
        cases['a missing column'] = bad
        bad = json.loads(json.dumps(good))
        for column in m.REQUIRED_COLUMNS['app']:
            del bad['app'][0][column]
        cases['all columns of the only application row missing'] = bad
        bad = json.loads(json.dumps(good))
        del bad['dimensions'][0]['parent_key']
        del bad['dimensions'][1]['active']
        cases['two dimension columns missing on different rows'] = bad
        bad = json.loads(json.dumps(good))
        del bad['attributes'][0]['static_name']
        cases['an attribute name column missing'] = bad
        bad = json.loads(json.dumps(good))
        del bad['entities'][0]['is_published']
        cases['a publication column missing'] = bad
        bad = json.loads(json.dumps(good))
        del bad['values'][0]['value_count']
        cases['a value count column missing'] = bad
        bad = json.loads(json.dumps(good))
        bad['entities'][0]['entity_guid'] = 'not-a-guid'
        cases['an invalid GUID'] = bad
        bad = json.loads(json.dumps(good))
        bad['entities'][0]['is_published'] = 'maybe'
        cases['a publication flag that is neither true nor false'] = bad
        bad = json.loads(json.dumps(good))
        bad['names'].append(dict(bad['names'][0], entity_id=999))
        cases['a name on an entity outside the rowsets'] = bad
        bad = json.loads(json.dumps(good))
        bad['values'] = []
        cases['an empty values rowset'] = bad
        bad = json.loads(json.dumps(good))
        bad['dimensions'] = []
        cases['an empty dimensions rowset'] = bad
        for index, (label, rows) in enumerate(cases.items()):
            if isinstance(rows, dict):
                directory = base / ('case%d' % index)
                directory.mkdir(parents=True, exist_ok=True)
                for name, rowset in rows.items():
                    with open(directory / (name + '.jsonl'), 'w', encoding='utf-8') as handle:
                        for row in rowset:
                            handle.write(json.dumps(row, ensure_ascii=False) + '\n')
            else:
                directory = rows
            with self.subTest(label):
                code, errors = self.in_process(['report', '--rows', str(directory)])
                self.assertEqual((code, errors[:7]), (1, 'ERROR: '), errors)
                if 'column' in label:
                    self.assertIn('missing column(s)', errors)
        self.assertEqual(len(cases), 17, 'each refusal case must be executed, not silently skipped')
        broken = base / 'malformed'
        with database() as db:
            write_rows(broken, db)
        with open(broken / 'app.jsonl', 'w', encoding='utf-8') as handle:
            handle.write('{"app_id": 60, "zone_id": ')
        done = run('report', '--rows', broken)
        self.assertEqual((done.returncode, done.stderr[:7]), (1, 'ERROR: '))
        self.assertEqual(run('report', '--rows', STATE['rows'].parent / 'nowhere').returncode, 1)

    def test_18b_missing_column_is_refused_by_name(self):
        """The guard itself, row by row: a missing required column names the rowset, the row and the column."""
        for name, columns in m.REQUIRED_COLUMNS.items():
            healthy = dict.fromkeys(columns)
            m.check_columns(name, [healthy])            # the witness: a complete row is accepted
            for column in columns:
                row = dict.fromkeys(columns)
                del row[column]
                with self.subTest(rowset=name, column=column):
                    with self.assertRaises(ValueError) as caught:
                        m.check_columns(name, [healthy, row])
                    self.assertEqual(str(caught.exception),
                                     '%s, row 2: missing column(s) %s' % (name, column))

    def test_19_compare_sees_a_changed_row(self):
        before = fixture()
        after = fixture()
        identical, result = m.compare_rows(before, after)
        self.assertTrue(identical)
        self.assertTrue(all(row['identical'] for row in result.values()))
        after['names'].append(dict(after['names'][0], entity_id=17, name='Nouveau nom'))
        del after['values'][3]
        identical, result = m.compare_rows(before, after)
        self.assertFalse(identical)
        self.assertEqual((result['names']['rows_only_after'], result['names']['rows_only_before']), (1, 0))
        self.assertEqual((result['values']['rows_only_before'], result['values']['rows_only_after']), (1, 0))
        self.assertTrue(result['entities']['identical'])
        self.assertIn('Nouveau nom', result['names']['samples_only_after'][0])

    def test_20_compare_exit_codes(self):
        other = STATE['rows'].parent / 'after'
        with database() as db:
            write_rows(other, db)
        same = run('compare', '--before', STATE['rows'], '--after', other)
        self.assertEqual((same.returncode, json.loads(same.stdout)['identical']), (0, True))
        with open(other / 'entities.jsonl', 'a', encoding='utf-8') as handle:
            handle.write(json.dumps(fixture()['entities'][0], ensure_ascii=False) + '\n')
        changed = run('compare', '--before', STATE['rows'], '--after', other)
        self.assertEqual(changed.returncode, 3)
        out = json.loads(changed.stdout)
        self.assertEqual((out['identical'], out['rowsets']['entities']['rows_only_after']), (False, 1))
        self.assertEqual(run('compare', '--before', STATE['rows'], '--after', STATE['xml']).returncode, 1)

    def test_21_sql_command_writes_six_guarded_files(self):
        out_dir = STATE['rows'].parent / 'sql'
        done = run('sql', '--out-dir', out_dir)
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        files = sorted(path.name for path in out_dir.iterdir())
        self.assertEqual(files, sorted(name + '.sql' for name in m.REQUIRED_COLUMNS))
        for path in out_dir.iterdir():
            text = path.read_text(encoding='ascii')
            self.assertTrue(text.endswith(';\n'))
            m.assert_select(text[:-2])
        single = run('sql', 'names')
        self.assertEqual(single.returncode, 0)
        self.assertIn('CAST(v.Value AS nvarchar(max)) AS name', single.stdout)
        printed = run('sql')
        self.assertEqual(printed.stdout.count(';'), 6)
        self.assertEqual(run('sql', 'nope').returncode, 2)   # argparse: unknown statement name


class Export(Shared, unittest.TestCase):
    def test_22_keys_of_the_synthetic_export(self):
        out = m.export_report(m.read_export(STATE['xml']))
        self.assertEqual((out['blocks'], out['entities'], out['languages']), (64, 8, EIGHT))
        for tag in SPARSE:
            self.assertEqual(dict(out['elements'][tag]), {'element_empty': 2, 'element_absent': 62}, tag)
        self.assertEqual(dict(out['elements']['Parent']), {'value': 56, 'element_empty': 8})
        self.assertEqual(out['elements_absent_from_export'], ['Link', 'Order', 'path', 'pk'])
        self.assertEqual(out['parent'], {
            'entities_with_a_parent': 7, 'roots': [guid('0001')],
            'entities_whose_parent_differs_across_languages': 0,
            'references_to_a_guid_absent_from_the_export': 0})
        self.assertEqual(out['name_fr_quality'], {
            'entities_without_a_name': 0, 'names_not_nfc': 0, 'names_with_edge_whitespace': 0,
            'names_with_a_tab_or_a_newline': 0})
        self.assertEqual(KEY(out['keys']['guid']), (8, 0, 0))
        for name in m.VARIANTS:
            keys = out['keys'][name]
            self.assertEqual((KEY(keys['name_fr']), KEY(keys['parent_and_name_fr']),
                              KEY(keys['parent_and_name_en']), KEY(keys['name_fr_and_name_en'])),
                             ((7, 1, 1), (8, 0, 0), (8, 0, 0), (7, 1, 1)), name)
        # The synthetic GUIDs were invented by this file: neither origin can explain one.
        self.assertEqual(dict(out['guid_origin'], guids_of_neither_origin=len(out['guid_origin']['guids_of_neither_origin'])),
                         {'fixture_blocks': 6, 'fixture_guids': 3, 'guids_kept_from_the_fixture': [],
                          'csv_keys': 1408, 'guids_derived_from_the_key': 0,
                          'guids_taken_from_the_key_as_is': 0, 'guids_of_neither_origin': 8})

    def test_23_read_export_is_strict(self):
        xml = export_xml()
        self.assertEqual(len(m.read_export(STATE['xml'])), 8)
        block = ('<Entity Type="Fallacy"><Guid>%s</Guid><Language>ru-RU</Language><Name>Six</Name>'
                 '<Description>texte</Description><Example>exemple</Example><Parent>%s</Parent></Entity>'
                 % (guid('0006'), guid('0001')))
        self.assertIn(block, xml)
        mutations = {
            'another root': xml.replace('SexyContentData', 'ContentData'),
            'a truncated file': xml[:len(xml) // 2],
            'another type': xml.replace('<Entity Type="Fallacy">', '<Entity Type="Rule">', 1),
            'the same block twice': xml.replace(
                '</Entity>', '</Entity><Entity Type="Fallacy"><Guid>%s</Guid><Language>fr-FR</Language>'
                '<Name>Onze</Name></Entity>' % guid('000b'), 1),
            'a block missing, seven languages for one entity': xml.replace(block, '', 1),
            'an unknown language': xml.replace('<Language>ru-RU</Language>', '<Language>xx-XX</Language>', 1),
            'an invalid GUID': xml.replace(guid('0023'), 'not-a-guid', 1),
            'an empty export': '<SexyContentData />',
        }
        directory = pathlib.Path(tempfile.mkdtemp())
        for label, text in mutations.items():
            self.assertNotEqual(text, xml, label)
            path = directory / (re.sub(r'\W+', '_', label) + '.xml')
            path.write_text(text, encoding='utf-8')
            with self.subTest(label):
                with self.assertRaises((ValueError, ET.ParseError)):   # both mean exit 1 for the command
                    m.read_export(path)
        for label in ('another root', 'a truncated file', 'an empty export'):
            self.assertEqual(run('keys', '--xml', directory / (re.sub(r'\W+', '_', label) + '.xml')).returncode, 1,
                             label)

    def test_24_figures_of_the_committed_export(self):
        """The numbers the plan publishes. They move if the export is regenerated:
        the plan must then be measured again, which is why they are pinned here."""
        self.assertTrue(m.XML.is_file())
        out = m.export_report(m.read_export(m.XML))
        self.assertEqual((out['blocks'], out['entities'], out['languages']), (11264, 1408, EIGHT))
        self.assertEqual(out['elements_absent_from_export'], ['Link', 'path', 'pk'])
        for tag in ('Author', 'Date', 'Difficulty', 'Family', 'Licence', 'Original', 'Subfamily', 'SubsubFamily'):
            self.assertEqual(dict(out['elements'][tag]), {'element_empty': 6, 'element_absent': 11258}, tag)
        # P24-204 (31/12) : `Card` et `Order` sont écrits sur le seul bloc fr-FR ; `Parent` n'y
        # vit plus que là (1407 entités, la racine porte l'élément absent) et disparaît des sept
        # autres langues (passe finale `KeepNonTextValuesInTheRelationCultureOnly`).
        self.assertEqual(dict(out['elements']['Card']), {'value': 1408, 'element_absent': 9856})
        self.assertEqual(dict(out['elements']['Order']), {'value': 1407, 'element_absent': 9857})
        self.assertEqual(dict(out['elements']['Example']), {'value': 11208, 'element_empty': 56})
        self.assertEqual(dict(out['elements']['Parent']), {'value': 1407, 'element_absent': 9857})
        self.assertEqual(dict(out['elements']['Description']), {'value': 11264})
        self.assertEqual(out['parent'], {
            'entities_with_a_parent': 1407,
            'roots': ['6b62b0ad-9f21-4caf-a886-62d525a4c06b'],
            'entities_whose_parent_differs_across_languages': 0,
            'references_to_a_guid_absent_from_the_export': 0})
        self.assertEqual(KEY(out['keys']['guid']), (1408, 0, 0))
        self.assertEqual(KEY(out['keys']['exact']['name_fr']), (1316, 85, 92))
        for name in m.VARIANTS:
            keys = out['keys'][name]
            self.assertEqual((KEY(keys['name_fr']), KEY(keys['parent_and_name_fr']),
                              KEY(keys['parent_and_name_en']), KEY(keys['name_fr_and_name_en'])),
                             ((1316, 85, 92), (1408, 0, 0), (1408, 0, 0), (1324, 78, 84)), name)
        # Only three GUIDs of the export existed before it: the ones kept from the 2021 import
        # file. The three are written here from the fixture file, not from the tool. The 1405
        # others are derived from the CSV key (P24-204), not from the path any more.
        origin = out['guid_origin']
        self.assertEqual(origin, {
            'fixture_blocks': 6, 'fixture_guids': 3,
            'guids_kept_from_the_fixture': sorted([
                '6b62b0ad-9f21-4caf-a886-62d525a4c06b',      # Argument fallacieux / Fallacy
                'a98b9317-3541-45dc-9b75-0cd48e440c8b',      # Insuffisance / Insufficiency
                '68cec9b8-b301-4f7b-877f-108be7bbf339']),    # Argument bâclé / Sloppy argument
            'csv_keys': 1408, 'guids_derived_from_the_key': 1405,
            'guids_taken_from_the_key_as_is': 0, 'guids_of_neither_origin': []})


    def test_24b_the_plan_publishes_the_measured_figures(self):
        """The document, not only the output of the tool: its tables are compared with `keys`."""
        text = PLAN.read_text(encoding='utf-8')
        out = m.export_report(m.read_export(m.XML))
        spaced = lambda value: format(value, ',').replace(',', ' ')

        def line_with(fragment):
            found = [line for line in text.splitlines() if fragment in line]
            self.assertEqual(len(found), 1, (fragment, found))
            return found[0]

        self.assertIn('Racine `SexyContentData`. %s blocs enfants' % spaced(out['blocks']),
                      line_with('blocs enfants'))
        self.assertIn('**%s entités × %s langues**' % (spaced(out['entities']), len(out['languages'])),
                      line_with('entités ×'))
        header, rows = plan_table(text, '## 4. Ce que contient le fichier (MESURÉ)')
        self.assertEqual(header, ['Élément', 'Blocs avec une valeur', 'Blocs avec un élément vide', 'Blocs sans l\'élément'])
        counts = lambda tag: [out['elements'][tag].get(kind, 0) for kind in
                              ('value', 'element_empty', 'element_absent')]
        self.assertEqual({row[0]: [plan_number(cell) for cell in row[1:]] for row in rows}, {
            '`Guid`, `Language`, `Name`, `Description`': counts('Guid'),
            '`Pk`': counts('Pk'),
            '`Example`': counts('Example'), '`Parent`': counts('Parent'), '`Card`': counts('Card'),
            '`Order`': counts('Order'),
            '`Author`, `Date`, `Difficulty`, `Family`, `Licence`, `Original`, `Subfamily`, `SubsubFamily`':
                counts('Author')})
        # No element of the file is left out of the table (`Pk` was, from 19/12 to 23/12: this test
        # did not know it), and a row naming several elements holds for each of them.
        published = [tag for row in rows for tag in re.findall(r'`(\w+)`', row[0])]
        self.assertEqual(sorted(published), sorted(out['elements']))
        for row in rows:
            for tag in re.findall(r'`(\w+)`', row[0]):
                self.assertEqual([plan_number(cell) for cell in row[1:]], counts(tag), tag)
        absent = ', '.join('`%s`' % tag for tag in out['elements_absent_from_export'])
        self.assertIn('Absents du fichier : %s.' % absent, line_with('Absents du fichier'))

        header, rows = plan_table(text, '### 5.2. Les comptes côté export (MESURÉ, `keys`)')
        self.assertEqual(header, ['Clé', 'Clés distinctes', 'Clés en collision', 'Entités en trop'])
        keys = out['keys']
        self.assertEqual([(row[0], [plan_number(cell.strip('*')) for cell in row[1:]]) for row in rows], [
            ('**GUID**', list(KEY(keys['guid']))),
            ('Nom français exact', list(KEY(keys['exact']['name_fr']))),
            ('(Parent, nom français)', list(KEY(keys['exact']['parent_and_name_fr']))),
            ('(Parent, nom anglais)', list(KEY(keys['exact']['parent_and_name_en']))),
            ('(Nom français, nom anglais)', list(KEY(keys['exact']['name_fr_and_name_en'])))])
        for variant in ('casefold', 'loose'):     # the sentence below the table says these are equal
            for name in ('name_fr', 'parent_and_name_fr', 'parent_and_name_en', 'name_fr_and_name_en'):
                self.assertEqual(KEY(keys[variant][name]), KEY(keys['exact'][name]), (variant, name))
        origin = out['guid_origin']
        self.assertIn('%s GUID sur %s valent' % (spaced(origin['guids_derived_from_the_key']),
                                                 spaced(out['entities'])), line_with('valent `MD5'))
        self.assertIn('Les %d autres sont ceux de 2021' % len(origin['guids_kept_from_the_fixture']),
                      line_with('Les %d autres' % len(origin['guids_kept_from_the_fixture'])))
        self.assertIn('aucun élément `Link`', line_with('0 bloc sur %s' % spaced(out['blocks'])))

        header, rows = plan_table(text, '**L\'essai à blanc est le juge.**')
        self.assertEqual(header, ['Aperçu 2sxc', 'Instrument', 'Attendu'])
        self.assertEqual({row[0]: row[2] for row in rows}, {
            '`AmountOfEntitiesCreated`': spaced(origin['guids_derived_from_the_key']),
            '`AmountOfEntitiesUpdated`': str(len(origin['guids_kept_from_the_fixture'])),
            '`AmountOfEntitiesDeleted`': '1 010, et seulement avec `ClearEntities = All`',
            '`DocumentElementsCount`': spaced(out['blocks']),
            '`LanguagesInDocumentCount`': str(len(out['languages'])),
            '`AttributeNamesNotImported`': '`[]`'})
        # The application counts are REPORTED (1 013 entities, 3 GUIDs in common), not measured
        # here: only their arithmetic is checked, never presented as a measurement of production.
        self.assertEqual(1013 - len(origin['guids_kept_from_the_fixture']), 1010)

    def test_28_pk_of_the_committed_exports_matches_the_csv(self):
        """P24-121 and P24-146 (#2581): every block of the three committed exports carries its key,
        and the distinct keys equal the CSV keys. Figures written by hand: 11264 blocks / 1408 keys
        for Fallacies, 1784 blocks / 223 keys for Virtues (measured 17/12 on the regenerated files),
        1568 blocks / 167 keys for Scenarii, whose 29 nodes without a CSV row (the root, 7
        categories, 21 subcategories) carry none (measured 23/12)."""
        out = run('pk')
        self.assertEqual(out.returncode, 0, out.stderr)
        report = json.loads(out.stdout)
        self.assertTrue(report['ok'])
        fallacies, virtues, scenarii = report['fallacies'], report['virtues'], report['scenarii']
        self.assertEqual(
            (scenarii['blocks'], scenarii['entities'], scenarii['distinct_keys_in_export'],
             scenarii['keys_in_csv'], scenarii['distinct_keys_in_csv']),
            (1568, 196, 167, 167, 167))
        self.assertEqual(
            {name: (block['key_element'], block['nodes_without_a_csv_row'],
                    block['nodes_without_a_csv_row_absent_from_export'],
                    block['blocks_of_these_nodes_carrying_a_key'])
             for name, block in report.items() if name != 'ok'},
            {'fallacies': ('Pk', 0, [], 0), 'virtues': ('Pk', 0, [], 0),
             'scenarii': ('ScenarioGuid', 29, [], 0)})
        self.assertEqual(
            (fallacies['blocks'], fallacies['entities'], fallacies['distinct_keys_in_export'],
             fallacies['keys_in_csv'], fallacies['distinct_keys_in_csv']),
            (11264, 1408, 1408, 1408, 1408))
        self.assertEqual(
            (virtues['blocks'], virtues['entities'], virtues['distinct_keys_in_export'],
             virtues['keys_in_csv'], virtues['distinct_keys_in_csv']),
            (1784, 223, 223, 223, 223))
        for name in ('fallacies', 'virtues', 'scenarii'):
            block = report[name]
            self.assertEqual(
                (block['blocks_without_the_key'], block['blocks_with_an_empty_key'],
                 block['blocks_with_the_null_marker'], block['blocks_with_the_empty_marker'],
                 block['entities_whose_key_differs_across_languages'],
                 block['keys_only_in_export'], block['keys_only_in_csv'],
                 block['empty_keys_in_csv'], block['duplicate_keys_in_csv']),
                (0, 0, 0, 0, 0, [], [], 0, 0), name)
            # The join itself is checked, and holds: no entity carries the names of another
            # CSV row, no key was written with a space around it.
            self.assertEqual(
                (block['join_checked'], block['names_languages_checked'],
                 block['entities_whose_names_are_in_the_row_of_another_key'],
                 block['blocks_whose_key_has_edge_whitespace']),
                (True, ['fr-FR', 'en-US'], 0, 0), name)
        # The ends of each key range, read in the exported file itself: 0..1407 and 0..222.
        for taxo, last in (('fallacies', '1407'), ('virtues', '222')):
            cfg = m.KEYED_TAXONOMIES[taxo]
            items = m.read_blocks(cfg['xml'], cfg['type'])
            exported = {block['Pk'] for blocks in items.values() for block in blocks.values()}
            self.assertIn('0', exported, taxo)
            self.assertIn(last, exported, taxo)
            self.assertEqual(len(exported), cfg['entities'], taxo)

    def pk_xml(self, entries, type_name='Fallacy'):
        """entries: {tail: key or {language: key or None}}; the `Pk` element is written with
        that text on each block, or left out when the value is None."""
        parts = ['<?xml version="1.0" encoding="utf-8"?>', '<SexyContentData>']
        for tail, key in entries.items():
            for language in m.LANGS:
                value = key.get(language) if isinstance(key, dict) else key
                parts.append('<Entity Type="%s"><Guid>%s</Guid><Language>%s</Language>'
                             '<Name>Nom</Name>' % (type_name, guid(tail), language))
                if value is not None:
                    parts.append('<Pk>%s</Pk>' % value)
                parts.append('</Entity>')
        parts.append('</SexyContentData>')
        return ''.join(parts)

    def pk_files(self, directory, entries, keys, type_name='Fallacy', header='PK'):
        xml = directory / 'export.xml'
        xml.write_text(self.pk_xml(entries, type_name), encoding='utf-8')
        table = directory / 'taxonomy.csv'
        with open(table, 'w', encoding='utf-8', newline='') as handle:
            handle.write(header + ',text_fr\r\n')
            for key in keys:
                handle.write('%s,texte\r\n' % key)
        return xml, table

    def test_29_pk_reports_each_failure(self):
        """Each way the key can go wrong is counted and named; a healthy pair is ok."""
        with tempfile.TemporaryDirectory() as raw:
            directory = pathlib.Path(raw)
            entries = {'0001': '10', '0002': '20'}
            xml, table = self.pk_files(directory, entries, ['10', '20'])
            items = m.read_blocks(xml, 'Fallacy')
            keys = m.csv_keys(table, 'PK')
            healthy = m.pk_report(items, keys, 2)
            self.assertTrue(healthy['ok'])
            self.assertEqual(
                (healthy['blocks'], healthy['entities'], healthy['distinct_keys_in_export'],
                 healthy['blocks_without_the_key']),
                (16, 2, 2, 0))
            cmd = run('pk', '--xml', 'fallacies=%s' % xml, '--csv', 'fallacies=%s' % table,
                      '--expected', 'fallacies=2')
            self.assertEqual(cmd.returncode, 0, cmd.stdout + cmd.stderr)

            cases = {
                'missing element on one block': (
                    self.pk_xml({'0001': {lang: ('10' if lang != 'ru-RU' else None)
                                          for lang in m.LANGS}, '0002': '20'}),
                    ['10', '20'], 2,
                    {'blocks_without_the_key': 1, 'ok': False}),
                'empty element on one block': (
                    self.pk_xml({'0001': {lang: ('10' if lang != 'ru-RU' else '')
                                          for lang in m.LANGS}, '0002': '20'}),
                    ['10', '20'], 2,
                    {'blocks_with_an_empty_key': 1, 'ok': False}),
                'null marker on one block': (
                    self.pk_xml({'0001': {lang: ('10' if lang != 'ru-RU' else '[]')
                                          for lang in m.LANGS}, '0002': '20'}),
                    ['10', '20'], 2,
                    {'blocks_with_the_null_marker': 1, 'ok': False}),
                'empty marker on one block': (
                    self.pk_xml({'0001': {lang: ('10' if lang != 'ru-RU' else '[""]')
                                          for lang in m.LANGS}, '0002': '20'}),
                    ['10', '20'], 2,
                    {'blocks_with_the_empty_marker': 1, 'ok': False}),
                'two keys on the languages of one entity': (
                    self.pk_xml({'0001': {lang: ('10' if lang != 'ru-RU' else '99')
                                          for lang in m.LANGS}, '0002': '20'}),
                    ['10', '20'], 2,
                    {'entities_whose_key_differs_across_languages': 1,
                     'keys_only_in_export': ['99'], 'ok': False}),
                'key in the export, absent from the CSV': (
                    self.pk_xml({'0001': '10', '0002': '30'}),
                    ['10', '20'], 2,
                    {'keys_only_in_export': ['30'], 'keys_only_in_csv': ['20'], 'ok': False}),
                'key in the CSV, absent from the export': (
                    self.pk_xml({'0001': '10', '0002': '20'}),
                    ['10', '20', '40'], 2,
                    {'keys_only_in_csv': ['40'], 'ok': False}),
                'empty key in the CSV': (
                    self.pk_xml({'0001': '10', '0002': '20'}),
                    ['10', '20', ''], 2,
                    {'empty_keys_in_csv': 1, 'ok': False}),
                'duplicate key in the CSV': (
                    self.pk_xml({'0001': '10', '0002': '20'}),
                    ['10', '20', '10'], 2,
                    {'duplicate_keys_in_csv': 1, 'ok': False}),
                'a space around the key on one block': (
                    self.pk_xml({'0001': {lang: (' 10 ' if lang == 'ru-RU' else '10')
                                          for lang in m.LANGS}, '0002': '20'}),
                    ['10', '20'], 2,
                    {'blocks_whose_key_has_edge_whitespace': 1, 'ok': False}),
                'entity count other than expected': (
                    self.pk_xml({'0001': '10', '0002': '20'}),
                    ['10', '20'], 3,
                    {'entities_match_expected_count': False, 'ok': False}),
            }
            for label, (text, key_list, expected, want) in cases.items():
                with self.subTest(label):
                    xml.write_text(text, encoding='utf-8')
                    with open(table, 'w', encoding='utf-8', newline='') as handle:
                        handle.write('PK,text_fr\r\n')
                        for key in key_list:
                            handle.write('%s,texte\r\n' % key)
                    report = m.pk_report(m.read_blocks(xml, 'Fallacy'), m.csv_keys(table, 'PK'), expected)
                    self.assertFalse(report['ok'], label)
                    for field, value in want.items():
                        self.assertEqual(report[field], value, (label, field))
                    cmd = run('pk', '--xml', 'fallacies=%s' % xml, '--csv', 'fallacies=%s' % table,
                              '--expected', 'fallacies=%d' % expected)
                    self.assertEqual(cmd.returncode, 1, label)
                    self.assertFalse(json.loads(cmd.stdout)['ok'], label)

        # The nodes without a CSV row (Scenarii), on the committed export itself: they are told from
        # the `path` column, never from the absence of the key, so a leaf that lost its key is seen.
        config = m.KEYED_TAXONOMIES['scenarii']
        keys, rows = m.csv_table(config['csv'], config['column'])
        without = m.nodes_without_a_row(rows, 'Scenario')
        self.assertEqual(without, {m.deterministic_guid('Scenario', path) for path in (
            {'0'} | {row['path'].split('.')[0] for row in rows}
            | {row['path'].rsplit('.', 1)[0] for row in rows})})
        node = m.deterministic_guid('Scenario', '1.1')
        # P24-204 (31/12) : la fiche d'une rangée porte le GUID de sa clé (`ScenarioGuid` du CSV),
        # pas celui de son chemin — seul un nœud sans rangée garde le GUID dérivé du chemin.
        leaf = next(row['guid'].strip() for row in rows if (row.get('path') or '').strip() == '1.1.1')
        self.assertEqual(leaf, 'e4d93cfd-9c3c-4beb-89cd-dd20d19c8d45', 'GUID de la rangée 1.1.1 du CSV')
        self.assertNotIn(m.deterministic_guid('Scenario', '1.1.1'),
                         m.read_blocks(config['xml'], 'Scenario'),
                         'un nœud à rangée ne porte plus le GUID de son chemin')

        def scenarii(change):
            items = m.read_blocks(config['xml'], 'Scenario')
            change(items)
            return m.pk_report(items, keys, config['entities'], rows, 'ScenarioGuid', without,
                               config['title'])

        def strip(items):
            for block in items[leaf].values():
                del block['ScenarioGuid']

        def add(items):
            items[node]['ru-RU']['ScenarioGuid'] = items[leaf]['ru-RU']['ScenarioGuid']

        self.assertTrue(scenarii(lambda items: None)['ok'])
        for label, change, want in (
                ('a leaf without a key, in every language', strip, {'blocks_without_the_key': 8}),
                ('a key on one block of a node without a row', add,
                 {'blocks_of_these_nodes_carrying_a_key': 1}),
                ('a node without a row absent from the export', lambda items: items.pop(node),
                 {'nodes_without_a_csv_row_absent_from_export': [node]})):
            with self.subTest(label):
                report = scenarii(change)
                self.assertFalse(report['ok'], label)
                for field, value in want.items():
                    self.assertEqual(report[field], value, (label, field))
        with self.assertRaises(ValueError):
            m.nodes_without_a_row([{'guid': 'x'}], 'Scenario')          # no `path`: refused, not empty

    def test_30_pk_readers_refuse_bad_input(self):
        """Wrong type, missing key column, missing file, incomplete languages, unknown
        taxonomy name: each is exit 1 with the cause on stderr, never a silent pass."""
        with tempfile.TemporaryDirectory() as raw:
            directory = pathlib.Path(raw)
            xml, table = self.pk_files(directory, {'0001': '10', '0002': '20'}, ['10', '20'])
            with self.assertRaises(ValueError):
                m.read_blocks(xml, 'Virtue')                       # a Fallacy block under Virtue
            wrong = directory / 'wrong.xml'
            wrong.write_text(self.pk_xml({'0001': '10'}, 'Rule'), encoding='utf-8')
            with self.assertRaises(ValueError):
                m.read_blocks(wrong, 'Fallacy')
            with self.assertRaises(ValueError):
                m.csv_keys(table, 'pk')                            # header is PK, not pk
            with self.assertRaises(ValueError):
                m.csv_keys(directory / 'absent.csv', 'PK')
            incomplete = directory / 'short.xml'
            text = self.pk_xml({'0001': '10', '0002': '20'})
            cut = text.index('<Entity', text.index('<Guid>%s</Guid><Language>pt-BR' % guid('0002')))
            incomplete.write_text(text[:cut] + '</SexyContentData>', encoding='utf-8')
            with self.assertRaises(ValueError):
                m.read_blocks(incomplete, 'Fallacy')
            out = run('pk', '--xml', 'fallacies=%s' % xml, '--csv', 'fallacies=%s' % table,
                      '--expected', 'fallacies=2')
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
            wrong_count = run('pk', '--xml', 'fallacies=%s' % xml, '--csv', 'fallacies=%s' % table,
                              '--expected', 'fallacies=3')
            self.assertEqual(wrong_count.returncode, 1)
            self.assertFalse(json.loads(wrong_count.stdout)['fallacies']['entities_match_expected_count'])
            bad_count = run('pk', '--expected', 'fallacies=x')
            self.assertEqual(bad_count.returncode, 1)
            self.assertIn('not an integer', bad_count.stderr)
            zero_count = run('pk', '--expected', 'fallacies=0')
            self.assertEqual(zero_count.returncode, 1)
            self.assertIn('--expected fallacies: 0 is not positive', zero_count.stderr)
            # A block written twice: refused, never read through its last element (the mutant
            # `<Pk>999</Pk><Pk>0</Pk>` passed before, the C# side reading the first one).
            doubled = directory / 'doubled.xml'
            doubled.write_text(self.pk_xml({'0001': '10', '0002': '20'}).replace(
                '<Pk>10</Pk>', '<Pk>999</Pk><Pk>10</Pk>', 1), encoding='utf-8')
            with self.assertRaises(ValueError) as doubled_error:
                m.read_blocks(doubled, 'Fallacy')
            self.assertIn('two <Pk> elements', str(doubled_error.exception))
            doubled_cmd = run('pk', '--xml', 'fallacies=%s' % doubled, '--csv', 'fallacies=%s' % table,
                              '--expected', 'fallacies=2')
            self.assertEqual(doubled_cmd.returncode, 1)
            self.assertIn('two <Pk> elements', doubled_cmd.stderr)
            bad = run('pk', '--xml', 'unknown=%s' % xml)
            self.assertEqual(bad.returncode, 1)
            self.assertIn('unknown taxonomy', bad.stderr)
            missing = run('pk', '--xml', 'fallacies=%s' % (directory / 'absent.xml'))
            self.assertEqual(missing.returncode, 1)

    def named_xml(self, rows):
        """rows: [(tail, key, French name, English name)], one block per language, each
        carrying `key`; the en-US block carries the English name, the others the French one."""
        parts = ['<?xml version="1.0" encoding="utf-8"?>', '<SexyContentData>']
        for tail, key, french, english in rows:
            for language in m.LANGS:
                parts.append('<Entity Type="Fallacy"><Guid>%s</Guid><Language>%s</Language>'
                             '<Name>%s</Name><Pk>%s</Pk></Entity>' % (
                                 guid(tail), language, english if language == 'en-US' else french, key))
        parts.append('</SexyContentData>')
        return ''.join(parts)

    def join_pair(self, directory, rows, table_rows):
        """Writes the export of `rows` and a CSV (PK,text_fr,text_en) of `table_rows`; returns
        (xml, table)."""
        xml, table = directory / 'export.xml', directory / 'taxonomy.csv'
        xml.write_text(self.named_xml(rows), encoding='utf-8')
        with open(table, 'w', encoding='utf-8', newline='') as handle:
            handle.write('PK,text_fr,text_en\r\n')
            for row in table_rows:
                handle.write('%s,%s,%s\r\n' % row)
        return xml, table

    def test_31_pk_checks_the_join_itself(self):
        """An equal set of keys says nothing about the join: two entities whose keys are
        swapped keep the set. The names of an entity (fr-FR and en-US) must be cells of the
        CSV row of its key. On the committed exports, every key shifted by one: 1317 of the
        1408 Fallacies entities and 164 of the 223 Virtues ones are named; the other 91 and 59
        are homonyms (a node whose name is also a cell of the neighbouring row). Figures
        written by hand (measured 17/12)."""
        healthy = [('0001', '10', 'Dix', 'Ten'), ('0002', '20', 'Vingt', 'Twenty')]
        swapped = [('0001', '20', 'Dix', 'Ten'), ('0002', '10', 'Vingt', 'Twenty')]
        table_rows = [('10', 'Dix', 'Ten'), ('20', 'Vingt', 'Twenty')]
        with tempfile.TemporaryDirectory() as raw:
            directory = pathlib.Path(raw)
            xml, table = self.join_pair(directory, healthy, table_rows)
            keys, rows = m.csv_table(table, 'PK')
            good = m.pk_report(m.read_blocks(xml, 'Fallacy'), keys, 2, rows)
            self.assertTrue(good['ok'])
            self.assertEqual(
                (good['join_checked'], good['names_languages_checked'],
                 good['entities_whose_names_are_in_the_row_of_another_key'],
                 good['entities_whose_names_are_in_no_csv_row']),
                (True, ['fr-FR', 'en-US'], 0, 0))
            # Without the rows the join is not checked, and the report says so.
            alone = m.pk_report(m.read_blocks(xml, 'Fallacy'), m.csv_keys(table, 'PK'), 2)
            self.assertEqual((alone['join_checked'], alone['ok']), (False, True))
            with self.assertRaises(ValueError):
                m.pk_report(m.read_blocks(xml, 'Fallacy'), keys, 2, rows[:1])

            xml, table = self.join_pair(directory, swapped, table_rows)
            crossed = m.pk_report(m.read_blocks(xml, 'Fallacy'), keys, 2, rows)
            self.assertEqual(
                (crossed['entities_whose_names_are_in_the_row_of_another_key'],
                 crossed['entities_whose_names_are_in_no_csv_row']),
                (2, 0))
            self.assertFalse(crossed['ok'])            # the set of keys is still the CSV's
            self.assertEqual(
                (crossed['keys_only_in_export'], crossed['keys_only_in_csv'], crossed['entities']),
                ([], [], 2))
            self.assertEqual(sorted(found['guid'] for found in crossed['first_entities_of_a_crossed_join']),
                             sorted([guid('0001'), guid('0002')]))
            cmd = run('pk', '--xml', 'fallacies=%s' % xml, '--csv', 'fallacies=%s' % table,
                      '--expected', 'fallacies=2')
            self.assertEqual(cmd.returncode, 1, cmd.stdout + cmd.stderr)
            self.assertEqual(
                json.loads(cmd.stdout)['fallacies']['entities_whose_names_are_in_the_row_of_another_key'], 2)

            # The CSV moved on since the export was regenerated: a name met in no row is
            # counted, never a failure.
            xml, table = self.join_pair(
                directory, healthy, [('10', 'Dix (retouché)', 'Ten'), table_rows[1]])
            keys, rows = m.csv_table(table, 'PK')
            stale = m.pk_report(m.read_blocks(xml, 'Fallacy'), keys, 2, rows)
            self.assertEqual(
                (stale['entities_whose_names_are_in_no_csv_row'],
                 stale['entities_whose_names_are_in_the_row_of_another_key'], stale['ok']), (1, 0, True))

            # The witness on the committed exports. Scenarii first: a GUID has no successor, so each
            # leaf takes the key of the next CSV row. All 167 are named (no homonym among the leaves;
            # measured 23/12).
            config = m.KEYED_TAXONOMIES['scenarii']
            keys, rows = m.csv_table(config['csv'], config['column'])
            items = m.read_blocks(config['xml'], config['type'])
            following = dict(zip(keys, keys[1:] + keys[:1]))
            without = m.nodes_without_a_row(rows, 'Scenario')
            per_entity = {guid_: {following[block['ScenarioGuid']] for block in languages.values()}
                          for guid_, languages in items.items() if 'ScenarioGuid' in languages['fr-FR']}

            def join_of(items_, per_entity_):
                """The join of the tool, the name read under the element of the taxonomy."""
                return join_report(items_, per_entity_, keys, rows, config.get('title', m.TITLE_ATTRIBUTE))

            def report_of(items_):
                """The report of the tool, the name read under the element of the taxonomy."""
                return pk_report(items_, keys, config['entities'], rows, 'ScenarioGuid', without,
                                 config.get('title', m.TITLE_ATTRIBUTE))

            crossed, nowhere, unreadable, confronted = join_of(items, per_entity)
            # The crossed joins first: the tool of 23/12 to 29/12 found no name and counted
            # none, so this assertion is red for the fact (0 against 167), not for a signature.
            self.assertEqual((len(per_entity), len(crossed), len(nowhere)), (167, 167, 0))
            self.assertEqual((len(unreadable), confronted), (0, 167))
            # Through the report, on the same shifted export: 167 crossed and the report fails.
            # Read under `Name` (the defect of 23/12 to 29/12), the join found no name and this
            # same report said ok -- a join where every key is wrong.
            keyed = {guid_ for guid_, languages in items.items() if 'ScenarioGuid' in languages['fr-FR']}
            shifted = {guid_: ({language: dict(block, ScenarioGuid=following[block['ScenarioGuid']])
                                for language, block in languages.items()} if guid_ in keyed else languages)
                       for guid_, languages in items.items()}
            shifted_report = report_of(shifted)
            self.assertEqual(
                (shifted_report['entities_whose_names_are_in_the_row_of_another_key'],
                 shifted_report['entities_whose_names_are_in_no_csv_row'], shifted_report['ok']),
                (167, 0, False))

            # The two other ones: every key plus one.
            for name, seen, homonyms in (('fallacies', 1317, 91), ('virtues', 164, 59)):
                config = m.KEYED_TAXONOMIES[name]
                keys, rows = m.csv_table(config['csv'], config['column'])
                items = m.read_blocks(config['xml'], config['type'])
                shifted, per_entity = {}, {}
                for guid_, languages in items.items():
                    shifted[guid_] = {language: dict(block, Pk=str(int(block['Pk']) + 1))
                                      for language, block in languages.items()}
                    per_entity[guid_] = {block['Pk'] for block in shifted[guid_].values()}
                crossed, nowhere, unreadable, confronted = join_report(
                    shifted, per_entity, keys, rows, config.get('title', m.TITLE_ATTRIBUTE))
                # Every entity is confronted, the homonyms too: their name is readable, it is
                # also a cell of the neighbouring row.
                self.assertEqual((len(crossed), len(nowhere), len(unreadable), confronted),
                                 (seen, 0, 0, config['entities']), name)
                self.assertEqual(seen + homonyms, config['entities'], name)

    def test_32_the_plan_states_the_key(self):
        """P23-98 (#2581, criterion 4). The figures of the plan's section on the key are those of
        `pk`; the condition it adds before the import follows from the file and from the type."""
        text = PLAN.read_text(encoding='utf-8')
        report = json.loads(run('pk').stdout)
        header, rows = plan_table(text, '### 5.4. La clé du CSV : `Pk` (MESURÉ, `pk`)')
        self.assertEqual(header, ['Fichier', 'Blocs', 'Blocs sans clé', 'Entités', 'Clés distinctes', 'Clés du CSV'])
        self.assertEqual({row[0]: [plan_number(cell) for cell in row[1:]] for row in rows}, {
            name: [report[key][field] for field in ('blocks', 'blocks_without_the_key', 'entities',
                                                    'distinct_keys_in_export', 'distinct_keys_in_csv')]
            for name, key in (('Fallacies', 'fallacies'), ('Virtues', 'virtues'))})

        # The 14 attributes of the type Fallacy in production, read by web2 on 06/12 (W2-35,
        # quoted in #2581), written by hand. As long as the type stays so, `Pk` is the one element
        # of the file the importer would drop, and the plan expects an empty list after W2-70.
        # Since P24-204 (31/12) the file also carries `Order`, which the type declares: no
        # attribute of the type is absent from the file any more.
        served_type = {'Name', 'Description', 'Example', 'Parent', 'Order', 'Original', 'Difficulty', 'Family',
                       'Subfamily', 'SubsubFamily', 'Card', 'Date', 'Author', 'Licence'}
        in_file = set(m.export_report(m.read_export(m.XML))['attributes_in_blocks'])
        self.assertEqual((in_file - served_type, served_type - in_file), ({'Pk'}, set()))
        header, rows = plan_table(text, '## 8. Ce qu\'il faut mesurer avant (W2-34), et les refus possibles')
        expected = {row[0]: row[1] for row in rows}
        self.assertEqual((expected['`content_type.export_elements_absent_from_type`'],
                          expected['`content_type.type_attributes_absent_from_export`'],
                          expected['Attribut `Pk` (`content_type.attributes`)']),
                         ('`[]`', '`[]`', 'type `String`'))
        conditions = text.split('## 10. Conditions à réunir avant tout import')[1].split('\n## ')[0]
        self.assertIn('**Le type `Fallacy` déclare `Pk`** (W2-70', conditions)

        # The size of this file: the plan said 31 cases and 17 mutants while there were 35 and 20.
        cases = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__]).countTestCases()
        for sentence in ('%d cas sur une base SQLite fictive' % cases,
                         'ses %d cas et ses %d mutants' % (cases, len(MUTANTS)),
                         '`--self-test` applique %d mutants' % len(MUTANTS)):
            self.assertIn(sentence, text)
        self.assertIn('(P23-60, #136): %d cases' % cases, __doc__)

    def test_33_the_name_is_read_under_the_element_of_its_taxonomy(self):
        """P24-191 (#2581). The Scenarii export writes the name under `Title`, the two other
        exports under `Name`. Read once for all under `Name`, the join check found no name for
        Scenarii, skipped its 167 entities and reported a join that held: the witness is
        test_31 (167 crossed after the shift, 0 before the fix). The name is now read under the
        element the taxonomy writes, and an entity whose name cannot be read is counted and
        makes the report fail."""
        measured = {'fallacies': 'Name', 'virtues': 'Name', 'scenarii': 'Title'}
        confronted = {'fallacies': 1408, 'virtues': 223, 'scenarii': 167}
        for name, config in m.KEYED_TAXONOMIES.items():
            with self.subTest(name):
                items = m.read_blocks(config['xml'], config['type'])
                self.assertEqual(config['title'], measured[name])
                other = 'Title' if config['title'] == 'Name' else 'Name'
                blocks = [block for languages in items.values() for block in languages.values()]
                self.assertTrue(all(config['title'] in block for block in blocks))
                self.assertFalse(any(other in block for block in blocks))
                keys, rows = m.csv_table(config['csv'], config['column'])
                without = (m.nodes_without_a_row(rows, config['type'])
                           if config.get('nodes_without_a_row') else frozenset())
                report = m.pk_report(items, keys, config['entities'], rows, config['element'],
                                     without, config['title'])
                self.assertEqual((report['title_element'], report['entities_whose_join_is_checked'],
                                  report['entities_whose_names_are_unreadable'],
                                  report['entities_whose_names_are_in_the_row_of_another_key'],
                                  report['ok']),
                                 (config['title'], confronted[name], 0, 0, True), name)

        healthy = [('0001', '10', 'Dix', 'Ten'), ('0002', '20', 'Vingt', 'Twenty')]
        swapped = [('0001', '20', 'Dix', 'Ten'), ('0002', '10', 'Vingt', 'Twenty')]
        table_rows = [('10', 'Dix', 'Ten'), ('20', 'Vingt', 'Twenty')]
        with tempfile.TemporaryDirectory() as raw:
            directory = pathlib.Path(raw)
            xml, table = self.join_pair(directory, healthy, table_rows)
            keys, rows = m.csv_table(table, 'PK')
            good = m.pk_report(m.read_blocks(xml, 'Fallacy'), keys, 2, rows)
            self.assertEqual((good['entities_whose_join_is_checked'],
                              good['entities_whose_names_are_unreadable'],
                              good['ok']), (2, 0, True))
            # The name read under an element the export does not carry: nothing to confront the
            # row with, every entity is unreadable and the report fails.
            wrong = m.pk_report(m.read_blocks(xml, 'Fallacy'), keys, 2, rows, 'Pk', frozenset(), 'Title')
            self.assertEqual((wrong['title_element'], wrong['entities_whose_join_is_checked'],
                              wrong['entities_whose_names_are_unreadable'], wrong['ok']),
                             ('Title', 0, 2, False))
            self.assertEqual(
                sorted(found['guid'] for found in wrong['first_entities_whose_names_are_unreadable']),
                sorted([guid('0001'), guid('0002')]))
            # An entity whose name is missing, empty or a marker: counted, and the report fails.
            for label, replacement in (('the name element is absent', ''),
                                       ('the name element is empty', '<Name></Name>'),
                                       ('the null marker', '<Name>[]</Name>'),
                                       ('the empty marker', '<Name>[""]</Name>')):
                with self.subTest(label):
                    text = self.named_xml(healthy)
                    for original in ('<Name>Dix</Name>', '<Name>Ten</Name>'):
                        text = text.replace(original, replacement)
                    path = directory / 'unreadable.xml'
                    path.write_text(text, encoding='utf-8')
                    report = m.pk_report(m.read_blocks(path, 'Fallacy'), keys, 2, rows)
                    self.assertEqual((report['entities_whose_join_is_checked'],
                                      report['entities_whose_names_are_unreadable']), (1, 1), label)
                    self.assertEqual(report['first_entities_whose_names_are_unreadable'][0]['guid'],
                                     guid('0001'), label)
                    self.assertFalse(report['ok'], label)
            # The command says so too: exit 1, and the count in its output. Both names of the
            # entity are markers: one readable name would be enough to check the join.
            text = self.named_xml(healthy)
            for original in ('<Name>Dix</Name>', '<Name>Ten</Name>'):
                text = text.replace(original, '<Name>[]</Name>')
            path = directory / 'marker.xml'
            path.write_text(text, encoding='utf-8')
            cmd = run('pk', '--xml', 'fallacies=%s' % path, '--csv', 'fallacies=%s' % table,
                      '--expected', 'fallacies=2')
            self.assertEqual(cmd.returncode, 1, cmd.stdout + cmd.stderr)
            self.assertEqual(json.loads(cmd.stdout)['fallacies']['entities_whose_names_are_unreadable'], 1)
            # A name readable in one language only is enough to check the join: crossed keys
            # are still caught.
            text = self.named_xml(swapped).replace('<Name>Ten</Name>', '')
            path = directory / 'one-language.xml'
            path.write_text(text, encoding='utf-8')
            report = m.pk_report(m.read_blocks(path, 'Fallacy'), keys, 2, rows)
            self.assertEqual((report['entities_whose_join_is_checked'],
                              report['entities_whose_names_are_unreadable'],
                              report['entities_whose_names_are_in_the_row_of_another_key']),
                             (2, 0, 2))
            self.assertFalse(report['ok'])

        # The other uses of TITLE_ATTRIBUTE -- fr_names, export_report, build_report -- read
        # the Fallacy export only: read_export refuses any other type, so `Name` is never read
        # on the `Title` of a Scenario block. The `names` statement of the `sql` command reads
        # no export: it filters on the attribute of the type it is aimed at (test_34).
        for name in ('virtues', 'scenarii'):
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    m.read_export(m.KEYED_TAXONOMIES[name]['xml'])
        self.assertEqual(run('keys', '--xml', m.KEYED_TAXONOMIES['scenarii']['xml']).returncode, 1)
        self.assertEqual(m.TITLE_ATTRIBUTE, m.KEYED_TAXONOMIES['fallacies']['title'])

    def test_34_the_names_statement_follows_the_type_aimed_at(self):
        """P24-191 (#2581). The `names` statement of the `sql` command filters on the attribute
        that carries the name of the type it is aimed at. Read once for all under `Name`, it
        asked the Scenario type for an attribute it does not carry (it writes `Title`) and
        returned nothing. The default statements (the Fallacy type) are unchanged."""
        for type_name, element in (('Scenario', 'Title'), ('Virtue', 'Name'), ('Fallacy', 'Name')):
            with self.subTest(type_name):
                statement = run('sql', 'names', '--type-name', type_name)
                self.assertEqual(statement.returncode, 0, statement.stdout + statement.stderr)
                self.assertIn("a.StaticName = '%s'" % element, statement.stdout)
                other = 'Name' if element == 'Title' else 'Title'
                self.assertNotIn("a.StaticName = '%s'" % other, statement.stdout)
        # A type no keyed taxonomy claims keeps the element of the export of application 60.
        unknown = run('sql', 'names', '--type-name', 'Nope')
        self.assertEqual(unknown.returncode, 0, unknown.stdout + unknown.stderr)
        self.assertIn("a.StaticName = 'Name'", unknown.stdout)
        # The name of the type goes into the SQL as written; the element follows its case.
        lowered = run('sql', 'names', '--type-name', 'scenario')
        self.assertEqual(lowered.returncode, 0, lowered.stdout + lowered.stderr)
        self.assertIn("ct.StaticName = 'scenario'", lowered.stdout)
        self.assertIn("a.StaticName = 'Title'", lowered.stdout)
        printed = run('sql')
        self.assertEqual((printed.returncode, printed.stdout.count(';')), (0, 6))
        self.assertIn("a.StaticName = 'Name'", printed.stdout)

    def test_26_self_test_exit_codes(self):
        """The process itself: 0 when every mutant is killed, 1 when one survives."""
        def self_test_process(environment):
            return subprocess.run([sys.executable, '-X', 'utf8', __file__, '--self-test'], capture_output=True, text=True,
                                  encoding='utf-8', env=environment)

        healthy = self_test_process(dict(os.environ))
        self.assertEqual((healthy.returncode, healthy.stderr), (0, ''), healthy.stdout)
        self.assertIn('%d/%d mutants killed' % (len(MUTANTS), len(MUTANTS)), healthy.stdout)
        blinded = self_test_process(dict(os.environ, P2360_SELF_TEST_BLIND='1'))
        self.assertEqual((blinded.returncode, blinded.stdout.count('SURVIVED')), (1, 1), blinded.stdout)


# ---------------------------------------------------------------- self-test: the mutants

def sql_mutant(old, new):
    """Change the statements the tool emits, everywhere the test and the tool read them."""
    original = m.queries

    def mutated(*args, **kwargs):
        out = original(*args, **kwargs)
        changed = collections.OrderedDict((name, text.replace(old, new)) for name, text in out.items())
        assert any(changed[name] != out[name] for name in out), 'this mutant changes no statement'
        return changed
    return mock.patch.object(m, 'queries', mutated)


def key_mutant(forced):
    """A name key that reads like another one."""
    original = m.name_key

    def mutated(value, variant):
        return original(value, forced if variant != 'exact' else variant)
    return mock.patch.object(m, 'name_key', mutated)


def lenient_reader():
    """A reader of the export that answers an empty dictionary instead of refusing."""
    original = m.read_export

    def mutated(path):
        try:
            return original(path)
        except ValueError:
            return {}
    return mock.patch.object(m, 'read_export', mutated)


def blind_compare():
    """A comparison that always says identical."""
    original = m.compare_rows

    def mutated(before, after):
        identical, result = original(before, after)
        return True, result
    return mock.patch.object(m, 'compare_rows', mutated)


def check_scope():
    rows = fixture()
    assert sorted(row['entity_id'] for row in rows['entities']) == list(range(1, 9)) + [10, 11, 12, 13, 14, 15, 16, 17]


def check_type_lookup():
    """The installed 2sxc carries the name of the type in Name, not in StaticName:
    the tool must find the type all the same, in the statements and in the report."""
    out, _lists = report(rows=fixture(type_static_name='ce2041a3-622e-428c-809a-9e0cff5648a2'))
    assert out['content_type']['type_name'] == 'Fallacy', out['content_type']
    assert out['content_type']['matched_by'] == 'Name', out['content_type']
    assert out['entities']['count'] == 16, out['entities']


def check_languages():
    out, _lists = report()
    assert out['languages']['active_languages_not_in_export'] == [], out['languages']
    assert out['languages']['active_in_zone'] == EIGHT
    assert out['languages']['other_dimension_rows_in_zone'] == 3, out['languages']


def check_detached_language():
    """The fixture with zh-CN moved out from under the culture root: the tool must
    stop counting it as a language of the zone, as 2sxc does."""
    with database() as db:
        db.execute('UPDATE TsDynDataDimension SET Parent = NULL WHERE DimensionId = 13')
        out, _lists = report(rows_from(db))
    assert out['languages']['export_languages_not_active'] == ['zh-CN'], out['languages']


def check_publication():
    out, _lists = report()
    assert out['entities']['published'] == 14 and out['entities']['unpublished'] == 2
    assert out['entities']['guids_without_one_published_entity'] == 1
    assert out['guid_key']['unpublished_entities_with_a_guid_in_the_export'] == 1, out['guid_key']


def check_keys():
    out, _lists = report()
    assert [out['name_key']['variants'][name]['shared_keys'] for name in m.VARIANTS] == [2, 3, 4]


def check_origin():
    """Read on the committed export: the derived GUIDs are only found with the byte order
    of a .NET Guid, so a GUID read the other way explains none of them. Since P24-204 they
    are derived from the CSV key (`key|<Pk>`), not from the path."""
    out = m.export_report(m.read_export(m.XML))
    origin = out['guid_origin']
    assert (len(origin['guids_kept_from_the_fixture']), origin['guids_derived_from_the_key'],
            origin['guids_taken_from_the_key_as_is'], origin['guids_of_neither_origin']) == (3, 1405, 0, []), origin


def guid_read_big_endian():
    """A derived GUID read as a big-endian integer, the way a raw MD5 is usually printed."""

    def mutated(type_name, path):
        digest = hashlib.md5(('Dnn2sxc|%s|%s' % (type_name, path)).encode('utf-8')).digest()
        return str(uuid.UUID(bytes=digest))
    return mock.patch.object(m, 'deterministic_guid', mutated)


def check_guard():
    try:
        m.assert_select('SELECT 1 AS [update]')
    except ValueError:
        return
    raise AssertionError('the guard let a keyword through')


def check_strict_reader():
    path = STATE['rows'].parent / 'twice.xml'
    path.write_text(export_xml().replace(
        '</Entity>', '</Entity><Entity Type="Fallacy"><Guid>%s</Guid><Language>fr-FR</Language>'
        '<Name>Onze</Name></Entity>' % guid('000b'), 1), encoding='utf-8')
    try:
        m.read_export(path)
    except ValueError:
        return
    raise AssertionError('the reader accepted one block twice')


def join_fixture(swapped):
    """A healthy pair (entity 0001 -> key 10, names Dix / Ten; entity 0002 -> key 20, names
    Vingt / Twenty) and its CSV, or the same pair with the two keys swapped: the set of keys
    does not change. Returns (xml text, csv text)."""
    rows = [('0001', '10', 'Dix', 'Ten'), ('0002', '20', 'Vingt', 'Twenty')]
    if swapped:
        rows = [('0001', '20', 'Dix', 'Ten'), ('0002', '10', 'Vingt', 'Twenty')]
    xml = ['<?xml version="1.0" encoding="utf-8"?><SexyContentData>']
    for tail, key, french, english in rows:
        for language in m.LANGS:
            xml.append('<Entity Type="Fallacy"><Guid>%s</Guid><Language>%s</Language><Name>%s</Name>'
                       '<Pk>%s</Pk></Entity>'
                       % (guid(tail), language, english if language == 'en-US' else french, key))
    xml.append('</SexyContentData>')
    return ''.join(xml), 'PK,text_fr,text_en\r\n10,Dix,Ten\r\n20,Vingt,Twenty\r\n'


def check_key_join():
    """Two entities whose keys are swapped keep the set of keys: the join on the names is what
    sees them, in the report and in the command."""
    root = STATE['rows'].parent
    xml, table = root / 'join.xml', root / 'join.csv'
    table.write_text(join_fixture(False)[1], encoding='utf-8', newline='')
    keys, rows = REAL_CSV_TABLE(table, 'PK')
    xml.write_text(join_fixture(False)[0], encoding='utf-8')
    healthy = m.pk_report(m.read_blocks(xml, 'Fallacy'), keys, 2, rows)
    assert healthy['ok'] and healthy['entities_whose_names_are_in_the_row_of_another_key'] == 0, healthy
    xml.write_text(join_fixture(True)[0], encoding='utf-8')
    crossed = m.pk_report(m.read_blocks(xml, 'Fallacy'), keys, 2, rows)
    assert crossed['entities_whose_names_are_in_the_row_of_another_key'] == 2, crossed
    assert crossed['ok'] is False, 'a swapped pair of keys was called ok'
    printed = []
    args = type('Args', (), {'xml': ['fallacies=%s' % xml], 'csv': ['fallacies=%s' % table],
                             'expected': ['fallacies=2']})()
    with mock.patch.object(m, 'emit', printed.append):
        code = m.command_pk(args)
    assert code == 1, 'the command passed a swapped pair of keys: %s' % printed
    report = json.loads(printed[0])['fallacies']
    assert report['entities_whose_names_are_in_the_row_of_another_key'] == 2, report


def check_title_by_taxonomy():
    """The name is read under the element the taxonomy writes: the Scenarii export holds
    `Title`, the two others `Name`. Read under another element, no name is found and the
    report fails."""
    config = m.KEYED_TAXONOMIES['scenarii']
    items = m.read_blocks(config['xml'], config['type'])
    keys, rows = REAL_CSV_TABLE(config['csv'], config['column'])
    without = m.nodes_without_a_row(rows, config['type'])
    report = REAL_PK_REPORT(items, keys, config['entities'], rows, config['element'], without,
                            config['title'])
    assert report['ok'] is True, 'the join of Scenarii could not be checked: %s' % report
    assert report['entities_whose_join_is_checked'] == 167, report
    assert report['entities_whose_names_are_unreadable'] == 0, report


def check_title_of_the_type_aimed_at():
    """The `names` statement of the `sql` command reads the name under the element of the type
    it is aimed at: `Title` for the Scenario type, `Name` for the two others. Aimed at the
    Scenario type and asking for a `Name`, the statement sees nothing."""
    for type_name, element in (('Scenario', 'Title'), ('Virtue', 'Name'), ('Fallacy', 'Name')):
        printed = []
        args = type('Args', (), {'app_id': m.APP_ID, 'type_name': type_name, 'out_dir': None,
                                 'name': 'names'})()
        with mock.patch.object(m, 'emit', printed.append):
            m.command_sql(args)
        assert printed, 'the command emitted nothing for the type %s' % type_name
        assert "a.StaticName = '%s'" % element in printed[0], printed[0]
        other = 'Name' if element == 'Title' else 'Title'
        assert "a.StaticName = '%s'" % other not in printed[0], printed[0]


def check_strict_key_reader():
    """A block written `<Pk>999</Pk><Pk>10</Pk>` is refused, not read through its last element."""
    path = STATE['rows'].parent / 'doubled.xml'
    path.write_text(join_fixture(False)[0].replace('<Pk>10</Pk>', '<Pk>999</Pk><Pk>10</Pk>', 1),
                    encoding='utf-8')
    try:
        m.read_blocks(path, 'Fallacy')
    except ValueError:
        return
    raise AssertionError('the reader took the last of two Pk elements')


# The healthy functions, taken before any mutant is applied: a detector reads its fixture
# through them, so that it tests the mutant and not the patch it runs under.
REAL_PK_REPORT = m.pk_report
REAL_CSV_TABLE = m.csv_table


def join_blind():
    """A report that receives the rows and drops them: the join is not checked."""
    def mutated(items, keys, expected_entities, rows=None, *rest):
        return REAL_PK_REPORT(items, keys, expected_entities, None, *rest)
    return mock.patch.object(m, 'pk_report', mutated)


def keys_without_rows():
    """A CSV read that returns the keys without their rows: the command can no longer check
    the join."""
    return mock.patch.object(
        m, 'csv_table', lambda path, column: (REAL_CSV_TABLE(path, column)[0], None))


def scenarii_name_read_as_elsewhere():
    """The Scenarii export read under the element of the other taxonomies (`Name` for a
    `Title`): no name is found."""
    return mock.patch.dict(m.KEYED_TAXONOMIES['scenarii'], {'title': 'Name'})


def lenient_key_reader():
    """A block reader that keeps the last of two elements of the same name."""
    return mock.patch.object(
        m, 'block_of', lambda node, language, guid: {child.tag: child.text for child in node})


def check_compare():
    before, after = fixture(), fixture()
    after['names'].append(dict(after['names'][0], name='Autre nom'))
    identical, _result = m.compare_rows(before, after)
    assert identical is False, 'the comparison called two different rowsets identical'


def check_missing_columns():
    """A required column absent from a row must be refused by name, not only fail later."""
    rows = fixture()
    row = dict.fromkeys(m.REQUIRED_COLUMNS['names'], 'synthetic')
    del row['dimension']
    rows['names'] = [row]
    try:
        m.check_columns('names', rows['names'])
    except ValueError as exc:
        assert str(exc) == 'names, row 1: missing column(s) dimension', str(exc)
        return
    raise AssertionError('the missing dimension column was accepted')


def nothing():
    pass


MUTANTS = [
    ('deleted entities kept in the scope', lambda: sql_mutant(' AND e.TransDeletedId IS NULL', ''), check_scope),
    ('deleted content types kept in the scope', lambda: sql_mutant(' AND ct.TransDeletedId IS NULL', ''),
     check_scope),
    ('application filter dropped', lambda: sql_mutant('ct.AppId = 60 AND ', ''), check_scope),
    ('dimensions of another zone counted',
     lambda: sql_mutant('ZoneId AS zone_id,', '0 AS zone_id,'), check_languages),
    ('every dimension row taken for a language',
     lambda: sql_mutant('p.SystemKey AS parent_key', "'Culture' AS parent_key"), check_detached_language),
    ('every entity read as published', lambda: sql_mutant('e.IsPublished AS is_published', '1 AS is_published'),
     check_publication),
    ('publication state ignored on the GUID key',
     lambda: mock.patch.object(m, 'unpublished_among', lambda by_guid, guids: 0), check_publication),
    ('case folding ignored by the casefold key', lambda: key_mutant('exact'), check_keys),
    ('apostrophes and spaces not unified by the loose key', lambda: key_mutant('casefold'), check_keys),
    ('export names dropped', lambda: mock.patch.object(m, 'fr_names', lambda items: dict.fromkeys(items, '')),
     check_keys),
    ('derived GUIDs read in the other byte order', guid_read_big_endian, check_origin),
    ('SELECT-only guard blinded', lambda: mock.patch.object(m, 'FORBIDDEN', re.compile(r'(?!)')), check_guard),
    ('missing-column guard blinded',
     lambda: mock.patch.object(m, 'check_columns', lambda name, rows: None), check_missing_columns),
    ('export reader made lenient', lenient_reader, check_strict_reader),
    ('comparison made blind', blind_compare, check_compare),
    ('the key join not checked', join_blind, check_key_join),
    ('the keys of the CSV read without their rows', keys_without_rows, check_key_join),
    ('the name of Scenarii read under the element of the other taxonomies',
     scenarii_name_read_as_elsewhere, check_title_by_taxonomy),
    ('the element of the type aimed at not read by the `names` statement',
     lambda: mock.patch.object(m, 'title_element_of', lambda type_name: m.TITLE_ATTRIBUTE),
     check_title_of_the_type_aimed_at),
    ('the key reader made lenient (the last of two elements wins)', lenient_key_reader,
     check_strict_key_reader),
    ('the type looked for by StaticName only',
     lambda: mock.patch.object(m, 'type_matches',
                                lambda entry, name: entry['static_name'].casefold() == name.casefold()),
     check_type_lookup),
    ('the Name column not read in the SQL', lambda: sql_mutant(" OR ct.Name = 'Fallacy'", ''),
     check_type_lookup),
]


def self_test():
    """Every mutant must be killed by its detector. Every detector must pass first on the
    healthy tool (a detector that never passes would kill anything and prove nothing)."""
    class Holder(Shared, unittest.TestCase):
        pass

    Holder.setUpClass()
    blind = os.environ.get('P2360_SELF_TEST_BLIND')
    try:
        survived, broken = [], []
        for label, make, detector in MUTANTS:
            if blind and detector is check_guard:
                detector = nothing            # the process must then exit 1
            try:
                detector()                   # witness, on the healthy tool
            except Exception as exc:         # the detector itself is broken
                broken.append((label, repr(exc)))
                continue
            patcher = make()
            with patcher if hasattr(patcher, '__enter__') else contextlib.nullcontext():
                try:
                    detector()
                except Exception:
                    continue
                survived.append(label)
        for label, exc in broken:
            print('DETECTOR BROKEN: %s: %s' % (label, exc))
        for label in survived:
            print('SURVIVED: %s' % label)
        killed = len(MUTANTS) - len(survived) - len(broken)
        print('%d/%d mutants killed' % (killed, len(MUTANTS)))
        return 0 if not survived and not broken else 1
    finally:
        Holder.tearDownClass()


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        sys.exit(self_test())
    unittest.main(verbosity=2)
