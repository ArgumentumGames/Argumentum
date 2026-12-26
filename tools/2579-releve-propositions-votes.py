#!/usr/bin/env python3
"""Releve en lecture seule des propositions et des votes de l'app 60 (#2579, #2457).

Le releve ne transforme rien : il lit la base de l'app 60 (2sxc / DNN) et rend la
matiere que tools/2457-p24-78-proposition-pr.py (P24-78) lit.

  sql      imprime des SELECT seuls, deroules depuis les colonnes vues et les types
           poses : columns -> types/attributes -> values/relationships. Refuse
           (sortie 2) si une colonne requise ou un champ exige du type pose manque,
           et NOMME ce qui manque.

  export   relit les rowset JSONL enregistres par un operateur autorise (types,
           attributes, values, relationships) et ecrit propositions.jsonl, une ligne
           par proposition, au format d'entree de P24-78. Sans --out, le fichier va
           DANS le dossier des rowsets (--dir) ; un --out relatif se lit depuis le
           repertoire courant.

Regles (issue #2579 ; plan docs/dnn/2457-p24-114-plan-increment-2026-12-10.md §5.3) :
  - seules les propositions d'etat `open` ou `threshold-reached` sont exportees ;
  - `votes` se calcule a partir des lignes de vote, JAMAIS d'un compteur stocke ;
    un votant ne compte qu'une fois par proposition ;
  - le fichier qui voyage ne porte aucune identite de votant : des comptes, pas des
    listes. Les JSONL bruts restent sur le siege de lecture ;
  - une base sans proposition rend « 0 proposition » ET le nombre d'entites des
    deux types ;
  - conversion du vote (decision owner D1, Q-vote-2457) : +1 = pour, -1 = contre ;
    `votes` = nombre de votants « pour » distincts ;
  - tout ecart entre ce que types.jsonl annonce et ce que values.jsonl / relationships.jsonl
    montrent est NOMME en tete du rapport (lignes `ECART`, puis un bilan) : un releve partiel
    n'arrete pas l'export, mais il ne passe plus en silence (revue du 20/12 sur #2649) ;
  - un bulletin sans valeur de vote est un ecart nomme, comme un bulletin sans votant
    (P24-144) ;
  - une entree mal formee est un REFUS nomme (sortie 2), jamais une trace Python : un fichier
    qui n'est pas de l'UTF-8 (l'UTF-16 de PowerShell 5.1 compris), un octet hors UTF-8, une
    ligne qui n'est pas un objet JSON. Le message ne recopie jamais le contenu d'une ligne.
"""
import argparse
import collections
import decimal
import importlib.util
import io
import json
import pathlib
import re
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata

ICI = pathlib.Path(__file__).resolve().parent
LECTEUR_P2369 = "2457-p23-69-app60-schema.py"

APP_ID = 60
TYPE_PROPOSITION = "ChangeProposal"
TYPE_VOTE = "Vote"
TYPES_RELEVES = (TYPE_PROPOSITION, TYPE_VOTE)

# Contrat d'entree de P24-78 (plan P24-114 §5.1) : six champs obligatoires, plus
# `votes`, `state` et `author`.
CORRESPONDANCE = (
    ("Dataset", "dataset"),
    ("Pk", "pk"),
    ("Column", "column"),
    ("CurrentValue", "current_value"),
    ("ProposedValue", "proposed_value"),
    ("Reason", "reason"),
)
CHAMP_ETAT = "State"
ETATS_EXPORTES = ("open", "threshold-reached")
CHAMP_AUTEUR = "Author"

# Decision owner D1 (Q-vote-2457, plan P24-114 §7) : echelle +1 / -1, `votes` = nombre
# de votes « pour ». Une autre reponse coute ce couple de constantes et son temoin.
VOTE_POUR = 1
VOTE_CONTRE = -1

# Grammaire EXACTE d'un vote (revue du 20/12 sur #2649, P3-1) -- pas celle de float(). Un nombre
# JSON egal a +1 ou -1, lu en decimal exact ; ou une chaine ASCII, espaces de bord ignores, de la
# forme [+-]?1 ou [+-]?1.0...0. Tout le reste est compte « hors echelle » : « 01 », « 1e0 », un
# chiffre d'un autre alphabet, « 0.99999999999999999 ».
FORME_VOTE = re.compile(r"^[+-]?1(?:\.0+)?$")
ESPACES_BORD = " \t\r\n\f\v"
# Le bilan des ecarts dit ce qu'un lecteur doit en faire.
ECART_AVIS = "un releve complet et coherent n en montre aucun"

RELATION_PROPOSAL = "Proposal"
CHAMP_VOTANT = "Voter"
CHAMP_VALEUR_VOTE = "Value"

# Champs exiges sur chaque type pose, avec le type d'attribut attendu (pose #2580).
CHAMPS_EXIGES = {
    TYPE_PROPOSITION: (("Dataset", "String"), ("Pk", "String"), ("Column", "String"),
                       ("CurrentValue", "String"), ("ProposedValue", "String"),
                       ("Reason", "String"), ("State", "String")),
    TYPE_VOTE: (("Proposal", "Entity"), ("Voter", "String"), ("Value", "Number")),
}

EAV_TABLES = ("TsDynDataContentType", "TsDynDataAttribute", "TsDynDataEntity",
              "TsDynDataValue", "TsDynDataValueDimension", "TsDynDataRelationship")

# Colonnes que chaque requete lit (la porte de P23-69). Ajouter une colonne ici la rend
# exigee AVANT emission : un schema qui ne la porte pas est refuse, pas devine.
REQUIRED = {
    "types": {
        "TsDynDataContentType": ("ContentTypeId", "Name", "StaticName", "AppId", "TransDeletedId"),
        "TsDynDataEntity": ("ContentTypeId", "AppId", "TransDeletedId"),
    },
    "attributes": {
        "TsDynDataContentType": ("ContentTypeId", "Name", "StaticName", "AppId", "TransDeletedId"),
        "TsDynDataAttribute": ("AttributeId", "ContentTypeId", "StaticName", "Type",
                               "SortOrder", "IsTitle", "TransDeletedId"),
    },
    "values": {
        "TsDynDataContentType": ("ContentTypeId", "StaticName", "AppId", "TransDeletedId"),
        "TsDynDataEntity": ("EntityId", "EntityGuid", "ContentTypeId", "AppId", "TransDeletedId"),
        "TsDynDataAttribute": ("AttributeId", "StaticName", "ContentTypeId", "TransDeletedId"),
        "TsDynDataValue": ("ValueId", "EntityId", "AttributeId", "Value"),
        "TsDynDataValueDimension": ("ValueId",),
    },
    "relationships": {
        "TsDynDataContentType": ("ContentTypeId", "StaticName", "AppId", "TransDeletedId"),
        "TsDynDataAttribute": ("AttributeId", "StaticName", "ContentTypeId", "TransDeletedId"),
        "TsDynDataRelationship": ("AttributeId", "ParentEntityId", "ChildEntityId"),
    },
}

DIALECTES = ("tsql", "sqlite")
EXPR_GUID = {"tsql": "CONVERT(nvarchar(64), e.EntityGuid)", "sqlite": "e.EntityGuid"}
QUERIES = ("types", "attributes", "values", "relationships")
ENTREES_EXPORT = ("types", "attributes", "values", "relationships")
NOM_SORTIE = "propositions.jsonl"

# Un rowset se lit en UTF-8, avec ou sans BOM. Tout autre encodage est un refus nomme (P24-144) :
# `Out-File` et `>` sous PowerShell 5.1 ecrivent de l'UTF-16, et il sortait en trace Python.
BOM_UTF8 = b"\xef\xbb\xbf"
BOMS_MULTIOCTETS = (
    (b"\xff\xfe\x00\x00", "UTF-32 LE"),
    (b"\x00\x00\xfe\xff", "UTF-32 BE"),
    (b"\xff\xfe", "UTF-16 LE"),
    (b"\xfe\xff", "UTF-16 BE"),
)
ATTENDU_UTF8 = "-- attendu : UTF-8, avec ou sans BOM"


class Refusal(Exception):
    """Refus nomme : sortie 2 de main(), rien n'est ecrit."""


# --------------------------------------------------------- garde « SELECT nu » P23-69
_LECTEUR = None


def lecteur():
    """La garde de P23-69, chargee depuis son fichier : une seule source."""
    global _LECTEUR
    if _LECTEUR is None:
        chemin = ICI / LECTEUR_P2369
        spec = importlib.util.spec_from_file_location("lecteur_p2369", str(chemin))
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
        "SELECT ct.ContentTypeId AS type_id, ct.StaticName AS type_static_name, ct.Name AS type_name,\n"
        "       a.AttributeId AS attribute_id, a.StaticName AS attribute_name, a.Type AS attribute_type,\n"
        "       a.SortOrder AS sort_order, a.IsTitle AS is_title, a.TransDeletedId AS deleted_id\n"
        "FROM TsDynDataContentType ct\n"
        "LEFT JOIN TsDynDataAttribute a ON a.ContentTypeId = ct.ContentTypeId\n"
        "WHERE ct.AppId = %d AND ct.TransDeletedId IS NULL\n"
        "ORDER BY ct.Name, a.SortOrder, a.StaticName" % app)


