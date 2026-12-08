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
    ordre, relecture, et les mutants qui doivent rougir ;
  - l'inverse eprouve est l'inverse GENERE (le fichier .sql que web2 gardera), joue tel
    quel sur la cible : il n'y a pas de seconde lecture ecrite en Python, donc aucune
    divergence possible entre ce qui est joue et ce qui est garde. Chaque garde est
    eprouvee par un etat qui la fait parler, et par un etat sain qui la tait.

CE QUI EST ECRIT, ET POURQUOI (decision d'ai-01 du 07/12/2026, PR #2549 ; mesures en
lecture seule sur la base servie le meme jour, web2 - detail dans
docs/dnn-localization/135-p23-72-execution-reelle-2026-12-07.md) : une entite 2sxc ne
nait pas seule. `TsDynDataEntity` porte quatre colonnes NOT NULL sans defaut, et deux
d'entre elles pointent sur le journal. Le writer ecrit donc, dans SA transaction :
  - UNE ligne `TsDynDataTransaction` pour le lot ; sa colonne `User` porte la marque
    d'outil TOOL_USER - jamais un nom de compte ;
  - sur chaque entite creee : `TargetTypeId` LU sur les Link vivantes du content type
    (refus nomme s'il n'y a pas exactement UNE valeur distincte), `Version` = 1,
    `TransCreatedId` = `TransModifiedId` = id de la ligne de journal, et `Owner` = la
    marque (mesure : `Owner` vaut le `User` de la transaction de creation sur 11 501 des
    11 514 entites qui en portent un) ;
  - sur le groupe : `TransModifiedId` = id de la ligne, `Version` + 1 - ce que fait 2sxc
    a chaque enregistrement.
L'inverse rend le groupe (Json ET audit), supprime les trois entites, puis la ligne de
journal - seulement si elle porte encore la marque et si aucune AUTRE entite ne la
reference ; sinon il ne fait RIEN et le dit.

CE QUE CET OUTIL NE PROUVE PAS (declare, jamais suppose) : la semantique T-SQL de
l'inverse (THROW, XACT_ABORT, le classement de la base : une comparaison de texte y suit
le classement de la colonne, insensible a la casse par defaut, et, d'apres la
documentation de SQL Server, ignore les espaces de fin - NON MESURE ici - alors que le
rejeu compare octet par octet : la garde de production est MOINS stricte que son rejeu
sur un ecart de casse ou d'espaces de fin) ; l'effet sert apres la pose (cache 2sxc,
recyclage du pool) ; le rendu visuel de la page. Le writer lui-meme ne peut pas etre joue
sur le banc : son TEXTE est sous contrat (`check_writer_contract`), et c'est le
`--rehearse` sur la base servie qui le prouve, ligne a ligne. Les trois modes sont joues
par web2.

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
import re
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

# Mesure du 07/12/2026 (lecture seule, base servie) : le groupe 10071 porte le content type
# 1, `Default (built in)` ; l'app 33 ne porte AUCUN type nomme `2SexyContent-ContentGroup`
# (ses types proches sont `Content`, 29 entites, et `ContentListHeader`, 9 - autres choses).
# Le nom du type ne distingue donc pas le groupe : ce qui le distingue est la FORME de son
# Json, l'enveloppe 2sxc de l'onglet Content, mesuree ainsi (633 caracteres) :
#   {"_": {"V": 1}, "Entity": {"Id": ..., "Version": 7, "Guid": "...",
#     "Type": {"Name": "Default (built in)", "Id": "1"},
#     "Attributes": {"Entity": {
#       "Content": {"*": [6 GUID]}, "ListContent": {"*": []},
#       "Presentation": {"*": [null x 6]}, "ListPresentation": {"*": []},
#       "Template": {"*": [1 GUID]}}}, "Owner": "..."}}
# Chaque attribut est un OBJET a la cle `*` (mesure du 07/12) : c'est pourquoi le
# chemin de l'ordre finit par `*`, et pourquoi `Content` et `Presentation` sont
# paralleles (269 groupes lus, 0 ecart de longueur).
GROUP_CT_NAMES = ("2SexyContent-ContentGroup", "Default (built in)")
GROUP_ORDER_PATH = ["Entity", "Attributes", "Entity", "Content", "*"]
GROUP_ENTITY = 10071

# La marque d'outil que le writer pose dans le journal 2sxc (decision d'ai-01 du
# 07/12/2026, PR #2549) : `TsDynDataTransaction.User` et `TsDynDataEntity.Owner` portent
# une MARQUE D'OUTIL, jamais un nom de compte. Mesure du 07/12 (lecture seule, base
# servie) : `User` est nvarchar(255), `Owner` nvarchar(250), et aucune ligne du journal
# ne portait de marque `argumentum-tool:` avant ce grain.
TOOL_USER = "argumentum-tool:135-p23-72"
_RE_TOOL_MARK = re.compile(r"argumentum-tool:[0-9]+-[a-z0-9-]+")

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
    # Les GUID se comparent SANS LA CASSE : la base sert `6a24ae92-...` en minuscules,
    # le registre et la ligne de commande ecrivent `6A24AE92-...` (mesure du 07/12 :
    # le premier `--plan` reel refusait l'ancre par la seule casse). L'ordre existant
    # garde SA graphie ; seules les cartes ajoutees portent celle du registre.
    up = {g.upper() for g in current_guids}
    if anchor.upper() not in up:
        raise SystemExit("ancre absente de l'ordre courant: %s" % anchor)
    for g in order:
        if g.upper() in up:
            raise SystemExit("carte deja presente dans le groupe: %s" % g)
    new_list = list(current_guids)
    at = [g.upper() for g in new_list].index(anchor.upper()) + 1
    for i, g in enumerate(order):
        if g.upper() in {x.upper() for x in new_list}:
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
    # La liste PRESENTATION est parallele a l'ordre : les existants gardent leur
    # emplacement, chaque GUID ajoute en recoit un a la meme position, a None.
    pres_path, pres = parallel_presentation_list(data, path)
    if len(pres) != len(node):
        raise SystemExit("Presentation porte %d emplacement(s) pour %d carte(s) : les deux "
                         "listes ne sont plus paralleles - rien n'est ecrit"
                         % (len(pres), len(node)))
    index = {g.upper(): i for i, g in enumerate(node)}
    new_pres = [pres[index[g.upper()]] if g.upper() in index else None for g in new_guids]
    node[:] = list(new_guids)
    pres[:] = new_pres
    new_text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # Postcondition : le nouveau texte porte exactement le nouvel ordre, et tout le
    # reste du document se relit a l'identique.
    check = locate_order(new_text, new_guids)
    if check != path:
        raise SystemExit("postcondition: la liste reecrite n'est pas celle lue")
    a, _ = _strip_at(_strip_at(json.loads(text), path)[0], pres_path)
    b, _ = _strip_at(_strip_at(json.loads(new_text), path)[0], pres_path)
    if a != b:
        raise SystemExit("postcondition: le reste du Json a change")
    return new_text


def reorder_group_json(text, current_guids, new_guids):
    """Reordonne le Json du groupe (W2-63) : MEME ensemble de GUID, ordre different.

    Contrairement a `rewrite_group_json` (insertion de cartes NOUVELLES), cette fonction
    n'accepte QUE des permutations : le nouvel ordre doit contenir exactement les memes
    GUID que l'ordre courant (ni ajout, ni retrait, ni doublon). La liste `Presentation`
    est deplacee EN PARALLELE : chaque emplacement suit SON guid, a la meme position.
    Le reste du document est identique APRES PARSING (postconditions via `locate_order` +
    `_strip_at`, qui comparent des structures relues, pas des octets) : la re-serialisation
    compacte peut changer la mise en forme, jamais le contenu des autres noeuds.
    """
    data = json.loads(text)
    path = locate_order(text, current_guids)
    node = data
    for step in path:
        node = node[step]
    cur_up = [g.upper() for g in node]
    new_up = [g.upper() for g in new_guids]
    if len(new_up) != len(cur_up):
        raise SystemExit("reorder : le nouvel ordre porte %d GUID pour %d existants - "
                         "seule une PERMUTATION est admise (ni ajout ni retrait)"
                         % (len(new_up), len(cur_up)))
    seen = set()
    for g in new_up:
        if g in seen:
            raise SystemExit("reorder : doublon dans le nouvel ordre: %s" % g)
        seen.add(g)
    if set(new_up) != set(cur_up):
        manquants = sorted(set(cur_up) - set(new_up))
        ajoutes = sorted(set(new_up) - set(cur_up))
        raise SystemExit("reorder : l'ensemble des GUID differe de l'ensemble present "
                         "(manquants: %s ; ajoutes: %s) - seule une PERMUTATION est admise"
                         % (", ".join(manquants) or "-", ", ".join(ajoutes) or "-"))
    if new_up == cur_up:
        raise SystemExit("reorder : le nouvel ordre est identique a l'ordre courant - "
                         "rien a ecrire")
    pres_path, pres = parallel_presentation_list(data, path)
    if len(pres) != len(node):
        raise SystemExit("reorder : Presentation porte %d emplacement(s) pour %d carte(s) : "
                         "les deux listes ne sont plus paralleles - rien n'est ecrit"
                         % (len(pres), len(node)))
    index = {g.upper(): i for i, g in enumerate(node)}
    new_pres = [pres[index[g.upper()]] for g in new_guids]
    node[:] = list(new_guids)
    pres[:] = new_pres
    new_text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    check = locate_order(new_text, new_guids)
    if check != path:
        raise SystemExit("reorder, postcondition: la liste reecrite n'est pas celle lue")
    a, _ = _strip_at(_strip_at(json.loads(text), path)[0], pres_path)
    b, _ = _strip_at(_strip_at(json.loads(new_text), path)[0], pres_path)
    if a != b:
        raise SystemExit("reorder, postcondition: le reste du Json a change")
    return new_text


def parallel_presentation_list(doc, order_path):
    """Le chemin et la liste `Presentation` paralleles a l'ordre, ou un refus NOMME.
    Mesure du 07/12/2026 sur la base servie (app 33) : 269 groupes lus, aucun ecart de
    longueur entre `Content` et `Presentation` ; les 6 emplacements de 10071 valent
    `None` (aucune presentation par item). Un GUID ajoute a l'ordre prend donc un
    emplacement a la MEME position, `None` : laisser les deux listes de longueurs
    differentes produirait un document qu'aucun groupe servi ne porte.
    """
    if not order_path or order_path[-1] != "*" or len(order_path) < 3:
        raise SystemExit("chemin d'ordre inattendu (attendu ...<cle>.*) : %s"
                         % ".".join(str(x) for x in order_path))
    parent_path = order_path[:-2]
    node = doc
    for step in parent_path:
        node = node[step]
    sibling = node.get("Presentation") if isinstance(node, dict) else None
    if not isinstance(sibling, dict) or not isinstance(sibling.get("*"), list):
        raise SystemExit("le groupe n'a pas de liste Presentation au parent de l'ordre "
                         "(absente ou de forme inattendue) - rien n'est ecrit")
    return parent_path + ["Presentation", "*"], sibling["*"]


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
       c.is_identity AS is_identity, c.max_length AS max_length,
       CASE WHEN dc.object_id IS NULL THEN 0 ELSE 1 END AS has_default
FROM sys.tables t
JOIN sys.columns c ON c.object_id = t.object_id
JOIN sys.types ty ON ty.user_type_id = c.user_type_id
LEFT JOIN sys.default_constraints dc
       ON dc.parent_object_id = t.object_id AND dc.parent_column_id = c.column_id
WHERE t.name IN ('TsDynDataEntity','TsDynDataValue','TsDynDataValueDimension',
                 'TsDynDataAttribute','TsDynDataContentType','TsDynDataDimension',
                 'TsDynDataTransaction','TsDynDataTargetType')
ORDER BY t.name, c.column_id;
"""

GROUP_SQL = """
SET NOCOUNT ON;
SELECT TOP 1 e.EntityId AS entity_id, e.AppId AS app, ct.Name AS ct_name,
       CONVERT(nvarchar(max), e.Json) AS json,
       e.Version AS version, e.TransCreatedId AS created_id, e.TransModifiedId AS modified_id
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

# Defaut 4 (mesure du 07/12/2026, premier `--plan` reel) : la requete demandait
# `CultureCode`, colonne qui n'existe pas dans le schema servi (2sxc 22). La culture
# d'une dimension se lit dans `ExternalKey` (P23-86) ; une dimension sans ExternalKey
# est refusee avant toute ecriture.
DIM_SQL = """
SET NOCOUNT ON;
SELECT DimensionId AS dimension_id, ExternalKey AS culture, Active AS active
FROM TsDynDataDimension WHERE DimensionId IN (%s);
"""

REQUIRED_COLUMNS = {
    "TsDynDataEntity": {"EntityGuid", "ContentTypeId", "AppId", "Json", "TargetTypeId", "Version",
                        "TransCreatedId", "TransModifiedId", "Owner"},
    "TsDynDataTransaction": {"TransactionId", "Timestamp", "User"},
    "TsDynDataTargetType": {"TargetTypeId", "Name"},
    "TsDynDataValue": {"EntityId", "AttributeId", "Value"},
    "TsDynDataValueDimension": {"ValueId", "DimensionId"},
    # La culture d'une dimension se lit dans ExternalKey : la table 2sxc 22 n'a pas de
    # CultureCode (dessin 2021, P23-86). Mesure du 07/12 : 7 colonnes, ExternalKey =
    # 'en-US'..'zh-CN' pour 31..37.
    "TsDynDataDimension": {"DimensionId", "ExternalKey", "Active"},
}


def _bit(v):
    """Un drapeau du transport REEL : `458-eav-content-export.py` (l.269) convertit
    CHAQUE colonne en chaine (`[string]$reader.GetValue($i)`), donc une colonne `bit`
    arrive ici en 'True'/'False', jamais en 1/0.

    Mesure du 07/12/2026 sur la base servie : `check_schema` faisait `int('False')` et
    levait `ValueError: invalid literal for int() with base 10: 'False'` - le `--plan`
    ne pouvait pas lire le schema. Le banc du self-test (cible SQLite) porte des
    entiers : il ne pouvait pas le voir, d'ou les controles C31-C33, qui prennent la
    forme du transport et non celle du banc.
    """
    if isinstance(v, bool):
        return 1 if v else 0
    s = str(v).strip().lower()
    if s in ("1", "true"):
        return 1
    if s in ("0", "false"):
        return 0
    raise SystemExit("drapeau illisible (attendu 0/1/True/False) : %r" % (v,))


def check_schema(rows):
    """Colonnes requises presentes ; aucune colonne NOT NULL sans valeur fournie.

    Un refus NOMME la colonne : jamais un INSERT qui echouerait en base apres avoir
    ecrit la moitie du plan. Les champs d'audit que le writer fournit depuis le 07/12
    (TargetTypeId, Version, TransCreatedId, TransModifiedId, Owner) sont declares ici :
    sans eux, le `--plan` du 07/12 s'arretait sur `TsDynDataEntity.TargetTypeId` - c'est
    la mesure qui a ouvert la question du journal 2sxc (PR #2549).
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
        "TsDynDataEntity": {"EntityGuid", "ContentTypeId", "AppId", "IsPublished", "Json",
                            "TargetTypeId", "Version", "TransCreatedId", "TransModifiedId",
                            "Owner"},
        "TsDynDataValue": {"EntityId", "AttributeId", "Value"},
        "TsDynDataValueDimension": {"ValueId", "DimensionId"},
    }
    for t, cols in by_table.items():
        if t not in provided:
            continue
        for name, c in cols.items():
            if _bit(c["nullable"]) == 0 and _bit(c["has_default"]) == 0 \
                    and _bit(c["is_identity"]) == 0 and name not in provided[t]:
                raise SystemExit("schema: colonne NOT NULL sans defaut non fournie : %s.%s"
                                 % (t, name))
    check_mark_fits(by_table, TOOL_USER)
    return by_table


SQL_RESERVED_ALIASES = frozenset("""
values value key order group user table select from where insert update delete
as on to in is not and or null default desc asc top percent rows row rank
""".split())


def check_sql_aliases(named_texts):
    """Refus NOMME sur un alias de colonne qui est un mot reserve T-SQL.

    Mesure du 07/12/2026 : le `--rehearse` est mort sur `(SELECT COUNT(*)) AS [values]`, la
    PREMIERE lecture apres le plan (Incorrect syntax near the keyword values). Les alias
    entre crochets (`AS [values]`) ne matchent pas et sont donc admis : c est la forme
    correcte.
    """
    bad = []
    for name, text in named_texts:
        for m in re.finditer(r"\bAS\s+([A-Za-z_][A-Za-z0-9_]*)", text):
            if m.group(1).lower() in SQL_RESERVED_ALIASES:
                bad.append("%s:%s" % (name, m.group(1)))
    if bad:
        raise SystemExit("alias de colonne en mot reserve T-SQL (mettre entre crochets) : "
                         "%s" % ", ".join(bad))



def is_tool_mark(s):
    """Une marque d'outil, jamais un nom de compte : `argumentum-tool:<issue>-<grain>`.

    Decision d'ai-01 du 07/12/2026 (PR #2549) : la colonne `User` du journal est une trace
    d'audit, et une ecriture machine signe par une MARQUE. Apres le prefixe : minuscules,
    chiffres et tirets, rien d'autre - un `=`, un `\\`, un `@` ou un espace sont les
    caracteres des noms de compte mesures dans le journal, jamais ceux d'une marque.
    """
    return isinstance(s, str) and _RE_TOOL_MARK.fullmatch(s) is not None


def column_chars(row):
    """Largeur d'une colonne texte en CARACTERES, depuis la forme du transport (tout est
    du texte) : nvarchar compte 2 octets par caractere, -1 = sans limite."""
    n = int(str(row["max_length"]).strip())
    if n < 0:
        return None
    return n // 2 if row["typ"] in ("nvarchar", "nchar") else n


def check_mark_fits(by_table, mark):
    """Refus nomme si la marque n'en est pas une, ou si la colonne qui doit la porter est
    plus courte qu'elle.

    Mesure du 07/12/2026 (lecture seule, base servie) : `TsDynDataTransaction.User` =
    nvarchar(255), `TsDynDataEntity.Owner` = nvarchar(250) ; la marque en fait 26.
    """
    if not is_tool_mark(mark):
        raise SystemExit("la marque d'outil n'a pas la forme d'une marque (un nom de compte ?) "
                         "- rien n'est ecrit")
    for table, col in (("TsDynDataTransaction", "User"), ("TsDynDataEntity", "Owner")):
        row = by_table.get(table, {}).get(col)
        if row is None or "max_length" not in row or "typ" not in row:
            raise SystemExit("schema: largeur de %s.%s illisible" % (table, col))
        n = column_chars(row)
        if n is not None and len(mark) > n:
            raise SystemExit("schema: la colonne %s.%s porte au plus %d caractere(s), la marque "
                             "d'outil en fait %d - rien n'est ecrit"
                             % (table, col, n, len(mark)))


def check_dimensions(rows):
    seen = {}
    for r in rows:
        seen.setdefault(int(r["dimension_id"]), (r["culture"], _bit(r["active"])))
    for lang, dim in DIMS.items():
        if dim not in seen:
            raise SystemExit("dimension absente pour %s: %d" % (lang, dim))
        culture, active = seen[dim]
        if not culture:
            raise SystemExit("dimension %d (%s) : culture illisible (ExternalKey vide) - "
                             "rien n'est ecrit" % (dim, lang))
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
    check_group_ct(g["ct_name"])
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
    # TargetTypeId : LU sur les Link vivantes du content type, jamais devine.
    target_type = resolve_target_type(exp.run_query(cs, TARGET_TYPE_SQL % (CT_NAME, APP)))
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
        "target_type": target_type,
        "group_audit": {"version": int(g["version"]), "created_id": int(g["created_id"]),
                        "modified_id": int(g["modified_id"])},
        "tool_user": TOOL_USER,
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


TARGET_TYPE_SQL = """
SET NOCOUNT ON;
SELECT e.TargetTypeId AS target_type_id, ISNULL(tt.Name, '') AS name, COUNT(*) AS n
FROM TsDynDataEntity e
JOIN TsDynDataContentType ct ON ct.ContentTypeId = e.ContentTypeId
LEFT JOIN TsDynDataTargetType tt ON tt.TargetTypeId = e.TargetTypeId
WHERE ct.Name = '%s' AND ct.AppId = %d AND e.TransDeletedId IS NULL
GROUP BY e.TargetTypeId, tt.Name
ORDER BY e.TargetTypeId;
"""

# Les LIGNES du journal, par identifiant et empreinte. La base ne rend jamais la valeur
# de `User` : seulement une empreinte SHA-256 de (id, heure, User) et un drapeau " cette
# ligne porte la marque d'outil ". Aucun nom de compte ne quitte le serveur.
JOURNAL_SQL = """
SET NOCOUNT ON;
SELECT TransactionId AS id,
       CASE WHEN [User] = N'%s' THEN 1 ELSE 0 END AS tool,
       CONVERT(varchar(64), HASHBYTES('SHA2_256',
           CAST(TransactionId AS nvarchar(12)) + N'|'
           + CONVERT(nvarchar(23), [Timestamp], 121) + N'|'
           + ISNULL([User], N'<NULL>')), 2) AS digest
