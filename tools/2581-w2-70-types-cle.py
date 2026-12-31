#!/usr/bin/env python3
"""The key fields W2-70 declares in 2sxc application 60 (#2581): dry run, pose, rollback.

Three keyed exports meet three content types, and on the served base (measured
2026-12-28, read only) no type declares its key:

  export      type       key            what the base holds
  fallacies   Fallacy    Pk             14 living fields, none named Pk (1 013 entities)
  virtues     Virtue     Pk             NO type of that name anywhere in the base
  scenarii    Scenario   ScenarioGuid   9 living fields, none named ScenarioGuid (0 entity)

The importer drops an element the type does not declare without a word (import plan
P23-60, section 6). So each type must declare its key before its own import -- and the
rest of its export: the import plan's gate reads `export_elements_absent_from_type = []`
(its table, l. 182 : "un element du fichier sera perdu sans message"), and its point 8
(l. 231) says "meme regle pour `Virtue` et `Scenario` avant leur propre import".
Measured on the schema document and on the committed exports (tools/136-p23-60-counts.py
reads them): the Fallacy export carries 15 elements (since P24-204, 2026-12-31, it writes
`Order` too) and the type declares the 14 others, so its key alone is missing; the
Scenario export (since #2771, P24-191, merged
2026-12-29) carries 9 and the type of 2021 declares 7 of them (its nine fields: Title,
Category, Subcategory, Original, Smooth talker, Drawer, Context, Issue, Suggestion);
Virtue does not exist. The gesture is 9 rows in ONE transaction -- 1
`TsDynDataTransaction`, 1 `TsDynDataContentType`, 7 `TsDynDataAttribute` -- AND ONE
RENAME of an existing row (D3, the coordination's decision of 2026-12-29): the field
`Smooth talker` of `Scenario` becomes `SmoothTalker`, the spelling the exporter writes
(a name of an XML element cannot carry a space). That rename is the only write of the
pose lot that is not an INSERT; the rollback lot gives the row its old name back:

  Fallacy    + Pk                        String, no title, order MAX(SortOrder) + 1
  Scenario   + ScenarioGuid              String, no title, order MAX(SortOrder) + 1
  Virtue     NEW, with the five elements its export carries, typed as Fallacy types its
             own: Name (String, title), Description, Example (String), Parent (Entity),
             Pk (String)

The plan for `Scenario` is its KEY ALONE: the coordination's decision (the review of
2026-12-28, D2 = (a)) -- until #2771 the export spoke another language (Name,
Description, Example, Parent) and lost three columns over the 167 scenarios; adding
those four would have opened the import plan to an incomplete export, so the EXPORT
changed instead (P24-191). It now speaks the type's language but for one spelling: the
exporter writes `SmoothTalker`, the type of 2021 declares `Smooth talker` (with a
space). So `Scenario` receives `ScenarioGuid` and nothing else, AND its field
`Smooth talker` is RENAMED `SmoothTalker` (D3) -- the eighth element its export carries
and its type did not declare. After the gesture, the THREE types declare EVERY element
of their export: the rule is strict for all of them, and the comparator says so.

The rename is written like the entities' convention (588 rows of the base were modified
in place that way: `TransModifiedId` = the transaction of the gesture). That form is
DERIVED, not measured: no attribute of this base has ever been renamed by 2sxc itself
(0 of 1 907 rows ever carried a `TransModifiedId`). What the rename touches is
measured (2026-12-29, read only): ONE attribute of the application carries that name
(id 1954, `String`, order 4, not a title, never modified), it carries NO value and NO
relationship, its single attached metadata entity is attached by its IDENTITY and not
by its name, and the new name is free. Nothing is lost by the rename.

One choice of the plan is the lane's, not the coordination's, and is published as such in
the dry run: the GUID StaticName of the created type (eleven of the eleven content types
2sxc created in this application carry one; the 2sxc system types and the two types
#2580 posed in SQL carry a readable name instead).

The two EXISTING type rows are not written: their field list alone grows. That is the
measured shape of a field 2sxc itself adds to a type in this base (App-Resources gained
five fields between transactions 734 and 750: a row in TsDynDataAttribute, the type row
untouched).

  plan                              the 9 rows and the two T-SQL lots. No base, no
                                    connection string.
  inventaire  --config C --dir D    READ ONLY: counters, identity seeds, triggers, the
                                    rows of the three types the plan touches, the
                                    metadata under the fields of the application, the
                                    schema document of the P23-69 reader written into D,
                                    and the two lots COMPILED by the server under
                                    SET NOEXEC ON (nothing executed).
  repetition  --config C --dir D    THE DRY RUN ON THE BASE, ALWAYS ROLLED BACK. In one
                                    transaction: the pose lot, the document, the rollback
                                    lot, the document again. Outside: the document and the
                                    counters must equal the ones read before.
  comparer    --avant A --apres B   OFFLINE: the two documents differ on the fields the
                                    plan appends, on ONE renamed field (a field before, a
                                    field after: same type, same order, a new name) and on
                                    ONE new type, Virtue; every other type is unchanged
                                    field by field. Criterion 3 of the issue, per export:
                                    the THREE types declare EVERY element of their export
                                    (strict -- the rule the import plan's gate reads).
  retour-arriere --config C         what the rollback lot would delete; compiles it under
    [--dir D --avant A]             SET NOEXEC ON. With `--feu-vert REF --appliquer`, and
                                    `--dir D` REQUIRED: compiles the lot, executes it in one
                                    transaction, then reads the document after it (the
                                    verdict is read on a document, never on the lot's own
                                    report). It refuses a pose whose transaction does not
                                    carry this tool's mark (`p2581-w2-70-`), and any pose
                                    whose rows carry a value, a relationship, an entity, a
                                    history row or metadata. It gives the renamed field its
                                    old name back and sets its `TransModifiedId` to NULL
                                    again -- the state measured before the gesture, and
                                    only if the row is still the one the pose renamed.
  pose --config C --dir D --feu-vert REF --appliquer
                                    the gesture, for the operator holding the named
                                    green light: a rolled-back rehearsal first, then the
                                    committed lot.

WHAT A ROLLED-BACK REHEARSAL LEAVES. Nothing persists -- except the identity seeds: one
rehearsal consumes 1 type id, 7 attribute ids and 1 transaction id.

WHAT IT DOES NOT ESTABLISH. Whether the 2sxc application state sees a type written in SQL
without a cache purge (a rolled-back rehearsal cannot show it; the two types posed by
#2580 carried 0 entity when this was written). Whether `Virtue.Parent` must be restricted
to `Virtue`: a row carries `Entity` and nothing else. What the absence of field-settings
metadata means: the fields 2sxc created carry some (144 entities under 73 fields, target
type 2), the 14 fields posed by #2580 none, and these 7 would carry none either.

THE DOCUMENT IS THE READER'S (tools/2457-p23-69-app60-schema.py), read through the harness
and the statement guards of tools/2580-types-proposition-vote.py. Neither is rewritten
here. The PARSER of that tool is not reused: it reads a field name as one word, so a name
with a space (`Smooth talker`, on Scenario) drops it and the four fields that follow out
of their type. This tool reads the document structurally: after a header announcing N
living fields, the N next lines are the fields.

THE CONNECTION STRING is read from the `web.config` given to `--config`, handed to the
child process through its environment, never printed, never written; an error message is
masked with it. Every read runs under READ UNCOMMITTED and is rolled back. `DB_NAME()`
is printed; the server is not.

EXIT CODES. 0 the mode measured what it says; 1 a comparison or a control is red; a
refusal exits with its reason. The T-SQL lots are played by SQL Server only: the
self-test plays none of them (no server needed offline).
"""
import argparse
import contextlib
import copy
import datetime
import difflib
import hashlib
import importlib.util
import io
import json
import pathlib
import re
import sys
import tempfile

APP_ID = 60
MODELE = "2580-types-proposition-vote.py"
LECTEUR = "2457-p23-69-app60-schema.py"
COMPTES = "136-p23-60-counts.py"
PREFIXE = "p2581-w2-70-"
# Measured 2026-12-28 on the served base (INFORMATION_SCHEMA.COLUMNS, read only):
# TsDynDataTransaction.User nvarchar(255); TsDynDataContentType.StaticName and Name
# nvarchar(150); TsDynDataAttribute.StaticName and Type nvarchar(50) NOT NULL.
LONGUEUR_MARQUE = 255

# The elements that are not a String: the exporter writes a Guid for a parent (read in
# the committed XML, `<Parent>`). Every other element is a String. This table is read by
# the fields of the type the pose CREATES and by the door of the plan (the other
# elements of an existing export), so a change of it shows in the SQL the pose writes.
ELEMENTS = {"Parent": "Entity"}

# The two EXISTING types, located by Name (their StaticName is a GUID): the key each
# export carries, then the OTHER elements of that export the type does not declare
# (measured 2026-12-28 on the schema document: Fallacy declares its four, Scenario none),
# in the order the exporter writes them. (type name, key element, other elements)
#
# Each existing type receives its KEY ALONE. For Fallacy that is the whole of its export
# (the type of 2021 declares the thirteen others). For Scenario the coordination decided
# so on 2026-12-28 (D2 = (a)): the export speaks another language and loses three columns
# over the 167 scenarios, so nothing but its key is posed -- the export changes instead
# (P24-191). A key-only plan is `()` here; the list stays the door for a later plan.
EXISTANTS = (("Fallacy", "Pk", ()),
             ("Scenario", "ScenarioGuid", ()))
CLE_TYPE = "String"

# The RENAMES the gesture writes in place (D3, the coordination's decision of 2026-12-29):
# one existing field of an existing type. The exporter writes `SmoothTalker`; the type of
# 2021 declares `Smooth talker` (with a space), and a name of an XML element cannot carry
# a space -- the import would lose the element without a word. Measured 2026-12-29 on the
# served base (read only): ONE attribute of the application 60 carries that name (id 1954,
# `String`, order 4, not a title, never modified), it carries NO value and NO
# relationship, its single attached metadata entity is attached by its IDENTITY and not by
# its name, and the new name is free. The row is found by its type, its name and its
# state -- never by a pinned identity -- so the lot stays true on another base.
# (type name, old name, new name)
RENOMMAGES = (("Scenario", "Smooth talker", "SmoothTalker"),)

# AFTER the pose, the THREE types declare EVERY element of their export: the key the lot
# poses, the field the lot renames, and the fields the type of 2021 already declared. The
# rule is therefore strict for all of them -- one element left out and the import loses it
# without a word (the import plan's own gate, `export_elements_absent_from_type = []`,
# P23-60 l. 182). The pinned list of the absents of `Scenario` (`SmoothTalker`, the only
# spelling between the export and the type) is GONE with the rename: the rename replaces
# it, and the comparator reads it field by field (a field before, a field after: same
# type, same order, a new name).


def type_element(nom):
    """The 2sxc type of an element of an export."""
    return ELEMENTS.get(nom, CLE_TYPE)


def ajouts_de(nom):
    """(name, 2sxc type, is title) appended to the EXISTING type `nom`: its key first,
    then the other elements of its export. No title: the title of a type stays its own."""
    trouve = next(((c, a) for n, c, a in EXISTANTS if n.casefold() == (nom or "").casefold()), None)
    if trouve is None:
        return []
    return [(trouve[0], CLE_TYPE, False)] + [(n, type_element(n), False) for n in trouve[1]]


def renommages_de(nom):
    """The renames the gesture writes on the EXISTING type `nom`: [(old name, new name)...],
    in the order RENOMMAGES declares them."""
    return [(ancien, nouveau) for t, ancien, nouveau in RENOMMAGES if t.casefold() == (nom or "").casefold()]


def _rang_existant(nom):
    """The rank of `nom` among EXISTANTS (1-based: the number of its @n, @k, @ct and @o
    parameters), or None. A rename names an EXISTING type or it is not a rename."""
    return next((i for i, (n, _c, _a) in enumerate(EXISTANTS, 1) if n.casefold() == (nom or "").casefold()), None)


# The type the pose creates, with the five elements the virtues export carries, typed as
# Fallacy types its own. Field order is the SortOrder, from 0; (name, 2sxc type, is title).
# StaticName: a GUID pinned here. Measured 2026-12-28: the eleven content types 2sxc
# created in this application carry a GUID there (column default newid()); only the two
# system types and the two types #2580 posed in SQL carry a readable name; the type is
# looked up by StaticName or by Name (import plan, l. 250); type metadata attaches by
# KeyGuid (858 of 864 rows, the 6 others to no key; 0 by KeyString).
VIRTUE = {
    "StaticName": "9464c618-6e42-4907-b089-cb6260732a85",
    "Name": "Virtue",
    "Fields": (("Name", type_element("Name"), True),
               ("Description", type_element("Description"), False),
               ("Example", type_element("Example"), False),
               ("Parent", type_element("Parent"), False),
               ("Pk", type_element("Pk"), False)),
}
N_CHAMPS = sum(len(ajouts_de(nom)) for nom, _c, _a in EXISTANTS) + len(VIRTUE["Fields"])
# The rows the pose writes: the transaction, the type it creates, the fields it appends --
# and the row it RENAMES (a row that already exists: it is written, not created).
N_LIGNES = 1 + 1 + N_CHAMPS + len(RENOMMAGES)

# Every table.column the two lots and their guards name. A missing one refuses BEFORE any
# write: a lot that would not compile must not be discovered in the middle of a transaction.
COLONNES_LOTS = (
    ("TsDynDataTransaction", "TransactionId"), ("TsDynDataTransaction", "Timestamp"),
    ("TsDynDataTransaction", "User"),
    ("TsDynDataContentType", "ContentTypeId"), ("TsDynDataContentType", "StaticName"),
    ("TsDynDataContentType", "Name"), ("TsDynDataContentType", "Scope"),
    ("TsDynDataContentType", "AppId"), ("TsDynDataContentType", "IsGlobal"),
    ("TsDynDataContentType", "TransCreatedId"), ("TsDynDataContentType", "TransModifiedId"),
    ("TsDynDataContentType", "TransDeletedId"),
    ("TsDynDataAttribute", "AttributeId"), ("TsDynDataAttribute", "StaticName"),
    ("TsDynDataAttribute", "Type"), ("TsDynDataAttribute", "ContentTypeId"),
    ("TsDynDataAttribute", "SortOrder"), ("TsDynDataAttribute", "IsTitle"),
    ("TsDynDataAttribute", "TransCreatedId"), ("TsDynDataAttribute", "TransModifiedId"),
    ("TsDynDataAttribute", "TransDeletedId"),
    ("TsDynDataEntity", "ContentTypeId"), ("TsDynDataEntity", "AppId"), ("TsDynDataEntity", "TransDeletedId"),
    ("TsDynDataEntity", "TargetTypeId"), ("TsDynDataEntity", "KeyNumber"), ("TsDynDataEntity", "KeyGuid"),
    ("TsDynDataValue", "AttributeId"), ("TsDynDataRelationship", "AttributeId"),
    ("TsDynDataHistory", "TransactionId"), ("TsDynDataHistory", "SourceTable"),
    ("TsDynDataHistory", "SourceId"),
)


TABLES_INVENTAIRE = tuple(sorted({t for t, _c in COLONNES_LOTS} | {"TsDynDataAttributeType"}))
# The counters a pose is allowed to move, and by how much. The others must hold.
DELTA_COMPTEURS = {"n_types": 1, "n_attributes": N_CHAMPS, "n_transactions": 1}

# Witness of the provenance guard of the rollback lot (P23-99): the text as the server
# reads it.
GARDE_PROVENANCE = ("IF NOT EXISTS (SELECT 1 FROM TsDynDataTransaction WHERE TransactionId = @tx1 AND "
                    "LEFT([User], LEN(@pre)) = @pre) THROW 52207, ")

COMMANDE_RETOUR = ("python -I tools/%s retour-arriere --config <web.config> --dir <dossier> --feu-vert <source> "
                   "--appliquer")
# What the inventory prints when the server compiled both lots under SET NOEXEC ON.
COMPILATION_OK = "les deux lots compiles par le serveur (SET NOEXEC ON), rien execute"

# The reader's own format strings (tools/2457-p23-69-app60-schema.py, build_report).
_RE_ENTETE = re.compile(
    r"^-- (.+) \(id (\d+), statique (.*)\) : (\d+) champ\(s\) vivant\(s\), (\d+) entite\(s\) vivante\(s\)$")
# STRUCTURAL. `%-24s` pads a name shorter than 24 and leaves a longer one whole: both
# `Smooth talker` and `RuleMemoCardFileNamePrefix` are read here.
_RE_CHAMP = re.compile(
    r"^   (\S.*?)\s+(Boolean|Custom|DateTime|Empty|Entity|Hyperlink|Number|String)\s+ordre (-?\d+) ?(.*)$")
_RE_TETE = re.compile(
    r"^== types de l'application \d+ : (\d+) vivant\(s\), (\d+) supprime\(s\) ecarte\(s\) ==$")
_LIGNE_TETE = "== types : en-tete =="


# ------------------------------------------------------------------ the reused tools
_CACHE = {}


def _charger(nom, alias):
    if alias not in _CACHE:
        chemin = pathlib.Path(__file__).resolve().parent / nom
        if not chemin.is_file():
            raise SystemExit("outil introuvable : " + str(chemin))
        spec = importlib.util.spec_from_file_location(alias, chemin)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _CACHE[alias] = module
    return _CACHE[alias]


def modele():
    """tools/2580-types-proposition-vote.py: the harness, the statement guards, the document
    functions and the compile pre-flight, as they are."""
    return _charger(MODELE, "modele_2580")


def charger_lecteur():
    return _charger(LECTEUR, "lecteur_p2369")


def charger_comptes():
    return _charger(COMPTES, "comptes_p2360")


def exports():
    """The three keyed exports of the counts instrument, read OFFLINE from the committed
    XML: per export, its type, its key element, and every element it carries (the identity
    elements Guid and Language excluded). -> {export: {...}}"""
    if "exports" not in _CACHE:
        comptes = charger_comptes()
        out = {}
        for nom, conf in comptes.KEYED_TAXONOMIES.items():
            items = comptes.read_blocks(conf["xml"], conf["type"])
            tags = {tag for blocks in items.values() for block in blocks.values() for tag in block}
            out[nom] = {"type": conf["type"], "cle": conf["element"],
                        "elements": sorted(tags - set(comptes.IDENTITY_ELEMENTS)), "n_entites": len(items)}
        _CACHE["exports"] = out
    return _CACHE["exports"]


def empreintes():
    """sha256 of the four tools that produced a document."""
    out = {}
    for nom in (pathlib.Path(__file__).name, MODELE, LECTEUR, COMPTES):
        out[nom] = hashlib.sha256((pathlib.Path(__file__).resolve().parent / nom).read_bytes()).hexdigest()
    return out


def horloge():
    return modele().horloge()


def garde_marque(marque):
    """A pose writes ONE transaction row, and its mark is what tells the rollback lot that
    the rows are ITS OWN pose (P23-99): the mark must begin with this tool's prefix, and
    must fit the column (measured: nvarchar(255)). `main` refuses before a base is looked
    for."""
    if not marque.startswith(PREFIXE):
        raise SystemExit("REFUS: la marque d une pose doit commencer par %s -- le retour arriere ne supprime qu une "
                         "transaction ainsi marquee : %r" % (PREFIXE, marque))
    if len(marque) > LONGUEUR_MARQUE:
        raise SystemExit("REFUS: la marque de pose depasse %d caracteres, la longueur mesuree de la colonne User : "
                         "%d" % (LONGUEUR_MARQUE, len(marque)))


# ------------------------------------------------------------------ the plan, the lots
def lignes_plan(marque):
    """The rows as they will stand once posed (ids are named, not guessed)."""
    def attribut(type_nom, nom, typ, ordre, titre):
        return {"table": "TsDynDataAttribute", "AttributeId": "<identite>", "StaticName": nom, "Type": typ,
                "ContentTypeId": type_nom, "SortOrder": ordre, "IsTitle": titre, "TransCreatedId": "<transaction>",
                "Guid": None, "SysSettings": None, "TransModifiedId": None, "TransDeletedId": None}

    lignes = [{"table": "TsDynDataTransaction", "Timestamp": "<a l execution>", "User": marque}]
    # The renamed rows: they EXIST (the row is written, not created); the plan says which
    # row and what it becomes.
    for nom, ancien, nouveau in RENOMMAGES:
        lignes.append({"table": "TsDynDataAttribute", "AttributeId": "<identite existante>", "StaticName": nouveau,
                       "Type": CLE_TYPE, "ContentTypeId": "<type %s>" % nom, "SortOrder": "<inchange>",
                       "IsTitle": False, "TransCreatedId": "<transaction de creation d origine>", "Guid": None,
                       "SysSettings": None, "TransModifiedId": "<transaction>", "TransDeletedId": None,
                       "renommage_de": ancien})
    for nom, _cle, _autres in EXISTANTS:
        for k, (n, typ, titre) in enumerate(ajouts_de(nom)):
            lignes.append(attribut("<type %s>" % nom, n, typ,
                                   "<premier ordre libre>" if k == 0 else "<premier ordre libre> + %d" % k, titre))
    lignes.append({"table": "TsDynDataContentType", "ContentTypeId": "<identite>",
                   "StaticName": VIRTUE["StaticName"], "Name": VIRTUE["Name"], "Scope": "Default",
                   "TransCreatedId": "<transaction>", "AppId": APP_ID, "IsGlobal": False,
                   "InheritContentTypeId": None, "Json": None, "SysSettings": None,
                   "TransModifiedId": None, "TransDeletedId": None})
    for k, (nom, typ, titre) in enumerate(VIRTUE["Fields"]):
        lignes.append(attribut("<type %s>" % VIRTUE["Name"], nom, typ, k, titre))
    return lignes


def parametres_noms():
    """Every value of the plan that LOCATES: the application, the two existing types by
    Name, their key, the type to create, and the two names of each rename. The other
    elements appended to a type are literals in the text (see `_literal`)."""
    params = {"@app": APP_ID}
    for i, (nom, cle, _autres) in enumerate(EXISTANTS, 1):
        params["@n%d" % i] = nom
        params["@k%d" % i] = cle
    params["@sv"] = VIRTUE["StaticName"]
    params["@nv"] = VIRTUE["Name"]
    for k, (_nom, ancien, nouveau) in enumerate(RENOMMAGES, 1):
        params["@ra%d" % k] = ancien
        params["@rn%d" % k] = nouveau
    return params


def noms_renommes():
    """Every new name of the plan: the names the pose WRITES on a row it did not create."""
    return {nouveau for _t, _a, nouveau in RENOMMAGES}


def _literal(nom):
    """A field name of the plan, written in the text of a lot. Names are literals, not
    parameters: a parameter holding `Name` would be refused by the step guard, since
    `Name` is a column of the text."""
    return "N'%s'" % nom


def _codes_throw(debut):
    """THROW codes, each used once, none carrying the application number as a substring
    (the step guard refuses a parameter value found in the text: `60` would collide)."""
    return (c for c in range(debut, debut + 99) if str(APP_ID) not in str(c))


def lot_pose(marque, instant=None):
    """ONE batch: guards, 1 transaction, the RENAME of one existing field (the only write
    here that is not an INSERT: guards, UPDATE, re-read), the fields appended to the two
    existing types (their rows untouched), 1 type with its five fields, then EVERY row
    read back as planned. Returns (sql, params). No value that LOCATES is a literal in
    the text: they are parameters."""
    params = parametres_noms()
    params["@ts"] = instant or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    params["@user"] = marque
    codes = _codes_throw(51201)
    l = ["DECLARE @tx int, @ct1 int, @ct2 int, @ctv int, @o1 int, @o2 int, @n int%s;"
         % "".join(", @rid%d int" % k for k in range(1, len(RENOMMAGES) + 1)),
         "IF EXISTS (SELECT 1 FROM TsDynDataContentType WHERE AppId = @app AND (StaticName = @sv OR Name = @nv)) "
         "THROW %d, 'le type a creer existe deja dans cette application : rien ecrit', 1;" % next(codes)]
    for i, (nom, cle, _autres) in enumerate(EXISTANTS, 1):
        l += [
            "IF (SELECT COUNT(*) FROM TsDynDataContentType WHERE AppId = @app AND Name = @n%d) <> 1 "
            "THROW %d, 'le type numero %d n est pas unique par son nom dans cette application : rien devine', 1;"
            % (i, next(codes), i),
            "SELECT @ct%d = ContentTypeId FROM TsDynDataContentType WHERE AppId = @app AND Name = @n%d;" % (i, i),
            "IF EXISTS (SELECT 1 FROM TsDynDataContentType WHERE ContentTypeId = @ct%d AND TransDeletedId IS NOT NULL) "
            "THROW %d, 'le type numero %d est supprime : rien ecrit', 1;" % (i, next(codes), i),
        ]
        # living or deleted: a deleted field of that name would be revived by nothing, and
        # the order it holds is taken.
        for nom_champ, _t, _x in ajouts_de(nom):
            if nom_champ == cle:
                l.append("IF EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = @k%d) "
                         "THROW %d, 'le type numero %d porte deja un champ du nom de sa cle : rien ecrit', 1;"
                         % (i, i, next(codes), i))
            else:
                l.append("IF EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = %s) "
                         "THROW %d, 'le type numero %d porte deja un champ du nom d un element de son export : rien "
                         "ecrit', 1;" % (i, _literal(nom_champ), next(codes), i))
        # APPENDED after the last row the type holds, living or deleted.
        l += ["SELECT @o%d = MAX(SortOrder) + 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d;" % (i, i),
              "IF @o%d IS NULL SET @o%d = 0;" % (i, i)]
    l += [
        "INSERT INTO TsDynDataTransaction ([Timestamp], [User]) VALUES (@ts, @user);",
        "IF @@ROWCOUNT <> 1 THROW %d, 'transaction non creee', 1;" % next(codes),
        "SET @tx = CAST(SCOPE_IDENTITY() AS int);",
        "IF @tx IS NULL THROW %d, 'identite de la transaction introuvable', 1;" % next(codes),
    ]
    l += _lot_renommages_pose(codes)
    for i, (nom, cle, _autres) in enumerate(EXISTANTS, 1):
        for k, (nom_champ, typ, _titre) in enumerate(ajouts_de(nom)):
            valeur = "@k%d" % i if nom_champ == cle else _literal(nom_champ)
            l.append("INSERT INTO TsDynDataAttribute (StaticName, Type, TransCreatedId, ContentTypeId, SortOrder, "
                     "IsTitle) VALUES (%s, N'%s', @tx, @ct%d, @o%d + %d, 0);" % (valeur, typ, i, i, k))
    l += [
        "INSERT INTO TsDynDataContentType (StaticName, Name, Scope, TransCreatedId, AppId, IsGlobal) "
        "VALUES (@sv, @nv, N'Default', @tx, @app, 0);",
        "IF @@ROWCOUNT <> 1 THROW %d, 'type a creer non cree', 1;" % next(codes),
        "SET @ctv = CAST(SCOPE_IDENTITY() AS int);",
        "IF @ctv IS NULL THROW %d, 'identite du type cree introuvable', 1;" % next(codes),
    ]
    for k, (nom, typ, titre) in enumerate(VIRTUE["Fields"]):
        # `Pk` is the value of @k1: written as that parameter, like the key of Fallacy.
        valeur = "@k1" if nom == EXISTANTS[0][1] else _literal(nom)
        l.append("INSERT INTO TsDynDataAttribute (StaticName, Type, TransCreatedId, ContentTypeId, SortOrder, "
                 "IsTitle) VALUES (%s, N'%s', @tx, @ctv, %d, %d);" % (valeur, typ, k, 1 if titre else 0))
    # EVERY row read back as planned: name, type, order, title, creator, alive. A row the
    # server wrote otherwise than the plan says stops the batch here, not at the comparator.
    for i, (nom, cle, _autres) in enumerate(EXISTANTS, 1):
        for k, (nom_champ, typ, titre) in enumerate(ajouts_de(nom)):
            valeur = "@k%d" % i if nom_champ == cle else _literal(nom_champ)
            l.append("IF NOT EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = %s "
                     "AND Type = N'%s' AND SortOrder = @o%d + %d AND IsTitle = %d AND TransCreatedId = @tx "
                     "AND TransDeletedId IS NULL) THROW %d, 'un champ du type numero %d n est pas ecrit comme prevu', 1;"
                     % (i, valeur, typ, i, k, 1 if titre else 0, next(codes), i))
    for k, (nom, typ, titre) in enumerate(VIRTUE["Fields"]):
        valeur = "@k1" if nom == EXISTANTS[0][1] else _literal(nom)
        l.append("IF NOT EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ctv AND StaticName = %s "
                 "AND Type = N'%s' AND SortOrder = %d AND IsTitle = %d AND TransCreatedId = @tx "
                 "AND TransDeletedId IS NULL) THROW %d, 'un champ du type cree n est pas ecrit comme prevu', 1;"
                 % (valeur, typ, k, 1 if titre else 0, next(codes)))
    l += [
        "IF NOT EXISTS (SELECT 1 FROM TsDynDataContentType WHERE ContentTypeId = @ctv AND StaticName = @sv "
        "AND Name = @nv AND Scope = N'Default' AND AppId = @app AND IsGlobal = 0 AND TransCreatedId = @tx "
        "AND TransDeletedId IS NULL) THROW %d, 'le type cree n est pas ecrit comme prevu', 1;" % next(codes),
        "SELECT @n = COUNT(*) FROM TsDynDataAttribute WHERE TransCreatedId = @tx "
        "AND ContentTypeId IN (@ct1, @ct2, @ctv) AND TransDeletedId IS NULL;",
        "IF @n <> %d THROW %d, 'nombre de champs ecrits inattendu', 1;" % (N_CHAMPS, next(codes)),
        "SELECT @tx AS TransactionId, @ct1 AS Type1Id, @ct2 AS Type2Id, @ctv AS CreatedTypeId, @o1 AS Order1, "
        "@o2 AS Order2, @n AS Attributes, (SELECT COUNT(DISTINCT AttributeId) FROM TsDynDataAttribute "
        "WHERE TransCreatedId = @tx) AS DistinctAttributeIds%s;"
        % "".join(", @rid%d AS Renamed%dAttributeId" % (k, k) for k in range(1, len(RENOMMAGES) + 1)),
    ]
    return "\n".join(l), params


