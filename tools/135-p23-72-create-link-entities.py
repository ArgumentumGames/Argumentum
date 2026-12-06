#!/usr/bin/env python3
# -*- coding: ascii -*-
"""#135 P23-72 -- CREER une entite 2sxc `Link` dans l'app 33 et l'INSERER dans l'ordre
du groupe `Content` du module 593 (page Telechargements).

CE QUE LE GRAIN DEMANDE (pool #458, ligne P23-72) : les 3 cartes Print and Play absentes
de la page Telechargements (494AB453 scenarios complet, 8BF57CB5 scenarios allege,
AA9754AF sophismes complet) ont leurs textes en 8 langues et leurs URL `v2.1.0-review`
au registre du depot. Il manque un outil sur pour CREER l'entite et l'INSERER DANS
L'ORDRE. Trois modes, executant = web2, chacun sur feu vert d'ai-01 :
  --plan      : SELECT seuls ; imprime le plan d'ecriture COMPLET (entites, valeurs,
                dimensions, ordre) et sort 0 (plan coherent) ou 1 (refus, motif nomme).
  --rehearse  : UNE transaction : les ecritures, la relecture complete in-tx, puis
                ROLLBACK ; prouve ensuite que l'etat est revenu a l'etat d'avant.
  --apply     : la meme transaction, COMMIT, apres sauvegarde du plan, du Json d'avant
                et de l'inverse (fichiers hors depot).

L'INVERSE EST ECRIT AVANT LA POSE et garde sur la valeur posee : il ne touche une ligne
que si elle vaut encore ce que la pose y a ecrit.

CE QUI EST MESURE ICI (depot seul, 06/12/2026) :
  - les 3 cartes portent 7 champs et 34 valeurs non vides chacune dans
    `docs/dnn-localization/eav-content.csv` : 4 champs x 8 langues + Image (fr) +
    Window (fr) ; `Icon` est vide partout, donc aucune valeur n'est ecrite pour lui ;
  - les types de champ attendus (Title/Description/Icon/LinkText/Window = String,
    Image/Link = Hyperlink) sont lus au registre et verifies, jamais supposes ;
  - le groupe de contenu stocke sa liste ordonnee dans `TsDynDataEntity.Json`
    (mesure du 26/10, docs/dnn-localization/458-newsletter-store-chain-2026-10-26.md) :
    l'outil LIT le Json, y trouve l'UNE des listes dont les valeurs sont exactement les
    GUIDs courants dans l'ordre, et refuse si elle n'est pas unique ;
  - la cible synthetique (SQLite) joue le plan entier : creation, valeurs, dimensions,
    ordre, relecture, inverse, et les mutants qui doivent rougir.

CE QUE CET OUTIL NE PROUVE PAS (declare, jamais suppose) : le schema REEL de la base de
production (les colonnes sont lues a l'execution, et toute colonne NOT NULL sans valeur
fournie est un REFUS qui la nomme) ; l'effet servi apres la pose (cache 2sxc, recyclage
du pool) ; le rendu visuel de la page. Aucun acces base par la lane po-2023 : les trois
modes sont joues par web2.

MODE ISOLE : `python -I tools/135-p23-72-create-link-entities.py ...`. Aucune dependance
externe ; la lecture passe par le transport deja eprouve de 458-eav-content-export.py
(une requete, SqlDataReader, JSON lines).
"""

import argparse
import copy
import csv
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REGISTRY = HERE.parent / "docs" / "dnn-localization" / "eav-content.csv"
EXPORT_TOOL = HERE / "458-eav-content-export.py"

# Langues et dimensions de la zone servie (mesure W2-36 du 02/12, #135 c.7342477535).
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
DIMS = {"en": 31, "ru": 32, "pt": 33, "es": 34, "ar": 35, "fa": 36, "zh": 37}

# Les 3 cartes a creer, et leur place dans l'ordre du groupe. L'ordre par defaut regroupe
# les quatre cartes Print and Play en tete de page : la carte existante " Print and Play
# allegee " (sophismes) est suivie de sa variante complete, puis des scenarios (complet,
# allege). `--after` deplace l'ancre ; `--order` change l'ordre des trois.
CARD_SPECS = [
    ("AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F", "sophismes complet", "Tarot complet"),
    ("494AB453-EC8B-4372-A6F7-A4A13A142153", "scenarios complet", "Poker complet"),
    ("8BF57CB5-4AC3-4E21-902C-32700B3C66BC", "scenarios allege", "Poker leger"),
]
DEFAULT_ANCHOR = "6A24AE92-8177-44EF-841B-6A7C41937597"  # Print and Play allegee, existante

APP = 33
CT_NAME = "Link"
GROUP_CT_NAME = "2SexyContent-ContentGroup"
GROUP_ENTITY = 10071

# Type attendu par champ. Lu au registre et compare : un champ dont le type change sous
# nos pieds est un refus, pas une ecriture.
FIELD_TYPES = {
    "Title": "String",
    "Description": "String",
    "Image": "Hyperlink",
    "Icon": "String",
    "Link": "Hyperlink",
    "LinkText": "String",
    "Window": "String",
}
FIELDS = ["Title", "Description", "Image", "Icon", "Link", "LinkText", "Window"]


# --------------------------------------------------------------------------- registre

def load_registry(path):
    p = pathlib.Path(path)
    if not p.is_file():
        raise SystemExit("registre introuvable: %s" % p)
    with p.open("r", encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(h))


def cards_from_registry(rows, guids):
    """Retourne {guid: {"label", "values": [(field, dim, value), ...]}}.

    Refus nommes : champ attendu absent, type inattendu, valeur vide pour un champ qui
    en porte ailleurs, langue inconnue.
    """
    out = {}
    for guid in guids:
        mine = [r for r in rows if r["entity_guid"].upper() == guid.upper()]
        if not mine:
            raise SystemExit("carte absente du registre: %s" % guid)
        cts = set(r["content_type"] for r in mine)
        if cts != {CT_NAME}:
            raise SystemExit("content type inattendu pour %s: %s" % (guid, sorted(cts)))
        fields = {}
        for r in mine:
            f = r["field"]
            if f not in FIELD_TYPES:
                raise SystemExit("champ inconnu pour %s: %s" % (guid, f))
            if f in fields:
                raise SystemExit("champ en double pour %s: %s" % (guid, f))
            if r["field_type"] != FIELD_TYPES[f]:
                raise SystemExit("type de champ inattendu pour %s|%s : %s (attendu %s)"
                                 % (guid, f, r["field_type"], FIELD_TYPES[f]))
            fields[f] = {l: r[l] for l in LANGS}
        missing = [f for f in FIELDS if f not in fields]
        if missing:
            raise SystemExit("champs absents pour %s : %s" % (guid, ", ".join(missing)))
        values = []
        for f in FIELDS:
            for lang in LANGS:
                v = fields[f][lang]
                if v.strip() == "":
                    continue
                values.append((f, 0 if lang == "fr" else DIMS[lang], v))
        out[guid] = {"values": values, "fields": fields}
    return out


def expected_value_count(cards):
    return sum(len(c["values"]) for c in cards.values())


# --------------------------------------------------------------------------- modele

def build_ops(cards, order, anchor, current_guids):
    """Plan transport-neutre : entites, valeurs, ordre. Aucune ecriture ici.

    `order` = les GUIDs a creer, dans l'ordre voulu ; `anchor` = le GUID existant apres
    lequel ils s'inserent ; `current_guids` = la liste courante du groupe.
    """
    if anchor not in current_guids:
        raise SystemExit("ancre absente de l'ordre courant: %s" % anchor)
    for g in order:
        if g in current_guids:
            raise SystemExit("carte deja presente dans le groupe: %s" % g)
    new_list = list(current_guids)
    at = new_list.index(anchor) + 1
    for i, g in enumerate(order):
        if g in new_list:
            raise SystemExit("doublon dans l'ordre demande: %s" % g)
        new_list.insert(at + i, g)
    ops = []
    for g in order:
        ops.append({"op": "insert_entity", "guid": g, "app": APP, "content_type": CT_NAME})
        for field, dim, value in cards[g]["values"]:
            ops.append({"op": "insert_value", "guid": g, "field": field, "dim": dim,
                        "value": value})
    ops.append({"op": "update_group", "entity": GROUP_ENTITY,
                "old_guids": list(current_guids), "new_guids": new_list})
    return ops, new_list