FROM TsDynDataTransaction;
"""

# `[values]` est entre crochets : `values` est un mot reserve T-SQL, et le `--rehearse`
# du 07/12/2026 est mort la, sur la PREMIERE lecture apres le plan (Incorrect syntax
# near the keyword values). Le controle C79 refuse desormais un alias reserve.
COUNTS_SQL = """
SET NOCOUNT ON;
SELECT (SELECT COUNT(*) FROM TsDynDataTransaction) AS journal,
       (SELECT COUNT(*) FROM TsDynDataEntity) AS entities,
       (SELECT COUNT(*) FROM TsDynDataValue) AS [values],
       (SELECT COUNT(*) FROM TsDynDataValueDimension) AS dimensions;
"""

# Les identites que l'ecriture a consommees : les lignes qui les portaient doivent avoir
# disparu apres un ROLLBACK. Lu PAR ID, jamais par IDENT_CURRENT.
LEFTOVER_SQL = """
SET NOCOUNT ON;
SELECT (SELECT COUNT(*) FROM TsDynDataTransaction WHERE TransactionId = %d) AS journal,
       (SELECT COUNT(*) FROM TsDynDataEntity WHERE EntityId IN (%s)) AS entities,
       (SELECT COUNT(*) FROM TsDynDataValue WHERE ValueId BETWEEN %d AND %d) AS [values],
       (SELECT COUNT(*) FROM TsDynDataValueDimension WHERE ValueId BETWEEN %d AND %d) AS dimensions,
       (SELECT COUNT(*) FROM TsDynDataEntity WHERE CONVERT(nvarchar(64), EntityGuid) IN (%s)) AS cartes;
"""

# Apres un COMMIT, relu HORS transaction : les champs d'audit des entites creees et du
# groupe. `Owner` n'est pas rendu : seulement " il vaut la marque d'outil ".
AUDIT_SQL = """
SET NOCOUNT ON;
SELECT e.EntityId AS entity_id, CONVERT(nvarchar(64), e.EntityGuid) AS guid,
       e.TargetTypeId AS target_type_id, e.Version AS version,
       e.TransCreatedId AS created_id, e.TransModifiedId AS modified_id,
       e.IsPublished AS published,
       CASE WHEN e.Owner = N'%s' THEN 1 ELSE 0 END AS owner_is_mark
FROM TsDynDataEntity e
WHERE e.EntityId = %d OR CONVERT(nvarchar(64), e.EntityGuid) IN (%s)
ORDER BY e.EntityId;
"""


def resolve_target_type(rows):
    """Le `TargetTypeId` des entites a creer : LU, jamais devine.

    Decision d'ai-01 du 07/12/2026 : la valeur est lue sur les Link vivantes du content
    type ; refus nomme s'il n'y a pas exactement UNE valeur distincte. Zero valeur (un
    content type sans entite) n'autorise pas a supposer 1.
    """
    vals = sorted({int(r["target_type_id"]) for r in rows})
    if len(vals) != 1:
        raise SystemExit(
            "TargetTypeId : %d valeur(s) distincte(s) sur les Link vivantes de l'app %d (%s) : "
            "il en faut exactement UNE, lue - rien n'est ecrit"
            % (len(vals), APP, ", ".join(str(v) for v in vals) or "aucune entite de reference"))
    return {"id": vals[0], "name": rows[0]["name"], "n": sum(int(r["n"]) for r in rows)}


def _sql_str(s):
    return "N'" + str(s).replace("'", "''") + "'"


def read_journal(cs):
    """Les lignes du journal, sous forme comparable (identifiant et drapeau en entiers)."""
    return [{"id": int(r["id"]), "tool": int(r["tool"]), "digest": r["digest"]}
            for r in _export_module().run_query(cs, JOURNAL_SQL % TOOL_USER)]


def read_counts(cs):
    """Le nombre de lignes des quatre tables que l'ecriture touche."""
    return {k: int(v) for k, v in _export_module().run_query(cs, COUNTS_SQL)[0].items()}


def read_leftovers(cs, ids):
    """Ce qui reste en base sur les identites consommees par une ecriture annulee.

    W2-63 : quand `ids` ne porte ni entite ni GUID (reorder pur), les fragments `IN ()`
    et `BETWEEN 0 AND 0` sont du SQL invalide. On lit alors seulement le journal et on
    rend zero partout ailleurs : il n'y a rien a mesurer sur des identites non consommees.
    """
    if not ids["guids"]:
        row = _export_module().run_query(cs, (
            "SET NOCOUNT ON; SELECT (SELECT COUNT(*) FROM TsDynDataTransaction "
            "WHERE TransactionId = %d) AS journal, 0 AS entities, 0 AS [values], "
            "0 AS dimensions, 0 AS cartes;" % ids["tx"]))[0]
        return {k: int(v) for k, v in row.items()}
    row = _export_module().run_query(cs, LEFTOVER_SQL % (
        ids["tx"], ", ".join(str(x) for x in ids["entities"]) or "0",
        ids["vmin"], ids["vmax"], ids["vmin"], ids["vmax"],
        ", ".join("N'" + g + "'" for g in ids["guids"])))[0]
    return {k: int(v) for k, v in row.items()}


def read_audit(cs, guids, payload):
    """Le groupe et les entites creees, avec leurs champs d'audit (aucune valeur de compte).

    W2-63 : `guids` vide (reorder) -> `IN ('')` ne matche aucun GUID reel, le groupe
    seul est relu. Jamais `IN ()` : SQL invalide.
    """
    inlist = ", ".join("N'" + g + "'" for g in guids) if guids else "N''"
    rows = _export_module().run_query(cs, AUDIT_SQL % (
        TOOL_USER, payload["group_entity"], inlist))
    out = {"entities": {}, "group": None}
    for r in rows:
        item = {"entity_id": int(r["entity_id"]), "target_type_id": int(r["target_type_id"]),
                "version": int(r["version"]), "created_id": int(r["created_id"]),
                "modified_id": int(r["modified_id"]), "published": _bit(r["published"]),
                "owner_is_mark": int(r["owner_is_mark"])}
        if r["guid"].upper() in {g.upper() for g in guids}:
            out["entities"][r["guid"].upper()] = item
        elif item["entity_id"] == payload["group_entity"]:
            out["group"] = item
    return out


_RE_IDS = re.compile(r"^IDS: tx=(\d+);entities=([\d,]*);values=(\d+)-(\d+)/(\d+)$", re.M)


def parse_ids(out, guids):
    """La ligne IDS du writer : la transaction du journal, les entites, la plage des
    valeurs. Sans elle, pas de preuve du ROLLBACK : refus nomme."""
    m = _RE_IDS.search(out or "")
    if not m:
        raise SystemExit("le writer n'a pas rendu les identites consommees : la preuve du "
                         "ROLLBACK est impossible")
    return {"tx": int(m.group(1)), "entities": [int(x) for x in m.group(2).split(",") if x],
            "vmin": int(m.group(3)), "vmax": int(m.group(4)), "vcount": int(m.group(5)),
            "guids": list(guids)}


def compare_states(before, after):
    """Etat apres vs etat avant, sur ce que la pose deplace : le Json du groupe, l'ordre
    et l'audit du groupe (Version, transaction de modification).

    Rend (verdict, lignes). Le verdict n'est vrai que si le Json du groupe, l'ordre ET
    l'audit sont identiques : deux lectures du meme instrument, pas une seule. Comparer
    les longueurs ne dit rien : les ecarts attendus gardent la meme taille quand un GUID
    cede la place a un autre, donc l'egalite est exigee caractere par caractere.
    """
    import difflib
    lines = []
    same_json = before["json"] == after["json"]
    b = [g.upper() for g in before["current_guids"]]
    a = [g.upper() for g in after["current_guids"]]
    same_order = a == b
    ga, gb = before["group_audit"], after["group_audit"]
    same_audit = ga == gb
    lines.append("Json du groupe identique a l'avant: %s (%d c.)"
                 % (same_json, len(after["json"])))
    lines.append("ordre identique: %s (%d cartes)" % (same_order, len(a)))
    lines.append("audit du groupe identique a l'avant: %s (avant : Version %s, transaction "
                 "de modification %s ; apres : Version %s, transaction %s)"
                 % (same_audit, ga["version"], ga["modified_id"], gb["version"],
                    gb["modified_id"]))
    if not same_json:
        lines.append("ecart de Json (premieres lignes) :")
        d = list(difflib.unified_diff(
            before["json"].splitlines(), after["json"].splitlines(),
            "avant", "apres", lineterm="", n=0))[:12]
        lines.extend("  " + x for x in d)
    if not same_order:
        lines.append("attendu : %s" % ", ".join(b))
        lines.append("obtenu  : %s" % ", ".join(a))
    return (same_json and same_order and same_audit), lines


def compare_journal(before, after):
    """Les LIGNES du journal, avant et apres, comparees une a une (identifiant, empreinte).

    Rend (verdict, lignes). Une ligne apparue qui porte la marque d'outil est une ligne
    que le ROLLBACK n'a pas rendue ; une ligne apparue sans la marque est l'oeuvre d'un
    autre (sauvegarde concurrente) : les deux sont nommes, jamais confondus. Aucune
    valeur de `User` n'est lue ni imprimee : la base ne rend que des empreintes.
    """
    b = {r["id"]: r for r in before}
    a = {r["id"]: r for r in after}
    same = b == a
    lines = ["journal : %d ligne(s) avant, %d apres, identiques une a une : %s"
             % (len(b), len(a), same)]
    for i in sorted(set(a) - set(b)):
        if a[i]["tool"] == 1:
            lines.append("ligne de journal NON ANNULEE : %d (elle porte la marque d'outil : "
                         "le ROLLBACK ne l'a pas rendue)" % i)
        else:
            lines.append("ligne de journal apparue pendant l'ecriture : %d (sans la marque : "
                         "oeuvre d'un autre, sauvegarde concurrente)" % i)
    for i in sorted(set(b) - set(a)):
        lines.append("ligne de journal disparue : %d" % i)
    for i in sorted(set(a) & set(b)):
        if a[i] != b[i]:
            lines.append("ligne de journal modifiee : %d" % i)
    return same, lines


IDENTITY_NOTE = ("identites consommees par l'ecriture et NON rendues par le ROLLBACK : le trou "
                 "de numerotation est ATTENDU (SQL Server ne rend jamais une identite "
                 "consommee) ; le comparateur ne lit pas IDENT_CURRENT, il compare des lignes")


def rehearse_verdict(journal_before, journal_after, counts_before, counts_after, leftovers):
    """La preuve du ROLLBACK, sur des LIGNES : le journal compare une ligne a une, les
    comptes des quatre tables ecrites, et rien qui reste sur les identites consommees.
    La sortie dit le trou de numerotation : il est attendu, et il n'est pas mesure."""
    verdict, lines = compare_journal(journal_before, journal_after)
    same_counts = counts_before == counts_after
    lines.append("comptes des 4 tables ecrites identiques a l'avant: %s (%s)"
                 % (same_counts, ", ".join(
                     "%s %s->%s" % (k, counts_before.get(k), counts_after.get(k))
                     for k in ("journal", "entities", "values", "dimensions"))))
    if not same_counts:
        verdict = False
    rest = sum(leftovers.values())
    lines.append("lignes restant sur les identites consommees: %d "
                 "(journal %s, entites %s, valeurs %s, dimensions %s, cartes par GUID %s)"
                 % (rest, leftovers["journal"], leftovers["entities"], leftovers["values"],
                    leftovers["dimensions"], leftovers["cartes"]))
    if rest:
        verdict = False
    lines.append(IDENTITY_NOTE)
    return verdict, lines


def apply_verdict(live, after, payload, ids, audit, journal_after):
    """Apres un COMMIT, relu hors transaction : le groupe porte le nouvel ordre et l'audit
    du plan ; chaque entite creee porte ses quatre champs et la marque ; la ligne du
    journal existe et porte la marque. Rend (verdict, lignes)."""
    a = payload["audit"]
    ga, gb = live["group_audit"], after["group_audit"]
    lines = []
    ok_json = after["json"] == payload["group_new"]
    ok_order = ([g.upper() for g in after["current_guids"]]
                == [g.upper() for g in _current_order(payload["group_new"])])
    ok_audit = (gb["version"] == ga["version"] + 1 and gb["modified_id"] == ids["tx"])
    lines.append("groupe %d : nouvel ordre (%d cartes) : %s ; TransModifiedId %s -> %s, "
                 "Version %s -> %s : %s"
                 % (payload["group_entity"], len(after["current_guids"]), ok_json and ok_order,
                    ga["modified_id"], gb["modified_id"], ga["version"], gb["version"], ok_audit))
    ok_entities = len(audit["entities"]) == len(payload["entities"])
    for e in payload["entities"]:
        r = audit["entities"].get(e["guid"].upper())
        if r is None:
            lines.append("%s : ABSENTE apres le COMMIT" % e["guid"])
            ok_entities = False
            continue
        good = (r["target_type_id"] == a["target_type_id"] and r["version"] == 1
                and r["created_id"] == ids["tx"] and r["modified_id"] == ids["tx"]
                and r["published"] == 1 and r["owner_is_mark"] == 1)
        ok_entities = ok_entities and good
        lines.append("%s -> entite %s : TargetTypeId=%s, Version=%s, creee par la "
                     "transaction %s, modifiee par %s, publiee=%s, Owner=marque : %s"
                     % (e["guid"], r["entity_id"], r["target_type_id"], r["version"],
                        r["created_id"], r["modified_id"], r["published"], good))
    tx_row = [r for r in journal_after if r["id"] == ids["tx"]]
    ok_journal = len(tx_row) == 1 and tx_row[0]["tool"] == 1
    lines.append("ligne de journal %s : presente=%s, marque d'outil=%s"
                 % (ids["tx"], len(tx_row) == 1, ok_journal))
    return (ok_json and ok_order and ok_audit and ok_entities and ok_journal), lines


def check_group_ct(name):
    """Le content type du groupe, parmi les noms MESURES (refus qui le nomme sinon).

    Mesure du 07/12/2026 sur la base servie : le groupe 10071 est du type 1,
    `Default (built in)`, et l'app 33 ne porte aucun `2SexyContent-ContentGroup`. Le nom
    n'est donc qu'un pre-requis grossier ; c'est `_current_order` qui exige la forme.
    """
    if name not in GROUP_CT_NAMES:
        raise SystemExit("content type du groupe inattendu: %s (connus : %s)"
                         % (name, ", ".join(GROUP_CT_NAMES)))


def _current_order(text, key=""):
    """L'ordre courant : la liste du Json qui porte toutes les cartes existantes.

    Le groupe ne dit pas son ordre autrement ; on exige QU'UNE liste candidate, et au
    moins 2 elements (une liste vide n'est pas un ordre). Quand le Json en porte
    plusieurs (une liste de presentations, par exemple), `key` nomme celle a lire : on
    ne devine pas. Sans `key`, le refus NOMME les candidates (chemin et longueur).

    UNE exception, mesuree le 07/12 sur la base servie : le Json du groupe est l'enveloppe
    2sxc de l'onglet Content, et sa liste d'ordre est `Entity.Attributes.Entity.Content` ;
    elle porte 6 GUID, tandis que `Template` en porte 1. Ce chemin, quand il existe, est
    l'ordre - pas une devinette : c'est la forme du document. Les autres listes restent
    soumises a la regle ci-dessus.
    """
    lists = guids_in_json(text)
    if key:
        def _named(path):
            # `key` nomme l'ATTRIBUT ; sa liste vit soit a la cle elle-meme, soit sous
            # le `*` de l'objet attribut (forme mesuree du 07/12).
            return bool(path) and (path[-1] == key or
                                   (len(path) > 1 and path[-2] == key))
        lists = [x for x in lists if _named(x[0])]
        if len(lists) != 1:
            raise SystemExit("le Json du groupe ne porte %d liste(s) nommee(s) %r"
                             % (len(lists), key))
    else:
        # Le chemin mesure, lu SUR LE DOCUMENT : une liste vide n'est pas une liste
        # candidate pour `guids_in_json`, et sans cette lecture l'ordre vide laisserait
        # `Template` (1 GUID) passer pour l'ordre.
        node = json.loads(text)
        for step in GROUP_ORDER_PATH:
            node = node[step] if isinstance(node, dict) and step in node else None
            if node is None:
                break
        if isinstance(node, list):
            bad = [x for x in node if not (isinstance(x, str) and _is_guid(x))]
            if bad:
                raise SystemExit("la liste d'ordre %s porte %d element(s) qui ne sont pas "
                                 "des GUID" % (".".join(GROUP_ORDER_PATH), len(bad)))
            lists = [(GROUP_ORDER_PATH, node)]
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

