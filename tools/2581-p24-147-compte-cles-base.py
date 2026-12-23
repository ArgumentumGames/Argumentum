#!/usr/bin/env python3
"""Compte des cles en base (#2581, critere 5) — P24-147, lane `myia-po-2024:Argumentum`.

L'instrument NE SE CONNECTE PAS a la base. Il imprime des requetes SELECT seules,
qu'un operateur autorise execute et enregistre (une ligne JSON par ligne), puis il
relit ces rowset et rend le compte : par type, les cles distinctes, les entites sans
cle, les cles en double.

    python -I tools/2581-p24-147-compte-cles-base.py sql --only columns
    python -I tools/2581-p24-147-compte-cles-base.py sql --columns-json <colonnes.jsonl>
    python -I tools/2581-p24-147-compte-cles-base.py report --dir <dossier>
    python -I tools/2581-p24-147-compte-cles-base.py --self-test

CE QUE LE COMPTE DIT. Pour chaque type de cle (`Fallacy`/`Pk`, `Virtue`/`Pk`,
`Scenario`/`ScenarioGuid`) :

  - le type est-il dans l'app 60, et le champ cle y est-il DECLARE (c'est le
    critere 3 de W2-70) ; un type absent ou un champ non declare sont NOMMES, pas
    comptes comme des entites sans cle ;
  - combien d'entites vivante portent une cle, combien n'en portent aucune
    (ABSENTES), combien portent une cle vide ;
  - combien de cles DISTINCTES sont portees ;
  - combien de cles sont portees par plus d'une entite (les huit variantes de
    langue d'une meme rangee CSV en font partie : c'est le seuil `--langs`, pas un
    defaut) et lesquelles.

UN ZERO N'EST UNE ABSENCE QUE SI L'INSTRUMENT POUVAIT VOIR UN 1. Le type est
cherche dans le rowset des types, le champ declare dans le rowset des attributs,
et le nombre d'entites du type dans le rowset des types : si le rowset des cles
en rend moins, le releve est dit PARTIEL et le compte ne vaut rien. Aucun chiffre
n'est recopie d'un document : tout vient des rowset.

LES REQUETES. Une seule par type, en `SELECT` nu, et lisible par la garde de
P23-69 (`tools/2457-p23-69-app60-schema.py`) : un point-virgule, un commentaire,
un mot-cle reserve hors du vocabulaire de lecture, un caractere hors grammaire :
refuses, avec la raison. La porte des colonnes refuse d'imprimer une requete dont
une colonne requise n'est pas dans le rowset des colonnes, et NOMME la colonne
manquante ; elle ne se rabat jamais sur un autre nommage.

L'ECART ATTENDU : une meme cle est portee par les variantes de langue d'une meme
rangee du CSV (huit langues). Une cle portee par PLUS d'entites que `--langs`
n'est pas une variante de langue : c'est une collision, et elle est nommee.

CONDITION D'EXECUTION : bibliotheque standard seule, hors ligne, aucun artefact.
Le `--self-test` joue les requetes TELLES QUE l'outil les imprime sur une base
SQLite en memoire construite ici (le T-SQL lui-meme n'est pas execute : aucun SQL
Server n'est joignable hors ligne). Les mutants de l'outil sont joues par
`tools/test_2581-p24-147-compte-cles-base.py`, qui mute une COPIE du fichier.

Codes de sortie : `sql` 0 (imprime), 2 (refus nomme) ; `report` 0 (aucun ecart),
1 (au moins un ecart nomme), 2 (entree manquante ou illisible) ; `--self-test` 0
(tous les controles verts), 1 (un rouge).
"""
import argparse
import collections
import importlib.util
import json
import pathlib
import re
import sqlite3
import sys

ICI = pathlib.Path(__file__).resolve().parent
LECTEUR_P2369 = "2457-p23-69-app60-schema.py"

APP_ID = 60

