#!/usr/bin/env python3
"""Read the shape of the 13 content types of 2sxc application 60 (P23-69, #2457).

This program opens no database connection and reads no connection string.
It prints SELECT statements; an authorised operator runs them and saves one
JSON object per output line (JSONL) in files named <query>.jsonl.

  sql --only columns          the columns actually present on the EAV tables.
                              Run this ONE first: the next step needs its output.
  sql --columns-json F        every other query, generated ONLY from the columns
                              that F lists. A missing column is a refusal that
                              names it; nothing is guessed from a historical name.
  report --dir D              the schema document, read from the rowsets in D.
  --self-test                 a synthetic database, and four mutants.

WHAT THE REPORT ANSWERS, and what it refuses to answer

  - per type of the application: its id, name, static name, live attribute count
    and live entity count. Types and entities flagged deleted are left out and
    the report says how many were left out, so a zero cannot be read as "none".
  - per type, its fields: static name, type, sort order, title flag, and whether
    the field carries translated values (a value with a dimension row), with the
    number of distinct dimensions seen. No value is ever printed.
  - for a relation field (attribute type `Entity`): the types its values point
    to, with the number of distinct entities reached. Two readings are printed:
    how many values the field holds, and how many of them joined an entity. When
    values exist and none joins, the report says JOIN AT ZERO and exits 1: the
    value format is then not the one assumed, and that is not an absence.
  - the declared languages: the dimensions of the zone, with their culture codes
    and their active flag.

  It does NOT say which language a translated value is in beyond the dimension
  it is attached to, and it does NOT read any content value.

THE COLUMN GATE. TsDynDataAttribute attaches to its type through `ContentTypeId`
(the EAV historical naming, measured 2026-10-30). A base that carried
`AttributeSetId` instead would silently return nothing. So the tool refuses to
emit an attribute query when the columns rowset does not list `ContentTypeId`,
and it names `AttributeSetId` when that is what it saw. The refusal is exercised
by the two mutants of `--self-test` that rename the column.

EXIT CODES. sql: 0, 2 when a required column is missing, 1 on an unreadable
input. report: 0 document printed, 1 inconsistent input or a join at zero,
2 nothing to read. --self-test: 0 all mutants caught, 1 one survived.

Execution condition: no artefact, no database server, no network. The self-test
plays the statements on an in-memory SQLite database built here, with the same
text as for SQL Server except four scalar expressions (DIALECTS). The T-SQL
syntax itself is NOT executed: no SQL Server is reachable offline.
"""
import argparse
import collections
import json
import pathlib
import sqlite3
import sys

APP_ID = 60

EAV_TABLES = (
    'TsDynDataContentType',
    'TsDynDataAttribute',
    'TsDynDataEntity',
    'TsDynDataValue',
    'TsDynDataValueDimension',
    'TsDynDataDimension',
)

# Columns each query needs. The gate refuses the query when one is absent from
# the columns rowset; it never falls back to another spelling.
REQUIRED = {
    'types': {'TsDynDataContentType': ('ContentTypeId', 'StaticName', 'Name', 'AppId', 'TransDeletedId'),
              'TsDynDataEntity': ('ContentTypeId', 'TransDeletedId')},
    'attributes': {'TsDynDataContentType': ('ContentTypeId', 'AppId', 'TransDeletedId'),
                   'TsDynDataAttribute': ('AttributeId', 'StaticName', 'Type', 'SortOrder', 'IsTitle',
                                          'ContentTypeId', 'TransDeletedId')},
    'translations': {'TsDynDataAttribute': ('AttributeId', 'Type', 'ContentTypeId'),
                     'TsDynDataEntity': ('EntityId', 'TransDeletedId'),
                     'TsDynDataValue': ('ValueId', 'EntityId', 'AttributeId'),
                     'TsDynDataValueDimension': ('ValueId', 'DimensionId')},
    'relations': {'TsDynDataAttribute': ('AttributeId', 'Type', 'StaticName', 'ContentTypeId'),
                  'TsDynDataEntity': ('EntityId', 'EntityGuid', 'ContentTypeId'),
                  'TsDynDataValue': ('EntityId', 'AttributeId', 'Value'),
                  'TsDynDataContentType': ('ContentTypeId', 'Name')},
    'valueshape': {'TsDynDataAttribute': ('AttributeId', 'Type', 'StaticName', 'ContentTypeId'),
                   'TsDynDataValue': ('AttributeId', 'Value')},
    'dimensions': {'TsDynDataDimension': ('DimensionId', 'ZoneId', 'Name', 'CultureCode', 'Active')},
}