def guids_in_json(text):
    """Listes de GUIDs trouvees dans un Json d'entite, candidates a etre " l'ordre ".

    Retourne [(chemin, [str, ...])] pour chaque liste dont TOUS les elements sont des
    chaines de forme GUID (8-4-4-4-12), dans l'ordre du document.
    """
    def walk(node, path):
        found = []
        if isinstance(node, dict):
            for k in node:
                found += walk(node[k], path + [k])
        elif isinstance(node, list):
            if node and all(isinstance(x, str) and _is_guid(x) for x in node):
                found.append((path, list(node)))
            else:
                for i, x in enumerate(node):
                    found += walk(x, path + [i])
        return found
    return walk(json.loads(text), [])


def _is_guid(s):
    if len(s) != 36:
        return False
    parts = s.split("-")
    if [len(p) for p in parts] != [8, 4, 4, 4, 12]:
        return False
    return all(all(c in "0123456789abcdefABCDEF" for c in p) for p in parts)


def locate_order(text, current_guids):
    """Le chemin de la SEULE liste qui vaut exactement l'ordre courant, sinon refus."""
    found = [x for x in guids_in_json(text) if [g.upper() for g in x[1]] ==
             [g.upper() for g in current_guids]]
    if len(found) != 1:
        raise SystemExit("le Json du groupe ne porte pas UNE liste egale a l'ordre courant "
                         "(candidats: %d)" % len(found))
    return found[0][0]


def rewrite_group_json(text, current_guids, new_guids):
    """Reecrit le Json : la liste de l'ordre recue le nouvel ordre, le reste est intact."""
    data = json.loads(text)
    path = locate_order(text, current_guids)
    node = data
    for step in path:
        node = node[step]
    if [g.upper() for g in node] != [g.upper() for g in current_guids]:
        raise SystemExit("ordre lu different de l'ordre attendu")
    # Le nouvel ordre = l'ancien, plus des cartes NOUVELLES. Deux refus nommes :
    # une carte deja presente (doublon silencieux), et un ancien GUID deplace (la
    # liste ne serait plus l'ordre courant avec des ajouts).
    existing = {g.upper() for g in node}
    seen = set()
    added = 0
    for g in new_guids:
        u = g.upper()
        if u in seen:
            raise SystemExit("doublon dans le nouvel ordre: %s" % g)
        seen.add(u)
        if u in existing:
            continue
        added += 1
    kept = [g.upper() for g in new_guids if g.upper() in existing]
    if kept != [g.upper() for g in node]:
        raise SystemExit("l'ordre des cartes existantes a change")
    if added == 0:
        raise SystemExit("aucune carte ajoutee a l'ordre")
    node[:] = list(new_guids)
    new_text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # Postcondition : le nouveau texte porte exactement le nouvel ordre, et tout le
    # reste du document se relit a l'identique.
    check = locate_order(new_text, new_guids)
    if check != path:
        raise SystemExit("postcondition: la liste reecrite n'est pas celle lue")
    a, _ = _strip_at(json.loads(text), path)
    b, _ = _strip_at(json.loads(new_text), path)
    if a != b:
        raise SystemExit("postcondition: le reste du Json a change")
    return new_text


def _strip_at(data, path):
    d = copy.deepcopy(data)
    node = d
    for step in path[:-1]:
        node = node[step]
    node[path[-1]] = "__LIST__"
    return d, None


# --------------------------------------------------------------------------- schema

SCHEMA_SQL = """
SET NOCOUNT ON;
SELECT t.name AS tbl, c.name AS col, ty.name AS typ, c.is_nullable AS nullable,
       c.is_identity AS is_identity,
       CASE WHEN dc.object_id IS NULL THEN 0 ELSE 1 END AS has_default
FROM sys.tables t
JOIN sys.columns c ON c.object_id = t.object_id
JOIN sys.types ty ON ty.user_type_id = c.user_type_id
LEFT JOIN sys.default_constraints dc
       ON dc.parent_object_id = t.object_id AND dc.parent_column_id = c.column_id
WHERE t.name IN ('TsDynDataEntity','TsDynDataValue','TsDynDataValueDimension',
                 'TsDynDataAttribute','TsDynDataContentType','TsDynDataDimension')
ORDER BY t.name, c.column_id;
"""

GROUP_SQL = """
SET NOCOUNT ON;
SELECT TOP 1 e.EntityId AS entity_id, e.AppId AS app, ct.Name AS ct_name,
       CONVERT(nvarchar(max), e.Json) AS json
FROM TsDynDataEntity e
JOIN TsDynDataContentType ct ON ct.ContentTypeId = e.ContentTypeId
WHERE e.EntityId = %d AND e.TransDeletedId IS NULL;
"""

ATTR_SQL = """
SET NOCOUNT ON;
SELECT a.AttributeId AS attribute_id, a.StaticName AS static_name, a.Type AS type
FROM TsDynDataAttribute a
JOIN TsDynDataContentType c ON c.ContentTypeId = a.ContentTypeId
WHERE c.Name = '%s' AND c.AppId = %d AND a.TransDeletedId IS NULL
ORDER BY a.SortOrder;
"""

EXISTS_SQL = """
SET NOCOUNT ON;
SELECT CONVERT(nvarchar(64), EntityGuid) AS guid, AppId AS app
FROM TsDynDataEntity
WHERE CONVERT(nvarchar(64), EntityGuid) IN (%s);
"""

DIM_SQL = """
SET NOCOUNT ON;
SELECT DimensionId AS dimension_id, CultureCode AS culture, Active AS active
FROM TsDynDataDimension WHERE DimensionId IN (%s);
"""

REQUIRED_COLUMNS = {
    "TsDynDataEntity": {"EntityGuid", "ContentTypeId", "AppId", "Json"},
    "TsDynDataValue": {"EntityId", "AttributeId", "Value"},
    "TsDynDataValueDimension": {"ValueId", "DimensionId"},
}


def check_schema(rows):
    """Colonnes requises presentes ; aucune colonne NOT NULL sans valeur fournie.

    Un refus NOMME la colonne : jamais un INSERT qui echouerait en base apres avoir
    ecrit la moitie du plan.
    """
    by_table = {}
    for r in rows:
        by_table.setdefault(r["tbl"], {})[r["col"]] = r
    for t, cols in REQUIRED_COLUMNS.items():
        if t not in by_table:
            raise SystemExit("schema: table absente: %s" % t)
        missing = sorted(cols - set(by_table[t]))
        if missing:
            raise SystemExit("schema: colonne(s) requise(s) absente(s) dans %s : %s"
                             % (t, ", ".join(missing)))
    # Colonnes NOT NULL sans defaut que le plan ne fournit jamais.
    provided = {
        "TsDynDataEntity": {"EntityGuid", "ContentTypeId", "AppId", "IsPublished", "Json"},
        "TsDynDataValue": {"EntityId", "AttributeId", "Value"},
        "TsDynDataValueDimension": {"ValueId", "DimensionId"},
    }
    for t, cols in by_table.items():
        if t not in provided:
            continue
        for name, c in cols.items():
            if int(c["nullable"]) == 0 and int(c["has_default"]) == 0 \
                    and int(c["is_identity"]) == 0 and name not in provided[t]:
                raise SystemExit("schema: colonne NOT NULL sans defaut non fournie : %s.%s"
                                 % (t, name))
    return by_table


