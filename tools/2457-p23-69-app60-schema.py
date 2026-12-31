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
  --self-test                 a synthetic database, six data mutants, and the
                              batteries of the statement guard.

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
    and their active flag. The code is read from `ExternalKey` (see WHERE THE
    CULTURE OF A DIMENSION LIVES, below); a row without one -- the zone's `Culture`
    root -- is printed with `-` and is not a language.

  It does NOT say which language a translated value is in beyond the dimension
  it is attached to, and it does NOT read any content value.

THE COLUMN GATE. TsDynDataAttribute attaches to its type through `ContentTypeId`
(the EAV historical naming, measured 2026-10-30). A base that carried
`AttributeSetId` instead would silently return nothing. So the tool refuses to
emit an attribute query when the columns rowset does not list `ContentTypeId`,
and it names `AttributeSetId` when that is what it saw. The refusal is exercised
by the cases of `--self-test` that rename the column.

WHERE THE CULTURE OF A DIMENSION LIVES (P23-86, established 2026-12-06). The
schema drawing of 2021 named a `CultureCode`; the 2sxc 22 table has NO such column
-- W2-35's query failed with "invalid column name" (published 2026-12-06, #2457).
Read at the source that built the installed assemblies (2sxc tag v22.01.00 =
commit `0beee468`, whose EAV half is `2sic/eav-server` commit `c8f31852`, merged
4 seconds after that tag):
  * `TsDynDataDimension` has `DimensionId, Parent, Name, SystemKey, ExternalKey,
    Active, ZoneId` (`TsDynDataDimension.cs`, measured by W2-35 in production).
  * the EF model renames two of them: property `EnvironmentKey` IS column
    `ExternalKey`, property `Key` IS column `SystemKey` (`EavDbContext.cs`).
  * a language's code is the `EnvironmentKey`: `AddZoneDimension(name, externalKey)`
    writes `EnvironmentKey = cultureCode` and leaves `Key` null, and language
    resolution is `DimensionDefinition.Matches(cultureCode)`, which compares
    `EnvironmentKey` case-insensitively (`DbDimensions.cs`, `DimensionDefinition.cs`).
  * `SystemKey = 'Culture'` marks the ROOT row (parent of every language row), and
    `Name` is the display name ("French"), not a code.