def _lot_renommages_pose(codes):
    """The rename block of the pose lot (D3), played AFTER the transaction is created: the
    row is found by its type, its old name and its state -- never by a pinned identity;
    ONE row is written, ONE row is read back. `codes` = the lot's allocator of THROW codes."""
    l = []
    for k, (nom, _ancien, _nouveau) in enumerate(RENOMMAGES, 1):
        i = _rang_existant(nom)
        ligne = "FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = @ra%d" % (i, k)
        l += [
            # living or deleted: two rows of that name, and nothing says which one to rename.
            "IF (SELECT COUNT(*) %s) <> 1 THROW %d, 'le champ a renommer n est pas unique dans le type numero %d : "
            "rien devine', 1;" % (ligne, next(codes), i),
            "IF EXISTS (SELECT 1 %s AND Type <> N'String') THROW %d, 'le champ a renommer n est pas un String : "
            "rien ecrit', 1;" % (ligne, next(codes)),
            "IF EXISTS (SELECT 1 %s AND IsTitle <> 0) THROW %d, 'le champ a renommer est le titre de son type : "
            "rien ecrit', 1;" % (ligne, next(codes)),
            "IF EXISTS (SELECT 1 %s AND TransModifiedId IS NOT NULL) THROW %d, 'le champ a renommer a deja ete "
            "modifie : rien ecrit', 1;" % (ligne, next(codes)),
            "IF EXISTS (SELECT 1 %s AND TransDeletedId IS NOT NULL) THROW %d, 'le champ a renommer est supprime : "
            "rien ecrit', 1;" % (ligne, next(codes)),
            # living or deleted: a deleted field of the new name holds a name nothing revives.
            "IF EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = @rn%d) "
            "THROW %d, 'le nom nouveau est deja porte par le type numero %d : rien ecrit', 1;" % (i, k, next(codes), i),
            # The pose was measured on a field that carries nothing: a corpus is another situation.
            "IF EXISTS (SELECT 1 FROM TsDynDataValue v JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
            "WHERE a.ContentTypeId = @ct%d AND a.StaticName = @ra%d) THROW %d, 'le champ a renommer porte une valeur "
            ": rien ecrit', 1;" % (i, k, next(codes)),
            "IF EXISTS (SELECT 1 FROM TsDynDataRelationship r JOIN TsDynDataAttribute a ON a.AttributeId = r.AttributeId "
            "WHERE a.ContentTypeId = @ct%d AND a.StaticName = @ra%d) THROW %d, 'le champ a renommer porte une relation "
            ": rien ecrit', 1;" % (i, k, next(codes)),
            "SELECT @rid%d = AttributeId %s;" % (k, ligne),
            # The guards looked at the row by its name; the write names it again, and its
            # state: a row changed meanwhile is not written (0 rows), never another one.
            "UPDATE TsDynDataAttribute SET StaticName = @rn%d, TransModifiedId = @tx WHERE AttributeId = @rid%d "
            "AND StaticName = @ra%d AND TransModifiedId IS NULL AND TransDeletedId IS NULL;" % (k, k, k),
            "IF @@ROWCOUNT <> 1 THROW %d, 'renommage : une ligne et une seule devait etre ecrite', 1;" % next(codes),
            "IF NOT EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE AttributeId = @rid%d AND StaticName = @rn%d "
            "AND TransModifiedId = @tx AND TransDeletedId IS NULL) THROW %d, 'le champ renomme n est pas ecrit comme "
            "prevu', 1;" % (k, k, next(codes)),
        ]
    return l


def lot_retour_arriere():
    """ONE batch: refuses on anything that uses or depends on the pose, gives the renamed
    field its old name back, then deletes the seven fields it appended, the created type
    row, and the transaction row when nothing else refers to it. The two existing types
    stay. The usage guards are atomic (see inside)."""
    params = parametres_noms()
    params["@pre"] = PREFIXE
    codes = _codes_throw(52201)
    champs_crees = ", ".join([_literal(nom) for nom, _t, _x in VIRTUE["Fields"] if nom != EXISTANTS[0][1]] + ["@k1"])
    l = ["DECLARE @ct1 int, @ct2 int, @ctv int, @tx1 int, @n int, @nd int, @ntx int = 0;",
         "IF (SELECT COUNT(*) FROM TsDynDataContentType WHERE AppId = @app AND StaticName = @sv) <> 1 "
         "THROW %d, 'retour arriere : le type cree n est pas unique par son nom statique : rien devine', 1;" % next(codes),
         "SELECT @ctv = ContentTypeId, @tx1 = TransCreatedId FROM TsDynDataContentType "
         "WHERE AppId = @app AND StaticName = @sv;",
         "IF @tx1 IS NULL THROW %d, 'retour arriere : le type cree n a pas de transaction de creation : "
         "rien supprime', 1;" % next(codes)]
    for i, (nom, _cle, _autres) in enumerate(EXISTANTS, 1):
        l += [
            "IF (SELECT COUNT(*) FROM TsDynDataContentType WHERE AppId = @app AND Name = @n%d) <> 1 "
            "THROW %d, 'retour arriere : le type numero %d n est pas unique par son nom : rien devine', 1;"
            % (i, next(codes), i),
            "SELECT @ct%d = ContentTypeId FROM TsDynDataContentType WHERE AppId = @app AND Name = @n%d;" % (i, i),
            "IF EXISTS (SELECT 1 FROM TsDynDataContentType WHERE ContentTypeId = @ct%d AND TransDeletedId IS NOT NULL) "
            "THROW %d, 'retour arriere : le type numero %d est supprime : rien supprime', 1;" % (i, next(codes), i),
        ]
    l += [
        # P23-99: only a POSE OF THIS TOOL is undone. The transaction the created type
        # comes from must carry the mark the pose writes -- passed as a parameter, like
        # every value. LEFT(..., LEN(@pre)) = @pre and not LIKE: the underscore of the
        # prefix is a wildcard for LIKE. A transaction row that is gone, or one without a
        # mark, refuses the same way.
        "IF NOT EXISTS (SELECT 1 FROM TsDynDataTransaction WHERE TransactionId = @tx1 "
        "AND LEFT([User], LEN(@pre)) = @pre) "
        "THROW %d, 'retour arriere : la transaction de pose est absente ou ne porte pas la marque de cet "
        "outil : rien supprime', 1;" % next(codes),
    ]
    for i, (nom, cle, _autres) in enumerate(EXISTANTS, 1):
        for nom_champ, _t, _x in ajouts_de(nom):
            valeur = "@k%d" % i if nom_champ == cle else _literal(nom_champ)
            l += [
                "IF (SELECT COUNT(*) FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = %s) <> 1 "
                "THROW %d, 'retour arriere : le type numero %d ne porte pas exactement un champ pose de ce nom : pose "
                "incomplete, ne rien deviner', 1;" % (i, valeur, next(codes), i),
                "IF EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = %s "
                "AND (TransCreatedId <> @tx1 OR TransDeletedId IS NOT NULL)) "
                "THROW %d, 'retour arriere : un champ pose du type numero %d ne vient pas de la transaction de "
                "pose ou est deja marque : rien supprime', 1;" % (i, valeur, next(codes), i),
            ]
    l += [
        "SELECT @n = COUNT(*) FROM TsDynDataAttribute WHERE ContentTypeId = @ctv;",
        "IF @n <> %d THROW %d, 'retour arriere : le type cree ne porte pas exactement les cinq champs poses : "
        "rien supprime', 1;" % (len(VIRTUE["Fields"]), next(codes)),
        "SELECT @n = COUNT(*) FROM TsDynDataAttribute WHERE ContentTypeId = @ctv AND TransCreatedId = @tx1 "
        "AND TransDeletedId IS NULL AND StaticName IN (%s);" % champs_crees,
        "IF @n <> %d THROW %d, 'retour arriere : les champs du type cree ne sont pas ceux de la pose : "
        "rien supprime', 1;" % (len(VIRTUE["Fields"]), next(codes)),
        "IF (SELECT COUNT(*) FROM TsDynDataContentType WHERE TransCreatedId = @tx1) <> 1 "
        "THROW %d, 'retour arriere : la transaction de pose a cree d autres types : rien supprime', 1;" % next(codes),
        "SELECT @n = COUNT(*) FROM TsDynDataAttribute WHERE TransCreatedId = @tx1 "
        "AND ContentTypeId IN (@ct1, @ct2, @ctv) AND TransDeletedId IS NULL;",
        "IF @n <> %d THROW %d, 'retour arriere : la transaction de pose n a pas cree %d champs vivants : "
        "rien supprime', 1;" % (N_CHAMPS, next(codes), N_CHAMPS),
        "IF (SELECT COUNT(*) FROM TsDynDataAttribute WHERE TransCreatedId = @tx1) <> %d "
        "THROW %d, 'retour arriere : la transaction de pose a cree d autres champs : rien supprime', 1;"
        % (N_CHAMPS, next(codes)),
        # TsDynDataHistory carries SourceTable; the only value met in this base is
        # ToSIC_EAV_Entities (12 406 rows, 2026-12-28). The guard names the transaction
        # and the identities the POSE created -- never the two types that predate it.
        "SELECT @n = COUNT(*) FROM TsDynDataHistory WHERE TransactionId = @tx1 OR (SourceTable <> 'ToSIC_EAV_Entities' "
        "AND (SourceId = @ctv OR SourceId IN (SELECT AttributeId FROM TsDynDataAttribute WHERE TransCreatedId = @tx1)));",
        "IF @n <> 0 THROW %d, 'historique present : retour arriere refuse', 1;" % next(codes),
        # Metadata: an entity of the application whose TARGET is one of the posed fields (2sxc
        # stores field settings as an entity with TargetTypeId 2 and KeyNumber = AttributeId:
        # 4 282 rows in the base, 144 in the application) or the created type (TargetTypeId 4,
        # KeyGuid = the type's GUID: 858 rows, no other door measured, 2026-12-28). No foreign
        # key holds them: the row would go and the metadata stay, pointing at nothing.
        "SELECT @n = COUNT(*) FROM TsDynDataEntity md WHERE (md.TargetTypeId = 2 AND md.KeyNumber IN "
        "(SELECT AttributeId FROM TsDynDataAttribute WHERE TransCreatedId = @tx1)) "
        "OR (md.TargetTypeId = 4 AND md.KeyGuid = TRY_CAST((SELECT ct.StaticName FROM TsDynDataContentType ct "
        "WHERE ct.ContentTypeId = @ctv) AS uniqueidentifier));",
        "IF @n <> 0 THROW %d, 'metadata sous un champ ou sous le type de la pose : retour arriere refuse', 1;"
        % next(codes),
    ]
    l += _lot_renommages_retour(codes)
    l += [
        # ATOMIC. TsDynDataValue.AttributeId and TsDynDataRelationship.AttributeId are
        # foreign keys ON DELETE CASCADE (measured 2026-12-28): a hard delete would take the
        # values and the relationships away without a word. So a row is flagged only if
        # nothing uses it, in ONE statement -- a usage that appears meanwhile is not
        # flagged, the count differs, and nothing is deleted.
        "UPDATE TsDynDataAttribute SET TransDeletedId = @tx1 "
        "WHERE TransCreatedId = @tx1 AND TransDeletedId IS NULL "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataValue v WHERE v.AttributeId = TsDynDataAttribute.AttributeId) "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataRelationship r "
        "WHERE r.AttributeId = TsDynDataAttribute.AttributeId);",
        "IF @@ROWCOUNT <> %d THROW %d, 'un champ de la pose porte une valeur ou une relation : retour arriere "
        "refuse', 1;" % (N_CHAMPS, next(codes)),
        "UPDATE TsDynDataContentType SET TransDeletedId = @tx1 "
        "WHERE ContentTypeId = @ctv AND TransDeletedId IS NULL "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataEntity e WHERE e.ContentTypeId = TsDynDataContentType.ContentTypeId);",
        "IF @@ROWCOUNT <> 1 THROW %d, 'le type cree porte une entite : retour arriere refuse', 1;" % next(codes),
        "DELETE FROM TsDynDataAttribute WHERE TransCreatedId = @tx1 AND TransDeletedId = @tx1;",
        "SET @nd = @@ROWCOUNT;",
        "IF @nd <> %d THROW %d, 'champs non supprimes comme attendu', 1;" % (N_CHAMPS, next(codes)),
        "DELETE FROM TsDynDataContentType WHERE ContentTypeId = @ctv AND StaticName = @sv AND TransDeletedId = @tx1;",
        "IF @@ROWCOUNT <> 1 THROW %d, 'type cree non supprime comme attendu', 1;" % next(codes),
        "IF NOT EXISTS (SELECT 1 FROM TsDynDataContentType WHERE TransCreatedId = @tx1 "
        "OR TransModifiedId = @tx1 OR TransDeletedId = @tx1) "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE TransCreatedId = @tx1 "
        "OR TransModifiedId = @tx1 OR TransDeletedId = @tx1) "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataHistory WHERE TransactionId = @tx1) "
        "BEGIN DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx1; SET @ntx = @@ROWCOUNT; END",
        "SELECT @ct1 AS Type1Id, @ct2 AS Type2Id, @ctv AS CreatedTypeId, @nd AS AttributesDeleted, "
        "@ntx AS TransactionDeleted;",
    ]
    return "\n".join(l), params


def _lot_renommages_retour(codes):
    """The rename block of the ROLLBACK lot (D3), played before any row of the pose is
    flagged: the row the pose renamed is found by its type, its NEW name and the pose's
    transaction -- never by a pinned identity -- and gets its old name back, its
    `TransModifiedId` back to NULL (the state measured before the gesture). While the row
    carries `TransModifiedId = @tx1` the transaction is referred to: the queue of the lot
    would not delete it. `codes` = the lot's allocator of THROW codes."""
    l = []
    for k, (nom, _ancien, _nouveau) in enumerate(RENOMMAGES, 1):
        i = _rang_existant(nom)
        ligne = "FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = @rn%d" % (i, k)
        l += [
            # A pose that did not rename (another tool, an older lot) is refused here.
            "IF (SELECT COUNT(*) %s) <> 1 THROW %d, 'retour arriere : le champ renomme n est pas unique sous son "
            "nouveau nom dans le type numero %d : rien devine', 1;" % (ligne, next(codes), i),
            "IF EXISTS (SELECT 1 %s AND (TransModifiedId <> @tx1 OR TransDeletedId IS NOT NULL)) THROW %d, 'retour "
            "arriere : le champ renomme ne vient pas de la transaction de pose ou est deja marque : rien remis', 1;"
            % (ligne, next(codes)),
            # The old name must be free again: a row that took it meanwhile is not merged.
            "IF EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = @ra%d) "
            "THROW %d, 'retour arriere : l ancien nom est deja porte par le type numero %d : rien remis', 1;"
            % (i, k, next(codes), i),
            # The write names the row again, with its state: a row changed meanwhile is not
            # written (0 rows), never another one.
            "UPDATE TsDynDataAttribute SET StaticName = @ra%d, TransModifiedId = NULL WHERE ContentTypeId = @ct%d "
            "AND StaticName = @rn%d AND TransModifiedId = @tx1 AND TransDeletedId IS NULL;" % (k, i, k),
            "IF @@ROWCOUNT <> 1 THROW %d, 'retour arriere : le renommage n a pas ete remis', 1;" % next(codes),
            "IF NOT EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d AND StaticName = @ra%d "
            "AND TransModifiedId IS NULL AND TransDeletedId IS NULL) THROW %d, 'retour arriere : l ancien nom n est "
            "pas relu comme prevu', 1;" % (i, k, next(codes)),
        ]
    return l


# ------------------------------------------------------------------ inventory (read only)
SQL_COMPTEURS = (
    "SELECT (SELECT COUNT(*) FROM TsDynDataEntity) AS entities, (SELECT COUNT(*) FROM TsDynDataValue) AS n_values, "
    "(SELECT COUNT(*) FROM TsDynDataValueDimension) AS n_dimensions, "
    "(SELECT COUNT(*) FROM TsDynDataRelationship) AS n_relationships, "
    "(SELECT COUNT(*) FROM TsDynDataHistory) AS n_history, (SELECT COUNT(*) FROM TsDynDataTransaction) AS n_transactions, "
    "(SELECT COUNT(*) FROM TsDynDataContentType) AS n_types, (SELECT COUNT(*) FROM TsDynDataAttribute) AS n_attributes")
SQL_GRAINES = (
    "SELECT IDENT_CURRENT('TsDynDataContentType') AS type_seed, IDENT_CURRENT('TsDynDataAttribute') AS attribute_seed, "
    "IDENT_CURRENT('TsDynDataTransaction') AS transaction_seed, CAST(DB_NAME() AS nvarchar(128)) AS db_name")
SQL_APPLICATION = "SELECT AppId, Name, ZoneId FROM TsDynDataApp WHERE AppId = @app"
# The rows the plan touches: the two existing types, and the type to create if it is there.
def _colonnes_renommages():
    """Per rename k, on every row of `cible`: how many fields of that type carry the OLD
    name (n_ancien<k>) and the NEW one (n_nouveau<k>) -- living or deleted, like the lot's
    own guards, which count every row."""
    return "".join(
        ", (SELECT COUNT(*) FROM TsDynDataAttribute a WHERE a.ContentTypeId = ct.ContentTypeId "
        "AND a.StaticName = @ra%d) AS n_ancien%d, (SELECT COUNT(*) FROM TsDynDataAttribute a WHERE "
        "a.ContentTypeId = ct.ContentTypeId AND a.StaticName = @rn%d) AS n_nouveau%d " % (k, k, k, k)
        for k in range(1, len(RENOMMAGES) + 1))


def _sql_cible():
    """The rows the plan touches: the two existing types, and the type to create if it is
    there. n_key<i> = fields of the type named as its key (the guard refuses them). The
    plan poses the key alone (the coordination's D2 = (a)) and renames one field (D3):
    n_ancien<k> / n_nouveau<k> are read so the rename's premises are refused BEFORE any
    write (exactly one row under the old name, none under the new one)."""
    return (
        "SELECT ct.ContentTypeId AS type_id, ct.StaticName AS static_name, ct.Name AS type_name, "
        "ct.TransCreatedId AS trans_created, ct.TransModifiedId AS trans_modified, ct.TransDeletedId AS trans_deleted, "
        "(SELECT COUNT(*) FROM TsDynDataAttribute a WHERE a.ContentTypeId = ct.ContentTypeId) AS n_attributes_all, "
        "(SELECT COUNT(*) FROM TsDynDataAttribute a WHERE a.ContentTypeId = ct.ContentTypeId "
        "AND a.TransDeletedId IS NULL) AS n_attributes_live, "
        "(SELECT MAX(a.SortOrder) FROM TsDynDataAttribute a WHERE a.ContentTypeId = ct.ContentTypeId) AS max_order, "
        "(SELECT COUNT(*) FROM TsDynDataEntity e WHERE e.ContentTypeId = ct.ContentTypeId AND e.AppId = ct.AppId "
        "AND e.TransDeletedId IS NULL) AS entities, "
        "(SELECT COUNT(*) FROM TsDynDataAttribute a WHERE a.ContentTypeId = ct.ContentTypeId AND a.StaticName = @k1 "
        "AND ct.Name = @n1) AS n_key1, "
        "(SELECT COUNT(*) FROM TsDynDataAttribute a WHERE a.ContentTypeId = ct.ContentTypeId AND a.StaticName = @k2 "
        "AND ct.Name = @n2) AS n_key2" + _colonnes_renommages() +
        "FROM TsDynDataContentType ct "
        "WHERE ct.AppId = @app AND (ct.Name IN (@n1, @n2) OR ct.StaticName = @sv OR ct.Name = @nv) "
        "ORDER BY ct.ContentTypeId")


SQL_CIBLE = _sql_cible()
# A type of the application carrying a name of the plan otherwise than by the door the
# plan uses (a readable `Fallacy` as StaticName, `Virtue` under either column).
SQL_HOMONYMES = (
    "SELECT ContentTypeId AS type_id, StaticName AS static_name, Name AS type_name, TransDeletedId AS trans_deleted "
    "FROM TsDynDataContentType WHERE AppId = @app AND (UPPER(StaticName) IN (UPPER(@sv), UPPER(@nv), UPPER(@n1), "
    "UPPER(@n2)) OR UPPER(Name) IN (UPPER(@sv), UPPER(@nv), UPPER(@n1), UPPER(@n2))) ORDER BY ContentTypeId")


SQL_TYPE_VIVANTS = "SELECT COUNT(*) AS n_live FROM TsDynDataContentType WHERE AppId = @app AND TransDeletedId IS NULL"
SQL_DECLARATIONS = "SELECT Type FROM TsDynDataAttributeType ORDER BY Type"
SQL_DECLENCHEURS = (
    "SELECT t.name, t.parent_class_desc, OBJECT_NAME(t.parent_id) AS tbl, t.is_disabled FROM sys.triggers t "
    "WHERE t.parent_class = 0 OR OBJECT_NAME(t.parent_id) IN "
    "('TsDynDataContentType', 'TsDynDataAttribute', 'TsDynDataTransaction')")
SQL_COLONNES = (
    "SELECT TABLE_NAME AS table_name, COLUMN_NAME AS column_name FROM INFORMATION_SCHEMA.COLUMNS "
    "WHERE TABLE_NAME IN (%s) ORDER BY TABLE_NAME, COLUMN_NAME" % ", ".join("'%s'" % t for t in TABLES_INVENTAIRE))
SQL_RELATIONS = (
    "SELECT (SELECT COUNT(*) FROM TsDynDataRelationship) AS n_relationship_rows, "
    "(SELECT COUNT(*) FROM TsDynDataValue v JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
    "WHERE a.Type = 'Entity') AS n_entity_values")
# The field-settings metadata under the fields of the application: entities whose target
# is an attribute (TargetTypeId 2, KeyNumber = AttributeId -- the only door measured for a
# field, 2026-12-28), counted per creation transaction of the field.
SQL_META_TX = (
    "SELECT s.champ_tx, COUNT(*) AS champs, SUM(s.avec) AS avec_metadata FROM "
    "(SELECT a.TransCreatedId AS champ_tx, CASE WHEN EXISTS (SELECT 1 FROM TsDynDataEntity md "
    "WHERE md.TargetTypeId = 2 AND md.KeyNumber = a.AttributeId AND md.AppId = @app) THEN 1 ELSE 0 END AS avec "
    "FROM TsDynDataAttribute a JOIN TsDynDataContentType ct ON ct.ContentTypeId = a.ContentTypeId "
    "WHERE ct.AppId = @app) AS s GROUP BY s.champ_tx ORDER BY s.champ_tx")
SQL_META_CIBLES = (
    "SELECT md.TargetTypeId AS target_type_id, COUNT(*) AS n_meta, COUNT(DISTINCT md.KeyNumber) AS n_fields "
    "FROM TsDynDataEntity md WHERE md.AppId = @app AND md.KeyNumber IN "
    "(SELECT a.AttributeId FROM TsDynDataAttribute a JOIN TsDynDataContentType ct ON ct.ContentTypeId = a.ContentTypeId "
    "WHERE ct.AppId = @app) GROUP BY md.TargetTypeId ORDER BY md.TargetTypeId")
SQL_PRESENCE = (
    "SELECT ContentTypeId, StaticName, Name, TransCreatedId, TransDeletedId FROM TsDynDataContentType "
    "WHERE AppId = @app AND (StaticName = @sv OR Name = @nv OR Name IN (@n1, @n2)) ORDER BY ContentTypeId")
SQL_USAGE = (
    "SELECT (SELECT COUNT(*) FROM TsDynDataEntity e WHERE e.ContentTypeId IN (SELECT ContentTypeId "
    "FROM TsDynDataContentType WHERE AppId = @app AND StaticName = @sv)) AS entities_du_type_cree, "
    "(SELECT COUNT(*) FROM TsDynDataAttribute a WHERE a.TransCreatedId = (SELECT ct.TransCreatedId FROM "
    "TsDynDataContentType ct WHERE ct.AppId = @app AND ct.StaticName = @sv) AND a.TransDeletedId IS NULL) "
    "AS champs_poses_vivants, "
    "(SELECT COUNT(*) FROM TsDynDataValue v WHERE v.AttributeId IN (SELECT a.AttributeId FROM TsDynDataAttribute a "
    "WHERE a.TransCreatedId = (SELECT ct.TransCreatedId FROM TsDynDataContentType ct WHERE ct.AppId = @app AND "
    "ct.StaticName = @sv))) AS valeurs_des_champs_poses, "
    "(SELECT COUNT(*) FROM TsDynDataRelationship r WHERE r.AttributeId IN (SELECT a.AttributeId "
    "FROM TsDynDataAttribute a WHERE a.TransCreatedId = (SELECT ct.TransCreatedId FROM TsDynDataContentType ct "
    "WHERE ct.AppId = @app AND ct.StaticName = @sv))) AS relations_des_champs_poses")


def etapes_inventaire():
    return [
        {"label": "compteurs", "collect": "rows", "sql": SQL_COMPTEURS, "params": {}},
        {"label": "graines", "collect": "rows", "sql": SQL_GRAINES, "params": {}},
        {"label": "application", "collect": "rows", "sql": SQL_APPLICATION, "params": {"@app": APP_ID}},
        {"label": "cible", "collect": "rows", "sql": SQL_CIBLE, "params": parametres_noms()},
        {"label": "homonymes", "collect": "rows", "sql": SQL_HOMONYMES, "params": parametres_noms()},
        {"label": "type_vivants", "collect": "rows", "sql": SQL_TYPE_VIVANTS, "params": {"@app": APP_ID}},
        {"label": "declarations", "collect": "rows", "sql": SQL_DECLARATIONS, "params": {}},
        {"label": "declencheurs", "collect": "rows", "sql": SQL_DECLENCHEURS, "params": {}},
        {"label": "colonnes", "collect": "rows", "sql": SQL_COLONNES, "params": {}},
        {"label": "relations", "collect": "rows", "sql": SQL_RELATIONS, "params": {}},
        {"label": "meta_tx", "collect": "rows", "sql": SQL_META_TX, "params": {"@app": APP_ID}},
        {"label": "meta_cibles", "collect": "rows", "sql": SQL_META_CIBLES, "params": {"@app": APP_ID}},
    ]