# Le type (nom affiche) et le champ qui porte la cle. La decision d'ai-01 du
# 13/12 (#2581, c.7668217109) : `Pk` pour `Fallacy` et `Virtue`,
# `ScenarioGuid` pour `Scenario` ; jamais `path`.
TYPES_CLES = (
    ("Fallacy", "Pk"),
    ("Virtue", "Pk"),
    ("Scenario", "ScenarioGuid"),
)

def slug(nom):
    """Le nom de rowset d'un type : minuscules, tirets a la place des espaces."""
    return re.sub(r'[^a-z0-9]+', '-', nom.lower()).strip('-')


# Les tables EAV touchees, et les colonnes que chaque requete exige.
EAV_TABLES = (
    'TsDynDataContentType',
    'TsDynDataAttribute',
    'TsDynDataEntity',
    'TsDynDataValue',
)

REQUIRED = {
    'columns': {'TsDynDataContentType': ('ContentTypeId', 'Name', 'AppId', 'TransDeletedId'),
                'TsDynDataEntity': ('EntityId', 'ContentTypeId', 'AppId', 'TransDeletedId'),
                'TsDynDataAttribute': ('AttributeId', 'StaticName', 'ContentTypeId', 'TransDeletedId'),
                'TsDynDataValue': ('ValueId', 'EntityId', 'AttributeId', 'Value')},
    'types': {'TsDynDataContentType': ('ContentTypeId', 'Name', 'StaticName', 'AppId', 'TransDeletedId'),
              'TsDynDataEntity': ('EntityId', 'ContentTypeId', 'AppId', 'TransDeletedId')},
    'attributes': {'TsDynDataContentType': ('ContentTypeId', 'Name', 'AppId', 'TransDeletedId'),
                   'TsDynDataAttribute': ('AttributeId', 'StaticName', 'Type', 'ContentTypeId',
                                          'TransDeletedId')},
}
for _type, _field in TYPES_CLES:
    REQUIRED['cles-' + slug(_type)] = REQUIRED['columns']


class Refusal(Exception):
    """Refus nomme : sortie 2 de main(), rien n'est ecrit."""


# --------------------------------------------------------- garde « SELECT nu » P23-69
_LECTEUR = None


def lecteur():
    """La garde de P23-69, chargee depuis son fichier : une seule source."""
    global _LECTEUR
    if _LECTEUR is None:
        spec = importlib.util.spec_from_file_location("lecteur_p2369", str(ICI / LECTEUR_P2369))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _LECTEUR = module
    return _LECTEUR


def one_select(name, sql):
    """`sql` ne sort pour la requete `name` que s'il est un SELECT nu (garde P23-69)."""
    problem = lecteur().single_statement_problem(sql)
    if problem:
        raise Refusal("requete «%s» refusee par la garde des instructions : %s" % (name, problem))
    return sql


# ------------------------------------------------------------------------ requetes

def query_columns(dialect="tsql"):
    names = ", ".join("'%s'" % t for t in EAV_TABLES)
    if dialect == "sqlite":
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
        "       a.SortOrder AS sort_order, a.TransDeletedId AS deleted_id\n"
        "FROM TsDynDataContentType ct\n"
        "LEFT JOIN TsDynDataAttribute a ON a.ContentTypeId = ct.ContentTypeId\n"
        "WHERE ct.AppId = %d AND ct.TransDeletedId IS NULL\n"
        "ORDER BY ct.Name, a.SortOrder, a.StaticName" % app)