def check_dimensions(rows):
    seen = {}
    for r in rows:
        seen.setdefault(int(r["dimension_id"]), (r["culture"], int(r["active"])))
    for lang, dim in DIMS.items():
        if dim not in seen:
            raise SystemExit("dimension absente pour %s: %d" % (lang, dim))
        culture, active = seen[dim]
        if not active:
            raise SystemExit("dimension inactive pour %s: %d (%s)" % (lang, dim, culture))
        if not culture.lower().startswith(lang):
            raise SystemExit("dimension %d : culture %s inattendue pour %s"
                             % (dim, culture, lang))
    return seen


# --------------------------------------------------------------------------- lecture

def _export_module():
    spec = importlib.util.spec_from_file_location("eavexp", str(EXPORT_TOOL))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_live(cs, cards_guids, group_key="", preconditions=True):
    """Toutes les lectures du mode plan, en SELECT seuls.

    `preconditions=False` saute le refus " carte deja presente " : c'est la lecture
    d'APRES une repetition, ou l'on veut comparer l'etat rendu meme si le ROLLBACK a
    echoue. Sans cela, une repetition ratee sortait par le message d'un pre-requis
    (" carte(s) deja presente(s) ") et le verdict de ROLLBACK restait inatteignable,
    envoyant l'operateur vers la mauvaise cause (contre-revue po-2024, F3, #2530).
    """
    exp = _export_module()
    schema = exp.run_query(cs, SCHEMA_SQL)
    by_table = check_schema(schema)
    group = exp.run_query(cs, GROUP_SQL % GROUP_ENTITY)
    if not group:
        raise SystemExit("groupe introuvable: entite %d" % GROUP_ENTITY)
    g = group[0]
    if int(g["app"]) != APP:
        raise SystemExit("le groupe %d est dans l'app %s, pas %d" % (GROUP_ENTITY, g["app"], APP))
    if g["ct_name"] != GROUP_CT_NAME:
        raise SystemExit("content type du groupe inattendu: %s" % g["ct_name"])
    if not g["json"]:
        raise SystemExit("le Json du groupe est vide : rien a ordonner")
    attrs = exp.run_query(cs, ATTR_SQL % (CT_NAME, APP))
    attr_ids = {r["static_name"]: int(r["attribute_id"]) for r in attrs}
    missing = [f for f in FIELDS if f not in attr_ids]
    if missing:
        raise SystemExit("attributs absents du content type %s : %s"
                         % (CT_NAME, ", ".join(missing)))
    for r in attrs:
        f = r["static_name"]
        if f in FIELD_TYPES and r["type"] != FIELD_TYPES[f]:
            raise SystemExit("type d'attribut inattendu pour %s : %s (attendu %s)"
                             % (f, r["type"], FIELD_TYPES[f]))
    dims = check_dimensions(exp.run_query(cs, DIM_SQL % ",".join(str(d) for d in DIMS.values())))
    if preconditions:
        inlist = ", ".join("'" + x + "'" for x in cards_guids)
        present = exp.run_query(cs, EXISTS_SQL % inlist)
        if present:
            raise SystemExit("carte(s) deja presente(s) dans la base : %s"
                             % ", ".join("%s (app %s)" % (r["guid"], r["app"]) for r in present))
    current = _current_order(g["json"], group_key)
    return {
        "json": g["json"],
        "json_path": locate_order(g["json"], current),
        "current_guids": current,
        "attr_ids": attr_ids,
        "dimensions": dims,
        "entity_columns": sorted(by_table["TsDynDataEntity"]),
    }


def length_only(before, after):
    """Le comparateur NAIF : longueurs egales et meme liste d'ordre. C'est le piege que
    C11 doit montrer : il rend " conforme " sur une substitution a longueur egale, donc
    l'egalite caractere par caractere de `compare_states` est necessaire. C11 l'appelle
    pour de vrai : une vitrine qui affirme deux proprietes de l'etat fabrique, sans
    jamais construire le comparateur, ne rougirait pas si `compare_states` se degradait
    (contre-revue po-2024, F1, #2530)."""
    return (len(before["json"]) == len(after["json"])
            and [g.upper() for g in before["current_guids"]]
            == [g.upper() for g in after["current_guids"]])


def compare_states(before, after):
    """Etat apres vs etat avant, sur les deux choses que la pose deplace.

    Rend (verdict, lignes). Le verdict n'est vrai que si le Json du groupe ET l'ordre
    sont identiques : deux lectures du meme instrument, pas une seule. Comparer les
    longueurs ne dit rien : les ecarts attendus gardent la meme taille quand un GUID
    cede la place a un autre, donc l'egalite est exigee caractere par caractere.
    """
    import difflib
    lines = []
    same_json = before["json"] == after["json"]
    b = [g.upper() for g in before["current_guids"]]
    a = [g.upper() for g in after["current_guids"]]
    same_order = a == b
    lines.append("Json du groupe identique a l'avant: %s (%d c.)"
                 % (same_json, len(after["json"])))
    lines.append("ordre identique: %s (%d cartes)" % (same_order, len(a)))
    if not same_json:
        lines.append("ecart de Json (premieres lignes) :")
        d = list(difflib.unified_diff(
            before["json"].splitlines(), after["json"].splitlines(),
            "avant", "apres", lineterm="", n=0))[:12]
        lines.extend("  " + x for x in d)
    if not same_order:
        lines.append("attendu : %s" % ", ".join(b))
        lines.append("obtenu  : %s" % ", ".join(a))
    return (same_json and same_order), lines


def _current_order(text, key=""):
    """L'ordre courant : la liste du Json qui porte toutes les cartes existantes.

    Le groupe ne dit pas son ordre autrement ; on exige QU'UNE liste candidate, et au
    moins 2 elements (une liste vide n'est pas un ordre). Quand le Json en porte
    plusieurs (une liste de presentations, par exemple), `key` nomme celle a lire : on
    ne devine pas. Sans `key`, le refus NOMME les candidates (chemin et longueur).
    """
    lists = guids_in_json(text)
    if key:
        lists = [x for x in lists if x[0] and x[0][-1] == key]
        if len(lists) != 1:
            raise SystemExit("le Json du groupe ne porte %d liste(s) nommee(s) %r"
                             % (len(lists), key))
    if len(lists) != 1:
        raise SystemExit("le Json du groupe porte %d liste(s) de GUID, une seule attendue"
                         " (nommer avec --group-key) : %s"
                         % (len(lists), ", ".join("%s x%d" % (x[0], len(x[1]))
                                                  for x in lists)))
    path, values = lists[0]
    if len(values) < 2:
        raise SystemExit("liste d'ordre trop courte: %d" % len(values))
    return values


# --------------------------------------------------------------------------- plan

def format_plan(ops, cards, current_guids, new_guids, dims):
    counts = {}
    for o in ops:
        counts[o["op"]] = counts.get(o["op"], 0) + 1
    lines = []
    lines.append("PLAN : %d entite(s) Link creer, %d valeur(s) ecrire, 1 ordre du groupe"
                 % (counts.get("insert_entity", 0), counts.get("insert_value", 0)))
    for guid, label, canon in CARD_SPECS:
        n = len(cards[guid]["values"]) if guid in cards else 0
        base = sum(1 for f, d, v in cards[guid]["values"] if d == 0) if guid in cards else 0
        lines.append("  %s  %-18s (%s) : %d valeur(s) dont %d base(s) fr, %d dimension(s)"
                     % (guid, label, canon, n, base, n - base))
    lines.append("  ordre courant : %d -> %d" % (len(current_guids), len(new_guids)))
    lines.append("  " + " , ".join(new_guids))
    return "\n".join(lines)