def format_plan(ops, cards, current_guids, new_guids, dims, live):
    """Le plan d'ecriture COMPLET, lisible avant toute ecriture : ce que le journal et
    l'audit recevront y figurent - la marque d'outil, le TargetTypeId lu, l'audit du groupe."""
    counts = {}
    for o in ops:
        counts[o["op"]] = counts.get(o["op"], 0) + 1
    lines = []
    lines.append("PLAN : %d entite(s) Link a creer, %d valeur(s) a ecrire, 1 ordre du groupe, "
                 "1 ligne de journal"
                 % (counts.get("insert_entity", 0), counts.get("insert_value", 0)))
    for guid, label, canon in CARD_SPECS:
        n = len(cards[guid]["values"]) if guid in cards else 0
        base = sum(1 for f, d, v in cards[guid]["values"] if d == 0) if guid in cards else 0
        lines.append("  %s  %-18s (%s) : %d valeur(s) dont %d base(s) fr, %d dimension(s)"
                     % (guid, label, canon, n, base, n - base))
    lines.append("  ordre courant : %d -> %d" % (len(current_guids), len(new_guids)))
    lines.append("  " + " , ".join(new_guids))
    # La liste Presentation est parallele a l'ordre : le plan dit de combien elle grandit,
    # sinon l'operateur decouvrirait apres coup une ecriture qu'il n'a pas lue.
    try:
        _, pres = parallel_presentation_list(json.loads(live["json"]), GROUP_ORDER_PATH)
        lines.append("  presentation : %d -> %d emplacement(s), parallele a l'ordre ; les "
                     "ajouts valent null, les existants gardent le leur"
                     % (len(pres), len(pres) + len(new_guids) - len(current_guids)))
    except (SystemExit, KeyError):
        lines.append("  presentation : non lue (le groupe sera refuse avant toute "
                     "ecriture s'il n'en porte pas)")
    tt = live["target_type"]
    ga = live["group_audit"]
    lines.append("  journal : 1 ligne TsDynDataTransaction pour le lot ; colonne User = marque "
                 "d'outil `%s`" % live["tool_user"])
    lines.append("  entites : TargetTypeId = %s (lu : une seule valeur sur les %s Link vivantes "
                 "de l'app %d, nom `%s`), Version = 1, TransCreatedId = TransModifiedId = id de "
                 "la ligne, Owner = marque d'outil"
                 % (tt["id"], tt["n"], APP, tt["name"]))
    lines.append("  groupe %d : Json reecrit, TransModifiedId %s -> id de la ligne, "
                 "Version %s -> %s" % (GROUP_ENTITY, ga["modified_id"], ga["version"],
                                       ga["version"] + 1))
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
function New-Cmd($text) {
    $c = $conn.CreateCommand(); $c.Transaction = $tx; $c.CommandTimeout = 600; $c.CommandText = $text; return $c
}
function Read-Row($cmd) {
    $rd = $cmd.ExecuteReader()
    try {
        if (-not $rd.Read()) { return $null }
        $h = @{}
        for ($i = 0; $i -lt $rd.FieldCount; $i++) { $h[$rd.GetName($i)] = $rd.GetValue($i) }
        return $h
    } finally { $rd.Close() }
}
try {
    # 1. La ligne de journal du lot : UNE, marque d'outil, jamais un nom de compte.
    #    Decision d'ai-01 du 07/12/2026. Timestamp prend son defaut (getutcdate()).
    $mark = [string]$payload.audit.tool_user
    $j = New-Cmd "INSERT INTO TsDynDataTransaction ([User]) OUTPUT INSERTED.TransactionId VALUES (@u)"
    [void]$j.Parameters.Add("@u", [System.Data.SqlDbType]::NVarChar, -1); $j.Parameters["@u"].Value = $mark
    $txId = $j.ExecuteScalar()
    if ($null -eq $txId) { throw "journal : l'INSERT n'a rendu aucune identite" }
    $txId = [int]$txId

    # 2. Les entites, avec leurs quatre champs et la marque pour Owner.
    $ids = @{}
    foreach ($e in $payload.entities) {
        $c = New-Cmd @"
INSERT INTO TsDynDataEntity (EntityGuid, ContentTypeId, AppId, IsPublished, TargetTypeId, Version, TransCreatedId, TransModifiedId, Owner)
OUTPUT INSERTED.EntityId
SELECT @g, c.ContentTypeId, @app, 1, @tt, 1, @t, @t, @o FROM TsDynDataContentType c WHERE c.Name = @ct AND c.AppId = @app
"@
        [void]$c.Parameters.Add("@g", [System.Data.SqlDbType]::NVarChar, 64); $c.Parameters["@g"].Value = $e.guid
        [void]$c.Parameters.Add("@app", [System.Data.SqlDbType]::Int); $c.Parameters["@app"].Value = [int]$e.app
        [void]$c.Parameters.Add("@ct", [System.Data.SqlDbType]::NVarChar, 256); $c.Parameters["@ct"].Value = $e.content_type
        [void]$c.Parameters.Add("@tt", [System.Data.SqlDbType]::Int); $c.Parameters["@tt"].Value = [int]$payload.audit.target_type_id
        [void]$c.Parameters.Add("@t", [System.Data.SqlDbType]::Int); $c.Parameters["@t"].Value = $txId
        [void]$c.Parameters.Add("@o", [System.Data.SqlDbType]::NVarChar, -1); $c.Parameters["@o"].Value = $mark
        $id = $c.ExecuteScalar()
        if ($null -eq $id) { throw "content type introuvable: $($e.content_type) app $($e.app)" }
        $ids[$e.guid] = [int]$id
    }

    # 3. Les valeurs et leurs dimensions.
    $vids = @()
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
        $vid = [int]$vid
        $vids += $vid
        if ([int]$v.dim -ne 0) {
            $d = New-Cmd "INSERT INTO TsDynDataValueDimension (ValueId, DimensionId) VALUES (@vid, @d)"
            [void]$d.Parameters.Add("@vid", [System.Data.SqlDbType]::Int); $d.Parameters["@vid"].Value = $vid
            [void]$d.Parameters.Add("@d", [System.Data.SqlDbType]::Int); $d.Parameters["@d"].Value = [int]$v.dim
            [void]$d.ExecuteNonQuery()
        }
    }

    # 4. L'ordre du groupe, et son audit : ce que fait 2sxc a chaque enregistrement.
    $u = New-Cmd "UPDATE TsDynDataEntity SET Json = @new, TransModifiedId = @t, Version = Version + 1 WHERE EntityId = @id AND Json = @old AND TransModifiedId = @om AND Version = @ov"
    [void]$u.Parameters.Add("@new", [System.Data.SqlDbType]::NVarChar, -1); $u.Parameters["@new"].Value = [string]$payload.group_new
    [void]$u.Parameters.Add("@old", [System.Data.SqlDbType]::NVarChar, -1); $u.Parameters["@old"].Value = [string]$payload.group_old
    [void]$u.Parameters.Add("@id", [System.Data.SqlDbType]::Int); $u.Parameters["@id"].Value = [int]$payload.group_entity
    [void]$u.Parameters.Add("@t", [System.Data.SqlDbType]::Int); $u.Parameters["@t"].Value = $txId
    [void]$u.Parameters.Add("@om", [System.Data.SqlDbType]::Int); $u.Parameters["@om"].Value = [int]$payload.audit.group_old_modified
    [void]$u.Parameters.Add("@ov", [System.Data.SqlDbType]::Int); $u.Parameters["@ov"].Value = [int]$payload.audit.group_old_version
    $n = $u.ExecuteNonQuery()
    if ($n -ne 1) { throw "ordre du groupe: $n rangee(s) touchee(s), attendu 1 (Json ou audit modifies depuis le plan ?)" }

    # Relecture complete DANS la transaction : le journal, les quatre champs, le groupe.
    $q = New-Cmd "SELECT [User] AS u, CONVERT(nvarchar(19), [Timestamp], 126) AS ts FROM TsDynDataTransaction WHERE TransactionId = @t"
    [void]$q.Parameters.Add("@t", [System.Data.SqlDbType]::Int); $q.Parameters["@t"].Value = $txId
    $jr = Read-Row $q
    if ($null -eq $jr) { throw "relecture: la ligne de journal $txId est absente" }
    if ([string]$jr.u -ne $mark) { throw "relecture: la ligne de journal ne porte pas la marque d'outil" }
    foreach ($e in $payload.entities) {
        $a = New-Cmd "SELECT TargetTypeId, Version, TransCreatedId, TransModifiedId, IsPublished, Owner FROM TsDynDataEntity WHERE EntityId = @e"
        [void]$a.Parameters.Add("@e", [System.Data.SqlDbType]::Int); $a.Parameters["@e"].Value = $ids[$e.guid]
        $r = Read-Row $a
        if ($null -eq $r) { throw "relecture: l'entite $($e.guid) est absente" }
        if ([int]$r.TargetTypeId -ne [int]$payload.audit.target_type_id -or [int]$r.Version -ne 1 -or [int]$r.TransCreatedId -ne $txId -or [int]$r.TransModifiedId -ne $txId) {
            throw "relecture: $($e.guid) porte un champ d'audit different du plan"
        }
        if ([string]$r.Owner -ne $mark) { throw "relecture: le Owner de $($e.guid) n'est pas la marque d'outil" }
        if (-not [bool]$r.IsPublished) { throw "relecture: $($e.guid) n'est pas publiee" }
    }
    $gr = New-Cmd "SELECT Json, TransModifiedId, Version FROM TsDynDataEntity WHERE EntityId = @id"
    [void]$gr.Parameters.Add("@id", [System.Data.SqlDbType]::Int); $gr.Parameters["@id"].Value = [int]$payload.group_entity
    $g = Read-Row $gr
    if ([string]$g.Json -ne [string]$payload.group_new) { throw "relecture: le Json du groupe relu differe du plan" }
    if ([int]$g.TransModifiedId -ne $txId -or [int]$g.Version -ne ([int]$payload.audit.group_old_version + 1)) {
        throw "relecture: l'audit du groupe differe du plan"
    }
    $x = New-Cmd "SELECT COUNT(*) FROM TsDynDataEntity WHERE TransCreatedId = @t OR TransModifiedId = @t OR TransDeletedId = @t"
    [void]$x.Parameters.Add("@t", [System.Data.SqlDbType]::Int); $x.Parameters["@t"].Value = $txId
    $refs = [int]$x.ExecuteScalar()
    if ($refs -ne ([int]$payload.entities.Count + 1)) {
        throw "relecture: $refs entite(s) referencent la ligne de journal, attendu $($payload.entities.Count + 1) (les entites creees et le groupe)"
    }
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
    $nE = @($ids.Values | Sort-Object)
    $vmin = 0; $vmax = 0
    if ($vids.Count -gt 0) {
        $vmin = [int]($vids | Measure-Object -Minimum).Minimum
        $vmax = [int]($vids | Measure-Object -Maximum).Maximum
    }
    $idsLine = "IDS: tx=$txId;entities=" + ($nE -join ",") + ";values=$vmin-$vmax/" + $vids.Count
    "JOURNAL: transaction $txId posee a $($jr.ts) UTC ; colonne User = marque d'outil $mark"
    "AUDIT: $($payload.entities.Count) entite(s) : TargetTypeId=$($payload.audit.target_type_id), Version=1, TransCreatedId=TransModifiedId=$txId, Owner=marque ; groupe $($payload.group_entity) : TransModifiedId=$txId, Version $($payload.audit.group_old_version) -> $($payload.audit.group_old_version + 1)"
    $idsLine
    if ($mode -eq "rehearse") {
        $tx.Rollback()
        $conn.Close()
        "REPETITION OK: $total valeur(s) ecrite(s) et relue(s), ordre et audit relus, transaction ANNULEE (ROLLBACK)"
        exit 0
    }
    $tx.Commit()
    $conn.Close()
    "COMMIT OK: $total valeur(s), $($payload.entities.Count) entite(s), ordre du groupe reecrit, 1 ligne de journal"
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
    """Joue le writer (un seul processus, UNE transaction). Rend (code de sortie, sortie
    standard) : la ligne IDS y est lue par `parse_ids` - sans elle, pas de preuve du
    ROLLBACK."""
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
        return proc.returncode, (proc.stdout or "")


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
    if not is_tool_mark(TOOL_USER):
        raise SystemExit("la marque d'outil n'a pas la forme d'une marque (un nom de compte ?) "
                         "- rien n'est ecrit")
    return {"entities": entities, "values": values,
            "group_entity": GROUP_ENTITY, "group_old": live["json"],
            "group_new": group_new,
            "audit": {"tool_user": TOOL_USER, "target_type_id": live["target_type"]["id"],
                      "group_old_version": live["group_audit"]["version"],
                      "group_old_modified": live["group_audit"]["modified_id"]}}


# --------------------------------------------------------------------------- inverse

def inverse_sql(ops, payload, stamp):
    """L'inverse, ecrit AVANT la pose, garde sur la valeur posee.

    Six gardes, TOUTES posees avant la premiere ecriture, et un THROW qui nomme la
    sienne : le Json du groupe doit valoir group_new (50001), l'audit du groupe aussi -
    transaction de modification, Version (50001) ; chaque entite doit exister (50002) ;
    chaque valeur doit valoir celle du plan, sur son attribut, son content type et sa
    dimension (50003) ; la ligne de journal du lot doit exister et porter encore la
    marque d'outil (50004) ; et aucune AUTRE entite ne doit la referencer (50005). Sinon
    il ne fait RIEN et le dit.

    La ligne de journal (decision d'ai-01 du 07/12/2026, PR #2549) est retrouvee par les
    entites creees - leur `TransCreatedId` - et n'est supprimee qu'en DERNIERE ecriture,
    quand plus rien ne la reference : le groupe a repris son audit d'avant, les trois
    entites ont disparu. Elle ne part que si elle porte encore la marque : une ligne
    qu'un humain aurait signee n'est jamais supprimee par l'outil.

    La garde 50003 manquait : les DELETE ne portaient que GUID+AppId, donc une valeur
    editee entre la pose et l'inverse etait supprimee sans un mot, alors que cette
    docstring l'annoncait (contre-revue po-2024, F4, #2530).

    Les CONDITIONS de ces gardes sont eprouvees par `play_generated`, qui joue ce texte
    tel quel (contre-revue po-2024, N1 et N2, #2530) : compter les THROW et ordonner les
    DELETE disait que les gardes etaient la, pas ce qu'elles comparaient.

    Un enonce par ligne, un THROW par ligne : le rejeu lit ligne par ligne, donc un saut
    de ligne dans un texte pose est un refus nomme, ici, avant la pose.
    """
    def q(s):
        return "N'" + str(s).replace("'", "''") + "'"
    for key in ("group_old", "group_new"):
        if "\n" in payload[key] or "\r" in payload[key]:
            raise SystemExit("inverse non generable : le Json du groupe (%s) porte un saut "
                             "de ligne" % key)
    for v in payload["values"]:
        if "\n" in v["value"] or "\r" in v["value"]:
            raise SystemExit("inverse non generable : la valeur %s (dim %d) de %s porte un "
                             "saut de ligne" % (v["field"], v["dim"], v["guid"]))
    apps = {e["guid"]: e["app"] for e in payload["entities"]}
    cts = {e["guid"]: e["content_type"] for e in payload["entities"]}
    a = payload["audit"]
    reorder_only = not payload["entities"]  # W2-63 : permutation seule, aucune entite creee
    guids_q = ", ".join(q(e["guid"]) for e in payload["entities"])
    lines = []
    lines.append("-- inverse #135 P23-72, genere le " + stamp)
    lines.append("-- Ne touche une ligne que si elle vaut encore ce que la pose y a ecrit.")
    lines.append("-- Gardes : 1 Json du groupe, 1 audit du groupe, 2 presence des entites, "
                 "3 valeur de chaque ligne,")
    lines.append("-- 4 ligne de journal du lot (presente, marque d'outil), 5 aucune autre "
                 "entite ne la reference.")
    lines.append("SET XACT_ABORT ON; BEGIN TRANSACTION;")
    lines.append("DECLARE @g INT = %d;" % GROUP_ENTITY)
    if reorder_only:
        # Aucune entite creee : la transaction du lot se lit sur le TransModifiedId du
        # groupe, pose par l'UPDATE de l'ordre. Le journal reste verifie a la marque.
        lines.append("DECLARE @tx INT = (SELECT e.TransModifiedId FROM TsDynDataEntity e "
                     "WHERE e.EntityId = @g);")
    else:
        lines.append("DECLARE @tx INT = (SELECT MIN(e.TransCreatedId) FROM TsDynDataEntity e "
                     "WHERE e.EntityGuid IN (%s) AND e.AppId IN (%s));"
                     % (guids_q, ", ".join(str(x) for x in sorted(set(apps.values())))))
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
    lines.append("IF NOT EXISTS (SELECT 1 FROM TsDynDataTransaction WHERE TransactionId = @tx "
                 "AND [User] = %s)" % q(a["tool_user"]))
    lines.append("    THROW 50004, 'la ligne de journal du lot est absente ou ne porte plus "
                 "la marque d outil', 1;")
    if reorder_only:
        lines.append("IF EXISTS (SELECT 1 FROM TsDynDataEntity WHERE (TransCreatedId = @tx "
                     "OR TransModifiedId = @tx OR TransDeletedId = @tx) AND EntityId <> @g)")
    else:
        lines.append("IF EXISTS (SELECT 1 FROM TsDynDataEntity WHERE (TransCreatedId = @tx "
                     "OR TransModifiedId = @tx OR TransDeletedId = @tx) AND EntityId <> @g "
                     "AND EntityGuid NOT IN (%s))" % guids_q)
    lines.append("    THROW 50005, 'une autre entite reference la ligne de journal du lot', 1;")
    lines.append("IF EXISTS (SELECT 1 FROM TsDynDataEntity WHERE EntityId = @g "
                 "AND (TransModifiedId <> @tx OR Version <> %d))" % (a["group_old_version"] + 1))
    lines.append("    THROW 50001, 'l audit du groupe ne vaut plus ce que la pose y a ecrit "
                 "(transaction de modification ou Version)', 1;")
    lines.append("UPDATE TsDynDataEntity SET Json = %s, TransModifiedId = %d, Version = %d "
                 "WHERE EntityId = @g;" % (q(payload["group_old"]), a["group_old_modified"],
                                           a["group_old_version"]))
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
    lines.append("DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx AND [User] = %s;"
                 % q(a["tool_user"]))
    lines.append("COMMIT TRANSACTION;")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- synthetique

FIXTURE_SQL = """
CREATE TABLE TsDynDataContentType (ContentTypeId INTEGER PRIMARY KEY, Name TEXT, AppId INTEGER,
                                   TransDeletedId INTEGER);
CREATE TABLE TsDynDataAttribute (AttributeId INTEGER PRIMARY KEY, StaticName TEXT, Type TEXT,
                                 ContentTypeId INTEGER, SortOrder INTEGER, TransDeletedId INTEGER);
CREATE TABLE TsDynDataTargetType (TargetTypeId INTEGER PRIMARY KEY, Name TEXT);
CREATE TABLE TsDynDataTransaction (TransactionId INTEGER PRIMARY KEY AUTOINCREMENT,
                                   [Timestamp] TEXT NOT NULL, [User] TEXT);
CREATE TABLE TsDynDataEntity (EntityId INTEGER PRIMARY KEY AUTOINCREMENT, EntityGuid TEXT,
                              ContentTypeId INTEGER NOT NULL, AppId INTEGER NOT NULL,
                              TargetTypeId INTEGER NOT NULL
                                  REFERENCES TsDynDataTargetType(TargetTypeId),
                              TransCreatedId INTEGER NOT NULL
                                  REFERENCES TsDynDataTransaction(TransactionId),
                              TransModifiedId INTEGER NOT NULL
                                  REFERENCES TsDynDataTransaction(TransactionId),
                              TransDeletedId INTEGER REFERENCES TsDynDataTransaction(TransactionId),
                              IsPublished INTEGER NOT NULL DEFAULT 1, [Owner] TEXT, Json TEXT,
                              Version INTEGER NOT NULL);
CREATE TABLE TsDynDataValue (ValueId INTEGER PRIMARY KEY AUTOINCREMENT,
                             EntityId INTEGER NOT NULL REFERENCES TsDynDataEntity(EntityId),
                             AttributeId INTEGER NOT NULL REFERENCES TsDynDataAttribute(AttributeId),
                             Value TEXT NOT NULL);
CREATE TABLE TsDynDataValueDimension (ValueId INTEGER NOT NULL REFERENCES TsDynDataValue(ValueId),
                                      DimensionId INTEGER NOT NULL);
CREATE TABLE TsDynDataDimension (DimensionId INTEGER PRIMARY KEY, ExternalKey TEXT, Active INTEGER);
"""

# Le groupe du banc a deja ete enregistre : cree par la transaction 7, modifie par la 9,
# Version 7. L'audit d'avant que la pose doit rendre.
FIXTURE_GROUP = {"version": 7, "created_id": 7, "modified_id": 9}
FIXTURE_USER = "fixture-user"   # une identite de banc : ni un compte reel, ni la marque

FIXTURE_EXISTING = [
    "6A24AE92-8177-44EF-841B-6A7C41937597",
    "CA1C2089-0000-0000-0000-000000000002",
    "D19EAD6C-0000-0000-0000-000000000003",
    "C50AC298-0283-46F8-A86D-72E5115F7BF5",
    "C0CAF546-0000-0000-0000-000000000005",
    "830C93A5-68F0-423B-B385-20E72251A3CC",
]


# Les presentations du banc : une par carte existante, TOUTES distinctes, pour que
# " les emplacements existants gardent le leur " soit mesurable (une liste de None
# ne distinguerait pas une preservation d'une reconstruction).
FIXTURE_PRESENTATION = ["f0e00000-0000-0000-0000-%012d" % i
                      for i in range(len(FIXTURE_EXISTING))]

def fixture_group_json():
    """Le Json du groupe de la cible synthetique, dans la FORME MESUREE le 07/12 sur la
    base servie : l'enveloppe 2sxc de l'onglet Content. Sa liste d'ordre est
    `Entity.Attributes.Entity.Content.*` ; `Template` en porte une de 1 GUID, et c'est ce
    qui oblige `_current_order` a ne pas se tromper de liste."""
    return json.dumps({
        "_": {"V": 1},
        "Entity": {
            "Id": GROUP_ENTITY, "Version": FIXTURE_GROUP["version"],
            "Guid": "4F78B707-0000-0000-0000-000000000001",
            "Type": {"Name": "Default (built in)", "Id": "1"},
            "Attributes": {"Entity": {
                "Content": {"*": list(FIXTURE_EXISTING)},
                "ListContent": {"*": []},
                "Presentation": {"*": FIXTURE_PRESENTATION},
                "ListPresentation": {"*": []},
                "Template": {"*": ["feae2860-0000-0000-0000-000000000001"]}}},
            "Owner": FIXTURE_USER}})


def bench_live(json_text):
    """Ce que `read_live` rendrait sur le banc : le Json, le TargetTypeId lu et l'audit
    du groupe de la cible synthetique."""
    return {"json": json_text, "group_audit": dict(FIXTURE_GROUP),
            "target_type": {"id": 1, "name": "Default", "n": len(FIXTURE_EXISTING)},
            "tool_user": TOOL_USER}


def build_fixture():
    import sqlite3
    db = sqlite3.connect(":memory:", isolation_level=None)  # transactions explicites
    db.row_factory = sqlite3.Row
    # Les cles etrangeres sont DIGNEES d'interet ici : la base servie les porte (mesure du
    # 07/12/2026, NO ACTION sur toutes celles qui menent au journal), et c'est elle qui
    # refusera un INSERT incomplet - le banc doit refuser aussi.
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(FIXTURE_SQL)
    db.execute("INSERT INTO TsDynDataTargetType VALUES (1,'Default')")
    db.execute("INSERT INTO TsDynDataTargetType VALUES (2,'EAV Field Properties')")
    for tid in (FIXTURE_GROUP["created_id"], FIXTURE_GROUP["modified_id"]):
        db.execute("INSERT INTO TsDynDataTransaction (TransactionId, [Timestamp], [User]) "
                   "VALUES (?, '2022-01-01 10:00:00', ?)", (tid, FIXTURE_USER))
    db.execute("INSERT INTO TsDynDataContentType VALUES (352,'Link',33,NULL)")
    db.execute("INSERT INTO TsDynDataContentType VALUES (200,'2SexyContent-ContentGroup',33,NULL)")
    for i, f in enumerate(FIELDS):
        db.execute("INSERT INTO TsDynDataAttribute VALUES (?,?,?,?,?,NULL)",
                   (100 + i, f, FIELD_TYPES[f], 352, i))
    for lang, dim in DIMS.items():
        db.execute("INSERT INTO TsDynDataDimension VALUES (?,?,1)", (dim, lang + "-XX"))
    db.execute("INSERT INTO TsDynDataEntity (EntityId, EntityGuid, ContentTypeId, AppId, "
               "TargetTypeId, TransCreatedId, TransModifiedId, IsPublished, [Owner], Json, "
               "Version) VALUES (10071,?,200,33,1,?,?,1,?,?,?)",
               ("4F78B707-0000-0000-0000-000000000001", FIXTURE_GROUP["created_id"],
                FIXTURE_GROUP["modified_id"], FIXTURE_USER,
                fixture_group_json(), FIXTURE_GROUP["version"]))
    for i, g in enumerate(FIXTURE_EXISTING):
        db.execute("INSERT INTO TsDynDataEntity (EntityId, EntityGuid, ContentTypeId, AppId, "
                   "TargetTypeId, TransCreatedId, TransModifiedId, IsPublished, [Owner], Json, "
                   "Version) VALUES (?,?,352,33,1,7,7,1,?,NULL,1)", (20000 + i, g, FIXTURE_USER))
    db.commit()
    return db