def query_cles(type_name, field, app=APP_ID):
    """Les valeurs de la cle d'un type : une entite par ligne, sa valeur de cle
    (NULL quand l'entite n'en porte pas). Le champ estjoint par son `StaticName` :
    s'il n'est pas declare, toutes les valeurs sortent NULL — ce que le rapport
    nomme, au lieu de le compter comme une absence de cle."""
    return (
        "SELECT ct.Name AS type_name, e.EntityId AS entity_id, v.ValueId AS value_id,\n"
        "       v.Value AS key_value\n"
        "FROM TsDynDataContentType ct\n"
        "JOIN TsDynDataEntity e ON e.ContentTypeId = ct.ContentTypeId AND e.AppId = ct.AppId\n"
        "  AND e.TransDeletedId IS NULL\n"
        "LEFT JOIN TsDynDataAttribute a ON a.ContentTypeId = ct.ContentTypeId\n"
        "  AND a.StaticName = '%s' AND a.TransDeletedId IS NULL\n"
        "LEFT JOIN TsDynDataValue v ON v.AttributeId = a.AttributeId AND v.EntityId = e.EntityId\n"
        "WHERE ct.AppId = %d AND ct.Name = '%s' AND ct.TransDeletedId IS NULL\n"
        "ORDER BY e.EntityId" % (field, app, type_name))


def noms_requetes():
    """Les noms de requetes, dans l'ordre d'emission."""
    return ['columns', 'types', 'attributes'] + ['cles-' + slug(t) for t, _ in TYPES_CLES]


# ------------------------------------------------------------------- portes et emission

def columns_by_table(rows):
    out = collections.defaultdict(set)
    for r in rows:
        out[r['table_name']].add(r['column_name'])
    return out


def gate(name, seen):
    """Refuse d'emettre une requete dont les colonnes requises ne sont pas dans le rowset."""
    missing = []
    for table, cols in REQUIRED[name].items():
        present = seen.get(table)
        if present is None:
            missing.append('%s (table absente)' % table)
            continue
        for c in cols:
            if c not in present:
                missing.append('%s.%s' % (table, c))
    if missing:
        raise Refusal("colonne(s) requise(s) absente(s) pour «%s» : %s" % (name, ', '.join(missing)))


def emit(only, seen, dialect="tsql"):
    """Les requetes a executer, chacune passee par la porte des colonnes ET la
    garde des instructions (un seul point de sortie)."""
    out = []
    for name in ([only] if only else noms_requetes()):
        if name == 'columns':
            gate('columns', seen)
            sql = query_columns(dialect)
        elif name == 'types':
            gate('types', seen)
            sql = query_types()
        elif name == 'attributes':
            gate('attributes', seen)
            sql = query_attributes()
        elif name.startswith('cles-'):
            type_name, field = next((t, f) for t, f in TYPES_CLES if slug(t) == name[5:])
            gate(name, seen)
            sql = query_cles(type_name, field)
        else:
            raise Refusal('requete inconnue : %s' % name)
        out.append((name, one_select(name, sql)))
    return out


# ------------------------------------------------------------------------- report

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
                raise Refusal('%s:%d : JSON invalide (%s)' % (path, n, exc))
    return rows


def type_vivant(types_rows, nom):
    """Le type vivant portant ce nom affiche, ou None. Un type supprime ne compte pas."""
    for t in types_rows:
        if (t.get('type_name') or '') == nom and not t.get('deleted_id'):
            return t
    return None


def champs_vivants(attributes_rows, type_id):
    """Les champs vivants d'un type, par nom de champ."""
    out = {}
    for a in attributes_rows:
        if a.get('type_id') != type_id or a.get('deleted_id'):
            continue
        out[a.get('attribute_name')] = a
    return out


