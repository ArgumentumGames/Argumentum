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

LES ROWSET ENREGISTRES SONT VERIFIES AVANT LE COMPTE. Chaque ligne doit porter les
colonnes que le compte lit — `entities` dans `types.jsonl` entre autres : sans
elle, le releve partiel ne serait pas vu — et chaque ligne d'un fichier de cles
doit porter le nom du type du fichier. Un rowset incomplet ou incoherent est
REFUSE (code 2), nomme : il ne devient jamais un compte.

LES REQUETES. Une seule par type, en `SELECT` nu, et lisible par la garde de
P23-69 (`tools/2457-p23-69-app60-schema.py`) : un point-virgule, un commentaire,
un mot-cle reserve hors du vocabulaire de lecture, un caractere hors grammaire :
refuses, avec la raison. La porte des colonnes refuse d'imprimer une requete dont
une colonne requise n'est pas dans le rowset des colonnes, et NOMME la colonne
manquante ; elle ne se rabat jamais sur un autre nommage. Le releve des colonnes
est filtre au schema par defaut de l'operateur et a `dbo` (`TABLE_SCHEMA IN
(SCHEMA_NAME(), 'dbo')`) : un tableau homonyme d'un autre schema n'entre pas.

LE COMPTAGE DES CLES DISTINCTES est fait en Python sur le texte lu (`str(val)`),
donc SENSIBLE A LA CASSE ET AUX ESPACES DE FIN. Un `COUNT(DISTINCT ...)` joue
sur SQL Server sous la collation par defaut du serveur (souvent insensible a la
casse) peut rendre un autre nombre : la valeur de reference se prend sur le meme
pied que ce releve, pas sur l'autre.

L'ECART ATTENDU : une meme cle est portee par les variantes de langue d'une meme
rangee du CSV (huit langues). Une cle portee par PLUS d'entites que `--langs`
n'est pas une variante de langue : c'est une collision, et elle est nommee.

CONDITION D'EXECUTION : bibliotheque standard seule, hors ligne, aucun artefact.
Le `--self-test` joue les requetes TELLES QUE l'outil les imprime sur une base
SQLite en memoire construite ici (le T-SQL lui-meme n'est pas execute : aucun SQL
Server n'est joignable hors ligne). Les mutants de l'outil sont joues par
`tools/test_2581-p24-147-compte-cles-base.py`, qui mute une COPIE du fichier.

Codes de sortie : `sql` 0 (imprime), 2 (refus nomme, y compris colonnes-json
illisible) ; `report` 0 (aucun ecart), 1 (au moins un ecart nomme), 2 (entree
manquante, illisible, incomplete ou incoherente, `--attendu` mal forme ou nom de
type inconnu) ;
`--self-test` 0 (tous les controles verts), 1 (un rouge), 2 (outil incomplet :
garde P23-69 absente ou illisible).
"""
import argparse
import collections
import contextlib
import importlib.util
import io
import json
import pathlib
import re
import shutil
import sqlite3
import sys
import tempfile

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
                   'TsDynDataAttribute': ('AttributeId', 'StaticName', 'Type', 'SortOrder',
                                          'ContentTypeId', 'TransDeletedId')},
}
for _type, _field in TYPES_CLES:
    REQUIRED['cles-' + slug(_type)] = REQUIRED['columns']


# Les colonnes que chaque ROWSET ENREGISTRE doit porter, LIGNE PAR LIGNE : le
# compte les lit, et un controle qui ne peut pas tourner ne se voit pas. C'est la
# porte jumelle de REQUIRED : celle-ci lit le rowset des colonnes AVANT l'emission
# d'une requete, celle-la lit les rowset enregistres APRES l'execution. Sans
# `entities` dans `types.jsonl`, le controle du releve partiel ne tournait pas et
# le rapport disait « ok » d'un releve qu'il n'avait pas regarde ; sans
# `deleted_id`, un type supprime comptait comme vivant (constat P24-155,
# contre-revue de #2709 du 24/12).
COLONNES_ROWSET = {
    'types': ('type_id', 'type_name', 'deleted_id', 'entities'),
    'attributes': ('type_id', 'type_name', 'attribute_name', 'deleted_id'),
}
for _type, _field in TYPES_CLES:
    COLONNES_ROWSET['cles-' + slug(_type)] = ('type_name', 'entity_id', 'key_value')


class Refusal(Exception):
    """Refus nomme : sortie 2 de main(), rien n'est ecrit."""


# La note qui accompagne le rapport : le compte des cles distinctes est fait en
# Python, sur le texte lu. Elle est dans la SORTIE, pas seulement dans l'en-tete
# de l'outil : c'est l'operateur qui lit le rapport qui doit savoir que son
# comparaison a une reference qui n'est pas celle d'un COUNT(DISTINCT ...) SQL.
NOTE_CASSE = ('NB : cles distinctes comptees en Python sur le texte lu, donc sensibles a la casse '
              'et aux espaces de fin ; un COUNT(DISTINCT ...) joue sur SQL Server (collation souvent '
              'insensible a la casse) peut rendre un autre nombre.')


# --------------------------------------------------------- garde « SELECT nu » P23-69
_LECTEUR = None


def charger_garde(chemin):
    """La garde de P23-69, chargee depuis son fichier : une seule source. Son
    absence ou son illisibilite est un REFUS NOMME (code 2), jamais un traceback
    qui sortirait 1 — le code d'un controle rouge — alors qu'aucun controle n'a
    tourne."""
    chemin = pathlib.Path(chemin)
    if not chemin.is_file():
        raise Refusal("garde P23-69 absente : %s (l'outil doit rester a cote de %s)"
                      % (chemin, LECTEUR_P2369))
    spec = importlib.util.spec_from_file_location("lecteur_p2369", str(chemin))
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:                                  # noqa: BLE001 - nomme le refus
        raise Refusal("garde P23-69 illisible : %s (%s: %s)" % (chemin, type(exc).__name__, exc))
    if not callable(getattr(module, 'single_statement_problem', None)):
        raise Refusal("garde P23-69 incomplete : %s ne porte pas single_statement_problem" % chemin)
    return module


def lecteur():
    """La garde de P23-69, chargee depuis son fichier : une seule source."""
    global _LECTEUR
    if _LECTEUR is None:
        _LECTEUR = charger_garde(ICI / LECTEUR_P2369)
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
        "  AND TABLE_SCHEMA IN (SCHEMA_NAME(), 'dbo')\n"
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


# L'alias sous lequel chaque requete lit chaque table EAV : ce que la requete lit
# sous cet alias doit etre dans REQUIRED[nom][table], sinon la porte des colonnes
# laisse passer une requete qu'un rowset incomplet fera echouer cote serveur.
ALIAS_TABLES = {
    'types': {'ct': 'TsDynDataContentType', 'e': 'TsDynDataEntity'},
    'attributes': {'ct': 'TsDynDataContentType', 'a': 'TsDynDataAttribute'},
}
for _type, _field in TYPES_CLES:
    ALIAS_TABLES['cles-' + slug(_type)] = {
        'ct': 'TsDynDataContentType', 'e': 'TsDynDataEntity',
        'a': 'TsDynDataAttribute', 'v': 'TsDynDataValue'}


def colonnes_lues(sql, alias):
    """Les colonnes que `sql` lit sous `alias` (`a.X`, `ct.Y`...)."""
    return set(re.findall(r'\b%s\.([A-Za-z_][A-Za-z_0-9]*)' % re.escape(alias), sql))


def colonnes_produites(sql):
    """Les colonnes qu'une requete de l'outil PRODUIT : ses alias de sortie
    (`... AS nom`)."""
    return set(re.findall(r'\bAS\s+([a-z_][a-z_0-9]*)', sql))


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

def decoder(octets, nom):
    """Le texte d'un rowset : de l'UTF-8 (un BOM UTF-8 en tete est tolerate).
    Tout autre encodage est un REFUS NOMME : `Out-File` et `>` de PowerShell 5.1
    ecrivent en UTF-16, et rien n'est alors lu en silence."""
    try:
        texte = octets.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise Refusal("%s : le fichier n'est pas de l'UTF-8 (%s) ; un rowset ecrit par "
                      "Out-File ou `>` de PowerShell 5.1 est en UTF-16 : le re-ecrire "
                      "en UTF-8" % (nom, exc))
    if '\x00' in texte:
        # De l'UTF-16 SANS marque d'ordre se decode en UTF-8 « avec succes » : chaque
        # caractere est suivi d'un octet nul. Sans ce controle le refus tombait plus
        # loin, en « JSON invalide », et envoyait l'operateur chercher une erreur de
        # JSON la ou le fichier est seulement dans un autre encodage.
        raise Refusal("%s : le fichier contient %d octet(s) nul(s) : c'est un texte en UTF-16 "
                      "sans marque d'ordre (Out-File ou `>` de PowerShell 5.1) ; le re-ecrire "
                      "en UTF-8" % (nom, texte.count('\x00')))
    return texte


def lignes_json(texte, nom):
    """Chaque ligne non vide est un OBJET JSON. Une ligne qui n'en est pas un
    (`null`, une chaine, un nombre, un tableau) est refusee ici, nommee : sinon
    elle sort plus tard en `AttributeError`, c'est-a-dire en code 1 — le code
    d'un ecart nomme — alors qu'aucun compte n'a ete rendu."""
    rows = []
    for n, line in enumerate(texte.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError as exc:
            raise Refusal('%s:%d : JSON invalide (%s)' % (nom, n, exc))
        if not isinstance(obj, dict):
            raise Refusal("%s:%d : la ligne n'est pas un objet JSON (lu : %s)"
                          % (nom, n, type(obj).__name__))
        rows.append(obj)
    return rows


def read_jsonl(path):
    """Un rowset enregistre, une ligne JSON par ligne d'un rowset."""
    return lignes_json(decoder(path.read_bytes(), path), path)


def types_vivants(types_rows, nom):
    """Les types VIVANTS portant ce nom affiche, dans l'ordre du rowset. Un type
    supprime ne compte pas."""
    return [t for t in types_rows
            if (t.get('type_name') or '') == nom and not t.get('deleted_id')]


def type_vivant(types_rows, nom):
    """Le type vivant portant ce nom affiche, ou None ; None aussi si le nom est
    porte par plusieurs types vivants (voir `compte_type`)."""
    vivants = types_vivants(types_rows, nom)
    return vivants[0] if len(vivants) == 1 else None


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
    vivants = types_vivants(types_rows, type_name)
    if len(vivants) > 1:
        # Deux types VIVANTS portent ce nom affiche. La requete des cles joint sur
        # `ct.Name` : elle lit les entites des DEUX, alors qu'un seul serait
        # compte ici — d'ou une fausse alerte de releve partiel. Le compte n'a pas
        # d'objet tant que l'operateur n'a pas resolu l'homonymie : il est nomme.
        ids = ', '.join(str(v.get('type_id')) for v in vivants)
        return {'type': type_name, 'champ': field, 'statut': 'TYPE AMBIGU : %d types vivants portent ce nom'
                % len(vivants),
                'ecarts': ['homonymes : %d types vivants de l\'app %d portent le nom «%s» (type_id %s) ; '
                           'la requete des cles les lit tous et le compte n\'a pas d\'objet tant '
                           'que l\'homonymie n\'est pas resolue'
                           % (len(vivants), APP_ID, type_name, ids)],
                'entites': 0, 'avec_cle': 0, 'absentes': 0, 'vides': 0, 'multi': 0, 'distinctes': 0,
                'clefs': {}, 'max_par_cle': 0, 'repartition': {}, 'cles_partagees': {}}
    t = vivants[0] if vivants else None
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


def valider_attendus(attendus):
    """Un `--attendu` dont le nom n'est pas un type de `TYPES_CLES` est REFUSE
    (sortie 2) : sans ce controle, `rapport` le chercherait en vain et
    l'ignorerait en silence — code 0, comme si l'attente etait tenue."""
    connus = [t for t, _f in TYPES_CLES]
    inconnus = [n for n in (attendus or {}) if n not in connus]
    if inconnus:
        raise Refusal("--attendu : type inconnu %s (types connus : %s)"
                      % (", ".join("«%s»" % n for n in sorted(inconnus)), ", ".join(connus)))


def controler_rowsets(sets):
    """Les rowset enregistres sont-ils lisibles par le compte ? Deux refus nommes
    (sortie 2), l'un par ligne. (1) Une colonne que le compte LIT manque a une
    ligne : le controle qui s'appuie dessus ne peut pas tourner, et son absence
    fait lire un zero la ou il n'y a rien a lire. (2) Une ligne d'un fichier de
    cles porte le nom d'un AUTRE type : un rowset enregistre sous le nom d'un
    autre type compterait les cles d'un autre type sans que rien ne le dise.

    Un rowset VIDE est lu : un type sans entite (Virtue avant W2-70) rend zero
    ligne, et une colonne ne peut pas manquer a une ligne qui n'existe pas."""
    for nom in noms_requetes():
        if nom == 'columns':
            continue
        colonnes = COLONNES_ROWSET[nom]
        for rang, r in enumerate(sets.get(nom) or [], 1):
            manquantes = [c for c in colonnes if c not in r]
            if manquantes:
                raise Refusal("%s.jsonl, rang %d : colonne(s) absente(s) : %s ; le compte lit "
                              "chacune de ces colonnes, et un controle qui ne peut pas tourner "
                              "ne se voit pas (sans `entities`, le releve partiel n'est pas "
                              "controle ; sans `deleted_id`, un type supprime compte comme "
                              "vivant). Re-enregistrer le rowset avec la requete imprimee par "
                              "l'outil." % (nom, rang, ', '.join(manquantes)))
    # Le NULL LITTERAL : `sqlcmd` imprime `NULL` en clair pour une valeur nulle.
    # Enregistre tel quel dans un rowset, ce texte fait passer un type VIVANT
    # pour supprime (`deleted_id` : ce texte est vrai) et une entite SANS CLE
    # pour une entite a cle (`key_value`) : le compte rend alors un type absent
    # ou un faux zero, sans que rien ne le dise (constat du 01/01/2027 sur la
    # base servie : les trois types semblaient absents de l'application 60).
    for nom in noms_requetes():
        if nom == 'columns':
            continue
        for rang, r in enumerate(sets.get(nom) or [], 1):
            for colonne in ('deleted_id', 'key_value'):
                valeur = r.get(colonne)
                # `deleted_id` est un IDENTIFIANT : aucune valeur textuelle n'y est
                # legitime, et le texte d'un null s'y reconnait SANS tenir compte
                # de la casse (trou mesure par po-2024 le 01/01/2027 : `null` et
                # `(null)` passaient la porte et rendaient le symptome de
                # production). `key_value` est une VALEUR : le texte `null` en
                # minuscules y peut etre legitime, la comparaison y reste EXACTE.
                if not isinstance(valeur, str):
                    continue
                cible = valeur.strip().upper() if colonne == 'deleted_id' else valeur.strip()
                if cible in ('NULL', '<NULL>', '(NULL)'):
                    raise Refusal("%s.jsonl, rang %d : la colonne «%s» porte le TEXTE `%s`, "
                                  "pas une valeur nulle. `sqlcmd` imprime `NULL` en clair pour "
                                  "une valeur nulle : le convertisseur qui lit sa sortie doit "
                                  "traduire ce texte en null avant d'enregistrer le rowset. "
                                  "Enregistre tel quel, un type vivant compte comme supprime "
                                  "et une entite sans cle compte comme entite a cle. "
                                  "Re-enregistrer le rowset avec la requete imprimee par l'outil."
                                  % (nom, rang, colonne, valeur.strip()))

    for type_name, _field in TYPES_CLES:
        nom = 'cles-' + slug(type_name)
        for rang, ligne in enumerate(sets.get(nom) or [], 1):
            if ligne.get('type_name') != type_name:
                raise Refusal("%s.jsonl, rang %d : la ligne porte le type «%s» ; ce fichier est "
                              "celui des cles de «%s». Un rowset enregistre sous le nom d'un "
                              "autre type compterait les cles d'un autre type sans que rien ne "
                              "le dise." % (nom, rang, ligne.get('type_name'), type_name))


def rapport(sets, langs=8, attendus=None):
    """Le document du compte, et son code de sortie."""
    controler_rowsets(sets)
    attendus = attendus or {}
    valider_attendus(attendus)
    lignes = []
    ecarts = []
    for type_name, field in TYPES_CLES:
        c = compte_type(type_name, field, sets['types'], sets['attributes'],
                        sets['cles-' + slug(type_name)], langs, attendus.get(type_name))
        lignes.append(c)
        ecarts.extend('%s : %s' % (type_name, e) for e in c['ecarts'])

    out = []
    out.append('== compte des cles en base (app %d, %d langue(s) par rangee) ==' % (APP_ID, langs))
    out.append(NOTE_CASSE)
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

    def issue_rapport(jeu, **kw):
        """L'ISSUE de rapport() sur un jeu : ('ok', texte, code) | ('refus', exc,
        None) | ('plante', "Type: texte", None). La porte des rowset (P24-155)
        donne a rapport() une nouvelle facon de refuser : sur un jeu SAIN, ce
        refus doit rougir ICI le controle qui attendait un compte — par son nom —
        et non arreter l'autotest avant ses autres controles."""
        try:
            texte, code = rapport(jeu, **kw)
        except Refusal as exc:
            return ('refus', exc, None)
        except Exception as exc:                                  # noqa: BLE001 - nomme le plantage
            return ('plante', '%s: %s' % (type(exc).__name__, exc), None)
        return ('ok', texte, code)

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

    # 7. le rapport : code 1 sur ecart, code 0 sur un etat sain. Chaque appel
    #    passe par issue_rapport() : un jeu sain que la porte refuserait rougit
    #    le controle, sans arrete de l'autotest.
    nature, texte, code = issue_rapport(sets, langs=8)
    check('rapport : code 1 sur le jeu qui porte des ecarts',
          nature == 'ok' and code == 1 and 'RESULTAT: 1' in texte,
          (nature, code, str(texte)[:200]))
    check('rapport : les ecarts sont nommes dans le document',
          nature == 'ok' and 'ECART :' in texte and 'sans cle' in texte,
          (nature, str(texte)[:200]))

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
    nature_sain, texte_sain, code_sain = issue_rapport(sain, langs=8)
    check('rapport : code 0 sur un etat sain',
          nature_sain == 'ok' and code_sain == 0 and 'RESULTAT: 0' in texte_sain,
          (nature_sain, code_sain, str(texte_sain)[-200:]))

    # 8. le nombre de cles distinctes compare a l'attendu
    nature_att, _t, code_att = issue_rapport(sain, langs=8, attendus={'Fallacy': 3})
    check('rapport : un compte de cles different de l\'attendu est un ecart',
          nature_att == 'ok' and code_att == 1, (nature_att, code_att))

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

    # 9b. la porte des colonnes tient pour CHAQUE colonne requise, une par une :
    #     amputee de l'une d'elles, la requete n'est pas emise et la colonne
    #     absente est NOMMEE. Une colonne lue par une requete mais oubliee de
    #     cette liste passait la porte : c'est SQL Server qui s'en apercevait,
    #     en « Invalid column name », hors du contrat de la fiche.
    rates = []
    essais = 0
    for nom_q in ('columns', 'types', 'attributes', 'cles-fallacy'):
        for table, cols in sorted(REQUIRED[nom_q].items()):
            for c in cols:
                essais += 1
                vue = {k: set(v) for k, v in seen.items()}
                vue.setdefault(table, set()).discard(c)
                try:
                    emit(nom_q, vue, 'sqlite')
                    rates.append('%s : %s.%s passe' % (nom_q, table, c))
                except Refusal as exc:
                    if '%s.%s' % (table, c) not in str(exc):
                        rates.append('%s : %s.%s refusee sans etre nommee' % (nom_q, table, c))
    check('porte des colonnes : chaque colonne requise amputee est refusee ET nommee (%d essais)' % essais,
          not rates, rates[:6])

    # 9c. aucune requete ne lit une colonne que sa liste de colonnes requises ne
    #     nomme pas : l'invariant qui rend la porte etinche.
    hors_liste = []
    for nom_q, alias in sorted(ALIAS_TABLES.items()):
        sql = emit(nom_q, seen, 'sqlite')[0][1]
        for al, table in sorted(alias.items()):
            for c in sorted(colonnes_lues(sql, al) - set(REQUIRED[nom_q][table])):
                hors_liste.append('%s : %s.%s' % (nom_q, table, c))
    check('aucune requete ne lit une colonne absente de sa liste de colonnes requises',
          not hors_liste, hors_liste[:6])

    # 9d. le releve des colonnes est filtre au schema : un tableau homonyme d'un
    #     autre schema n'entre pas dans le rowset.
    check('requete des colonnes : filtre au schema (SCHEMA_NAME() et dbo)',
          "TABLE_SCHEMA IN (SCHEMA_NAME(), 'dbo')" in query_columns('tsql')
          and lecteur().single_statement_problem(query_columns('tsql')) is None, query_columns('tsql'))

    # 9e. un --attendu dont le nom de type est inconnu est REFUSE, pas ignore
    refuse, msg = False, ''
    try:
        rapport(sain, langs=8, attendus={'Falacy': 99})
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('--attendu sur un type inconnu : refuse et nomme, pas ignore en silence',
          refuse and 'Falacy' in msg and 'Fallacy' in msg, msg)

    # 9f. un rowset illisible est un REFUS NOMME (code 2), jamais un traceback
    #     qui sortirait 1 — le code d'un ecart nomme — alors qu'aucun compte
    #     n'a ete rendu.
    for libelle, texte in (('nulle', 'null\n'), ('une chaine', '"abc"\n'),
                           ('un nombre', '42\n'), ('un tableau', '[1,2]\n')):
        refuse, msg = False, ''
        try:
            lignes_json(texte, '<rowset>')
        except Refusal as exc:
            refuse, msg = True, str(exc)
        check('rowset : une ligne qui est %s est un refus nomme' % libelle,
              refuse and 'objet JSON' in msg and '<rowset>:1' in msg, msg)
    refuse, msg = False, ''
    try:
        decoder('{"a": 1}\n'.encode('utf-16'), '<rowset>')     # ce qu'ecrit Out-File (BOM)
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('rowset : un fichier UTF-16 (Out-File, > de PowerShell 5.1) est un refus nomme',
          refuse and 'UTF-8' in msg, msg)
    refuse, msg = False, ''
    try:
        decoder('{"a": 1}\n'.encode('utf-16-le'), '<rowset>')   # UTF-16 SANS marque d'ordre
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('rowset : un fichier UTF-16 SANS marque d ordre est un refus qui nomme l encodage',
          refuse and 'nul' in msg and 'UTF-16' in msg and 'JSON' not in msg, msg)
    check('rowset : un UTF-8 avec BOM est lu (Set-Content -Encoding UTF8 de PowerShell 5.1)',
          decoder(b'\xef\xbb\xbf{"a": 1}\n', '<rowset>') == '{"a": 1}\n')
    check('rowset temoin : des lignes valides sont lues',
          lignes_json('{"a": 1}\r\n\n{"a": 2}\n', '<rowset>') == [{'a': 1}, {'a': 2}])

    # 9g. la garde P23-69 absente est un refus nomme, pas un traceback. Le nom du
    #     fichier temoin ne contient pas « absente » : sinon un mutant qui
    #     remplacerait le refus « absente » par « illisible » passerait pour
    #     correct, et le banc ne verrait plus la difference.
    refuse, msg = False, ''
    try:
        charger_garde(ICI / 'garde-p23-69-temoin-inconnu.py')
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('garde P23-69 absente : refus nomme (pas un traceback)', refuse and 'absente' in msg, msg)

    # 9h. deux types VIVANTS homonymes : nommes, sans fausse alerte de releve
    #     partiel (la requete des cles joint sur `ct.Name` : elle les lit tous).
    homonymes = list(sain['types']) + [
        {'type_id': 377, 'type_name': 'Fallacy', 'static_name': 'fallacy2',
         'deleted_id': None, 'entities': 2}]
    homonymes_attr = list(sain['attributes']) + [
        {'type_id': 377, 'type_name': 'Fallacy', 'attribute_id': 15, 'attribute_name': 'Pk',
         'attribute_type': 'String', 'sort_order': 1, 'deleted_id': None}]
    homonymes_cles = list(sain['cles-fallacy']) + [
        {'type_name': 'Fallacy', 'entity_id': 11, 'value_id': 3, 'key_value': '77'},
        {'type_name': 'Fallacy', 'entity_id': 12, 'value_id': 4, 'key_value': '77'}]
    ch = compte_type('Fallacy', 'Pk', homonymes, homonymes_attr, homonymes_cles, langs=8, attendu=None)
    check('deux types vivants homonymes : nommes (TYPE AMBIGU), sans fausse alerte de releve partiel',
          ch['statut'].startswith('TYPE AMBIGU')
          and any('homonymes' in e and '376' in e and '377' in e for e in ch['ecarts'])
          and not any('PARTIEL' in e for e in ch['ecarts']), (ch['statut'], ch['ecarts']))
    cs = compte_type('Fallacy', 'Pk',
                     list(sain['types']) + [dict(homonymes[-1], deleted_id=5)],
                     sain['attributes'], sain['cles-fallacy'], langs=8, attendu=None)
    check('temoin : un homonyme SUPPRIME ne rend pas le type ambigu', cs['statut'] == 'ok',
          (cs['statut'], cs['ecarts']))

    # 9i. la note sur la casse des cles distinctes est dans la SORTIE du rapport :
    #     c'est l'operateur qui lit le rapport qui doit savoir que le compte est
    #     fait en Python, pas par un COUNT(DISTINCT ...) de SQL Server.
    check('rapport : la note sur le comptage des cles distinctes est dans la sortie',
          nature_sain == 'ok' and NOTE_CASSE in texte_sain and 'COUNT(DISTINCT' in texte_sain,
          (nature_sain, str(texte_sain)[:160]))

    # 4c. la BORNE du seuil : une cle portee par exactement `langs` entites est
    #     une variante de langue, pas une collision ; a `langs` + 1, c'est une
    #     collision nommee. Sans ce controle, le mutant `>` -> `>=` passait.
    huit_types = [dict(x, entities=8) if x.get('type_id') == 376 else x for x in sain['types']]
    huit = [{'type_name': 'Fallacy', 'entity_id': i, 'value_id': i, 'key_value': '88'}
            for i in range(1, 9)]
    cb = compte_type('Fallacy', 'Pk', huit_types, sain['attributes'], huit, langs=8, attendu=1)
    check("seuil : une cle portee par exactement `langs` entites n'est PAS une collision",
          cb['statut'] == 'ok' and not cb['ecarts'], cb['ecarts'])
    neuf = huit + [{'type_name': 'Fallacy', 'entity_id': 9, 'value_id': 9, 'key_value': '88'}]
    cb1 = compte_type('Fallacy', 'Pk',
                      [dict(x, entities=9) if x.get('type_id') == 376 else x for x in sain['types']],
                      sain['attributes'], neuf, langs=8, attendu=1)
    check('seuil : une cle portee par `langs` + 1 entites EST une collision nommee',
          any('au-dela des variantes' in e for e in cb1['ecarts']), cb1['ecarts'])

    # 11. les ROWSET ENREGISTRES (constat P24-155, contre-revue de #2709) : une
    #     colonne que le compte LIT ne peut pas manquer a une ligne, et le
    #     `type_name` d'un fichier de cles est celui du type du fichier.
    sans = dict(sain)
    sans['types'] = [{k: v for k, v in t.items() if k != 'entities'} for t in sain['types']]
    refuse, msg = False, ''
    try:
        rapport(sans, langs=8)
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('rowset : un types.jsonl sans la colonne entities est REFUSE et nomme (aucun rapport rendu)',
          refuse and 'entities' in msg and 'types' in msg, msg)

    rates = []
    essais = 0
    for nom_q, colonnes in sorted(COLONNES_ROWSET.items()):
        lignes_q = sets.get(nom_q) or []
        if not lignes_q:
            continue          # un rowset vide n'a pas de ligne a qui une colonne puisse manquer
        for c in colonnes:
            essais += 1
            vue = dict(sets)
            vue[nom_q] = [dict((k, v) for k, v in r.items() if k != c) if i == 0 else r
                          for i, r in enumerate(lignes_q)]
            try:
                rapport(vue, langs=8)
                rates.append('%s : sans %s, un rapport est rendu' % (nom_q, c))
            except Refusal as exc:
                if c not in str(exc) or nom_q not in str(exc):
                    rates.append('%s : %s refusee sans etre nommee' % (nom_q, c))
            except Exception as exc:                              # noqa: BLE001 - un plantage est un rate
                rates.append('%s : sans %s, plantage %s: %s' % (nom_q, c, type(exc).__name__, exc))
    check('porte des rowset : chaque colonne lue, absente d une ligne, est refusee ET nommee (%d essais)'
          % essais, not rates, rates[:6])

    hors = []
    for nom_q, colonnes in sorted(COLONNES_ROWSET.items()):
        sql = emit(nom_q, seen, 'sqlite')[0][1]
        for c in sorted(set(colonnes) - colonnes_produites(sql)):
            hors.append('%s : %s' % (nom_q, c))
    check('porte des rowset : toute colonne exigee est produite par la requete de l outil '
          '(un rowset enregistre par l outil n est jamais refuse)', not hors, hors[:6])

    permute = dict(sain)
    permute['cles-fallacy'] = [dict(r, type_name='Virtue') for r in sain['cles-fallacy']]
    refuse, msg = False, ''
    try:
        rapport(permute, langs=8)
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('rowset : un fichier de cles dont les lignes portent un AUTRE type est refuse, '
          'le fichier et les deux types nommes',
          refuse and 'cles-fallacy' in msg and 'Virtue' in msg and 'Fallacy' in msg, msg)

    mixte = dict(sain)
    mixte['cles-fallacy'] = [sain['cles-fallacy'][0], dict(sain['cles-fallacy'][1], type_name='Virtue')]
    refuse, msg = False, ''
    try:
        rapport(mixte, langs=8)
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('rowset : UNE SEULE ligne d un autre type dans un fichier de cles est refusee, son rang nomme',
          refuse and 'Virtue' in msg and 'rang 2' in msg, msg)

    temoin_jeu, temoin_sain = issue_rapport(sets, langs=8), issue_rapport(sain, langs=8)
    check('rowset temoin : les rowset des requetes de l outil passent la porte, '
          'et un fichier de cles VIDE aussi (sain : cles-virtue a %d ligne(s))' % len(sain['cles-virtue']),
          not sain['cles-virtue'] and temoin_jeu[0] == 'ok' and temoin_jeu[2] == 1
          and temoin_sain[0] == 'ok' and temoin_sain[2] == 0,
          (len(sain['cles-virtue']), temoin_jeu[0], temoin_jeu[2], temoin_sain[0], temoin_sain[2],
           str(temoin_jeu[1])[:200], str(temoin_sain[1])[:200]))

    # Sans `deleted_id` dans le rowset des types, un type SUPPRIME se compte comme
    # vivant : `types_vivants` lit la cle avec .get(). La porte doit donc la
    # reclamer — c'est ce qui fait rougir le mutant « type-supprime-tolere ».
    # (La ligne ci-dessous porte TOUTES les colonnes du rowset : la porte refuse
    # une ligne qui n'en porterait pas, l'experience a ete faite en l'ecrivant.)
    types_supprimes = list(sain['types']) + [
        {'type_id': 377, 'type_name': 'Fallacy', 'static_name': 'fallacy2', 'deleted_id': 5,
         'entities': 0}]
    sans_deleted = dict(sain)
    sans_deleted['types'] = [{k: v for k, v in t.items() if k != 'deleted_id'}
                             for t in types_supprimes]
    refuse, msg = False, ''
    try:
        rapport(sans_deleted, langs=8)
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('rowset : un types.jsonl sans deleted_id est REFUSE (un type supprime compterait vivant)',
          refuse and 'deleted_id' in msg, msg)
    temoin_supprime = issue_rapport(dict(sain, types=types_supprimes), langs=8)
    check('rowset temoin : un homonyme SUPPRIME, son deleted_id present, ne rend pas le type ambigu '
          '(code 0 du rapport)', temoin_supprime[0] == 'ok' and temoin_supprime[2] == 0,
          (temoin_supprime[0], temoin_supprime[2], str(temoin_supprime[1])[-300:]))

    # Les autres types de cle suivent la MEME regle : un rowset de Virtue sous
    # cles-scenario.jsonl doit etre refuse, pas seulement sous cles-fallacy.jsonl.
    autre = dict(sain)
    autre['cles-scenario'] = [dict(r, type_name='Virtue') for r in sain['cles-fallacy']]
    refuse, msg = False, ''
    try:
        rapport(autre, langs=8)
    except Refusal as exc:
        refuse, msg = True, str(exc)
    check('rowset : le controle du type vaut pour CHAQUE fichier de cles (ici cles-scenario)',
          refuse and 'cles-scenario' in msg and 'Virtue' in msg and 'Scenario' in msg, msg)

    # Témoin inverse de la porte : elle exige les colonnes LUES, elle n'interdit
    # pas les autres. Un rowset qui porte des colonnes supplementaires (celles
    # que la requete produit sans que le compte les lise : static_name,
    # sort_order, value_id...) doit rester lu — sinon l'outil se refuserait a ses
    # propres releves enrichis.
    enrichi = {nom: [dict(r, colonne_ope=1) for r in lignes] for nom, lignes in sain.items()}
    check('rowset temoin : une colonne SUPPLEMENTAIRE (non lue par le compte) est acceptee',
          issue_rapport(enrichi, langs=8)[0] == 'ok' and issue_rapport(enrichi, langs=8)[2] == 0,
          str(issue_rapport(enrichi, langs=8)[1])[:200])

    # 9b. le NULL LITTERAL de `sqlcmd` : enregistre tel quel, il fait passer un
    #     type vivant pour supprime et une entite sans cle pour une entite a
    #     cle. Les deux colonnes sont traitees, et le refus les NOMME.
    null_del = {nom: [dict(r, deleted_id='NULL') if nom in ('types', 'attributes') else r
                      for r in lignes]
                for nom, lignes in sain.items()}
    nature, texte, code = issue_rapport(null_del, langs=8)
    check('rowset : le NULL imprime par sqlcmd dans deleted_id est un refus nomme',
          nature == 'refus' and 'deleted_id' in str(texte) and 'types.jsonl' in str(texte),
          (nature, str(texte)[:200]))
    null_key = {nom: [dict(r, key_value='NULL') if nom.startswith('cles-') else r
                      for r in lignes]
                for nom, lignes in sain.items()}
    nature, texte, code = issue_rapport(null_key, langs=8)
    check('rowset : le NULL imprime par sqlcmd dans key_value est un refus nomme',
          nature == 'refus' and 'key_value' in str(texte) and 'cles-fallacy.jsonl' in str(texte),
          (nature, str(texte)[:200]))
    # Trou de casse mesure par po-2024 le 01/01/2027 (contre-revue) : `deleted_id`
    # est un IDENTIFIANT, aucune valeur textuelle n'y est legitime — le texte
    # d'un null s'y reconnait SANS tenir compte de la casse. Sur `key_value`,
    # colonne de valeur, la comparaison reste EXACTE : le temoin d'inversion
    # ci-dessous le tient.
    for ecriture in ('null', '(null)'):
        null_min = {nom: [dict(r, deleted_id=ecriture) if nom in ('types', 'attributes') else r
                          for r in lignes]
                    for nom, lignes in sain.items()}
        nature, texte, code = issue_rapport(null_min, langs=8)
        check('rowset : le texte %s dans deleted_id (null litteral, sans tenir compte '
              'de la casse) est un refus nomme' % ecriture,
              nature == 'refus' and 'deleted_id' in str(texte) and 'types.jsonl' in str(texte),
              (nature, str(texte)[:200]))
    # Temoin d'inversion : sur `key_value`, une valeur VRAIE (y compris le texte
    # `null` en minuscules, qui est une valeur comme une autre) n'est pas un refus.
    null_faux = {nom: [dict(r, key_value='null') if nom.startswith('cles-') else r
                       for r in lignes]
                 for nom, lignes in sain.items()}
    check('rowset temoin : la valeur null en minuscules n\'est PAS un refus',
          issue_rapport(null_faux, langs=8)[0] == 'ok', str(issue_rapport(null_faux, langs=8)[1])[:200])

    # 10. la garde des instructions refuse un DML derriere le SELECT
    check('garde des instructions : un DML derriere le SELECT est refuse',
          lecteur().single_statement_problem(query_cles('Fallacy', 'Pk') + '; UPDATE t SET a = 1')
          is not None)

    # 12. le CHEMIN DE COMMANDE, pas seulement rapport() : `report --dir` doit
    #     rendre le refus d'un rowset en CODE 2, nomme — un Refusal qui traverse
    #     main() sortirait en traceback. L'autotest appelle rapport() partout
    #     ailleurs : sans ce bloc, le code de sortie du refus n'est prouve par
    #     aucun controle de l'outil (constat du banc : le mutant qui mute le
    #     `except Refusal` de la branche report y restait vert).
    def ecrire_rowsets(dossier, jeu):
        pathlib.Path(dossier).mkdir(parents=True, exist_ok=True)
        for nom, lignes in jeu.items():
            with open(pathlib.Path(dossier) / (nom + '.jsonl'), 'w', encoding='utf-8', newline='\n') as fh:
                for r in lignes:
                    fh.write(json.dumps(r, ensure_ascii=False) + '\n')
        return dossier

    def issue_main(argv):
        """L'ISSUE d'un appel main() : (nature, rc, out, err) — un refus nomme se
        distingue d'un plantage, qui ne doit jamais etre pris pour un refus."""
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = main(argv)
        except SystemExit as exc:
            rc = exc.code
        except Exception as exc:                                  # noqa: BLE001 - nomme le plantage
            return ('plante', None, out.getvalue(),
                    err.getvalue() + '\nPLANTE : %s: %s' % (type(exc).__name__, exc))
        return ({0: 'ok', 1: 'ecart', 2: 'refus'}.get(rc, 'plante'), rc, out.getvalue(), err.getvalue())

    tmp_cli = tempfile.mkdtemp(prefix='p24147-autotest-')
    try:
        dossier_sain = ecrire_rowsets(pathlib.Path(tmp_cli) / 'sain', sain)
        nature, rc, out_cli, err_cli = issue_main(['report', '--dir', str(dossier_sain)])
        check('CLI report --dir : un etat sans ecart sort en CODE 0 (temoin des refus)',
              nature == 'ok' and rc == 0 and 'RESULTAT: 0' in out_cli,
              (nature, rc, err_cli[:200], out_cli[-160:]))
        # Le scenario de la contre-revue : sans `entities` ET une ligne de cles
        # perdue, l'etat sans ecart passait en code 0. Desormais refuse, nomme.
        scenario = dict(sain)
        scenario['types'] = [{k: v for k, v in t.items() if k != 'entities'} for t in sain['types']]
        scenario['cles-fallacy'] = sain['cles-fallacy'][:-1]
        for libelle, jeu, mots in (
                ('types sans entities + une ligne de cles perdue', scenario, ('types', 'entities')),
                ('cles-fallacy au nom de Virtue', permute, ('cles-fallacy', 'Virtue', 'Fallacy'))):
            d = ecrire_rowsets(pathlib.Path(tmp_cli) / 'fautif', jeu)
            nature, rc, out_cli, err_cli = issue_main(['report', '--dir', str(d)])
            check('CLI report --dir : %s -> code 2, refus NOMME, aucun compte rendu' % libelle,
                  nature == 'refus' and rc == 2 and all(m in err_cli for m in mots)
                  and 'Traceback' not in err_cli and 'RESULTAT' not in out_cli,
                  (nature, rc, err_cli[:200], out_cli[:120]))
            shutil.rmtree(d, ignore_errors=True)
    finally:
        shutil.rmtree(tmp_cli, ignore_errors=True)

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
        try:
            return self_test()
        except Refusal as exc:
            # Outil incomplet (garde P23-69 absente ou illisible) : aucun controle
            # n'a tourne, donc pas de code 1 — qui veut dire « un controle rouge ».
            print('REFUS: %s' % exc, file=sys.stderr)
            return 2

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
        except OSError as exc:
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
        try:
            valider_attendus(attendus)
        except Refusal as exc:
            print('REFUS: %s' % exc, file=sys.stderr)
            return 2
        try:
            texte, code = rapport(sets, langs=args.langs, attendus=attendus)
        except Refusal as exc:
            # Un rowset enregistre incomplet ou incoherent : aucun compte n'a ete
            # rendu, donc pas de code 1 — qui veut dire « un ecart nomme ».
            print('REFUS: %s' % exc, file=sys.stderr)
            return 2
        print(texte)
        return code

    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