def query_values(dialect="tsql"):
    guid = EXPR_GUID[dialect]
    return (
        "SELECT t.StaticName AS type_static_name, e.EntityId AS entity_id, %s AS entity_guid,\n"
        "       a.StaticName AS attribute_name, v.Value AS value\n"
        "FROM TsDynDataEntity e\n"
        "JOIN TsDynDataContentType t ON t.ContentTypeId = e.ContentTypeId AND t.AppId = %d\n"
        "JOIN TsDynDataValue v ON v.EntityId = e.EntityId\n"
        "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId AND a.ContentTypeId = t.ContentTypeId\n"
        "WHERE e.AppId = %d AND e.TransDeletedId IS NULL AND t.TransDeletedId IS NULL\n"
        "  AND a.TransDeletedId IS NULL\n"
        "  AND t.StaticName IN ('ChangeProposal', 'Vote')\n"
        "  AND NOT EXISTS (SELECT 1 FROM TsDynDataValueDimension vd WHERE vd.ValueId = v.ValueId)\n"
        "ORDER BY t.StaticName, e.EntityId, a.StaticName" % (guid, APP_ID, APP_ID))


def query_relationships():
    # ParentEntityId porte l'entite qui a le champ (le Vote), ChildEntityId la cible
    # (la ChangeProposal) : c'est le sens mesure sur TsDynDataRelationship (458, 2471).
    return (
        "SELECT t.StaticName AS type_static_name, a.StaticName AS attribute_name,\n"
        "       r.ParentEntityId AS parent_entity_id, r.ChildEntityId AS child_entity_id\n"
        "FROM TsDynDataRelationship r\n"
        "JOIN TsDynDataAttribute a ON a.AttributeId = r.AttributeId\n"
        "JOIN TsDynDataContentType t ON t.ContentTypeId = a.ContentTypeId AND t.AppId = %d\n"
        "WHERE t.TransDeletedId IS NULL AND a.TransDeletedId IS NULL\n"
        "  AND t.StaticName = 'Vote' AND a.StaticName = 'Proposal'\n"
        "ORDER BY r.ParentEntityId, r.ChildEntityId" % APP_ID)


# ------------------------------------------------------------------- portes et emission

def columns_by_table(rows):
    out = collections.defaultdict(set)
    for r in rows:
        out[r["table_name"]].add(r["column_name"])
    return out


def gate(name, seen):
    """Refuse d'emettre une requete dont les colonnes requises ne sont pas dans le rowset."""
    missing = []
    for table, cols in REQUIRED[name].items():
        present = seen.get(table)
        if present is None:
            missing.append("%s (table absente)" % table)
            continue
        for c in cols:
            if c not in present:
                missing.append("%s.%s" % (table, c))
    if missing:
        raise Refusal("colonne(s) requise(s) absente(s) pour «%s» : %s" % (name, ", ".join(missing)))


def ident(v):
    return None if v is None else str(v)


def types_vivants(rows):
    return [r for r in rows if not r.get("deleted_id")]


def type_par_nom(types_rows, statique):
    vivants = [r for r in types_vivants(types_rows) if r.get("static_name") == statique]
    if not vivants:
        return None
    if len(vivants) > 1:
        raise Refusal("type «%s» porte par %d types vivants : la pose est ambigue"
                      % (statique, len(vivants)))
    return vivants[0]


def champs_du_type(attributes_rows, type_id):
    """{nom: type d'attribut} des attributs vivants du type."""
    cible = ident(type_id)
    return {r.get("attribute_name"): r.get("attribute_type")
            for r in attributes_rows
            if ident(r.get("type_id")) == cible and not r.get("deleted_id")
            and r.get("attribute_name")}


def garde_champs(types_rows, attributes_rows):
    """Refuse (et NOMME) un type pose absent, un champ exige absent, ou porte par un
    autre type d'attribut que celui de la pose (#2580)."""
    if types_rows is None or attributes_rows is None:
        raise Refusal("la garde des champs demande --types-json et --attributes-json")
    for statique in TYPES_RELEVES:
        t = type_par_nom(types_rows, statique)
        if t is None:
            raise Refusal("type pose absent du releve : %s (champs exiges : %s)"
                          % (statique, ", ".join(c for c, _ in CHAMPS_EXIGES[statique])))
        presents = champs_du_type(attributes_rows, t.get("type_id"))
        manquants = [c for c, _ in CHAMPS_EXIGES[statique] if c not in presents]
        if manquants:
            raise Refusal("champ(s) exige(s) absent(s) du type pose %s : %s"
                          % (statique, ", ".join(manquants)))
        mauvais = []
        for c, attendu in CHAMPS_EXIGES[statique]:
            vu = presents.get(c)
            if vu is not None and vu != attendu:
                mauvais.append("%s (attendu %s, vu %s)" % (c, attendu, vu))
        if mauvais:
            raise Refusal("champ(s) exige(s) du type pose %s porte(s) par un autre type d'attribut : %s"
                          % (statique, ", ".join(mauvais)))


def emit(names, seen, dialect, types_rows=None, attributes_rows=None):
    out = []
    for name in names:
        if name == "types":
            gate("types", seen)
            sql = query_types()
        elif name == "attributes":
            gate("attributes", seen)
            sql = query_attributes()
        elif name == "values":
            gate("values", seen)
            garde_champs(types_rows, attributes_rows)
            sql = query_values(dialect)
        elif name == "relationships":
            gate("relationships", seen)
            garde_champs(types_rows, attributes_rows)
            sql = query_relationships()
        else:
            raise Refusal("requete inconnue: %s" % name)
        # Un seul point d'emission, les deux gardes : aucune requete ne sort sans
        # avoir passe la porte des colonnes et la garde des instructions.
        out.append((name, one_select(name, sql)))
    return out


# -------------------------------------------------------------------------- export

def nature_json(v):
    """Le nom JSON de la valeur d'une ligne -- jamais son contenu : un rowset brut porte des
    identifiants de votant."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "un booleen"
    if isinstance(v, (int, decimal.Decimal)):
        return "un nombre"
    if isinstance(v, str):
        return "une chaine"
    if isinstance(v, list):
        return "une liste"
    return "une valeur de type %s" % type(v).__name__


def read_jsonl(path):
    """Une ligne JSON par rangee, et cette ligne est un OBJET. Un flottant JSON est lu en decimal
    EXACT (0.99999999999999999 ne doit pas devenir 1 par arrondi de la machine) ; une ligne
    invalide est un refus nomme.

    Trois entrees mal formees sortaient en trace Python, code 1 (P24-144) ; elles sont un refus
    nomme, code 2 : un fichier qui n'est pas de l'UTF-8 (l'UTF-16 de PowerShell 5.1 compris), un
    octet hors UTF-8, une ligne qui n'est pas un objet JSON (une liste, null, une chaine, un
    nombre). Un BOM UTF-8 est tolere. Le message ne recopie JAMAIS le contenu d'une ligne."""
    brut = pathlib.Path(path).read_bytes()
    if brut.startswith(BOM_UTF8):
        brut = brut[len(BOM_UTF8):]
    for bom, nom in BOMS_MULTIOCTETS:
        if brut.startswith(bom):
            raise Refusal("%s : encodage %s detecte (BOM) %s" % (path, nom, ATTENDU_UTF8))
    try:
        texte = brut.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Refusal("%s : octet hors UTF-8 a la position %d %s" % (path, exc.start, ATTENDU_UTF8))
    if "\x00" in texte:
        raise Refusal("%s : caractere NUL lu (un texte UTF-16 sans BOM ?) %s" % (path, ATTENDU_UTF8))
    rows = []
    for n, line in enumerate(io.StringIO(texte, newline=None), 1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line, parse_float=decimal.Decimal)
        except ValueError as exc:
            raise Refusal("%s:%d : JSON invalide (%s)" % (path, n, exc))
        if not isinstance(row, dict):
            raise Refusal("%s:%d : ligne mal formee : attendu un objet JSON, vu %s"
                          % (path, n, nature_json(row)))
        rows.append(row)
    return rows


def compter_entites(types_rows):
    """{'ChangeProposal': n, 'Vote': n} depuis le rowset types (types vivants)."""
    out = {}
    for statique in TYPES_RELEVES:
        t = type_par_nom(types_rows, statique)
        if t is None:
            raise Refusal("type pose absent du releve : %s" % statique)
        out[statique] = int(t.get("entities") or 0)
    return out


def regrouper_valeurs(values_rows):
    """{type: {entity_id: {'guid': ..., 'attrs': {nom: valeur}}}} depuis values.
    Une valeur multiple pour un meme (entite, attribut) est ambigue -> Refus."""
    ents = {t: {} for t in TYPES_RELEVES}
    for r in values_rows:
        t = r.get("type_static_name")
        if t not in ents:
            continue
        eid = ident(r.get("entity_id"))
        attr = r.get("attribute_name")
        ent = ents[t].get(eid)
        if ent is None:
            ent = ents[t][eid] = {"guid": r.get("entity_guid"), "attrs": {}}
        else:
            g = r.get("entity_guid")
            if g is not None and ent["guid"] is not None and g != ent["guid"]:
                raise Refusal("entite %s (%s) : deux EntityGuid vus (%s, %s)"
                              % (eid, t, ent["guid"], g))
            if ent["guid"] is None:
                ent["guid"] = g
        if attr in ent["attrs"]:
            raise Refusal("valeur multiple pour l'attribut %s de l'entite %s (%s)"
                          % (attr, eid, t))
        ent["attrs"][attr] = r.get("value")
    return ents


def liens_votes(rel_rows):
    """{vote_entity_id: {proposal_entity_id, ...}} depuis les relations Vote.Proposal."""
    liens = collections.defaultdict(set)
    for r in rel_rows:
        if r.get("attribute_name") != RELATION_PROPOSAL:
            continue
        if r.get("type_static_name") not in (None, TYPE_VOTE):
            continue
        parent = ident(r.get("parent_entity_id"))
        child = ident(r.get("child_entity_id"))
        if parent is None or child is None:
            continue
        liens[parent].add(child)
    return liens