def lire_inventaire(res):
    """The twelve rowsets of `etapes_inventaire` -> one dict."""
    return {"compteurs": res[0]["rows"][0], "graines": res[1]["rows"][0], "application": res[2]["rows"],
            "cible": res[3]["rows"], "homonymes": res[4]["rows"], "types_vivants": res[5]["rows"][0]["n_live"],
            "declarations": sorted(r["Type"] for r in res[6]["rows"]), "declencheurs": res[7]["rows"],
            "colonnes": {(r["table_name"], r["column_name"]) for r in res[8]["rows"]},
            "relations": res[9]["rows"][0], "meta_tx": res[10]["rows"], "meta_cibles": res[11]["rows"]}


def inventaire(cs):
    """READ ONLY: one transaction, READ UNCOMMITTED, rolled back."""
    return lire_inventaire(modele().executer(cs, "rollback", etapes_inventaire(), lecture=True)["results"])


def ecarts_compteurs(avant, apres, attendus):
    """The counters whose move is not the one expected. [] = every move is as expected."""
    return modele().ecarts_compteurs(avant, apres, attendus)


def _noms_existants():
    """The names of the two EXISTING types, casefolded (a document's Name may differ in case)."""
    return {nom.casefold() for nom, _cle, _a in EXISTANTS}


def _type_cree_de(lignes):
    """Among `cible` rows: those carrying the name of the type to create."""
    return [r for r in lignes
            if (r["static_name"] or "").casefold() == VIRTUE["StaticName"].casefold()
            or (r["type_name"] or "").casefold() == VIRTUE["Name"].casefold()]


def _ligne_unique(inv, nom):
    """The inventory row of the EXISTING type `nom`: exactly one, or nothing is guessed."""
    lignes = [r for r in inv["cible"] if (r["type_name"] or "").casefold() == nom.casefold()]
    if len(lignes) != 1:
        raise SystemExit("REFUS: le type %s est present %d fois dans cette application : rien devine"
                         % (nom, len(lignes)))
    return lignes[0]


def garde_avant_pose(inv):
    """Refuses before any write: the type to create already there, a name of the plan
    carried otherwise, an existing type missing or twofold or deleted or already carrying
    a field of the plan's names, the premises of the rename not held (the field to rename
    not exactly once, the new name already carried), a trigger, a field type the base does
    not declare, a missing application, a missing column."""
    if not inv["application"]:
        raise SystemExit("REFUS: l'application %d est absente de cette base" % APP_ID)
    if inv["declencheurs"]:
        raise SystemExit("REFUS: un declencheur est declare sur les tables ecrites (%s) : effet non mesure"
                         % "; ".join(str(r["tbl"] or r["parent_class_desc"]) + " / " + str(r["name"])
                                     for r in inv["declencheurs"]))
    manquants = sorted(({typ for _n, typ, _x in VIRTUE["Fields"]} | {CLE_TYPE}
                        | {typ for _n, _c, _a in EXISTANTS for _n2, typ, _x in ajouts_de(_n)}) - set(inv["declarations"]))
    if manquants:
        raise SystemExit("REFUS: type(s) de champ non declare(s) par la base : %s" % ", ".join(manquants))
    absentes = sorted(set(COLONNES_LOTS) - set(inv["colonnes"]))
    if absentes:
        raise SystemExit("REFUS: colonne(s) absente(s) de la base, les lots n y compileraient pas : %s"
                         % ", ".join("%s.%s" % c for c in absentes))
    crees = _type_cree_de(inv["cible"])
    if crees:
        raise SystemExit("REFUS: le type a creer (%s) existe deja (id %s) : rien ecrit"
                         % (VIRTUE["Name"], ", ".join(str(r["type_id"]) for r in crees)))
    vises = {r["type_id"] for r in inv["cible"]}
    etrangers = [r for r in inv["homonymes"] if r["type_id"] not in vises]
    if etrangers:
        raise SystemExit("REFUS: un type de cette application porte deja un nom du plan (%s) : rien ecrit"
                         % "; ".join("%s / %s / id %s" % (r["static_name"], r["type_name"], r["type_id"])
                                     for r in etrangers))
    for i, (nom, cle, _autres) in enumerate(EXISTANTS, 1):
        ligne = _ligne_unique(inv, nom)
        if ligne["trans_deleted"] is not None:
            raise SystemExit("REFUS: le type %s (id %s) est supprime : rien ecrit" % (nom, ligne["type_id"]))
        if ligne["n_key%d" % i]:
            raise SystemExit("REFUS: le type %s porte deja %s champ(s) nomme(s) %s : rien ecrit"
                             % (nom, ligne["n_key%d" % i], cle))
    # The rename (D3): its premises are read BEFORE any write -- exactly ONE row of the
    # type carries the old name (living or deleted: two rows, and nothing says which one to
    # rename), and the new name is free.
    for k, (nom, ancien, nouveau) in enumerate(RENOMMAGES, 1):
        ligne = _ligne_unique(inv, nom)
        if ligne["n_ancien%d" % k] != 1:
            raise SystemExit("REFUS: le champ %s est porte %d fois par le type %s : rien devine, rien ecrit"
                             % (ancien, ligne["n_ancien%d" % k], nom))
        if ligne["n_nouveau%d" % k]:
            raise SystemExit("REFUS: le nom nouveau %s est deja porte par le type %s : rien ecrit" % (nouveau, nom))


def ordre_attendu(inv, nom):
    """The order the pose will give the key of an existing type: its first free order."""
    r = next(r for r in inv["cible"] if (r["type_name"] or "").casefold() == nom.casefold())
    return (r["max_order"] or 0) + 1 if r["max_order"] is not None else 0


# ------------------------------------------------------------------ documents
def analyser(texte):
    """A document -> its living types (id -> name, static name, entities, fields), the
    lines that are not part of a type, whether the reader flagged a problem, and the
    field lines that could not be read.

    STRUCTURAL. After a header announcing N living fields, the N next non-blank lines ARE
    the fields of that type, whatever they look like. A regex asked to RECOGNISE a field
    line reads a name as one word: `Smooth talker` (on Scenario) does not match, the type
    is forgotten and the four fields that follow it fall out of it."""
    types, autres, courant, restant = {}, [], None, 0
    probleme, illisible = False, []
    tete = None
    for ligne in texte.splitlines():
        if not ligne.strip():
            continue
        if restant > 0:
            m = _RE_CHAMP.match(ligne)
            if not m:
                illisible.append(ligne)
            else:
                marques = m.group(4).strip()
                types[courant]["champs"].append({"nom": m.group(1), "type": m.group(2), "ordre": int(m.group(3)),
                                                 "titre": marques == "titre" or marques.startswith("titre · "),
                                                 "marques": marques})
            restant -= 1
            continue
        m = _RE_ENTETE.match(ligne)
        if m:
            courant = int(m.group(2))
            if courant in types:
                illisible.append(ligne)
            types[courant] = {"nom": m.group(1), "statique": m.group(3), "entites": int(m.group(5)), "champs": []}
            restant = int(m.group(4))
            continue
        if ligne.startswith("PROBLEME"):
            probleme = True
        m = _RE_TETE.match(ligne)
        if m:
            # The living count is not compared as a line: it MUST move (+1). It is checked
            # against what the document holds -- an en-tete announcing 5 types above 6
            # blocks is not a document anybody can read (found by the mutant battery).
            tete = (int(m.group(1)), int(m.group(2)))
            autres.append(_LIGNE_TETE)
            autres.append("   supprime(s) ecarte(s) : " + m.group(2))
            continue
        autres.append(ligne)
    if restant > 0:
        illisible.append("   (%d champ(s) annonces non lus : fin du document)" % restant)
    if tete is not None and tete[0] != len(types):
        illisible.append("   (l en-tete annonce %d type(s) vivant(s), le document en porte %d)" % (tete[0], len(types)))
    return {"types": types, "autres": autres, "probleme": probleme, "illisible": illisible}


def _cle(champ):
    return (champ["nom"], champ["type"], champ["ordre"], champ["titre"], champ["marques"])


def _champs_voulus(plan):
    """The fields of a planned type as the reader prints them."""
    champs = []
    for k, (nom, typ, titre) in enumerate(plan["Fields"]):
        marques = []
        if titre:
            marques.append("titre")
        if typ == "Entity":
            marques.append("relation, aucune valeur")
        champs.append({"nom": nom, "type": typ, "ordre": k, "titre": titre, "marques": " · ".join(marques)})
    return champs


def _types_du_nom(doc, nom):
    """The living types of a document that carry `nom` as Name or as StaticName -- the
    two doors the counts instrument and the importer use."""
    return [i for i, t in doc["types"].items()
            if (t["nom"] or "").casefold() == nom.casefold() or (t["statique"] or "").casefold() == nom.casefold()]


def etat_cle(texte, exps):
    """Per keyed export: is its type there, does the type declare the key, and which
    elements of the export does the type NOT declare. `texte` = a document."""
    doc = texte if isinstance(texte, dict) else analyser(texte)
    out = {}
    for nom, ex in exps.items():
        candidats = _types_du_nom(doc, ex["type"])
        t = doc["types"][candidats[0]] if candidats else None
        champs = sorted(c["nom"] for c in t["champs"]) if t else []
        out[nom] = {"type": ex["type"], "cle": ex["cle"], "type_present": t is not None,
                    "type_ids": sorted(candidats), "champs": champs, "cle_declaree": ex["cle"] in champs,
                    "absents_du_type": sorted(set(ex["elements"]) - set(champs))}
    return out


def ecarts_cle(etat_avant, etat_apres, exps):
    """Criterion 3 of the issue, per export, AFTER the pose.

    Every export's key must be declared by its type, and EVERY element of the export must be
    declared by its type: the rule is STRICT for the THREE types (it is the import plan's
    own gate, `export_elements_absent_from_type = []`, P23-60 l. 182: one element left out
    and the import loses it without a word).

    The rename (D3) is what makes the rule hold for `Scenario`: the exporter writes
    `SmoothTalker`, the type of 2021 declares `Smooth talker` (with a space), and the pose
    renames the field in place. The pinned list of the absents of `Scenario` is gone with
    it: the rename replaces it, and it is read field by field (a field before, a field
    after: same type, same order, a new name).

    Before the pose: the types the plan touches declared none of the fields the plan
    appends to them, and the renamed field still carried its old name."""
    problemes = []
    for nom, ex in exps.items():
        a, b = etat_avant[nom], etat_apres[nom]
        if len(a["type_ids"]) > 1 or len(b["type_ids"]) > 1:
            problemes.append("ETAT CLE : plusieurs types vivants portent le nom %s" % ex["type"])
        if ex["type"].casefold() in _noms_existants():
            if not a["type_present"]:
                problemes.append("ETAT CLE AVANT : le type %s est absent avant la pose" % ex["type"])
            else:
                deja = sorted(set(a["champs"]) & {n for n, _t, _x in ajouts_de(ex["type"])})
                if deja:
                    problemes.append("ETAT CLE AVANT : le type %s declare deja %s avant la pose"
                                     % (ex["type"], ", ".join(deja)))
        elif a["type_present"]:
            problemes.append("ETAT CLE AVANT : le type %s existe deja avant la pose" % ex["type"])
        if not b["type_present"]:
            problemes.append("ETAT CLE : le type %s est absent apres la pose" % ex["type"])
            continue
        if not b["cle_declaree"]:
            problemes.append("ETAT CLE : le type %s ne declare pas %s apres la pose" % (ex["type"], ex["cle"]))
        if b["absents_du_type"]:
            problemes.append("ETAT CLE : apres la pose, le type %s ne declare pas %s : l import le perdrait sans "
                             "un mot" % (ex["type"], ", ".join(b["absents_du_type"])))
    # The rename: before, the OLD name and no new one; after, the NEW name and no old one.
    for type_nom, ancien, nouveau in RENOMMAGES:
        cible = next((n for n, ex in exps.items() if ex["type"].casefold() == type_nom.casefold()), None)
        if cible is None:
            problemes.append("ETAT CLE : le type %s a renommer n est le type d aucun export" % type_nom)
            continue
        a, b = etat_avant[cible], etat_apres[cible]
        if not a["type_present"] or not b["type_present"]:
            continue
        if ancien not in a["champs"]:
            problemes.append("ETAT CLE AVANT : le type %s ne porte pas %s avant la pose : rien a renommer"
                             % (type_nom, ancien))
        if nouveau in a["champs"]:
            problemes.append("ETAT CLE AVANT : le type %s porte deja %s avant la pose : le renommage n aurait rien "
                             "a faire" % (type_nom, nouveau))
        if nouveau not in b["champs"]:
            problemes.append("ETAT CLE : apres la pose, le type %s ne porte pas %s : le renommage n a pas ete ecrit"
                             % (type_nom, nouveau))
        if ancien in b["champs"]:
            problemes.append("ETAT CLE : apres la pose, le type %s porte encore %s : le renommage n a pas ete ecrit"
                             % (type_nom, ancien))
    return problemes


def comparer_documents(avant, apres, exps):
    """W2-70 (#2581). The two documents differ on the fields the plan appends to Fallacy
    and to Scenario -- appended after the last, the orders that follow, no title, no mark
    (an Entity field as the reader prints it) -- on ONE RENAMED field of Scenario (D3: a
    field before, a field after: same type, same order, same title, a new name) and on ONE
    new type, Virtue, whose fields are those of the plan and which carries no entity. Every
    other living type is unchanged FIELD BY FIELD (name, type, order, title); its entity
    count and value marks are content: noted, never enforced. Outside the types: identical
    lines, but the header's living count (+1); the deleted count is compared on its own
    line. Then criterion 3 of the issue: each export's key is declared, and the THREE types
    declare EVERY element of their export (strict)."""
    a, b = analyser(avant), analyser(apres)
    problemes, notes = [], []
    if a["probleme"] or b["probleme"]:
        problemes.append("PROBLEME : un document porte un probleme du lecteur")
    if a["illisible"] or b["illisible"]:
        problemes.append("ILLISIBLE : %d ligne(s) non lue(s) ou incoherente(s), la premiere : %s"
                         % (len(a["illisible"]) + len(b["illisible"]),
                            ((a["illisible"] + b["illisible"])[0]).strip()[:70]))
    if a["autres"] != b["autres"]:
        ecart = next((x + "  ->  " + y for x, y in zip(a["autres"], b["autres"]) if x != y), None)
        problemes.append("HORS TYPES : %s"
                         % (ecart or "%d ligne(s) avant, %d apres" % (len(a["autres"]), len(b["autres"]))))
    for i, ta in a["types"].items():
        tb = b["types"].get(i)
        if tb is None:
            problemes.append("TYPE DISPARU : %s (id %s)" % (ta["nom"], i))
            continue
        if (ta["nom"], ta["statique"]) != (tb["nom"], tb["statique"]):
            problemes.append("TYPE RENOMME : %s (id %s) -> %s" % (ta["nom"], i, tb["nom"]))
        if (ta["nom"] or "").casefold() in _noms_existants():
            # The two types the plan touches: their fields of before, MARKS INCLUDED, each
            # one under its new name where the plan renames it, then the fields the plan
            # appends, each as the reader prints it; the order goes on.
            ajouts = ajouts_de(ta["nom"])
            noms = dict(renommages_de(ta["nom"]))
            dernier = max(c["ordre"] for c in ta["champs"]) if ta["champs"] else -1
            voulu = [dict(c, nom=noms.get(c["nom"], c["nom"])) for c in ta["champs"]] + [
                dict(c, ordre=dernier + 1 + k) for k, c in enumerate(_champs_voulus({"Fields": ajouts}))]
            if [_cle(c) for c in voulu] != [_cle(c) for c in tb["champs"]]:
                problemes.append("CHAMPS AJOUTES : %s (id %s) doit porter ses champs d avant, marques comprises%s, puis "
                                 "%s aux ordres %d a %d, sans titre ni marque"
                                 % (ta["nom"], i,
                                    "".join(" (%s devient %s)" % (ancien, nouveau)
                                            for ancien, nouveau in renommages_de(ta["nom"])),
                                    ", ".join(n for n, _t, _x in ajouts), dernier + 1,
                                    dernier + len(ajouts)))
        elif [_cle(c)[:4] for c in ta["champs"]] != [_cle(c)[:4] for c in tb["champs"]]:
            problemes.append("CHAMPS MODIFIES : %s (id %s)" % (ta["nom"], i))
        if ta["entites"] != tb["entites"]:
            notes.append("entites de %s : %s -> %s (contenu, non exige)" % (ta["nom"], ta["entites"], tb["entites"]))
    nouveaux = [i for i in b["types"] if i not in a["types"]]
    statiques = sorted(b["types"][i]["statique"] for i in nouveaux)
    if statiques != [VIRTUE["StaticName"]]:
        problemes.append("NOUVEAUX TYPES : %s, attendu %s" % (statiques, [VIRTUE["StaticName"]]))
    for i in nouveaux:
        t = b["types"][i]
        if t["statique"] != VIRTUE["StaticName"]:
            continue
        if t["nom"] != VIRTUE["Name"]:
            problemes.append("NOM DU PLAN : %s s affiche << %s >>, attendu << %s >>"
                             % (t["statique"], t["nom"], VIRTUE["Name"]))
        if t["champs"] != _champs_voulus(VIRTUE):
            problemes.append("CHAMPS DU PLAN : %s porte des champs differents du plan" % t["statique"])
        if t["entites"] != 0:
            problemes.append("ENTITES NOUVELLES : %s porte %s entite(s), attendu 0" % (t["statique"], t["entites"]))
    etat_avant, etat_apres = etat_cle(a, exps), etat_cle(b, exps)
    problemes += ecarts_cle(etat_avant, etat_apres, exps)
    return {"ok": not problemes, "problemes": problemes, "notes": notes,
            "nouveaux": [(i, b["types"][i]["nom"], len(b["types"][i]["champs"])) for i in nouveaux],
            "types_avant": len(a["types"]), "types_apres": len(b["types"]),
            "etat_cle_avant": etat_avant, "etat_cle_apres": etat_apres}


def _sans_notes(c):
    return modele()._sans_notes(c)


def _renommee(ids):
    """The identity of each renamed row the lot reported: [] when one is missing."""
    return [ids.get("Renamed%dAttributeId" % k) for k in range(1, len(RENOMMAGES) + 1)]


def verdict_repetition(cmp_, texte_retour, texte_avant, texte_hors, inv_avant, inv_apres, ids_pose, ids_retour, codes):
    """Green only when every measure of the rehearsal says the same thing.
    `codes` = the reader's exit codes (avant, pose, retour, hors transaction)."""
    g_avant = {k: v for k, v in inv_avant["graines"].items() if k != "db_name"}
    g_apres = {k: v for k, v in inv_apres["graines"].items() if k != "db_name"}
    rap = {
        "comparaison_avant_apres_pose": _sans_notes(cmp_),
        "document_apres_retour_identique": texte_retour == texte_avant,
        "document_hors_transaction_identique": texte_hors == texte_avant,
        "compteurs": {"avant": inv_avant["compteurs"], "apres": inv_apres["compteurs"],
                      "identiques": inv_avant["compteurs"] == inv_apres["compteurs"]},
        "graines": {"avant": g_avant, "apres": g_apres, "consommees": {k: g_apres[k] - g_avant[k] for k in g_avant}},
        "lignes_des_types_vises_identiques": inv_avant["cible"] == inv_apres["cible"],
        "identites_posees": ids_pose, "retour_arriere": ids_retour,
    }
    ok = (cmp_["ok"] and rap["document_apres_retour_identique"] and rap["document_hors_transaction_identique"]
          and rap["compteurs"]["identiques"] and rap["lignes_des_types_vises_identiques"]
          and list(codes) == [0, 0, 0, 0]
          and ids_pose.get("Attributes") == N_CHAMPS and ids_pose.get("DistinctAttributeIds") == N_CHAMPS
          and all(r not in (None, 0) for r in _renommee(ids_pose))
          and ids_pose.get("CreatedTypeId") not in (None, 0, ids_pose.get("Type1Id"), ids_pose.get("Type2Id"))
          and ids_retour.get("AttributesDeleted") == N_CHAMPS and ids_retour.get("TransactionDeleted") == 1)
    rap["ok"] = ok
    return ok, rap


def verdict_retour(ids, codes, identique):
    """Green only when the rollback lot reported the rows the pose had written deleted,
    the reader is green on every document it read (`codes`), and -- when the before-pose
    document is given -- the document read after is that one again."""
    return (ids.get("CreatedTypeId") not in (None, 0)
            and ids.get("Type1Id") not in (None, 0, ids.get("CreatedTypeId"))
            and ids.get("Type2Id") not in (None, 0, ids.get("CreatedTypeId"))
            and ids.get("AttributesDeleted") == N_CHAMPS
            and ids.get("TransactionDeleted") == 1
            and all(c == 0 for c in codes) and (identique is None or identique))


def verdict_pose(dans, hors, codes, ecarts, rangees, ordres, ids, cree):
    """Green only when every measure of the COMMITTED pose says the same thing: the two
    documents compare as planned (in the transaction and after), the three reader runs
    are green (avant, in the transaction, after), the counters moved by the expected
    amount, the rows of the two existing types are untouched, the appended orders are the
    ones the inventory predicted, the lot reported 7 fields, 7 distinct identities and
    a new type, and that type is READ again outside the transaction: the identity the lot
    reported, its five fields, no entity, the pose's transaction."""
    return (dans["ok"] and hors["ok"] and list(codes) == [0, 0, 0] and not ecarts and rangees and ordres and cree
            and ids.get("Attributes") == N_CHAMPS and ids.get("DistinctAttributeIds") == N_CHAMPS
            and all(r not in (None, 0) for r in _renommee(ids))
            and ids.get("CreatedTypeId") not in (None, 0, ids.get("Type1Id"), ids.get("Type2Id")))


def resume_comparaison(c):
    print("  comparaison : %s (%d type(s) avant, %d apres)"
          % ("OK" if c["ok"] else "ECART", c["types_avant"], c["types_apres"]))
    for i, nom, k in c["nouveaux"]:
        print("    nouveau : %s (id %s), %d champ(s)" % (nom, i, k))
    for nom, e in c["etat_cle_apres"].items():
        print("    cle de %-9s : type %-8s, %-12s declaree : %-3s ; elements non declares : %s"
              % (nom, e["type"], e["cle"], "oui" if e["cle_declaree"] else "non",
                 ", ".join(e["absents_du_type"]) or "aucun"))
    for p in c["problemes"]:
        print("    ECART : %s" % p)
    for n in c["notes"]:
        print("    note : %s" % n)


def _meta_texte(inv):
    return ["transaction %s : %s champ(s), %s avec metadata" % (r["champ_tx"], r["champs"], r["avec_metadata"])
            for r in inv["meta_tx"]]


# ------------------------------------------------------------------ modes
def plan_mode(sortie_json, exps):
    marque = PREFIXE + "plan-" + horloge()
    sql_pose, _p = lot_pose(marque, "2026-12-28T00:00:00")
    sql_retour, _q = lot_retour_arriere()
    if sortie_json:
        print(json.dumps({"lignes": lignes_plan(marque), "pose": sql_pose, "retour_arriere": sql_retour,
                          "exports": exps}, ensure_ascii=False, indent=1))
        return 0
    print("PLAN W2-70 (#2581) -- %d lignes en UNE transaction (application %d)" % (N_LIGNES, APP_ID))
    for n, l in enumerate(lignes_plan(marque), 1):
        print("  %2d. %s : %s" % (n, l["table"], json.dumps({k: v for k, v in l.items() if k != "table"},
                                                           ensure_ascii=False)))
    print("\nLES TROIS EXPORTS (lus hors ligne des XML du depot) et ce que la pose declare :")
    for nom, ex in exps.items():
        print("  %-9s type %-8s cle %-12s : %d element(s) par bloc ; elements : %s"
              % (nom, ex["type"], ex["cle"], len(ex["elements"]), ", ".join(ex["elements"])))
        print("            %d entite(s) dans l export ; type declare apres la pose : %s"
              % (ex["n_entites"], ", ".join(champs_apres(ex["type"]))))
        print("            apres la pose, elements de l export laisses hors du type : aucun (regle stricte)")
    print("\n  Apres la pose, chaque cle est declaree par son type, et les TROIS types declarent TOUS les elements de")
    print("  leur export (porte du plan d import : export_elements_absent_from_type = []). Pour Scenario, le champ")
    print("  qui portait un espace est RENOMME (D3) :")
    for type_nom, ancien, nouveau in RENOMMAGES:
        print("    %s : %s devient %s -- la ligne existe deja, elle est ecrite (TransModifiedId = transaction de la pose)"
              % (type_nom, ancien, nouveau))
    print("  La forme de cette ecriture est DERIVEE (la convention des entites de la base), pas mesuree : aucun")
    print("  attribut de cette base n a jamais ete renomme par 2sxc (0 sur 1 907). La mesure en est donnee par")
    print("  `inventaire` (lecture seule).")
    print("\nLOT DE POSE (les valeurs qui localisent sont des parametres @x, jamais des litteraux) :")
    print(sql_pose)
    print("\nLOT DE RETOUR ARRIERE (ecrit avant la pose) :")
    print(sql_retour)
    return 0


def champs_apres(type_nom):
    """The field names of a type once the pose is played: the plan's for the type it
    creates, the type's own (not read here) plus the appended ones for an existing one,
    and the renamed ones under their new name. Offline, `plan` prints only the appended
    names for an existing type."""
    if type_nom.casefold() in _noms_existants():
        return ([n for n, _t, _x in ajouts_de(type_nom)] + ["+ ses champs d avant"]
                + ["%s devient %s" % (ancien, nouveau) for ancien, nouveau in renommages_de(type_nom)])
    return [n for n, _t, _x in VIRTUE["Fields"]]