# SQL Server and the SQLite witness share every join, filter and GROUP BY. Only
# these scalar expressions differ.
DIALECTS = {
    'tsql': {'guid': 'CONVERT(nvarchar(64), e.EntityGuid)',
             'len': 'LEN(v.Value)'},
    'sqlite': {'guid': 'e.EntityGuid',
               'len': 'length(v.Value)'},
}


class Refusal(Exception):
    """A required column is absent: the query is not emitted."""


# --------------------------------------------------------------------------- sql

def query_columns(dialect='tsql'):
    names = ', '.join("'%s'" % t for t in EAV_TABLES)
    if dialect == 'sqlite':
        # The witness reads SQLite's own catalogue; the shape it returns is the
        # same one INFORMATION_SCHEMA.COLUMNS returns for SQL Server.
        return (
            "SELECT m.name AS table_name, p.name AS column_name, p.type AS data_type,\n"
            "       p.cid + 1 AS ordinal, CASE WHEN p.\"notnull\" = 0 THEN 'YES' ELSE 'NO' END AS is_nullable\n"
            "FROM sqlite_master m JOIN pragma_table_info(m.name) p\n"
            "WHERE m.type = 'table' AND m.name IN (%s)\n"
            "ORDER BY m.name, p.cid" % names)
    return (
        "SELECT TABLE_NAME AS table_name, COLUMN_NAME AS column_name, DATA_TYPE AS data_type,\n"
        "       ORDINAL_POSITION AS ordinal, IS_NULLABLE AS is_nullable\n"
        "FROM INFORMATION_SCHEMA.COLUMNS\n"
        "WHERE TABLE_NAME IN (%s)\n"
        "ORDER BY TABLE_NAME, ORDINAL_POSITION" % names)


def query_types(app=APP_ID):
    return (
        "SELECT ct.ContentTypeId AS type_id, ct.Name AS type_name, ct.StaticName AS static_name,\n"
        "       ct.TransDeletedId AS deleted_id,\n"
        "       (SELECT COUNT(*) FROM TsDynDataEntity e\n"
        "         WHERE e.ContentTypeId = ct.ContentTypeId AND e.AppId = ct.AppId\n"
        "           AND e.TransDeletedId IS NULL) AS entities\n"
        "FROM TsDynDataContentType ct\n"
        "WHERE ct.AppId = %d\n"
        "ORDER BY ct.Name" % app)


def query_attributes(app=APP_ID):
    return (
        "SELECT ct.ContentTypeId AS type_id, ct.Name AS type_name,\n"
        "       a.AttributeId AS attribute_id, a.StaticName AS attribute_name, a.Type AS attribute_type,\n"
        "       a.SortOrder AS sort_order, a.IsTitle AS is_title, a.TransDeletedId AS deleted_id\n"
        "FROM TsDynDataContentType ct\n"
        "LEFT JOIN TsDynDataAttribute a ON a.ContentTypeId = ct.ContentTypeId\n"
        "WHERE ct.AppId = %d AND ct.TransDeletedId IS NULL\n"
        "ORDER BY ct.Name, a.SortOrder, a.StaticName" % app)


def query_translations():
    return (
        "SELECT a.ContentTypeId AS type_id, a.StaticName AS attribute_name,\n"
        "       COUNT(*) AS translated_values, COUNT(DISTINCT vd.DimensionId) AS dimensions\n"
        "FROM TsDynDataValueDimension vd\n"
        "JOIN TsDynDataValue v ON v.ValueId = vd.ValueId\n"
        "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId\n"
        "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId AND e.TransDeletedId IS NULL\n"
        "GROUP BY a.ContentTypeId, a.StaticName\n"
        "ORDER BY a.ContentTypeId, a.StaticName")