ENTITY_FIELDS = ("TargetTypeId", "Version", "TransCreatedId", "TransModifiedId")


def play_sqlite(db, cards, ops, payload, omit=""):
    """Joue les operations sur la cible synthetique, comme le writer les ecrit sur SQL
    Server : une ligne de journal, les entites et leur audit, les valeurs, l'ordre.

    `omit` sert aux mutants du banc : le nom d'un champ d'audit (ou d'Owner) retire de
    l'INSERT ; "journal" (aucune ligne de journal) ; "journal-fk" (une identite de journal
    inventee) ; "group-audit" (le groupe reecrit sans son audit). La cible porte les
    contraintes NOT NULL et les cles etrangeres MESUREES sur la base servie le 07/12 :
    le mutant echoue sur la contrainte, ou est vu par `audit_back` - il ne passe pas.
    """
    a = payload["audit"]
    if not is_tool_mark(a["tool_user"]):
        raise SystemExit("cible synthetique : la marque d'outil n'a pas la forme d'une marque "
                         "(un nom de compte ?) - rien n'est ecrit")
    tx = None
    if omit == "journal-fk":
        tx = 999999
    elif omit != "journal":
        # Le banc n'a pas le defaut `getutcdate()` de la base servie : il ecrit l'heure que
        # le serveur remplirait lui-meme (le writer ne fournit que `User`).
        import datetime
        tx = db.execute("INSERT INTO TsDynDataTransaction ([Timestamp], [User]) VALUES (?, ?)",
                        (datetime.datetime.now(datetime.timezone.utc).strftime(
                            "%Y-%m-%d %H:%M:%S"), a["tool_user"])).lastrowid
    supplied = {"TargetTypeId": a["target_type_id"], "Version": 1,
                "TransCreatedId": tx, "TransModifiedId": tx, "Owner": a["tool_user"]}
    cols = [c for c in supplied if c != omit]
    ids = {}
    for e in payload["entities"]:
        cur = db.execute(
            "INSERT INTO TsDynDataEntity (EntityGuid, ContentTypeId, AppId, IsPublished%s) "
            "SELECT ?, ContentTypeId, ?, 1%s FROM TsDynDataContentType WHERE Name = ? AND AppId = ?"
            % ("".join(", " + c for c in cols), "".join(", ?" for c in cols)),
            tuple([e["guid"], e["app"]] + [supplied[c] for c in cols]
                  + [e["content_type"], e["app"]]))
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
    if omit == "group-audit":
        cur = db.execute("UPDATE TsDynDataEntity SET Json = ? WHERE EntityId = ? AND Json = ?",
                         (payload["group_new"], payload["group_entity"], payload["group_old"]))
    else:
        cur = db.execute(
            "UPDATE TsDynDataEntity SET Json = ?, TransModifiedId = ?, Version = Version + 1 "
            "WHERE EntityId = ? AND Json = ? AND TransModifiedId = ? AND Version = ?",
            (payload["group_new"], tx, payload["group_entity"], payload["group_old"],
             a["group_old_modified"], a["group_old_version"]))
    if cur.rowcount != 1:
        raise SystemExit("cible synthetique: l'ordre n'a pas ete ecrit une seule fois")
    db.commit()
    return ids


def audit_back(db, ids, payload):
    """Le pendant, sur le banc, de la relecture in-tx du writer : la ligne de journal, les
    quatre champs (et Owner) de chaque entite creee, l'audit du groupe, et QUI reference la
    ligne. Chaque ecart est un refus qui le NOMME. Rend ce qu'il a relu."""
    a = payload["audit"]
    first = ids[payload["entities"][0]["guid"]]
    tx = db.execute("SELECT TransCreatedId FROM TsDynDataEntity WHERE EntityId = ?",
                    (first,)).fetchone()[0]
    row = db.execute("SELECT [User] FROM TsDynDataTransaction WHERE TransactionId = ?",
                     (tx,)).fetchone()
    if row is None:
        raise SystemExit("relecture: la ligne de journal %s est absente" % tx)
    if row[0] != a["tool_user"]:
        raise SystemExit("relecture: la ligne de journal ne porte pas la marque d'outil")
    for e in payload["entities"]:
        r = db.execute("SELECT TargetTypeId, Version, TransCreatedId, TransModifiedId, "
                       "IsPublished, [Owner] FROM TsDynDataEntity WHERE EntityId = ?",
                       (ids[e["guid"]],)).fetchone()
        if r is None:
            raise SystemExit("relecture: l'entite %s est absente" % e["guid"])
        want = {"TargetTypeId": a["target_type_id"], "Version": 1, "TransCreatedId": tx,
                "TransModifiedId": tx, "IsPublished": 1, "Owner": a["tool_user"]}
        bad = [k for k in want if r[k] != want[k]]
        if bad:
            raise SystemExit("relecture: %s porte un champ different du plan : %s"
                             % (e["guid"], ", ".join(bad)))
    g = db.execute("SELECT Json, TransModifiedId, Version FROM TsDynDataEntity WHERE EntityId = ?",
                   (payload["group_entity"],)).fetchone()
    if g["Json"] != payload["group_new"]:
        raise SystemExit("relecture: le Json du groupe relu differe du plan")
    if g["TransModifiedId"] != tx or g["Version"] != a["group_old_version"] + 1:
        raise SystemExit("relecture: l'audit du groupe differe du plan (transaction %s, Version "
                         "%s ; attendu %s, %s)" % (g["TransModifiedId"], g["Version"], tx,
                                                   a["group_old_version"] + 1))
    refs = db.execute("SELECT COUNT(*) FROM TsDynDataEntity WHERE TransCreatedId = ? "
                      "OR TransModifiedId = ? OR TransDeletedId = ?", (tx, tx, tx)).fetchone()[0]
    if refs != len(payload["entities"]) + 1:
        raise SystemExit("relecture: %s entite(s) referencent la ligne de journal, attendu %s "
                         "(les entites creees et le groupe)"
                         % (refs, len(payload["entities"]) + 1))
    return {"tx": tx, "ids": dict(ids)}