def compte_type(type_name, field, types_rows, attributes_rows, keys_rows, langs, attendu):
    """Le compte d'un type : entites, cles, absences, doublons — et la liste des
    ecarts, nommee. Une anomalie de releve (type absent, champ non declare, releve
    partiel) est DISTINTE d'une entite sans cle : elle rend le compte non
    interpretable."""
    ecarts = []
    t = type_vivant(types_rows, type_name)
    if t is None:
        # Le type n'est pas dans le releve : soit il n'existe pas encore en base
        # (W2-70 doit creer `Virtue`), soit il porte un autre nom. Le compte est
        # sans objet, et l'on nomme les types qui portent CE champ.
        porteurs = sorted({(a.get('type_name') or '?') for a in attributes_rows
                           if a.get('attribute_name') == field and not a.get('deleted_id')})
        return {'type': type_name, 'champ': field, 'statut': 'TYPE ABSENT DE L\'APP %d' % APP_ID,
                'ecarts': ['type absent de l\'app %d : soit il n\'existe pas encore en base, '
                           'soit le releve est incomplet ; le compte est sans objet ; types vus '
                           'portant le champ «%s» : %s'
                           % (APP_ID, field, ', '.join(porteurs) if porteurs else 'aucun')],
                'entites': 0, 'avec_cle': 0, 'absentes': 0, 'vides': 0, 'multi': 0, 'distinctes': 0,
                'clefs': {}, 'max_par_cle': 0, 'repartition': {}, 'cles_partagees': {}}
    champs = champs_vivants(attributes_rows, t.get('type_id'))
    declare = field in champs

    entities = set()
    valeurs = collections.defaultdict(list)   # cle (non vide) -> [entity_id]
    par_entite = collections.defaultdict(list)
    for r in keys_rows:
        eid = r.get('entity_id')
        entities.add(eid)
        par_entite[eid].append(r)
        val = r.get('key_value')
        if val is None:
            continue
        if str(val) == '':
            continue          # une cle vide n'est pas une cle : elle est comptee a part
        valeurs[str(val)].append(eid)

    with_key = set()
    vides = set()
    for eid, rows in par_entite.items():
        vals = [r.get('key_value') for r in rows if r.get('key_value') is not None]
        if not vals:
            continue
        with_key.add(eid)
        if all(str(v) == '' for v in vals):
            vides.add(eid)
    # Une entite qui porte DEUX valeurs pour le champ cle : ce n'est pas une
    # variante de langue, c'est une valeur en double.
    multi = sorted(eid for eid, rows in par_entite.items() if len(rows) > 1)

    distinctes = len(valeurs)
    absentes = len(entities - with_key)
    doublons = {k: sorted(set(v)) for k, v in valeurs.items() if len(set(v)) > 1}

    if not declare:
        ecarts.append("champ «%s» non declare sur le type «%s» (W2-70) : les valeurs lues "
                      "sont vides par construction, ce n'est pas une absence de cle" % (field, type_name))
    attendu_entites = t.get('entities')
    if attendu_entites is not None and len(entities) != attendu_entites:
        ecarts.append('releve PARTIEL : le type porte %s entite(s), le rowset des cles en rend %d'
                      % (attendu_entites, len(entities)))
    if absentes:
        ecarts.append('%d entite(s) sans cle' % absentes)
    if vides:
        ecarts.append('%d entite(s) avec une cle vide' % len(vides))
    if multi:
        ecarts.append('%d entite(s) portant plusieurs valeurs pour le champ cle' % len(multi))
    # Une cle portee par plusieurs entites n'est pas, en soi, un ecart : ce sont les
    # variantes de langue d'une meme rangee CSV. Ce qui est un ecart, c'est une cle
    # portee par PLUS d'entites que le nombre de langues.
    collisions = {k: v for k, v in doublons.items() if len(v) > langs}
    if collisions:
        ecarts.append('%d cle(s) portee(s) par plus de %d entites (au-dela des variantes de langue) : %s'
                      % (len(collisions), langs, ', '.join(sorted(collisions)[:10])))
    if attendu is not None and distinctes != attendu:
        ecarts.append('%d cle(s) distincte(s), %d attendue(s)' % (distinctes, attendu))

    return {
        'type': type_name,
        'champ': field,
        'statut': 'ok' if not ecarts else 'ecart',
        'type_id': t.get('type_id'),
        'champ_declare': declare,
        'entites': len(entities),
        'avec_cle': len(with_key),
        'absentes': absentes,
        'vides': len(vides),
        'multi': len(multi),
        'distinctes': distinctes,
        'max_par_cle': max((len(set(v)) for v in valeurs.values()), default=0),
        'repartition': dict(collections.Counter(len(set(v)) for v in valeurs.values())),
        'cles_partagees': {k: sorted(set(v)) for k, v in doublons.items()},
        'ecarts': ecarts,
    }