def valeur_echelle(v):
    """Le vote ramene a l'echelle nommee (+1 pour, -1 contre), ou None s'il est hors echelle.
    La grammaire est celle de FORME_VOTE, rien de plus."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, int):
        n = v
    elif isinstance(v, decimal.Decimal):
        n = v
    elif isinstance(v, float):
        # Seul un appel direct (auto-test, banc) donne un float : la lecture JSONL rend un Decimal
        # exact. La valeur flottante est prise pour ce qu'elle vaut, sans arrondi supplementaire.
        n = decimal.Decimal(repr(v))
    elif isinstance(v, str):
        if not FORME_VOTE.match(v.strip(ESPACES_BORD)):
            return None
        n = decimal.Decimal(v.strip(ESPACES_BORD))
    else:
        return None
    if n == VOTE_POUR:
        return VOTE_POUR
    if n == VOTE_CONTRE:
        return VOTE_CONTRE
    return None


def clef_votant(v):
    """Clef d'un votant pour « une fois par proposition » (revue du 20/12 sur #2649, P3-2) :
    Unicode normalise (NFC), blancs de bord retires, blancs internes reduits a un espace, casse
    effacee -- « Alice », « ALICE », « Alice  Smith » font un votant. Les homoglyphes (lettre d'un
    autre alphabet, espace de largeur nulle) ne sont PAS rapproches : seul un identifiant technique
    du votant les eteindrait. La fiche le dit."""
    return " ".join(unicodedata.normalize("NFC", "" if v is None else str(v)).split()).casefold()


def sans_valeur(v):
    """Vrai d'un bulletin dont la ligne Value est absente (None), nulle ou blanche : il ne dit
    pas sur quelle option il porte, comme un bulletin sans votant ne dit pas qui a vote."""
    return v is None or (isinstance(v, str) and not v.strip(ESPACES_BORD))


def compter_votes(ents, liens):
    """Compte les votants distincts par proposition. Rend ({pid: {pour, contre,
    contradictoires}}, stats). Aucune identite de votant n'en sort."""
    votes = ents[TYPE_VOTE]
    props = ents[TYPE_PROPOSITION]
    urnes = collections.defaultdict(lambda: collections.defaultdict(set))
    stats = collections.Counter()
    graphies = collections.defaultdict(set)
    stats["votes"] = len(votes)
    for vid, v in votes.items():
        attrs = v["attrs"]
        brut = attrs.get(CHAMP_VOTANT)
        votant = clef_votant(brut)
        valeur = attrs.get(CHAMP_VALEUR_VOTE)
        sens = valeur_echelle(valeur)
        cibles = liens.get(vid)
        if not cibles:
            stats["sans_lien"] += 1
            continue
        if len(cibles) > 1:
            stats["multi_cibles"] += 1
        for pid in cibles:
            stats["liens"] += 1
            if pid not in props:
                stats["orphelins"] += 1
                continue
            if not votant:
                stats["sans_votant"] += 1
                continue
            if sens is None and sans_valeur(valeur):
                # P24-144 : un bulletin sans sa ligne Value etait compte « hors echelle », sans
                # ligne ECART -- alors qu'un bulletin sans Voter en avait une.
                stats["sans_valeur"] += 1
                continue
            if sens is None:
                stats["hors_echelle"] += 1
                continue
            urnes[pid][votant].add("pour" if sens == VOTE_POUR else "contre")
            graphies[votant].add("" if brut is None else str(brut))
    stats["graphies_rapprochees"] = sum(len(g) - 1 for g in graphies.values())
    for vid, cibles in liens.items():
        if vid not in votes:
            stats["vote_inconnu"] += len(cibles)
    resultat = {}
    for pid in props:
        bulletins = urnes.get(pid, {})
        pour, contre, contrad = set(), set(), set()
        for votant, sens in bulletins.items():
            if len(sens) > 1:
                contrad.add(votant)
            elif "pour" in sens:
                pour.add(votant)
            else:
                contre.add(votant)
        resultat[pid] = {"pour": pour, "contre": contre, "contradictoires": contrad}
    stats["contradictoires"] = sum(len(r["contradictoires"]) for r in resultat.values())
    return resultat, stats


def lignes_export(ents, compter):
    """Une ligne par proposition exportable, au format d'entree de P24-78.
    Refuse si un champ exige manque sur une proposition exportee."""
    props = ents[TYPE_PROPOSITION]
    lignes = []
    stats = collections.Counter()
    stats["lues"] = len(props)
    for pid in sorted(props, key=lambda k: (len(k), k)):
        ent = props[pid]
        attrs = ent["attrs"]
        etat = attrs.get(CHAMP_ETAT)
        etat = "" if etat is None else str(etat).strip()
        if etat not in ETATS_EXPORTES:
            stats["non_exportees"] += 1
            stats["etat:" + (etat or "(absent)")] += 1
            continue
        manquants = [champ for champ, _cle in CORRESPONDANCE if attrs.get(champ) is None]
        if manquants:
            raise Refusal("champ(s) exige(s) manquant(s) sur la proposition %s (etat %s) : %s"
                          % (ent.get("guid") or pid, etat, ", ".join(manquants)))
        ligne = collections.OrderedDict()
        for champ, cle in CORRESPONDANCE:
            ligne[cle] = str(attrs[champ])
        ligne["state"] = etat
        compte = compter.get(pid) or {"pour": set(), "contre": set()}
        ligne["votes"] = len(compte["pour"])
        ligne["votes_against"] = len(compte["contre"])
        auteur = attrs.get(CHAMP_AUTEUR)
        if auteur is not None and str(auteur).strip():
            ligne["author"] = str(auteur).strip()
        guid = ent.get("guid")
        if guid is not None and str(guid).strip():
            ligne["proposal_id"] = str(guid)
        lignes.append(ligne)
        stats["exportees"] += 1
    return lignes, stats


def lignes_ecarts(compte, vues, stats_votes):
    """Une ligne ECART par ecart entre ce que types.jsonl annonce et ce que les autres rowsets
    montrent (revue du 20/12 sur #2649, P2) : un releve partiel exportait en silence, et `votes`
    tombait sans qu'aucune ligne ne le dise. Ce n'est pas un refus -- un vote emis entre la
    requete `types` et la requete `values` donne un ecart de bonne foi -- mais chaque ecart porte
    son sens, et le rapport en fait le bilan."""
    out = []
    for t in TYPES_RELEVES:
        if vues[t] != compte[t]:
            ecart = compte[t] - vues[t]
            out.append("ECART %s : %d entite(s) vue(s) dans values.jsonl pour %d vivante(s) selon types.jsonl"
                       " -- %s" % (t, vues[t], compte[t],
                                   "%d non vue(s)" % ecart if ecart > 0 else "%d de trop" % -ecart))
    if stats_votes["sans_lien"]:
        out.append("ECART %s : %d entite(s) sans lien %s dans relationships.jsonl (vote enregistre sans sa"
                   " relation, ou rowset relationships incomplet)"
                   % (TYPE_VOTE, stats_votes["sans_lien"], RELATION_PROPOSAL))
    if stats_votes["orphelins"]:
        out.append("ECART relations : %d lien(s) vers une proposition absente de values.jsonl (proposition"
                   " supprimee, ou rowset values incomplet)" % stats_votes["orphelins"])
    if stats_votes["vote_inconnu"]:
        out.append("ECART relations : %d lien(s) depuis un vote absent de values.jsonl (vote supprime, ou"
                   " rowset values incomplet)" % stats_votes["vote_inconnu"])
    if stats_votes["sans_votant"]:
        out.append("ECART %s : %d bulletin(s) sans votant (attribut %s vide ou absent dans values.jsonl)"
                   % (TYPE_VOTE, stats_votes["sans_votant"], CHAMP_VOTANT))
    if stats_votes["sans_valeur"]:
        out.append("ECART %s : %d bulletin(s) sans valeur (attribut %s vide ou absent dans values.jsonl)"
                   % (TYPE_VOTE, stats_votes["sans_valeur"], CHAMP_VALEUR_VOTE))
    return out


def construire_rapport(compte, vues, compter, stats_votes, stats_props, n_lignes, ecarts=()):
    """Le rapport ne porte que des comptes : jamais une identite de votant."""
    lignes_r = ["RELEVE #2579 -- export (app %d)" % APP_ID]
    for e in ecarts:
        lignes_r.append("  " + e)
    lignes_r.append("  ecarts : %s" % ("aucun" if not ecarts else "%d (%s)" % (len(ecarts), ECART_AVIS)))
    lignes_r.append("  types : %s" % " ; ".join(
        "%s %d entite(s) vivante(s)" % (t, compte[t]) for t in TYPES_RELEVES))
    lignes_r.append("  valeurs vues : %s" % " ; ".join(
        "%s %d entite(s)" % (t, vues[t]) for t in TYPES_RELEVES))
    if stats_props["lues"] == 0:
        lignes_r.append("  propositions : 0 proposition")
    else:
        etats = sorted((k.split(":", 1)[1], v) for k, v in stats_props.items() if k.startswith("etat:"))
        lignes_r.append("  propositions : %d lue(s) ; %d exportee(s) ; %d non exportee(s)%s"
                        % (stats_props["lues"], stats_props["exportees"], stats_props["non_exportees"],
                           (" [" + ", ".join("%s=%d" % (k, v) for k, v in etats) + "]") if etats else ""))
    pour = sum(len(r["pour"]) for r in compter.values())
    contre = sum(len(r["contre"]) for r in compter.values())
    lignes_r.append("  votes : %d entite(s) ; %d lien(s) lu(s) ; pour=%d, contre=%d, contradictoire=%d ; "
                    "hors echelle=%d, sans valeur=%d, sans votant=%d, orphelin=%d, sans lien=%d, "
                    "vote inconnu=%d ; graphies rapprochees=%d, multi-cibles=%d"
                    % (stats_votes["votes"], stats_votes["liens"], pour, contre,
                       stats_votes["contradictoires"], stats_votes["hors_echelle"],
                       stats_votes["sans_valeur"], stats_votes["sans_votant"], stats_votes["orphelins"],
                       stats_votes["sans_lien"], stats_votes["vote_inconnu"],
                       stats_votes["graphies_rapprochees"], stats_votes["multi_cibles"]))
    lignes_r.append("  lignes ecrites : %d" % n_lignes)
    return "\n".join(lignes_r)