def inventaire_mode(cs, lecteur, dossier, sortie_json, exps):
    m = modele()
    inv = inventaire(cs)
    garde = "PASSE"
    try:
        garde_avant_pose(inv)
    except SystemExit as exc:
        garde = str(exc.code)
    compilation = COMPILATION_OK
    try:
        m.compiler_lots(cs, [("pose", *lot_pose(PREFIXE + "inventaire")), ("retour-arriere", *lot_retour_arriere())])
    except SystemExit as exc:
        compilation = str(exc.code)
    meta = dict(empreintes(), mode="inventaire", horloge_utc=horloge())
    texte, code, _cols = m.lire_document(cs, lecteur, dossier, meta)
    etat = etat_cle(texte, exps)
    cible_lignes = ["%s (id %s, statique %s) : %s champ(s) vivant(s) sur %s, ordre max %s -> cle a l ordre %s, "
                    "%s entite(s), champ(s) cle : %s / %s, transactions cree %s "
                    "modifie %s supprime %s"
                    % (r["type_name"], r["type_id"], r["static_name"], r["n_attributes_live"], r["n_attributes_all"],
                       r["max_order"], (r["max_order"] or 0) + 1 if r["max_order"] is not None else 0, r["entities"],
                       r["n_key1"], r["n_key2"], r["trans_created"], r["trans_modified"],
                       r["trans_deleted"])
                    for r in inv["cible"]]
    if sortie_json:
        print(json.dumps({"inventaire": dict(inv, colonnes=sorted("%s.%s" % c for c in inv["colonnes"])),
                          "garde_avant_pose": garde, "compilation": compilation, "etat_cle": etat, "document": texte,
                          "resultat": code}, ensure_ascii=False, indent=1))
        return 0 if code == 0 and garde == "PASSE" and compilation == COMPILATION_OK else 1
    print("INVENTAIRE W2-70 -- lecture seule, transaction annulee")
    print("  base : %s ; application %d : %s" % (inv["graines"]["db_name"], APP_ID,
                                                 "absente" if not inv["application"] else "presente"))
    print("  horloge : %s" % meta["horloge_utc"])
    print("  compteurs : %s" % json.dumps(inv["compteurs"]))
    print("  graines d identite : %s" % json.dumps({k: v for k, v in inv["graines"].items() if k != "db_name"}))
    print("  types vivants de l application : %s" % inv["types_vivants"])
    for l in cible_lignes:
        print("  vise : %s" % l)
    print("  types portant un nom du plan (StaticName ou Name) : %s" % len(inv["homonymes"]))
    print("  types de champ declares : %s" % ", ".join(inv["declarations"]))
    print("  declencheurs sur les tables ecrites : %s" % len(inv["declencheurs"]))
    print("  colonnes nommees par les lots : %d sur %d"
          % (sum(1 for c in COLONNES_LOTS if c in inv["colonnes"]), len(COLONNES_LOTS)))
    print("  relations : %s -- le lecteur P23-69 lit les valeurs de type Entity, pas la table "
          "des relations : sa marque 'relation, aucune valeur' ne dit rien des relations reelles"
          % json.dumps(inv["relations"]))
    print("  metadata sous les champs de l application, par transaction de creation : %s" % " ; ".join(_meta_texte(inv)))
    print("  cibles de cette metadata (TargetTypeId) : %s" % json.dumps(inv["meta_cibles"]))
    for nom, e in etat.items():
        print("  cle de %-9s : type %-8s present : %-3s ; %-12s declaree : %-3s ; elements non declares : %s"
              % (nom, e["type"], "oui" if e["type_present"] else "non", e["cle"],
                 "oui" if e["cle_declaree"] else "non", ", ".join(e["absents_du_type"]) or "aucun"))
    print("  garde avant pose : %s" % garde)
    print("  compilation des deux lots : %s" % compilation)
    print("  document : %s (%s ligne(s), resultat du lecteur %s)" % (dossier / "document.txt",
                                                                     len(texte.splitlines()), code))
    return 0 if code == 0 and garde == "PASSE" and compilation == COMPILATION_OK else 1


def repetition_mode(cs, lecteur, dossier, marque, sortie_json, exps):
    """The dry run. Nothing is committed: the harness rolls the transaction back."""
    m = modele()
    inv_avant = inventaire(cs)
    garde_avant_pose(inv_avant)
    meta = dict(empreintes(), mode="repetition", marque=marque, horloge_utc=horloge())
    avant, code_avant, colonnes = m.lire_document(cs, lecteur, dossier / "avant", meta)
    vu = lecteur.columns_by_table(colonnes)
    sql_pose, p_pose = lot_pose(marque)
    sql_retour, p_retour = lot_retour_arriere()
    m.compiler_lots(cs, [("pose", sql_pose, p_pose), ("retour-arriere", sql_retour, p_retour)])
    etapes = [{"label": "pose", "collect": "rows", "sql": sql_pose, "params": p_pose}] + m.etapes_lectures(lecteur, vu)
    etapes.append({"label": "retour-arriere", "collect": "rows", "sql": sql_retour, "params": p_retour})
    etapes += m.etapes_lectures(lecteur, vu)
    data = m.executer(cs, "rollback", etapes)
    r = data["results"]
    n = len(lecteur.QUERIES)
    ids_pose, ids_retour = r[0]["rows"][0], r[n + 1]["rows"][0]
    texte_pose, code_pose = m.jeu_document(lecteur, colonnes, [x["rows"] for x in r[1:n + 1]], dossier / "apres-pose", meta)
    texte_retour, code_retour = m.jeu_document(lecteur, colonnes, [x["rows"] for x in r[n + 2:]],
                                              dossier / "apres-retour", meta)
    hors, code_hors, _c = m.lire_document(cs, lecteur, dossier / "hors-transaction", meta)
    inv_apres = inventaire(cs)
    cmp_ = comparer_documents(avant, texte_pose, exps)
    ok, rap = verdict_repetition(cmp_, texte_retour, avant, hors, inv_avant, inv_apres, ids_pose, ids_retour,
                                 (code_avant, code_pose, code_retour, code_hors))
    rapport = dict(rap, mode="repetition (transaction rollback)", base=inv_avant["graines"]["db_name"],
                   marque=marque, horloge_utc=meta["horloge_utc"], empreintes=empreintes(),
                   compilation="les deux lots compiles par le serveur, rien execute (SET NOEXEC ON)")
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "rapport.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8", newline="\n")
    if sortie_json:
        print(json.dumps(rapport, ensure_ascii=False, indent=1))
    else:
        print("REPETITION W2-70 -- transaction %s : rien ne persiste" % str(data["mode"]).upper())
        print("  base : %s ; application %d ; marque : %s" % (rapport["base"], APP_ID, marque))
        print("  pose (dans la transaction, puis annulee) : %s" % json.dumps(ids_pose))
        print("  retour arriere (dans la meme transaction) : %s" % json.dumps(ids_retour))
        resume_comparaison(cmp_)
        print("  document apres retour arriere identique a l avant : %s" % rap["document_apres_retour_identique"])
        print("  document hors transaction identique a l avant : %s" % rap["document_hors_transaction_identique"])
        print("  lignes des trois types vises identiques avant et apres : %s" % rap["lignes_des_types_vises_identiques"])
        print("  compteurs avant = apres : %s (%s)" % (rap["compteurs"]["identiques"], json.dumps(rap["compteurs"]["avant"])))
        print("  graines d identite consommees : %s" % json.dumps(rap["graines"]["consommees"]))
        print("  VERDICT : %s" % ("VERT" if ok else "ROUGE"))
    return 0 if ok else 1


def comparer_mode(lecteur, avant, apres, sortie_json, exps):
    m = modele()
    ta, ca = m.lire_texte_document(lecteur, avant)
    tb, cb = m.lire_texte_document(lecteur, apres)
    c = comparer_documents(ta, tb, exps)
    c["diff"] = [d for d in difflib.unified_diff(ta.splitlines(), tb.splitlines(), "avant", "apres", lineterm="", n=0)][:80]
    c["resultat_lecteur"] = [ca, cb]
    ok = c["ok"] and ca == 0 and cb == 0
    if sortie_json:
        print(json.dumps(dict(c, ok=ok), ensure_ascii=False, indent=1))
    else:
        print("COMPARAISON -- W2-70, critere 3 de #2581 (hors ligne)")
        resume_comparaison(c)
        print("  resultat du lecteur (avant, apres) : %s" % c["resultat_lecteur"])
        print("  difference des deux documents (%d ligne(s) affichee(s) au plus) :" % len(c["diff"]))
        for d in c["diff"]:
            print("    " + d)
        print("  VERDICT : %s" % ("VERT" if ok else "ROUGE"))
    return 0 if ok else 1


def retour_arriere_mode(cs, lecteur, dossier, avant, appliquer, sortie_json, feu_vert, exps):
    m = modele()
    sql, params = lot_retour_arriere()
    if not appliquer:
        res = m.executer(cs, "rollback", [{"label": "presence", "collect": "rows", "sql": SQL_PRESENCE, "params": params},
                                          {"label": "usage", "collect": "rows", "sql": SQL_USAGE, "params": params}],
                         lecture=True)["results"]
        presence, usage = res[0]["rows"], res[1]["rows"][0]
        print("RETOUR ARRIERE -- ECRIT, NON APPLIQUE (lecture seule)")
        print("  types du plan presents : %s" % json.dumps(presence))
        print("  ce qui en depend : %s" % json.dumps(usage))
        print("  le lot supprime %d champ(s) et le type cree, puis la transaction si plus rien ne la refere ; "
              "les deux types existants restent, leur champ de cle parti ; il refuse sur toute entite, valeur, "
              "relation, historique ou metadata." % N_CHAMPS)
        m.compiler_lots(cs, [("retour-arriere", sql, params)])
        print("  le lot compile sur ce serveur (SET NOEXEC ON) : rien execute")
        return 0
    # P23-99: the heaviest gesture of the tool is guarded like the pose. The named green
    # light, refused before a base is looked for.
    m.garde_feu_vert(feu_vert, "le retour arriere")
    if dossier is None:
        # A committed rollback is judged on a document READ after it, never on the lot's
        # own report alone (found 2026-12-28 by the neutralisation bench: without --dir the
        # reader was not played and the verdict said green whatever the base held).
        raise SystemExit("REFUS: le retour arriere applique relit le document apres lui -- --dir est exigee "
                         "(sans lui, le verdict ne reposerait que sur le rapport du lot)")

    # Compiled by the server before it is applied, like the pose (found 2026-12-28 while
    # reading the neutralisation bench: only the non-applied branch compiled the lot).
    m.compiler_lots(cs, [("retour-arriere", sql, params)])

    data = m.executer(cs, "commit", [{"label": "retour-arriere", "collect": "rows", "sql": sql, "params": params}])
    ids = data["results"][0]["rows"][0]
    code_doc, identique = None, None
    rapport = {"mode": "retour arriere (transaction commit)", "identites": ids, "horloge_utc": horloge(),
               "empreintes": empreintes()}
    if dossier:
        texte, code_doc, _c = m.lire_document(cs, lecteur, dossier, dict(empreintes(), mode="retour-arriere"))
        rapport["resultat_lecteur"] = code_doc
        rapport["etat_cle"] = etat_cle(texte, exps)
        if avant:
            identique = m.lire_texte_document(lecteur, avant)[0] == texte
            rapport["document_identique_a_avant_pose"] = identique
    ok = verdict_retour(ids, [code_doc] if code_doc is not None else [], identique)
    if sortie_json:
        print(json.dumps(dict(rapport, ok=ok), ensure_ascii=False, indent=1))
    else:
        print("RETOUR ARRIERE -- APPLIQUE : %s" % json.dumps(ids))
        print("  VERDICT : %s" % ("VERT" if ok else "ROUGE"))
    return 0 if ok else 1


def _rangees_visees(inv):
    """The identity of the two EXISTING types as the inventory reads them -- by Name, the
    created type left out: a pose must not move them (their rows are not written). After a
    commit the inventory also holds the row of the created type: compared whole, the list
    grew from two rows to three and no committed pose could be green (2026-12-28)."""
    return [{k: r[k] for k in ("type_id", "static_name", "type_name", "trans_created", "trans_modified",
                               "trans_deleted")} for r in inv["cible"]
            if (r["type_name"] or "").casefold() in _noms_existants()]