def snapshot(db):
    """Etat complet, comparable : entites (avec leur audit), valeurs, dimensions, et les
    lignes du journal."""
    return {
        "entities": [tuple(r) for r in db.execute(
            "SELECT EntityId, EntityGuid, ContentTypeId, AppId, TargetTypeId, TransCreatedId, "
            "TransModifiedId, TransDeletedId, IsPublished, [Owner], Json, Version "
            "FROM TsDynDataEntity ORDER BY EntityId")],
        "values": [tuple(r) for r in db.execute(
            "SELECT ValueId, EntityId, AttributeId, Value FROM TsDynDataValue ORDER BY ValueId")],
        "dims": [tuple(r) for r in db.execute(
            "SELECT ValueId, DimensionId FROM TsDynDataValueDimension ORDER BY ValueId")],
        "journal": [tuple(r) for r in db.execute(
            "SELECT TransactionId, [Timestamp], [User] FROM TsDynDataTransaction "
            "ORDER BY TransactionId")],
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


# Les COMPARAISONS que la relecture in-transaction doit porter, chacune nommee : une
# colonne relue n'est pas une preuve, c'est la comparaison qui la donne. Contre-revue
# po-2023 du 07/12 (06:46) : les cinq assertions du writer neutralisees une a une
# laissaient le self-test a 133 / 0 - le contrat ne regardait que les lectures.
# Couche dessous (meme relecture, 10:37 ; decision d'ai-01 du 07/12 12:24, W2-61) : un
# terme de comparaison ECRIT ne prouve rien s'il ne PRODUIT pas un refus - le `throw`
# retire, sept comparaisons restaient vertes ; un terme laisse dans un commentaire
# passait pour ecrit ; deux comparaisons de la relecture n'etaient dans aucune liste.
# Chaque entree est donc un couple : le terme de comparaison, son nom, et un fragment du
# message du `throw` que ce terme doit declencher. Le contrat exige les deux DANS LE MEME
# bloc `if (<comparaison>) { throw "<message>" }`, sans lire les commentaires.
WRITER_ASSERTIONS = [
    ("[string]$jr.u -ne $mark", "la marque de la ligne de journal",
     "la ligne de journal ne porte pas la marque d'outil"),
    ("[int]$r.TargetTypeId -ne [int]$payload.audit.target_type_id", "TargetTypeId des entites",
     "porte un champ d'audit different du plan"),
    ("[int]$r.Version -ne 1", "Version = 1 des entites",
     "porte un champ d'audit different du plan"),
    ("[int]$r.TransCreatedId -ne $txId", "TransCreatedId des entites",
     "porte un champ d'audit different du plan"),
    ("[int]$r.TransModifiedId -ne $txId", "TransModifiedId des entites",
     "porte un champ d'audit different du plan"),
    ("[string]$r.Owner -ne $mark", "le Owner des entites",
     "n'est pas la marque d'outil"),
    ("-not [bool]$r.IsPublished", "IsPublished des entites", "n'est pas publiee"),
    ("[string]$g.Json -ne [string]$payload.group_new", "le Json du groupe",
     "le Json du groupe relu differe du plan"),
    ("[int]$g.TransModifiedId -ne $txId", "TransModifiedId du groupe",
     "l'audit du groupe differe du plan"),
    ("[int]$g.Version -ne ([int]$payload.audit.group_old_version + 1)",
     "Version + 1 du groupe", "l'audit du groupe differe du plan"),
    ("$refs -ne ([int]$payload.entities.Count + 1)",
     "le nombre d'entites qui referencent la ligne de journal",
     "referencent la ligne de journal"),
    ("$n -ne 1", "le nombre de lignes touchees par l'UPDATE du groupe",
     "rangee(s) touchee(s), attendu 1"),
    ("($all - $dims) -ne [int]$e.base_count",
     "le nombre de valeurs sans dimension de chaque entite (base_count)",
     "valeur(s) dont $dims dimensionnee(s)"),
    ("$dims -ne [int]$e.dim_count",
     "le nombre de valeurs dimensionnees de chaque entite (dim_count)",
     "valeur(s) dont $dims dimensionnee(s)"),
]

# Un bloc qui REFUSE : `if (<comparaison>) { throw "<message>" }` - le `throw` est le
# premier etat du bloc, le message est entre guillemets doubles. Le moule du writer est
# fixe ; une autre forme ne compte pas : elle est refusee, nommee.
_RE_REFUSAL = re.compile(r'(?<![\w$])if \(([^{}]*?)\)\s*\{\s*throw "((?:[^"`]|`.)*)"')


def ps_without_comments(text):
    """Le texte PowerShell SANS ses commentaires : de `#` jusqu'a la fin de la ligne, et
    les blocs `<# ... #>`. Memes lignes, memes numeros - un commentaire devient du blanc.
    Une chaine reste telle quelle (un `#` entre guillemets n'ouvre pas un commentaire) ;
    un here-string n'est pas du code : ses lignes deviennent blanches, jusqu'a son
    terminateur.
    """
    out = []
    block = False   # un commentaire de bloc <# ... #> est ouvert
    here = ""       # un here-string est ouvert : `here` est son terminateur ("@ ou '@)
    for line in text.split("\n"):
        if here:
            body = line.lstrip()
            if not body.startswith(here):
                out.append("")
                continue
            line = " " * (len(line) - len(body) + len(here)) + body[len(here):]
            here = ""
        kept = []
        quote = ""   # le guillemet de la chaine ouverte sur cette ligne
        i, n = 0, len(line)
        while i < n:
            if block:
                end = line.find("#>", i)
                if end < 0:
                    break
                block = False
                i = end + 2
                continue
            ch = line[i]
            if quote == '"' and ch == "`" and i + 1 < n:
                kept.append(line[i:i + 2])
                i += 2
                continue
            if quote and ch == quote:
                if quote == "'" and line[i + 1:i + 2] == "'":
                    kept.append("''")
                    i += 2
                    continue
                quote = ""
            elif not quote and ch in "\"'":
                # `@"` ou `@'` en fin de ligne ouvre un here-string.
                if line[i - 1:i] == "@" and not line[i + 1:].strip():
                    kept.append(ch)
                    here = ch + "@"
                    break
                quote = ch
            elif not quote and line[i:i + 2] == "<#":
                block = True
                i += 2
                continue
            elif not quote and ch == "#":
                break
            kept.append(ch)
            i += 1
        out.append("".join(kept))
    return "\n".join(out)



def _morceaux(condition):
    """Les morceaux d'une condition de refus, coupes sur ` -or ` de PREMIER niveau : une
    parenthese ouverte ne compte pas, une chaine non plus. Raccourcis et bornes aux deux
    bouts. La condition d'aucun bloc du writer reel ne porte de `-and` ni de `-xor` de
    premier niveau : un morceau qui en porte un n'est pas une comparaison de la liste,
    et c'est le contrat qui le refuse."""
    morceaux, profondeur, quote, debut, i, n = [], 0, "", 0, 0, len(condition)
    while i < n:
        ch = condition[i]
        if quote:
            if quote == '"' and ch == "`":
                i += 2
                continue
            if ch == quote:
                quote = ""
        elif ch in (chr(34), chr(39)):
            quote = ch
        elif ch == "(":
            profondeur += 1
        elif ch == ")":
            profondeur -= 1
        elif profondeur == 0 and condition.startswith(" -or ", i):
            morceaux.append(condition[debut:i])
            i += len(" -or ")
            debut = i
            continue
        i += 1
    morceaux.append(condition[debut:])
    return [m.strip() for m in morceaux]


def check_writer_contract(text):
    """Le contrat du TEXTE du writer : le banc ne peut pas le jouer, alors c'est son texte
    qui est sous contrat - ici, avant la base.

    Decision d'ai-01 du 07/12/2026 (PR #2549) : chaque entite porte TargetTypeId, Version,
    TransCreatedId et TransModifiedId ; la ligne de journal est ecrite dans la meme
    transaction et son identite est capturee ; le groupe recoit son audit ; la colonne
    `User` et `Owner` recoivent la marque d'outil, liee au plan. Un texte qui perd l'un de
    ces elements est refuse, NOMME.

    Ce que le contrat ne voit pas : une VALEUR fausse derriere une colonne presente. Ce
    sont la relecture in-tx du writer et `audit_back` qui la voient.

    Les COMPARAISONS de la relecture in-tx sont sous contrat par COUPLE (W2-61) : le
    terme de comparaison ET le fragment du message du `throw` qu'il declenche, dans le
    meme bloc `if (...) { throw ... }`, lus hors commentaires. Un terme sans son refus
    est refuse comme tel ; un terme seulement commente est refuse comme absent. Seule
    cette forme compte : le contrat protege d'une regression du texte (comparaison
    retiree, bloc vide), ce n'est pas une lecture du PowerShell - un texte ecrit
    autrement est refuse, nomme, jamais suppose equivalent.
    La liaison est EXACTE (contre-revue 2 de po-2023 du 07/12, 21:06Z) : la condition
    d'un bloc qui porte une comparaison de la liste est coupee sur ` -or ` de premier
    niveau, et chaque morceau doit ETRE une comparaison de la liste. Un terme qui reste
    inclus dans un texte ecrit autrement - un litteral derive (`-ne 1` devenu `-ne 10`),
    une conjonction ou une disjonction ajoutee, une condition inversee, un `-or` devenu
    `-and` - ne decide plus ce que la liste attend : refuse, nomme. Un bloc qui ne porte
    AUCUNE comparaison de la liste (les refus de precondition) n'est pas lie par cette
    regle ; une sortie anticipee qui rend un bloc inatteignable reste hors de portee.
    Les aiguilles ci-dessous
    (colonnes, INSERT du journal, capture d'identite, audit du groupe, marque,
    IDENT_CURRENT) sont encore cherchees dans le texte brut, commentaires compris.
    """
    m = re.search(r"INSERT INTO TsDynDataEntity \(([^)]*)\)", text)
    if not m:
        raise SystemExit("writer : l'INSERT de TsDynDataEntity est introuvable")
    cols = {c.strip() for c in m.group(1).split(",")}
    for c in ENTITY_FIELDS + ("Owner",):
        if c not in cols:
            raise SystemExit("writer : l'INSERT de TsDynDataEntity ne fournit pas %s" % c)
    for needle, name in (
            ("INSERT INTO TsDynDataTransaction ([User])", "l'INSERT de la ligne de journal"),
            ("OUTPUT INSERTED.TransactionId", "la capture de l'identite de la ligne de journal"),
            ("TransModifiedId = @t, Version = Version + 1", "l'audit du groupe"),
            ("$mark = [string]$payload.audit.tool_user", "la marque d'outil liee au plan")):
        if needle not in text:
            raise SystemExit("writer : %s est absent" % name)
    # La relecture in-tx, champ par champ : une liste SELECT amputee d'UN SEUL des quatre
    # champs doit rougir en le nommant (le contrat porte sur chaque champ, pas sur une
    # liste recopiee telle quelle).
    mr = re.search(r"SELECT ([^\n]*?) FROM TsDynDataEntity WHERE EntityId = @e", text)
    if not mr:
        raise SystemExit("writer : la relecture in-tx des entites est introuvable")
    relus = {c.strip() for c in mr.group(1).split(",")}
    for c in ENTITY_FIELDS:
        if c not in relus:
            raise SystemExit("writer : la relecture in-tx ne relit pas %s" % c)
# La marque d'abord : une relecture qui l'a perdue est refusee pour ce motif-la, pas
# pour une comparaison manquante (C52 garde son message propre).
    if text.count("$mark") < 5:
        raise SystemExit("writer : la marque d'outil n'est pas portee par le journal, Owner et "
                         "leurs relectures (%s emplois, attendu 5 au moins)" % text.count("$mark"))
    # Le couple, hors commentaires : chaque terme dans la condition d'un bloc dont le
    # `throw` dit ce que son entree attend - et par liaison EXACTE : la condition d'un
    # bloc qui porte une comparaison de la liste est coupee sur ` -or ` de premier
    # niveau, et chaque morceau doit ETRE une comparaison de la liste. Un bloc qui ne
    # porte AUCUNE comparaison de la liste - les refus de precondition - n'est pas lie.
    code = ps_without_comments(text)
    blocs = _RE_REFUSAL.findall(code)
    decoupes = [_morceaux(cond) for cond, _ in blocs]
    termes = {t for t, _, _ in WRITER_ASSERTIONS}
    silent, deaf, detournes = [], [], []
    for pieces in decoupes:
        if (any(t in p for t in termes for p in pieces)
                and not all(p in termes for p in pieces)):
            detournes.append(pieces)
    for term, name, fragment in WRITER_ASSERTIONS:
        if term not in code:
            silent.append(name)
        elif not any(term in pieces and fragment in msg
                     for pieces, (_, msg) in zip(decoupes, blocs)):
            deaf.append((name, fragment))
    if silent:
        raise SystemExit("writer : %s (une colonne relue sans comparaison ne prouve rien)"
                         % " ; ".join("la relecture in-tx ne COMPARE pas %s" % n
                                      for n in silent))
    if detournes:
        msgs = []
        for pieces in detournes:
            noms = [n for t, n, _ in WRITER_ASSERTIONS if any(t in p for p in pieces)]
            if not noms:
                noms = ["(bloc sans comparaison de la liste)"]
            for piece in pieces:
                if piece not in termes:
                    msgs.append("la comparaison %s est ecrite autrement : `%s`" % (
                        " ; ".join(noms), piece))
        raise SystemExit(
            "writer : %s (une comparaison ecrite autrement ne decide pas ce que la "
            "liste attend)" % " ; ".join(msgs))
    if deaf:
        raise SystemExit(
            "writer : %s (un terme ecrit sans son `throw` ne prouve rien)"
            % " ; ".join("la comparaison %s ne produit AUCUN refus - attendu : le terme "
                         "dans la condition d'un bloc dont le `throw` dit '%s'" % (n, f)
                         for n, f in deaf))
    if "IDENT_CURRENT" in text:
        raise SystemExit("writer : lit IDENT_CURRENT - une identite n'est jamais une mesure d'etat")


# Ce que l'inverse emploie, et rien d'autre : le rejeu lit ligne par ligne, et un enonce
# qui n'entre dans aucune de ces formes est un refus nomme.
_RE_DECLARE = re.compile(r"DECLARE @g INT = (\d+);")
_RE_DECLARE_TX = re.compile(
    r"DECLARE @tx INT = \(SELECT MIN\(e\.TransCreatedId\) FROM TsDynDataEntity e "
    r"WHERE (.+) AND e\.AppId IN \(([\d, ]+)\)\);")
_RE_IF = re.compile(r"IF (NOT )?EXISTS \(SELECT 1 FROM (TsDynData\w+) *(.*?) WHERE (.*)\)$")
_RE_THROW = re.compile(r"THROW (\d+), N?'((?:[^']|'')*)', 1;")
_RE_DELETE_ALIAS = re.compile(r"DELETE (\w+) FROM (TsDynData\w+) \1 (.*?) WHERE (.+);$")
_RE_UPDATE_GROUP = re.compile(
    r"UPDATE TsDynDataEntity SET Json = N'((?:[^']|'')*)', TransModifiedId = (\d+), "
    r"Version = (\d+) WHERE EntityId = @g;$")
_RE_DELETE_ENTITY = re.compile(r"DELETE FROM TsDynDataEntity WHERE (.+);$")
_RE_DELETE_TX = re.compile(
    r"DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx AND \[User\] = "
    r"N'((?:[^']|'')*)';$")


def _to_sqlite(text, g, tx=None):
    """T-SQL -> SQLite, pour les formes ci-dessus : N'..' devient '..', et @g / @tx prennent
    leur valeur HORS des litteraux (un @g dans un texte pose n'est pas une variable)."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        prefix_free = not (out and (out[-1].isalnum() or out[-1] == "_"))
        if (c == "'" or (c == "N" and i + 1 < n and text[i + 1] == "'" and prefix_free)):
            if c == "N":
                i += 1
            out.append("'")
            i += 1
            while i < n:
                if text.startswith("''", i):
                    out.append("''")
                    i += 2
                elif text[i] == "'":
                    out.append("'")
                    i += 1
                    break
                else:
                    out.append(text[i])
                    i += 1
        elif text.startswith("@tx", i):
            if tx is None:
                raise SystemExit("inverse genere : @tx employe sans etre declare")
            out.append(str(tx))
            i += 3
        elif text.startswith("@g", i):
            if g is None:
                raise SystemExit("inverse genere : @g employe sans etre declare")
            out.append(str(g))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def play_generated(db, sql):
    """L'inverse GENERE, joue tel quel sur la cible synthetique.

    C'est l'artefact que web2 gardera qui est eprouve, pas une seconde lecture ecrite en
    Python : deux implementations divergent sans que rien ne le voie (contre-revue
    po-2024, N1 et N2, #2530). Une garde qui parle annule la transaction et ne nomme que
    sa cause ; un enonce hors des formes connues est un refus du meme genre.

    Ce que le rejeu NE prouve pas : la semantique T-SQL (THROW, XACT_ABORT) et le
    classement de la base - le rejeu compare les textes octet par octet.
    """
    lines = [ln.strip() for ln in sql.split("\n")]
    lines = [ln for ln in lines if ln and not ln.startswith("--")]

    def refuse(message):
        db.rollback()
        raise SystemExit("inverse genere : %s" % message)

    g, tx, i = None, None, 0
    while i < len(lines):
        line = lines[i]
        if line == "SET XACT_ABORT ON; BEGIN TRANSACTION;":
            db.execute("BEGIN")
        elif line == "COMMIT TRANSACTION;":
            db.commit()
        else:
            m = _RE_DECLARE.fullmatch(line)
            m_tx = None if m else _RE_DECLARE_TX.fullmatch(line)
            if m:
                g = int(m.group(1))
            elif m_tx:
                tx = db.execute(_to_sqlite(
                    "SELECT MIN(e.TransCreatedId) FROM TsDynDataEntity e WHERE %s "
                    "AND e.AppId IN (%s)" % (m_tx.group(1), m_tx.group(2)), g)).fetchone()[0]
            elif line.startswith("IF "):
                cond = _RE_IF.fullmatch(line)
                throw = _RE_THROW.fullmatch(lines[i + 1]) if i + 1 < len(lines) else None
                if not cond or not throw:
                    refuse("enonce illisible (ligne %d) : %r" % (i + 1, line[:80]))
                i += 1
                test = "SELECT %sEXISTS (SELECT 1 FROM %s %s WHERE %s)" % (
                    "NOT " if cond.group(1) else "", cond.group(2), cond.group(3),
                    cond.group(4))
                if db.execute(_to_sqlite(test, g, tx)).fetchone()[0]:
                    refuse("%s %s" % (throw.group(1), throw.group(2).replace("''", "'")))
            else:
                m = _RE_DELETE_ALIAS.fullmatch(line)
                m_tx_del = None if m else _RE_DELETE_TX.fullmatch(line)
                if m:
                    body = _to_sqlite("%s %s %s WHERE %s" % (
                        m.group(2), m.group(1), m.group(3), m.group(4)), g, tx)
                    db.execute("DELETE FROM %s WHERE rowid IN (SELECT %s.rowid FROM %s)"
                               % (m.group(2), m.group(1), body))
                elif m_tx_del:
                    db.execute(_to_sqlite(line[:-1], g, tx))
                elif _RE_UPDATE_GROUP.fullmatch(line) or _RE_DELETE_ENTITY.fullmatch(line):
                    db.execute(_to_sqlite(line[:-1], g, tx))
                else:
                    refuse("enonce illisible (ligne %d) : %r" % (i + 1, line[:80]))
        i += 1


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

    # Le schema sous la FORME DU TRANSPORT (458-eav-content-export.py, l.269 : `[string]`
    # sur chaque colonne) : un `bit` y arrive 'True'/'False', et une largeur de texte en
    # OCTETS ('510' = nvarchar(255)). Mesure du 07/12/2026 sur la base servie :
    # `int('False')` levait ValueError, et le `--plan` ne pouvait pas lire le schema.
    WIDTHS = {("TsDynDataTransaction", "User"): ("nvarchar", 510),
              ("TsDynDataEntity", "Owner"): ("nvarchar", 500)}

    def _schema_rows():
        out = []
        for t, cols in REQUIRED_COLUMNS.items():
            for c in sorted(cols):
                typ, ml = WIDTHS.get((t, c), ("int", 4))
                out.append({"tbl": t, "col": c,
                            "nullable": "True" if (t, c) in (("TsDynDataEntity", "Json"),
                                                             ("TsDynDataTransaction", "User"))
                            else "False",
                            "has_default": "1" if c in ("Timestamp", "EntityGuid") else "0",
                            "is_identity": "True" if c == "EntityId" else "False",
                            "typ": typ, "max_length": str(ml)})
        return out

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
    payload = build_payload(cards, ops, bench_live(live_json), group_new)
    ids = play_sqlite(db, cards, ops, payload)
    read_back(db, cards, ids)
    check("R7 apres pose : l'ordre porte les 9 cartes",
          _current_order(db.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071")
                         .fetchone()[0]) == new_list)
    check("R8 les 3 nouvelles cartes suivent l'ancre dans l'ordre demande",
          _current_order(db.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071")
                         .fetchone()[0])[1:4] == guids)
    check("R9 le reste du Json (hors la liste d'ordre et sa Presentation parallele) est "
          "intact, enveloppe comprise",
          _strip_at(_strip_at(json.loads(group_new), GROUP_ORDER_PATH)[0],
                    GROUP_ORDER_PATH[:-2] + ["Presentation", "*"])[0]
          == _strip_at(_strip_at(json.loads(live_json), GROUP_ORDER_PATH)[0],
                       GROUP_ORDER_PATH[:-2] + ["Presentation", "*"])[0])

    # R10 : l'inverse GENERE, joue tel quel sur un etat sain, rend l'etat d'avant. Une
    # garde qui refuserait toujours (un Json compare a un autre texte, par exemple) rouge
    # ici : le rejeu ne passe pas par une lecture parallele ecrite en Python.
    STAMP = "20260101T000000Z"
    sql = inverse_sql(ops, payload, STAMP)
    try:
        play_generated(db, sql)
        r10 = "aucun refus"
    except SystemExit as exc:
        db.rollback()
        r10 = str(exc)
    after = snapshot(db)
    check("R10 inverse genere, joue tel quel : etat octet pour octet egal a l'etat d'avant",
          r10 == "aucun refus" and after == before, r10[:160])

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

    # R11-R15 : la FORME du Json du groupe, mesuree le 07/12 sur la base servie - l'enveloppe
    # 2sxc de l'onglet Content. Deux listes de GUID y vivent (`Content`, 6 ; `Template`, 1) :
    # sans le chemin mesure, `_current_order` refuserait, ou lirait le template pour l'ordre.
    env = json.loads(live_json)
    try:
        ok11 = (_current_order(live_json) == FIXTURE_EXISTING
                and locate_order(live_json, FIXTURE_EXISTING) == GROUP_ORDER_PATH)
        d11 = ""
    except SystemExit as exc:
        ok11, d11 = False, str(exc)
    check("R11 l'ordre est la liste `Entity.Attributes.Entity.Content.*`, malgre une seconde "
          "liste de GUID (`Template`)", ok11, d11[:160])
    try:
        ok12 = _current_order(live_json, "Content") == FIXTURE_EXISTING
        d12 = ""
    except SystemExit as exc:
        ok12, d12 = False, str(exc)
    check("R12 `--group-key Content` designe la meme liste que la forme mesuree",
          ok12, d12[:160])
    empty_env = copy.deepcopy(env)
    empty_env["Entity"]["Attributes"]["Entity"]["Content"]["*"] = []
    refuses("R13 enveloppe dont la liste d'ordre est vide : refus qui dit sa longueur "
            "(et non le template pris pour l'ordre)",
            lambda: _current_order(json.dumps(empty_env)), "liste d'ordre trop courte: 0")
    junk_env = copy.deepcopy(env)
    junk_env["Entity"]["Attributes"]["Entity"]["Content"]["*"] = ["pas-un-guid"]
    refuses("R13b enveloppe dont la liste d'ordre porte autre chose que des GUID : refuse, "
            "en nommant le chemin",
            lambda: _current_order(json.dumps(junk_env)),
            "la liste d'ordre Entity.Attributes.Entity.Content")
    # R16-R18 : la liste PRESENTATION est parallele a l'ordre (mesure du 07/12 : 269
    # groupes servis lus, 0 ecart de longueur). Une pose qui n'etend pas les deux listes
    # ensemble produit un document qu'aucun groupe servi ne porte.
    def _pres_of(jtext):
        return json.loads(jtext)["Entity"]["Attributes"]["Entity"]["Presentation"]["*"]
    # Le Json de la pose, PAS celui de `db` : a ce point le banc a rejoue l'inverse (R10)
    # et se trouve revenu a l'etat d'avant - le relire ici mesurerait l'avant.
    want_pres = [FIXTURE_PRESENTATION[0]] + [None] * len(guids) + FIXTURE_PRESENTATION[1:]
    check("R16 apres pose : Presentation reste parallele a l'ordre (9 emplacements)," 
          " les existants gardent le leur, les nouveaux valent None",
          _pres_of(group_new) == want_pres, str(_pres_of(group_new))[:400])

    def _with_pres(jtext, pres):
        d = json.loads(jtext)
        d["Entity"]["Attributes"]["Entity"]["Presentation"] = {"*": list(pres)}
        return json.dumps(d)
    refuses("R17 Presentation de longueur differente de l'ordre : refus qui dit les deux "
            "longueurs, avant toute ecriture",
            lambda: rewrite_group_json(_with_pres(live_json, FIXTURE_PRESENTATION[:-1]),
                                       FIXTURE_EXISTING, new_list),
            "ne sont plus paralleles")
    def _no_pres(jtext):
        d = json.loads(jtext)
        del d["Entity"]["Attributes"]["Entity"]["Presentation"]
        return json.dumps(d)
    refuses("R18 Presentation absente : refus qui la nomme, avant toute ecriture",
            lambda: rewrite_group_json(_no_pres(live_json), FIXTURE_EXISTING, new_list),
            "pas de liste Presentation")
    # R19-R20 : la casse des GUID. La base sert l'ordre en minuscules, le registre et
    # `--after` en majuscules ; le premier `--plan` reel du 07/12 refusait l'ancre pour
    # cette seule raison.
    lc = [g.lower() for g in FIXTURE_EXISTING]
    try:
        o19, n19 = build_ops(cards, guids, DEFAULT_ANCHOR, lc)
        ok19 = n19 == [lc[0]] + list(guids) + lc[1:]
        d19 = str(n19)[:160]
    except SystemExit as exc:
        ok19, d19 = False, str(exc)
    check("R19 ancre comparee sans la casse, et l'ordre existant garde SA graphie",
          ok19 and n19[0] == lc[0], d19)
    refuses("R20 ancre absente meme sans la casse : refus qui la nomme",
            lambda: build_ops(cards, guids, "00000000-0000-0000-0000-000000000000", lc),
            "ancre absente de l'ordre courant")
    refuses("R14 un groupe d'un autre content type est refuse, et le refus nomme le type",
            lambda: check_group_ct("Link"), "content type du groupe inattendu: Link")
    try:
        ok15 = (check_group_ct("2SexyContent-ContentGroup") is None
                and check_group_ct("Default (built in)") is None)
        d15 = ""
    except SystemExit as exc:
        ok15, d15 = False, str(exc)
    check("R15 les deux noms de content type mesures pour le groupe sont acceptes",
          ok15, d15[:160])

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
    AUDIT0 = {"version": 7, "created_id": 7, "modified_id": 9}
    st = {"json": live_json, "current_guids": list(current), "group_audit": dict(AUDIT0)}
    st_same = {"json": live_json, "current_guids": list(current), "group_audit": dict(AUDIT0)}
    i = live_json.index('"') + 1
    st_char = {"json": live_json[:i] + ("X" if live_json[i] != "X" else "Y") + live_json[i + 1:],
               "current_guids": list(current), "group_audit": dict(AUDIT0)}
    st_ord = {"json": live_json, "current_guids": list(reversed(current)),
              "group_audit": dict(AUDIT0)}
    # C8b : l'audit du groupe seul, a Json et ordre egaux. Un ROLLBACK qui rend le Json mais
    # laisse TransModifiedId ou Version deplaces n'a pas rendu l'etat d'avant : sans cette
    # cle dans la comparaison, C8 resterait vert.
    st_audit = {"json": live_json, "current_guids": list(current),
                "group_audit": {"version": 8, "created_id": 7, "modified_id": 12}}
    v, _ = compare_states(st, st_same)
    check("C8 etat identique : rendu conforme", v is True)
    v, _ = compare_states(st, st_audit)
    check("C8b audit du groupe deplace (Version, transaction) a Json et ordre egaux : "
          "ecart vu", v is False)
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

    # C12-C14, C20-C26 : l'inverse GENERE a TROIS gardes, toutes avant la premiere
    # ecriture ; et ce qui est joue est l'artefact lui-meme - le SQL que web2 gardera -
    # jamais une seconde lecture ecrite en Python (contre-revue po-2024, N1 et N2,
    # #2530 : compter les THROW et ordonner les DELETE disait que les gardes etaient la,
    # pas ce qu'elles comparaient). Chaque cas pose, MUTE l'etat, puis joue le SQL genere :
    # le rejeu doit refuser, NOMMER sa cause, et laisser l'etat tel que la mutation l'a
    # laisse - la preuve qu'aucune ecriture n'a precede le refus.
    def posed(fabricate=None):
        d0 = build_fixture()
        j0 = d0.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071").fetchone()[0]
        c0 = _current_order(j0)
        o0, nl0 = build_ops(cards, guids, DEFAULT_ANCHOR, c0)
        p0 = build_payload(cards, o0, bench_live(j0), rewrite_group_json(j0, c0, nl0))
        if fabricate:
            fabricate(p0)
        play_sqlite(d0, cards, o0, p0)
        return d0, inverse_sql(o0, p0, STAMP)

    def wipe_entity(d0, guid):
        d0.execute("DELETE FROM TsDynDataValueDimension WHERE ValueId IN ("
                   "SELECT v.ValueId FROM TsDynDataValue v JOIN TsDynDataEntity e "
                   "ON e.EntityId = v.EntityId WHERE e.EntityGuid = ?)", (guid,))
        d0.execute("DELETE FROM TsDynDataValue WHERE EntityId IN "
                   "(SELECT EntityId FROM TsDynDataEntity WHERE EntityGuid = ?)", (guid,))
        d0.execute("DELETE FROM TsDynDataEntity WHERE EntityGuid = ?", (guid,))

    def first_value_id(d0, guid):
        return d0.execute(
            "SELECT MIN(v.ValueId) FROM TsDynDataValue v JOIN TsDynDataEntity e "
            "ON e.EntityId = v.EntityId WHERE e.EntityGuid = ?", (guid,)).fetchone()[0]

    def first_dimensioned_value_id(d0, guid):
        return d0.execute(
            "SELECT MIN(v.ValueId) FROM TsDynDataValue v "
            "JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId "
            "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId WHERE e.EntityGuid = ?",
            (guid,)).fetchone()[0]

    def value_of(d0, value_id):
        return d0.execute("SELECT Value FROM TsDynDataValue WHERE ValueId = ?",
                          (value_id,)).fetchone()[0]

    def value_motif(d0, value_id):
        """Le refus d'une valeur nomme le champ, la dimension et l'entite de SA ligne."""
        return d0.execute(
            "SELECT 'la valeur ' || a.StaticName || ' (dim ' || COALESCE(vd.DimensionId, 0) "
            "|| ') de ' || e.EntityGuid FROM TsDynDataValue v "
            "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
            "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId "
            "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId "
            "WHERE v.ValueId = ?", (value_id,)).fetchone()[0]

    def guard_case(code, code_state, what, mutate, motif, fabricate=None):
        """Pose, lit le motif ATTENDU sur l'etat pose, mute, joue l'inverse genere.

        Le motif est lu sur l'etat d'avant la mutation et nomme la ligne mutee : un
        refus qui viendrait d'une AUTRE garde (le Json du groupe, une autre valeur) ne
        passe pas pour le sien.
        """
        d0, sql0 = posed(fabricate)
        expect = motif(d0) if callable(motif) else motif
        real = mutate(d0)
        state = snapshot(d0)
        msg = refused_message(lambda: play_generated(d0, sql0))
        check("C%s inverse : %s, refuse (motif nomme)" % (code, what),
              expect in msg and real is not False,
              "message %r (attendu %r)" % (msg[:160], expect))
        check("C%s inverse refuse : l'etat reste celui de la pose, aucune ligne ecrite (%s)"
              % (code_state, what), snapshot(d0) == state)

    def first_value_motif(d0):
        return value_motif(d0, first_value_id(d0, guids[0]))

    guard_case("12", "13", "une valeur editee apres la pose",
               lambda d0: d0.execute("UPDATE TsDynDataValue SET Value = 'x' WHERE ValueId = ?",
                                     (first_value_id(d0, guids[0]),)),
               first_value_motif)
    guard_case("14", "14b", "une entite absente",
               lambda d0: wipe_entity(d0, guids[0]), "entite absente: %s" % guids[0])

    def _dimension_changed(d0):
        d0.execute("UPDATE TsDynDataValueDimension SET DimensionId = DimensionId + 1 "
                   "WHERE ValueId = ?", (first_dimensioned_value_id(d0, guids[0]),))

    guard_case("20", "20b", "une dimension changee apres la pose", _dimension_changed,
               lambda d0: value_motif(d0, first_dimensioned_value_id(d0, guids[0])))
    guard_case("21", "21b", "le Json du groupe modifie apres la pose",
               lambda d0: d0.execute("UPDATE TsDynDataEntity SET Json = ? WHERE EntityId = 10071",
                                     (live_json,)),
               "le Json du groupe ne vaut plus")
    guard_case("22", "22b", "une entite passee dans un autre app (garde 50002)",
               lambda d0: d0.execute("UPDATE TsDynDataEntity SET AppId = 99 WHERE EntityGuid = ?",
                                     (guids[0],)),
               "entite absente: %s" % guids[0])
    guard_case("23", "23b", "un content type renomme apres la pose",
               lambda d0: d0.execute("UPDATE TsDynDataContentType SET Name = 'Lien' "
                                     "WHERE ContentTypeId = 352"),
               first_value_motif)
    guard_case("29", "29b", "un content type passe dans un autre app",
               lambda d0: d0.execute("UPDATE TsDynDataContentType SET AppId = 99 "
                                     "WHERE ContentTypeId = 352"),
               first_value_motif)

    # C24 : la comparaison est une EGALITE. Un joker de motif (`_`, `%`) dans la valeur
    # posee absorberait un caractere edite sous un LIKE, et l'inverse supprimerait une
    # valeur editee. Le plan est FABRIQUE pour porter ces jokers : le registre peut ne
    # pas en contenir, et ce controle ne doit pas dependre de ce qu'il contient.
    JOKER, JOKER_GUID = "ab_cd%ef", payload["values"][0]["guid"]

    def _joker_edit(d0):
        vid = first_value_id(d0, JOKER_GUID)
        if value_of(d0, vid) != JOKER:
            return False
        # Un caractere remplace sous le `_`, un autre insere sous le `%` : deux ecarts
        # que `LIKE` absorbe et que l'egalite voit.
        d0.execute("UPDATE TsDynDataValue SET Value = 'abXcdYef' WHERE ValueId = ?", (vid,))
        return value_of(d0, vid) == "abXcdYef"

    guard_case("24", "24b", "une valeur editee SOUS UN JOKER (`_`, `%`) de la valeur posee",
               _joker_edit, lambda d0: value_motif(d0, first_value_id(d0, JOKER_GUID)),
               fabricate=lambda p0: p0["values"][0].update({"value": JOKER}))

    # C27-C28 : les deux autres conditions de la garde 50003 que ni le compte ni l'ordre
    # ne tenaient - l'ATTRIBUT de la valeur, et son etat (non supprime logiquement).
    def _swapped_fields(d0):
        # Deux valeurs de base (dimension 0) de la meme carte changent de champ : chaque
        # texte existe encore sur l'entite, mais plus sous son attribut.
        rows = d0.execute(
            "SELECT v.ValueId, v.Value FROM TsDynDataValue v "
            "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId WHERE e.EntityGuid = ? "
            "AND NOT EXISTS (SELECT 1 FROM TsDynDataValueDimension vd WHERE vd.ValueId = v.ValueId) "
            "ORDER BY v.ValueId LIMIT 2", (guids[0],)).fetchall()
        if len(rows) != 2 or rows[0]["Value"] == rows[1]["Value"]:
            return False
        for k in (0, 1):
            d0.execute("UPDATE TsDynDataValue SET Value = ? WHERE ValueId = ?",
                       (rows[1 - k]["Value"], rows[k]["ValueId"]))
        return True

    guard_case("27", "27b", "deux valeurs de la meme carte qui changent de champ", _swapped_fields,
               first_value_motif)
    guard_case("28", "28b", "un attribut supprime logiquement apres la pose",
               lambda d0: d0.execute("UPDATE TsDynDataAttribute SET TransDeletedId = 1 "
                                     "WHERE StaticName = 'Title'"),
               first_value_motif)

    # C30 : la garde 50003 parle pour SON app. Un homonyme du GUID dans un autre app,
    # portant le meme texte sur le meme attribut, ne tient pas lieu de la valeur posee :
    # dans l'app de la carte, cette valeur a disparu. La garde 50002 passe (l'entite de
    # l'app est la) ; sans `e.AppId` dans la 50003, l'homonyme la ferait taire. L'homonyme
    # est FABRIQUE : c'est un etat que le schema admet, pas un etat du registre.
    def _homonym(d0):
        vid = first_value_id(d0, guids[0])
        row = d0.execute(
            "SELECT v.AttributeId AS a, v.Value AS val FROM TsDynDataValue v "
            "WHERE v.ValueId = ?", (vid,)).fetchone()
        twin = d0.execute(
            "INSERT INTO TsDynDataEntity (EntityGuid, ContentTypeId, AppId, TargetTypeId, "
            "TransCreatedId, TransModifiedId, IsPublished, [Owner], Json, Version) "
            "VALUES (?, 352, 99, 1, ?, ?, 1, ?, NULL, 1)",
            (guids[0], FIXTURE_GROUP["created_id"], FIXTURE_GROUP["modified_id"],
             FIXTURE_USER)).lastrowid
        d0.execute("INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) VALUES (?,?,?)",
                   (twin, row["a"], row["val"]))
        d0.execute("DELETE FROM TsDynDataValue WHERE ValueId = ?", (vid,))
        return d0.execute("SELECT COUNT(*) FROM TsDynDataEntity WHERE EntityGuid = ?",
                          (guids[0],)).fetchone()[0] == 2

    guard_case("30", "30b", "la valeur a disparu de l'app, un homonyme du GUID la porte "
               "dans un autre app", _homonym, first_value_motif)

    # C25 : un enonce hors des formes connues. La forme est celle du mutant de po-2024 :
    # une garde qui jette TOUJOURS ; sur un etat sain, l'inverse ne pourrait plus s'y
    # appliquer, et rien ne le disait. La premiere garde du texte genere est remplacee :
    # le controle ne depend d'aucune garde en particulier.
    d, sql0 = posed()
    at = sql0.index("\nIF ") + 1
    broken = sql0[:at] + "IF N'toujours' IS NOT NULL OR 33 = 33" + sql0[sql0.index("\n", at):]
    state = snapshot(d)
    msg = refused_message(lambda: play_generated(d, broken))
    check("C25 inverse : un enonce illisible est refuse (motif nomme)",
          "enonce illisible" in msg, "message %r" % msg[:160])
    check("C25 inverse refuse : aucune ligne ecrite (enonce illisible)", snapshot(d) == state)

    # C26 : le rejeu lit une ligne par enonce ; un saut de ligne dans un texte pose rendrait
    # cet artefact illisible pour lui. La generation refuse, avant la pose.
    bad = copy.deepcopy(payload)
    bad["values"][0]["value"] += "\n"
    refuses("C26 generation : un texte pose porte un saut de ligne, l'inverse n'est pas genere",
            lambda: inverse_sql(ops, bad, STAMP), "porte un saut de ligne")

    # C15-C16 : l'inverse GENERE porte les trois gardes, toutes avant la premiere
    # ecriture. Le compte et l'ordre disent qu'elles sont la ; leurs conditions sont
    # eprouvees ci-dessus, en les faisant parler.
    counts = (sql.count("THROW 50001"), sql.count("THROW 50002"), sql.count("THROW 50003"),
              sql.count("THROW 50004"), sql.count("THROW 50005"))
    want_counts = (2, len(payload["entities"]), len(payload["values"]), 1, 1)
    check("C15 inverse : deux gardes 50001 (Json du groupe, audit du groupe), une 50002 par "
          "entite, une 50003 par valeur, une 50004 (ligne de journal), une 50005 (autre "
          "entite sur la transaction)",
          counts == want_counts, "trouvees %s, attendu %s" % (counts, want_counts))
    check("C16 inverse : aucun DELETE avant la derniere garde",
          sql.index("DELETE") > sql.rindex("THROW"))
    check("C16b inverse : la ligne de journal ne se supprime que gardee par sa marque",
          "DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx AND [User] = N'%s';"
          % TOOL_USER in sql)

    # 4. mutants : chacun doit rougir SA regle, par le mecanisme attendu
    #    Le seau est exige : un mutant qui echoue par accident (une exception qui n'est
    #    pas un refus nomme) n'a rien eprouve de la garde (contre-revue po-2024, F2).
    def mutant_verdict(mutate):
        d2 = build_fixture()
        j = d2.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071").fetchone()[0]
        cur = _current_order(j)
        o2, nl2 = build_ops(cards, guids, DEFAULT_ANCHOR, cur)
        gn2 = rewrite_group_json(j, cur, nl2)
        p2 = build_payload(cards, o2, bench_live(j), gn2)
        mutate(p2, nl2)
        try:
            i2 = play_sqlite(d2, cards, o2, p2)
            read_back(d2, cards, i2)
            # La relecture d'audit fait partie du verdict : un mutant qui laisse les valeurs
            # justes mais un champ d'audit faux n'a pas ete attrape par `read_back` seul.
            audit_back(d2, i2, p2)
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

    # ---------------------------------------------------------------------------------
    # Decision d'ai-01 du 07/12/2026 (PR #2549) : la ligne de journal, les quatre champs
    # d'audit, et la marque d'outil. Chaque controle ci-dessous rougit quand l'un d'eux
    # manque, ou quand la marque est remplacee par un nom de compte.

    # C35-C36 : la forme d'une marque, et ce qu'elle laisse passer.
    for good in (TOOL_USER, "argumentum-tool:458-p24-97", "argumentum-tool:1-a"):
        check("C35 %r a la forme d'une marque d'outil" % good, is_tool_mark(good))
    for bad, why in (("some-account", "un nom de compte"), ("MYIA-Web1", "une casse de compte"),
                     ("argumentum-tool:", "sans grain"),
                     ("argumentum-tool:135-P23", "majuscules"),
                     ("argumentum-tool:135 p23", "espace"),
                     ("argumentum-tool:135\\p23", "antislash"),
                     ("argumentum-tool:135-p23-72 ", "espace de fin"),
                     ("", "vide"), (None, "None")):
        check("C36 %s n'a pas la forme d'une marque" % why, not is_tool_mark(bad), repr(bad))

    def _by_table(rows=None):
        out = {}
        for r in (rows if rows is not None else _schema_rows()):
            out.setdefault(r["tbl"], {})[r["col"]] = r
        return out

    refuses("C37 une marque remplacee par un nom de compte : refuse, et le refus nomme "
            "la forme attendue", lambda: check_mark_fits(_by_table(), "some-account"),
            "n'a pas la forme d'une marque")
    check("C38 la marque de l'outil tient dans les largeurs mesurees du transport "
          "(User nvarchar(255), Owner nvarchar(250))",
          check_mark_fits(_by_table(), TOOL_USER) is None)

    def _narrow(table, col, bytes_):
        rows = _schema_rows()
        for r in rows:
            if r["tbl"] == table and r["col"] == col:
                r["max_length"] = str(bytes_)
        return rows

    n_mark = len(TOOL_USER)
    refuses("C39 une colonne User trop courte : refuse en la nommant, avec les deux longueurs",
            lambda: check_mark_fits(_by_table(_narrow("TsDynDataTransaction", "User", 40)),
                                    TOOL_USER),
            "TsDynDataTransaction.User porte au plus 20 caractere(s), la marque d'outil en "
            "fait %d" % n_mark)
    refuses("C40 une colonne Owner trop courte : refuse en la nommant",
            lambda: check_mark_fits(_by_table(_narrow("TsDynDataEntity", "Owner", 30)),
                                    TOOL_USER), "TsDynDataEntity.Owner")
    wide = _schema_rows()
    for r in wide:
        if (r["tbl"], r["col"]) in (("TsDynDataTransaction", "User"),
                                    ("TsDynDataEntity", "Owner")):
            r["max_length"] = "-1"
    check("C41 une colonne sans limite (max_length -1) : lue, pas refusee",
          check_mark_fits(_by_table(wide), TOOL_USER) is None)
    check("C42 column_chars : nvarchar compte 2 octets par caractere, -1 n'a pas de limite",
          column_chars({"typ": "nvarchar", "max_length": "510"}) == 255
          and column_chars({"typ": "nvarchar", "max_length": "-1"}) is None
          and column_chars({"typ": "varchar", "max_length": "40"}) == 40)
    refuses("C43 une largeur illisible : refuse en nommant la colonne",
            lambda: check_mark_fits(_by_table([
                r for r in _schema_rows()
                if (r["tbl"], r["col"]) != ("TsDynDataTransaction", "User")]), TOOL_USER),
            "largeur de TsDynDataTransaction.User illisible")

    # C44-C46 : le TargetTypeId est LU sur les Link vivantes, jamais devine.
    tt = resolve_target_type([{"target_type_id": 1, "name": "Default", "n": 2},
                              {"target_type_id": 1, "name": "Default", "n": 3}])
    check("C44 TargetTypeId : une seule valeur distincte sur deux lignes : lue avec son compte",
          tt == {"id": 1, "name": "Default", "n": 5}, repr(tt))
    refuses("C45 TargetTypeId : aucune Link vivante, aucune valeur a supposer",
            lambda: resolve_target_type([]), "0 valeur(s) distincte(s)")
    refuses("C46 TargetTypeId : deux valeurs distinctes, refus qui les nomme",
            lambda: resolve_target_type([{"target_type_id": 1, "name": "Default", "n": 1},
                                         {"target_type_id": 2, "name": "Field", "n": 1}]),
            "2 valeur(s) distincte(s)")

    # C47 : les champs du contrat, retires un a un de l'INSERT du banc. La cible porte les
    # NOT NULL et les cles etrangeres MESUREES le 07/12 ; Owner est NULLable en base, donc
    # seul `audit_back` le voit - c'est le cas qui compte.
    def bench_omit(name, omit, motif):
        d3 = build_fixture()
        j3 = d3.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071").fetchone()[0]
        c3 = _current_order(j3)
        o3, nl3 = build_ops(cards, guids, DEFAULT_ANCHOR, c3)
        p3 = build_payload(cards, o3, bench_live(j3), rewrite_group_json(j3, c3, nl3))
        try:
            i3 = play_sqlite(d3, cards, o3, p3, omit=omit)
            audit_back(d3, i3, p3)
            msg = "aucun refus"
        except SystemExit as exc:
            msg = str(exc)
        except Exception as exc:
            msg = "contrainte (%s: %s)" % (type(exc).__name__, exc)
        check("C47 %s" % name, motif in msg, "message %r (attendu %r)" % (msg[:160], motif))

    bench_omit("TargetTypeId retire de l'INSERT : NOT NULL le refuse",
               "TargetTypeId", "TsDynDataEntity.TargetTypeId")
    bench_omit("Version retiree de l'INSERT : NOT NULL la refuse",
               "Version", "TsDynDataEntity.Version")
    bench_omit("TransCreatedId retire : NOT NULL le refuse",
               "TransCreatedId", "TsDynDataEntity.TransCreatedId")
    bench_omit("TransModifiedId retire : NOT NULL le refuse",
               "TransModifiedId", "TsDynDataEntity.TransModifiedId")
    bench_omit("Owner retire (colonne NULLable en base) : seule la relecture d'audit le voit",
               "Owner", "porte un champ different du plan : Owner")
    bench_omit("aucune ligne de journal : TransCreatedId ne peut pas valoir NULL",
               "journal", "TsDynDataEntity.TransCreatedId")
    bench_omit("identite de journal inventee : la cle etrangere la refuse",
               "journal-fk", "FOREIGN KEY")
    bench_omit("audit du groupe non ecrit : la relecture d'audit le voit",
               "group-audit", "l'audit du groupe differe du plan")

    # C48 : la relecture d'audit elle-meme, mutee apres une pose saine. Chaque mutation
    # doit la faire parler, et NOMMER le champ.
    def audit_mutant(code, name, mutate, motif):
        d4 = build_fixture()
        j4 = d4.execute("SELECT Json FROM TsDynDataEntity WHERE EntityId = 10071").fetchone()[0]
        c4 = _current_order(j4)
        o4, nl4 = build_ops(cards, guids, DEFAULT_ANCHOR, c4)
        p4 = build_payload(cards, o4, bench_live(j4), rewrite_group_json(j4, c4, nl4))
        i4 = play_sqlite(d4, cards, o4, p4)
        audit_back(d4, i4, p4)                 # l'etat sain passe : le controle a un temoin
        mutate(d4, i4, p4)
        msg = refused_message(lambda: audit_back(d4, i4, p4))
        check("C48%s relecture d'audit : %s" % (code, name), motif in msg,
              "message %r (attendu %r)" % (msg[:160], motif))

    def _set(field, val):
        def f(d4, i4, p4):
            d4.execute("UPDATE TsDynDataEntity SET %s = ? WHERE EntityId = ?" % field,
                       (val, i4[p4["entities"][0]["guid"]]))
        return f

    audit_mutant("a", "Owner remplace par un autre texte", _set("Owner", "aaaaaaaaa"),
                 "porte un champ different du plan : Owner")
    audit_mutant("b", "Version differente", _set("Version", 0),
                 "porte un champ different du plan : Version")
    audit_mutant("c", "TargetTypeId different", _set("TargetTypeId", 2),
                 "porte un champ different du plan : TargetTypeId")
    audit_mutant("d", "TransModifiedId pointing at another journal row",
                 _set("TransModifiedId", FIXTURE_GROUP["modified_id"]),
                 "porte un champ different du plan : TransModifiedId")

    def _journal_mark(d4, i4, p4):
        tx = d4.execute("SELECT TransCreatedId FROM TsDynDataEntity WHERE EntityId = ?",
                        (i4[p4["entities"][0]["guid"]],)).fetchone()[0]
        d4.execute("UPDATE TsDynDataTransaction SET [User] = 'some-account' "
                   "WHERE TransactionId = ?", (tx,))

    audit_mutant("e", "ligne de journal signee d'autre chose que la marque", _journal_mark,
                 "ne porte pas la marque d'outil")
    audit_mutant("f", "audit du groupe non pose", lambda d4, i4, p4: d4.execute(
        "UPDATE TsDynDataEntity SET Version = Version + 5 WHERE EntityId = ?",
        (p4["group_entity"],)), "l'audit du groupe differe du plan")
    audit_mutant("g", "une entite de plus reference la ligne de journal",
                 lambda d4, i4, p4: d4.execute(
                     "INSERT INTO TsDynDataEntity (EntityGuid, ContentTypeId, AppId, "
                     "TargetTypeId, TransCreatedId, TransModifiedId, IsPublished, Version) "
                     "VALUES ('00000000-0000-0000-0000-0000000000AA', 352, 99, 1, "
                     "(SELECT TransCreatedId FROM TsDynDataEntity WHERE EntityId = ?), 7, 1, 1)",
                     (i4[p4["entities"][0]["guid"]],)),
                 "entite(s) referencent la ligne de journal")

    # C49 : le TEXTE du writer, qui ne peut pas etre joue sur le banc. Le contrat passe sur
    # le texte reel, puis chaque element est retire : le refus doit le NOMMER.
    check("C49 le writer reel satisfait son contrat",
          refused_message(lambda: check_writer_contract(WRITER_PS)) == "aucun refus",
          refused_message(lambda: check_writer_contract(WRITER_PS))[:160])

    def _writer_without(col):
        m = re.search(r"(INSERT INTO TsDynDataEntity \()([^)]*)(\))", WRITER_PS)
        cols = [c.strip() for c in m.group(2).split(",") if c.strip() != col]
        return WRITER_PS[:m.start(2)] + ", ".join(cols) + WRITER_PS[m.end(2):]

    for col in ENTITY_FIELDS + ("Owner",):
        refuses("C50 le writer sans %s dans l'INSERT : refuse, et le refus le nomme" % col,
                lambda col=col: check_writer_contract(_writer_without(col)),
                "ne fournit pas %s" % col)

    for needle, motif, why in (
            ("INSERT INTO TsDynDataTransaction ([User])",
             "INSERT de la ligne de journal", "la ligne de journal"),
            ("OUTPUT INSERTED.TransactionId",
             "capture de l'identite de la ligne de journal", "la capture de son identite"),
            ("TransModifiedId = @t, Version = Version + 1", "l'audit du groupe",
             "l'audit du groupe")):
        refuses("C51 le writer prive de %s : refuse, et le refus le nomme" % why,
                lambda n=needle: check_writer_contract(WRITER_PS.replace(n, "")), motif)
    RELU = ("TargetTypeId, Version, TransCreatedId, TransModifiedId, IsPublished, Owner")
    for col in ENTITY_FIELDS:
        refuses("C51b le writer dont la relecture in-tx a perdu %s : refuse, et le refus le "
                "nomme" % col,
                lambda col=col: check_writer_contract(WRITER_PS.replace(
                    "SELECT " + RELU,
                    "SELECT " + ", ".join(c.strip() for c in RELU.split(",")
                                          if c.strip() != col), 1)),
                "ne relit pas %s" % col)

    # C53 : les COMPARAISONS, pas seulement les lectures (contre-revue po-2023 du 07/12,
    # constat 3). Chacune retiree du texte reel : le contrat refuse en la nommant.
    for needle, name, _fragment in WRITER_ASSERTIONS:
        refuses("C53 le writer dont la relecture ne COMPARE plus %s : refuse, et le refus "
                "le nomme" % name,
                lambda n=needle: check_writer_contract(WRITER_PS.replace(n, "", 1)),
                "ne COMPARE pas %s" % name)

    # C80 : l'oeil du contrat ne lit pas les commentaires (W2-61). La fonction qui les
    # retire est eprouvee sur un texte fabrique, ligne par ligne : si elle ne retirait
    # plus un commentaire, le mutant D1 passerait pour une comparaison ecrite.
    sample = ps_without_comments("\n".join([
        "# [string]$jr.u -ne $mark",
        "$a = 1 # [int]$r.Version -ne 1",
        '$s = "x # y"',
        '$t = \'x # y\' + "z `# w"',
        "<# un bloc de commentaire",
        "[int]$r.Owner -ne $mark",
        "#>",
        '$h = @"',
        "[int]$r.TransCreatedId -ne $txId",
        '"@',
        "if ($true) { }"]))
    lignes = sample.split("\n")
    check("C80 ps_without_comments : un commentaire de ligne et un de fin de ligne "
          "disparaissent", lignes[0] == "" and lignes[1] == "$a = 1 ", repr(lignes[:2]))
    check("C80b ps_without_comments : un # entre guillemets reste (une chaine n'est pas un "
          "commentaire)",
          lignes[2] == '$s = "x # y"' and lignes[3] == '$t = \'x # y\' + "z `# w"',
          repr(lignes[2:4]))
    check("C80c ps_without_comments : un commentaire de bloc <# ... #> disparait",
          lignes[4] == "" and lignes[5] == "" and lignes[6] == "", repr(lignes[4:7]))
    check("C80d ps_without_comments : le here-string ouvre bien un here-string (sa ligne "
          "d apres n est pas lue comme du code)",
          lignes[7] == '$h = @"' and lignes[8] == "" and lignes[10] == "if ($true) { }",
          repr(lignes[7:]))
    check("C80e ps_without_comments : autant de lignes qu avant, et aucun des quatre termes "
          "retires au commentaire ou au here-string n est dans le code",
          len(lignes) == 11 and not any(t in sample for t in (
              "[string]$jr.u -ne $mark", "[int]$r.Version -ne 1", "[int]$r.Owner -ne $mark",
              "[int]$r.TransCreatedId -ne $txId")), repr(sample))

    # C81 : la liste elle-meme. Chaque entree est un couple trouve dans UN bloc du writer
    # reel ; les termes sont deux a deux distincts ; les deux comparaisons qui manquaient
    # a la liste (comptes de valeurs, lignes touchees par l UPDATE du groupe) y sont.
    reels = _RE_REFUSAL.findall(ps_without_comments(WRITER_PS))
    lies = [any(t in c and f in m for c, m in reels) for t, _, f in WRITER_ASSERTIONS]
    check("C81 WRITER_ASSERTIONS : %d comparaisons, chacune liee a son refus dans le "
          "writer reel, termes deux a deux distincts" % len(WRITER_ASSERTIONS),
          all(lies) and len({t for t, _, _ in WRITER_ASSERTIONS}) == len(WRITER_ASSERTIONS),
          str([n for (_, n, _), oui in zip(WRITER_ASSERTIONS, lies) if not oui]))
    check("C81b les deux comparaisons qui manquaient a la liste y sont (comptes de valeurs, "
          "lignes touchees par l UPDATE du groupe)",
          {"$n -ne 1", "($all - $dims) -ne [int]$e.base_count",
           "$dims -ne [int]$e.dim_count"} <= {t for t, _, _ in WRITER_ASSERTIONS})

    # C82-C85 : le couple, entree par entree, sur le texte reel du writer. Un refus doit
    # tomber ET nommer l'entree.
    def _bloc(text, term):
        """Le bloc `if (...) { throw "..." }` de `text` dont la condition porte `term`."""
        for m in _RE_REFUSAL.finditer(text):
            if term in m.group(1):
                return m
        return None

    def _avec_corps(term, body):
        """Le writer reel : le bloc de `term` garde sa condition, et `body` remplace son
        `throw`."""
        m = _bloc(WRITER_PS, term)
        return WRITER_PS[:m.start()] + "if (" + m.group(1) + ") {" + body + WRITER_PS[m.end():]

    def _avec_condition(term, cond):
        """Le writer reel : la condition du bloc de `term` est remplacee, son `throw`
        reste."""
        m = _bloc(WRITER_PS, term)
        return WRITER_PS[:m.start(1)] + cond + WRITER_PS[m.end(1):]

    def _terme_en_commentaire(term):
        """Le writer reel : `term` retire de sa condition et laisse dans un commentaire
        au-dessus de son bloc (le mutant D1 de po-2023)."""
        m = _bloc(WRITER_PS, term)
        i = m.start(1) + m.group(1).index(term)
        debut = WRITER_PS.rfind("\n", 0, m.start()) + 1
        return (WRITER_PS[:m.start()] + "# " + term + "\n" + WRITER_PS[debut:i]
                + WRITER_PS[i + len(term):])

    def _noms_du_bloc(term):
        m = _bloc(WRITER_PS, term)
        return [n for t, n, _ in WRITER_ASSERTIONS if t in m.group(1)]

    def refuse_et_nomme(name, fn, motif, nomme):
        msg = refused_message(fn)
        check(name, motif in msg and all(n in msg for n in nomme),
              "message %r (attendu %r et %r)" % (msg[:240], motif, nomme))

    for term, name, fragment in WRITER_ASSERTIONS:
        refuse_et_nomme(
            "C82 %s : le throw retire, la comparaison restant en place : refuse, et le "
            "refus le nomme" % name,
            lambda t=term: check_writer_contract(_avec_corps(t, "")),
            "ne produit AUCUN refus", [name])
        refuse_et_nomme(
            "C83 %s : la comparaison retiree, le terme laisse dans un commentaire : refuse, "
            "et le refus le nomme" % name,
            lambda t=term: check_writer_contract(_terme_en_commentaire(t)),
            "ne COMPARE pas %s" % name, [name])
        refuse_et_nomme(
            "C84 %s : le message du throw laisse sans throw : refuse, et le refus le nomme"
            % name,
            lambda t=term, f=fragment: check_writer_contract(_avec_corps(t, ' "' + f + '" ')),
            "ne produit AUCUN refus", [name])
        refuse_et_nomme(
            "C85 %s : le terme et son throw dans deux blocs differents : refuse, et le refus "
            "le nomme" % name,
            lambda t=term, f=fragment: check_writer_contract(
                _avec_corps(t, " ") + '\nif ($false) { throw "' + f + '" }\n'),
            "ne produit AUCUN refus", [name])

    # C86 : les dix mutants de la contre-revue po-2023 du 07/12 (10:37), tels qu'ils
    # laissaient le self-test vert a 161 / 0 - le jeu de discrimination decide par ai-01
    # (W2-61). B : le `throw` d un bloc, la comparaison restant en place ; D1 : une
    # comparaison retiree, son terme laisse dans un commentaire ; C : une comparaison
    # retiree de sa condition, le `throw` restant en place.
    dix = [
        ("B1", "[string]$jr.u -ne $mark", "throw", "journal : la marque"),
        ("B2", "[string]$r.Owner -ne $mark", "throw", "Owner"),
        ("B3", "-not [bool]$r.IsPublished", "throw", "IsPublished"),
        ("B4", "[string]$g.Json -ne [string]$payload.group_new", "throw", "Json du groupe"),
        ("B5", "$refs -ne ([int]$payload.entities.Count + 1)", "throw",
         "nombre de references"),
        ("B6", "[int]$g.TransModifiedId -ne $txId", "throw", "audit du groupe"),
        ("B7", "[int]$r.TargetTypeId -ne [int]$payload.audit.target_type_id", "throw",
         "audit de l entite"),
        ("D1", "[int]$r.TransModifiedId -ne $txId", "commentaire", "TransModifiedId"),
        ("C1", "($all - $dims) -ne [int]$e.base_count", "comparaison", "comptes de valeurs"),
        ("C2", "$n -ne 1", "comparaison", "lignes touchees"),
    ]
    textes_dix = {}
    for tag, term, famille, libelle in dix:
        nommes = _noms_du_bloc(term)
        if famille == "throw":
            texte, motif = _avec_corps(term, ""), "ne produit AUCUN refus"
        elif famille == "commentaire":
            texte, motif = _terme_en_commentaire(term), "ne COMPARE pas"
            nommes = [n for t, n, _ in WRITER_ASSERTIONS if t == term]
        else:
            texte, motif = _avec_condition(term, "$false"), "ne COMPARE pas"
        textes_dix[tag] = texte
        msg = refused_message(lambda: check_writer_contract(texte))
        check("C86 %s (%s : %s) : refuse, et le refus nomme %s"
              % (tag, famille, libelle,
                 "sa comparaison" if len(nommes) == 1 else
                 "ses %d comparaisons (%s)" % (len(nommes), ", ".join(nommes))),
              motif in msg and all(n in msg for n in nommes), "message %r" % msg[:240])

    # C87 : le temoin. Le contrat NAIF - les onze termes d'origine (PR #2549 : les onze
    # premieres entrees de la liste) cherches dans le texte brut, avec ou sans leur
    # `throw` - est ce qu'etait le contrat avant W2-61 : il ne voit AUCUN des dix
    # mutants. Sans ce temoin, un C86 vert ne dirait pas que c'est le couple qui refuse.
    for tag, term, famille, libelle in dix:
        texte = textes_dix[tag]
        naif = all(t in texte for t, _, _ in WRITER_ASSERTIONS[:11])
        msg = refused_message(lambda: check_writer_contract(texte))
        check("C87 %s (%s : %s) : le contrat naif ne voit pas le mutant, le contrat du "
              "writer le refuse" % (tag, famille, libelle),
              naif and msg != "aucun refus",
              "naif %r (attendu True) | message %r" % (naif, msg[:160]))


    # C88 : la liaison EXACTE (contre-revue 2 de po-2023 du 07/12, 21:06Z). Le contrat
    # d'avant liait par inclusion - le terme quelque part DANS la condition : huit textes
    # du writer qui contiennent encore le terme, sans decider ce que la liste attend,
    # passaient, suite verte. Chacun : refuse, et le refus nomme la comparaison.
    def _condition_du_bloc(term):
        return _bloc(WRITER_PS, term).group(1)

    _v, _n = "[int]$r.Version -ne 1", "$n -ne 1"
    _ta = "[int]$r.TargetTypeId -ne [int]$payload.audit.target_type_id"
    _td = "$dims -ne [int]$e.dim_count"
    _lignes = "le nombre de lignes touchees par l'UPDATE du groupe"
    huit = [
        ("A1", WRITER_PS.replace(_v, "[int]$r.Version -ne 10", 1),
         "un litteral derive (`-ne 1` devenu `-ne 10`)", ["Version = 1 des entites"]),
        ("A2", WRITER_PS.replace("if ($n -ne 1)", "if ($n -ne 10)", 1),
         "un litteral derive (`-ne 1` devenu `-ne 10`)", [_lignes]),
        ("B1", _avec_condition(_v, _condition_du_bloc(_v) + " -and $false"),
         "une conjonction ajoutee : ne refuse jamais", ["Version = 1 des entites", "TransModifiedId des entites"]),
        ("B2", _avec_condition(_v, _condition_du_bloc(_v) + " -or $true"),
         "une disjonction ajoutee : refuse toujours", ["Version = 1 des entites", "TransModifiedId des entites"]),
        ("B3", WRITER_PS.replace("if ($n -ne 1)", "if ($n -ne 1 -and $false)", 1),
         "une conjonction ajoutee", [_lignes]),
        ("B4", _avec_condition(_ta, "-not (" + _condition_du_bloc(_ta) + ")"),
         "la condition inversee", ["TargetTypeId des entites", "Version = 1 des entites"]),
        ("G1", _avec_condition(_v, _condition_du_bloc(_v).replace(" -or ", " -and ", 1)),
         "un `-or` devenu `-and`", ["Version = 1 des entites"]),
        ("G2", _avec_condition(_td, _condition_du_bloc(_td).replace(" -or ", " -xor ", 1)),
         "un `-or` devenu `-xor`", ["(dim_count)"]),
    ]
    for tag, texte, quoi, nommes in huit:
        assert texte != WRITER_PS, tag
        refuse_et_nomme(
            "C88 %s : %s : refuse, et le refus nomme la comparaison" % (tag, quoi),
            lambda texte=texte: check_writer_contract(texte),
            "est ecrite autrement", nommes)
    # C89 : le temoin. Le contrat par inclusion - chaque terme quelque part dans la
    # condition d'un bloc dont le `throw` dit son fragment - accepte les huit. Sans ce
    # temoin, un C88 vert ne dirait pas que c'est la liaison exacte qui refuse.
    for tag, texte, quoi, nommes in huit:
        _b = _RE_REFUSAL.findall(ps_without_comments(texte))
        inclusion = all(any(t in c and f in m for c, m in _b) for t, _, f in WRITER_ASSERTIONS)
        check("C89 %s : le contrat par inclusion ne voit pas le mutant, la liaison exacte "
              "le refuse" % tag,
              inclusion and refused_message(
                  lambda texte=texte: check_writer_contract(texte)) != "aucun refus",
              "inclusion %r (attendu True)" % inclusion)
    check("C90 _morceaux coupe sur ` -or ` de premier niveau seulement : une parenthese "
          "ouverte ne compte pas",
          _morceaux("($a - $b) -ne 1 -or $c -ne (2 + 1)") == ["($a - $b) -ne 1", "$c -ne (2 + 1)"]
          and _morceaux("-not ($a -ne 1 -or $b -ne 2)") == ["-not ($a -ne 1 -or $b -ne 2)"]
          and _morceaux("$a -ne 1") == ["$a -ne 1"],
          repr([_morceaux("($a - $b) -ne 1 -or $c -ne (2 + 1)"),
                _morceaux("-not ($a -ne 1 -or $b -ne 2)")]))
    _termes = {t for t, _, _ in WRITER_ASSERTIONS}
    _lies = [p for p in (_morceaux(c) for c, _ in reels) if any(t in m for t in _termes for m in p)]
    check("C90b le writer reel : chaque bloc qui porte une comparaison de la liste n'en "
          "porte QUE de la liste (%d blocs lies, %d morceaux, %d comparaisons)"
          % (len(_lies), sum(len(p) for p in _lies), len(WRITER_ASSERTIONS)),
          all(m in _termes for p in _lies for m in p)
          and {m for p in _lies for m in p} == _termes, repr(_lies))
    check("C90c un bloc de refus qui ne porte AUCUNE comparaison de la liste n'est pas "
          "lie (limite dite) : il passe",
          refused_message(lambda: check_writer_contract(
              WRITER_PS + '\nif ($autre -gt 3) { throw "hors liste" }\n')) == "aucun refus",
          refused_message(lambda: check_writer_contract(
              WRITER_PS + '\nif ($autre -gt 3) { throw "hors liste" }\n'))[:160])

    BIND = "$mark = [string]$payload.audit.tool_user"
    few = WRITER_PS.replace(BIND, "\x00").replace("$mark", "$unused").replace("\x00", BIND)
    refuses("C52 le writer qui ne porte la marque qu'a sa liaison (journal, Owner et "
            "relectures sans elle) : refuse",
            lambda: check_writer_contract(few), "n'est pas portee")
    refuses("C53 le writer qui remplace la marque par un texte fixe : refuse",
            lambda: check_writer_contract(WRITER_PS.replace(
                BIND, '$mark = "some-account"')), "liee au plan")
    refuses("C54 le writer qui lit IDENT_CURRENT : refuse",
            lambda: check_writer_contract(WRITER_PS + "\n# IDENT_CURRENT\n"),
            "lit IDENT_CURRENT")

    # C55 : aucun comparateur ne lit IDENT_CURRENT. La regle ne tient pas au texte du
    # writer seul : c'est la preuve du ROLLBACK qui compte des LIGNES.
    import inspect
    _mod = sys.modules[__name__]
    _readers = ("read_journal", "read_counts", "read_leftovers", "read_audit",
                "compare_states", "compare_journal", "rehearse_verdict", "apply_verdict",
                "parse_ids")
    _src = "".join(inspect.getsource(getattr(_mod, n)) for n in _readers)
    check("C55 aucun comparateur ne lit IDENT_CURRENT (une identite consommee n'est pas "
          "une mesure d'etat)", "IDENT_CURRENT" not in _src)

    # C56-C58 : les trois gardes nouvelles de l'inverse, eprouvees par le texte GENERE
    # joue sur le banc (pas par un compte de THROW).
    def _journal_signed(d0):
        tx = d0.execute("SELECT TransCreatedId FROM TsDynDataEntity WHERE EntityGuid = ?",
                        (guids[0],)).fetchone()[0]
        d0.execute("UPDATE TsDynDataTransaction SET [User] = 'some-account' "
                   "WHERE TransactionId = ?", (tx,))
        return True

    guard_case("56", "56b", "la ligne de journal du lot signee d'autre chose que la marque",
               _journal_signed,
               "la ligne de journal du lot est absente ou ne porte plus la marque d outil")

    def _other_reference(d0):
        tx = d0.execute("SELECT TransCreatedId FROM TsDynDataEntity WHERE EntityGuid = ?",
                        (guids[0],)).fetchone()[0]
        d0.execute("INSERT INTO TsDynDataEntity (EntityGuid, ContentTypeId, AppId, "
                   "TargetTypeId, TransCreatedId, TransModifiedId, IsPublished, Version) "
                   "VALUES ('00000000-0000-0000-0000-0000000000AB', 352, 99, 1, ?, 7, 1, 1)",
                   (tx,))
        return True

    guard_case("57", "57b", "une AUTRE entite reference la ligne de journal du lot",
               _other_reference, "une autre entite reference la ligne de journal du lot")
    guard_case("58", "58b", "l'audit du groupe deplace apres la pose",
               lambda d0: d0.execute("UPDATE TsDynDataEntity SET Version = Version + 1 "
                                     "WHERE EntityId = 10071"),
               "l audit du groupe ne vaut plus ce que la pose y a ecrit")

    # C59-C63 : le comparateur du journal. Une ligne apparue avec la marque est un ROLLBACK
    # qui n'a pas eu lieu ; sans la marque, c'est un autre ecrivain. Les deux sont nommes.
    def _jrow(i, tool, digest="d%d" % 0):
        return {"id": i, "tool": tool, "digest": digest}

    J0 = [_jrow(1, 0), _jrow(2, 1)]
    v, l = compare_journal(J0, [_jrow(1, 0), _jrow(2, 1)])
    check("C59 journal identique ligne a ligne : conforme", v is True, " ".join(l)[:160])
    v, l = compare_journal(J0, J0 + [_jrow(3, 1)])
    check("C60 ligne apparue portant la marque : ecart, et le ROLLBACK est nomme",
          v is False and any("NON ANNULEE" in x for x in l), " ".join(l)[:160])
    v, l = compare_journal(J0, J0 + [_jrow(3, 0)])
    check("C61 ligne apparue sans la marque : ecart, attribue a un AUTRE ecrivain",
          v is False and any("sans la marque" in x for x in l), " ".join(l)[:160])
    v, l = compare_journal(J0, [_jrow(1, 0)])
    check("C62 ligne disparue : ecart, et la ligne est nommee",
          v is False and any("disparue" in x for x in l), " ".join(l)[:160])
    v, l = compare_journal(J0, [dict(J0[0], digest="autre"), J0[1]])
    check("C63 une ligne modifiee (empreinte) : ecart",
          v is False and any("modifiee" in x for x in l), " ".join(l)[:160])
    check("C64 aucune valeur de User n'est imprimee : la sortie ne porte que des "
          "identifiants et des empreintes",
          "some-account" not in " ".join(compare_journal(J0, J0 + [_jrow(3, 0)])[1]))

    # C65-C68 : le verdict de repetition. Le trou de numerotation est ATTENDU, et la sortie
    # doit le dire - sans quoi on lirait une identite consommee comme une fuite.
    _C0 = {"journal": 10, "entities": 100, "values": 900, "dimensions": 300}
    _L0 = {"journal": 0, "entities": 0, "values": 0, "dimensions": 0, "cartes": 0}
    v, l = rehearse_verdict(J0, J0, _C0, dict(_C0), dict(_L0))
    check("C65 repetition conforme : verdict vrai, et le trou de numerotation est dit",
          v is True and any("ATTENDU" in x and "IDENT_CURRENT" in x for x in l),
          " ".join(l)[:200])
    v, l = rehearse_verdict(J0, J0, _C0, dict(_C0, entities=101), dict(_L0))
    check("C66 un compte de table different : verdict faux", v is False, " ".join(l)[:160])
    v, l = rehearse_verdict(J0, J0, _C0, dict(_C0), dict(_L0, values=1))
    check("C67 une ligne restee sur les identites consommees : verdict faux", v is False,
          " ".join(l)[:160])
    v, l = rehearse_verdict(J0, J0 + [_jrow(9, 1)], _C0, _C0, dict(_L0))
    check("C68 une ligne de journal non annulee : verdict faux", v is False,
          " ".join(l)[:160])

    # C69-C70 : la ligne IDS du writer, sans laquelle il n'y a pas de preuve du ROLLBACK.
    ids_ok = parse_ids("bruit\nIDS: tx=42;entities=5001,5002,5003;values=9001-9102/102\nfin",
                       guids)
    check("C69 la ligne IDS est lue (transaction, entites, plage des valeurs)",
          (ids_ok["tx"], ids_ok["entities"], ids_ok["vmin"], ids_ok["vmax"],
           ids_ok["vcount"]) == (42, [5001, 5002, 5003], 9001, 9102, 102), repr(ids_ok))
    refuses("C70 pas de ligne IDS : refuse, et le refus dit que la preuve est impossible",
            lambda: parse_ids("REPETITION OK\n", guids),
            "n'a pas rendu les identites consommees")

    # C31-C33 : la forme du transport REEL (458-eav-content-export.py, l.269 : `[string]`
    # sur chaque colonne). Une colonne `bit` y arrive 'True'/'False'. Mesure du 07/12 sur
    # la base servie : `int('False')` levait ValueError et le --plan ne pouvait pas lire
    # le schema. Ces controles portent la forme du transport, pas celle du banc SQLite
    # (colonnes entiers) - sans eux, un retour a `int()` resterait vert partout.
    schema_transport = _schema_rows()
    msg31 = refused_message(lambda: check_schema(schema_transport))
    check("C31 schema en forme transport (bit en texte 'False'/'True') : lu sans accident",
          msg31 == "aucun refus", msg31[:160])
    schema_notnull = [dict(r) for r in schema_transport]
    schema_notnull.append({"tbl": "TsDynDataEntity", "col": "UneColonne",
                           "nullable": "False", "has_default": "0", "is_identity": "False"})
    refuses("C32 une colonne NOT NULL sans defaut, en forme transport, reste refusee "
            "et NOMMEE", lambda: check_schema(schema_notnull),
            "TsDynDataEntity.UneColonne")
    dims_transport = [{"dimension_id": str(d), "culture": lang,
                       "active": "False" if lang == "ru" else "True"}
                      for lang, d in DIMS.items()]
    refuses("C33 dimension inactive en forme transport ('False') : refus qui nomme "
            "la langue", lambda: check_dimensions(dims_transport),
            "dimension inactive pour ru")
    seen33 = check_dimensions([dict(r, active="True") for r in dims_transport])
    check("C34 toutes les dimensions en forme transport ('True') : lues, actives",
          seen33 == {d: (lang, 1) for lang, d in DIMS.items()}, str(seen33))
    # C71-C74 : defaut 4, mesure du 07/12/2026 par le premier `--plan` reel. La requete
    # des dimensions demandait `CultureCode`, colonne du dessin 2021 qui n'existe pas
    # dans le schema servi (2sxc 22, 7 colonnes mesurees : DimensionId, Parent, Name,
    # SystemKey, ExternalKey, Active, ZoneId). La culture est dans `ExternalKey` (P23-86).
    # Les deux formes sont epinglees : la requete ET le schema du banc - sans quoi la
    # cible synthetique validerait une requete que la base servie rejette.
    check("C71 DIM_SQL lit la culture dans ExternalKey, aucune colonne du dessin 2021",
          "ExternalKey AS culture" in DIM_SQL and "CultureCode" not in DIM_SQL,
          " ".join(DIM_SQL.split())[:160])
    check("C72 le schema du banc porte ExternalKey pour la dimension, pas CultureCode",
          "ExternalKey TEXT" in FIXTURE_SQL and "CultureCode" not in FIXTURE_SQL, "")
    # C79 : un alias de colonne en mot reserve T-SQL. Le `--rehearse` du 07/12 est mort
    # sur `AS [values]` ; la liste est courte et VOLONTAIREMENT limitee a ce qui a mordu.
    _sql_named = [("COUNTS_SQL", COUNTS_SQL), ("LEFTOVER_SQL", LEFTOVER_SQL),
                  ("AUDIT_SQL", AUDIT_SQL), ("GROUP_SQL", GROUP_SQL),
                  ("ATTR_SQL", ATTR_SQL), ("EXISTS_SQL", EXISTS_SQL),
                  ("DIM_SQL", DIM_SQL), ("SCHEMA_SQL", SCHEMA_SQL),
                  ("TARGET_TYPE_SQL", TARGET_TYPE_SQL), ("WRITER_PS", WRITER_PS)]
    try:
        check_sql_aliases(_sql_named)
        ok79 = "aucun alias reserve"
    except SystemExit as exc:
        ok79 = str(exc)
    check("C79 aucun alias de colonne en mot reserve T-SQL (les alias entre crochets "
          "sont admis)", ok79 == "aucun alias reserve", ok79[:160])
    refuses("C79b l'instrument voit un alias reserve quand il y en a un",
            # L'alias est CONSTRUIT : ecrit nu dans une fiche, il serait corrige par
            # un remplacement global (c'est arrive) et la sonde ne prouverait plus rien.
            lambda: check_sql_aliases([("sonde", "(SELECT 1) AS " + "values")]),
            "sonde:values")
    refuses("C73 dimension sans ExternalKey : refus qui nomme ExternalKey",
            lambda: check_dimensions([{"dimension_id": d, "culture": "" if lang == "ru"
                                       else lang + "-XX", "active": "True"}
                                      for lang, d in DIMS.items()]),
            "ExternalKey vide")
    refuses("C74 schema sans TsDynDataDimension.ExternalKey : refus qui nomme la colonne",
            lambda: check_schema([r for r in _schema_rows()
                                  if not (r["tbl"] == "TsDynDataDimension"
                                          and r["col"] == "ExternalKey")]),
            "TsDynDataDimension : ExternalKey")

    # C18-C19 : F3. La lecture d'APRES une repetition dont le ROLLBACK a echoue. Le stub
    # remplace la couche d'export et rend, dans l'ordre des appels de `read_live`, le
    # schema, le groupe, les attributs, les dimensions, puis les cartes PRESENTES - donc
    # l'etat exact que le verdict doit pouvoir nommer.
    def stub_live():
        q = []
        q.append(_schema_rows())
        q.append([{"app": APP, "ct_name": "Default (built in)", "json": live_json,
                   "version": FIXTURE_GROUP["version"],
                   "created_id": FIXTURE_GROUP["created_id"],
                   "modified_id": FIXTURE_GROUP["modified_id"]}])
        q.append([{"static_name": f, "attribute_id": 100 + k, "type": FIELD_TYPES[f]}
                  for k, f in enumerate(FIELDS)])
        q.append([{"dimension_id": d, "culture": lang, "active": 1}
                  for lang, d in DIMS.items()])
        q.append([{"target_type_id": 1, "name": "Default", "n": len(FIXTURE_EXISTING)}])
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

    # ===================================================================== W2-63 : reorder
    # C91 : permutation pure acceptee, Content et Presentation deplaces EN PARALLELE.
    _cur91 = list(FIXTURE_EXISTING)
    _new91 = [_cur91[1], _cur91[0]] + _cur91[2:]
    _txt91 = fixture_group_json()
    _out91 = reorder_group_json(_txt91, _cur91, _new91)
    _d91 = json.loads(_out91)
    _got91 = _d91["Entity"]["Attributes"]["Entity"]["Content"]["*"]
    _pres91 = _d91["Entity"]["Attributes"]["Entity"]["Presentation"]["*"]
    check("C91 reorder : permutation de 2 cartes, Content reordonne",
          [g.upper() for g in _got91] == [g.upper() for g in _new91], repr(_got91[:2]))
    check("C92 reorder : Presentation suit SON guid (parallele)",
          _pres91[0] == FIXTURE_PRESENTATION[1] and _pres91[1] == FIXTURE_PRESENTATION[0]
          and _pres91[2:] == FIXTURE_PRESENTATION[2:], repr(_pres91[:2]))
    # C93 : le reste du Json est intact.
    _stripped_a, _ = _strip_at(_strip_at(json.loads(_txt91),
                                         ["Entity", "Attributes", "Entity", "Content", "*"])[0],
                               ["Entity", "Attributes", "Entity", "Presentation", "*"])
    _stripped_b, _ = _strip_at(_strip_at(_d91,
                                         ["Entity", "Attributes", "Entity", "Content", "*"])[0],
                               ["Entity", "Attributes", "Entity", "Presentation", "*"])
    check("C93 reorder : le reste du Json est identique apres parsing", _stripped_a == _stripped_b, "")
    # C94 : un ajout est refuse -- par la garde de LONGUEUR (7 pour 6). Le motif nomme
    # cette garde-la : une phrase commune aux deux gardes ne dirait pas laquelle a parle.
    refuses("C94 reorder refuse un AJOUT (GUID absent de l'ordre courant)",
            lambda: reorder_group_json(_txt91, _cur91,
                                       _cur91 + ["00000000-0000-0000-0000-000000000099"]),
            "le nouvel ordre porte 7 GUID pour 6 existants")
    # C95 : un retrait est refuse, par la meme garde de longueur.
    refuses("C95 reorder refuse un RETRAIT (moins de GUID que le courant)",
            lambda: reorder_group_json(_txt91, _cur91, _cur91[1:]),
            "le nouvel ordre porte %d GUID pour %d existants" % (len(_cur91) - 1, len(_cur91)))
    # C95b : une SUBSTITUTION (meme longueur, meme nombre de GUID, un GUID remplace) n'est
    # vue NI par la garde de longueur NI par celle des doublons : seule la garde d'ENSEMBLE
    # la refuse. Sans ce temoin, retirer la garde d'ensemble laissait l'auto-test vert et
    # la substitution tombait en KeyError sur `index[g.upper()]` -- avant toute ecriture.
    _sub95 = list(_cur91)
    _sub95[-1] = "00000000-0000-0000-0000-000000000099"
    refuses("C95b reorder refuse une SUBSTITUTION (meme longueur, GUID remplace)",
            lambda: reorder_group_json(_txt91, _cur91, _sub95),
            "l'ensemble des GUID differe de l'ensemble present")
    # C96 : un doublon est refuse.
    refuses("C96 reorder refuse un DOUBLON dans le nouvel ordre",
            lambda: reorder_group_json(_txt91, _cur91,
                                       [_cur91[0]] + _cur91[:-1]),
            "doublon dans le nouvel ordre")
    # C97 : l'identite (meme ordre) est refusee (rien a ecrire).
    refuses("C97 reorder refuse l'IDENTITE (meme ordre = rien a ecrire)",
            lambda: reorder_group_json(_txt91, _cur91, list(_cur91)),
            "identique a l'ordre courant")
    # C98 : Presentation non parallele -> refus nomme.
    _txt98 = fixture_group_json()
    _d98 = json.loads(_txt98)
    _d98["Entity"]["Attributes"]["Entity"]["Presentation"]["*"] = FIXTURE_PRESENTATION[:3]
    refuses("C98 reorder refuse une Presentation NON parallele (longueur differente)",
            lambda: reorder_group_json(json.dumps(_d98), _cur91, _new91),
            "ne sont plus paralleles")
    # C99 : reorder idempotent a l'application -- rejouer le nouvel ordre sur le nouvel
    # etat doit etre refuse par C97 (identite), pas produire un second UPDATE.
    _out99 = reorder_group_json(_txt91, _cur91, _new91)
    refuses("C99 reorder rejoue sur le nouvel etat = refus d'identite",
            lambda: reorder_group_json(_out99, _new91, _new91),
            "identique a l'ordre courant")
    # C100 : l'inverse du reorder sur le banc SQLite -- la permutation PUIS son retour.
    _db100 = build_fixture()
    _live100 = bench_live(fixture_group_json())
    _gn100 = reorder_group_json(_live100["json"], _cur91, _new91)
    _pl100 = build_payload({}, [], _live100, _gn100)
    _before100 = snapshot(_db100)
    _ids100 = play_sqlite(_db100, {}, [], _pl100)
    _st100 = snapshot(_db100)
    _order100 = [r for r in _st100["entities"] if r[0] == GROUP_ENTITY][0]
    check("C100 reorder sur le banc : le groupe porte le nouvel ordre",
          _new91[0].upper() in _order100[10].upper()
          and _order100[10].index(_new91[0]) < _order100[10].index(_new91[1]), "")
    check("C101 reorder : Version du groupe +1, TransModifiedId = nouvelle transaction",
          _order100[11] == FIXTURE_GROUP["version"] + 1
          and _order100[6] != FIXTURE_GROUP["modified_id"],
          "Version=%s modified=%s" % (_order100[11], _order100[6]))
    # C102-C107 : l'inverse GENERE. Le banc ne rejoue PAS le T-SQL : ces cas verifient la
    # FORME du script produit (tx lu depuis le groupe, pas de NOT IN vide, gardes presentes,
    # DELETE du journal en dernier, aucun DELETE d'entite). Le RETOUR d'etat, lui, se
    # verifie par C108 (permutation inverse rejouee sur le banc).
    _inv100 = inverse_sql([], _pl100, "20990101T000000Z")
    _b102 = snapshot(_db100)
    check("C102 inverse reorder : FORME -- @tx lu depuis TransModifiedId du groupe (pas MIN(TransCreatedId))",
          "SELECT e.TransModifiedId FROM TsDynDataEntity e" in _inv100
          and "MIN(e.TransCreatedId)" not in _inv100, "")
    check("C103 inverse reorder : pas de 'NOT IN ()' (SQL invalide sans entites)",
          "NOT IN ()" not in _inv100, "")
    check("C104 inverse reorder : garde 50001 (Json du groupe) presente",
          "50001" in _inv100, "")
    check("C105 inverse reorder : garde 50004 (journal) presente",
          "50004" in _inv100, "")
    check("C106 inverse reorder : DELETE du journal en DERNIER (apres l'UPDATE du groupe)",
          _inv100.rindex("DELETE FROM TsDynDataTransaction")
          > _inv100.index("UPDATE TsDynDataEntity SET Json"), "")
    check("C107 inverse reorder : aucun DELETE d'entite (reorder ne cree rien)",
          "DELETE FROM TsDynDataEntity" not in _inv100, "")
    # C108 : l'inverse du reorder restaure l'ordre d'avant -- rejoue SUR LE BANC en
    # reappliquant reorder_group_json dans l'autre sens (le T-SQL n'est pas execute ici).
    _gn108 = reorder_group_json(_st100["entities"] and
                                [r for r in _st100["entities"] if r[0] == GROUP_ENTITY][0][10],
                                _new91, _cur91)
    check("C108 l'inverse du reorder rend l'ordre d'avant (permutation inverse)",
          json.loads(_gn108)["Entity"]["Attributes"]["Entity"]["Content"]["*"]
          == FIXTURE_EXISTING, "")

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
    ap.add_argument("--reorder", action="store_true",
                    help="W2-63 : permutation PURE de l'ordre du groupe (aucun INSERT d'entite, "
                         "aucun DELETE ; une seule transaction, un UPDATE du Json)")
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
    exp = _export_module()
    cs = exp.read_connection_string(pathlib.Path(args.config))

    if args.reorder:
        # W2-63 : permutation pure de l'ordre du groupe 10071. Aucune entite a creer :
        # --cards/--order/--after ne s'appliquent pas. Le nouvel ordre est celui decide
        # par ai-01 : 6A24AE92, 8BF57CB5, AA9754AF, 494AB453, puis le reste inchange.
        # --order (liste COMPLETE des 9 GUID) permet de surcharger ; a defaut, on derive.
        check_writer_contract(WRITER_PS)
        live = read_live(cs, [], args.group_key, preconditions=False)
        current = live["current_guids"]
        if args.order:
            new_list = [g.strip() for g in args.order.split(",") if g.strip()]
        else:
            wanted = ["6A24AE92-8177-44EF-841B-6A7C41937597",
                      "8BF57CB5-4AC3-4E21-902C-32700B3C66BC",
                      "AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F",
                      "494AB453-EC8B-4372-A6F7-A4A13A142153"]
            head = []
            for g in wanted:
                match = [c for c in current if c.upper() == g]
                if not match:
                    print("REFUS : la carte %s n'est pas dans l'ordre courant" % g)
                    return 1
                head.append(match[0])
            rest = [c for c in current if c not in head]
            new_list = head + rest
        try:
            group_new = reorder_group_json(live["json"], current, new_list)
        except SystemExit as exc:
            print("REFUS : %s" % exc)
            return 1
        # W2-64 : la pose re-serialise le Json. Dire si l'etat LU est deja sous forme
        # compacte, avec les deux longueurs : si oui, seul l'ordre de la liste change dans
        # le document ; sinon la pose reecrit aussi la mise en forme de tout le groupe.
        _compact = json.dumps(json.loads(live["json"]), ensure_ascii=False,
                              separators=(",", ":"))
        print("Json lu : %d caracteres ; re-serialisation compacte : %d caracteres ; "
              "deja compact : %s" % (len(live["json"]), len(_compact),
                                     "oui" if _compact == live["json"] else "non"))
        print("PLAN (reorder) : 0 entite a creer, 0 valeur a ecrire, 1 ordre du groupe, "
              "1 ligne de journal")
        print("  ordre courant (%d) :" % len(current))
        for g in current:
            print("    %s" % g)
        print("  nouvel ordre (%d) :" % len(new_list))
        for g in new_list:
            print("    %s" % g)
        ga = live["group_audit"]
        print("  groupe %d : TransModifiedId %s -> id de la ligne, Version %s -> %s"
              % (GROUP_ENTITY, ga["modified_id"], ga["version"], ga["version"] + 1))
        journal_before = read_journal(cs)
        print("  journal avant : %d ligne(s), dont %d portant la marque d'outil"
              % (len(journal_before), sum(r["tool"] for r in journal_before)))
        if mode == "plan":
            print("VERDICT: plan coherent, pret pour --rehearse")
            return 0
        payload = build_payload({}, [], live, group_new)
        bd = pathlib.Path(args.backup_dir)
        import datetime
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        if mode == "apply":
            bd.mkdir(parents=True, exist_ok=True)
            (bd / ("p2372-plan-%s.json" % stamp)).write_text(
                json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
            (bd / ("p2372-inverse-%s.sql" % stamp)).write_text(
                inverse_sql([], payload, stamp), encoding="utf-8")
            print("sauvegarde : plan + inverse dans %s" % bd)
        counts_before = read_counts(cs)
        rc, out = run_writer(cs, mode, payload)
        if rc != 0:
            return rc
        try:
            ids = parse_ids(out, [])
            after = read_live(cs, [], args.group_key, preconditions=False)
            journal_after = read_journal(cs)
            counts_after = read_counts(cs)
            leftovers = read_leftovers(cs, ids)
        except SystemExit as exc:
            print("VERDICT: ECHEC - la relecture d'apres a refuse : %s" % exc)
            return 1
        if mode == "rehearse":
            verdict, lines = compare_states(live, after)
            verdict2, lines2 = rehearse_verdict(journal_before, journal_after, counts_before,
                                                counts_after, leftovers)
            for line in lines + lines2:
                print(line)
            if not (verdict and verdict2):
                print("VERDICT: ECHEC - la repetition n'a pas rendu l'etat d'avant")
                return 1
            print("VERDICT: repetition conforme, etat rendu a l'etat d'avant")
            return 0
        audit = read_audit(cs, [], payload)
        verdict, lines = apply_verdict(live, after, payload, ids, audit, journal_after)
        for line in lines:
            print(line)
        (bd / ("p2372-applied-%s.json" % stamp)).write_text(
            json.dumps({"ids": ids, "audit": audit}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        if not verdict:
            print("VERDICT: ECHEC - le COMMIT a eu lieu, et l'etat relu differe du plan : "
                  "ne PAS rejouer ; lire, puis jouer l'inverse garde dans le dossier de "
                  "sauvegarde")
            return 1
        print("VERDICT: pose conforme au plan, relue hors transaction")
        return 0

    # Mode creation (comportement historique, inchange).
    cards = cards_from_registry(load_registry(args.registry), guids)
    order = [g.upper() for g in args.order.split(",") if g.strip()] or list(cards)
    unknown = [g for g in order if g not in cards]
    if unknown:
        print("REFUS : --order nomme une carte hors --cards : %s" % ", ".join(unknown))
        return 1

    # Le texte du writer est sous contrat avant tout acces a la base.
    try:
        check_writer_contract(WRITER_PS)
    except SystemExit as exc:
        print("REFUS : %s" % exc)
        return 1

    live = read_live(cs, guids, args.group_key)
    current = live["current_guids"]
    ops, new_list = build_ops(cards, order, args.after.upper(), current)
    group_new = rewrite_group_json(live["json"], current, new_list)

    print(format_plan(ops, cards, current, new_list, live["dimensions"], live))
    journal_before = read_journal(cs)
    print("  journal avant : %d ligne(s), dont %d portant la marque d'outil"
          % (len(journal_before), sum(r["tool"] for r in journal_before)))
    if mode == "plan":
        print("VERDICT: plan coherent, pret pour --rehearse")
        return 0

    payload = build_payload(cards, ops, live, group_new)
    bd = pathlib.Path(args.backup_dir)
    if mode == "apply":
        import datetime
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        bd.mkdir(parents=True, exist_ok=True)
        (bd / ("p2372-plan-%s.json" % stamp)).write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        (bd / ("p2372-inverse-%s.sql" % stamp)).write_text(
            inverse_sql(ops, payload, stamp), encoding="utf-8")
        print("sauvegarde : plan + inverse dans %s" % bd)
    counts_before = read_counts(cs)
    rc, out = run_writer(cs, mode, payload)
    if rc != 0:
        return rc
    # Preuve, lue par le meme instrument : l'etat APRES contre l'etat d'avant. Les
    # pre-conditions sont relachees : si le ROLLBACK a echoue, les cartes sont presentes,
    # et c'est precisement l'etat que le verdict doit pouvoir nommer (F3, #2530).
    try:
        ids = parse_ids(out, guids)
        after = read_live(cs, guids, args.group_key, preconditions=False)
        journal_after = read_journal(cs)
        counts_after = read_counts(cs)
        leftovers = read_leftovers(cs, ids)
    except SystemExit as exc:
        print("VERDICT: ECHEC - la relecture d'apres a refuse : %s" % exc)
        return 1
    if mode == "rehearse":
        verdict, lines = compare_states(live, after)
        verdict2, lines2 = rehearse_verdict(journal_before, journal_after, counts_before,
                                            counts_after, leftovers)
        for line in lines + lines2:
            print(line)
        if not (verdict and verdict2):
            print("VERDICT: ECHEC - la repetition n'a pas rendu l'etat d'avant")
            return 1
        print("VERDICT: repetition conforme, etat rendu a l'etat d'avant, lignes comparees")
        return 0
    audit = read_audit(cs, guids, payload)
    verdict, lines = apply_verdict(live, after, payload, ids, audit, journal_after)
    for line in lines:
        print(line)
    (bd / ("p2372-applied-%s.json" % stamp)).write_text(
        json.dumps({"ids": ids, "audit": audit}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    if not verdict:
        print("VERDICT: ECHEC - le COMMIT a eu lieu, et l'etat relu differe du plan : "
              "ne PAS rejouer ; lire, puis jouer l'inverse garde dans le dossier de sauvegarde")
        return 1
    print("VERDICT: pose conforme au plan, relue hors transaction")
    print("identites consommees : transaction %s ; entites %s ; valeurs %s a %s (%s)"
          % (ids["tx"], ", ".join(str(x) for x in ids["entities"]), ids["vmin"],
             ids["vmax"], ids["vcount"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