The same repository already resolves cultures that way: `tools/458-eav-content-export.py`
(`SELECT DimensionId, ExternalKey FROM TsDynDataDimension WHERE ExternalKey IN (...)`)
and `tools/dnn_i18n/site_content_pipeline.py` ("the culture code lives in ExternalKey
-- there is NO CultureCode column", measured 2026-10-10). A columns rowset that
carries `CultureCode` instead of `ExternalKey` is refused, and the refusal names both.

THE STATEMENT GUARD. A query leaves this tool only if it is ONE plain SELECT. The
text is read as tokens, never as a prefix: `SELECT 1; UPDATE t SET x = NULL`
starts with SELECT and carries two statements. Refused: a `;` (the tool appends
the one terminator when it prints), a comment (a comment can hide a lexeme), a
first word other than SELECT, a character outside the grammar the emitted queries
are made of, and any reserved keyword of T-SQL outside READ_KEYWORDS. The
reserved list is Microsoft's own for SQL Server (learn.microsoft.com, "Reserved
Keywords (Transact-SQL)", SQL Server 2025, page last updated 2026-09-21, read
2026-12-06: 184 words), plus GO -- not a T-SQL keyword, but a batch separator for
the clients that run these statements. Every keyword READ_KEYWORDS allows beyond
the ones the queries use is carried by a witness statement in `--self-test`: an
allowance without a case would be a hole nobody exercises (P23-85, #2457).

EXIT CODES. sql: 0, 2 when a required column is missing or a query is refused by
the statement guard, 1 on an unreadable input. report: 0 document printed, 1
inconsistent input or a join at zero, 2 nothing to read. --self-test: 0 every
control passes, 1 one of them is red.

Execution condition: no artefact, no database server, no network. The self-test
plays the statements on an in-memory SQLite database built here, with the same
text as for SQL Server except four scalar expressions (DIALECTS). The T-SQL
syntax itself is NOT executed: no SQL Server is reachable offline. The TOOL's own
source mutations (a guard neutralised, a DML slipped behind a SELECT) are played
by tools/test_2457-p23-85-schema-mutations.py, wired in CI: that harness copies
this file and mutates the COPY -- what a self-test inside this file cannot do to
itself.
"""
import argparse
import collections
import json
import pathlib
import re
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
    'dimensions': {'TsDynDataDimension': ('DimensionId', 'ZoneId', 'Name', 'ExternalKey', 'Active')},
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
    """A required column is absent, or the text is not one plain SELECT: the
    query is not emitted."""


# --------------------------------------------------------------- statement guard
# The reserved keywords of T-SQL, taken from Microsoft's page "Reserved Keywords
# (Transact-SQL)", SQL Server 2025 (view=sql-server-ver17, page last updated
# 2026-09-21, read 2026-12-06), transcribed by machine and PINNED by a control of
# --self-test: a word dropped from this constant would be accepted silently.
# 'WITHIN' is not here: the page reserves it only inside WITHIN GROUP, whose
# GROUP is a keyword a SELECT of ours already needs.
RESERVED_KEYWORDS = frozenset("""
    ADD ALL ALTER AND ANY AS ASC AUTHORIZATION BACKUP BEGIN BETWEEN BREAK BROWSE
    BULK BY CASCADE CASE CHECK CHECKPOINT CLOSE CLUSTERED COALESCE COLLATE COLUMN
    COMMIT COMPUTE CONSTRAINT CONTAINS CONTAINSTABLE CONTINUE CONVERT CREATE CROSS
    CURRENT CURRENT_DATE CURRENT_TIME CURRENT_TIMESTAMP CURRENT_USER CURSOR DATABASE
    DBCC DEALLOCATE DECLARE DEFAULT DELETE DENY DESC DISK DISTINCT DISTRIBUTED
    DOUBLE DROP DUMP ELSE END ERRLVL ESCAPE EXCEPT EXEC EXECUTE EXISTS EXIT EXTERNAL
    FETCH FILE FILLFACTOR FOR FOREIGN FREETEXT FREETEXTTABLE FROM FULL FUNCTION GOTO
    GRANT GROUP HAVING HOLDLOCK IDENTITY IDENTITYCOL IDENTITY_INSERT IF IN INDEX
    INNER INSERT INTERSECT INTO IS JOIN KEY KILL LEFT LIKE LINENO LOAD MERGE
    NATIONAL NOCHECK NONCLUSTERED NOT NULL NULLIF OF OFF OFFSETS ON OPEN
    OPENDATASOURCE OPENQUERY OPENROWSET OPENXML OPTION OR ORDER OUTER OVER PERCENT
    PIVOT PLAN PRECISION PRIMARY PRINT PROC PROCEDURE PUBLIC RAISERROR READ READTEXT
    RECONFIGURE REFERENCES REPLICATION RESTORE RESTRICT RETURN REVERT REVOKE RIGHT
    ROLLBACK ROWCOUNT ROWGUIDCOL RULE SAVE SCHEMA SECURITYAUDIT SELECT
    SEMANTICKEYPHRASETABLE SEMANTICSIMILARITYDETAILSTABLE SEMANTICSIMILARITYTABLE
    SESSION_USER SET SETUSER SHUTDOWN SOME STATISTICS SYSTEM_USER TABLE TABLESAMPLE
    TEXTSIZE THEN TO TOP TRAN TRANSACTION TRIGGER TRUNCATE TRY_CONVERT TSEQUAL UNION
    UNIQUE UNPIVOT UPDATE UPDATETEXT USE USER VALUES VARYING VIEW WAITFOR WHEN WHERE
    WHILE WITH WRITETEXT
""".split())

# The only reserved keywords a query of this tool may use: the 21 the queries
# below are made of, plus 20 of the read-only grammar, each one carried by a
# witness statement of --self-test (READ_WITNESS). Everything else is refused:
# UPDATE, DELETE, INTO, FOR (NEXT VALUE FOR advances a sequence), EXEC,
# OPENROWSET, WAITFOR, SET, MERGE, TRUNCATE, WRITETEXT...
READ_KEYWORDS = frozenset("""
    ALL AND AS ASC BETWEEN BY CASE COALESCE CONVERT CROSS DESC DISTINCT ELSE END
    EXCEPT EXISTS FROM FULL GROUP HAVING IN INNER INTERSECT IS JOIN LEFT LIKE NOT
    NULL NULLIF ON OR ORDER OUTER RIGHT SELECT THEN TOP UNION WHEN WHERE
""".split())

# The punctuation a query is made of, and nothing else: the grammar is an
# allow-list, so a character it does not name is refused rather than tolerated.
PUNCTUATION = frozenset('(),.=+*')

# Not a T-SQL keyword, but a batch separator for the clients that run these
# statements (sqlcmd, SSMS, the ODBC drivers): refused as a word, so a statement
# cannot be followed by a second batch.
BATCH_SEPARATORS = frozenset({'GO'})

# Everything a query may not carry, as a CLOSURE over the official list rather
# than as a hand-written deny-list: WRITETEXT, UPDATETEXT or OFFSETS would be
# missing from any list written by hand.
REFUSED_KEYWORDS = (RESERVED_KEYWORDS - READ_KEYWORDS) | BATCH_SEPARATORS

# One token at a time, and something is always consumed: whitespace, a comment
# (line or block, the block's terminator optional so an unclosed one is still a
# comment), a semicolon, a string literal ('' escapes the quote), a quoted
# identifier, a word, a number, or ONE character -- which the grammar then judges.
TOKEN = re.compile(
    r"(?P<ws>\s+)"
    r"|(?P<comment>--[^\n]*|/\*(?:.*?\*/|.*))"
    r"|(?P<semi>;)"
    r"|(?P<str>'(?:[^']|'')*')"
    r'|(?P<qid>"[^"]*"|\[[^\]]*\])'
    r"|(?P<word>[A-Za-z_][A-Za-z_0-9]*)"
    r"|(?P<num>\d+(?:\.\d+)?)"
    r"|(?P<punct>\S)",
    re.DOTALL)


def lex_statement(sql):
    """The tokens of `sql` -- (kind, text, line) -- and the first reason it is
    not ONE plain SELECT (None when it is). Reading stops at the first problem.

    A prefix test is what P23-69 shipped and #2519's merger caught: a `;` and an
    `UPDATE` behind the SELECT of `dimensions` starts with SELECT and left the
    control green (the m3 mutant). The text is therefore read from the first
    character to the last, and every reserved keyword of the body is judged --
    `SELECT 1 UPDATE t SET a = 1` carries no semicolon and is still two
    statements."""
    tokens, line, pos = [], 1, 0
    while pos < len(sql):
        m = TOKEN.match(sql, pos)
        kind, text = m.lastgroup, m.group()
        if kind == 'ws':
            line += text.count('\n')
            pos = m.end()
            continue
        if kind == 'comment':
            return tokens, 'commentaire ligne %d : un commentaire peut cacher un lexeme' % line
        if kind == 'semi':
            return tokens, ('point-virgule ligne %d : deux instructions -- le terminateur est '
                            "ajoute a l'impression" % line)
        if kind == 'punct' and text not in PUNCTUATION:
            if text in '\'"[':
                return tokens, 'litteral ou identifiant cite non ferme ligne %d' % line
            return tokens, ('caractere hors grammaire «%s» ligne %d : la grammaire est %s'
                            % (text, line, ' '.join(sorted(PUNCTUATION))))
        tokens.append((kind, text, line))
        line += text.count('\n')
        pos = m.end()
    if not tokens:
        return tokens, 'requete vide'
    kind, text, tok_line = tokens[0]
    if kind != 'word' or text.upper() != 'SELECT':
        return tokens, 'en-tete «%s» ligne %d : une requete commence par SELECT' % (text, tok_line)
    for kind, text, tok_line in tokens:
        if kind == 'word' and text.upper() in REFUSED_KEYWORDS:
            return tokens, ('mot-cle «%s» ligne %d : reserve, refuse dans une requete'
                            % (text.upper(), tok_line))
    return tokens, None


def single_statement_problem(sql):
    """Why `sql` is not ONE plain SELECT, or None."""
    _tokens, problem = lex_statement(sql)
    return problem


def words_in_statement(sql):
    """The upper-cased word tokens of `sql`, and its problem (None when clean)."""
    tokens, problem = lex_statement(sql)
    return {text.upper() for kind, text, _line in tokens if kind == 'word'}, problem


def one_select(name, sql):
    """`sql` leaves the tool for the query `name` only if it is one plain SELECT.
    A refusal exits 2 from `main`, as the column gate does: nothing is printed,
    so no half-guarded statement is copied by an operator."""
    problem = single_statement_problem(sql)
    if problem:
        raise Refusal('requete «%s» refusee par la garde des instructions : %s' % (name, problem))
    return sql


def printed_statements(out):
    """The statements a `sql` run printed -- terminator removed -- and the blocks
    that are not exactly one terminated SELECT. A block is read from its `-- name`
    header, the way an operator copies it out of the terminal."""
    blocks = []
    for line in out.splitlines():
        if line.startswith('-- '):
            blocks.append([line[3:].strip(), []])
        elif blocks:
            blocks[-1][1].append(line)
    statements, bad = [], []
    for name, lines in blocks:
        text = '\n'.join(lines).strip()
        if not text.endswith(';'):
            bad.append('%s : pas de terminateur' % name)
            continue
        body = text[:-1]
        problem = single_statement_problem(body)
        if problem:
            bad.append('%s : %s' % (name, problem))
        statements.append((name, body))
    return statements, bad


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
    # The culture of a dimension is `ExternalKey` (P23-86). In 2sxc 22 the entity
    # property is `EnvironmentKey` and the column is `ExternalKey` (EavDbContext,
    # `dimension.Property(e => e.EnvironmentKey).HasColumnName("ExternalKey")`) ;
    # `SystemKey` carries `Culture` on the ROOT row only (that is how a language
    # row is recognised: its parent is the row whose SystemKey is 'Culture'), and
    # `Name` is the display name ("French"), not a code.
    return (
        "SELECT DimensionId AS dimension_id, ZoneId AS zone_id, Name AS name,\n"
        "       ExternalKey AS culture_code, Active AS active\n"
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
                elif c == 'ExternalKey' and 'CultureCode' in present:
                    extra = (" -- vu: 'CultureCode' (colonne d'un autre dessin): la culture d'une"
                             " dimension se lit dans ExternalKey, jamais dans CultureCode (P23-86)")
                missing.append('%s.%s%s' % (table, c, extra))
    if missing:
        raise Refusal("colonne(s) requise(s) absente(s) pour «%s» : %s" % (name, ', '.join(missing)))


def emit(only, seen, dialect):
    names = [only] if only else list(QUERIES)
    out = []
    for name in names:
        if name == 'types':
            gate('types', seen)
            sql = query_types()
        elif name == 'attributes':
            gate('attributes', seen)
            sql = query_attributes()
        elif name == 'translations':
            gate('translations', seen)
            sql = query_translations()
        elif name == 'relations':
            gate('relations', seen)
            sql = query_relations(dialect)
        elif name == 'valueshape':
            gate('valueshape', seen)
            sql = query_valueshape(dialect)
        elif name == 'dimensions':
            gate('dimensions', seen)
            sql = query_dimensions()
        else:
            raise Refusal('requete inconnue: %s' % name)
        # One emission point, both guards: a caller cannot get a text past the
        # column gate and hand it on unchecked.
        out.append((name, one_select(name, sql)))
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
-- The seven columns W2-35 measured on the live table (P23-86): no CultureCode.
CREATE TABLE TsDynDataDimension (
    DimensionId INTEGER PRIMARY KEY, Parent INTEGER, Name TEXT, SystemKey TEXT,
    ExternalKey TEXT, Active INTEGER, ZoneId INTEGER);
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
    # dimensions: the zone's Culture root (SystemKey 'Culture', no ExternalKey), then
    # two languages -- the code sits in ExternalKey, the Name is a display name.
    "INSERT INTO TsDynDataDimension VALUES (5,NULL,'Culture Root','Culture',NULL,1,3)",
    "INSERT INTO TsDynDataDimension VALUES (6,5,'French',NULL,'fr-FR',1,3)",
    "INSERT INTO TsDynDataDimension VALUES (7,5,'English',NULL,'en-US',1,3)",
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
    """The synthetic database, and the rowsets of the queries AS THE TOOL EMITS
    THEM for the witness dialect: the column gate and the statement guard crossed,
    the text `sql --dialect sqlite` would print. A query a guard refuses is not
    played -- its rowset stays empty -- and the refusal is returned so that a
    control SEES it, instead of the bench dying on an unrelated index error."""
    db = build_fixture()
    sets, refused = {}, None
    try:
        columns = play(db, one_select('columns', query_columns('sqlite')))
        seen = columns_by_table(columns)
        sets['columns'] = columns
        for name in QUERIES:
            sets[name] = play(db, emit(name, seen, 'sqlite')[0][1])
    except Refusal as exc:
        refused = str(exc)
        for name in ('columns',) + QUERIES:
            sets.setdefault(name, [])
    return db, sets, refused


# The statement guard's cases, grouped by rule: a rule whose every case passes
# reads as one line. The fourth field is the fragment the refusal must carry -- a
# refusal for ANOTHER reason would not prove that rule fires.
REFUSED_CASES = (
    ('point-virgule', "un DML derriere le SELECT de dimensions (le m3 d'ai-01, #2519)",
     'SELECT DimensionId FROM TsDynDataDimension; UPDATE TsDynDataValue SET Value = NULL',
     'point-virgule'),
    ('point-virgule', "le terminateur ecrit dans le texte (le tool l'ajoute a l'impression)",
     'SELECT 1;', 'point-virgule'),
    ('point-virgule', 'deux instructions en minuscules',
     'select 1; update t set x = null', 'point-virgule'),
    # The two blind angles of #2524 (a10, a11): a token class made greedy swallows the
    # `;` into a bracket identifier or a literal, and the `;` never reaches the lexer.
    # Both texts are refused today; what was missing is a case that says so.
    ('point-virgule', 'un identifiant entre crochets ne doit pas avaler le point-virgule (a10)',
     'SELECT [a] FROM t; UPDATE t SET [b] = 1', 'point-virgule'),
    ('point-virgule', 'un litteral ne doit pas avaler le point-virgule (a11)',
     "SELECT 'a' AS x; UPDATE t SET y = 'b'", 'point-virgule'),
    ('commentaire', 'un commentaire de ligne', 'SELECT 1 -- rien', 'commentaire'),
    ('commentaire', 'un commentaire de bloc', 'SELECT /* ; */ 1', 'commentaire'),
    ('commentaire', 'un commentaire de bloc non ferme', 'SELECT 1 /*', 'commentaire'),
    ('en-tete', 'une instruction qui ne commence pas par SELECT', 'UPDATE t SET a = 1', 'en-tete'),
    ('en-tete', 'une CTE devant un DELETE', 'WITH x AS (SELECT 1) DELETE FROM t', 'en-tete'),
    ('en-tete', 'MERGE', 'MERGE t USING u ON 1 = 1', 'en-tete'),
    ('en-tete', 'WAITFOR', "WAITFOR DELAY '00:00:01'", 'en-tete'),
    ('en-tete', 'EXEC en tete', 'EXEC sp_who', 'en-tete'),
    ('mot-cle', 'SELECT INTO', 'SELECT * INTO t2 FROM t', 'INTO'),
    ('mot-cle', 'un mot-cle DML derriere un SELECT, sans point-virgule',
     'SELECT 1 UPDATE t SET a = 1', 'UPDATE'),
    ('mot-cle', 'un mot-cle reserve en minuscules dans le corps',
     'SELECT delete FROM t', 'DELETE'),
    ('mot-cle', 'NEXT VALUE FOR avance une sequence', 'SELECT NEXT VALUE FOR s', 'FOR'),
    ('mot-cle', 'EXEC derriere un SELECT', 'SELECT 1 EXEC sp_who', 'EXEC'),
    ('mot-cle', 'OPENROWSET(BULK ...)',
     "SELECT * FROM OPENROWSET(BULK 'x', SINGLE_CLOB) AS r", 'OPENROWSET'),
    ('mot-cle', 'le separateur de lot GO', 'SELECT 1\nGO\nUPDATE t SET a = 1', 'GO'),
    ('hors grammaire', 'un litteral non ferme', "SELECT 'abc", 'non ferme'),
    ('hors grammaire', 'un caractere que les requetes n emploient pas',
     'SELECT 1 ?', 'hors grammaire'),
    ('hors grammaire', 'un sigil de variable', 'SELECT @x', 'hors grammaire'),
    ('hors grammaire', 'un espace de largeur nulle, invisible a la lecture',
     'SELECT 1\u200b', 'hors grammaire'),
    ('hors grammaire', 'un operateur hors de la grammaire',
     'SELECT a - b FROM t', 'hors grammaire'),
    ('vide', 'un texte vide', '', 'vide'),
    ('vide', 'des espaces seuls', ' \n\t ', 'vide'),
)

GUARD_RULES = (
    ('point-virgule', 'deux instructions (point-virgule)'),
    ('commentaire', 'un commentaire'),
    ('en-tete', "un en-tete qui n'est pas SELECT"),
    ('mot-cle', 'un mot-cle reserve hors READ_KEYWORDS'),
    ('hors grammaire', 'un caractere hors grammaire ou un litteral non ferme'),
    ('vide', 'une requete vide'),
)

# What the guard must LET THROUGH, including the places where a keyword sits
# inside a literal, or only LOOKS like one: two of these would be refused by a
# naive word scan, and each reddens a guard that forgets to skip literals.
ACCEPTED_CASES = (
    ('un mot-cle dans un litteral est inerte', "SELECT 'UPDATE t SET a = 1' AS texte"),
    ('un identifiant qui commence par un mot-cle', 'SELECT UpdatedAt FROM t'),
    ('un identifiant entre crochets nommant un mot-cle', 'SELECT [UPDATE] FROM t'),
    ('un identifiant entre guillemets nommant un mot-cle', 'SELECT "UPDATE" FROM t'),
    ('une sous-requete', 'SELECT a FROM t WHERE a IN (SELECT b FROM u)'),
)

# Every READ keyword the queries above do NOT use is carried here, and the
# control checks that its witness really carries it: an allowance is a promise
# with a case, never a promise in a comment.
READ_WITNESS = {
    'ALL': 'SELECT 1 AS a UNION ALL SELECT 2',
    'ASC': 'SELECT a FROM t ORDER BY a ASC',
    'BETWEEN': 'SELECT a FROM t WHERE a BETWEEN 1 AND 2',
    'COALESCE': 'SELECT COALESCE(a, 0) AS a FROM t',
    'CROSS': 'SELECT * FROM a CROSS JOIN b',
    'DESC': 'SELECT a FROM t ORDER BY a DESC',
    'EXCEPT': 'SELECT 1 EXCEPT SELECT 2',
    'EXISTS': 'SELECT a FROM t WHERE EXISTS (SELECT 1 FROM u)',
    'FULL': 'SELECT * FROM a FULL JOIN b ON 1 = 1',
    'HAVING': 'SELECT a FROM t GROUP BY a HAVING COUNT(*) = 1',
    'INNER': 'SELECT * FROM a INNER JOIN b ON 1 = 1',
    'INTERSECT': 'SELECT 1 INTERSECT SELECT 2',
    'LIKE': "SELECT a FROM t WHERE a LIKE 'x%'",
    'NOT': 'SELECT a FROM t WHERE a IS NOT NULL',
    'NULLIF': 'SELECT NULLIF(a, 0) AS a FROM t',
    'OR': 'SELECT a FROM t WHERE a = 1 OR a = 2',
    'OUTER': 'SELECT * FROM a LEFT OUTER JOIN b ON 1 = 1',
    'RIGHT': 'SELECT * FROM a RIGHT JOIN b ON 1 = 1',
    'TOP': 'SELECT TOP 1 a FROM t',
    'UNION': 'SELECT 1 UNION SELECT 2',
}


def self_test():
    checks = []

    def check(label, ok, detail=''):
        checks.append((label, bool(ok), detail))

    db, sets, refused_at_load = fixture_sets()
    check('temoin : les 7 textes passent la porte ET la garde des instructions, puis sont joues',
          refused_at_load is None, refused_at_load)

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
    section = text[text.index('-- Fallacy'):] if '-- Fallacy' in text else ''
    section = section[:section.index('-- ', 3)] if '-- ' in section[3:] else section
    check('sain : ordre du document = SortOrder (Parent puis Name)',
          'Parent' in section and 'Name' in section and section.index('Parent') < section.index('Name'),
          section)
    check('sain : champ multilingue rendu (Name, 1 valeur sur 1 dimension)',
          'Name' in text and 'traduit: 1 valeur(s) sur 1 dimension(s)' in text)
    check('sain : relation Parent -> Game Rule (id 377), 1 entite',
          'relation -> Game Rule (id 377), 1 entite(s)' in text)
    dim_lines = [l for l in text.splitlines() if l.strip().startswith('id ')]
    root_line = next((l for l in dim_lines if 'Culture Root' in l), '')
    check('sain : les codes de culture sont lus dans ExternalKey (fr-FR, en-US), pas dans Name',
          'fr-FR' in text and 'en-US' in text and 'French' in text and 'English' in text
          and '3 dimension(s)' in text,
          '%d ligne(s) : %s' % (len(dim_lines), [w for w in ('fr-FR', 'en-US') if w in text]))
    check('sain : la racine Culture, sans ExternalKey, est rendue sans code (ce n\'est pas une langue)',
          bool(root_line) and ' - ' in root_line and 'fr-FR' not in root_line, root_line)
    check('sain : la note nomme AttributeSetId sans s\'y rattacher',
          "nommage EAV historique" in text)
    check('sain : ni type ni champ supprime dans le document',
          '-- Old' not in text and 'Ghost' not in text,
          [w for w in ('-- Old', 'Ghost') if w in text])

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

    # 5b. mutant F -- the wrong column for the culture: `Name` aliased as the code,
    # the way the 2021 drawing (`CultureCode`) led one to read it. The display names
    # are still printed, so the report is not empty -- only the CODES are gone, and
    # that is what tells the two mappings apart.
    sets_f = dict(sets)
    sets_f['dimensions'] = play(
        db, "SELECT DimensionId AS dimension_id, ZoneId AS zone_id, Name AS name, "
            "Name AS culture_code, Active AS active FROM TsDynDataDimension")
    text_f, _ = build_report(sets_f)
    check('mutant F (Name lu comme code de culture) : rougit -- aucun code fr-FR ni en-US',
          'fr-FR' not in text_f and 'en-US' not in text_f and 'French' in text_f,
          [w for w in ('fr-FR', 'en-US') if w in text_f])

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

    # the same gate on the dimensions query, with the 2021 drawing's column list:
    # `CultureCode` in place of `ExternalKey` (P23-86). This is the shape W2-35 hit
    # in production ("invalid column name"), refused here BEFORE any statement exists.
    seen_dims_2021 = {k: set(v) for k, v in cols.items()}
    seen_dims_2021['TsDynDataDimension'] = (
        (seen_dims_2021['TsDynDataDimension'] - {'ExternalKey'}) | {'CultureCode'})
    try:
        gate('dimensions', seen_dims_2021)
        dims_refused, dims_msg = False, ''
    except Refusal as exc:
        dims_refused, dims_msg = True, str(exc)
    check('porte : la liste du dessin 2021 (CultureCode) est refusee et nomme ExternalKey',
          dims_refused and 'ExternalKey' in dims_msg and 'CultureCode' in dims_msg, dims_msg)

    # 7. the emission point: the column gate and the statement guard are crossed
    #    there, and what comes out is what `sql` prints -- nothing else.
    emitted_t, emitted_s, refusal = [], [], None
    try:
        emitted_t = emit(None, seen_ok, 'tsql')
    except Refusal as exc:
        refusal = str(exc)
    check('emission : 6 requetes (tsql) sous la garde des instructions',
          refusal is None and [n for n, _ in emitted_t] == list(QUERIES),
          refusal or [n for n, _ in emitted_t])
    refusal_s = None
    try:
        emitted_s = emit(None, seen_ok, 'sqlite')
    except Refusal as exc:
        refusal_s = str(exc)
    check('emission : 6 requetes (sqlite) sous la garde des instructions',
          refusal_s is None and [n for n, _ in emitted_s] == list(QUERIES),
          refusal_s or [n for n, _ in emitted_s])
    check('emission : chaque texte emis repasse la garde des instructions',
          refusal is None and refusal_s is None
          and all(single_statement_problem(sql) is None for _, sql in emitted_t + emitted_s))

    # 8. the guard WIRED: a guard nothing calls protects nothing. The dimensions
    #    query carries the merger's m3 here, and the refusal must come out of emit.
    saved_dimensions = query_dimensions
    globals()['query_dimensions'] = lambda: saved_dimensions() + \
        '; UPDATE TsDynDataValue SET Value = NULL'
    try:
        try:
            emit(None, seen_ok, 'tsql')
            wired, wired_detail = False, 'ACCEPTEE'
        except Refusal as exc:
            wired, wired_detail = 'point-virgule' in str(exc), str(exc)
    finally:
        globals()['query_dimensions'] = saved_dimensions
    check("garde : a l'emission, un DML derriere le SELECT de dimensions est refuse (le m3 d'ai-01)",
          wired, wired_detail)

    # 9. the guard on its own: every rule refuses its cases with its own message,
    #    the read-only vocabulary passes, and every allowance has a case.
    for rule, title in GUARD_RULES:
        cases = [c for c in REFUSED_CASES if c[0] == rule]
        details = []
        for _rule, why, sql, fragment in cases:
            problem = single_statement_problem(sql) or ''
            if fragment not in problem:
                details.append('%s -> %s' % (why, problem or 'ACCEPTEE'))
        check('garde : refuse %s (%d cas)' % (title, len(cases)), not details, ' ; '.join(details))

    admitted = []
    for why, sql in ACCEPTED_CASES:
        problem = single_statement_problem(sql)
        if problem:
            admitted.append('%s -> %s' % (why, problem))
    check('garde : accepte %d textes sains (litteral inerte, identifiant proche, cite, sous-requete)'
          % len(ACCEPTED_CASES), not admitted, ' ; '.join(admitted))

    witnesses = []
    for keyword, statement in sorted(READ_WITNESS.items()):
        words, problem = words_in_statement(statement)
        if problem or keyword not in words:
            witnesses.append('%s -> %s' % (keyword, problem or 'mot absent du temoin'))
    check('garde : les %d mots autorises hors requetes emises passent par leur temoin'
          % len(READ_WITNESS), not witnesses, ' ; '.join(witnesses))

    # The ten texts the tool WRITES (both dialects), read from their builders: the
    # vocabulary controls below are about the grammar of those texts, not about
    # what the guard let through -- a guard that emits nothing must not be able to
    # make the grammar look smaller than it is.
    built_texts = [
        ('columns', query_columns('tsql')), ('columns', query_columns('sqlite')),
        ('types', query_types()), ('attributes', query_attributes()),
        ('translations', query_translations()),
        ('relations', query_relations('tsql')), ('relations', query_relations('sqlite')),
        ('valueshape', query_valueshape('tsql')), ('valueshape', query_valueshape('sqlite')),
        ('dimensions', query_dimensions()),
    ]

    emitted_words = set()
    for _name, sql in built_texts:
        emitted_words |= words_in_statement(sql)[0]
    without_case = sorted(k for k in READ_KEYWORDS if k not in emitted_words and k not in READ_WITNESS)
    check('garde : aucun mot autorise sans usage dans une requete emise ni temoin',
          not without_case, without_case)

    check('garde : READ_KEYWORDS est inclus dans la liste reservee',
          not (READ_KEYWORDS - RESERVED_KEYWORDS), sorted(READ_KEYWORDS - RESERVED_KEYWORDS))

    punctuation = set()
    for _name, sql in built_texts:
        punctuation |= {t for kind, t, _line in lex_statement(sql)[0]
                        if kind == 'punct' and t in PUNCTUATION}
    check('garde : chaque caractere de la grammaire est utilise par une requete emise',
          PUNCTUATION <= punctuation, sorted(PUNCTUATION - punctuation))

    check('garde : la liste reservee porte %d mots (page Microsoft du 2026-09-21)'
          % len(RESERVED_KEYWORDS), len(RESERVED_KEYWORDS) == 184, len(RESERVED_KEYWORDS))

    # 10. the command line itself: exit codes are only what a process returns
    import subprocess
    import tempfile

    def run_cli(*argv):
        p = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(pathlib.Path(__file__).resolve()), *argv],
                           capture_output=True, text=True, encoding='utf-8')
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
        old_dims = [dict(r, column_name='CultureCode')
                    if (r['table_name'] == 'TsDynDataDimension' and r['column_name'] == 'ExternalKey')
                    else r for r in sets['columns']]
        with (tdir / 'columns-old-dims.jsonl').open('w', encoding='utf-8') as fh:
            for r in old_dims:
                fh.write(json.dumps(r) + '\n')

        rc, out, _ = run_cli('sql', '--only', 'columns')
        blocks, bad_blocks = printed_statements(out)
        check('CLI sql --only columns : code 0, un SELECT qui passe la garde',
              rc == 0 and out.startswith('-- columns') and 'INFORMATION_SCHEMA.COLUMNS' in out
              and len(blocks) == 1 and not bad_blocks, (rc, bad_blocks))

        rc, out, _ = run_cli('sql', '--only', 'columns', '--dialect', 'sqlite')
        blocks, bad_blocks = printed_statements(out)
        check('CLI sql --only columns --dialect sqlite : code 0, un SELECT qui passe la garde',
              rc == 0 and len(blocks) == 1 and not bad_blocks, (rc, bad_blocks))

        rc, out, err = run_cli('sql', '--columns-json', str(tdir / 'columns.jsonl'))
        blocks, bad_blocks = printed_statements(out)
        check('CLI sql --columns-json : code 0, 6 blocs qui passent la garde',
              rc == 0 and len(blocks) == 6 and not bad_blocks, (rc, bad_blocks or len(blocks)))

        # The read of the PRINTED text must NAME what is wrong, not only stay silent on a
        # clean output: the three checks above assert "no bad block", which a read that
        # reports nothing at all satisfies too. That is the a9 blind angle of #2524.
        out_bad = ('-- sans-terminateur\nSELECT 1\n'
                   '-- deux-instructions\nSELECT 1; UPDATE t SET x = 1;\n')
        blocks_bad, why_bad = printed_statements(out_bad)
        check("relecture de l'impression : un bloc sans terminateur et un bloc a deux instructions sont nommes",
              [n for n, _body in blocks_bad] == ['deux-instructions']
              and [b.split(' : ')[0] for b in why_bad] == ['sans-terminateur', 'deux-instructions']
              and 'pas de terminateur' in why_bad[0] and 'point-virgule' in why_bad[1],
              why_bad)

        rc, out, err = run_cli('sql', '--columns-json', str(tdir / 'columns-bad.jsonl'))
        check('CLI colonnes renommees : code 2, refus nomme ContentTypeId et AttributeSetId',
              rc == 2 and 'ContentTypeId' in err and 'AttributeSetId' in err, (rc, err.strip()[:120]))

        rc, out, err = run_cli('sql', '--columns-json', str(tdir / 'columns-old-dims.jsonl'))
        check('CLI liste 2021 des dimensions : code 2, refus nomme ExternalKey et CultureCode',
              rc == 2 and 'ExternalKey' in err and 'CultureCode' in err, (rc, err.strip()[:160]))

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
        try:
            columns = one_select('columns', query_columns(args.dialect))
            if args.only == 'columns':
                print('-- columns')
                print(columns + ';')
                return 0
            if not args.columns_json:
                print('-- columns')
                print(columns + ';')
                print('', file=sys.stderr)
                print('-- les autres requetes demandent --columns-json (la sortie de `sql --only columns`,'
                      ' une ligne JSON par ligne ci-dessus)', file=sys.stderr)
                return 2
            rows = read_jsonl(pathlib.Path(args.columns_json))
            emitted = emit(args.only, columns_by_table(rows), args.dialect)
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