# --------------------------------------------------------------------------- writer

WRITER_PS = r"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Data
$payload = Get-Content -LiteralPath $env:P2372_PAYLOAD -Raw -Encoding UTF8 | ConvertFrom-Json
$mode    = $env:P2372_MODE
$conn = New-Object System.Data.SqlClient.SqlConnection($env:P2372_CS)
$conn.Open()
$tx = $conn.BeginTransaction()
$done = @()
function New-Cmd($text) {
    $c = $conn.CreateCommand(); $c.Transaction = $tx; $c.CommandTimeout = 600; $c.CommandText = $text; return $c
}
try {
    $ids = @{}
    foreach ($e in $payload.entities) {
        $c = New-Cmd @"
INSERT INTO TsDynDataEntity (EntityGuid, ContentTypeId, AppId, IsPublished)
OUTPUT INSERTED.EntityId
SELECT @g, c.ContentTypeId, @app, 1 FROM TsDynDataContentType c WHERE c.Name = @ct AND c.AppId = @app
"@
        [void]$c.Parameters.Add("@g", [System.Data.SqlDbType]::NVarChar, 64); $c.Parameters["@g"].Value = $e.guid
        [void]$c.Parameters.Add("@app", [System.Data.SqlDbType]::Int); $c.Parameters["@app"].Value = [int]$e.app
        [void]$c.Parameters.Add("@ct", [System.Data.SqlDbType]::NVarChar, 256); $c.Parameters["@ct"].Value = $e.content_type
        $id = $c.ExecuteScalar()
        if ($null -eq $id) { throw "content type introuvable: $($e.content_type) app $($e.app)" }
        $ids[$e.guid] = [int]$id
        $done += "entity $($e.guid) -> $id"
    }
    foreach ($v in $payload.values) {
        $eid = $ids[$v.guid]
        $c = New-Cmd @"
INSERT INTO TsDynDataValue (EntityId, AttributeId, [Value])
OUTPUT INSERTED.ValueId
SELECT @e, a.AttributeId, @v FROM TsDynDataAttribute a
JOIN TsDynDataContentType ct ON ct.ContentTypeId = a.ContentTypeId
WHERE ct.Name = @ct AND ct.AppId = @app AND a.StaticName = @f AND a.TransDeletedId IS NULL
"@
        [void]$c.Parameters.Add("@e", [System.Data.SqlDbType]::Int); $c.Parameters["@e"].Value = $eid
        [void]$c.Parameters.Add("@v", [System.Data.SqlDbType]::NVarChar, -1); $c.Parameters["@v"].Value = [string]$v.value
        [void]$c.Parameters.Add("@ct", [System.Data.SqlDbType]::NVarChar, 256); $c.Parameters["@ct"].Value = "Link"
        [void]$c.Parameters.Add("@app", [System.Data.SqlDbType]::Int); $c.Parameters["@app"].Value = 33
        [void]$c.Parameters.Add("@f", [System.Data.SqlDbType]::NVarChar, 256); $c.Parameters["@f"].Value = $v.field
        $vid = $c.ExecuteScalar()
        if ($null -eq $vid) { throw "attribut introuvable: $($v.field)" }
        if ([int]$v.dim -ne 0) {
            $d = New-Cmd "INSERT INTO TsDynDataValueDimension (ValueId, DimensionId) VALUES (@vid, @d)"
            [void]$d.Parameters.Add("@vid", [System.Data.SqlDbType]::Int); $d.Parameters["@vid"].Value = [int]$vid
            [void]$d.Parameters.Add("@d", [System.Data.SqlDbType]::Int); $d.Parameters["@d"].Value = [int]$v.dim
            [void]$d.ExecuteNonQuery()
        }
    }
    $u = New-Cmd "UPDATE TsDynDataEntity SET Json = @new WHERE EntityId = @id AND Json = @old"
    [void]$u.Parameters.Add("@new", [System.Data.SqlDbType]::NVarChar, -1); $u.Parameters["@new"].Value = [string]$payload.group_new
    [void]$u.Parameters.Add("@old", [System.Data.SqlDbType]::NVarChar, -1); $u.Parameters["@old"].Value = [string]$payload.group_old
    [void]$u.Parameters.Add("@id", [System.Data.SqlDbType]::Int); $u.Parameters["@id"].Value = [int]$payload.group_entity
    $n = $u.ExecuteNonQuery()
    if ($n -ne 1) { throw "ordre du groupe: $n rangee(s) touchee(s), attendu 1 (Json modifie depuis le plan?)" }

    # Relecture complete DANS la transaction.
    $r = New-Cmd "SELECT CONVERT(nvarchar(max), Json) FROM TsDynDataEntity WHERE EntityId = @id"
    [void]$r.Parameters.Add("@id", [System.Data.SqlDbType]::Int); $r.Parameters["@id"].Value = [int]$payload.group_entity
    $jsonNow = [string]$r.ExecuteScalar()
    if ($jsonNow -ne [string]$payload.group_new) { throw "relecture: le Json du groupe relu differe du plan" }
    $total = 0
    foreach ($e in $payload.entities) {
        $q = New-Cmd @"
SELECT COUNT(*) FROM TsDynDataValue v
JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId
WHERE v.EntityId = @e
"@
        [void]$q.Parameters.Add("@e", [System.Data.SqlDbType]::Int); $q.Parameters["@e"].Value = $ids[$e.guid]
        $dims = [int]$q.ExecuteScalar()
        $q2 = New-Cmd "SELECT COUNT(*) FROM TsDynDataValue WHERE EntityId = @e"
        [void]$q2.Parameters.Add("@e", [System.Data.SqlDbType]::Int); $q2.Parameters["@e"].Value = $ids[$e.guid]
        $all = [int]$q2.ExecuteScalar()
        if (($all - $dims) -ne [int]$e.base_count -or $dims -ne [int]$e.dim_count) {
            throw "relecture: $($e.guid) porte $all valeur(s) dont $dims dimensionnee(s), attendu $($e.base_count)+$($e.dim_count)"
        }
        $total += $all
    }
    if ($mode -eq "rehearse") {
        $tx.Rollback()
        $conn.Close()
        "REPETITION OK: $total valeur(s) ecrite(s) et relue(s), ordre relu, transaction ANNULEE (ROLLBACK)"
        "ROLLBACK: etat rendu a l'etat d'avant"
        exit 0
    }
    $tx.Commit()
    $conn.Close()
    "COMMIT OK: $total valeur(s), $($payload.entities.Count) entite(s), ordre du groupe reecrit"
    exit 0
}
catch {
    try { $tx.Rollback() } catch { }
    try { $conn.Close() } catch { }
    "ECHEC (ROLLBACK): " + $_.Exception.Message
    exit 1
}
"""


def run_writer(cs, mode, payload):
    import os
    with tempfile.TemporaryDirectory(prefix="p2372-") as tmp:
        pf = pathlib.Path(tmp) / "payload.json"
        pf.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        env = os.environ.copy()
        env.update(P2372_CS=cs, P2372_PAYLOAD=str(pf), P2372_MODE=mode)
        proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                               WRITER_PS], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=env)
        sys.stdout.write(proc.stdout or "")
        if proc.returncode != 0 and proc.stderr:
            sys.stderr.write((proc.stderr or "")[:800] + "\n")
        return proc.returncode


def build_payload(cards, ops, live, group_new):
    entities = []
    values = []
    for o in ops:
        if o["op"] == "insert_entity":
            v = cards[o["guid"]]["values"]
            entities.append({
                "guid": o["guid"], "app": o["app"], "content_type": o["content_type"],
                "base_count": sum(1 for f, d, x in v if d == 0),
                "dim_count": sum(1 for f, d, x in v if d != 0),
            })
        elif o["op"] == "insert_value":
            values.append({"guid": o["guid"], "field": o["field"], "dim": o["dim"],
                           "value": o["value"]})
    return {"entities": entities, "values": values,
            "group_entity": GROUP_ENTITY, "group_old": live["json"],
            "group_new": group_new}


# --------------------------------------------------------------------------- inverse

def inverse_sql(ops, payload, stamp):
    """L'inverse, ecrit AVANT la pose, garde sur la valeur posee.

    Trois gardes, TOUTES posees avant la premiere ecriture, et un THROW qui nomme la
    sienne : le Json du groupe doit valoir group_new (50001), chaque entite doit exister
    (50002), chaque valeur doit valoir celle du plan, sur son attribut, son content type
    et sa dimension (50003). Sinon il ne fait RIEN et le dit.

    La troisieme garde manquait : les DELETE ne portaient que GUID+AppId, donc une
    valeur editee entre la pose et l'inverse etait supprimee sans un mot, alors que
    cette docstring l'annoncait (contre-revue po-2024, F4, #2530).
    """
    def q(s):
        return "N'" + str(s).replace("'", "''") + "'"
    apps = {e["guid"]: e["app"] for e in payload["entities"]}
    cts = {e["guid"]: e["content_type"] for e in payload["entities"]}
    lines = []
    lines.append("-- inverse #135 P23-72, genere le " + stamp)
    lines.append("-- Ne touche une ligne que si elle vaut encore ce que la pose y a ecrit.")
    lines.append("-- Gardes : 1 Json du groupe, 2 presence des entites, 3 valeur de chaque ligne.")
    lines.append("SET XACT_ABORT ON; BEGIN TRANSACTION;")
    lines.append("DECLARE @g INT = %d;" % GROUP_ENTITY)
    lines.append("IF EXISTS (SELECT 1 FROM TsDynDataEntity WHERE EntityId = @g "
                 "AND (Json IS NULL OR Json <> %s))" % q(payload["group_new"]))
    lines.append("    THROW 50001, 'le Json du groupe ne vaut plus ce que la pose y a ecrit', 1;")
    for e in payload["entities"]:
        lines.append("IF NOT EXISTS (SELECT 1 FROM TsDynDataEntity "
                     "WHERE EntityGuid = %s AND AppId = %d)" % (q(e["guid"]), e["app"]))
        lines.append("    THROW 50002, %s, 1;"
                     % q("entite absente: %s (la pose a-t-elle ete jouee ?)" % e["guid"]))
    for v in payload["values"]:
        lines.append(
            "IF NOT EXISTS (SELECT 1 FROM TsDynDataValue v "
            "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId "
            "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
            "JOIN TsDynDataContentType ct ON ct.ContentTypeId = a.ContentTypeId "
            "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId "
            "WHERE e.EntityGuid = %s AND e.AppId = %d AND ct.Name = %s AND ct.AppId = %d "
            "AND a.StaticName = %s AND a.TransDeletedId IS NULL "
            "AND COALESCE(vd.DimensionId, 0) = %d AND v.Value = %s)"
            % (q(v["guid"]), apps[v["guid"]], q(cts[v["guid"]]), apps[v["guid"]],
               q(v["field"]), v["dim"], q(v["value"])))
        lines.append("    THROW 50003, %s, 1;"
                     % q("la valeur %s (dim %d) de %s ne vaut plus ce que la pose y a ecrit"
                         % (v["field"], v["dim"], v["guid"])))
    lines.append("UPDATE TsDynDataEntity SET Json = %s WHERE EntityId = @g;" % q(payload["group_old"]))
    for e in payload["entities"]:
        lines.append("DELETE vd FROM TsDynDataValueDimension vd "
                     "JOIN TsDynDataValue v ON v.ValueId = vd.ValueId "
                     "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId "
                     "WHERE e.EntityGuid = %s AND e.AppId = %d;"
                     % (q(e["guid"]), e["app"]))
        lines.append("DELETE v FROM TsDynDataValue v "
                     "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId "
                     "WHERE e.EntityGuid = %s AND e.AppId = %d;" % (q(e["guid"]), e["app"]))
        lines.append("DELETE FROM TsDynDataEntity WHERE EntityGuid = %s AND AppId = %d;"
                     % (q(e["guid"]), e["app"]))
    lines.append("COMMIT TRANSACTION;")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- synthetique

FIXTURE_SQL = """
CREATE TABLE TsDynDataContentType (ContentTypeId INTEGER PRIMARY KEY, Name TEXT, AppId INTEGER,
                                   TransDeletedId INTEGER);