def preparer_export(types_rows, attributes_rows, values_rows, rel_rows):
    """Rend (lignes, rapport). N'ecrit rien : main() ecrit apres, et seulement si ceci reussi."""
    garde_champs(types_rows, attributes_rows)
    compte = compter_entites(types_rows)
    ents = regrouper_valeurs(values_rows)
    vues = {t: len(ents[t]) for t in TYPES_RELEVES}
    for t in TYPES_RELEVES:
        if compte[t] > 0 and vues[t] == 0:
            raise Refusal("releve aveugle : %d entite(s) %s vivante(s) selon types.jsonl, "
                          "0 ligne de valeur dans values.jsonl -- rien n'a ete vu" % (compte[t], t))
    liens = liens_votes(rel_rows)
    compter, stats_votes = compter_votes(ents, liens)
    ecarts = lignes_ecarts(compte, vues, stats_votes)
    lignes, stats_props = lignes_export(ents, compter)
    rapport = construire_rapport(compte, vues, compter, stats_votes, stats_props, len(lignes), ecarts)
    return lignes, rapport


def chemin_sortie(dossier, out=None):
    """Chemin du fichier a ecrire. Sans --out, il va DANS le dossier des rowsets (P24-144 : le
    defaut etait le repertoire courant, et la fiche disait l'inverse). Un --out relatif se lit
    depuis le repertoire courant, comme tout chemin donne sur une ligne de commande."""
    return pathlib.Path(out) if out else pathlib.Path(dossier) / NOM_SORTIE


def exporter_dossier(dossier, out=None):
    """Lit les rowset du dossier, verifie que la sortie ne vise pas une entree, prepare
    l'export, puis ecrit. Rend (lignes, rapport)."""
    d = pathlib.Path(dossier)
    if not d.is_dir():
        raise Refusal("repertoire introuvable : %s" % d)
    jeux = {}
    for name in ENTREES_EXPORT:
        p = d / ("%s.jsonl" % name)
        if not p.is_file():
            raise Refusal("%s.jsonl manquant dans %s" % (name, d))
        jeux[name] = read_jsonl(p)
    out = chemin_sortie(d, out)
    cible = out.resolve()
    for name in ENTREES_EXPORT:
        if (d / ("%s.jsonl" % name)).resolve() == cible:
            raise Refusal("la sortie designe une entree (%s.jsonl) : ecrire l'ecraserait" % name)
    if not cible.parent.is_dir():
        raise Refusal("--out : repertoire parent introuvable : %s" % cible.parent)
    lignes, rapport = preparer_export(jeux["types"], jeux["attributes"],
                                      jeux["values"], jeux["relationships"])
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        for ligne in lignes:
            fh.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    return lignes, rapport


# ------------------------------------------------------------------------ auto-test
FIXTURE_SQL = """
CREATE TABLE TsDynDataContentType (
    ContentTypeId INTEGER PRIMARY KEY, StaticName TEXT, Name TEXT, AppId INTEGER,
    TransDeletedId INTEGER);
CREATE TABLE TsDynDataAttribute (
    AttributeId INTEGER PRIMARY KEY, StaticName TEXT, Type TEXT, SortOrder INTEGER,
    IsTitle INTEGER, ContentTypeId INTEGER, TransDeletedId INTEGER);
CREATE TABLE TsDynDataEntity (
    EntityId INTEGER PRIMARY KEY, EntityGuid TEXT, ContentTypeId INTEGER, AppId INTEGER,
    TransDeletedId INTEGER);
CREATE TABLE TsDynDataValue (
    ValueId INTEGER PRIMARY KEY, EntityId INTEGER, AttributeId INTEGER, Value TEXT);
CREATE TABLE TsDynDataValueDimension (
    ValueId INTEGER, DimensionId INTEGER, ReadOnly INTEGER);
CREATE TABLE TsDynDataRelationship (
    AttributeId INTEGER, ParentEntityId INTEGER, ChildEntityId INTEGER, SortOrder INTEGER);
"""

# Jeu fictif : trois propositions exportables (P1 open 5 votants pour + 1 contre ;
# P2 open 5 lignes / 4 votants distincts ; P3 threshold-reached), deux non exportees
# (pr-open, closed), une sans etat, une supprimee, une News hors type.
FIXTURE_SCHEMA = (
    # types : ChangeProposal (400), Vote (401), News (402, hors releve)
    "INSERT INTO TsDynDataContentType VALUES (400,'ChangeProposal','Change Proposal',60,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (401,'Vote','Vote',60,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (402,'News','News',60,NULL)",
    # champs ChangeProposal : les 7 exiges (pose #2580) + Author + counter stocke 'Votes'
    "INSERT INTO TsDynDataAttribute VALUES (4001,'Dataset','String',0,0,400,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4002,'Pk','String',1,0,400,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4003,'Column','String',2,0,400,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4004,'CurrentValue','String',3,0,400,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4005,'ProposedValue','String',4,1,400,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4006,'Reason','String',5,0,400,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4007,'State','String',6,0,400,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4008,'Author','String',7,0,400,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4009,'Votes','Number',8,0,400,NULL)",
    # champs Vote : Proposal est une relation (Entity)
    "INSERT INTO TsDynDataAttribute VALUES (4100,'Proposal','Entity',0,0,401,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4101,'Voter','String',1,1,401,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4102,'Value','Number',2,0,401,NULL)",
    # News : hors releve, ne doit rien produire
    "INSERT INTO TsDynDataAttribute VALUES (4200,'Title','String',0,1,402,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4201,'Category','Entity',1,0,402,NULL)",
)

FIXTURE_DATA = (
    # propositions 1..6 + supprimee 7 + News 8
    "INSERT INTO TsDynDataEntity VALUES (1,'11111111-1111-4111-8111-000000000001',400,60,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (2,'11111111-1111-4111-8111-000000000002',400,60,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (3,'11111111-1111-4111-8111-000000000003',400,60,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (4,'11111111-1111-4111-8111-000000000004',400,60,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (5,'11111111-1111-4111-8111-000000000005',400,60,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (6,'11111111-1111-4111-8111-000000000006',400,60,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (7,'11111111-1111-4111-8111-000000000007',400,60,5)",
    "INSERT INTO TsDynDataEntity VALUES (8,'33333333-3333-4333-8333-000000000008',402,60,NULL)",
    # P1 : open, compteur stocke Votes=99 (a ignorer)
    "INSERT INTO TsDynDataValue VALUES (1,1,4001,'Fallacies')",
    "INSERT INTO TsDynDataValue VALUES (2,1,4002,'0')",
    "INSERT INTO TsDynDataValue VALUES (3,1,4003,'text_fr')",
    "INSERT INTO TsDynDataValue VALUES (4,1,4004,'Argument fallacieux')",
    "INSERT INTO TsDynDataValue VALUES (5,1,4005,'Argument fallacieux (propose)')",
    "INSERT INTO TsDynDataValue VALUES (6,1,4006,'reformulation proposee')",
    "INSERT INTO TsDynDataValue VALUES (7,1,4007,'open')",
    "INSERT INTO TsDynDataValue VALUES (8,1,4008,'Auteur Test')",
    "INSERT INTO TsDynDataValue VALUES (9,1,4009,'99')",
    # P2 : open, compteur stocke Votes=10
    "INSERT INTO TsDynDataValue VALUES (10,2,4001,'Fallacies')",
    "INSERT INTO TsDynDataValue VALUES (11,2,4002,'1')",
    "INSERT INTO TsDynDataValue VALUES (12,2,4003,'text_fr')",
    "INSERT INTO TsDynDataValue VALUES (13,2,4004,'Insuffisance')",
    "INSERT INTO TsDynDataValue VALUES (14,2,4005,'Insuffisance (propose)')",
    "INSERT INTO TsDynDataValue VALUES (15,2,4006,'r2')",
    "INSERT INTO TsDynDataValue VALUES (16,2,4007,'open')",
    "INSERT INTO TsDynDataValue VALUES (17,2,4009,'10')",
    # P3 : threshold-reached, compteur stocke Votes=40
    "INSERT INTO TsDynDataValue VALUES (18,3,4001,'Fallacies')",
    "INSERT INTO TsDynDataValue VALUES (19,3,4002,'2')",
    "INSERT INTO TsDynDataValue VALUES (20,3,4003,'text_fr')",
    "INSERT INTO TsDynDataValue VALUES (21,3,4004,'Argument bâclé')",
    "INSERT INTO TsDynDataValue VALUES (22,3,4005,'Argument bâclé (propose)')",
    "INSERT INTO TsDynDataValue VALUES (23,3,4006,'r3')",
    "INSERT INTO TsDynDataValue VALUES (24,3,4007,'threshold-reached')",
    "INSERT INTO TsDynDataValue VALUES (25,3,4009,'40')",
    # P4 : pr-open (non exportee)
    "INSERT INTO TsDynDataValue VALUES (26,4,4001,'Fallacies')",
    "INSERT INTO TsDynDataValue VALUES (27,4,4002,'3')",
    "INSERT INTO TsDynDataValue VALUES (28,4,4003,'text_fr')",
    "INSERT INTO TsDynDataValue VALUES (29,4,4004,'x')",
    "INSERT INTO TsDynDataValue VALUES (30,4,4005,'y')",
    "INSERT INTO TsDynDataValue VALUES (31,4,4006,'r4')",
    "INSERT INTO TsDynDataValue VALUES (32,4,4007,'pr-open')",
    # P5 : closed (non exportee)
    "INSERT INTO TsDynDataValue VALUES (33,5,4001,'Fallacies')",
    "INSERT INTO TsDynDataValue VALUES (34,5,4002,'4')",
    "INSERT INTO TsDynDataValue VALUES (35,5,4003,'text_fr')",
    "INSERT INTO TsDynDataValue VALUES (36,5,4004,'x')",
    "INSERT INTO TsDynDataValue VALUES (37,5,4005,'y')",
    "INSERT INTO TsDynDataValue VALUES (38,5,4006,'r5')",
    "INSERT INTO TsDynDataValue VALUES (39,5,4007,'closed')",
    # P6 : sans etat (non exportee)
    "INSERT INTO TsDynDataValue VALUES (40,6,4001,'Fallacies')",
    "INSERT INTO TsDynDataValue VALUES (41,6,4002,'5')",
    "INSERT INTO TsDynDataValue VALUES (42,6,4003,'text_fr')",
    "INSERT INTO TsDynDataValue VALUES (43,6,4004,'x')",
    "INSERT INTO TsDynDataValue VALUES (44,6,4005,'y')",
    "INSERT INTO TsDynDataValue VALUES (45,6,4006,'r6')",
    # P7 : supprimee (TransDeletedId=5) -- ses valeurs ne doivent pas etre lues
    "INSERT INTO TsDynDataValue VALUES (80,7,4001,'Fallacies')",
    "INSERT INTO TsDynDataValue VALUES (81,7,4002,'6')",
    "INSERT INTO TsDynDataValue VALUES (82,7,4003,'text_fr')",
    "INSERT INTO TsDynDataValue VALUES (83,7,4004,'x')",
    "INSERT INTO TsDynDataValue VALUES (84,7,4005,'y')",
    "INSERT INTO TsDynDataValue VALUES (85,7,4006,'r7')",
    "INSERT INTO TsDynDataValue VALUES (86,7,4007,'open')",
    # News : hors type
    "INSERT INTO TsDynDataValue VALUES (70,8,4200,'Une actualite')",
    # valeur dimensionnee (overlay) sur P1.ProposedValue : exclue du releve
    "INSERT INTO TsDynDataValue VALUES (60,1,4005,'variante dimensionnee')",
    "INSERT INTO TsDynDataValueDimension VALUES (60,7,0)",
)