def query_relations(dialect='tsql'):
    expr = DIALECTS[dialect]['guid']
    return (
        "SELECT a.ContentTypeId AS owner_type_id, a.StaticName AS attribute_name,\n"
        "       t.ContentTypeId AS target_type_id, t.Name AS target_type_name,\n"
        "       COUNT(DISTINCT e.EntityId) AS entities\n"
        "FROM TsDynDataValue v\n"
        "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId AND a.Type = 'Entity'\n"
        "JOIN TsDynDataEntity e ON %s = v.Value AND e.TransDeletedId IS NULL\n"
        "JOIN TsDynDataContentType t ON t.ContentTypeId = e.ContentTypeId\n"
        "GROUP BY a.ContentTypeId, a.StaticName, t.ContentTypeId, t.Name\n"
        "ORDER BY a.ContentTypeId, a.StaticName, t.Name" % expr)


def query_valueshape(dialect='tsql'):
    length = DIALECTS[dialect]['len']
    return (
        "SELECT a.ContentTypeId AS owner_type_id, a.StaticName AS attribute_name,\n"
        "       COUNT(*) AS n_values,\n"
        "       SUM(CASE WHEN %s = 36 THEN 1 ELSE 0 END) AS guide_shaped\n"
        "FROM TsDynDataValue v\n"
        "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId AND a.Type = 'Entity'\n"
        "GROUP BY a.ContentTypeId, a.StaticName\n"
        "ORDER BY a.ContentTypeId, a.StaticName" % length)


def query_dimensions():
    return (
        "SELECT DimensionId AS dimension_id, ZoneId AS zone_id, Name AS name,\n"
        "       CultureCode AS culture_code, Active AS active\n"
        "FROM TsDynDataDimension\n"
        "ORDER BY DimensionId")


QUERIES = ('types', 'attributes', 'translations', 'relations', 'valueshape', 'dimensions')


def columns_by_table(rows):
    out = collections.defaultdict(set)
    for r in rows:
        out[r['table_name']].add(r['column_name'])
    return out


def gate(name, seen):
    """Refuse to emit a query whose required columns are not in the rowset."""
    missing = []
    for table, cols in REQUIRED[name].items():
        present = seen.get(table)
        if present is None:
            missing.append('%s (table absente)' % table)
            continue
        for c in cols:
            if c not in present:
                extra = ''
                if c == 'ContentTypeId' and 'AttributeSetId' in present:
                    extra = " -- vu: 'AttributeSetId' (nommage EAV historique): ne pas s'y rattacher"
                missing.append('%s.%s%s' % (table, c, extra))
    if missing:
        raise Refusal("colonne(s) requise(s) absente(s) pour «%s» : %s" % (name, ', '.join(missing)))


def emit(only, seen, dialect):
    names = [only] if only else list(QUERIES)
    out = []
    for name in names:
        if name == 'types':
            gate('types', seen)
            out.append((name, query_types()))
        elif name == 'attributes':
            gate('attributes', seen)
            out.append((name, query_attributes()))
        elif name == 'translations':
            gate('translations', seen)
            out.append((name, query_translations()))
        elif name == 'relations':
            gate('relations', seen)
            out.append((name, query_relations(dialect)))
        elif name == 'valueshape':
            gate('valueshape', seen)
            out.append((name, query_valueshape(dialect)))
        elif name == 'dimensions':
            gate('dimensions', seen)
            out.append((name, query_dimensions()))
        else:
            raise Refusal('requete inconnue: %s' % name)
    return out


# ------------------------------------------------------------------------ report

def read_jsonl(path):
    rows = []
    with path.open(encoding='utf-8') as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError as exc:
                raise SystemExit('%s:%d : JSON invalide (%s)' % (path, n, exc))
    return rows


def load_sets(directory):
    d = pathlib.Path(directory)
    if not d.is_dir():
        raise SystemExit('repertoire introuvable: %s' % d)
    sets = {}
    for name in ('columns',) + QUERIES:
        p = d / ('%s.jsonl' % name)
        sets[name] = read_jsonl(p) if p.is_file() else None
    return sets