CREATE TABLE TsDynDataAttribute (AttributeId INTEGER PRIMARY KEY, StaticName TEXT, Type TEXT,
                                 ContentTypeId INTEGER, SortOrder INTEGER, TransDeletedId INTEGER);
CREATE TABLE TsDynDataEntity (EntityId INTEGER PRIMARY KEY AUTOINCREMENT, EntityGuid TEXT,
                              ContentTypeId INTEGER, AppId INTEGER, Json TEXT, TransDeletedId INTEGER);
CREATE TABLE TsDynDataValue (ValueId INTEGER PRIMARY KEY AUTOINCREMENT, EntityId INTEGER,
                             AttributeId INTEGER, Value TEXT);
CREATE TABLE TsDynDataValueDimension (ValueId INTEGER, DimensionId INTEGER);
CREATE TABLE TsDynDataDimension (DimensionId INTEGER PRIMARY KEY, CultureCode TEXT, Active INTEGER);
"""

FIXTURE_EXISTING = [
    "6A24AE92-8177-44EF-841B-6A7C41937597",
    "CA1C2089-0000-0000-0000-000000000002",
    "D19EAD6C-0000-0000-0000-000000000003",
    "C50AC298-0283-46F8-A86D-72E5115F7BF5",
    "C0CAF546-0000-0000-0000-000000000005",
    "830C93A5-68F0-423B-B385-20E72251A3CC",
]


def build_fixture():
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(FIXTURE_SQL)
    db.execute("INSERT INTO TsDynDataContentType VALUES (352,'Link',33,NULL)")
    db.execute("INSERT INTO TsDynDataContentType VALUES (200,'2SexyContent-ContentGroup',33,NULL)")
    for i, f in enumerate(FIELDS):
        db.execute("INSERT INTO TsDynDataAttribute VALUES (?,?,?,?,?,NULL)",
                   (100 + i, f, FIELD_TYPES[f], 352, i))
    for lang, dim in DIMS.items():
        db.execute("INSERT INTO TsDynDataDimension VALUES (?,?,1)", (dim, lang + "-XX"))
    db.execute("INSERT INTO TsDynDataEntity VALUES (10071,?,200,33,?,NULL)",
               ("4F78B707-0000-0000-0000-000000000001",
                json.dumps({"Template": "feae2860-0000-0000-0000-000000000001",
                            "Content": FIXTURE_EXISTING})))
    for i, g in enumerate(FIXTURE_EXISTING):
        db.execute("INSERT INTO TsDynDataEntity VALUES (?,?,352,33,NULL,NULL)",
                   (20000 + i, g))
    db.commit()
    return db


def play_sqlite(db, cards, ops, payload):
    """Joue les operations sur la cible synthetique : creation, valeurs, ordre."""
    ids = {}
    for e in payload["entities"]:
        cur = db.execute("INSERT INTO TsDynDataEntity (EntityGuid, ContentTypeId, AppId, Json) "
                         "SELECT ?, ContentTypeId, ?, NULL FROM TsDynDataContentType "
                         "WHERE Name = ? AND AppId = ?",
                         (e["guid"], e["app"], e["content_type"], e["app"]))
        if cur.rowcount != 1:
            raise SystemExit("cible synthetique: content type introuvable")
        ids[e["guid"]] = cur.lastrowid
    for v in payload["values"]:
        aid = db.execute("SELECT AttributeId FROM TsDynDataAttribute WHERE StaticName = ?",
                         (v["field"],)).fetchone()[0]
        cur = db.execute("INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) VALUES (?,?,?)",
                         (ids[v["guid"]], aid, v["value"]))
        if v["dim"]:
            db.execute("INSERT INTO TsDynDataValueDimension VALUES (?,?)", (cur.lastrowid, v["dim"]))
    cur = db.execute("UPDATE TsDynDataEntity SET Json = ? WHERE EntityId = ? AND Json = ?",
                     (payload["group_new"], payload["group_entity"], payload["group_old"]))
    if cur.rowcount != 1:
        raise SystemExit("cible synthetique: l'ordre n'a pas ete ecrit une seule fois")
    db.commit()
    return ids


def snapshot(db):
    """Etat complet, comparable : entites, valeurs, dimensions, Json du groupe."""
    return {
        "entities": [tuple(r) for r in db.execute(
            "SELECT EntityId, EntityGuid, ContentTypeId, AppId, Json FROM TsDynDataEntity "
            "ORDER BY EntityId")],
        "values": [tuple(r) for r in db.execute(
            "SELECT ValueId, EntityId, AttributeId, Value FROM TsDynDataValue ORDER BY ValueId")],
        "dims": [tuple(r) for r in db.execute(
            "SELECT ValueId, DimensionId FROM TsDynDataValueDimension ORDER BY ValueId")],
    }


def read_back(db, cards, ids):
    """Relecture : ce que la base porte, compare au registre."""
    out = {}
    for guid, card in cards.items():
        rows = db.execute(
            "SELECT a.StaticName AS f, COALESCE(vd.DimensionId, 0) AS d, v.Value AS val "
            "FROM TsDynDataValue v JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
            "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId "
            "WHERE v.EntityId = ?", (ids[guid],)).fetchall()
        got = sorted((r["f"], r["d"], r["val"]) for r in rows)
        want = sorted(card["values"])
        if got != want:
            raise SystemExit("relecture: %s differe du registre (%d vs %d valeurs)"
                             % (guid, len(got), len(want)))
        out[guid] = got
    return out


def play_inverse(db, payload):
    """L'inverse du plan, joue sur la cible synthetique, avec ses TROIS gardes.

    Toutes les gardes sont posees avant la premiere ecriture : si l'une refuse, l'etat
    reste celui de la pose. C'est la propriete que F4 exigeait de mesurer : un inverse
    qui supprime quand meme une ligne editee ne garde rien.
    """
    row = db.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = ?",
                     (payload["group_entity"],)).fetchone()
    if row is None or row[0] != payload["group_new"]:
        raise SystemExit("inverse: le Json du groupe ne vaut plus ce que la pose y a ecrit")
    apps = {e["guid"]: e["app"] for e in payload["entities"]}
    for e in payload["entities"]:
        if db.execute("SELECT 1 FROM TsDynDataEntity WHERE EntityGuid = ? AND AppId = ?",
                      (e["guid"], e["app"])).fetchone() is None:
            raise SystemExit("inverse: entite absente: %s (la pose a-t-elle ete jouee ?)"
                             % e["guid"])
    for v in payload["values"]:
        app = apps[v["guid"]]
        found = db.execute(
            "SELECT COUNT(*) FROM TsDynDataValue v "
            "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId "
            "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
            "JOIN TsDynDataContentType ct ON ct.ContentTypeId = a.ContentTypeId "
            "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId "
            "WHERE e.EntityGuid = ? AND e.AppId = ? AND ct.AppId = ? "
            "AND a.StaticName = ? AND a.TransDeletedId IS NULL "
            "AND COALESCE(vd.DimensionId, 0) = ? AND v.Value = ?",
            (v["guid"], app, app, v["field"], v["dim"], v["value"])).fetchone()[0]
        if not found:
            raise SystemExit("inverse: la valeur %s (dim %d) de %s ne vaut plus ce que la "
                             "pose y a ecrit" % (v["field"], v["dim"], v["guid"]))
    db.execute("UPDATE TsDynDataEntity SET Json = ? WHERE EntityId = ?",
               (payload["group_old"], payload["group_entity"]))
    for e in payload["entities"]:
        db.execute("DELETE FROM TsDynDataValueDimension WHERE ValueId IN ("
                   "SELECT v.ValueId FROM TsDynDataValue v JOIN TsDynDataEntity e "
                   "ON e.EntityId = v.EntityId WHERE e.EntityGuid = ? AND e.AppId = ?)",
                   (e["guid"], e["app"]))
        db.execute("DELETE FROM TsDynDataValue WHERE EntityId IN ("
                   "SELECT EntityId FROM TsDynDataEntity WHERE EntityGuid = ? AND AppId = ?)",
                   (e["guid"], e["app"]))
        db.execute("DELETE FROM TsDynDataEntity WHERE EntityGuid = ? AND AppId = ?",
                   (e["guid"], e["app"]))
    db.commit()


# --------------------------------------------------------------------------- self-test

def self_test(registry):
    rows = load_registry(registry)
    guids = [g for g, _, _ in CARD_SPECS]
    cards = cards_from_registry(rows, guids)
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        if not cond:
            print("ECHEC  %s  %s" % (name, detail))

    # 1. le contenu lu est celui attendu
    check("R1 trois cartes, 34 valeurs chacune",
          all(len(c["values"]) == 34 for c in cards.values()),
          str({g: len(c["values"]) for g, c in cards.items()}))
    base = {g: sum(1 for f, d, v in c["values"] if d == 0) for g, c in cards.items()}
    check("R2 six valeurs de base par carte, 28 dimensionnees",
          all(v == 6 for v in base.values()), str(base))
    check("R3 Icon n'a aucune valeur (champ vide au registre)",
          all(not any(f == "Icon" for f, d, v in c["values"]) for c in cards.values()))
    check("R4 les quatre champs traduits portent 8 langues",
          all(len({d for f, d, v in c["values"] if f == "Title"}) == 8
              for c in cards.values()))
    check("R5 aucune valeur vide",
          all(v.strip() != "" for c in cards.values() for f, d, v in c["values"]))
    check("R6 pas de contamination : fr != en sur les champs traduits",
          all(c["fields"][f]["fr"] != c["fields"][f]["en"]
              for c in cards.values() for f in ("Title", "Description", "Link", "LinkText")))

    # 2. la cible synthetique : creation, ordre, relecture, inverse
    db = build_fixture()
    before = snapshot(db)
    live_json = db.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071").fetchone()[0]
    current = _current_order(live_json)
    ops, new_list = build_ops(cards, guids, DEFAULT_ANCHOR, current)
    group_new = rewrite_group_json(live_json, current, new_list)
    payload = build_payload(cards, ops, {"json": live_json}, group_new)
    ids = play_sqlite(db, cards, ops, payload)
    read_back(db, cards, ids)
    check("R7 apres pose : l'ordre porte les 9 cartes",
          _current_order(db.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071")
                         .fetchone()[0]) == new_list)
    check("R8 les 3 nouvelles cartes suivent l'ancre dans l'ordre demande",
          _current_order(db.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071")
                         .fetchone()[0])[1:4] == guids)
    check("R9 le reste du Json (template) est intact",
          json.loads(group_new)["Template"] == json.loads(live_json)["Template"])
    play_inverse(db, payload)
    after = snapshot(db)
    check("R10 inverse : etat octet pour octet egal a l'etat d'avant", after == before)

    # 3. controles inverses : ce que le modele DOIT refuser, et ce QU'IL DIT
    #    Le motif est exige : un refus qui cesse de NOMMER sa cause passerait sinon sans
    #    un rouge (contre-revue po-2024, F2, #2530). Un accident (exception autre que
    #    SystemExit) n'est pas un refus : il compte comme echec du controle.
    def refused_message(fn):
        """Le message du refus, ou la trace de ce qui n'est PAS un refus."""
        try:
            fn()
        except SystemExit as exc:
            return str(exc)
        except Exception as exc:
            return "accident (%s: %s)" % (type(exc).__name__, exc)
        return "aucun refus"

    def refuses(name, fn, motif):
        msg = refused_message(fn)
        check(name, motif in msg, "message %r (attendu %r)" % (msg[:160], motif))

    refuses("C1 ancre absente de l'ordre", lambda: build_ops(
        cards, guids, "00000000-0000-0000-0000-000000000000", current),
        "ancre absente de l'ordre courant")
    refuses("C2 carte deja presente", lambda: build_ops(
        cards, [FIXTURE_EXISTING[0]] + guids[1:], DEFAULT_ANCHOR, current),
        "carte deja presente dans le groupe")
    refuses("C3 ordre courant introuvable dans le Json", lambda: locate_order(
        json.dumps({"Content": ["x"]}), current),
        "ne porte pas UNE liste egale a l'ordre courant")
    refuses("C4 Json sans liste de GUID", lambda: _current_order('{"a": 1}'),
            "porte 0 liste(s) de GUID")
    refuses("C5 deux listes candidates", lambda: _current_order(
        json.dumps({"Content": current, "Autre": current})),
        "porte 2 liste(s) de GUID")
    refuses("C6 doublon dans le nouvel ordre", lambda: rewrite_group_json(
        live_json, current, current + [current[0]]), "doublon dans le nouvel ordre")
    # C7 : un type de champ qui ne correspond pas au contrat du content type. La ligne
    # est MUTEE dans une copie du registre, puis relue par le meme lecteur.
    bad_rows = copy.deepcopy(rows)
    for r in bad_rows:
        if r["entity_guid"].upper() == guids[0] and r["field"] == "Link":
            r["field_type"] = "String"
            break
    refuses("C7 type de champ non conforme au contrat", lambda: cards_from_registry(
        bad_rows, guids), "type de champ inattendu pour")

    # C8-C11 : la preuve du ROLLBACK compare deux etats relus par le meme instrument.
    # On l'eprouve sur des etats fabriques : identiques, un caractere change a longueur
    # EGALE, et un ordre permute.
    st = {"json": live_json, "current_guids": list(current)}
    st_same = {"json": live_json, "current_guids": list(current)}
    i = live_json.index('"') + 1
    st_char = {"json": live_json[:i] + ("X" if live_json[i] != "X" else "Y") + live_json[i + 1:],
               "current_guids": list(current)}
    st_ord = {"json": live_json, "current_guids": list(reversed(current))}
    v, _ = compare_states(st, st_same)
    check("C8 etat identique : rendu conforme", v is True)
    v, l = compare_states(st, st_char)
    check("C9 un caractere change a longueur egale : ecart vu",
          v is False and len(st_char["json"]) == len(live_json))
    v, _ = compare_states(st, st_ord)
    check("C10 ordre permute : ecart vu", v is False)
    # C11 : le comparateur NAIF est construit, puis confronte a `compare_states` sur le
    # meme couple d'etats. Les deux doivent diverger : sinon l'egalite caracteres n'est
    # pas ce qui porte le verdict.
    check("C11 controle inverse : le comparateur de longueurs SEUL dit conforme, "
          "compare_states dit ecart",
          length_only(st, st_char) is True and compare_states(st, st_char)[0] is False,
          "length_only=%r compare_states=%r" % (length_only(st, st_char),
                                                compare_states(st, st_char)[0]))

    # C12-C14 : l'inverse a TROIS gardes, et il ne touche rien quand une seule refuse.
    def posed():
        d0 = build_fixture()
        j0 = d0.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071").fetchone()[0]
        c0 = _current_order(j0)
        o0, nl0 = build_ops(cards, guids, DEFAULT_ANCHOR, c0)
        p0 = build_payload(cards, o0, {"json": j0}, rewrite_group_json(j0, c0, nl0))
        play_sqlite(d0, cards, o0, p0)
        return d0, p0

    def wipe_entity(d0, guid):
        d0.execute("DELETE FROM TsDynDataValueDimension WHERE ValueId IN ("
                   "SELECT v.ValueId FROM TsDynDataValue v JOIN TsDynDataEntity e "
                   "ON e.EntityId = v.EntityId WHERE e.EntityGuid = ?)", (guid,))
        d0.execute("DELETE FROM TsDynDataValue WHERE EntityId IN "
                   "(SELECT EntityId FROM TsDynDataEntity WHERE EntityGuid = ?)", (guid,))
        d0.execute("DELETE FROM TsDynDataEntity WHERE EntityGuid = ?", (guid,))

    d, p0 = posed()
    d.execute("UPDATE TsDynDataValue SET Value = 'x' WHERE EntityId = "
              "(SELECT EntityId FROM TsDynDataEntity WHERE EntityGuid = ?) "
              "AND ValueId = (SELECT MIN(ValueId) FROM TsDynDataValue v2 "
              "JOIN TsDynDataEntity e2 ON e2.EntityId = v2.EntityId "
              "WHERE e2.EntityGuid = ?)", (guids[0], guids[0]))
    d.commit()
    posed_state = snapshot(d)
    msg = refused_message(lambda: play_inverse(d, p0))
    check("C12 inverse : une valeur editee apres la pose est refusee (motif nomme)",
          "ne vaut plus ce que la pose y a ecrit" in msg, msg[:160])
    check("C13 inverse refuse : l'etat reste celui de la pose, aucune ligne supprimee",
          snapshot(d) == posed_state)

    d, p0 = posed()
    wipe_entity(d, guids[0])
    d.commit()
    msg = refused_message(lambda: play_inverse(d, p0))
    check("C14 inverse : une entite absente est refusee (motif nomme)",
          "entite absente" in msg, msg[:160])

    # C15-C16 : l'inverse GENERE porte les trois gardes, toutes avant la premiere
    # ecriture. C'est l'artefact que web2 jouera, pas seulement le rejeu synthetique.
    sql = inverse_sql(ops, payload, "20260101T000000Z")
    counts = (sql.count("THROW 50001"), sql.count("THROW 50002"), sql.count("THROW 50003"))
    check("C15 inverse : une garde 50001, une 50002 par entite, une 50003 par valeur",
          counts == (1, len(payload["entities"]), len(payload["values"])),
          "trouvees %s, attendu %s" % (counts, (1, len(payload["entities"]),
                                               len(payload["values"]))))
    check("C16 inverse : aucun DELETE avant la derniere garde",
          sql.index("DELETE") > sql.rindex("THROW"))

    # 4. mutants : chacun doit rougir SA regle, par le mecanisme attendu
    #    Le seau est exige : un mutant qui echoue par accident (une exception qui n'est
    #    pas un refus nomme) n'a rien eprouve de la garde (contre-revue po-2024, F2).
    def mutant_verdict(mutate):
        d2 = build_fixture()
        j = d2.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071").fetchone()[0]
        cur = _current_order(j)
        o2, nl2 = build_ops(cards, guids, DEFAULT_ANCHOR, cur)
        gn2 = rewrite_group_json(j, cur, nl2)
        p2 = build_payload(cards, o2, {"json": j}, gn2)
        mutate(p2, nl2)
        try:
            i2 = play_sqlite(d2, cards, o2, p2)
            read_back(d2, cards, i2)
            got = _current_order(d2.execute(
                "SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071").fetchone()[0])
            if got != nl2:
                return True, "ordre"
            return False, "aucun"
        except SystemExit as exc:
            return True, "refus: %s" % exc
        except Exception as exc:
            return False, "accident (%s: %s)" % (type(exc).__name__, exc)

    def mutant(name, mutate, seau):
        killed, detail = mutant_verdict(mutate)
        check("M %s : %s" % (name, detail), killed and seau in detail,
              "" if killed and seau in detail else "attendu un %r" % seau)

    mutant("une valeur retiree", lambda p, nl: p["values"].pop(), "relecture")

    def _drop_dim(p, nl):
        # Le PREMIER porteur d'une dimension, pas la premiere valeur : la premiere est
        # une base fr, et la ramener a 0 ne changerait rien (mutant qui ne mute rien).
        i = next(k for k, v in enumerate(p["values"]) if v["dim"] != 0)
        p["values"][i]["dim"] = 0

    mutant("une dimension debranchee", _drop_dim, "relecture")
    mutant("ordre sans la deuxieme carte", lambda p, nl: (
        p.update({"group_new": rewrite_group_json(
            p["group_old"], _current_order(p["group_old"]), [g for g in nl if g != nl[2]])})),
        "ordre")
    mutant("valeur alteree", lambda p, nl: p["values"][0].update({"value": "x"}), "relecture")

    # C17 : le harnais lui-meme. Un accident du payload (champ inconnu : `fetchone()`
    # rend None, l'indice leve TypeError) ne doit PAS etre compte comme mutant tue.
    def _accident(p, nl):
        p["values"][0]["field"] = "Nope"

    killed, detail = mutant_verdict(_accident)
    check("C17 un accident du payload n'est pas compte comme mutant tue",
          killed is False and detail.startswith("accident"), detail)

    # C18-C19 : F3. La lecture d'APRES une repetition dont le ROLLBACK a echoue. Le stub
    # remplace la couche d'export et rend, dans l'ordre des appels de `read_live`, le
    # schema, le groupe, les attributs, les dimensions, puis les cartes PRESENTES - donc
    # l'etat exact que le verdict doit pouvoir nommer.
    def stub_live():
        q = []
        q.append([{"tbl": t, "col": c, "nullable": 1, "has_default": 0, "is_identity": 0}
                  for t, cols in REQUIRED_COLUMNS.items() for c in sorted(cols)])
        q.append([{"app": APP, "ct_name": GROUP_CT_NAME, "json": live_json}])
        q.append([{"static_name": f, "attribute_id": 100 + k, "type": FIELD_TYPES[f]}
                  for k, f in enumerate(FIELDS)])
        q.append([{"dimension_id": d, "culture": lang, "active": 1}
                  for lang, d in DIMS.items()])
        q.append([{"guid": guids[0], "app": APP}])

        class Mod:
            @staticmethod
            def run_query(cs, sql):
                return q.pop(0)
        return lambda: Mod

    saved_export = globals()["_export_module"]
    try:
        globals()["_export_module"] = stub_live()
        msg = refused_message(lambda: read_live("cs", guids))
        check("C18 'cartes presentes', garde de plan : le refus tombe et nomme les cartes",
              "carte(s) deja presente(s) dans la base" in msg, msg[:160])
        globals()["_export_module"] = stub_live()
        after_live, refus = None, ""
        try:
            after_live = read_live("cs", guids, preconditions=False)
        except SystemExit as exc:
            refus = str(exc)
        check("C19 meme etat, preconditions relachees : la lecture d'apres PASSE, "
              "le verdict de ROLLBACK peut donc parler",
              after_live is not None and after_live["current_guids"] == list(current),
              refus[:160])
    finally:
        globals()["_export_module"] = saved_export

    ok = sum(1 for _, c, _ in checks if c)
    for name, cond, detail in checks:
        print("%s  %s" % ("ok   " if cond else "ECHEC", name))
    print("self-test : %d controle(s), %d echec(s)" % (len(checks), len(checks) - ok))
    return 0 if ok == len(checks) else 1