# Votes : (entite, votant, valeur, cible ou None pour aucun lien)
VOTES_FIXTURE = (
    (101, "alice", "1", 1), (102, "bob", "1", 1), (103, "carol", "1", 1),
    (104, "dave", "1", 1), (105, "erin", "1", 1), (106, "frank", "-1", 1),
    (107, "alice", "1", 1), (108, "gina", "0", 1), (109, "", "1", 1),
    (110, "henry", "1", 1), (111, "henry", "-1", 1), (112, "ines", "1", None),
    (113, "jacques", "1", 999), (114, "zoe", "1", 7),
    (115, "ivan", "1", 2), (116, "ivan", "1", 2), (117, "jules", "1", 2),
    (118, "kim", "1", 2), (119, "leo", "1", 2),
    (120, "nina", "1", 3), (121, "omar", "1", 3), (122, "paul", "1", 3),
    (123, "quinn", "1", 3), (124, "rosa", "1", 3),
    (125, "sam", "1", 4),
)


def _vote_guid(n):
    return "22222222-2222-4222-8222-%012d" % n


def fixture_data():
    stmts = list(FIXTURE_SCHEMA) + list(FIXTURE_DATA)
    for n, votant, valeur, cible in VOTES_FIXTURE:
        stmts.append("INSERT INTO TsDynDataEntity VALUES (%d,'%s',401,60,NULL)" % (n, _vote_guid(n)))
        stmts.append("INSERT INTO TsDynDataValue VALUES (%d,%d,4101,'%s')"
                     % (10000 + n * 10, n, votant.replace("'", "''")))
        stmts.append("INSERT INTO TsDynDataValue VALUES (%d,%d,4102,'%s')"
                     % (10000 + n * 10 + 1, n, valeur))
        if cible is not None:
            stmts.append("INSERT INTO TsDynDataRelationship VALUES (4100,%d,%d,0)" % (n, cible))
    # relation vers un vote qui n'existe pas ; relation d'un autre type (News.Category)
    stmts.append("INSERT INTO TsDynDataRelationship VALUES (4100,199,1,0)")
    stmts.append("INSERT INTO TsDynDataRelationship VALUES (4201,8,1,0)")
    return stmts


def build_fixture(data=None):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(FIXTURE_SQL)
    for stmt in (fixture_data() if data is None else data):
        db.execute(stmt)
    db.commit()
    return db


def play(db, sql):
    return [dict(r) for r in db.execute(sql)]


def fixture_sets(data=None, empty=False):
    """La base fictive et les rowsets des requetes TELLES QUE l'outil les emet pour
    SQLite (porte des colonnes et garde des instructions traversees)."""
    db = build_fixture(list(FIXTURE_SCHEMA) if empty else data)
    sets, refused = {}, None
    try:
        columns = play(db, one_select("columns", query_columns("sqlite")))
        seen = columns_by_table(columns)
        sets["columns"] = columns
        types_rows = play(db, emit(["types"], seen, "sqlite")[0][1])
        sets["types"] = types_rows
        attributes_rows = play(db, emit(["attributes"], seen, "sqlite")[0][1])
        sets["attributes"] = attributes_rows
        sets["values"] = play(db, emit(["values"], seen, "sqlite", types_rows, attributes_rows)[0][1])
        sets["relationships"] = play(db, emit(["relationships"], seen, "sqlite",
                                              types_rows, attributes_rows)[0][1])
    except Refusal as exc:
        refused = str(exc)
        for name in ("columns",) + QUERIES:
            sets.setdefault(name, [])
    return db, sets, refused


def ecrire_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def ecrire_sets(directory, sets):
    for name in ("columns",) + ENTREES_EXPORT:
        ecrire_jsonl(pathlib.Path(directory) / ("%s.jsonl" % name), sets.get(name, []))


def run_cli(*argv, cwd=None):
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(ICI / pathlib.Path(__file__).name)] + list(argv),
                       capture_output=True, text=True, encoding="utf-8", cwd=cwd)
    return r.returncode, r.stdout, r.stderr