def build_report(sets):
    """The schema document. Attributes are attached by ContentTypeId -- the
    column the base really carries; a base spelling it otherwise is refused by
    the column gate of `emit`, never silently re-keyed here."""
    lines = []
    seen = columns_by_table(sets['columns'] or [])
    for table in EAV_TABLES:
        cols = sorted(seen.get(table) or [])
        state = 'vue' if cols else 'ABSENTE du relevé'
        lines.append('== %s : %s ==' % (table, state))
        if cols:
            lines.append('   ' + ', '.join(cols))
    if 'AttributeSetId' in (seen.get('TsDynDataAttribute') or set()):
        lines.append("   ⚠ TsDynDataAttribute porte 'AttributeSetId': c'est le nommage EAV "
                     "historique, l'attache se fait par ContentTypeId.")

    types = sets['types'] or []
    live = [t for t in types if not t.get('deleted_id')]
    removed = len(types) - len(live)
    lines.append('')
    lines.append('== types de l\'application %d : %d vivant(s), %d supprime(s) ecarte(s) =='
                 % (APP_ID, len(live), removed))
    by_id = {}
    for t in live:
        by_id[t['type_id']] = t

    attrs = collections.defaultdict(list)
    deleted_attrs = 0
    for a in sets['attributes'] or []:
        if a.get('attribute_id') is None:
            continue
        if a.get('deleted_id'):
            deleted_attrs += 1
            continue
        if a.get('type_id') in by_id:
            attrs[a['type_id']].append(a)

    trans = collections.defaultdict(dict)
    for t in sets['translations'] or []:
        trans[t['type_id']][t['attribute_name']] = t

    rel = collections.defaultdict(list)
    for r in sets['relations'] or []:
        rel[(r['owner_type_id'], r['attribute_name'])].append(r)

    shape = {}
    for s in sets['valueshape'] or []:
        shape[(s['owner_type_id'], s['attribute_name'])] = s

    problems = []
    for tid in sorted(by_id, key=lambda i: (by_id[i]['type_name'] or '').lower()):
        t = by_id[tid]
        fields = sorted(attrs[tid], key=lambda a: (a.get('sort_order') if a.get('sort_order') is not None else -1,
                                                   a['attribute_name']))
        lines.append('')
        lines.append('-- %s (id %s, statique %s) : %d champ(s) vivant(s), %s entite(s) vivante(s)'
                     % (t['type_name'], tid, t['static_name'], len(fields), t.get('entities')))
        for a in fields:
            marks = []
            if a.get('is_title'):
                marks.append('titre')
            tr = trans.get(tid, {}).get(a['attribute_name'])
            if tr:
                marks.append('traduit: %d valeur(s) sur %d dimension(s)'
                             % (tr['translated_values'], tr['dimensions']))
            if a['attribute_type'] == 'Entity':
                targets = rel.get((tid, a['attribute_name']), [])
                sh = shape.get((tid, a['attribute_name']))
                nvals = sh['n_values'] if sh else None
                if targets:
                    marks.append('relation -> ' + ', '.join(
                        '%s (id %s), %s entite(s)' % (x['target_type_name'], x['target_type_id'], x['entities'])
                        for x in targets))
                elif nvals:
                    marks.append('relation NON RESOLUE : %s valeur(s), aucune jointure' % nvals)
                    problems.append('%s.%s : %s valeur(s) et 0 jointure'
                                    % (t['type_name'], a['attribute_name'], nvals))
                else:
                    marks.append('relation, aucune valeur')
            lines.append('   %-24s %-10s ordre %-3s %s'
                         % (a['attribute_name'], a['attribute_type'],
                            a.get('sort_order'), ' · '.join(marks) if marks else ''))
    if deleted_attrs:
        lines.append('')
        lines.append('   (%d champ(s) supprime(s) ecarte(s))' % deleted_attrs)

    dims = sets['dimensions'] or []
    lines.append('')
    lines.append('== langues declarees : %d dimension(s) ==' % len(dims))
    for d in dims:
        lines.append('   id %-3s zone %-3s %-10s %-8s %s'
                     % (d['dimension_id'], d['zone_id'], d['culture_code'] or '-', d['name'],
                        'active' if d['active'] else 'inactive'))

    lines.append('')
    if problems:
        lines.append('PROBLEME (jointure a zero, ce n\'est pas une absence) :')
        for p in problems:
            lines.append('   - ' + p)
        lines.append('RESULTAT: 1')
        return '\n'.join(lines), 1
    lines.append('RESULTAT: 0')
    return '\n'.join(lines), 0