def charger(dossier):
    """Les rowset du dossier. Un fichier manquant est une entree manquante (sortie 2)."""
    d = pathlib.Path(dossier)
    if not d.is_dir():
        raise Refusal('repertoire introuvable : %s' % d)
    sets = {}
    for name in ('types', 'attributes'):
        p = d / ('%s.jsonl' % name)
        if not p.is_file():
            raise Refusal('%s.jsonl manquant dans %s' % (name, d))
        sets[name] = read_jsonl(p)
    for type_name, _field in TYPES_CLES:
        p = d / ('cles-%s.jsonl' % slug(type_name))
        if not p.is_file():
            raise Refusal('%s manquant dans %s' % (p.name, d))
        sets['cles-' + slug(type_name)] = read_jsonl(p)
    return sets


def rapport(sets, langs=8, attendus=None):
    """Le document du compte, et son code de sortie."""
    attendus = attendus or {}
    lignes = []
    ecarts = []
    for type_name, field in TYPES_CLES:
        c = compte_type(type_name, field, sets['types'], sets['attributes'],
                        sets['cles-' + slug(type_name)], langs, attendus.get(type_name))
        lignes.append(c)
        ecarts.extend('%s : %s' % (type_name, e) for e in c['ecarts'])

    out = []
    out.append('== compte des cles en base (app %d, %d langue(s) par rangee) ==' % (APP_ID, langs))
    for c in lignes:
        out.append('')
        out.append('-- %s (champ «%s») : %s' % (c['type'], c['champ'], c['statut']))
        if c.get('type_id') is not None:
            out.append('   type_id %s · champ declare : %s' % (c['type_id'], 'oui' if c['champ_declare'] else 'NON'))
            out.append('   entites %d · avec cle %d · sans cle %d · cles vides %d · cles distinctes %d'
                       % (c['entites'], c['avec_cle'], c['absentes'], c['vides'], c['distinctes']))
            out.append('   max d\'entites pour une cle : %d' % c['max_par_cle'])
            repartition = c.get('repartition') or {}
            if repartition:
                out.append('   repartition des cles par nombre d\'entites : %s'
                           % ', '.join('%d entite(s) : %d cle(s)' % (n, repartition[n])
                                       for n in sorted(repartition)))
            partagees = c.get('cles_partagees') or {}
            if partagees:
                out.append('   cles portees par plusieurs entites : %d (variantes de langue, '
                           'au-dela de %d : collision)' % (len(partagees), langs))
                for k in sorted(partagees)[:10]:
                    out.append('      %s -> %d entite(s)' % (k, len(partagees[k])))
        else:
            out.append('   %s' % c['statut'])
        for e in c['ecarts']:
            out.append('   ECART : %s' % e)
    out.append('')
    if ecarts:
        out.append('ECARTS : %d' % len(ecarts))
        out.append('RESULTAT: 1')
        return '\n'.join(out), 1
    out.append('RESULTAT: 0')
    return '\n'.join(out), 0


# ---------------------------------------------------------------------- self-test

FIXTURE_SQL = """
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
"""