def self_test():
    checks = []

    def check(label, ok, detail=""):
        checks.append((label, bool(ok), detail))

    db, sets, refused = fixture_sets()
    check("temoin : les 5 requetes (columns, types, attributes, values, relationships) passent la porte,"
          " la garde des instructions, et se jouent sur SQLite", refused is None, refused)

    cols = columns_by_table(sets["columns"])
    check("colonnes : TsDynDataRelationship porte ParentEntityId et ChildEntityId",
          {"ParentEntityId", "ChildEntityId"} <= cols["TsDynDataRelationship"])

    try:
        one_select("essai", "SELECT 1; UPDATE TsDynDataValue SET Value = NULL")
        garde_ok = False
    except Refusal as exc:
        garde_ok = "garde des instructions" in str(exc)
    check("garde des instructions : deux instructions refusees (garde P23-69)", garde_ok)

    seen = columns_by_table(sets["columns"])
    vu = {k: set(v) for k, v in seen.items()}
    vu["TsDynDataRelationship"] = vu["TsDynDataRelationship"] - {"ChildEntityId"}
    try:
        emit(["relationships"], vu, "sqlite", sets["types"], sets["attributes"])
        porte_col = None
    except Refusal as exc:
        porte_col = str(exc)
    check("garde des colonnes : TsDynDataRelationship.ChildEntityId absente -> refus qui la nomme",
          porte_col is not None and "TsDynDataRelationship.ChildEntityId" in porte_col, porte_col)

    attrs_sans_reason = [r for r in sets["attributes"] if r.get("attribute_name") != "Reason"]
    try:
        emit(["values"], seen, "sqlite", sets["types"], attrs_sans_reason)
        porte_champ = None
    except Refusal as exc:
        porte_champ = str(exc)
    check("garde des champs : Reason absente du type pose ChangeProposal -> refus qui nomme Reason",
          porte_champ is not None and "Reason" in porte_champ and "ChangeProposal" in porte_champ,
          porte_champ)

    attrs_deleted = [dict(r, deleted_id=5) if r.get("attribute_name") == "Reason" else r
                     for r in sets["attributes"]]
    try:
        garde_champs(sets["types"], attrs_deleted)
        champ_supprime = None
    except Refusal as exc:
        champ_supprime = str(exc)
    check("garde des champs : un attribut supprime (deleted_id) ne compte pas -> Reason nomme",
          champ_supprime is not None and "Reason" in champ_supprime, champ_supprime)

    attrs_proposal_string = [dict(r, attribute_type="String") if r.get("attribute_name") == "Proposal" else r
                             for r in sets["attributes"]]
    try:
        emit(["relationships"], seen, "sqlite", sets["types"], attrs_proposal_string)
        mauvais_type = None
    except Refusal as exc:
        mauvais_type = str(exc)
    check("garde des champs : Vote.Proposal String au lieu d'Entity -> refus qui nomme Proposal",
          mauvais_type is not None and "Proposal" in mauvais_type and "Entity" in mauvais_type, mauvais_type)

    types_sans_vote = [r for r in sets["types"] if r.get("static_name") != TYPE_VOTE]
    try:
        garde_champs(types_sans_vote, sets["attributes"])
        type_absent = None
    except Refusal as exc:
        type_absent = str(exc)
    check("garde des champs : type Vote absent -> refus qui le nomme",
          type_absent is not None and "Vote" in type_absent, type_absent)

    # --- export sain
    lignes, rapport = preparer_export(sets["types"], sets["attributes"], sets["values"], sets["relationships"])
    check("sain : 3 propositions exportees (open x2, threshold-reached x1)",
          len(lignes) == 3 and [l["pk"] for l in lignes] == ["0", "1", "2"], [l.get("pk") for l in lignes])
    l1, l2, l3 = (lignes + [{}, {}, {}])[:3]
    check("sain : P1 porte les six champs du contrat + state + votes + author + trace",
          l1.get("dataset") == "Fallacies" and l1.get("pk") == "0" and l1.get("column") == "text_fr"
          and l1.get("current_value") == "Argument fallacieux"
          and l1.get("proposed_value") == "Argument fallacieux (propose)"
          and l1.get("reason") == "reformulation proposee" and l1.get("state") == "open"
          and l1.get("author") == "Auteur Test"
          and l1.get("proposal_id") == "11111111-1111-4111-8111-000000000001"
          and l1.get("votes") == 5 and l1.get("votes_against") == 1, l1)
    check("sain : un votant qui vote deux fois ne compte qu'une fois (alice, 2 lignes) : votes=5",
          l1.get("votes") == 5, l1.get("votes"))
    check("sain : un votant compte deux fois ne franchit pas le seuil (5 lignes, 4 votants distincts -> votes 4)",
          l2.get("votes") == 4 and l2.get("votes") < 5, l2.get("votes"))
    check("sain : un votant contradictoire (pour ET contre) ne compte ni pour ni contre",
          l1.get("votes") == 5 and l1.get("votes_against") == 1
          and "contradictoire=1" in rapport, (l1.get("votes"), l1.get("votes_against")))
    check("sain : compteur stocke (Votes=99 / 10 / 40) ignore — votes calcules depuis les lignes de vote",
          l1.get("votes") == 5 and l2.get("votes") == 4 and l3.get("votes") == 5,
          (l1.get("votes"), l2.get("votes"), l3.get("votes")))
    check("sain : threshold-reached exporte (P3), sans author",
          l3.get("state") == "threshold-reached" and l3.get("votes") == 5 and "author" not in l3, l3)
    check("sain : seule open ou threshold-reached exportee — pr-open, closed, sans etat absentes",
          {l["state"] for l in lignes} == {"open", "threshold-reached"}
          and "pr-open=1" in rapport and "closed=1" in rapport and "(absent)=1" in rapport, rapport)
    noms_votants = ("alice", "bob", "henry", "gina", "ivan", "rosa", "jacques")
    texte_lignes = json.dumps(lignes, ensure_ascii=False)
    mots = {w.lower() for w in re.findall(r"[A-Za-z0-9_]+", texte_lignes + " " + rapport)}
    check("sain : aucune identite de votant dans le fichier ni dans le rapport (des comptes, pas des listes)",
          not any(n in mots for n in noms_votants)
          and all("voter" not in k.lower() for l in lignes for k in l), sorted(mots & set(noms_votants)))
    check("sain : rapport nomme les deux types et leurs entites vivantes",
          "ChangeProposal 6 entite(s) vivante(s)" in rapport
          and "Vote 25 entite(s) vivante(s)" in rapport
          and "valeurs vues : ChangeProposal 6 entite(s) ; Vote 25 entite(s)" in rapport, rapport)
    check("sain : anomalies comptees (hors echelle=1, sans valeur=0, sans votant=1, orphelin=2, sans lien=1,"
          " vote inconnu=1)",
          "hors echelle=1" in rapport and "sans valeur=0" in rapport and "sans votant=1" in rapport
          and "orphelin=2" in rapport and "sans lien=1" in rapport and "vote inconnu=1" in rapport, rapport)
    check("sain : lignes pour=15, contre=1 et entite supprimee / News / valeur dimensionnee ecartees",
          "pour=15, contre=1" in rapport
          and all(l.get("proposal_id") != "11111111-1111-4111-8111-000000000007" for l in lignes)
          and all("variante dimensionnee" not in json.dumps(l, ensure_ascii=False) for l in lignes), rapport)

    rel_swapped = [dict(r, parent_entity_id=r["child_entity_id"], child_entity_id=r["parent_entity_id"])
                   for r in sets["relationships"]]
    lignes_s, _ = preparer_export(sets["types"], sets["attributes"], sets["values"], rel_swapped)
    check("lien Vote.Proposal : ParentEntityId = vote, ChildEntityId = proposition ; l'inverse ne compte rien",
          all(l["votes"] == 0 and l["votes_against"] == 0 for l in lignes_s), [l["votes"] for l in lignes_s])

    # --- revue du 20/12 sur #2649 (P2) : ecarts en tete du rapport
    tete = rapport.splitlines()[1:6]
    check("ecart : le jeu sain nomme en tete ses quatre anomalies temoins (sans lien, orphelin, vote inconnu,"
          " sans votant), puis son bilan (4)",
          [l.split(" : ")[0] for l in tete[:4]] == ["  ECART Vote", "  ECART relations", "  ECART relations", "  ECART Vote"]
          and tete[4] == "  ecarts : 4 (%s)" % ECART_AVIS, tete)
    vals_partiel = [r for r in sets["values"] if str(r.get("entity_id")) not in ("103", "104", "105")]
    lignes_p, rapport_p = preparer_export(sets["types"], sets["attributes"], vals_partiel, sets["relationships"])
    tete_p = rapport_p.splitlines()[1]
    check("ecart : releve partiel (3 bulletins de P1 absents de values.jsonl) exporte SANS refus ; l'ecart est nomme"
          " en tete (Vote 22 vue(s) pour 25 vivante(s), 3 non vue(s)) ; votes tombe de 5 a 2",
          lignes_p[0]["votes"] == 2
          and tete_p.startswith("  ECART Vote : 22 entite(s) vue(s) dans values.jsonl")
          and tete_p.endswith("-- 3 non vue(s)") and "  ecarts : 5 (" in rapport_p,
          (lignes_p[0]["votes"], rapport_p.splitlines()[:7]))
    types_vieux = [dict(r, entities=24) if r.get("static_name") == TYPE_VOTE else r for r in sets["types"]]
    _lv, rapport_v = preparer_export(types_vieux, sets["attributes"], sets["values"], sets["relationships"])
    check("ecart : types.jsonl qui annonce moins d'entites que values.jsonl n'en montre (24 pour 25) -> ecart"
          " nomme dans l'autre sens (1 de trop)",
          "pour 24 vivante(s) selon types.jsonl -- 1 de trop" in rapport_v, rapport_v.splitlines()[:6])

    # --- revue du 20/12 sur #2649 (P3-1) : grammaire exacte du vote
    check("echelle : la grammaire d'un vote n'est pas celle de float() — '1e0', '01', '-01', '1.', '.1',"
          " '0.99999999999999999', chiffre non ASCII, U+2212, '1,0' hors echelle ; '1.00', '+1.0', ' 1 ', '1\\n' pour",
          all(valeur_echelle(v) is None for v in ("1e0", "-1e0", "01", "-01", "1.", ".1", "0.99999999999999999",
                                                   "١", "１", "−1", "1,0", "1 "))
          and valeur_echelle("1.00") == VOTE_POUR and valeur_echelle("+1.0") == VOTE_POUR
          and valeur_echelle(" 1 ") == VOTE_POUR and valeur_echelle("1\n") == VOTE_POUR
          and valeur_echelle("-1.000") == VOTE_CONTRE,
          [v for v in ("1e0", "01", "0.99999999999999999", "١", "１") if valeur_echelle(v) is not None])
    check("echelle : un nombre JSON est lu en decimal exact — 0.99999999999999999 (nombre) n'est pas 1 ; 1e0 (nombre) vaut 1",
          valeur_echelle(decimal.Decimal("0.99999999999999999")) is None
          and valeur_echelle(decimal.Decimal("1E+0")) == VOTE_POUR
          and valeur_echelle(decimal.Decimal("-1.00")) == VOTE_CONTRE,
          [str(valeur_echelle(x)) for x in (decimal.Decimal("0.99999999999999999"), decimal.Decimal("1E+0"))])
    with tempfile.TemporaryDirectory() as td_json:
        p_json = pathlib.Path(td_json) / "v.jsonl"
        p_json.write_text('{"entity_id": 9, "value": 0.99999999999999999}\n{"entity_id": 10, "value": 1e0}\n'
                          '{"entity_id": 11, "value": 1}\n', encoding="utf-8")
        lus = read_jsonl(p_json)
    check("echelle : la lecture JSONL rend un decimal exact — 0.99999999999999999 (nombre JSON) ne devient pas 1 ;"
          " 1e0 et 1 (nombres JSON) valent +1",
          [valeur_echelle(r["value"]) for r in lus] == [None, VOTE_POUR, VOTE_POUR]
          and all(isinstance(r["value"], decimal.Decimal) for r in lus[:2]),
          [repr(r["value"]) for r in lus])

    # --- P24-144 : un bulletin sans valeur de vote est un ecart nomme
    vals_sans_valeur = [r for r in sets["values"]
                        if not (str(r.get("entity_id")) == "102"
                                and r.get("attribute_name") == CHAMP_VALEUR_VOTE)]
    lignes_sv, rapport_sv = preparer_export(sets["types"], sets["attributes"], vals_sans_valeur,
                                             sets["relationships"])
    check("ecart : un bulletin sans sa ligne Value (bob sur P1) est un ecart nomme, comme un bulletin sans votant"
          " — « sans valeur=1 » et sa ligne ECART ; il ne compte ni pour ni contre (P1 : 5 -> 4) et reste distinct"
          " de « hors echelle » (1)",
          "hors echelle=1, sans valeur=1, sans votant=1" in rapport_sv
          and "  ECART Vote : 1 bulletin(s) sans valeur (attribut Value vide ou absent dans values.jsonl)"
          in rapport_sv.splitlines()
          and "  ecarts : 5 (" in rapport_sv and lignes_sv[0]["votes"] == 4,
          rapport_sv.splitlines()[:8])

    # --- P24-144 : une entree mal formee est un REFUS nomme, jamais une trace Python
    def lire_entree(path):
        """« LU » si l'entree est lue, « Refusal: message » si elle est refusee, sinon le nom de
        l'exception qui s'est echappee (une trace Python n'est pas un refus)."""
        try:
            read_jsonl(path)
            return "LU"
        except Exception as exc:
            return "%s: %s" % (type(exc).__name__, exc)

    with tempfile.TemporaryDirectory() as td_ent:
        sain = b'{"entity_id": 9, "value": "1"}\n'
        p_ent = pathlib.Path(td_ent) / "v.jsonl"
        p_ent.write_bytes(b"\xef\xbb\xbf" + sain)
        vu = lire_entree(p_ent)
        check("entree : un BOM UTF-8 est tolere — le rowset se lit (il l'etait deja avant P24-144)",
              vu == "LU", vu)
        p_ent.write_bytes(b"\xff\xfe" + sain.replace(b"\n", b"\r\n").decode("utf-8").encode("utf-16-le"))
        vu = lire_entree(p_ent)
        check("entree : un rowset en UTF-16 LE (Out-File et > sous PowerShell 5.1) -> Refus qui nomme l'encodage",
              vu.startswith("Refusal:") and "UTF-16 LE" in vu, vu)
        p_ent.write_bytes(sain + b'{"entity_id": 10, "value": "\xe9"}\n')
        vu = lire_entree(p_ent)
        check("entree : un octet hors UTF-8 -> Refus qui le nomme (aucune trace Python)",
              vu.startswith("Refusal:") and "octet hors UTF-8" in vu, vu)
        p_ent.write_bytes(sain + b'["alice", "bob"]\n')
        vu = lire_entree(p_ent)
        check("entree : une ligne qui est une liste -> Refus qui pointe la ligne 2, dit la nature vue et ne"
              " recopie PAS son contenu",
              vu.startswith("Refusal:") and ":2 :" in vu and "une liste" in vu and "alice" not in vu, vu)

    # --- revue du 20/12 sur #2649 (P3-2) : clef du votant normalisee
    graphies = ["Élise", "Élise", "ÉLISE", " élise ", "élise "]
    ids_p3 = sorted({"120", "121", "122", "123", "124"})
    vals_graphies = [dict(r, value=graphies[ids_p3.index(str(r.get("entity_id")))])
                     if (str(r.get("entity_id")) in ids_p3 and r.get("attribute_name") == CHAMP_VOTANT) else r
                     for r in sets["values"]]
    lignes_g, rapport_g = preparer_export(sets["types"], sets["attributes"], vals_graphies, sets["relationships"])
    check("votant : cinq graphies d'un meme nom (NFC/NFD, casse, blancs) font UN votant — P3 passe de 5 a 1 ;"
          " graphies rapprochees=4 ; les homoglyphes (lettre cyrillique, espace de largeur nulle) ne sont PAS rapproches",
          {l["pk"]: l for l in lignes_g}["2"]["votes"] == 1 and "graphies rapprochees=4" in rapport_g
          and clef_votant("Alice") != clef_votant("Alicе") and clef_votant("Alice") != clef_votant("Alic​e"),
          ({l["pk"]: l for l in lignes_g}["2"]["votes"], rapport_g.splitlines()[-3:]))
    rel_125 = [r for r in sets["relationships"] if str(r.get("parent_entity_id")) == "125"]
    lignes_m, rapport_m = preparer_export(sets["types"], sets["attributes"], sets["values"],
                                          list(sets["relationships"]) + [dict(rel_125[0], child_entity_id=1)])
    check("votant : un bulletin lie a deux propositions compte pour chacune (P1 : 5 -> 6) et le rapport le"
          " compte (multi-cibles=1)",
          {l["pk"]: l for l in lignes_m}["0"]["votes"] == 6 and "multi-cibles=1" in rapport_m,
          ({l["pk"]: l for l in lignes_m}["0"]["votes"], rapport_m.splitlines()[-3:]))

    # --- refus nommes
    vals_sans_reason = [r for r in sets["values"]
                        if not (str(r.get("entity_id")) == "1" and r.get("attribute_name") == "Reason")]
    refus_champ = None
    try:
        preparer_export(sets["types"], sets["attributes"], vals_sans_reason, sets["relationships"])
    except Refusal as exc:
        refus_champ = str(exc)
    check("champ exige absent sur une proposition exportee (Reason de P1) -> Refus qui nomme Reason",
          refus_champ is not None and "Reason" in refus_champ, refus_champ)

    vals_dup = list(sets["values"]) + [dict(sets["values"][0], value="doublon")]
    refus_dup = None
    try:
        preparer_export(sets["types"], sets["attributes"], vals_dup, sets["relationships"])
    except Refusal as exc:
        refus_dup = str(exc)
    check("valeur multiple sur (entite, attribut) -> Refus qui nomme l'attribut",
          refus_dup is not None and "multiple" in refus_dup, refus_dup)

    refus_aveugle = None
    try:
        preparer_export(sets["types"], sets["attributes"], [], sets["relationships"])
    except Refusal as exc:
        refus_aveugle = str(exc)
    check("base annoncee garnie mais values.jsonl vide -> refus (un zero n'est une absence que si l'instrument voyait un 1)",
          refus_aveugle is not None and "aveugle" in refus_aveugle, refus_aveugle)

    _, sets_vide, refused_vide = fixture_sets(empty=True)
    check("base vide : temoin des requetes vert", refused_vide is None, refused_vide)
    lignes_vide, rapport_vide = preparer_export(sets_vide["types"], sets_vide["attributes"],
                                                sets_vide["values"], sets_vide["relationships"])
    check("base vide : 0 proposition ET nombre d'entites des deux types",
          lignes_vide == [] and "0 proposition" in rapport_vide
          and "ChangeProposal 0 entite(s) vivante(s)" in rapport_vide
          and "Vote 0 entite(s) vivante(s)" in rapport_vide, rapport_vide)

    check("echelle nommee : VOTE_POUR=+1, VOTE_CONTRE=-1 (decision owner D1, Q-vote-2457)",
          VOTE_POUR == 1 and VOTE_CONTRE == -1)
    check("echelle : '1', '+1', '1.0', 1 -> pour ; '-1' -> contre ; '0', '2', 'abc', vide, True -> hors echelle",
          valeur_echelle("1") == VOTE_POUR and valeur_echelle("+1") == VOTE_POUR
          and valeur_echelle("1.0") == VOTE_POUR and valeur_echelle(1) == VOTE_POUR
          and valeur_echelle("-1") == VOTE_CONTRE
          and valeur_echelle("0") is None and valeur_echelle("2") is None
          and valeur_echelle("abc") is None and valeur_echelle("") is None
          and valeur_echelle(True) is None and valeur_echelle(None) is None)

    # --- CLI
    with tempfile.TemporaryDirectory() as td:
        tdir = pathlib.Path(td)
        ecrire_sets(tdir, sets)

        rc, out, err = run_cli("sql", "--only", "columns")
        blocs, mauvais = lecteur().printed_statements(out)
        check("CLI sql --only columns (tsql) : code 0, un bloc qui passe la garde",
              rc == 0 and len(blocs) == 1 and not mauvais, (rc, mauvais))

        rc, out, err = run_cli("sql", "--only", "columns", "--dialect", "sqlite")
        blocs, mauvais = lecteur().printed_statements(out)
        check("CLI sql --only columns --dialect sqlite : code 0, un bloc qui passe la garde",
              rc == 0 and len(blocs) == 1 and not mauvais, (rc, mauvais))

        rc, out, err = run_cli("sql", "--dialect", "sqlite", "--columns-json", str(tdir / "columns.jsonl"))
        blocs, mauvais = lecteur().printed_statements(out)
        check("CLI sql --columns-json : code 0, deux blocs (types, attributes) qui passent la garde",
              rc == 0 and [n for n, _ in blocs] == ["types", "attributes"] and not mauvais,
              (rc, [n for n, _ in blocs], mauvais))

        rc, out, err = run_cli("sql", "--dialect", "sqlite", "--columns-json", str(tdir / "columns.jsonl"),
                               "--types-json", str(tdir / "types.jsonl"),
                               "--attributes-json", str(tdir / "attributes.jsonl"))
        blocs, mauvais = lecteur().printed_statements(out)
        check("CLI sql --types-json --attributes-json : code 0, deux blocs (values, relationships) qui passent la garde",
              rc == 0 and [n for n, _ in blocs] == ["values", "relationships"] and not mauvais,
              (rc, [n for n, _ in blocs], mauvais))

        rc, out, err = run_cli("sql", "--only", "values", "--columns-json", str(tdir / "columns.jsonl"),
                               "--types-json", str(tdir / "types.jsonl"),
                               "--attributes-json", str(tdir / "attributes.jsonl"))
        blocs, mauvais = lecteur().printed_statements(out)
        check("CLI sql --only values (tsql, defaut) : code 0, un bloc CONVERT(nvarchar(64), ...) qui passe la garde",
              rc == 0 and len(blocs) == 1 and not mauvais
              and "CONVERT(nvarchar(64), e.EntityGuid)" in out, (rc, err.strip()[:200]))

        rc, out, err = run_cli("sql", "--dialect", "sqlite", "--only", "values",
                               "--columns-json", str(tdir / "columns.jsonl"))
        check("CLI sql --only values sans --types-json : code 2, refus nomme types-json",
              rc == 2 and "types-json" in err, (rc, err.strip()[:160]))

        attrs_sans_path = tdir / "attributes-sans-reason.jsonl"
        ecrire_jsonl(attrs_sans_path, attrs_sans_reason)
        rc, out, err = run_cli("sql", "--dialect", "sqlite", "--only", "relationships",
                               "--columns-json", str(tdir / "columns.jsonl"),
                               "--types-json", str(tdir / "types.jsonl"),
                               "--attributes-json", str(attrs_sans_path))
        check("CLI champ exige absent du type pose : code 2, refus nomme Reason",
              rc == 2 and "Reason" in err and "ChangeProposal" in err, (rc, err.strip()[:160]))

        out_path = tdir / "propositions.jsonl"
        rc, out, err = run_cli("export", "--dir", str(tdir), "--out", str(out_path))
        raw = out_path.read_bytes() if out_path.exists() else b""
        check("CLI export : code 0, rapport avec les deux types et les comptes",
              rc == 0 and "ChangeProposal 6 entite(s) vivante(s)" in out
              and "Vote 25 entite(s) vivante(s)" in out and "lignes ecrites : 3" in out,
              (rc, err.strip()[:200]))
        check("CLI export : fichier UTF-8 sans BOM, LF seuls, une ligne JSON par proposition, termine par LF",
              not raw.startswith(b"\xef\xbb\xbf") and b"\r" not in raw and raw.endswith(b"\n")
              and len(raw.decode("utf-8").splitlines()) == 3,
              (len(raw), raw[:20]))
        lues = [json.loads(l) for l in raw.decode("utf-8").splitlines()] if raw else []
        check("CLI export : les 3 lignes relues portent les champs du contrat",
              [l.get("pk") for l in lues] == ["0", "1", "2"]
              and all("votes" in l and "state" in l and "proposal_id" in l for l in lues),
              [l.get("pk") for l in lues])

        rc, out, err = run_cli("export", "--dir", str(tdir), "--out", str(tdir / "values.jsonl"))
        check("CLI export --out sur une entree : code 2, refus (l'ecraserait)",
              rc == 2 and "ecraserait" in err, (rc, err.strip()[:160]))

        vide_dir = tdir / "vide"
        vide_dir.mkdir()
        ecrire_sets(vide_dir, sets_vide)
        out_vide = tdir / "vide-propositions.jsonl"
        rc, out, err = run_cli("export", "--dir", str(vide_dir), "--out", str(out_vide))
        check("CLI export base vide : code 0, fichier vide, rapport « 0 proposition » + entites des deux types",
              rc == 0 and out_vide.exists() and out_vide.read_bytes() == b""
              and "0 proposition" in out and "ChangeProposal 0 entite(s) vivante(s)" in out
              and "Vote 0 entite(s) vivante(s)" in out, (rc, out[-200:], err.strip()[:200]))
        check("CLI export base vide : « ecarts : aucun » en tete du rapport",
              out.splitlines()[1] == "  ecarts : aucun", out[:200])

        (vide_dir / "types.jsonl").unlink()
        rc, out, err = run_cli("export", "--dir", str(vide_dir), "--out", str(tdir / "x.jsonl"))
        check("CLI export sans types.jsonl : code 2, refus nomme types.jsonl",
              rc == 2 and "types.jsonl" in err, (rc, err.strip()[:160]))

        sans_reason_dir = tdir / "sans-reason"
        sans_reason_dir.mkdir()
        ecrire_sets(sans_reason_dir, dict(sets, values=vals_sans_reason))
        jamais = tdir / "jamais.jsonl"
        rc, out, err = run_cli("export", "--dir", str(sans_reason_dir), "--out", str(jamais))
        check("CLI export avec un champ exige manquant : code 2, refus nomme Reason, rien d'ecrit",
              rc == 2 and "Reason" in err and not jamais.exists(), (rc, err.strip()[:160]))

        # --- revue du 20/12 sur #2649 (P3-3) : deux refus nommes sortaient 1, sans prefixe
        sous_absent = tdir / "absent" / "p.jsonl"
        rc, out, err = run_cli("export", "--dir", str(tdir), "--out", str(sous_absent))
        check("CLI export --out sous un repertoire absent : code 2, refus nomme (repertoire parent introuvable),"
              " rien d'ecrit",
              rc == 2 and err.startswith("REFUS: ") and "repertoire parent introuvable" in err
              and not sous_absent.parent.exists(), (rc, err.strip()[:160]))
        invalide_dir = tdir / "invalide"
        invalide_dir.mkdir()
        ecrire_sets(invalide_dir, sets)
        with open(invalide_dir / "values.jsonl", "a", encoding="utf-8", newline="\n") as fh:
            fh.write('{"entity_id": 1, "attribute_name":\n')
        jamais_invalide = invalide_dir / "p.jsonl"
        rc, out, err = run_cli("export", "--dir", str(invalide_dir), "--out", str(jamais_invalide))
        check("CLI export avec une ligne JSON invalide dans values.jsonl : code 2, refus nomme (JSON invalide,"
              " ligne pointee), rien d'ecrit",
              rc == 2 and err.startswith("REFUS: ") and "JSON invalide" in err
              and ":%d :" % (len(sets["values"]) + 1) in err and not jamais_invalide.exists(), (rc, err.strip()[:160]))

        # --- P24-144 : sans --out, le fichier va dans --dir ; un rowset UTF-16 est un refus nomme
        defaut_dir = tdir / "defaut"
        defaut_dir.mkdir()
        ecrire_sets(defaut_dir, sets)
        ailleurs = tdir / "ailleurs"
        ailleurs.mkdir()
        attendu = defaut_dir / "propositions.jsonl"
        rc, out, err = run_cli("export", "--dir", str(defaut_dir), cwd=str(ailleurs))
        check("CLI export sans --out, lance d'un autre repertoire : code 0, le fichier est DANS --dir"
              " (propositions.jsonl), le repertoire courant reste vide, et le rapport en donne le chemin",
              rc == 0 and attendu.is_file() and not list(ailleurs.iterdir())
              and ("ecrit : %s (3 ligne(s))" % attendu) in out, (rc, out[-200:], err.strip()[:200]))
        utf16_dir = tdir / "utf16"
        utf16_dir.mkdir()
        ecrire_sets(utf16_dir, sets)
        brut16 = (utf16_dir / "values.jsonl").read_bytes().decode("utf-8")
        (utf16_dir / "values.jsonl").write_bytes(b"\xff\xfe" + brut16.replace("\n", "\r\n").encode("utf-16-le"))
        rc, out, err = run_cli("export", "--dir", str(utf16_dir), "--out", str(utf16_dir / "p.jsonl"))
        check("CLI export avec un rowset en UTF-16 (Out-File et > sous PowerShell 5.1) : code 2, REFUS qui nomme"
              " l'encodage, aucune trace Python, rien d'ecrit",
              rc == 2 and err.startswith("REFUS: ") and "UTF-16 LE" in err and "Traceback" not in err
              and not (utf16_dir / "p.jsonl").exists(), (rc, err.strip()[:200]))

    failed = [c for c in checks if not c[1]]
    for label, ok, detail in checks:
        print("%s %s%s" % ("[OK]  " if ok else "[ROUGE]", label,
                           ("  (" + str(detail) + ")") if detail and not ok else ""))
    print("")
    print("AUTOTEST: %s (%d controles, %d rouges)"
          % ("PASS" if not failed else "FAIL", len(checks), len(failed)))
    return 0 if not failed else 1