# --------------------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description="P23-72 : creer 3 cartes Link et les inserer "
                                             "dans l'ordre du groupe Content (module 593).")
    ap.add_argument("--registry", default=str(REGISTRY))
    ap.add_argument("--cards", default=",".join(g for g, _, _ in CARD_SPECS))
    ap.add_argument("--order", default="", help="ordre des GUIDs a creer (defaut: CARD_SPECS)")
    ap.add_argument("--after", default=DEFAULT_ANCHOR, help="GUID existant apres lequel inserer")
    ap.add_argument("--config", default="", help="web.config servi (lecture de SiteSqlServer)")
    ap.add_argument("--backup-dir", default="", help="dossier de sauvegarde (hors depot)")
    ap.add_argument("--group-key", default="",
                    help="cle de la liste d'ordre dans le Json du groupe (defaut: auto)")
    ap.add_argument("--plan", action="store_true", help="SELECT seuls : imprime le plan")
    ap.add_argument("--rehearse", action="store_true", help="transaction + ROLLBACK")
    ap.add_argument("--apply", action="store_true", help="transaction + COMMIT")
    ap.add_argument("--self-test", action="store_true", help="contrat hors ligne")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test(args.registry)

    modes = [m for m in ("plan", "rehearse", "apply") if getattr(args, m)]
    if len(modes) != 1:
        print("REFUS : un seul mode parmi --plan, --rehearse, --apply (ou --self-test)")
        return 1
    mode = modes[0]
    if mode in ("rehearse", "apply") and not args.backup_dir:
        print("REFUS : %s exige --backup-dir (hors depot, hors webroot)" % mode)
        return 1
    if not args.config:
        print("REFUS : --config <web.config servi> est requis (SiteSqlServer)")
        return 1

    guids = [g.upper() for g in args.cards.split(",") if g.strip()]
    cards = cards_from_registry(load_registry(args.registry), guids)
    order = [g.upper() for g in args.order.split(",") if g.strip()] or list(cards)
    unknown = [g for g in order if g not in cards]
    if unknown:
        print("REFUS : --order nomme une carte hors --cards : %s" % ", ".join(unknown))
        return 1

    exp = _export_module()
    cs = exp.read_connection_string(pathlib.Path(args.config))
    live = read_live(cs, guids, args.group_key)
    current = live["current_guids"]
    ops, new_list = build_ops(cards, order, args.after.upper(), current)
    group_new = rewrite_group_json(live["json"], current, new_list)

    print(format_plan(ops, cards, current, new_list, live["dimensions"]))
    if mode == "plan":
        print("VERDICT: plan coherent, pret pour --rehearse")
        return 0

    payload = build_payload(cards, ops, live, group_new)
    if mode == "apply":
        import datetime
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        bd = pathlib.Path(args.backup_dir)
        bd.mkdir(parents=True, exist_ok=True)
        (bd / ("p2372-plan-%s.json" % stamp)).write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        (bd / ("p2372-inverse-%s.sql" % stamp)).write_text(
            inverse_sql(ops, payload, stamp), encoding="utf-8")
        print("sauvegarde : plan + inverse dans %s" % bd)
    rc = run_writer(cs, mode, payload)
    if rc != 0:
        return rc
    if mode == "rehearse":
        # Preuve du ROLLBACK : etat APRES identique a l'etat d'avant, relu par le meme
        # instrument. Le Json du groupe doit valoir celui du plan (caractere par
        # caractere) et l'ordre doit etre celui d'avant. Les pre-conditions sont
        # relachees : si le ROLLBACK a echoue, les cartes sont presentes, et c'est
        # precisement l'etat que le verdict doit pouvoir nommer (F3, #2530).
        try:
            after = read_live(cs, guids, args.group_key, preconditions=False)
        except SystemExit as exc:
            print("VERDICT: ECHEC - la relecture d'apres a refuse : %s" % exc)
            return 1
        verdict, lines = compare_states(live, after)
        for line in lines:
            print(line)
        if not verdict:
            print("VERDICT: ECHEC - la repetition n'a pas rendu l'etat d'avant")
            return 1
        print("VERDICT: repetition conforme, etat rendu a l'etat d'avant")
    return 0


if __name__ == "__main__":
    sys.exit(main())