def pose_mode(cs, lecteur, dossier, marque, feu_vert, appliquer, sortie_json, exps):
    m = modele()
    m.garde_feu_vert(feu_vert)
    if not appliquer:
        print("POSE W2-70 -- rien fait : --appliquer absent. La pose exige --appliquer ET --feu-vert <source>.")
        return 0
    marque = marque or (PREFIXE + "pose-" + horloge())
    print("POSE W2-70 -- etape 1/2 : repetition annulee")
    if repetition_mode(cs, lecteur, dossier / "repetition", marque + "-repetition", False, exps) != 0:
        raise SystemExit("REFUS: la repetition annulee est rouge -- rien n est commite")
    inv = inventaire(cs)
    garde_avant_pose(inv)
    ordres = {nom: ordre_attendu(inv, nom) for nom, _cle, _a in EXISTANTS}
    meta = dict(empreintes(), mode="pose", marque=marque, feu_vert=feu_vert, horloge_utc=horloge())
    avant, code_avant, colonnes = m.lire_document(cs, lecteur, dossier / "avant", meta)
    vu = lecteur.columns_by_table(colonnes)
    sql_pose, params = lot_pose(marque)
    m.compiler_lots(cs, [("pose", sql_pose, params), ("retour-arriere", *lot_retour_arriere())])
    print("POSE W2-70 -- etape 2/2 : lot commite (feu vert : %s)" % feu_vert)
    data = m.executer(cs, "commit", [{"label": "pose", "collect": "rows", "sql": sql_pose, "params": params}]
                      + m.etapes_lectures(lecteur, vu))
    r = data["results"]
    n = len(lecteur.QUERIES)
    ids = r[0]["rows"][0]
    texte_pose, code_pose = m.jeu_document(lecteur, colonnes, [x["rows"] for x in r[1:n + 1]], dossier / "pose", meta)
    apres, code_apres, _c = m.lire_document(cs, lecteur, dossier / "apres", meta)
    inv_apres = inventaire(cs)
    ecarts = m.ecarts_compteurs(inv["compteurs"], inv_apres["compteurs"], DELTA_COMPTEURS)
    dans = comparer_documents(avant, texte_pose, exps)
    hors = comparer_documents(avant, apres, exps)
    rangees = _rangees_visees(inv) == _rangees_visees(inv_apres)
    ordres_poses = (ids.get("Order1") == ordres[EXISTANTS[0][0]] and ids.get("Order2") == ordres[EXISTANTS[1][0]])
    # The created type, READ AGAIN outside the transaction: the rehearsal cannot show what
    # a commit leaves behind.
    poses = _type_cree_de(inv_apres["cible"])
    cree_lu = (len(poses) == 1 and poses[0]["type_id"] == ids.get("CreatedTypeId")
               and poses[0]["n_attributes_live"] == len(VIRTUE["Fields"]) and poses[0]["entities"] == 0
               and poses[0]["trans_created"] == ids.get("TransactionId"))
    ok = verdict_pose(dans, hors, (code_avant, code_pose, code_apres), ecarts, rangees, ordres_poses, ids, cree_lu)
    rapport = {"mode": "pose (transaction commit)", "base": inv["graines"]["db_name"], "marque": marque,
               "feu_vert": feu_vert, "horloge_utc": meta["horloge_utc"], "identites_posees": ids,
               "ordres_attendus": {nom: ordres[nom] for nom, _cle, _a in EXISTANTS},
               "type_cree_lu_hors_transaction": poses,
               "lignes_des_deux_types_existants_inchangees": rangees,
               "comparaison_dans_la_transaction": _sans_notes(dans),
               "comparaison_hors_transaction": _sans_notes(hors),
               "compteurs": {"avant": inv["compteurs"], "apres": inv_apres["compteurs"],
                             "attendus": dict(DELTA_COMPTEURS), "ecarts": ecarts},
               "etat_cle_apres": hors["etat_cle_apres"], "lignes_visees_apres": inv_apres["cible"],
               "resultat_lecteur": [code_avant, code_pose, code_apres], "empreintes": empreintes()}
    (dossier / "rapport-pose.json").write_text(json.dumps(dict(rapport, ok=ok), ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf-8", newline="\n")
    if sortie_json:
        print(json.dumps(dict(rapport, ok=ok), ensure_ascii=False, indent=1))
    else:
        print("POSE W2-70 -- commitee : %s" % json.dumps(ids))
        print("  dans la transaction :")
        resume_comparaison(dans)
        print("  hors transaction :")
        resume_comparaison(hors)
        print("  lignes des deux types existants inchangees (leurs champs ajoutes seuls s ajoutent) : %s" % rangees)
        print("  compteurs : deplacement attendu des types (1), des champs (%d) et des transactions (1) ; %s"
              % (DELTA_COMPTEURS["n_attributes"], "aucun autre ecart" if not ecarts else "ECARTS : " + " ; ".join(ecarts)))
        print("  VERDICT : %s" % ("VERT" if ok else "ROUGE"))
    if not ok:
        print("ECART APRES COMMIT -- retour arriere requis :")
        print("  " + COMMANDE_RETOUR % pathlib.Path(__file__).name)
    return 0 if ok else 1


# ------------------------------------------------------------------ self-test
# An in-memory application 60 on the MEASURED shape of 2026-12-28: the two types the plan
# touches field for field (a name with a space on Scenario, none of its export's elements
# declared), a 26-character name and title marks on App-Resources, a `Pk` on ANOTHER type
# (Change Proposal), readable StaticNames on the types posed by #2580, one deleted type.
# Every mode then runs on it end to end: the model's harness is answered from the fixtures,
# the documents are the reader's own, and no server is reached.
CHAMPS_FALLACY = (("Name", "String", True), ("Description", "String", False), ("Example", "String", False),
                  ("Parent", "Entity", False), ("Order", "Number", False), ("Original", "Entity", False),
                  ("Difficulty", "Number", False), ("Family", "Entity", False), ("Subfamily", "Entity", False),
                  ("SubsubFamily", "Entity", False), ("Card", "Boolean", False), ("Date", "DateTime", False),
                  ("Author", "Entity", False), ("Licence", "Entity", False))
CHAMPS_SCENARIO = (("Title", "String", True), ("Category", "Entity", False), ("Subcategory", "Entity", False),
                   ("Original", "Entity", False), ("Smooth talker", "String", False), ("Drawer", "String", False),
                   ("Context", "String", False), ("Issue", "String", False), ("Suggestion", "String", False))
CHAMPS_RESSOURCES = (("RuleSummary", "String", True), ("RuleMaterial", "String", False), ("RuleInstallation", "String", False),
                     ("RuleContent", "String", False), ("RuleVariants", "String", False), ("Licence", "String", False),
                     ("Author", "String", False), ("RuleMemoCard", "String", False), ("RuleMemoInstructions", "String", False),
                     ("RuleMemoCardFileNamePrefix", "String", False), ("RuleMemoCardDownload", "String", False))
CHAMPS_PROPOSITION = (("Dataset", "String", False), ("Pk", "String", False), ("Column", "String", False),
                      ("CurrentValue", "String", False), ("ProposedValue", "String", True), ("Reason", "String", False),
                      ("State", "String", False), ("PrUrl", "Hyperlink", False), ("Author", "String", False),
                      ("CreatedAt", "DateTime", False))
CHAMPS_VOTE = (("Proposal", "Entity", False), ("Voter", "String", True), ("Value", "Number", False),
               ("CreatedAt", "DateTime", False))
ID_VIRTUE, ID_FALLACY, ID_SCENARIO = 396, 376, 380
N_GARDES_POSE, N_GARDES_RETOUR = 30, 27
FEU = "#issuecomment-8135852922"


def jeux_fictifs(lecteur, avec_nouveaux=True):
    """An in-memory base on the measured shape of application 60 (2026-12-28)."""
    types = [
        {"type_id": 369, "type_name": "App-Resources", "static_name": "App-Resources", "deleted_id": None, "entities": 5},
        {"type_id": 393, "type_name": "Change Proposal", "static_name": "ChangeProposal", "deleted_id": None, "entities": 0},
        {"type_id": ID_FALLACY, "type_name": "Fallacy", "static_name": "ce2041a3-622e-428c-809a-9e0cff5648a2",
         "deleted_id": None, "entities": 1013},
        {"type_id": ID_SCENARIO, "type_name": "Scenario", "static_name": "7c936cb0-e125-4597-9fcf-cf0e244da5e0",
         "deleted_id": None, "entities": 0},
        {"type_id": 394, "type_name": "Vote", "static_name": "Vote", "deleted_id": None, "entities": 0},
        {"type_id": 385, "type_name": "Deleted Type", "static_name": "33333333-3333-3333-3333-333333333333",
         "deleted_id": 700, "entities": 0},
    ]
    attrs = []

    def ajoute(type_id, champs, premier_id, ordres=None):
        for k, (nom, typ, titre) in enumerate(champs):
            attrs.append({"attribute_id": premier_id + k, "attribute_name": nom, "attribute_type": typ,
                          "sort_order": (ordres[k] if ordres else k), "is_title": titre, "type_id": type_id,
                          "deleted_id": None})
    ajoute(369, CHAMPS_RESSOURCES, 1894, (0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11))
    ajoute(393, CHAMPS_PROPOSITION, 2133)
    ajoute(ID_FALLACY, CHAMPS_FALLACY, 1918)
    ajoute(ID_SCENARIO, CHAMPS_SCENARIO, 1950)
    ajoute(394, CHAMPS_VOTE, 2143)
    if avec_nouveaux:
        # D3: the pose RENAMES one existing field of Scenario: the after-state carries the
        # new name -- same type, same order, same title. The row is the same row (1954).
        for a in attrs:
            if a["type_id"] == ID_SCENARIO and a["attribute_name"] == "Smooth talker":
                a["attribute_name"] = "SmoothTalker"
        pid = 2200
        for tid, (nom, _cle, _autres) in zip((ID_FALLACY, ID_SCENARIO), EXISTANTS):
            depart = len(CHAMPS_FALLACY if tid == ID_FALLACY else CHAMPS_SCENARIO)
            for k, (nom_champ, typ, titre) in enumerate(ajouts_de(nom)):
                attrs.append({"attribute_id": pid, "attribute_name": nom_champ, "attribute_type": typ,
                              "sort_order": depart + k, "is_title": titre, "type_id": tid, "deleted_id": None})
                pid += 1
        types.append({"type_id": ID_VIRTUE, "type_name": VIRTUE["Name"], "static_name": VIRTUE["StaticName"],
                      "deleted_id": None, "entities": 0})
        ajoute(ID_VIRTUE, VIRTUE["Fields"], pid)
    return {"columns": modele()._colonnes_fictives(lecteur), "types": types, "attributes": attrs,
            "translations": [{"type_id": 369, "attribute_name": nom, "translated_values": 7, "dimensions": 7}
                            for nom, _t, _x in CHAMPS_RESSOURCES],
            "relations": [],
            "valueshape": [],
            "dimensions": [{"dimension_id": 1, "zone_id": 3, "name": "French", "external_key": "fr-fr",
                            "culture_code": "fr-fr", "active": True}]}


def _champ(jeu, type_id, nom):
    return next(a for a in jeu["attributes"] if a["type_id"] == type_id and a["attribute_name"] == nom)


def _type(jeu, statique):
    return next(t for t in jeu["types"] if t["static_name"] == statique)


def _ote(jeu, type_id, nom):
    jeu["attributes"] = [a for a in jeu["attributes"] if not (a["type_id"] == type_id and a["attribute_name"] == nom)]


def _avant(a, b, texte):
    """`a` stands before `b` in `texte`, and both are there. A control FAILS when what it
    watches is gone -- it never raises (2026-12-28: `str.index` broke the suite on a
    mutated lot instead of turning it red)."""
    ia, ib = texte.find(a), texte.find(b)
    return ia != -1 and ib != -1 and ia < ib


def _inventaire_fictif():
    """The inventory of the fictitious base BEFORE the pose, as `lire_inventaire` shapes it."""
    fallacy = {"type_id": ID_FALLACY, "static_name": "ce2041a3-622e-428c-809a-9e0cff5648a2", "type_name": "Fallacy",
               "trans_created": 683, "trans_modified": None, "trans_deleted": None, "n_attributes_all": 14,
               "n_attributes_live": 14, "max_order": 13, "entities": 1013, "n_key1": 0, "n_key2": 0,
               "n_ancien1": 0, "n_nouveau1": 0}
    scenario = {"type_id": ID_SCENARIO, "static_name": "7c936cb0-e125-4597-9fcf-cf0e244da5e0", "type_name": "Scenario",
                "trans_created": 683, "trans_modified": None, "trans_deleted": None, "n_attributes_all": 9,
                "n_attributes_live": 9, "max_order": 8, "entities": 0, "n_key1": 0, "n_key2": 0,
                "n_ancien1": 1, "n_nouveau1": 0}
    return {"compteurs": {"entities": 12150, "n_values": 16500, "n_dimensions": 7000, "n_relationships": 2400,
                          "n_history": 12406, "n_transactions": 991, "n_types": 395, "n_attributes": 2117},
            "graines": {"type_seed": 394, "attribute_seed": 2146, "transaction_seed": 991, "db_name": "Fixture"},
            "application": [{"AppId": 60, "Name": "x", "ZoneId": 3}],
            "cible": [fallacy, scenario],
            "homonymes": [], "types_vivants": 15, "declarations": list(modele().TYPES_DECLARES), "declencheurs": [],
            "colonnes": set(COLONNES_LOTS), "relations": {"n_relationship_rows": 2400, "n_entity_values": 0},
            "meta_tx": [{"champ_tx": 683, "champs": 68, "avec_metadata": 68}, {"champ_tx": 881, "champs": 14,
                         "avec_metadata": 0}],
            "meta_cibles": [{"target_type_id": 2, "n_meta": 144, "n_fields": 73}]}


def _inventaire_apres():
    """The inventory of the fictitious base once the pose is COMMITTED: the two existing
    rows untouched, the created type read OUTSIDE the transaction, counters and seeds moved."""
    i = copy.deepcopy(_inventaire_fictif())
    i["compteurs"] = dict(i["compteurs"], n_types=396, n_attributes=2117 + N_CHAMPS, n_transactions=992)
    i["graines"] = dict(i["graines"], type_seed=395, attribute_seed=2146 + N_CHAMPS, transaction_seed=992)
    i["types_vivants"] = 16
    # The rename is written: the old name is gone, the new one is there.
    i["cible"][1].update(n_ancien1=0, n_nouveau1=1)
    i["cible"].append(_cree_lu())
    i["homonymes"].append({"type_id": 395, "static_name": VIRTUE["StaticName"], "type_name": VIRTUE["Name"],
                           "trans_deleted": None})
    return i


def _cree_lu():
    """The inventory row of the created type once the pose is committed: five fields, no
    entity, created by the pose's transaction (992, as `_ids` says)."""
    return {"type_id": 395, "static_name": VIRTUE["StaticName"], "type_name": VIRTUE["Name"],
            "trans_created": 992, "trans_modified": None, "trans_deleted": None, "n_attributes_all": 5,
            "n_attributes_live": 5, "max_order": 4, "entities": 0, "n_key1": 0, "n_key2": 0,
            "n_ancien1": 0, "n_nouveau1": 0}


def _rowsets(inv):
    """An inventory as the twelve rowsets the harness hands to `lire_inventaire`."""
    return {"compteurs": [inv["compteurs"]], "graines": [inv["graines"]], "application": inv["application"],
            "cible": inv["cible"], "homonymes": inv["homonymes"], "type_vivants": [{"n_live": inv["types_vivants"]}],
            "declarations": [{"Type": t} for t in inv["declarations"]], "declencheurs": inv["declencheurs"],
            "colonnes": [{"table_name": t, "column_name": c} for t, c in sorted(inv["colonnes"])],
            "relations": [inv["relations"]], "meta_tx": inv["meta_tx"], "meta_cibles": inv["meta_cibles"]}


def _ids():
    return ({"TransactionId": 992, "Type1Id": ID_FALLACY, "Type2Id": ID_SCENARIO, "CreatedTypeId": 395, "Order1": 14,
             "Order2": 9, "Attributes": N_CHAMPS, "DistinctAttributeIds": N_CHAMPS, "Renamed1AttributeId": 1954},
            {"Type1Id": ID_FALLACY, "Type2Id": ID_SCENARIO, "CreatedTypeId": 395, "AttributesDeleted": N_CHAMPS,
             "TransactionDeleted": 1})


# (name, mutation of the after-sets, the label the comparator must raise -- None for a
# change of content, which must stay green).
MUTANTS_COMPARATEUR = (
    ("un ancien type non vise change le type d un champ",
     lambda j: _champ(j, 393, "State").__setitem__("attribute_type", "Number"), "CHAMPS MODIFIES"),
    ("un ancien type non vise change l ordre d un champ",
     lambda j: _champ(j, 393, "Reason").__setitem__("sort_order", 7), "CHAMPS MODIFIES"),
    ("un ancien type non vise deplace son titre",
     lambda j: _champ(j, 394, "Voter").__setitem__("is_title", False), "CHAMPS MODIFIES"),
    ("un ancien type non vise gagne un champ",
     lambda j: j["attributes"].append({"attribute_id": 2300, "attribute_name": "Sneaky", "attribute_type": "String",
                                       "sort_order": 4, "is_title": False, "type_id": 394, "deleted_id": None}),
     "CHAMPS MODIFIES"),
    ("le type numero 1 ne gagne pas sa cle", lambda j: _ote(j, ID_FALLACY, "Pk"), "CHAMPS AJOUTES"),
    ("la cle du type numero 1 est inseree au milieu et non a la fin",
     lambda j: _champ(j, ID_FALLACY, "Pk").__setitem__("sort_order", 13), "CHAMPS AJOUTES"),
    ("la cle du type numero 1 devient le titre",
     lambda j: (_champ(j, ID_FALLACY, "Pk").__setitem__("is_title", True),
                _champ(j, ID_FALLACY, "Name").__setitem__("is_title", False)),
     "CHAMPS AJOUTES"),
    ("la cle du type numero 1 est un nombre",
     lambda j: _champ(j, ID_FALLACY, "Pk").__setitem__("attribute_type", "Number"), "CHAMPS AJOUTES"),
    ("la cle du type numero 1 porte une marque de traduction",
     lambda j: j["translations"].append({"type_id": ID_FALLACY, "attribute_name": "Pk", "translated_values": 1,
                                         "dimensions": 1}),
     "CHAMPS AJOUTES"),
    ("le type numero 1 gagne un deuxieme champ",
     lambda j: j["attributes"].append({"attribute_id": 2301, "attribute_name": "Also", "attribute_type": "String",
                                       "sort_order": 15, "is_title": False, "type_id": ID_FALLACY, "deleted_id": None}),
     "CHAMPS AJOUTES"),
    ("un champ de avant du type numero 1 change de marque",
     lambda j: j["translations"].append({"type_id": ID_FALLACY, "attribute_name": "Name", "translated_values": 2,
                                         "dimensions": 1}),
     "CHAMPS AJOUTES"),
    ("le type numero 2 ne gagne pas sa cle", lambda j: _ote(j, ID_SCENARIO, "ScenarioGuid"), "CHAMPS AJOUTES"),
    # D3: the rename is read field by field -- a field before, a field after: same type, same
    # order, same title, a new name.
    ("le renommage du type numero 2 n est pas ecrit (l ancien nom reste)",
     lambda j: _champ(j, ID_SCENARIO, "SmoothTalker").__setitem__("attribute_name", "Smooth talker"), "CHAMPS AJOUTES"),
    ("le champ renomme du type numero 2 prend un nom tiers",
     lambda j: _champ(j, ID_SCENARIO, "SmoothTalker").__setitem__("attribute_name", "SmoothTalker!"), "CHAMPS AJOUTES"),
    ("le champ renomme du type numero 2 change de type",
     lambda j: _champ(j, ID_SCENARIO, "SmoothTalker").__setitem__("attribute_type", "Number"), "CHAMPS AJOUTES"),
    ("le champ renomme du type numero 2 change d ordre",
     lambda j: _champ(j, ID_SCENARIO, "SmoothTalker").__setitem__("sort_order", 3), "CHAMPS AJOUTES"),
    ("le champ renomme du type numero 2 devient le titre",
     lambda j: _champ(j, ID_SCENARIO, "SmoothTalker").__setitem__("is_title", True), "CHAMPS AJOUTES"),
    ("le champ renomme du type numero 2 disparait",
     lambda j: _ote(j, ID_SCENARIO, "SmoothTalker"), "CHAMPS AJOUTES"),
    ("le nom nouveau est porte par un champ NOUVEAU, l ancien restant (un ajout, et non un renommage)",
     lambda j: j["attributes"].append({"attribute_id": 2303, "attribute_name": "SmoothTalker", "attribute_type": "String",
                                       "sort_order": 3, "is_title": False, "type_id": ID_SCENARIO, "deleted_id": None}),
     "CHAMPS AJOUTES"),
    ("la cle du type numero 2 devient le titre",
     lambda j: _champ(j, ID_SCENARIO, "ScenarioGuid").__setitem__("is_title", True), "CHAMPS AJOUTES"),
    ("la cle du type numero 2 est un nombre",
     lambda j: _champ(j, ID_SCENARIO, "ScenarioGuid").__setitem__("attribute_type", "Number"), "CHAMPS AJOUTES"),
    ("la cle du type numero 2 porte une marque de traduction",
     lambda j: j["translations"].append({"type_id": ID_SCENARIO, "attribute_name": "ScenarioGuid", "translated_values": 1,
                                         "dimensions": 1}),
     "CHAMPS AJOUTES"),
    ("le champ renomme du type numero 2 porte une marque de traduction",
     lambda j: j["translations"].append({"type_id": ID_SCENARIO, "attribute_name": "SmoothTalker", "translated_values": 1,
                                         "dimensions": 1}),
     "CHAMPS AJOUTES"),
    ("le type numero 2 gagne un champ de trop",
     lambda j: j["attributes"].append({"attribute_id": 2302, "attribute_name": "Also", "attribute_type": "String",
                                       "sort_order": 14, "is_title": False, "type_id": ID_SCENARIO, "deleted_id": None}),
     "CHAMPS AJOUTES"),
    ("un champ du plan manque", lambda j: _ote(j, ID_VIRTUE, "Example"), "CHAMPS DU PLAN"),
    ("la cle du plan manque", lambda j: _ote(j, ID_VIRTUE, "Pk"), "ETAT CLE"),
    ("un champ du plan change de type",
     lambda j: _champ(j, ID_VIRTUE, "Parent").__setitem__("attribute_type", "String"), "CHAMPS DU PLAN"),
    ("le titre du plan se deplace",
     lambda j: (_champ(j, ID_VIRTUE, "Name").__setitem__("is_title", False),
                _champ(j, ID_VIRTUE, "Description").__setitem__("is_title", True)),
     "CHAMPS DU PLAN"),
    ("le champ Pk du plan n est pas le dernier", lambda j: _champ(j, ID_VIRTUE, "Pk").__setitem__("sort_order", 3),
     "CHAMPS DU PLAN"),
    ("un deuxieme type apparait",
     lambda j: j["types"].append({"type_id": 397, "type_name": "Intruder", "static_name": "Intruder",
                                  "deleted_id": None, "entities": 0}), "NOUVEAUX TYPES"),
    ("le type nouveau n est pas celui du plan",
     lambda j: _type(j, VIRTUE["StaticName"]).__setitem__("static_name", "44444444-4444-4444-4444-444444444444"),
     "NOUVEAUX TYPES"),
    ("un ancien type disparait",
     lambda j: j.__setitem__("types", [t for t in j["types"] if t["type_id"] != 394]), "TYPE DISPARU"),
    ("un ancien type est renomme",
     lambda j: _type(j, "ChangeProposal").__setitem__("type_name", "ChangeProposalX"), "TYPE RENOMME"),
    ("le type nouveau porte une entite", lambda j: _type(j, VIRTUE["StaticName"]).__setitem__("entities", 1),
     "ENTITES NOUVELLES"),
    ("le type nouveau change de nom affiche", lambda j: _type(j, VIRTUE["StaticName"]).__setitem__("type_name", "Virtues"),
     "NOM DU PLAN"),
    ("deux types vivants portent le nom d un export",
     lambda j: j["types"].append({"type_id": 398, "type_name": "FALLACY", "static_name": "66666666-6666-6666-6666-666666666666",
                                  "deleted_id": None, "entities": 0}), "ETAT CLE : plusieurs"),
    ("une ligne hors des types change", lambda j: j["dimensions"][0].__setitem__("name", "Francais"), "HORS TYPES"),
    ("un type supprime de plus est ecarte (l en-tete est normalise, son compte non)",
     lambda j: j["types"].append({"type_id": 386, "type_name": "Deleted Too", "static_name": "5555",
                                  "deleted_id": 701, "entities": 0}), "HORS TYPES"),
    ("le nombre d entites d un ancien type change",
     lambda j: _type(j, "ce2041a3-622e-428c-809a-9e0cff5648a2").__setitem__("entities", 1014), None),
    ("le nombre d entites du type Scenario change (contenu)",
     lambda j: _type(j, "7c936cb0-e125-4597-9fcf-cf0e244da5e0").__setitem__("entities", 3), None),
    ("une marque de traduction apparait sur un champ d un ancien type non vise",
     lambda j: j["translations"].append({"type_id": 393, "attribute_name": "State", "translated_values": 2,
                                         "dimensions": 1}), None),
)


class _BaseFictive:
    """The model's harness, over the in-memory base. `executer` answers each step from the
    fixtures, the phase of the base following the steps as the server would: `pose` moves
    it to the after of the plan, `retour-arriere` back. `compiler_lots` records, or refuses.
    Nothing reaches a server; the documents are the reader's own. What is not defined here
    is the model's, unchanged (`etapes_lectures`, `jeu_document`, `ecarts_compteurs`...)."""

    def __init__(self, vrai, lecteur, inventaires, ids_pose, ids_retour, refus_compilation=False,
                 retour_sans_effet=False, derive_apres=None, derive_retour=None, sans_type_lu=False,
                 lecteur_rouge=False, modifie_apres=None, intrus_a=None):
        self.vrai, self.lecteur = vrai, lecteur
        self.jeux = {"avant": jeux_fictifs(lecteur, False), "apres": jeux_fictifs(lecteur, True)}
        if lecteur_rouge:
            # An Entity field that carries values and joins nothing: the reader's own
            # PROBLEME block ("relation NON RESOLUE"), RESULTAT 1.
            for jeu in self.jeux.values():
                jeu["valueshape"].append({"owner_type_id": ID_FALLACY, "attribute_name": "Parent", "n_values": 3})
        self.ids = {"pose": ids_pose, "retour-arriere": ids_retour}
        self.refus_compilation, self.retour_sans_effet = refus_compilation, retour_sans_effet
        self.derive_apres, self.derive_retour = derive_apres, derive_retour
        self.retour_vu, self.phase, self.journal = False, "avant", []
        # `intrus_a` (an inventory number): the created type is FOUND by the nth inventory
        # of the base before the pose -- the rehearsal's two read clean, the pose's own
        # does not. `modifie_apres` (a dict): what the commit moved on the first targeted
        # row, read after it.
        self.intrus_a, self.inventaires_avant = intrus_a, 0
        self.rowsets = {}
        for phase, inv in inventaires.items():
            i = copy.deepcopy(inv)
            if phase == "apres" and sans_type_lu:
                i["cible"] = [r for r in i["cible"] if not _type_cree_de([r])]
                i["homonymes"] = []
            if phase == "apres" and modifie_apres:
                i["cible"][0].update(modifie_apres)
            self.rowsets[phase] = _rowsets(i)

    def lire_connection_string(self, chemin):
        return "Server=fictif"

    def __getattr__(self, nom):
        return getattr(self.vrai, nom)

    def garde_feu_vert(self, texte, geste="la pose"):
        return self.vrai.garde_feu_vert(texte, geste)

    def compiler_lots(self, cs, lots):
        self.journal.append(("compilation", tuple(n for n, _s, _p in lots)))
        if self.refus_compilation:
            raise SystemExit("COMPILATION REFUSEE (rien execute)")

    def executer(self, cs, mode, steps, lecture=False, motif="TRANSACTION ANNULEE"):
        res = []
        sql_inventaire = {e["label"]: e["sql"] for e in etapes_inventaire()}
        for e in steps:
            lb = e["label"]
            if lb.startswith("noexec") or lb.startswith("compilation-"):
                self.journal.append(("compile", lb))
                continue
            self.journal.append((mode, lb))
            # `relations` names both an inventory step and one of the reader's queries: the
            # SQL of the step tells them apart, its label cannot.
            if sql_inventaire.get(lb) == e["sql"]:
                lignes = copy.deepcopy(self.rowsets[self.phase][lb])
                if lb == "compteurs":
                    derivee = self.derive_retour if (self.phase == "avant" and self.retour_vu) else (
                        self.derive_apres if self.phase == "apres" else None)
                    lignes = [dict(lignes[0], **derivee)] if derivee else lignes
                if lb == "meta_cibles" and self.phase == "avant":
                    self.inventaires_avant += 1
                    if self.intrus_a is not None and self.inventaires_avant == self.intrus_a - 1:
                        deja = _inventaire_fictif()
                        deja["cible"].append(_cree_lu())
                        self.rowsets["avant"] = _rowsets(deja)
                res.append({"label": lb, "rows": lignes})
            elif lb in self.lecteur.QUERIES:
                res.append({"label": lb, "rows": copy.deepcopy(self.jeux[self.phase][lb])})
            elif lb == "columns":
                res.append({"label": lb, "rows": copy.deepcopy(self.jeux["avant"]["columns"])})
            elif lb == "presence":
                res.append({"label": lb, "rows": []})
            elif lb == "usage":
                res.append({"label": lb, "rows": [{"entities_du_type_cree": 0, "champs_poses_vivants": 0,
                                                   "valeurs_des_champs_poses": 0, "relations_des_champs_poses": 0}]})
            elif lb in self.ids:
                res.append({"label": lb, "rows": [dict(self.ids[lb])]})
                if lb == "pose":
                    self.phase = "apres"
                else:
                    self.retour_vu = True
                    if not self.retour_sans_effet:
                        self.phase = "avant"
            else:
                raise IndexError("etape inconnue du harnais fictif : %s" % lb)
        return {"mode": mode, "results": res}

    def lire_document(self, cs, lecteur, dossier, meta):
        """The model's `lire_document`, on this base: the reader's document from the rowsets
        of the current phase, written under `dossier` as the model writes it."""
        colonnes = self.executer(cs, "rollback", [{"label": "columns", "collect": "rows", "sql": "x", "params": {}}],
                                 lecture=True)["results"][0]["rows"]
        vu = lecteur.columns_by_table(colonnes)
        res = self.executer(cs, "rollback", self.vrai.etapes_lectures(lecteur, vu), lecture=True)["results"]
        return self.vrai.jeu_document(lecteur, colonnes, [r["rows"] for r in res], dossier, meta) + (colonnes,)


def _sur_base_fictive(base, fonction, *args):
    """Runs `fonction(*args)` with `modele()` answering from `base`, its output captured.
    -> (return value, what it printed, the SystemExit it raised or None)"""
    ancien = globals()["modele"]
    globals()["modele"] = lambda: base
    tampon, code, erreur = io.StringIO(), None, None
    try:
        with contextlib.redirect_stdout(tampon):
            try:
                code = fonction(*args)
            except SystemExit as exc:
                erreur = str(exc.code)
            except Exception as exc:  # noqa: BLE001 -- a control turns red, it never raises
                erreur = "%s: %s" % (type(exc).__name__, exc)
    finally:
        globals()["modele"] = ancien
    return code, tampon.getvalue(), erreur


class _LecteurDiscret:
    """A reader that says 1 WITHOUT writing it in the document. A verdict on the reader's
    exit code is seen only here: a red document read from a file differs by its RESULTAT
    line, and the comparator refuses it as a line outside the types -- whatever the code
    (found 2026-12-28 by the neutralisation bench: the control was green for that reason)."""

    def __init__(self, textes, codes):
        self.textes, self.codes = list(textes), list(codes)

    def load_sets(self, _dossier):
        return None

    def build_report(self, _sets):
        return self.textes.pop(0), self.codes.pop(0)


def _issue(fonction, *args):
    """(the SystemExit a call raises, or None; its return value, or None). Never raises."""
    try:
        return None, fonction(*args)
    except SystemExit as exc:
        return str(exc.code), None
    except Exception as exc:  # noqa: BLE001
        return "%s: %s" % (type(exc).__name__, exc), None


def _json_lu(chemin):
    """The JSON a mode wrote, or None when it is absent or unreadable. A missing report
    turns its control red; it never aborts the suite (the neutralisation bench counts an
    abort as LEVE: the mutant is then seen by no named control)."""
    try:
        return json.loads(pathlib.Path(chemin).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _codes_sortie(sortie):
    """The two reader codes `comparer_mode` prints -- [] when the line is not there."""
    if "resultat du lecteur (avant, apres)" not in sortie:
        return []
    ligne = sortie.split("resultat du lecteur (avant, apres)")[-1].split("\n")[0]
    return [int(x) for x in re.findall(r"\d+", ligne)]


def _avant_journal(journal, a, b):
    return a in journal and b in journal and journal.index(a) < journal.index(b)


def selftest():
    m = modele()
    b = m.Bilan()
    lecteur = charger_lecteur()
    exps = exports()
    marque = PREFIXE + "selftest"

    # ---- the plan
    lignes = lignes_plan(marque)
    ajoutees = [l for l in lignes if l["table"] == "TsDynDataAttribute" and l["ContentTypeId"] != "<type Virtue>"
                and "renommage_de" not in l]
    renommee = [l for l in lignes if "renommage_de" in l]
    type_ligne = next(l for l in lignes if l["table"] == "TsDynDataContentType")
    b.check("plan : 10 lignes = 1 transaction + 1 type + 7 champs + 1 champ renomme",
            len(lignes) == N_LIGNES == 10 and N_CHAMPS == 7)
    b.check("plan : la ligne renommee est une ligne qui EXISTE deja -- le plan la dit, il ne la cree pas",
            len(renommee) == 1 and renommee[0]["renommage_de"] == "Smooth talker"
            and renommee[0]["StaticName"] == "SmoothTalker" and renommee[0]["ContentTypeId"] == "<type Scenario>"
            and renommee[0]["TransModifiedId"] == "<transaction>"
            and renommee[0]["TransCreatedId"] != "<transaction>"
            and renommee[0]["AttributeId"] == "<identite existante>")
    b.check("plan : le type cree a exactement un titre, et c est Name",
            [n for n, _t, ti in VIRTUE["Fields"] if ti] == ["Name"])
    b.check("plan : noms de champs uniques par type",
            all(len({n for n, _t, _x in ajouts_de(nom)}) == len(ajouts_de(nom)) for nom, _cle, _a in EXISTANTS)
            and len({n for n, _t, _x in VIRTUE["Fields"]}) == len(VIRTUE["Fields"]))
    b.check("plan : chaque type de champ est declare par la base ; un nom qui n est pas un type du plan n ajoute rien",
            not ({ty for _n, ty, _x in VIRTUE["Fields"]} | {CLE_TYPE}
                 | {ty for _n, _c, _a in EXISTANTS for _n2, ty, _x in ajouts_de(_n)}) - set(m.TYPES_DECLARES)
            and ajouts_de("Intruder") == [])
    b.check("plan : a Scenario comme a Fallacy, la cle SEULE : le plan ne pose que des cles (decision de la "
            "coordination, D2 = (a)) ; l element que l export de Scenario porte et que son type ne declare pas est "
            "RENOMME (D3) -- il n est plus epingle, il est ecrit",
            [n for n, _t, _x in ajouts_de("Scenario")] == ["ScenarioGuid"]
            and [ty for _n, ty, _x in ajouts_de("Scenario")] == ["String"]
            and ajouts_de("Fallacy") == [("Pk", "String", False)]
            and RENOMMAGES == (("Scenario", "Smooth talker", "SmoothTalker"),)
            and renommages_de("Scenario") == [("Smooth talker", "SmoothTalker")]
            and renommages_de("Fallacy") == []
            and renommages_de("Virtue") == [])
    b.check("plan : chaque cle porte le type String et n est pas titre ; aucune ligne ajoutee a un type existant n est titre",
            all(ajouts_de(nom)[0] == (cle, "String", False) for nom, cle, _a in EXISTANTS)
            and not any(t for _n, _c, _a in EXISTANTS for _n2, _t2, t in ajouts_de(_n))
            and [(l["ContentTypeId"], l["StaticName"], l["Type"]) for l in ajoutees]
            == [("<type Fallacy>", "Pk", "String"), ("<type Scenario>", "ScenarioGuid", "String")])
    b.check("plan : le type cree porte exactement les cinq elements de l export des vertus ; son StaticName est un GUID "
            "epingle, son Name est Virtue",
            [n for n, _t, _x in VIRTUE["Fields"]] == ["Name", "Description", "Example", "Parent", "Pk"]
            and {n for n, _t, _x in VIRTUE["Fields"]} == set(exps["virtues"]["elements"])
            and re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", VIRTUE["StaticName"]) is not None
            and VIRTUE["Name"] == "Virtue")
    b.check("plan : application 60, portee Default, pas globale, rien d herite ni de JSON",
            type_ligne["StaticName"] == VIRTUE["StaticName"] and type_ligne["Name"] == VIRTUE["Name"]
            and type_ligne["AppId"] == APP_ID and type_ligne["Scope"] == "Default" and type_ligne["IsGlobal"] is False
            and type_ligne["InheritContentTypeId"] is None and type_ligne["Json"] is None
            and type_ligne["SysSettings"] is None and lignes[0]["User"] == marque)
    b.check("plan : les ordres du type cree vont de 0 a 4 ; ceux des champs ajoutes suivent le dernier du type",
            [l["SortOrder"] for l in lignes if l["table"] == "TsDynDataAttribute" and l["ContentTypeId"] == "<type Virtue>"]
            == [0, 1, 2, 3, 4]
            and [l["SortOrder"] for l in ajoutees] == ["<premier ordre libre>", "<premier ordre libre>"])
    declares_apres = {"Fallacy": {n for n, _t, _x in CHAMPS_FALLACY} | {n for n, _t, _x in ajouts_de("Fallacy")},
                      "Virtue": {n for n, _t, _x in VIRTUE["Fields"]}}
    # Scenario after the pose: its fields of before, the renamed one under its NEW name,
    # then its key.
    declares_apres["Scenario"] = (({n for n, _t, _x in CHAMPS_SCENARIO}
                                   - {ancien for ancien, _n in renommages_de("Scenario")})
                                  | {nouveau for _a, nouveau in renommages_de("Scenario")}
                                  | {n for n, _t, _x in ajouts_de("Scenario")})
    b.check("plan : chaque cle est celle que son export porte ; apres la pose, les TROIS types declarent TOUS les "
            "elements de leur export (regle stricte) -- pour Scenario grace au renommage, plus grace a sa cle",
            {(exps[n]["type"], exps[n]["cle"]) for n in exps} == {("Fallacy", "Pk"), ("Virtue", "Pk"),
                                                                   ("Scenario", "ScenarioGuid")}
            and {(n, c) for n, c, _a in EXISTANTS} == {("Fallacy", "Pk"), ("Scenario", "ScenarioGuid")}
            and not (set(exps["fallacies"]["elements"]) - declares_apres["Fallacy"])
            and not (set(exps["virtues"]["elements"]) - declares_apres["Virtue"])
            and not (set(exps["scenarii"]["elements"]) - declares_apres["Scenario"])
            and "Smooth talker" not in declares_apres["Scenario"] and "SmoothTalker" in declares_apres["Scenario"]
            and exps["virtues"]["n_entites"] == 223 and exps["fallacies"]["n_entites"] == 1408
            and exps["scenarii"]["n_entites"] == 196)
    b.check("plan : l export des scenarii porte neuf elements (#2771) ; le type de 2021 en declare sept, il garde "
            "le neuvieme pour un espace dans le nom et la cle pour la pose (mesure hors ligne)",
            set(exps["scenarii"]["elements"]) == {"Category", "Context", "Drawer", "Issue", "ScenarioGuid",
                                                  "SmoothTalker", "Subcategory", "Suggestion", "Title"}
            and set(exps["scenarii"]["elements"]) & {n for n, _t, _x in CHAMPS_SCENARIO}
            == {"Category", "Context", "Drawer", "Issue", "Subcategory", "Suggestion", "Title"}
            and set(exps["scenarii"]["elements"]) - {n for n, _t, _x in CHAMPS_SCENARIO} == {"ScenarioGuid", "SmoothTalker"})
    b.check("plan : l export des fallacies porte quinze elements dont le type de 2021 en declare quatorze "
            "(P24-204, 31/12 : l export porte aussi Order) ; la cle seule manque (mesure hors ligne)",
            set(exps["fallacies"]["elements"]) == {n for n, _t, _x in CHAMPS_FALLACY} | {"Pk"}
            and len(exps["fallacies"]["elements"]) == 15
            and set(exps["fallacies"]["elements"]) - {n for n, _t, _x in CHAMPS_FALLACY} == {"Pk"})

    # ---- the pose lot, guard by guard. A control watches the CONDITION of each refusal
    # together with its code: a guard whose text is intact but whose condition no longer
    # opens on its THROW (an `IF 1 = 0` slipped before it) is dead, and turns red here.
    sql, params = lot_pose(marque, "2026-12-28T00:00:00")

    def _relire(type_var, nom, typ, ordre, titre):
        return ("WHERE ContentTypeId = %s AND StaticName = %s AND Type = N'%s' AND SortOrder = %s AND IsTitle = %d "
                "AND TransCreatedId = @tx AND TransDeletedId IS NULL) THROW" % (type_var, nom, typ, ordre, titre))

    POSE_GARDES = (
        (1, "le type a creer existe deja (StaticName ou Name)", "(StaticName = @sv OR Name = @nv)) THROW"),
        (2, "le type 1 est unique par son nom", "AND Name = @n1) <> 1 THROW"),
        (3, "le type 1 est vivant", "ContentTypeId = @ct1 AND TransDeletedId IS NOT NULL) THROW"),
        (4, "le type 1 ne porte pas deja un champ du nom de sa cle", "ContentTypeId = @ct1 AND StaticName = @k1) THROW"),
        (5, "le type 2 est unique par son nom", "AND Name = @n2) <> 1 THROW"),
        (6, "le type 2 est vivant", "ContentTypeId = @ct2 AND TransDeletedId IS NOT NULL) THROW"),
        (7, "le type 2 ne porte pas deja un champ du nom de sa cle", "ContentTypeId = @ct2 AND StaticName = @k2) THROW"),
        (8, "la transaction est creee", "IF @@ROWCOUNT <> 1 THROW"),
        (9, "l identite de la transaction est lue", "IF @tx IS NULL THROW"),
        (10, "le champ a renommer est unique dans son type",
         "(SELECT COUNT(*) FROM TsDynDataAttribute WHERE ContentTypeId = @ct2 AND StaticName = @ra1) <> 1 THROW"),
        (11, "le champ a renommer est un String", "AND Type <> N'String') THROW"),
        (12, "le champ a renommer n est pas le titre de son type", "AND IsTitle <> 0) THROW"),
        (13, "le champ a renommer n a jamais ete modifie", "AND TransModifiedId IS NOT NULL) THROW"),
        (14, "le champ a renommer n est pas supprime", "AND TransDeletedId IS NOT NULL) THROW"),
        (15, "le nom nouveau est libre dans le type", "AND StaticName = @rn1) THROW"),
        (16, "le champ a renommer ne porte aucune valeur",
         "FROM TsDynDataValue v JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
         "WHERE a.ContentTypeId = @ct2 AND a.StaticName = @ra1) THROW"),
        (17, "le champ a renommer ne porte aucune relation",
         "FROM TsDynDataRelationship r JOIN TsDynDataAttribute a ON a.AttributeId = r.AttributeId "
         "WHERE a.ContentTypeId = @ct2 AND a.StaticName = @ra1) THROW"),
        (18, "le renommage ecrit une ligne et une seule", "IF @@ROWCOUNT <> 1 THROW"),
        (19, "le champ renomme est relu comme prevu",
         "AND StaticName = @rn1 AND TransModifiedId = @tx AND TransDeletedId IS NULL) THROW"),
        (20, "le type est cree", "IF @@ROWCOUNT <> 1 THROW"),
        (21, "l identite du type cree est lue", "IF @ctv IS NULL THROW"),
        (22, "la cle du type 1 est relue comme prevu", _relire("@ct1", "@k1", "String", "@o1 + 0", 0)),
        (23, "la cle du type 2 est relue comme prevu", _relire("@ct2", "@k2", "String", "@o2 + 0", 0)),
        (24, "le Name du type cree est relu comme prevu", _relire("@ctv", "N'Name'", "String", "0", 1)),
        (25, "la Description du type cree est relue comme prevu", _relire("@ctv", "N'Description'", "String", "1", 0)),
        (26, "l Example du type cree est relu comme prevu", _relire("@ctv", "N'Example'", "String", "2", 0)),
        (27, "le Parent du type cree est relu comme prevu", _relire("@ctv", "N'Parent'", "Entity", "3", 0)),
        (28, "le Pk du type cree est relu comme prevu", _relire("@ctv", "@k1", "String", "4", 0)),
        (29, "le type cree est relu comme prevu",
         "WHERE ContentTypeId = @ctv AND StaticName = @sv AND Name = @nv AND Scope = N'Default' AND AppId = @app "
         "AND IsGlobal = 0 AND TransCreatedId = @tx AND TransDeletedId IS NULL) THROW"),
        (30, "le nombre de champs ecrits est celui du plan", "IF @n <> 7 THROW"),
    )
    codes_p = [int(x) for x in re.findall(r"THROW (\d+),", sql)]
    b.check("pose : 30 gardes THROW, leurs codes vont de 51201 a 51230 sans doublon",
            codes_p == list(range(51201, 51201 + N_GARDES_POSE)))
    for rang, nom, fragment in POSE_GARDES:
        b.check("pose : garde %2d -- %s" % (rang, nom), (fragment + " %d" % (51200 + rang)) in sql)
    POSE_ECRITURES = (
        ("la transaction", "INSERT INTO TsDynDataTransaction ([Timestamp], [User]) VALUES (@ts, @user);"),
        ("la cle du type 1", "VALUES (@k1, N'String', @tx, @ct1, @o1 + 0, 0);"),
        ("la cle du type 2", "VALUES (@k2, N'String', @tx, @ct2, @o2 + 0, 0);"),
        ("le type cree",
         "INSERT INTO TsDynDataContentType (StaticName, Name, Scope, TransCreatedId, AppId, IsGlobal) "
         "VALUES (@sv, @nv, N'Default', @tx, @app, 0);"),
        ("le titre du type cree", "VALUES (N'Name', N'String', @tx, @ctv, 0, 1);"),
        ("la Description du type cree", "VALUES (N'Description', N'String', @tx, @ctv, 1, 0);"),
        ("l Example du type cree", "VALUES (N'Example', N'String', @tx, @ctv, 2, 0);"),
        ("le Parent du type cree", "VALUES (N'Parent', N'Entity', @tx, @ctv, 3, 0);"),
        ("la cle du type cree", "VALUES (@k1, N'String', @tx, @ctv, 4, 0);"),
    )
    for nom, fragment in POSE_ECRITURES:
        b.check("pose : ecriture de %s -- les litteraux et les parametres du plan" % nom, sql.count(fragment) == 1)
    b.check("pose : 1 INSERT transaction, 1 INSERT type, 7 INSERT champs -- et le renommage n est pas un INSERT "
            "(c est un UPDATE sur une ligne qui existe deja)",
            (sql.count("INSERT INTO TsDynDataTransaction"), sql.count("INSERT INTO TsDynDataContentType"),
             sql.count("INSERT INTO TsDynDataAttribute")) == (1, 1, N_CHAMPS)
            and all(("VALUES (%s, N'String', @tx, @ct%d, " % (_literal(n), i)) not in sql
                    for i in (1, 2) for n in noms_renommes()))
    b.check("pose : une seule ecriture hors INSERT -- le renommage -- et rien d autre",
            not re.search(r"\b(DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|REVOKE|DENY)\b", sql, re.I)
            and sql.count("UPDATE TsDynDataAttribute") == 1
            and sql.count("SET StaticName = @rn1, TransModifiedId = @tx") == 1
            and sql.count("WHERE AttributeId = @rid1") == 2)
    b.check("pose : la cle va au premier ordre libre du type, apres sa derniere ligne vivante ou supprimee",
            sql.count("= MAX(SortOrder) + 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct") == 2
            and sql.count("IF @o") == 2 and "@o1 IS NULL SET @o1 = 0;" in sql and "@o2 IS NULL SET @o2 = 0;" in sql)
    b.check("pose : aucun INSERT ne vient avant le dernier refus de localisation ; la transaction est la premiere "
            "ecriture, et le renommage vient apres elle, avant les champs",
            "THROW 51207," in sql and _avant("THROW 51207,", "INSERT INTO TsDynDataTransaction", sql)
            and _avant("INSERT INTO TsDynDataTransaction", "INSERT INTO TsDynDataAttribute (StaticName", sql)
            and _avant("INSERT INTO TsDynDataTransaction", "THROW 51210,", sql)
            and _avant("THROW 51219,", "INSERT INTO TsDynDataAttribute (StaticName", sql)
            and _avant("INSERT INTO TsDynDataContentType", "THROW 51222,", sql)
            and _avant("THROW 51229,", "IF @n <> 7 THROW 51230", sql))
    RENOMMAGE_POSE = ("UPDATE TsDynDataAttribute SET StaticName = @rn1, TransModifiedId = @tx WHERE AttributeId = @rid1 "
                      "AND StaticName = @ra1 AND TransModifiedId IS NULL AND TransDeletedId IS NULL;")
    b.check("pose : le renommage nomme la ligne encore -- son identite, son ancien nom, son etat -- jamais une autre ; "
            "il ecrit le nom nouveau ET la transaction de la pose, comme les entites modifiees de la base",
            RENOMMAGE_POSE in sql and "SELECT @rid1 = AttributeId FROM TsDynDataAttribute WHERE ContentTypeId = @ct2 "
            "AND StaticName = @ra1;" in sql and _avant("THROW 51217,", RENOMMAGE_POSE, sql))
    b.check("pose : le lot rend les identites et les ordres que le verdict lit -- l identite du champ renomme comprise",
            all(("AS %s" % a) in sql for a in ("TransactionId", "Type1Id", "Type2Id", "CreatedTypeId", "Order1", "Order2",
                                               "Attributes", "DistinctAttributeIds", "Renamed1AttributeId")))
    b.check("pose : les valeurs qui localisent sont des parametres, jamais des litteraux -- les deux noms du renommage "
            "compris",
            all(str(v) not in sql for v in params.values())
            and {n for n, v in params.items() if v in (VIRTUE["Name"], VIRTUE["StaticName"], "Fallacy", "Scenario", "Pk",
                                                       "ScenarioGuid", "Smooth talker", "SmoothTalker", APP_ID)}
            == {"@nv", "@sv", "@n1", "@n2", "@k1", "@k2", "@ra1", "@rn1", "@app"})
    b.passe("pose : le lot passe la garde des etapes", m.verifie_etapes, [{"label": "pose", "sql": sql, "params": params}], False)
    b.rouge("pose : refuse comme plan de lecture", m.verifie_etapes, [{"label": "pose", "sql": sql, "params": params}], True)
    b.rouge("pose : une marque etrangere est refusee", garde_marque, "etranger-pose", motif="marque")
    b.passe("pose : une marque de l outil passe", garde_marque, marque)
    b.rouge("pose : une marque de 256 caracteres est refusee (colonne User nvarchar(255), mesuree)",
            garde_marque, PREFIXE + "x" * (256 - len(PREFIXE)), motif="depasse")
    b.passe("pose : une marque de 255 caracteres passe", garde_marque, PREFIXE + "x" * (255 - len(PREFIXE)))
    b.check("marques : celles que l outil ecrit (pose 33 caracteres, repetition 44) tiennent dans la colonne",
            len(PREFIXE + "pose-" + "20261228T000000Z") == 33
            and len(PREFIXE + "pose-" + "20261228T000000Z" + "-repetition") == 44 <= LONGUEUR_MARQUE
            and len(horloge()) == 16)

    # ---- the rollback lot, guard by guard
    sql_r, params_r = lot_retour_arriere()

    def _exactement(i, valeur):
        return "ContentTypeId = @ct%d AND StaticName = %s) <> 1 THROW" % (i, valeur)

    def _de_la_pose(i, valeur):
        return ("ContentTypeId = @ct%d AND StaticName = %s AND (TransCreatedId <> @tx1 OR TransDeletedId IS NOT NULL)) "
                "THROW" % (i, valeur))

    FLAG_CHAMPS = ("UPDATE TsDynDataAttribute SET TransDeletedId = @tx1 WHERE TransCreatedId = @tx1 AND TransDeletedId "
                   "IS NULL AND NOT EXISTS (SELECT 1 FROM TsDynDataValue v WHERE v.AttributeId = "
                   "TsDynDataAttribute.AttributeId) AND NOT EXISTS (SELECT 1 FROM TsDynDataRelationship r WHERE "
                   "r.AttributeId = TsDynDataAttribute.AttributeId);")
    FLAG_TYPE = ("UPDATE TsDynDataContentType SET TransDeletedId = @tx1 WHERE ContentTypeId = @ctv AND TransDeletedId "
                 "IS NULL AND NOT EXISTS (SELECT 1 FROM TsDynDataEntity e WHERE e.ContentTypeId = "
                 "TsDynDataContentType.ContentTypeId);")
    SUPPR_CHAMPS = "DELETE FROM TsDynDataAttribute WHERE TransCreatedId = @tx1 AND TransDeletedId = @tx1;"
    SUPPR_TYPE = ("DELETE FROM TsDynDataContentType WHERE ContentTypeId = @ctv AND StaticName = @sv AND "
                  "TransDeletedId = @tx1;")
    QUEUE_TX = ("IF NOT EXISTS (SELECT 1 FROM TsDynDataContentType WHERE TransCreatedId = @tx1 OR TransModifiedId = @tx1 "
                "OR TransDeletedId = @tx1) AND NOT EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE TransCreatedId = @tx1 "
                "OR TransModifiedId = @tx1 OR TransDeletedId = @tx1) AND NOT EXISTS (SELECT 1 FROM TsDynDataHistory "
                "WHERE TransactionId = @tx1) BEGIN DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx1; "
                "SET @ntx = @@ROWCOUNT; END")
    GARDE_HISTOIRE = ("SELECT @n = COUNT(*) FROM TsDynDataHistory WHERE TransactionId = @tx1 OR (SourceTable <> "
                      "'ToSIC_EAV_Entities' AND (SourceId = @ctv OR SourceId IN (SELECT AttributeId FROM "
                      "TsDynDataAttribute WHERE TransCreatedId = @tx1)));")
    GARDE_METADATA = ("SELECT @n = COUNT(*) FROM TsDynDataEntity md WHERE (md.TargetTypeId = 2 AND md.KeyNumber IN "
                      "(SELECT AttributeId FROM TsDynDataAttribute WHERE TransCreatedId = @tx1)) "
                      "OR (md.TargetTypeId = 4 AND md.KeyGuid = TRY_CAST((SELECT ct.StaticName FROM "
                      "TsDynDataContentType ct WHERE ct.ContentTypeId = @ctv) AS uniqueidentifier));")
    LISTE_CREES = "AND TransDeletedId IS NULL AND StaticName IN (N'Name', N'Description', N'Example', N'Parent', @k1);"
    RETOUR_GARDES = (
        (1, "le type cree est unique par son nom statique", "AND StaticName = @sv) <> 1 THROW"),
        (2, "la transaction de creation du type cree est lue", "IF @tx1 IS NULL THROW"),
        (3, "le type 1 est unique par son nom", "AND Name = @n1) <> 1 THROW"),
        (4, "le type 1 est vivant", "ContentTypeId = @ct1 AND TransDeletedId IS NOT NULL) THROW"),
        (5, "le type 2 est unique par son nom", "AND Name = @n2) <> 1 THROW"),
        (6, "le type 2 est vivant", "ContentTypeId = @ct2 AND TransDeletedId IS NOT NULL) THROW"),
        (7, "la transaction de pose porte la marque de l outil", GARDE_PROVENANCE.split("THROW ")[0] + "THROW"),
        (8, "le type 1 porte exactement le champ pose", _exactement(1, "@k1")),
        (9, "ce champ pose vient de la transaction de pose et n est pas deja marque", _de_la_pose(1, "@k1")),
        (10, "le type 2 porte exactement le champ ScenarioGuid pose", _exactement(2, "@k2")),
        (11, "ce champ vient de la pose et n est pas deja marque", _de_la_pose(2, "@k2")),
        (12, "le type cree porte exactement les cinq champs poses", "IF @n <> 5 THROW"),
        (13, "les champs du type cree sont ceux de la pose", "IF @n <> 5 THROW"),
        (14, "la transaction de pose n a cree qu un type", "WHERE TransCreatedId = @tx1) <> 1 THROW"),
        (15, "la transaction de pose a cree 7 champs vivants", "IF @n <> 7 THROW"),
        (16, "la transaction de pose n a cree que ces 7 champs", "TransCreatedId = @tx1) <> 7 THROW"),
        (17, "aucun historique ne refere la pose", "IF @n <> 0 THROW"),
        (18, "aucune metadata ne vise un champ pose ou le type cree", "IF @n <> 0 THROW"),
        (19, "le champ renomme est unique sous son nouveau nom",
         "(SELECT COUNT(*) FROM TsDynDataAttribute WHERE ContentTypeId = @ct2 AND StaticName = @rn1) <> 1 THROW"),
        (20, "le champ renomme vient de la transaction de pose et n est pas marque",
         "AND (TransModifiedId <> @tx1 OR TransDeletedId IS NOT NULL)) THROW"),
        (21, "l ancien nom est de nouveau libre", "AND StaticName = @ra1) THROW"),
        (22, "l ancien nom est ecrit", "IF @@ROWCOUNT <> 1 THROW"),
        (23, "l ancien nom est relu comme prevu",
         "AND StaticName = @ra1 AND TransModifiedId IS NULL AND TransDeletedId IS NULL) THROW"),
        (24, "aucun champ pose ne porte de valeur ni de relation", "IF @@ROWCOUNT <> 7 THROW"),
        (25, "le type cree ne porte aucune entite", "IF @@ROWCOUNT <> 1 THROW"),
        (26, "les 7 champs sont supprimes", "IF @nd <> 7 THROW"),
        (27, "le type cree est supprime", "IF @@ROWCOUNT <> 1 THROW"),
    )
    codes_r = [int(x) for x in re.findall(r"THROW (\d+),", sql_r)]
    b.check("retour : 27 gardes THROW, leurs codes vont de 52201 a 52227 sans doublon",
            codes_r == list(range(52201, 52201 + N_GARDES_RETOUR)))
    for rang, nom, fragment in RETOUR_GARDES:
        b.check("retour : garde %2d -- %s" % (rang, nom), (fragment + " %d" % (52200 + rang)) in sql_r)
    b.check("retour : la commande conseillee apres un ecart de pose porte le feu vert, --dir et --appliquer",
            COMMANDE_RETOUR.count("--feu-vert <source>") == 1 and COMMANDE_RETOUR.count("--dir <dossier>") == 1
            and COMMANDE_RETOUR.endswith("--appliquer"))
    b.check("retour : refuse une pose dont la transaction ne porte pas la marque de l outil, avant toute ecriture et "
            "avant tout champ",
            sql_r.count(GARDE_PROVENANCE) == 1 and params_r.get("@pre") == PREFIXE
            and _avant(GARDE_PROVENANCE, "ContentTypeId = @ct1 AND StaticName = @k1) <> 1", sql_r)
            and _avant(GARDE_PROVENANCE, FLAG_CHAMPS, sql_r) and _avant(GARDE_PROVENANCE, SUPPR_CHAMPS, sql_r))
    b.check("retour : les champs du type cree sont cherches par leurs noms, sauf sa cle, cherchee comme celle de Fallacy",
            sql_r.count(LISTE_CREES) == 1 and _avant("IF @n <> 5 THROW 52212", LISTE_CREES, sql_r)
            and _avant(LISTE_CREES, "IF @n <> 5 THROW 52213", sql_r))
    b.check("retour : les gardes d usage sont atomiques -- un champ est marque seulement s il n a ni valeur ni relation, "
            "dans UNE instruction, et le compte marque est exige juste apres",
            sql_r.count(FLAG_CHAMPS) == 1 and sql_r.count(FLAG_TYPE) == 1
            and sql_r[sql_r.find(FLAG_CHAMPS) + len(FLAG_CHAMPS):].lstrip().startswith("IF @@ROWCOUNT <> 7 THROW 52224")
            and sql_r[sql_r.find(FLAG_TYPE) + len(FLAG_TYPE):].lstrip().startswith("IF @@ROWCOUNT <> 1 THROW 52225")
            and _avant(GARDE_PROVENANCE, FLAG_CHAMPS, sql_r) and _avant(GARDE_METADATA, FLAG_CHAMPS, sql_r)
            and _avant(GARDE_HISTOIRE, FLAG_CHAMPS, sql_r) and _avant(FLAG_CHAMPS, FLAG_TYPE, sql_r))
    RENOMMAGE_RETOUR = ("UPDATE TsDynDataAttribute SET StaticName = @ra1, TransModifiedId = NULL WHERE ContentTypeId = @ct2 "
                        "AND StaticName = @rn1 AND TransModifiedId = @tx1 AND TransDeletedId IS NULL;")
    b.check("retour : le renommage est remis AVANT que la transaction soit examinee -- tant que la ligne porte "
            "TransModifiedId = @tx1, la transaction est referencee et ne serait pas supprimee ; et il est remis avant "
            "que les lignes de la pose soient marquees",
            sql_r.count(RENOMMAGE_RETOUR) == 1 and _avant(RENOMMAGE_RETOUR, QUEUE_TX, sql_r)
            and _avant(RENOMMAGE_RETOUR, FLAG_CHAMPS, sql_r) and _avant(GARDE_METADATA, RENOMMAGE_RETOUR, sql_r)
            and _avant(GARDE_HISTOIRE, RENOMMAGE_RETOUR, sql_r) and _avant(GARDE_PROVENANCE, RENOMMAGE_RETOUR, sql_r)
            and "SET StaticName = @ra1, TransModifiedId = NULL" in sql_r)
    b.check("retour : le champ renomme n est ni marque ni supprime -- il n est que renomme, et son nom lui revient",
            "UPDATE TsDynDataAttribute SET TransDeletedId = @tx1 WHERE TransCreatedId = @tx1" in sql_r
            and "DELETE FROM TsDynDataAttribute WHERE TransCreatedId = @tx1 AND TransDeletedId = @tx1;" in sql_r
            and "@ra1" not in SUPPR_CHAMPS and "@rn1" not in SUPPR_CHAMPS)
    b.check("retour : supprime 7 champs, 1 type, 1 transaction conditionnelle, et aucun des deux types existants",
            sql_r.count(SUPPR_CHAMPS) == 1 and sql_r.count(SUPPR_TYPE) == 1 and sql_r.count(QUEUE_TX) == 1
            and sql_r.count("DELETE FROM ") == 3
            and sql_r[sql_r.find(SUPPR_CHAMPS) + len(SUPPR_CHAMPS):].lstrip().startswith("SET @nd = @@ROWCOUNT;")
            and sql_r[sql_r.find(SUPPR_TYPE) + len(SUPPR_TYPE):].lstrip().startswith("IF @@ROWCOUNT <> 1 THROW 52227")
            and _avant(FLAG_TYPE, SUPPR_CHAMPS, sql_r) and _avant(SUPPR_CHAMPS, SUPPR_TYPE, sql_r)
            and _avant(SUPPR_TYPE, QUEUE_TX, sql_r)
            and "@ct1, @ctv" not in SUPPR_CHAMPS and "@ct2" not in SUPPR_CHAMPS)
    b.check("retour : la transaction n est supprimee que si plus rien ne la refere (types, champs, historique)",
            QUEUE_TX.count("IF NOT EXISTS (SELECT 1 FROM ") == 1 and QUEUE_TX.count("AND NOT EXISTS (SELECT 1 FROM ") == 2
            and "OR TransModifiedId = @tx1 OR TransDeletedId = @tx1" in QUEUE_TX and "TsDynDataHistory WHERE "
            "TransactionId = @tx1) BEGIN DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx1; SET @ntx = " in QUEUE_TX
            and QUEUE_TX.endswith("END") and "SELECT @ct1 AS Type1Id, @ct2 AS Type2Id, @ctv AS CreatedTypeId, "
            "@nd AS AttributesDeleted, @ntx AS TransactionDeleted;" in sql_r)
    b.check("retour : refuse une metadata qui vise un champ pose (cible 2, cle = AttributeId) ou le type cree "
            "(cible 4, cle = le GUID de son StaticName)",
            sql_r.count(GARDE_METADATA) == 1 and "md.TargetTypeId = 2 AND md.KeyNumber IN " in GARDE_METADATA
            and "md.TargetTypeId = 4 AND md.KeyGuid = TRY_CAST(" in GARDE_METADATA
            and ("TsDynDataEntity", "TargetTypeId") in COLONNES_LOTS and ("TsDynDataEntity", "KeyNumber") in COLONNES_LOTS
            and ("TsDynDataEntity", "KeyGuid") in COLONNES_LOTS)
    b.check("retour : la garde d historique nomme la transaction et les identites de la pose, jamais les deux types existants",
            sql_r.count(GARDE_HISTOIRE) == 1 and "SourceId IN (@ct1" not in sql_r and "SourceId IN (@ct2" not in sql_r
            and "SourceId IN (@ctv" not in sql_r)
    b.check("retour : aucune insertion, exactement trois UPDATE -- le renommage et les deux marquages -- aucune "
            "instruction incisee",
            not re.search(r"\b(INSERT|MERGE|DROP|ALTER|CREATE|TRUNCATE)\b", sql_r, re.I)
            and sql_r.count("UPDATE TsDynData") == 3 and sql_r.count(RENOMMAGE_RETOUR) == 1)
    b.check("retour : les valeurs qui localisent sont des parametres, jamais des litteraux -- les deux noms du "
            "renommage compris ; la marque cherchee est le prefixe de l outil",
            all(str(v) not in sql_r for v in params_r.values()) and params_r.get("@pre") == PREFIXE
            and {n for n, v in params_r.items() if v in (VIRTUE["Name"], VIRTUE["StaticName"], "Fallacy", "Scenario", "Pk",
                                                         "ScenarioGuid", "Smooth talker", "SmoothTalker", APP_ID, PREFIXE)}
            == {"@nv", "@sv", "@n1", "@n2", "@k1", "@k2", "@ra1", "@rn1", "@app", "@pre"})
    b.passe("retour : le lot passe la garde des etapes", m.verifie_etapes, [{"label": "retour", "sql": sql_r, "params": params_r}],
            False)
    b.rouge("retour : refuse comme plan de lecture", m.verifie_etapes, [{"label": "retour", "sql": sql_r, "params": params_r}], True)

    # ---- the statement guards and the compile pre-flight (the server's parser plays the lots in
    # `compiler_lots`, before the first INSERT; the self-test plays no T-SQL).
    b.check("lecture : les douze lectures de l inventaire sont des SELECT seuls passes par la garde",
            len(etapes_inventaire()) == 12 and all(m._passe(m.verifie_etapes, [e], True) for e in etapes_inventaire())
            and all(m._passe(m.verifie_select_seuls, e["sql"]) for e in
                    [{"sql": SQL_PRESENCE}, {"sql": SQL_USAGE}])
            and all(m._passe(m.verifie_etapes, [{"sql": e["sql"], "params": params_r}], True) for e in
                    [{"sql": SQL_PRESENCE}, {"sql": SQL_USAGE}]))
    b.rouge("lecture : une des lectures ou un mot d ecriture est refusee", m.verifie_select_seuls,
            SQL_CIBLE + "; UPDATE t SET a = 1")
    b.check("lecture : la cible ne compte plus les elements d un export autres que la cle (le plan ne pose que des "
            "cles) ; les homonymes sont cherches par StaticName ET par Name, celui du type a creer compris",
            "n_ajouts" not in SQL_CIBLE and "a.StaticName IN (N'Name'" not in SQL_CIBLE
            and "AND ct.Name = @n2" in SQL_CIBLE and "ct.StaticName = @sv OR ct.Name = @nv" in SQL_CIBLE
            and "UPPER(@nv)" in SQL_HOMONYMES and "UPPER(StaticName) IN (UPPER(@sv), UPPER(@nv), UPPER(@n1)," in SQL_HOMONYMES)
    compte_renommage = SQL_CIBLE[SQL_CIBLE.find(", (SELECT COUNT(*) FROM TsDynDataAttribute a WHERE a.ContentTypeId = "
                                               "ct.ContentTypeId AND a.StaticName = @ra1)"):SQL_CIBLE.find(
                                                   "FROM TsDynDataContentType ct ")]
    b.check("lecture : la cible lit les deux noms du renommage sur chaque type vise -- en parametres, vivant ou supprime "
            "(comme les gardes du lot, qui comptent toute la ligne)",
            compte_renommage.startswith(", (SELECT COUNT(*)") and "AS n_ancien1" in compte_renommage
            and "AS n_nouveau1" in compte_renommage and "a.StaticName = @ra1" in compte_renommage
            and "a.StaticName = @rn1" in compte_renommage and "TransDeletedId" not in compte_renommage
            and "Smooth" not in SQL_CIBLE and compte_renommage.count("SELECT COUNT(*)") == 2)
    b.check("lecture : l usage compte les valeurs et les relations de TOUS les champs poses (par la transaction de la "
            "pose), non des seules cles ; la metadata d un champ est celle qui le vise (cible 2)",
            SQL_USAGE.count("@sv") == 4 and SQL_USAGE.count("a.TransCreatedId = (SELECT ct.TransCreatedId") == 3
            and "@k1" not in SQL_USAGE and "@k2" not in SQL_USAGE and "@n1" not in SQL_USAGE
            and "md.TargetTypeId = 2 AND md.KeyNumber = a.AttributeId" in SQL_META_TX)
    for nom, texte in (("pose", sql), ("retour", sql_r)):
        alias = {a.upper() for a in re.findall(r"\bAS\s+(\w+)", texte)}
        b.check("lots : %s -- aucun alias dans la liste reservee que porte le lecteur (plancher hors ligne ; "
                "la grammaire, c est le serveur)" % nom,
                len(alias) > 0 and not (alias & set(lecteur.REFUSED_KEYWORDS)) and "TRANSACTION" in set(lecteur.REFUSED_KEYWORDS))
    etapes_c = m.etapes_compilage([("pose", sql, params), ("retour", sql_r, params_r)])
    b.check("compilation : six etapes -- NOEXEC ON, le lot, NOEXEC OFF, deux fois ; rien a collecter",
            [e["sql"] for e in etapes_c] == ["SET NOEXEC ON", sql, "SET NOEXEC OFF", "SET NOEXEC ON", sql_r,
                                             "SET NOEXEC OFF"] and all(e["collect"] == "none" for e in etapes_c))
    b.passe("compilation : les six etapes passent la garde", m.verifie_etapes, etapes_c, False)
    # ---- the green light is the model's guard, unchanged
    b.rouge("feu vert : un numero d issue n est pas un feu vert", m.garde_feu_vert, "#2581")
    b.passe("feu vert : un commentaire GitHub passe", m.garde_feu_vert, FEU)

    # ---- the inventory and its guard
    fictif = _inventaire_fictif()
    res = [{"rows": v} for v in _rowsets(fictif).values()]
    inv = lire_inventaire(res)
    # The twelve mappings are compared WHOLE: a rowset answered `[]`, or filled from the
    # plan instead of the base, moved no control written field by field (2026-12-28,
    # mutant bench). The rest of the suite then reasons on the SHAPE of the inventory,
    # not on the mapping under test -- a broken mapping turns controls red, it never
    # raises further down.
    b.check("inventaire : les douze rowsets sont lus tels quels (compteurs, graines, application, cible, homonymes, "
            "types vivants, declarations, declencheurs, colonnes, relations, metadata)",
            list(_rowsets(fictif)) == [e["label"] for e in etapes_inventaire()] and inv == fictif)
    inv = copy.deepcopy(fictif)
    b.check("inventaire : les colonnes nommees par les lots sont celles d un schema reel (32 couples, 7 tables ; "
            "l inventaire lit 8 tables avec le catalogue des types)",
            len(COLONNES_LOTS) == 32 and len({t for t, _c in COLONNES_LOTS}) == 7
            and len(set(COLONNES_LOTS)) == 32
            and ("TsDynDataEntity", "TargetTypeId") in COLONNES_LOTS and ("TsDynDataEntity", "KeyGuid") in COLONNES_LOTS
            and len(set(TABLES_INVENTAIRE)) == 8 and TABLES_INVENTAIRE[0] == "TsDynDataAttribute"
            and TABLES_INVENTAIRE[1] == "TsDynDataAttributeType")
    b.passe("garde : un inventaire sain laisse passer", garde_avant_pose, inv)
    # The mapping of the twelve rowsets, on rows that are NOT empty: a reader that answered
    # `[]` whatever the base holds passed every control above (2026-12-28, mutant bench).
    orphelins = _inventaire_fictif()
    orphelins["homonymes"] = [{"type_id": 397, "static_name": "Fallacy", "type_name": "Autre", "trans_deleted": None}]
    orphelins["declencheurs"] = [{"name": "t", "parent_class_desc": "OBJECT", "tbl": "TsDynDataAttribute",
                                  "is_disabled": False}]
    orphelins["declarations"] = ["Number", "String", "Entity"]
    orphelins["colonnes"] = set(COLONNES_LOTS) - {("TsDynDataEntity", "KeyGuid")}
    rs = _rowsets(orphelins)
    lu = lire_inventaire([{"rows": rs[e["label"]]} for e in etapes_inventaire()])
    b.check("inventaire : homonymes, declencheurs, types de champ et colonnes sont lus de la BASE, tels quels -- "
            "un retrait compris, jamais du plan",
            lu == dict(orphelins, declarations=["Entity", "Number", "String"])
            and lire_inventaire([{"rows": v} for v in _rowsets(dict(fictif, application=[])).values()])["application"] == [])
    for cle, motif in (("homonymes", "porte deja un nom du plan"), ("declencheurs", "declencheur")):
        i2 = copy.deepcopy(inv)
        i2[cle] = orphelins[cle]
        rs2 = _rowsets(i2)
        b.rouge("inventaire : %s lus par l inventaire refusent la pose" % cle, garde_avant_pose,
                lire_inventaire([{"rows": rs2[e["label"]]} for e in etapes_inventaire()]), motif=motif)
    b.check("garde : l ordre attendu de la cle est le premier ordre libre (14 et 9)",
            ordre_attendu(inv, "Fallacy") == 14 and ordre_attendu(inv, "Scenario") == 9)

    def avec(cle, valeur):
        i2 = copy.deepcopy(inv)
        i2[cle] = valeur
        return i2

    def avec_type(rang, **kw):
        i2 = copy.deepcopy(inv)
        i2["cible"][rang].update(kw)
        return i2

    cible_avec_cree = copy.deepcopy(inv)
    cible_avec_cree["cible"].append(_cree_lu())
    for nom, argument, motif in (
            ("garde : le type a creer deja present refuse", cible_avec_cree, "existe deja"),
            ("garde : un type portant un nom du plan sous son nom statique refuse",
             avec("homonymes", [{"type_id": 397, "static_name": "Fallacy", "type_name": "Autre", "trans_deleted": None}]),
             "porte deja un nom du plan"),
            ("garde : un type portant le GUID du type a creer sous un autre nom refuse",
             avec("homonymes", [{"type_id": 397, "static_name": VIRTUE["StaticName"], "type_name": "Autre",
                                "trans_deleted": None}]),
             "porte deja un nom du plan"),
            ("garde : un type portant le nom affiche du type a creer refuse",
             avec("homonymes", [{"type_id": 397, "static_name": "77777777-7777-7777-7777-777777777777",
                                "type_name": "Virtue", "trans_deleted": None}]),
             "porte deja un nom du plan"),
            ("garde : un des deux types existants absent refuse", avec("cible", [inv["cible"][1]]), "present 0 fois"),
            ("garde : un des deux types existants en double refuse",
             avec("cible", [inv["cible"][0], dict(inv["cible"][0], type_id=397)]), "present 2 fois"),
            ("garde : un des deux types existants supprime refuse", avec_type(0, trans_deleted=900), "est supprime"),
            ("garde : un type existant qui porte deja sa cle refuse", avec_type(0, n_key1=1), "porte deja 1 champ(s)"),
            ("garde : Scenario porte deja sa cle refuse", avec_type(1, n_key2=1), "porte deja 1 champ(s) nomme(s) ScenarioGuid"),
            ("garde : un declencheur sur les tables ecrites refuse",
             avec("declencheurs", [{"name": "t", "parent_class_desc": "OBJECT", "tbl": "TsDynDataAttribute",
                                   "is_disabled": False}]), "declencheur"),
            ("garde : un type de champ non declare refuse",
             avec("declarations", [t for t in m.TYPES_DECLARES if t != "Entity"]), "non declare"),
            ("garde : l application absente refuse", avec("application", []), "absente"),
            ("garde : une colonne nommee par les lots absente refuse",
             avec("colonnes", set(COLONNES_LOTS) - {("TsDynDataEntity", "KeyGuid")}), "colonne(s) absente(s)")):
        b.rouge(nom, garde_avant_pose, argument, motif=motif)
    # The rename (D3): its premises refuse BEFORE any write.
    for nom, argument, motif in (
            ("garde : le champ a renommer absent de son type refuse", avec_type(1, n_ancien1=0), "porte 0 fois"),
            ("garde : le champ a renommer porte deux fois par son type refuse", avec_type(1, n_ancien1=2),
             "porte 2 fois"),
            ("garde : le nom nouveau deja porte par le type refuse", avec_type(1, n_nouveau1=1),
             "deja porte par le type Scenario"),
            ("garde : le nom nouveau porte par le type voisin ne refuse pas (il n est pas le sien)",
             avec_type(0, n_nouveau1=1), None)):
        if motif is None:
            b.passe(nom, garde_avant_pose, argument)
        else:
            b.rouge(nom, garde_avant_pose, argument, motif=motif)
    pose_deja_la = copy.deepcopy(inv)
    pose_deja_la["cible"][1].update(n_ancien1=0, n_nouveau1=1)
    b.rouge("garde : une base ou le renommage a deja ete joue refuse (plus rien a renommer, et la pose doublerait)",
            garde_avant_pose, pose_deja_la, motif="porte 0 fois")

    # ---- the counters of a committed pose
    base_c = fictif["compteurs"]
    pose_ok = dict(base_c, n_types=396, n_attributes=2117 + N_CHAMPS, n_transactions=992)
    b.check("compteurs : une pose qui deplace les types (+1), les champs (+7) et les transactions (+1), rien d autre, "
            "n est pas un ecart", ecarts_compteurs(base_c, pose_ok, DELTA_COMPTEURS) == [])
    for cle in sorted(base_c):
        derive = dict(pose_ok)
        derive[cle] += 1
        b.check("compteurs : un deplacement de plus sur %s est un ecart nomme" % cle,
                any(l.startswith(cle + " : ") for l in ecarts_compteurs(base_c, derive, DELTA_COMPTEURS)))
    b.check("compteurs : un champ de moins est un ecart",
            any(l.startswith("n_attributes : ") for l in ecarts_compteurs(base_c, dict(pose_ok, n_attributes=2127),
                                                                           DELTA_COMPTEURS)))

    # ---- the parser, on documents the reader itself builds
    avant = lecteur.build_report(jeux_fictifs(lecteur, False))[0]
    apres = lecteur.build_report(jeux_fictifs(lecteur, True))[0]
    a, bdoc = analyser(avant), analyser(apres)
    b.check("analyseur : le champ dont le nom porte un espace est lu, et les quatre champs qui le suivent restent "
            "du type (Scenario : 9 champs avant, 10 apres -- la cle seule)",
            [c["nom"] for c in a["types"][ID_SCENARIO]["champs"]] == [n for n, _t, _x in CHAMPS_SCENARIO]
            and len(bdoc["types"][ID_SCENARIO]["champs"]) == 10 and not a["illisible"] and not bdoc["illisible"])
    b.check("analyseur : un nom de 26 caracteres est lu, et le Pk d un autre type reste sur son type",
            len("RuleMemoCardFileNamePrefix") == 26
            and [(c["nom"], c["ordre"]) for c in a["types"][369]["champs"] if c["ordre"] == 10] == [("RuleMemoCardFileNamePrefix", 10)]
            and [c["nom"] for c in a["types"][393]["champs"] if c["nom"] == "Pk"] == ["Pk"]
            and not any(c["nom"] == "Pk" for c in a["types"][ID_FALLACY]["champs"]))
    b.check("analyseur : le titre et les marques sont lus (titre · traduit ; relation, aucune valeur)",
            a["types"][369]["champs"][0]["titre"] and a["types"][369]["champs"][0]["marques"].startswith("titre · traduit")
            and a["types"][ID_FALLACY]["champs"][3]["marques"] == "relation, aucune valeur"
            and bdoc["types"][ID_VIRTUE]["champs"][3]["marques"] == "relation, aucune valeur"
            and bdoc["types"][ID_VIRTUE]["champs"][0]["marques"] == "titre"
            and bdoc["types"][ID_SCENARIO]["champs"][-1]["marques"] == "")
    c = comparer_documents(avant, apres, exps)
    b.check("comparateur : sain est vert, 5 types avant, 6 apres, 1 nouveau de 5 champs, aucune note d element laisse "
            "hors du type (la liste epinglee n existe plus)",
            c["ok"] and (c["types_avant"], c["types_apres"]) == (5, 6) and c["nouveaux"] == [(ID_VIRTUE, "Virtue", 5)]
            and c["notes"] == [])
    b.check("etat cle : avant la pose, aucune des trois cles n est declaree et le type Virtue est absent",
            [c["etat_cle_avant"][n]["cle_declaree"] for n in exps] == [False, False, False]
            and not c["etat_cle_avant"]["virtues"]["type_present"]
            and c["etat_cle_avant"]["fallacies"]["absents_du_type"] == ["Pk"]
            and c["etat_cle_avant"]["scenarii"]["absents_du_type"] == ["ScenarioGuid", "SmoothTalker"]
            and c["etat_cle_avant"]["virtues"]["absents_du_type"] == ["Description", "Example", "Name", "Parent", "Pk"])
    b.check("etat cle : apres la pose, les trois cles sont declarees et les TROIS types declarent TOUS les elements de "
            "leur export (regle stricte) -- Scenario parce que son champ a ete renomme",
            all(c["etat_cle_apres"][n]["cle_declaree"] for n in exps)
            and all(c["etat_cle_apres"][n]["absents_du_type"] == [] for n in exps)
            and "SmoothTalker" in c["etat_cle_apres"]["scenarii"]["champs"]
            and "Smooth talker" not in c["etat_cle_apres"]["scenarii"]["champs"]
            and "Smooth talker" in c["etat_cle_avant"]["scenarii"]["champs"]
            and "SmoothTalker" not in c["etat_cle_avant"]["scenarii"]["champs"])
    b.check("etat cle : un export qui change se voit -- un element de plus dans l export de Scenario fait un ecart "
            "(la regle est stricte : rien n est epingle)",
            any(p.startswith("ETAT CLE : apres la pose, le type Scenario ne declare pas Note")
                for p in comparer_documents(avant, apres, {**exps, "scenarii": {
                    **exps["scenarii"], "elements": sorted(exps["scenarii"]["elements"] + ["Note"])}})["problemes"]))
    def mute(nom, jeu):
        """Plays on `jeu` the set mutation named `nom`. False -- and a red control -- when
        the fixture no longer carries the field it names (a plan changed by a mutant:
        the suite goes red, it never raises)."""
        try:
            next(f for n, f, _e in MUTANTS_COMPARATEUR if n == nom)(jeu)
            return True
        except StopIteration:
            b.check("comparateur : %s -- le jeu fictif ne porte plus le champ a muter" % nom, False)
            return False

    for nom, _mutation, etiquette in MUTANTS_COMPARATEUR:
        jeu = jeux_fictifs(lecteur, True)
        if not mute(nom, jeu):
            continue
        c2 = comparer_documents(avant, lecteur.build_report(jeu)[0], exps)
        if etiquette is None:
            b.check("comparateur : %s reste vert (contenu, note)" % nom, c2["ok"])
        else:
            # The label must OPEN a line of `problemes` (2026-12-14, mutant battery of the
            # model tool: a substring was too loose).
            b.check("comparateur : %s est rouge" % nom,
                    not c2["ok"] and any(p.startswith(etiquette) for p in c2["problemes"]))
    # The rename is read field by field: the message says WHICH field changed its name.
    jeu_renomme = jeux_fictifs(lecteur, True)
    _champ(jeu_renomme, ID_SCENARIO, "SmoothTalker").__setitem__("attribute_name", "Smooth talker")
    b.check("comparateur : le message des champs d avant dit le renommage -- l ancien nom et le nouveau",
            any("(Smooth talker devient SmoothTalker)" in p for p in
                comparer_documents(avant, lecteur.build_report(jeu_renomme)[0], exps)["problemes"]))
    # The old name still carried after the pose: criterion 3 says it, not only the comparator.
    jeu_encore = jeux_fictifs(lecteur, True)
    jeu_encore["attributes"].append({"attribute_id": 2305, "attribute_name": "Smooth talker",
                                      "attribute_type": "String", "sort_order": 3, "is_title": False,
                                      "type_id": ID_SCENARIO, "deleted_id": None})
    b.check("etat cle : le type qui porte ENCORE l ancien nom apres la pose est dit par le critere 3",
            any(p.startswith("ETAT CLE : apres la pose, le type Scenario porte encore Smooth talker")
                for p in comparer_documents(avant, lecteur.build_report(jeu_encore)[0], exps)["problemes"]))
    # Criterion 3 said by criterion 3 itself: the comparator's label can hide the key's
    # (a set mutation turns two labels red; the key's alone is what the issue asks).
    for nom, etiquette in (
            ("le type numero 1 ne gagne pas sa cle", "ETAT CLE : le type Fallacy ne declare pas Pk apres la pose"),
            ("le type numero 2 ne gagne pas sa cle", "ETAT CLE : le type Scenario ne declare pas ScenarioGuid apres la pose"),
            ("le renommage du type numero 2 n est pas ecrit (l ancien nom reste)",
             "ETAT CLE : apres la pose, le type Scenario ne porte pas SmoothTalker"),
            ("le champ renomme du type numero 2 prend un nom tiers",
             "ETAT CLE : apres la pose, le type Scenario ne porte pas SmoothTalker"),
            ("le champ renomme du type numero 2 disparait",
             "ETAT CLE : apres la pose, le type Scenario ne porte pas SmoothTalker"),
            ("la cle du plan manque", "ETAT CLE : le type Virtue ne declare pas Pk apres la pose"),
            ("un champ du plan manque",
             "ETAT CLE : apres la pose, le type Virtue ne declare pas Example : l import le perdrait")):
        jeu = jeux_fictifs(lecteur, True)
        if not mute(nom, jeu):
            continue
        b.check("etat cle : %s -- dit par le critere 3, pas seulement par le comparateur de champs" % nom,
                any(p.startswith(etiquette) for p in comparer_documents(avant, lecteur.build_report(jeu)[0], exps)["problemes"]))
    jeu = jeux_fictifs(lecteur, True)
    jeu["types"] = [t for t in jeu["types"] if t["type_id"] != ID_VIRTUE]
    jeu["attributes"] = [a for a in jeu["attributes"] if a["type_id"] != ID_VIRTUE]
    b.check("etat cle : le type a creer absent de l apres-pose est dit par le critere 3",
            any(p.startswith("ETAT CLE : le type Virtue est absent apres la pose")
                for p in comparer_documents(avant, lecteur.build_report(jeu)[0], exps)["problemes"]))
    for nom, fonction in (("Fallacy", lambda j: j.__setitem__("types", [t for t in j["types"] if t["type_id"] != ID_FALLACY])),
                          ("Scenario", lambda j: j.__setitem__("types", [t for t in j["types"] if t["type_id"] != ID_SCENARIO]))):
        jeu = jeux_fictifs(lecteur, False)
        fonction(jeu)
        b.check("etat cle : le type %s absent de l avant-pose est dit par le critere 3" % nom,
                any(p.startswith("ETAT CLE AVANT : le type %s est absent avant la pose" % nom)
                    for p in comparer_documents(lecteur.build_report(jeu)[0], apres, exps)["problemes"]))
    # Text mutations: what no set can say.
    bloc_probleme = ("\nPROBLEME (jointure a zero, ce n'est pas une absence) :\n   un type sans ligne d attribut\n"
                     "RESULTAT: 1")
    for nom, doc_a, doc_b in (("apres", avant, apres.replace("\nRESULTAT: 0", bloc_probleme)),
                              ("avant", avant.replace("\nRESULTAT: 0", bloc_probleme), apres)):
        cp = comparer_documents(doc_a, doc_b, exps)
        b.check("comparateur : un bloc PROBLEME du lecteur dans le document %s est un ecart nomme" % nom,
                bloc_probleme in (doc_b if nom == "apres" else doc_a)
                and not cp["ok"] and any(p.startswith("PROBLEME") for p in cp["problemes"]))
    lignes_doc = apres.splitlines()
    tete = next(i for i, l in enumerate(lignes_doc) if l.startswith("-- Fallacy (id 376"))
    illisible = list(lignes_doc)
    illisible[tete + 15] = "   Pk                      pas une ligne de champ lisible"
    ci = comparer_documents(avant, "\n".join(illisible), exps)
    b.check("comparateur : une ligne de champ illisible est un ecart nomme (ILLISIBLE)",
            lignes_doc[tete + 15].startswith("   Pk") and not ci["ok"]
            and any(p.startswith("ILLISIBLE") for p in ci["problemes"]) and analyser("\n".join(illisible))["illisible"])
    for nom, texte in (("l en-tete annonce un compte de vivants qui ne bouge pas", apres.replace("6 vivant(s)", "5 vivant(s)")),
                       ("l en-tete annonce un supprime de plus", apres.replace("1 supprime(s) ecarte(s)", "2 supprime(s) ecarte(s)")),
                       ("un champ annonce manque en fin de document", "\n".join(lignes_doc[:-1]))):
        b.check("comparateur : %s est un ecart nomme" % nom,
                texte != apres and not comparer_documents(avant, texte, exps)["ok"]
                and (nom != "l en-tete annonce un compte de vivants qui ne bouge pas"
                     or any(p.startswith("ILLISIBLE") for p in comparer_documents(avant, texte, exps)["problemes"])))
    # The plan already half there before the pose: the comparison must not bless it.
    for nom, champ, type_id, etiquette in (
            ("une cle deja declaree avant la pose", "Pk", ID_FALLACY, "declare deja Pk"),
            ("la cle de Scenario deja declaree avant la pose", "ScenarioGuid", ID_SCENARIO, "declare deja ScenarioGuid")):
        deja = jeux_fictifs(lecteur, False)
        deja["attributes"].append({"attribute_id": 2200, "attribute_name": champ, "attribute_type": "String",
                                   "sort_order": 14 if champ == "Pk" else 9, "is_title": False, "type_id": type_id,
                                   "deleted_id": None})
        cd = comparer_documents(lecteur.build_report(deja)[0], apres, exps)
        b.check("comparateur : %s est un ecart nomme" % nom,
                not cd["ok"] and any(p.startswith("ETAT CLE AVANT") and etiquette in p for p in cd["problemes"]))
    deja = jeux_fictifs(lecteur, False)
    deja["types"].append({"type_id": 395, "type_name": "Virtue", "static_name": VIRTUE["StaticName"], "deleted_id": None,
                          "entities": 0})
    b.check("comparateur : le type a creer deja present avant la pose est un ecart nomme",
            any(p.startswith("ETAT CLE AVANT : le type Virtue existe deja") for p in
                comparer_documents(lecteur.build_report(deja)[0], apres, exps)["problemes"]))
    # The rename's premises BEFORE the pose, said by criterion 3 itself.
    for nom, mutation, etiquette in (
            ("l ancien nom du renommage n est pas porte avant la pose",
             lambda j: _champ(j, ID_SCENARIO, "Smooth talker").__setitem__("attribute_name", "Smooth talker?"),
             "ETAT CLE AVANT : le type Scenario ne porte pas Smooth talker avant la pose"),
            ("le nom nouveau du renommage est deja porte avant la pose",
             lambda j: j["attributes"].append({"attribute_id": 2304, "attribute_name": "SmoothTalker",
                                                "attribute_type": "String", "sort_order": 9, "is_title": False,
                                                "type_id": ID_SCENARIO, "deleted_id": None}),
             "ETAT CLE AVANT : le type Scenario porte deja SmoothTalker avant la pose")):
        jeu = jeux_fictifs(lecteur, False)
        mutation(jeu)
        cp = comparer_documents(lecteur.build_report(jeu)[0], apres, exps)
        b.check("comparateur : %s est un ecart nomme" % nom,
                not cp["ok"] and any(p.startswith(etiquette) for p in cp["problemes"]))
    b.check("comparateur : sans le type cree et les champs ajoutes, un document n est pas un apres-pose",
            not comparer_documents(avant, avant, exps)["ok"])
    b.check("comparateur : un texte sans en-tete de type ne passe pas", not comparer_documents("x", "y", exps)["ok"])

    # ---- the three verdicts, conjunct by conjunct
    i_pose, i_retour = _ids()
    faux = jeux_fictifs(lecteur, True)
    _type(faux, VIRTUE["StaticName"])["entities"] = 1
    sain = comparer_documents(avant, apres, exps)
    rouge = comparer_documents(avant, lecteur.build_report(faux)[0], exps)

    def verdict(cmp_=sain, retour=avant, hors=avant, apres_inv=None, pose=None, retour_ids=None, codes=(0, 0, 0, 0)):
        ok, _rap = verdict_repetition(cmp_, retour, avant, hors, _inventaire_fictif(), apres_inv or _inventaire_fictif(),
                                      pose or i_pose, retour_ids or i_retour, codes)
        return ok

    def avec_compteurs(**kw):
        i = _inventaire_fictif()
        i["compteurs"] = dict(i["compteurs"], **kw)
        return i

    def avec_cible(**kw):
        i = _inventaire_fictif()
        i["cible"][0].update(kw)
        return i

    b.check("verdict repetition : la repetition saine est verte", verdict())
    for nom, kw in (("une comparaison rouge", dict(cmp_=rouge)),
                    ("un document different apres retour arriere", dict(retour=apres)),
                    ("un document different hors transaction", dict(hors=apres)),
                    ("des compteurs differents", dict(apres_inv=avec_compteurs(n_types=396))),
                    ("la ligne d un type vise qui change", dict(apres_inv=avec_cible(trans_modified=992))),
                    ("un lecteur rouge sur le document d avant", dict(codes=(1, 0, 0, 0))),
                    ("un lecteur rouge dans la transaction", dict(codes=(0, 1, 0, 0))),
                    ("un lecteur rouge apres le retour arriere", dict(codes=(0, 0, 1, 0))),
                    ("un lecteur rouge hors transaction", dict(codes=(0, 0, 0, 1))),
                    ("6 champs poses", dict(pose=dict(i_pose, Attributes=6, DistinctAttributeIds=6))),
                    ("6 champs poses mais 7 identites distinctes", dict(pose=dict(i_pose, Attributes=6))),
                    ("deux identites de champ egales", dict(pose=dict(i_pose, DistinctAttributeIds=6))),
                    ("un type cree qui est un type existant", dict(pose=dict(i_pose, CreatedTypeId=376))),
                    ("une transaction non supprimee", dict(retour_ids=dict(i_retour, TransactionDeleted=0))),
                    ("deux transactions supprimees", dict(retour_ids=dict(i_retour, TransactionDeleted=2))),
                    ("six champs supprimes seulement", dict(retour_ids=dict(i_retour, AttributesDeleted=6))),
                    ("le lot ne rend pas l identite du champ renomme", dict(pose=dict(i_pose, Renamed1AttributeId=None))),
                    ("le lot rend l identite 0 du champ renomme", dict(pose=dict(i_pose, Renamed1AttributeId=0)))):
        b.check("verdict repetition : %s rend la repetition rouge" % nom, verdict(**kw) is False)
    apres_graines = _inventaire_fictif()
    apres_graines["graines"] = {"type_seed": 395, "attribute_seed": 2146 + N_CHAMPS, "transaction_seed": 992, "db_name": "Fixture"}
    ok, rap = verdict_repetition(sain, avant, avant, avant, _inventaire_fictif(), apres_graines, i_pose, i_retour, (0, 0, 0, 0))
    b.check("verdict repetition : les graines d identite consommees sont dites (1, 7, 1) et le verdict reste vert",
            ok and rap["graines"]["consommees"] == {"type_seed": 1, "attribute_seed": N_CHAMPS, "transaction_seed": 1})

    b.check("verdict pose : saine est verte", verdict_pose(sain, sain, (0, 0, 0), [], True, True, i_pose, True))
    for nom, args in (
            ("la comparaison dans la transaction est rouge", (rouge, sain, (0, 0, 0), [], True, True, i_pose, True)),
            ("la comparaison hors transaction est rouge", (sain, rouge, (0, 0, 0), [], True, True, i_pose, True)),
            ("le lecteur est rouge sur le document d avant", (sain, sain, (1, 0, 0), [], True, True, i_pose, True)),
            ("le lecteur est rouge dans la transaction", (sain, sain, (0, 1, 0), [], True, True, i_pose, True)),
            ("le lecteur est rouge hors transaction", (sain, sain, (0, 0, 1), [], True, True, i_pose, True)),
            ("un compteur a derive", (sain, sain, (0, 0, 0), ["n_values : 1 -> 2"], True, True, i_pose, True)),
            ("la ligne d un type existant a change", (sain, sain, (0, 0, 0), [], False, True, i_pose, True)),
            ("un ordre pose n est pas l ordre attendu", (sain, sain, (0, 0, 0), [], True, False, i_pose, True)),
            ("6 champs poses seulement", (sain, sain, (0, 0, 0), [], True, True, dict(i_pose, Attributes=6,
                                                                                    DistinctAttributeIds=6), True)),
            ("6 identites de champ distinctes", (sain, sain, (0, 0, 0), [], True, True,
                                                  dict(i_pose, DistinctAttributeIds=6), True)),
            ("6 champs poses pour 7 identites distinctes", (sain, sain, (0, 0, 0), [], True, True,
                                                             dict(i_pose, Attributes=6), True)),
            ("le type cree est un type existant", (sain, sain, (0, 0, 0), [], True, True, dict(i_pose, CreatedTypeId=376), True)),
            ("le type cree a l identite 0", (sain, sain, (0, 0, 0), [], True, True, dict(i_pose, CreatedTypeId=0), True)),
            ("le type cree n a pas d identite", (sain, sain, (0, 0, 0), [], True, True, dict(i_pose, CreatedTypeId=None), True)),
            ("le type cree n est pas relu hors transaction", (sain, sain, (0, 0, 0), [], True, True, i_pose, False)),
            ("le lot ne rend pas l identite du champ renomme",
             (sain, sain, (0, 0, 0), [], True, True, dict(i_pose, Renamed1AttributeId=None), True)),
            ("le lot rend l identite 0 du champ renomme",
             (sain, sain, (0, 0, 0), [], True, True, dict(i_pose, Renamed1AttributeId=0), True))):
        b.check("verdict pose : %s rend la pose rouge" % nom, not verdict_pose(*args))
    b.check("verdict retour : sain est vert, avec ou sans document d avant",
            verdict_retour(i_retour, [0], True) and verdict_retour(i_retour, [0], None) and verdict_retour(i_retour, [], None))
    for nom, ids, codes, identique in (
            ("6 champs supprimes seulement", dict(i_retour, AttributesDeleted=6), [0], True),
            ("le lecteur est rouge apres", i_retour, [1], True),
            ("le document d apres n est pas celui d avant", i_retour, [0], False),
            ("le type cree a l identite 0", dict(i_retour, CreatedTypeId=0), [0], True),
            ("le type cree n est pas rendu", dict(i_retour, CreatedTypeId=None), [0], True),
            ("le type 1 a l identite 0", dict(i_retour, Type1Id=0), [0], True),
            ("le type 1 a l identite du type cree", dict(i_retour, Type1Id=395), [0], True),
            ("le type 2 n est pas rendu", dict(i_retour, Type2Id=None), [0], True),
            ("une transaction non supprimee", dict(i_retour, TransactionDeleted=0), [0], True),
            ("deux transactions supprimees", dict(i_retour, TransactionDeleted=2), [0], True)):
        b.check("verdict retour : %s rend le retour rouge" % nom, not verdict_retour(ids, codes, identique))

    # ---- the identity of the two existing types: read before and AFTER a commit, the created
    # type's row is in the inventory then (2026-12-28: compared whole, the list grew from 2 rows
    # to 3 and no committed pose could ever be green).
    b.check("rangees visees : avant une pose elles sont deux ; apres le commit, la ligne du type cree s ajoute a "
            "l inventaire et les deux types existants s y lisent identiques",
            len(_rangees_visees(inv)) == 2 and len(_inventaire_apres()["cible"]) == 3
            and _rangees_visees(inv) == _rangees_visees(_inventaire_apres())
            and _rangees_visees(inv) != _rangees_visees(dict(_inventaire_apres(), cible=[
                dict(_inventaire_apres()["cible"][0], trans_modified=992)] + _inventaire_apres()["cible"][1:])))
    b.check("type cree : il est reconnu dans l inventaire par son StaticName ou par son Name",
            [r["type_id"] for r in _type_cree_de(_inventaire_apres()["cible"])] == [395]
            and _type_cree_de(inv["cible"]) == []
            and [r["type_id"] for r in _type_cree_de([dict(_cree_lu(), static_name=None), dict(_cree_lu(), type_name="Autre")])]
            == [395, 395] and _type_cree_de([dict(_cree_lu(), static_name="x", type_name="y")]) == [])
    doc_v = analyser(apres)
    doc_x = copy.deepcopy(doc_v)
    doc_x["types"][ID_VIRTUE]["nom"] = "Virtues"
    b.check("etat cle : un type est trouve par son StaticName comme par son Name -- les deux portes de l importeur "
            "(plan d import, l. 250)",
            _types_du_nom(doc_v, "virtue") == [ID_VIRTUE] and _types_du_nom(doc_x, VIRTUE["StaticName"]) == [ID_VIRTUE]
            and _types_du_nom(doc_x, "Virtue") == [] and _types_du_nom(doc_x, "Virtues") == [ID_VIRTUE]
            and _types_du_nom(doc_x, "Fallacy") == [ID_FALLACY])

    # ---- the modes, end to end, on the fictitious base
    def une_base(**kw):
        return _BaseFictive(m, lecteur, {"avant": _inventaire_fictif(), "apres": _inventaire_apres()}, *(_ids()), **kw)

    for fonction, args in ((pose_mode, ("Server=none", None, None, None, "", True, False, exps)),
                           (pose_mode, ("Server=none", None, None, None, "#2581", True, False, exps)),
                           (retour_arriere_mode, ("Server=none", None, None, None, True, False, "#2581", exps)),
                           (retour_arriere_mode, ("Server=none", None, None, None, True, False, "", exps))):
        _erreur, _valeur = _issue(fonction, *args)
        b.check("%s appliquee : sans feu vert nomme, refusee avant de chercher une base" % fonction.__name__,
                _erreur is not None and "feu vert" in _erreur and "EXECUTION" not in _erreur and "TRANSACTION" not in _erreur)
    _code, plan_json, _erreur = _sur_base_fictive(une_base(), plan_mode, True, exps)
    b.check("plan : le mode plan rend 10 lignes et ses deux lots sans chercher une base",
            "10 lignes" in _sur_base_fictive(une_base(), plan_mode, False, exps)[1]
            and len(json.loads(plan_json)["lignes"]) == 10 and "THROW 51201" in plan_json and "THROW 52201" in plan_json
            and json.loads(plan_json)["pose"] == sql and json.loads(plan_json)["retour_arriere"] == sql_r
            and _erreur is None)
    b.check("plan : le mode plan dit le renommage, sa forme DERIVEE, et la regle stricte des trois types",
            "Smooth talker devient SmoothTalker" in _sur_base_fictive(une_base(), plan_mode, False, exps)[1]
            and "DERIVEE" in _sur_base_fictive(une_base(), plan_mode, False, exps)[1]
            and "elements de l export laisses hors du type : aucun (regle stricte)"
            in _sur_base_fictive(une_base(), plan_mode, False, exps)[1])
    b.check("plan : le mode plan dit le renommage ligne par ligne -- l ancien nom, le nouveau, et le fait que la "
            "ligne existe deja -- et le type declare apres la pose porte le champ sous son nouveau nom",
            "Scenario : Smooth talker devient SmoothTalker -- la ligne existe deja"
            in _sur_base_fictive(une_base(), plan_mode, False, exps)[1]
            and "type declare apres la pose : ScenarioGuid, + ses champs d avant, Smooth talker devient SmoothTalker"
            in _sur_base_fictive(une_base(), plan_mode, False, exps)[1])
    with tempfile.TemporaryDirectory() as tmp:
        racine = pathlib.Path(tmp)
        base_z = une_base()
        code, sortie, erreur = _sur_base_fictive(base_z, pose_mode, "Server=none", lecteur, racine / "jamais", None, FEU,
                                                 False, False, exps)
        b.check("pose : sans --appliquer, rien n est demande au harnais, meme avec un feu vert",
                code == 0 and erreur is None and "rien fait" in sortie and base_z.journal == []
                and not (racine / "jamais").exists())

        def inventaire_de(base, json_sortie=False):
            return _sur_base_fictive(base, inventaire_mode, "Server=none", lecteur, racine / "inventaire", json_sortie, exps)

        base_i = une_base()
        code, sortie, erreur = inventaire_de(base_i)
        b.check("inventaire : sain rend 0, la garde passe, les deux lots sont compiles avant la lecture du document, "
                "qui est du lecteur",
                code == 0 and erreur is None and "garde avant pose : PASSE" in sortie
                and "compilation des deux lots : " + COMPILATION_OK in sortie
                and ("commit", "compteurs") not in base_i.journal
                and _avant_journal(base_i.journal, ("rollback", "meta_cibles"),
                                   ("compilation", ("pose", "retour-arriere")))
                and _avant_journal(base_i.journal, ("compilation", ("pose", "retour-arriere")), ("rollback", "types"))
                and (racine / "inventaire" / "document.txt").is_file()
                and "cle a l ordre 14" in sortie and "cle a l ordre 9" in sortie)
        b.check("inventaire : les elements non declares sont dits par export (Scenario : ses deux -- la cle et l espace)",
                "elements non declares : ScenarioGuid, SmoothTalker" in sortie
                and "elements non declares : Pk" in sortie and "champ(s) du nom d un element" not in sortie)
        code, sortie, erreur = inventaire_de(une_base(), json_sortie=True)
        b.check("inventaire : en JSON, la garde, la compilation et l etat des cles sont rendus",
                code == 0 and json.loads(sortie)["garde_avant_pose"] == "PASSE"
                and json.loads(sortie)["compilation"] == COMPILATION_OK
                and json.loads(sortie)["etat_cle"]["scenarii"]["absents_du_type"]
                == ["ScenarioGuid", "SmoothTalker"])
        deja_la = _inventaire_fictif()
        deja_la["cible"].append(_cree_lu())
        # Each way out of the inventory mode, on BOTH outputs.
        for k, (nom, base_y, motif) in enumerate((("le lecteur est rouge", une_base(lecteur_rouge=True), "resultat du lecteur 1"),
                                                 ("le type a creer est deja la", _BaseFictive(
                                                     m, lecteur, {"avant": deja_la, "apres": deja_la}, *(_ids())),
                                                  "REFUS: le type a creer"),
                                                 ("un lot que le serveur refuse", une_base(refus_compilation=True),
                                                  "COMPILATION REFUSEE"))):
            for json_sortie in (False, True):
                code, sortie, erreur = _sur_base_fictive(base_y, inventaire_mode, "Server=none", lecteur,
                                                         racine / ("inv-x-%d" % k), json_sortie, exps)
                dit = (json.loads(sortie)["resultat"] == 1 if nom == "le lecteur est rouge"
                       else json.loads(sortie)["garde_avant_pose"] != "PASSE" if nom == "le type a creer est deja la"
                       else json.loads(sortie)["compilation"] != COMPILATION_OK) if json_sortie else motif in sortie
                b.check("inventaire : %s rend 1 (%s), la cause est dite" % (nom, "JSON" if json_sortie else "texte"),
                        code == 1 and erreur is None and dit and not any(j[0] == "commit" for j in base_y.journal))
        deja_la = _inventaire_fictif()
        deja_la["cible"].append(cible_avec_cree["cible"][2])
        code, sortie, erreur = _sur_base_fictive(
            _BaseFictive(m, lecteur, {"avant": deja_la, "apres": deja_la}, *(_ids())), inventaire_mode, "Server=none",
            lecteur, racine / "inventaire-deja", False, exps)
        b.check("inventaire : le type deja la rend 1 et dit le refus de la garde",
                code == 1 and "REFUS: le type a creer (Virtue) existe deja (id 395)" in sortie and erreur is None)
        code, sortie, erreur = inventaire_de(une_base(refus_compilation=True))
        b.check("inventaire : un lot que le serveur refuse rend 1 et dit le refus de compilation",
                code == 1 and "COMPILATION REFUSEE" in sortie and erreur is None)

        base = une_base()
        code, sortie, erreur = _sur_base_fictive(base, repetition_mode, "Server=none", lecteur, racine / "repetition",
                                                 marque + "-repetition", False, exps)
        b.check("repetition : saine est verte -- rien commite, les deux lots compiles avant la pose, le rapport ecrit",
                code == 0 and erreur is None and "VERT" in sortie
                and not any(j[0] == "commit" for j in base.journal) and base.journal.count(("rollback", "pose")) == 1
                and base.journal.count(("rollback", "retour-arriere")) == 1
                and _avant_journal(base.journal, ("compilation", ("pose", "retour-arriere")), ("rollback", "pose"))
                and _avant_journal(base.journal, ("rollback", "pose"), ("rollback", "retour-arriere"))
                and (_json_lu(racine / "repetition" / "rapport.json") or {}).get("ok") is True
                and "graines d identite consommees" in sortie)
        for k, (nom, kw) in enumerate((("le retour arriere laisse le document de l apres-pose", dict(retour_sans_effet=True)),
                                       ("un compteur a bouge", dict(derive_retour={"n_values": 16501})),
                                       ("le compte des champs poses n est pas celui du plan",
                                        dict(ids_pose=dict(i_pose, Attributes=10))))):
            base_x = _BaseFictive(m, lecteur, {"avant": _inventaire_fictif(), "apres": _inventaire_apres()},
                                  kw.pop("ids_pose", i_pose), i_retour, **kw)
            code, sortie, erreur = _sur_base_fictive(base_x, repetition_mode, "Server=none", lecteur,
                                                     racine / ("repetition-" + str(k)), marque + "-repetition", False, exps)
            b.check("repetition : %s rend la repetition rouge" % nom,
                    code == 1 and erreur is None and "ROUGE" in sortie
                    and base_x.journal.count(("rollback", "pose")) == 1
                    and not any(j[0] == "commit" for j in base_x.journal))
        base_x = une_base(refus_compilation=True)
        code, sortie, erreur = _sur_base_fictive(base_x, repetition_mode, "Server=none", lecteur, racine / "repetition-x",
                                                 marque + "-repetition", False, exps)
        b.check("repetition : un lot que le serveur refuse n est pas joue",
                erreur is not None and "COMPILATION REFUSEE" in erreur and ("rollback", "pose") not in base_x.journal)
        deja_la = _inventaire_fictif()
        deja_la["cible"][0]["n_key1"] = 1
        base_x = _BaseFictive(m, lecteur, {"avant": deja_la, "apres": deja_la}, *(_ids()))
        code, sortie, erreur = _sur_base_fictive(base_x, repetition_mode, "Server=none", lecteur, racine / "repetition-y",
                                                 marque + "-repetition", False, exps)
        b.check("repetition : une garde rouge empeche tout geste",
                erreur is not None and "porte deja 1 champ(s) nomme(s) Pk" in erreur
                and ("rollback", "pose") not in base_x.journal)

        base = une_base()
        code, sortie, erreur = _sur_base_fictive(base, pose_mode, "Server=none", lecteur, racine / "pose", None, FEU, True,
                                                 False, exps)
        b.check("pose : saine est verte -- repetition annulee d abord, puis UN seul commit, le rapport ecrit",
                code == 0 and erreur is None and "VERT" in sortie and base.journal.count(("commit", "pose")) == 1
                and base.journal.count(("rollback", "pose")) == 1
                and base.journal.count(("compilation", ("pose", "retour-arriere"))) == 2
                and base.journal.index(("rollback", "pose")) < (len(base.journal) - 1 - base.journal[::-1].index(
                    ("compilation", ("pose", "retour-arriere")))) < base.journal.index(("commit", "pose"))
                and (_json_lu(racine / "pose" / "rapport-pose.json") or {}).get("ok") is True
                and "retour arriere requis" not in sortie)
        for k, (nom, kw, motif) in enumerate((
                ("un compteur a derive apres le commit", dict(derive_apres={"n_values": 16501}), "ECARTS : n_values"),
                ("le type cree n est pas relu hors transaction", dict(sans_type_lu=True), "ROUGE"),
                ("la ligne d un type existant a bouge apres le commit (ses champs ajoutes seuls doivent bouger)",
                 dict(modifie_apres={"trans_modified": 992}), "ROUGE"))):
            base_x = _BaseFictive(m, lecteur, {"avant": _inventaire_fictif(), "apres": _inventaire_apres()},
                                  i_pose, i_retour, **kw)
            code, sortie, erreur = _sur_base_fictive(base_x, pose_mode, "Server=none", lecteur, racine / ("pose-" + str(k)),
                                                     None, FEU, True, False, exps)
            b.check("pose : %s rend la pose rouge apres le commit, et le retour arriere est conseille" % nom,
                    code == 1 and erreur is None and motif in sortie and "retour arriere requis" in sortie
                    and base_x.journal.count(("commit", "pose")) == 1
                    and (_json_lu(racine / ("pose-" + str(k)) / "rapport-pose.json") or {}).get("ok")
                    is False)
        base_x = _BaseFictive(m, lecteur, {"avant": _inventaire_fictif(), "apres": _inventaire_apres()},
                              dict(i_pose, Attributes=10), i_retour)
        code, sortie, erreur = _sur_base_fictive(base_x, pose_mode, "Server=none", lecteur, racine / "pose-x", None, FEU,
                                                 True, False, exps)
        b.check("pose : une repetition rouge empeche le commit",
                erreur is not None and "la repetition annulee est rouge" in erreur
                and not any(j[0] == "commit" for j in base_x.journal)
                and not (racine / "pose-x" / "rapport-pose.json").exists())
        base_x = _BaseFictive(m, lecteur, {"avant": _inventaire_fictif(), "apres": _inventaire_apres()},
                              dict(i_pose, Order1=99), i_retour)
        code, sortie, erreur = _sur_base_fictive(base_x, pose_mode, "Server=none", lecteur, racine / "pose-ordre",
                                                 None, FEU, True, False, exps)
        b.check("pose : une cle posee a un autre ordre que le premier ordre libre rend la pose rouge",
                code == 1 and erreur is None and "ROUGE" in sortie and base_x.journal.count(("commit", "pose")) == 1)
        # The rehearsal read clean, then the type to create IS there: the pose's own guard,
        # between the two, refuses -- the rehearsal's green is not a permit.
        base_x = une_base(intrus_a=3)
        code, sortie, erreur = _sur_base_fictive(base_x, pose_mode, "Server=none", lecteur, racine / "pose-intrus",
                                                 None, FEU, True, False, exps)
        b.check("pose : le type a creer apparu entre la repetition et le commit -- la garde de la pose refuse, "
                "rien n est commite",
                erreur is not None and "existe deja (id 395)" in erreur and base_x.inventaires_avant == 3
                and base_x.journal.count(("rollback", "pose")) == 1 and not any(j[0] == "commit" for j in base_x.journal)
                and not (racine / "pose-intrus" / "rapport-pose.json").exists())
        for k, (fonction, args, motif) in enumerate((
                (repetition_mode, ("Server=none", lecteur, racine / "repetition-rouge", marque + "-repetition", False, exps),
                 "ROUGE"),
                (retour_arriere_mode, ("Server=none", lecteur, racine / "retour-rouge", None, True, False, FEU, exps),
                 "ROUGE"))):
            base_x = une_base(lecteur_rouge=True)
            code, sortie, erreur = _sur_base_fictive(base_x, fonction, *args)
            b.check("%s : un lecteur rouge rend le verdict rouge, jamais vert" % fonction.__name__,
                    code == 1 and erreur is None and motif in sortie)
        base_x = une_base(lecteur_rouge=True)
        _code, _sortie, erreur = _sur_base_fictive(base_x, pose_mode, "Server=none", lecteur, racine / "pose-lecteur",
                                                   None, FEU, True, False, exps)
        b.check("pose : un lecteur rouge empeche le commit", erreur is not None and "la repetition annulee est rouge" in erreur
                and not any(j[0] == "commit" for j in base_x.journal))

        # ---- the command line: what `main` refuses before a base is looked for, and what it
        # hands to the modes (a flag read wrongly here is a pose nobody asked for)
        for nom, argv, motif in (
                ("pose sans --feu-vert", ["pose", "--config", "x", "--dir", str(racine / "cli"), "--appliquer"], "feu vert"),
                ("pose avec une marque etrangere", ["pose", "--config", "x", "--dir", str(racine / "cli"), "--marque",
                                                   "etrangere", "--feu-vert", FEU], "doit commencer par p2581-w2-70-"),
                ("pose avec une marque trop longue", ["pose", "--config", "x", "--dir", str(racine / "cli"), "--marque",
                                                     PREFIXE + "x" * (LONGUEUR_MARQUE - len(PREFIXE) + 1)], "depasse"),
                ("repetition sans --dir", ["repetition", "--config", "x"], "exige --dir"),
                ("inventaire sans --config", ["inventaire", "--dir", str(racine / "cli")], "exige --config"),
                ("comparer sans --avant", ["comparer"], "exige --avant et --apres")):
            base_c = une_base()
            code, sortie, erreur = _sur_base_fictive(base_c, main, argv)
            b.check("ligne de commande : %s est refusee avant tout geste" % nom,
                    erreur is not None and motif in erreur and base_c.journal == [] and not (racine / "cli").exists())
        for nom, argv, attendu in (
                ("pose", ["pose", "--config", "x", "--dir", str(racine / "cli-pose"), "--feu-vert", FEU], "rien fait"),
                ("retour-arriere", ["retour-arriere", "--config", "x", "--feu-vert", FEU], "ECRIT, NON APPLIQUE")):
            base_c = une_base()
            code, sortie, erreur = _sur_base_fictive(base_c, main, argv)
            b.check("ligne de commande : %s sans --appliquer ne commite rien, meme avec un feu vert" % nom,
                    code == 0 and erreur is None and attendu in sortie and not any(j[0] == "commit" for j in base_c.journal))
        code, sortie, erreur = _sur_base_fictive(une_base(), main, ["plan", "--json"])
        b.check("ligne de commande : plan --json rend les dix lignes sans chercher une base",
                code == 0 and erreur is None and len(json.loads(sortie)["lignes"]) == 10)

        code, sortie, erreur = _sur_base_fictive(une_base(), retour_arriere_mode, "Server=none", lecteur, None, None, False,
                                                 False, "", exps)
        b.check("retour arriere : sans --appliquer, lecture seule et compilation, rien commite, pas de feu vert exigee",
                code == 0 and erreur is None and "ECRIT, NON APPLIQUE" in sortie
                and "le lot compile sur ce serveur (SET NOEXEC ON) : rien execute" in sortie)
        base_x = une_base()
        _code, _sortie, _erreur = _sur_base_fictive(base_x, retour_arriere_mode, "Server=none", lecteur, None, None, False,
                                                    False, "", exps)
        b.check("retour arriere : sans --appliquer, le journal ne porte que la lecture et la compilation",
                _code == 0 and _erreur is None and base_x.journal == [("rollback", "presence"), ("rollback", "usage"),
                                                                        ("compilation", ("retour-arriere",))])
        code, sortie, erreur = _sur_base_fictive(une_base(refus_compilation=True), retour_arriere_mode, "Server=none",
                                                 lecteur, None, None, False, False, "", exps)
        b.check("retour arriere : un lot que le serveur refuse est dit",
                erreur is not None and "COMPILATION REFUSEE" in erreur)
        doc_avant, doc_apres = racine / "pose" / "avant" / "document.txt", racine / "pose" / "apres" / "document.txt"
        base_x = une_base()
        code, sortie, erreur = _sur_base_fictive(base_x, retour_arriere_mode, "Server=none", lecteur, racine / "retour",
                                                 doc_avant, True, False, FEU, exps)
        b.check("retour arriere applique : sain est vert -- le lot compile, UN seul commit, le document est celui "
                "d avant la pose",
                code == 0 and erreur is None and "VERT" in sortie
                and base_x.journal.count(("compilation", ("retour-arriere",))) == 1
                and base_x.journal.count(("commit", "retour-arriere")) == 1
                and _avant_journal(base_x.journal, ("compilation", ("retour-arriere",)), ("commit", "retour-arriere")))
        base_x = une_base(refus_compilation=True)
        code, sortie, erreur = _sur_base_fictive(base_x, retour_arriere_mode, "Server=none", lecteur, racine / "retour",
                                                 doc_avant, True, False, FEU, exps)
        b.check("retour arriere applique : un lot que le serveur refuse de compiler n est pas commite",
                code is None and erreur is not None and "COMPILATION REFUSEE" in erreur
                and not any(j[0] == "commit" for j in base_x.journal))
        base_x = une_base()
        _code, _sortie, erreur = _sur_base_fictive(base_x, retour_arriere_mode, "Server=none", lecteur, None, None, True,
                                                   False, FEU, exps)
        b.check("retour arriere applique : sans dossier, refuse avant tout geste -- le verdict ne repose jamais sur le "
                "seul rapport du lot",
                erreur is not None and "--dir est exigee" in erreur and base_x.journal == [])
        _code, _sortie, erreur = _sur_base_fictive(une_base(), main, ["retour-arriere", "--config", "x", "--appliquer",
                                                                       "--feu-vert", FEU])
        b.check("ligne de commande : retour-arriere --appliquer sans --dir est refuse",
                erreur is not None and "--dir est exigee" in erreur)
        for k, (nom, base_y, avant_doc) in enumerate((
                ("le document d apres n est pas celui d avant la pose", une_base(), doc_apres),
                ("six champs supprimes seulement", _BaseFictive(m, lecteur, {"avant": _inventaire_fictif(), "apres":
                                                                            _inventaire_apres()}, i_pose,
                                                                dict(i_retour, AttributesDeleted=6)), doc_avant))):
            code, sortie, erreur = _sur_base_fictive(base_y, retour_arriere_mode, "Server=none", lecteur,
                                                     racine / ("retour-" + str(k)), avant_doc, True, False, FEU, exps)
            b.check("retour arriere applique : %s rend le retour rouge" % nom,
                    code == 1 and erreur is None and "ROUGE" in sortie)

        code, _sortie, erreur = _sur_base_fictive(une_base(), comparer_mode, lecteur, doc_avant, doc_apres, False, exps)
        b.check("comparer : deux documents du lecteur, avant et apres la pose, rendent 0",
                code == 0 and erreur is None and "VERT" in _sortie)
        code, _sortie, erreur = _sur_base_fictive(une_base(), comparer_mode, lecteur, doc_apres, doc_avant, False, exps)
        b.check("comparer : les memes documents en sens inverse rendent 1", code == 1 and erreur is None and "ROUGE" in _sortie)
        doc_rouge = racine / "apres-resultat-1.txt"
        doc_rouge.write_text(apres.replace("\nRESULTAT: 0", "\nRESULTAT: 1"), encoding="utf-8", newline="\n")
        code, sortie, erreur = _sur_base_fictive(une_base(), comparer_mode, lecteur, doc_avant, doc_rouge, False, exps)
        b.check("comparer : un document dont la ligne RESULTAT dit 1 rend 1 -- et c est HORS TYPES qui le voit, "
                "pas le code du lecteur",
                code == 1 and erreur is None and "[0, 1]" in sortie
                and "HORS TYPES : RESULTAT: 0  ->  RESULTAT: 1" in sortie)
        try:
            texte_avant = modele().lire_texte_document(lecteur, doc_avant)[0]
        except SystemExit:  # the pose never wrote its document: the controls below go red, no abort
            texte_avant = None
        for codes in ([0, 1], [1, 0]):
            code, sortie, erreur = _sur_base_fictive(une_base(), comparer_mode,
                                                     _LecteurDiscret([texte_avant, apres], codes), racine, racine,
                                                     False, exps)
            b.check("comparer : un lecteur qui rend %d sans l ecrire dans le document rend 1 (avant %d, apres %d)"
                    % (max(codes), codes[0], codes[1]),
                    code == 1 and erreur is None and _codes_sortie(sortie) == codes and "ROUGE" in sortie)
        code, sortie, erreur = _sur_base_fictive(une_base(), comparer_mode, _LecteurDiscret([texte_avant, apres], [0, 0]),
                                                 racine, racine, False, exps)
        b.check("comparer : le lecteur discret sur deux documents sains rend 0 (temoin : les deux controles "
                "precedents ne rougissent pas pour une autre raison)",
                code == 0 and erreur is None and "VERT" in sortie and _codes_sortie(sortie) == [0, 0])
        code, sortie, erreur = _sur_base_fictive(une_base(), comparer_mode, lecteur, doc_avant, doc_avant, True, exps)
        b.check("comparer : en JSON, un apres qui vaut un avant rend 1 et ses ecarts",
                code == 1 and "CHAMPS AJOUTES" in " ".join(json.loads(sortie)["problemes"]))

    print("SELFTEST: %d/%d" % (b.ok, b.total))
    return 0 if b.ok == b.total else 1


# ------------------------------------------------------------------ entry
def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(
        description="W2-70 : les types Fallacy, Scenario et Virtue declarant leur cle et les elements de leur export "
                    "(application 2sxc 60, #2581) -- essai a blanc, pose, retour arriere.")
    ap.add_argument("mode", nargs="?", default="selftest",
                    choices=["selftest", "plan", "inventaire", "repetition", "comparer", "retour-arriere", "pose"])
    ap.add_argument("--config", type=pathlib.Path, help="web.config de la base visee")
    ap.add_argument("--dir", type=pathlib.Path, help="dossier de sortie (documents, rowsets, rapport)")
    ap.add_argument("--avant", type=pathlib.Path, help="comparer / retour-arriere : le document d avant")
    ap.add_argument("--apres", type=pathlib.Path, help="comparer : le document d apres")
    ap.add_argument("--marque", default=None,
                    help="valeur de TsDynDataTransaction.User (defaut : p2581-w2-70-<mode>-<UTC>) ; doit commencer par p2581-w2-70-")
    ap.add_argument("--feu-vert", default="",
                    help="la source du feu vert nomme (commentaire GitHub, message du dashboard) : pose, retour-arriere --appliquer")
    ap.add_argument("--appliquer", action="store_true", help="pose / retour-arriere : executer, avec --feu-vert")
    ap.add_argument("--selftest", action="store_true", help="l auto-test hors ligne (le mode par defaut)")
    ap.add_argument("--json", action="store_true", help="sortie JSON")
    args = ap.parse_args(argv)
    mode = "selftest" if args.selftest else args.mode

    if mode == "selftest":
        return selftest()
    exps = exports()
    if mode == "plan":
        return plan_mode(args.json, exps)
    lecteur = charger_lecteur()
    if mode == "comparer":
        if not args.avant or not args.apres:
            raise SystemExit("comparer exige --avant et --apres")
        return comparer_mode(lecteur, args.avant, args.apres, args.json, exps)
    if not args.config:
        raise SystemExit("%s exige --config <web.config>" % mode)
    if mode in ("inventaire", "repetition", "pose") and not args.dir:
        raise SystemExit("%s exige --dir" % mode)
    cs = modele().lire_connection_string(args.config)
    marque = args.marque or (PREFIXE + mode + "-" + horloge())
    garde_marque(marque)
    if mode == "inventaire":
        return inventaire_mode(cs, lecteur, args.dir, args.json, exps)
    if mode == "repetition":
        return repetition_mode(cs, lecteur, args.dir, marque, args.json, exps)
    if mode == "retour-arriere":
        return retour_arriere_mode(cs, lecteur, args.dir, args.avant, args.appliquer, args.json, args.feu_vert, exps)
    return pose_mode(cs, lecteur, args.dir, args.marque, args.feu_vert, args.appliquer, args.json, exps)


if __name__ == "__main__":
    sys.exit(main())