# ---------------------------------------------------------------------- self-test

FIXTURE_SQL = """
CREATE TABLE TsDynDataApp (AppId INTEGER, Name TEXT);
CREATE TABLE TsDynDataContentType (
    ContentTypeId INTEGER PRIMARY KEY, StaticName TEXT, Name TEXT, AppId INTEGER,
    TransDeletedId INTEGER);
CREATE TABLE TsDynDataAttribute (
    AttributeId INTEGER PRIMARY KEY, StaticName TEXT, Type TEXT, SortOrder INTEGER,
    IsTitle INTEGER, ContentTypeId INTEGER, AttributeSetId INTEGER, TransDeletedId INTEGER);
CREATE TABLE TsDynDataEntity (
    EntityId INTEGER PRIMARY KEY, EntityGuid TEXT, ContentTypeId INTEGER, AppId INTEGER,
    IsPublished INTEGER, KeyNumber TEXT, TransDeletedId INTEGER);
CREATE TABLE TsDynDataValue (
    ValueId INTEGER PRIMARY KEY, EntityId INTEGER, AttributeId INTEGER, Value TEXT);
CREATE TABLE TsDynDataValueDimension (
    ValueId INTEGER, DimensionId INTEGER, ReadOnly INTEGER);
CREATE TABLE TsDynDataDimension (
    DimensionId INTEGER PRIMARY KEY, ZoneId INTEGER, Name TEXT, CultureCode TEXT, Active INTEGER);
"""

# 377 Game Rule (3 champs, 1 entite), 376 Fallacy (2 champs dont une relation, 2 entites),
# 380 Scenario (0 champ, 0 entite), 999 Old (supprime), 61 autre application.
FIXTURE_DATA = [
    "INSERT INTO TsDynDataContentType VALUES (377,'a9d3420a','Game Rule',60,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (376,'fallacy-guid','Fallacy',60,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (380,'scenario-guid','Scenario',60,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (999,'old-guid','Old',60,7)",
    "INSERT INTO TsDynDataContentType VALUES (500,'other-guid','Fallacy',61,NULL)",
    # AttributeSetId is deliberately different from ContentTypeId: a join on it is blind.
    "INSERT INTO TsDynDataAttribute VALUES (10,'Parent','Entity',0,0,376,900,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (11,'Name','String',1,1,376,901,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (12,'Title','String',0,1,377,902,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (13,'Summary','String',1,0,377,903,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (14,'MinNbPlayers','Number',2,0,377,904,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (15,'Ghost','String',0,0,376,905,3)",
    "INSERT INTO TsDynDataEntity VALUES (1,'00000000-0000-0000-0000-000000000001',376,60,1,'k1',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (2,'00000000-0000-0000-0000-000000000002',376,60,1,'k2',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (3,'00000000-0000-0000-0000-000000000003',377,60,1,'k3',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (4,'00000000-0000-0000-0000-000000000004',999,60,1,'k4',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (5,'00000000-0000-0000-0000-000000000005',376,60,1,'k5',9)",
    "INSERT INTO TsDynDataEntity VALUES (6,'00000000-0000-0000-0000-000000000006',376,61,1,'k6',NULL)",
    # values: Name base (fr), Name + dimension 7 (en) once, Parent -> entity 3 twice
    "INSERT INTO TsDynDataValue VALUES (100,1,11,'Sofisme')",
    "INSERT INTO TsDynDataValue VALUES (101,2,11,'Sofisme')",
    "INSERT INTO TsDynDataValue VALUES (102,1,11,'Fallacy')",
    "INSERT INTO TsDynDataValueDimension VALUES (102,7,0)",
    "INSERT INTO TsDynDataValue VALUES (200,1,10,'00000000-0000-0000-0000-000000000003')",
    "INSERT INTO TsDynDataValue VALUES (201,2,10,'00000000-0000-0000-0000-000000000003')",
    "INSERT INTO TsDynDataDimension VALUES (6,3,'fr-FR','fr-FR',1)",
    "INSERT INTO TsDynDataDimension VALUES (7,3,'en-US','en-US',1)",
]