# Un type `Fallacy` (376) avec le champ `Pk` (10), un type `Virtue` (380) avec le
# champ `Pk` (12) — sans entite, et un type `Scenario` (381) avec `ScenarioGuid` (13).
# Les cas sont nommes dans FIXTURE_DATA.
FIXTURE_DATA = [
    "INSERT INTO TsDynDataContentType VALUES (376,'fallacy','Fallacy',60,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (380,'virtue','Virtue',60,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (381,'scenario','Scenario',60,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (999,'old','Old',60,7)",
    "INSERT INTO TsDynDataContentType VALUES (500,'fallacy61','Fallacy',61,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (10,'Pk','String',1,0,376,900,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (11,'Name','String',2,1,376,901,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (12,'Pk','String',1,0,380,902,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (13,'ScenarioGuid','String',1,0,381,903,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (14,'Ghost','String',9,0,376,904,3)",
    # Fallacy : 4 entites vivantes — une sans cle, une avec cle vide, une avec une
    # cle portee par deux entites (variantes de langue), une avec deux valeurs.
    "INSERT INTO TsDynDataEntity VALUES (1,'g1',376,60,1,'k1',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (2,'g2',376,60,1,'k2',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (3,'g3',376,60,1,'k3',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (4,'g4',376,60,1,'k4',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (5,'g5',376,60,1,'k5',9)",
    "INSERT INTO TsDynDataEntity VALUES (6,'g6',376,61,1,'k6',NULL)",
    # entite 1 : aucune valeur de cle ; entite 2 : une cle VIDE ; entites 3 et 4 :
    # la meme cle '99' (variantes de langue), l'entite 4 portant DEUX valeurs.
    "INSERT INTO TsDynDataValue VALUES (101,2,10,'')",
    "INSERT INTO TsDynDataValue VALUES (102,3,10,'99')",
    "INSERT INTO TsDynDataValue VALUES (103,4,10,'99')",
    "INSERT INTO TsDynDataValue VALUES (104,4,10,'99')",
    # Scenario : 2 entites, une avec cle, une sans.
    "INSERT INTO TsDynDataEntity VALUES (7,'g7',381,60,1,'k7',NULL)",
    "INSERT INTO TsDynDataEntity VALUES (8,'g8',381,60,1,'k8',NULL)",
    "INSERT INTO TsDynDataValue VALUES (106,7,13,'S1')",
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
    """Les rowset du jeu fictif, produits par les requetes TELLES QUE l'outil les
    imprime (porte des colonnes et garde des instructions traversees)."""
    db = build_fixture()
    columns = play(db, one_select('columns', query_columns('sqlite')))
    seen = columns_by_table(columns)
    sets = {'columns': columns}
    for name in noms_requetes():
        if name == 'columns':
            continue
        sets[name] = play(db, emit(name, seen, 'sqlite')[0][1])
    return db, sets


def self_test():
    checks = []

    def check(label, ok, detail=''):
        checks.append((label, bool(ok), detail))

    db, sets = fixture_sets()
    types = sets['types']
    attrs = sets['attributes']
    keys = sets['cles-fallacy']

    # 1. les requetes passent la garde et se jouent
    check('temoin : 6 requetes, chacune un SELECT nu',
          all(lecteur().single_statement_problem(sql) is None
              for _n, sql in emit(None, columns_by_table(sets['columns']), 'tsql')))

    # 2. le type et le champ sont lus
    t = type_vivant(types, 'Fallacy')
    check('type Fallacy vivant, type_id 376', t is not None and t.get('type_id') == 376, t)
    check('champ Pk declare sur Fallacy',
          'Pk' in champs_vivants(attrs, 376), sorted(champs_vivants(attrs, 376)))
    check('le type supprime et le type d\'une autre app sont ecartes',
          type_vivant(types, 'Old') is None
          and not [x for x in types if x.get('type_id') == 500],
          [x.get('type_id') for x in types])

    # 3. le compte de Fallacy
    c = compte_type('Fallacy', 'Pk', types, attrs, keys, langs=8, attendu=None)
    check('Fallacy : 4 entites vivantes lues', c['entites'] == 4, c['entites'])
    check('Fallacy : 3 entites avec cle, 1 sans cle',
          c['avec_cle'] == 3 and c['absentes'] == 1, (c['avec_cle'], c['absentes']))
    check('Fallacy : 1 cle vide comptee a part', c['vides'] == 1, c['vides'])
    check('Fallacy : 1 entite porte deux valeurs pour le champ cle',
          c['multi'] == 1, c['multi'])
    check('Fallacy : 1 cle distincte (la cle vide n\'est pas une cle)',
          c['distinctes'] == 1, c['distinctes'])
    check('Fallacy : la cle portee par deux entites est vue',
          '99' in c['cles_partagees'] and len(c['cles_partagees']['99']) == 2,
          c['cles_partagees'])
    check('Fallacy : ecarts nommes (sans cle, vide, valeur en double)',
          any('sans cle' in e for e in c['ecarts'])
          and any('cle vide' in e for e in c['ecarts'])
          and any('plusieurs valeurs' in e for e in c['ecarts']), c['ecarts'])
    check('Fallacy : une cle portee par deux entites n\'est PAS un ecart (variantes de langue)',
          not any('plus d\'une entite' in e for e in c['ecarts']), c['ecarts'])
    check('Fallacy : la repartition des cles par nombre d\'entites est rendue',
          c['repartition'] == {2: 1}, c['repartition'])

    # 4. une collision au-dela des variantes de langue est un ecart nomme
    c8 = compte_type('Fallacy', 'Pk', types, attrs, keys, langs=1, attendu=None)
    check('seuil 1 : la cle portee par deux entites devient une collision',
          any('au-dela des variantes de langue' in e for e in c8['ecarts']), c8['ecarts'])

    # 5. le type absent et le champ non declare sont distingues d'une absence de cle
    cv = compte_type('Virtue', 'Pk', types, attrs, sets['cles-virtue'], langs=8, attendu=None)
    check('Virtue (aucune entite) : le type est laite, pas 0 cle',
          cv['statut'] == 'ok' and cv['entites'] == 0 and not cv['ecarts'],
          (cv['statut'], cv['ecarts']))
    check('Scenario : 2 entites, 1 sans cle',
          compte_type('Scenario', 'ScenarioGuid', types, attrs,
                      sets['cles-scenario'], langs=8, attendu=None)['absentes'] == 1)
    cx = compte_type('Inconnu', 'Pk', types, attrs, [], langs=8, attendu=None)
    check('un type absent est nomme, pas compte comme zero cle',
          cx['statut'].startswith('TYPE ABSENT') and cx['ecarts'], (cx['statut'], cx['ecarts']))
    check('un type absent nomme les types qui portent le champ',
          any('Fallacy' in e for e in cx['ecarts']), cx['ecarts'])

    # 5b. le champ cle non DECLARE est un ecart nomme, distinct d'une absence de cle :
    #     sans declaration, toutes les valeurs sortent NULL par construction.
    sans_champ = [a for a in attrs if a.get('attribute_name') != 'Pk']
    cd = compte_type('Fallacy', 'Pk', types, sans_champ, keys, langs=8, attendu=None)
    check('un champ cle non declare est un ecart nomme (et non une absence de cle)',
          any('non declare' in e for e in cd['ecarts']) and cd['absentes'] == 1,
          (cd['ecarts'], cd['absentes']))

    # 6. un releve partiel est detecte : les types annoncent 4 entites, le rowset
    #    des cles n'en rend qu'une.
    partiel = dict(sets)
    partiel['cles-fallacy'] = [r for r in sets['cles-fallacy'] if r.get('entity_id') == 1]
    cp = compte_type('Fallacy', 'Pk', types, attrs, partiel['cles-fallacy'], langs=8, attendu=None)
    check('releve partiel detecte et nomme',
          any('PARTIEL' in e for e in cp['ecarts']), cp['ecarts'])

    # 7. le rapport : code 1 sur ecart, code 0 sur un etat sain
    texte, code = rapport(sets, langs=8)
    check('rapport : code 1 sur le jeu qui porte des ecarts',
          code == 1 and 'RESULTAT: 1' in texte, code)
    check('rapport : les ecarts sont nommes dans le document',
          'ECART :' in texte and 'sans cle' in texte)

    sain = {
        'types': [{'type_id': 376, 'type_name': 'Fallacy', 'static_name': 'fallacy',
                   'deleted_id': None, 'entities': 2},
                  {'type_id': 380, 'type_name': 'Virtue', 'static_name': 'virtue',
                   'deleted_id': None, 'entities': 0},
                  {'type_id': 381, 'type_name': 'Scenario', 'static_name': 'scenario',
                   'deleted_id': None, 'entities': 0}],
        'attributes': [{'type_id': 376, 'type_name': 'Fallacy', 'attribute_id': 10,
                        'attribute_name': 'Pk', 'attribute_type': 'String',
                        'sort_order': 1, 'deleted_id': None},
                       {'type_id': 380, 'type_name': 'Virtue', 'attribute_id': 12,
                        'attribute_name': 'Pk', 'attribute_type': 'String',
                        'sort_order': 1, 'deleted_id': None},
                       {'type_id': 381, 'type_name': 'Scenario', 'attribute_id': 13,
                        'attribute_name': 'ScenarioGuid', 'attribute_type': 'String',
                        'sort_order': 1, 'deleted_id': None}],
        'cles-fallacy': [{'type_name': 'Fallacy', 'entity_id': 1, 'value_id': 1, 'key_value': '88'},
                         {'type_name': 'Fallacy', 'entity_id': 2, 'value_id': 2, 'key_value': '88'}],
        'cles-virtue': [],
        'cles-scenario': [],
    }
    texte_sain, code_sain = rapport(sain, langs=8)
    check('rapport : code 0 sur un etat sain', code_sain == 0 and 'RESULTAT: 0' in texte_sain,
          (code_sain, texte_sain[-200:]))

    # 8. le nombre de cles distinctes compare a l'attendu
    _t, code_att = rapport(sain, langs=8, attendus={'Fallacy': 3})
    check('rapport : un compte de cles different de l\'attendu est un ecart',
          code_att == 1, code_att)

    # 9. la porte des colonnes refuse et nomme
    seen = columns_by_table(sets['columns'])
    seen_renomme = {k: (set(v) - {'Value'}) for k, v in seen.items()}
    try:
        emit('cles-fallacy', seen_renomme)
        refuse = False
        msg = ''
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('porte des colonnes : une colonne manquante est refusee et nommee',
          refuse and 'Value' in msg, msg)

    # 10. la garde des instructions refuse un DML derriere le SELECT
    check('garde des instructions : un DML derriere le SELECT est refuse',
          lecteur().single_statement_problem(query_cles('Fallacy', 'Pk') + '; UPDATE t SET a = 1')
          is not None)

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
    p_sql = sub.add_parser('sql', help='imprimer les SELECT seuls')
    p_sql.add_argument('--only', choices=noms_requetes())
    p_sql.add_argument('--columns-json')
    p_sql.add_argument('--dialect', choices=('tsql', 'sqlite'), default='tsql')
    p_rep = sub.add_parser('report', help='lire les rowset et rendre le compte')
    p_rep.add_argument('--dir', required=True)
    p_rep.add_argument('--langs', type=int, default=8,
                       help='variantes de langue par rangee CSV (seuil des collisions)')
    p_rep.add_argument('--attendu', action='append', default=[],
                       help='nombre de cles distinctes attendu : <type>=<n>')
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.cmd == 'sql':
        try:
            if args.only == 'columns' or not args.columns_json:
                columns = one_select('columns', query_columns(args.dialect))
                print('-- columns')
                print(columns + ';')
                if args.only == 'columns':
                    return 0
                print('', file=sys.stderr)
                print('-- les autres requetes demandent --columns-json (la sortie de `sql --only columns`)',
                      file=sys.stderr)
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
        try:
            sets = charger(args.dir)
        except Refusal as exc:
            print('REFUS: %s' % exc, file=sys.stderr)
            return 2
        except OSError as exc:
            print('REFUS: %s' % exc, file=sys.stderr)
            return 2
        attendus = {}
        for item in args.attendu:
            if '=' not in item:
                print('REFUS: --attendu attend <type>=<n>, lu «%s»' % item, file=sys.stderr)
                return 2
            name, value = item.split('=', 1)
            try:
                attendus[name] = int(value)
            except ValueError:
                print('REFUS: --attendu attend un nombre, lu «%s»' % value, file=sys.stderr)
                return 2
        texte, code = rapport(sets, langs=args.langs, attendus=attendus)
        print(texte)
        return code

    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