# ---------------------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p_sql = sub.add_parser("sql", help="imprimer les SELECT")
    p_sql.add_argument("--only", choices=("columns",) + QUERIES)
    p_sql.add_argument("--dialect", choices=DIALECTES, default="tsql")
    p_sql.add_argument("--columns-json")
    p_sql.add_argument("--types-json")
    p_sql.add_argument("--attributes-json")
    p_exp = sub.add_parser("export", help="ecrire propositions.jsonl depuis les rowset JSONL")
    p_exp.add_argument("--dir", required=True)
    p_exp.add_argument("--out", help="chemin du fichier a ecrire ; par defaut, propositions.jsonl DANS --dir")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.cmd == "sql":
        try:
            columns = one_select("columns", query_columns(args.dialect))
            if args.only == "columns":
                print("-- columns")
                print(columns + ";")
                return 0
            if not args.columns_json:
                print("-- columns")
                print(columns + ";")
                print("", file=sys.stderr)
                print("-- les autres requetes demandent --columns-json (la sortie de `sql --only columns`,"
                      " une ligne JSON par ligne ci-dessus)", file=sys.stderr)
                return 2
            seen = columns_by_table(read_jsonl(pathlib.Path(args.columns_json)))
            if args.only is None:
                noms = (["values", "relationships"] if (args.types_json and args.attributes_json)
                        else ["types", "attributes"])
            else:
                noms = [args.only]
            types_rows = read_jsonl(pathlib.Path(args.types_json)) if args.types_json else None
            attributes_rows = read_jsonl(pathlib.Path(args.attributes_json)) if args.attributes_json else None
            if any(n in ("values", "relationships") for n in noms) and (types_rows is None or attributes_rows is None):
                raise Refusal("les requetes values et relationships demandent --types-json et --attributes-json"
                              " (les sorties de `sql --columns-json <columns.jsonl>`)")
            emitted = emit(noms, seen, args.dialect, types_rows, attributes_rows)
        except Refusal as exc:
            print("REFUS: %s" % exc, file=sys.stderr)
            return 2
        except OSError as exc:
            print("ERREUR entree : %s" % exc, file=sys.stderr)
            return 1
        for name, sql in emitted:
            print("-- %s" % name)
            print(sql + ";")
            print("")
        return 0

    if args.cmd == "export":
        try:
            lignes, rapport = exporter_dossier(args.dir, args.out)
        except Refusal as exc:
            print("REFUS: %s" % exc, file=sys.stderr)
            return 2
        except OSError as exc:
            print("ERREUR : %s" % exc, file=sys.stderr)
            return 1
        print(rapport)
        print("  ecrit : %s (%d ligne(s))" % (chemin_sortie(args.dir, args.out), len(lignes)))
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