def build_fixture():
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.executescript(FIXTURE_SQL)
    for stmt in FIXTURE_DATA:
        db.execute(stmt)
    db.commit()
    return db


def play(db, sql):
    return [dict(r) for r in db.execute(sql)]


def fixture_sets():
    db = build_fixture()
    sets = {
        'columns': play(db, query_columns('sqlite')),
        'types': play(db, query_types()),
        'attributes': play(db, query_attributes()),
        'translations': play(db, query_translations()),
        'relations': play(db, query_relations('sqlite')),
        'valueshape': play(db, query_valueshape('sqlite')),
        'dimensions': play(db, query_dimensions()),
    }
    return db, sets


def self_test():
    checks = []

    def check(label, ok, detail=''):
        checks.append((label, bool(ok), detail))

    db, sets = fixture_sets()

    cols = columns_by_table(sets['columns'])
    check('colonnes lues : AttributeSetId ET ContentTypeId sur TsDynDataAttribute',
          {'AttributeSetId', 'ContentTypeId'} <= cols['TsDynDataAttribute'],
          sorted(cols['TsDynDataAttribute']))

    # 1. the healthy document
    text, code = build_report(sets)
    check('sain : code 0', code == 0, text.splitlines()[-1] if text else '')
    check('sain : 3 types vivants de l\'app 60 (999 supprime et 61 ecartes)',
          "3 vivant(s), 1 supprime(s) ecarte(s)" in text)
    check('sain : Fallacy 2 champs vivants (Ghost supprime ecarte), 2 entites',
          'Fallacy (id 376' in text and '2 champ(s) vivant(s), 2 entite(s) vivante(s)' in text)
    section = text[text.index('-- Fallacy'):]
    section = section[:section.index('-- ', 3)] if '-- ' in section[3:] else section
    check('sain : ordre du document = SortOrder (Parent puis Name)',
          section.index('Parent') < section.index('Name'), section)
    check('sain : champ multilingue rendu (Name, 1 valeur sur 1 dimension)',
          'Name' in text and 'traduit: 1 valeur(s) sur 1 dimension(s)' in text)
    check('sain : relation Parent -> Game Rule (id 377), 1 entite',
          'relation -> Game Rule (id 377), 1 entite(s)' in text)
    check('sain : langues declarees fr-FR et en-US',
          'fr-FR' in text and 'en-US' in text and '2 dimension(s)' in text)
    check('sain : la note nomme AttributeSetId sans s\'y rattacher',
          "nommage EAV historique" in text)

    # 2. mutant A -- attach by AttributeSetId (the historical mis-naming). The
    # rows carry AttributeSetId under the key the report reads, so every type
    # reads as having no field at all.
    if 'AttributeSetId' in cols['TsDynDataAttribute']:
        sets_a = dict(sets)
        sets_a['attributes'] = play(
            db, "SELECT a.AttributeSetId AS type_id, a.AttributeId AS attribute_id, "
                "a.StaticName AS attribute_name, a.Type AS attribute_type, "
                "a.SortOrder AS sort_order, a.IsTitle AS is_title, a.TransDeletedId AS deleted_id "
                "FROM TsDynDataAttribute a")
        text_a, _ = build_report(sets_a)
        check('mutant A (attache par AttributeSetId) : rougit -- aucun champ rendu',
              '0 champ(s) vivant(s)' in text_a, 'champs: ' + str(text_a.count('ordre ')))

    # 3. mutant B -- deleted types counted
    sets_b = dict(sets)
    sets_b['types'] = play(db, "SELECT ct.ContentTypeId AS type_id, ct.Name AS type_name, "
                               "ct.StaticName AS static_name, ct.TransDeletedId AS deleted_id, "
                               "(SELECT COUNT(*) FROM TsDynDataEntity e WHERE e.ContentTypeId = ct.ContentTypeId "
                               " AND e.TransDeletedId IS NULL) AS entities "
                               "FROM TsDynDataContentType ct WHERE ct.AppId = 60 ORDER BY ct.Name")
    # the guard lives in build_report: it filters on deleted_id, so a mutant that
    # clears the flag is what reddens; here we clear it.
    sets_b['types'] = [dict(t, deleted_id=None) for t in sets_b['types']]
    text_b, code_b = build_report(sets_b)
    check('mutant B (type supprime compte comme vivant) : rougit',
          "4 vivant(s), 0 supprime(s)" in text_b)

    # 4. mutant C -- relation joined on EntityId instead of EntityGuid
    rows_c = play(db, "SELECT a.ContentTypeId AS owner_type_id, a.StaticName AS attribute_name, "
                      "t.ContentTypeId AS target_type_id, t.Name AS target_type_name, "
                      "COUNT(DISTINCT e.EntityId) AS entities "
                      "FROM TsDynDataValue v "
                      "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId AND a.Type = 'Entity' "
                      "JOIN TsDynDataEntity e ON e.EntityId = v.Value AND e.TransDeletedId IS NULL "
                      "JOIN TsDynDataContentType t ON t.ContentTypeId = e.ContentTypeId "
                      "GROUP BY a.ContentTypeId, a.StaticName, t.ContentTypeId, t.Name")
    sets_c = dict(sets)
    sets_c['relations'] = rows_c
    text_c, code_c = build_report(sets_c)
    check('mutant C (jointure sur EntityId) : rougit a la jointure a zero',
          code_c == 1 and 'NON RESOLUE' in text_c and 'RESULTAT: 1' in text_c)

    # 5. mutant D -- dimension rows ignored: a translated value reads as base
    sets_d = dict(sets)
    sets_d['translations'] = []
    text_d, code_d = build_report(sets_d)
    check('mutant D (dimensions ignorees) : le champ multilingue disparait',
          'traduit:' not in text_d)

    # 6. the column gate
    seen_ok = cols
    try:
        gate('attributes', seen_ok)
        gate_ok = True
    except Refusal:
        gate_ok = False
    check('porte : passe quand ContentTypeId est vu', gate_ok)

    seen_renamed = {k: (set(v) - {'ContentTypeId'}) | {'AttributeSetId'} for k, v in cols.items()}
    try:
        gate('attributes', seen_renamed)
        gate_refused, gate_msg = False, ''
    except Refusal as exc:
        gate_refused, gate_msg = True, str(exc)
    check('mutant E (ContentTypeId renomme en AttributeSetId) : la porte refuse et nomme la colonne',
          gate_refused and 'ContentTypeId' in gate_msg and 'AttributeSetId' in gate_msg, gate_msg)

    # 7. exit of the gate on a complete rowset
    try:
        emitted = emit(None, seen_ok, 'tsql')
        check('emission : 6 requetes', [n for n, _ in emitted] == list(QUERIES), [n for n, _ in emitted])
        check('emission : chaque requete est un SELECT',
              all(sql.lstrip().upper().startswith('SELECT') for _, sql in emitted))
    except Refusal as exc:
        check('emission : 6 requetes', False, str(exc))

    # 8. the command line itself: exit codes are only what a process returns
    import subprocess
    import tempfile

    def run_cli(*argv):
        p = subprocess.run([sys.executable, '-I', str(pathlib.Path(__file__).resolve()), *argv],
                           capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr

    with tempfile.TemporaryDirectory(prefix='p2369-') as tmp:
        tdir = pathlib.Path(tmp)
        for name, rows in sets.items():
            with (tdir / ('%s.jsonl' % name)).open('w', encoding='utf-8') as fh:
                for r in rows:
                    fh.write(json.dumps(r) + '\n')
        bad = [dict(r, column_name='AttributeSetId')
               if (r['table_name'] == 'TsDynDataAttribute' and r['column_name'] == 'ContentTypeId')
               else r for r in sets['columns']]
        with (tdir / 'columns-bad.jsonl').open('w', encoding='utf-8') as fh:
            for r in bad:
                fh.write(json.dumps(r) + '\n')

        rc, out, _ = run_cli('sql', '--only', 'columns')
        check('CLI sql --only columns : code 0 et un SELECT',
              rc == 0 and out.startswith('-- columns') and 'INFORMATION_SCHEMA.COLUMNS' in out)

        rc, out, err = run_cli('sql', '--columns-json', str(tdir / 'columns.jsonl'))
        check('CLI sql --columns-json : code 0 et 6 requetes',
              rc == 0 and out.count('-- ') == 6, (rc, out.count('-- ')))

        rc, out, err = run_cli('sql', '--columns-json', str(tdir / 'columns-bad.jsonl'))
        check('CLI colonnes renommees : code 2, refus nomme ContentTypeId et AttributeSetId',
              rc == 2 and 'ContentTypeId' in err and 'AttributeSetId' in err, (rc, err.strip()[:120]))

        rc, out, err = run_cli('sql')
        check('CLI sql sans --columns-json : code 2 (les autres requetes ne se devinent pas)',
              rc == 2 and 'columns-json' in err, (rc, err.strip()[:120]))

        rc, out, err = run_cli('report', '--dir', str(tdir))
        check('CLI report : code 0 et RESULTAT: 0', rc == 0 and 'RESULTAT: 0' in out, (rc, out[-80:]))

        (tdir / 'attributes.jsonl').replace(tdir / 'attributes.moved')
        rc, out, err = run_cli('report', '--dir', str(tdir))
        check('CLI report sans attributes.jsonl : code 2, refus nomme',
              rc == 2 and 'attributes.jsonl' in err, (rc, err.strip()[:120]))

    failed = [c for c in checks if not c[1]]
    for label, ok, detail in checks:
        print('%s %s%s' % ('[OK]  ' if ok else '[ROUGE]', label,
                           ('  (' + str(detail) + ')') if detail and not ok else ''))
    print('')
    print('AUTOTEST: %s (%d controles, %d rouges)'
          % ('PASS' if not failed else 'FAIL', len(checks), len(failed)))
    return 0 if not failed else 1


# -------------------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--self-test', action='store_true')
    sub = ap.add_subparsers(dest='cmd')
    p_sql = sub.add_parser('sql', help='imprimer les SELECT')
    p_sql.add_argument('--only', choices=('columns',) + QUERIES)
    p_sql.add_argument('--columns-json')
    p_sql.add_argument('--dialect', choices=sorted(DIALECTS), default='tsql')
    p_rep = sub.add_parser('report', help='lire les rowset et imprimer le document')
    p_rep.add_argument('--dir', required=True)
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.cmd == 'sql':
        if args.only == 'columns':
            print('-- columns')
            print(query_columns(args.dialect) + ';')
            return 0
        if not args.columns_json:
            print('-- columns')
            print(query_columns(args.dialect) + ';')
            print('', file=sys.stderr)
            print('-- les autres requetes demandent --columns-json (la sortie de `sql --only columns`,'
                  ' une ligne JSON par ligne ci-dessus)', file=sys.stderr)
            return 2
        rows = read_jsonl(pathlib.Path(args.columns_json))
        seen = columns_by_table(rows)
        try:
            emitted = emit(args.only, seen, args.dialect)
        except Refusal as exc:
            print('REFUS: %s' % exc, file=sys.stderr)
            return 2
        for name, sql in emitted:
            print('-- %s' % name)
            print(sql + ';')
            print('')
        return 0

    if args.cmd == 'report':
        sets = load_sets(args.dir)
        for name in ('columns', 'types', 'attributes'):
            if sets[name] is None:
                print('REFUS: %s.jsonl manquant dans %s' % (name, args.dir), file=sys.stderr)
                return 2
        for name in ('translations', 'relations', 'valueshape', 'dimensions'):
            if sets[name] is None:
                sets[name] = []
                print('INFO: %s.jsonl absent -- cette partie du document sera vide' % name,
                      file=sys.stderr)
        text, code = build_report(sets)
        print(text)
        return code

    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
