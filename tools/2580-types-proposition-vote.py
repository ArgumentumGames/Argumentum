#!/usr/bin/env python3
"""The two content types of #2580 in 2sxc application 60 -- dry run, pose, rollback (#2457).

`ChangeProposal` (10 fields) and `Vote` (4 fields) are EMPTY types: no entity, no
value. Their pose is 17 rows in ONE transaction -- 1 `TsDynDataTransaction`, 2
`TsDynDataContentType`, 14 `TsDynDataAttribute` -- because that is the measured
shape of a type in this base (2026-12-14, pre-production copy: 73 attribute rows
whose `Guid`, `SysSettings`, `TransModifiedId` and `TransDeletedId` are all NULL,
orders from 0, one title per type).

  plan                              the 17 rows and the two T-SQL lots. No base, no
                                    connection string.
  inventaire  --config C --dir D    READ ONLY: counters, identity seeds, triggers,
                                    whether the two types already exist, and the
                                    schema document of the application (the six
                                    queries of the P23-69 reader) written into D.
  repetition  --config C --dir D    THE DRY RUN, ALWAYS ROLLED BACK. In one
                                    transaction: the pose lot, the document read
                                    through the six queries, the rollback lot, the
                                    document again. Outside: the document and the
                                    counters are read again and must equal the ones
                                    read before.
  comparer    --avant A --apres B   OFFLINE, criterion 2 of #2580: two documents
                                    differ on the two new types only, every other
                                    type is unchanged field by field. A or B is a
                                    `document.txt`, or a folder of rowsets.
  retour-arriere --config C         what the rollback lot would delete;
                                    `--feu-vert REF --appliquer` executes it (one
                                    transaction). The named green light is required
                                    as it is for the pose, and the lot refuses a
                                    pose whose transaction does not carry this
                                    tool's mark (`p2580-`).
  pose --config C --dir D --feu-vert REF --appliquer
                                    the gesture, for the operator holding the
                                    green light: a rolled-back rehearsal first,
                                    its documents compared, then the committed
                                    lot, compared again.

WHAT A ROLLED-BACK REHEARSAL LEAVES. Nothing persists -- except the identity
seeds: SQL Server does not give back an identity value taken by a rolled-back
insert. One rehearsal consumes 2 type ids, 14 attribute ids and 1 transaction id.

WHAT IT DOES NOT ESTABLISH (these need the committed pose): whether the 2sxc
application state sees a type written in SQL without a cache purge; whether the
2sxc type editor accepts a readable `StaticName` (the two system types of this
very application carry one, the eleven user types a GUID); whether `Vote.Proposal`
must be restricted to `ChangeProposal` -- the row carries `Entity` and nothing
else, like the 18 Entity attributes already there as far as the table shows.

THE READER IS NOT REWRITTEN HERE. The six queries and the document are those of
tools/2457-p23-69-app60-schema.py, taken from its single emission point: its
column gate and its statement guard stay between this tool and the base.

THE CONNECTION STRING is read from the `web.config` given to `--config`, handed
to the child process through its environment, never printed, never written; an
error message is masked with it. Every read runs under READ UNCOMMITTED and is
rolled back. `DB_NAME()` is printed; the server is not.

EXIT CODES. 0 the mode measured what it says; 1 a comparison or a control is
red; a refusal exits with its reason. The T-SQL lots are played by SQL Server
only: the self-test plays none of them (no server needed offline).
"""
import argparse
import copy
import datetime
import difflib
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

APP_ID = 60
LECTEUR = "2457-p23-69-app60-schema.py"
PREFIXE = "p2580-"

# Witness of the provenance guard of the rollback lot (P23-99): the text as the server
# reads it. The lot is written over several lines; this is what they join to.
GARDE_PROVENANCE = ("IF NOT EXISTS (SELECT 1 FROM TsDynDataTransaction WHERE TransactionId = @tx1 AND "
                    "LEFT([User], LEN(@pre)) = @pre) THROW 50026, ")

# Printed after a committed pose that is red. The rollback is a gesture too: it takes
# the named green light (P23-99).
COMMANDE_RETOUR = "python -I tools/%s retour-arriere --config <web.config> --feu-vert <source> --appliquer"

# The plan. Field order is the SortOrder, from 0 -- the convention of the application.
# (name of the field, 2sxc type, is the title).
PROPOSITION = {
    "StaticName": "ChangeProposal", "Name": "Change Proposal",
    "Fields": (("Dataset", "String", False), ("Pk", "String", False), ("Column", "String", False),
               ("CurrentValue", "String", False), ("ProposedValue", "String", True),
               ("Reason", "String", False), ("State", "String", False), ("PrUrl", "Hyperlink", False),
               ("Author", "String", False), ("CreatedAt", "DateTime", False)),
}
VOTE = {
    "StaticName": "Vote", "Name": "Vote",
    "Fields": (("Proposal", "Entity", False), ("Voter", "String", True),
               ("Value", "Number", False), ("CreatedAt", "DateTime", False)),
}
TYPES = (PROPOSITION, VOTE)
N_CHAMPS = sum(len(t["Fields"]) for t in TYPES)

# TsDynDataAttribute.Type is a foreign key to TsDynDataAttributeType: its eight
# rows, measured 2026-12-14 on the pre-production copy.
TYPES_DECLARES = ("Boolean", "Custom", "DateTime", "Empty", "Entity", "Hyperlink", "Number", "String")

# Every table.column the two lots and their guards name. Measured on the
# pre-production copy (2026-12-14: 13 `TsDynData` tables, 88 columns, 33 foreign
# keys, 0 trigger). A missing one refuses BEFORE any write: a lot that would not
# compile must not be discovered in the middle of a transaction.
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
    ("TsDynDataEntity", "ContentTypeId"),
    ("TsDynDataValue", "AttributeId"), ("TsDynDataRelationship", "AttributeId"),
    ("TsDynDataHistory", "TransactionId"), ("TsDynDataHistory", "SourceTable"),
    ("TsDynDataHistory", "SourceId"),
)
TABLES_INVENTAIRE = tuple(sorted({t for t, _c in COLONNES_LOTS} | {"TsDynDataAttributeType"}))
# The counters a pose is allowed to move, and by how much. The others must hold.
DELTA_COMPTEURS = {"n_types": len(TYPES), "n_attributes": N_CHAMPS, "n_transactions": 1}

_RE_CONFIG = re.compile(r'<add\s+name="SiteSqlServer"[^>]*connectionString="([^"]+)"')
_MOTS_ECRITURE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|"
    r"REVOKE|DENY|BACKUP|RESTORE|REINDEX|INTO)\b|\b(XP|SP)_", re.I)
# A green light names its source: a GitHub comment, or a dashboard message. An
# issue number is not one -- the comment is.
_RE_FEU_VERT = re.compile(r"(#issuecomment-\d+|messageId[:=]\s*[A-Za-z0-9._:-]{8,})")
_RE_ENTETE = re.compile(
    r"^-- (.+) \(id (\d+), statique (.*)\) : (\d+) champ\(s\) vivant\(s\), (\d+) entite\(s\) vivante\(s\)$")
_RE_CHAMP = re.compile(r"^   (\S+)\s+(\S+)\s+ordre (-?\d+) ?(.*)$")
# Built from the reader's own format strings (lines 512, 547 and 571 of
# tools/2457-p23-69-app60-schema.py when this was written), never retyped from a
# summary -- one letter cost six red controls on healthy documents. The living
# count MUST move (the pose adds types); the deleted count must not, and it is
# compared on its own line rather than inside the normalised header.
_RE_TETE = re.compile(
    r"^== types de l'application \d+ : (\d+) vivant\(s\), (\d+) supprime\(s\) ecarte\(s\) ==$")
_LIGNE_TETE = "== types : en-tete =="


# ------------------------------------------------------------------ PowerShell harness
# N etapes preparees, UNE transaction, COMMIT ou ROLLBACK explicite. Les valeurs
# gardent leur type : un bit devient true/false, un int reste un nombre -- le
# rapport du lecteur lit les booleens, une chaine "0" serait vraie.
# ASCII seul : le script est ecrit avec un BOM et joue par -File, jamais sur la
# ligne de commande (les guillemets y sont reecrits).
PS_HARNAIS = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Data
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture
function Conv($v) {
    if ($null -eq $v -or $v -is [System.DBNull]) { return $null }
    if ($v -is [datetime]) { return $v.ToString('yyyy-MM-ddTHH:mm:ss.fff') }
    if ($v -is [decimal]) { if ($v -eq [decimal][long]$v) { return [long]$v }; return [double]$v }
    if ($v -is [guid]) { return $v.ToString() }
    if ($v -is [byte[]]) { return [BitConverter]::ToString($v) }
    return $v
}
function Lit($rd) {
    $rows = New-Object System.Collections.ArrayList
    $names = @()
    for ($i = 0; $i -lt $rd.FieldCount; $i++) { $names += $rd.GetName($i) }
    while ($rd.Read()) {
        $row = [ordered]@{}
        for ($i = 0; $i -lt $names.Count; $i++) { $row[$names[$i]] = Conv $rd.GetValue($i) }
        [void]$rows.Add($row)
    }
    return ,$rows
}
$plan = [System.IO.File]::ReadAllText($env:T2580_PLAN) | ConvertFrom-Json
$conn = New-Object System.Data.SqlClient.SqlConnection($env:T2580_CS)
$tx = $null
$results = New-Object System.Collections.ArrayList
try {
    $conn.Open()
    if ([string]$plan.isolation -eq 'readuncommitted') { $tx = $conn.BeginTransaction([System.Data.IsolationLevel]::ReadUncommitted) }
    else { $tx = $conn.BeginTransaction([System.Data.IsolationLevel]::ReadCommitted) }
    foreach ($step in $plan.steps) {
        $cmd = $conn.CreateCommand()
        $cmd.Transaction = $tx
        $cmd.CommandTimeout = 600
        $cmd.CommandText = [string]$step.sql
        if ($null -ne $step.params) {
            foreach ($p in $step.params.PSObject.Properties) {
                $v = $p.Value
                if ($null -eq $v) { [void]$cmd.Parameters.AddWithValue($p.Name, [System.DBNull]::Value) }
                elseif ($v -is [int] -or $v -is [long]) { [void]$cmd.Parameters.AddWithValue($p.Name, [int]$v) }
                else { [void]$cmd.Parameters.AddWithValue($p.Name, [string]$v) }
            }
        }
        $coll = [string]$step.collect
        $entry = [ordered]@{ label = [string]$step.label; collect = $coll }
        if ($coll -eq 'scalar') { $entry.value = Conv $cmd.ExecuteScalar() }
        elseif ($coll -eq 'rows') { $rd = $cmd.ExecuteReader(); $entry.rows = Lit $rd; $rd.Close() }
        else { $entry.affected = $cmd.ExecuteNonQuery() }
        [void]$results.Add($entry)
    }
    if ([string]$plan.mode -eq 'commit') { $tx.Commit() }
    else { $tx.Rollback() }
    $json = ConvertTo-Json -InputObject @{ ok = $true; mode = [string]$plan.mode; results = $results } -Depth 12 -Compress
    [System.IO.File]::WriteAllText($env:T2580_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
}
catch {
    $msg = $_.Exception.Message
    if ($null -ne $tx) { try { $tx.Rollback() } catch { } }
    $json = ConvertTo-Json -InputObject @{ ok = $false; error = $msg } -Compress
    [System.IO.File]::WriteAllText($env:T2580_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
    exit 2
}
finally { $conn.Close() }
"""


# ------------------------------------------------------------------ bas niveau
def horloge():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def lire_connection_string(config_path):
    texte = pathlib.Path(config_path).read_text(encoding="utf-8-sig", errors="replace")
    m = _RE_CONFIG.search(texte)
    if not m:
        raise SystemExit("connectionString SiteSqlServer introuvable dans le web.config")
    return m.group(1)


def masque(texte, cs):
    m = re.search(r"(?i)(?:password|pwd)\s*=\s*([^;]*)", cs)
    if m and m.group(1):
        return texte.replace(m.group(1), "***")
    return texte


def verifie_select_seuls(sql):
    """Refusal BEFORE the base: the lot holds SELECT statements only."""
    hors = re.sub(r"N?'(?:[^']|'')*'", "''", sql)
    lots = [s.strip() for s in hors.split(";") if s.strip()]
    if not lots:
        raise SystemExit("REFUS: lot vide")
    for lot in lots:
        if not re.match(r"(?is)^\(*\s*(SELECT|WITH)\b", lot):
            raise SystemExit("REFUS: un lot n'est pas un SELECT seul")
        if _MOTS_ECRITURE.search(lot):
            raise SystemExit("REFUS: mot d'ecriture dans un lot de lecture")


def verifie_etapes(steps, lecture):
    """A step begins with an allowed word; no value is interpolated in a text.

    The interpolation guard has no length threshold (P23-99): a value of one, two
    or three characters written in the text is refused like a long one. A
    parameter without a value is refused as well -- an empty string is in every
    text, so it could be neither checked nor told apart. The search is a plain
    substring search: a value that a text carries for another reason (digits in
    a THROW code, a word in a message) refuses too, on purpose. Every lot this
    tool builds goes through here in its self-test, so such a collision is seen
    offline, never by an operator."""
    for s in steps:
        debut = re.match(r"(?is)^\s*(\w+)", s["sql"])
        if not debut or debut.group(1).upper() not in ("INSERT", "SELECT", "DELETE", "DECLARE"):
            # The only statement that may start with SET: the compile switch, alone.
            if s["sql"].strip().upper() not in ("SET NOEXEC ON", "SET NOEXEC OFF"):
                raise SystemExit("REFUS: etape inattendue : " + s["label"])
        if lecture:
            verifie_select_seuls(s["sql"])
        for nom, v in (s.get("params") or {}).items():
            if v is None:
                continue
            valeur = str(v)
            if not valeur:
                raise SystemExit("REFUS: un parametre est vide (etape %s) : %s" % (s["label"], nom))
            if valeur in s["sql"]:
                raise SystemExit("REFUS: la valeur du parametre %s est ecrite dans le texte SQL (etape %s)"
                                 % (nom, s["label"]))


def executer(cs, mode, steps, lecture=False, motif="TRANSACTION ANNULEE"):
    """Plays the steps in ONE transaction, ended by `mode` (rollback | commit)."""
    if mode not in ("rollback", "commit"):
        raise SystemExit("REFUS: mode de transaction inattendu : %s" % mode)
    if lecture and mode != "rollback":
        raise SystemExit("REFUS: un plan de lecture ne se commite pas")
    verifie_etapes(steps, lecture)
    plan = {"mode": mode, "isolation": "readuncommitted" if lecture else "readcommitted", "steps": steps}
    with tempfile.TemporaryDirectory(prefix=PREFIXE) as tmp:
        dossier = pathlib.Path(tmp)
        (dossier / "harnais.ps1").write_bytes(b"\xef\xbb\xbf" + PS_HARNAIS.encode("ascii"))
        (dossier / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        env = dict(os.environ, T2580_CS=cs, T2580_PLAN=str(dossier / "plan.json"), T2580_OUT=str(dossier / "out.json"))
        try:
            proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                   "-File", str(dossier / "harnais.ps1")],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        except OSError as exc:
            raise SystemExit("EXECUTION ECHOUEE : harnais PowerShell introuvable (%s)" % exc)
        sortie = dossier / "out.json"
        if not sortie.exists():
            raise SystemExit("EXECUTION ECHOUEE (rc=%s) : %s"
                             % (proc.returncode, masque(((proc.stderr or "") + (proc.stdout or ""))[:1200], cs)))
        data = json.loads(sortie.read_text(encoding="utf-8-sig"))
    if not data.get("ok"):
        raise SystemExit(motif + " : " + masque(str(data.get("error"))[:1200], cs))
    if data.get("mode") != mode:
        raise SystemExit("REFUS: la transaction s est terminee en %s, attendu %s" % (data.get("mode"), mode))
    return data


def charger_lecteur():
    chemin = pathlib.Path(__file__).resolve().parent / LECTEUR
    if not chemin.is_file():
        raise SystemExit("lecteur de schema introuvable : " + str(chemin))
    spec = importlib.util.spec_from_file_location("lecteur_p2369", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def empreintes():
    """sha256 of the two tools that produced a document."""
    out = {}
    for nom in (pathlib.Path(__file__).name, LECTEUR):
        out[nom] = hashlib.sha256((pathlib.Path(__file__).resolve().parent / nom).read_bytes()).hexdigest()
    return out


# ------------------------------------------------------------------ the plan, the lots
def lignes_plan(marque):
    """The 17 rows as they will stand once posed (ids are named, not guessed)."""
    lignes = [{"table": "TsDynDataTransaction", "Timestamp": "<a l execution>", "User": marque}]
    for t in TYPES:
        lignes.append({"table": "TsDynDataContentType", "ContentTypeId": "<identite>", "StaticName": t["StaticName"],
                       "Name": t["Name"], "Scope": "Default", "TransCreatedId": "<transaction>", "AppId": APP_ID,
                       "IsGlobal": False, "InheritContentTypeId": None, "Json": None, "SysSettings": None,
                       "TransModifiedId": None, "TransDeletedId": None})
        for k, (nom, typ, titre) in enumerate(t["Fields"]):
            lignes.append({"table": "TsDynDataAttribute", "AttributeId": "<identite>", "StaticName": nom, "Type": typ,
                           "ContentTypeId": "<type %s>" % t["StaticName"], "SortOrder": k, "IsTitle": titre,
                           "TransCreatedId": "<transaction>", "Guid": None, "SysSettings": None,
                           "TransModifiedId": None, "TransDeletedId": None})
    return lignes


def parametres_noms():
    params = {"@app": APP_ID}
    for i, t in enumerate(TYPES, 1):
        params["@s%d" % i] = t["StaticName"]
        params["@n%d" % i] = t["Name"]
    return params


def garde_marque(marque):
    """A pose writes ONE transaction row, and its mark is what tells the rollback lot
    that the two types are ITS OWN pose (P23-99): the mark must begin with this
    tool's prefix. `main` refuses before a base is looked for."""
    if not marque.startswith(PREFIXE):
        raise SystemExit("REFUS: la marque d une pose doit commencer par %s -- le retour arriere ne supprime qu une "
                         "transaction ainsi marquee : %r" % (PREFIXE, marque))



def lot_pose(marque, instant=None):
    """ONE batch: guards, 1 transaction, 2 types, 14 attributes. Returns (sql, params).
    No plan value is a literal in the text: all are parameters."""
    params = parametres_noms()
    params["@ts"] = instant or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    params["@user"] = marque
    for i, t in enumerate(TYPES, 1):
        for k, (nom, _typ, _titre) in enumerate(t["Fields"]):
            params["@f%d_%d" % (i, k)] = nom
    l = [
        "DECLARE @tx int, @ct1 int, @ct2 int, @na int;",
        "DECLARE @attrs TABLE (ContentTypeId int NOT NULL, AttributeId int NOT NULL);",
        "IF EXISTS (SELECT 1 FROM TsDynDataContentType WHERE AppId = @app "
        "AND (StaticName IN (@s1, @s2) OR Name IN (@n1, @n2))) "
        "THROW 50014, 'un des deux types existe deja dans cette application : rien ecrit', 1;",
        "INSERT INTO TsDynDataTransaction ([Timestamp], [User]) VALUES (@ts, @user);",
        "IF @@ROWCOUNT <> 1 THROW 50010, 'transaction non creee', 1;",
        "SET @tx = CAST(SCOPE_IDENTITY() AS int);",
        "IF @tx IS NULL THROW 50011, 'identite de la transaction introuvable', 1;",
    ]
    for i in (1, 2):
        l.append("INSERT INTO TsDynDataContentType (StaticName, Name, Scope, TransCreatedId, AppId, IsGlobal) "
                 "VALUES (@s%d, @n%d, N'Default', @tx, @app, 0);" % (i, i))
        l.append("IF @@ROWCOUNT <> 1 THROW %d, 'type numero %d non cree', 1;" % (510 + i, i))
        l.append("SET @ct%d = CAST(SCOPE_IDENTITY() AS int);" % i)
        for k, (_nom, typ, titre) in enumerate(TYPES[i - 1]["Fields"]):
            l.append("INSERT INTO TsDynDataAttribute (StaticName, Type, TransCreatedId, ContentTypeId, SortOrder, "
                     "IsTitle) VALUES (@f%d_%d, N'%s', @tx, @ct%d, %d, %d);"
                     % (i, k, typ, i, k, 1 if titre else 0))
            l.append("INSERT INTO @attrs VALUES (@ct%d, CAST(SCOPE_IDENTITY() AS int));" % i)
    l.append("SELECT @na = COUNT(*) FROM @attrs;")
    l.append("IF @na <> %d THROW 50015, 'nombre de champs ecrits inattendu', 1;" % N_CHAMPS)
    l.append("SELECT @tx AS TransactionId, @ct1 AS Type1Id, @ct2 AS Type2Id, @na AS Attributes, "
             "(SELECT COUNT(DISTINCT AttributeId) FROM @attrs WHERE AttributeId > 0) AS DistinctAttributeIds;")
    return "\n".join(l), params


def lot_retour_arriere():
    """ONE batch: refuses on anything that uses the two types, then deletes
    14 attribute rows, 2 type rows, and the transaction row when nothing else
    refers to it. The usage guards are atomic (see inside)."""
    attrs = "(SELECT AttributeId FROM TsDynDataAttribute WHERE ContentTypeId IN (@ct1, @ct2))"
    params = parametres_noms()
    params["@na"] = N_CHAMPS
    params["@pre"] = PREFIXE
    l = ["DECLARE @ct1 int, @ct2 int, @tx1 int, @tx2 int, @n int, @ntx int = 0;"]
    for i in (1, 2):
        l.append("SELECT @ct%d = ContentTypeId, @tx%d = TransCreatedId FROM TsDynDataContentType "
                 "WHERE AppId = @app AND StaticName = @s%d;" % (i, i, i))
        l.append("IF (SELECT COUNT(*) FROM TsDynDataContentType WHERE AppId = @app AND StaticName = @s%d) > 1 "
                 "THROW %d, 'plusieurs types portent le nom numero %d : rien devine', 1;" % (i, 520 + i, i))
    l += [
        "IF @ct1 IS NULL AND @ct2 IS NULL "
        "THROW 50020, 'retour arriere : aucun des deux types n est present', 1;",
        "IF @ct1 IS NULL OR @ct2 IS NULL "
        "THROW 50023, 'retour arriere : un seul des deux types est present : pose incomplete, ne rien deviner', 1;",
        "IF @ct1 = @ct2 THROW 50024, 'retour arriere : les deux noms designent le meme type', 1;",
        "IF @tx1 <> @tx2 "
        "THROW 50025, 'retour arriere : les deux types ne viennent pas de la meme transaction', 1;",
        # P23-99: only a POSE OF THIS TOOL is deleted. The transaction the two types
        # come from must carry the mark the pose writes -- passed as a parameter,
        # like every value. LEFT(..., LEN(@pre)) = @pre and not LIKE: the underscore
        # of the prefix is a wildcard for LIKE. A transaction row that is gone, or
        # one without a mark, refuses the same way.
        "IF NOT EXISTS (SELECT 1 FROM TsDynDataTransaction WHERE TransactionId = @tx1 "
        "AND LEFT([User], LEN(@pre)) = @pre) "
        "THROW 50026, 'retour arriere : la transaction de pose est absente ou ne porte pas la marque de cet "
        "outil : rien supprime', 1;",
        "SELECT @n = COUNT(*) FROM TsDynDataAttribute WHERE ContentTypeId IN (@ct1, @ct2);",
        "IF @n <> @na THROW 50005, 'nombre de champs inattendu : retour arriere refuse', 1;",
        # TsDynDataHistory carries SourceTable; the only value met in this base is
        # ToSIC_EAV_Entities (12260 rows, 2026-12-14). An entity id is not a field id.
        "SELECT @n = COUNT(*) FROM TsDynDataHistory WHERE TransactionId IN (@tx1, @tx2) "
        "OR (SourceTable <> 'ToSIC_EAV_Entities' AND (SourceId IN (@ct1, @ct2) OR SourceId IN %s));" % attrs,
        "IF @n <> 0 THROW 50004, 'historique present : retour arriere refuse', 1;",
        # ATOMIC. TsDynDataValue.AttributeId and TsDynDataRelationship.AttributeId are
        # foreign keys ON DELETE CASCADE (measured 2026-12-14): a hard delete would take
        # the values and the relationships away without a word. So a row is flagged
        # only if nothing uses it, in ONE statement -- a usage that appears meanwhile
        # is not flagged, the count differs, and nothing is deleted.
        "UPDATE TsDynDataAttribute SET TransDeletedId = @tx1 "
        "WHERE ContentTypeId IN (@ct1, @ct2) AND TransDeletedId IS NULL "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataValue v WHERE v.AttributeId = TsDynDataAttribute.AttributeId) "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataRelationship r "
        "WHERE r.AttributeId = TsDynDataAttribute.AttributeId);",
        "IF @@ROWCOUNT <> @na THROW 50002, 'un champ porte une valeur ou une relation : retour arriere refuse', 1;",
        "UPDATE TsDynDataContentType SET TransDeletedId = @tx1 "
        "WHERE ContentTypeId IN (@ct1, @ct2) AND TransDeletedId IS NULL "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataEntity e "
        "WHERE e.ContentTypeId = TsDynDataContentType.ContentTypeId);",
        "IF @@ROWCOUNT <> 2 THROW 50001, 'un type porte une entite : retour arriere refuse', 1;",
        "DELETE FROM TsDynDataAttribute WHERE ContentTypeId IN (@ct1, @ct2);",
        "IF @@ROWCOUNT <> @na THROW 50006, 'champs non supprimes comme attendu', 1;",
        "DELETE FROM TsDynDataContentType WHERE ContentTypeId IN (@ct1, @ct2);",
        "IF @@ROWCOUNT <> 2 THROW 50007, 'types non supprimes comme attendu', 1;",
        "IF NOT EXISTS (SELECT 1 FROM TsDynDataContentType WHERE TransCreatedId = @tx1 "
        "OR TransModifiedId = @tx1 OR TransDeletedId = @tx1) "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataAttribute WHERE TransCreatedId = @tx1 "
        "OR TransModifiedId = @tx1 OR TransDeletedId = @tx1) "
        "AND NOT EXISTS (SELECT 1 FROM TsDynDataHistory WHERE TransactionId = @tx1) "
        "BEGIN DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx1; SET @ntx = @@ROWCOUNT; END",
        # `Transaction` is a reserved word of T-SQL: as an alias it broke the lot
        # (2026-12-14, first rehearsal -- rolled back, nothing persisted).
        "SELECT @ct1 AS Type1Id, @ct2 AS Type2Id, @na AS Attributes, @ntx AS TransactionDeleted;",
    ]
    return "\n".join(l), params


def etapes_compilage(lots):
    """The lots COMPILED by SQL Server and executed by nobody: `SET NOEXEC ON`
    makes the server compile what follows and skip its execution. A reserved
    word, a bad alias, a column the base spells otherwise, a type that would not
    convert -- all refused before the first INSERT. Played first, always.
    `lots` = [(name, sql, params)]."""
    etapes = []
    for nom, sql, params in lots:
        etapes += [{"label": "noexec-on", "collect": "none", "sql": "SET NOEXEC ON", "params": {}},
                   {"label": "compilation-" + nom, "collect": "none", "sql": sql, "params": params},
                   {"label": "noexec-off", "collect": "none", "sql": "SET NOEXEC OFF", "params": {}}]
    return etapes


def compiler_lots(cs, lots):
    executer(cs, "rollback", etapes_compilage(lots), motif="COMPILATION REFUSEE (rien execute)")


def etapes_lectures(lecteur, vu):
    """The reader's six queries, taken from its emission point (column gate and
    statement guard included): one SELECT per step."""
    return [{"label": nom, "collect": "rows", "sql": sql, "params": {}} for nom, sql in lecteur.emit(None, vu, "tsql")]


SQL_COMPTEURS = (
    "SELECT (SELECT COUNT(*) FROM TsDynDataEntity) AS entities, (SELECT COUNT(*) FROM TsDynDataValue) AS n_values, "
    "(SELECT COUNT(*) FROM TsDynDataValueDimension) AS n_dimensions, "
    "(SELECT COUNT(*) FROM TsDynDataRelationship) AS n_relationships, "
    "(SELECT COUNT(*) FROM TsDynDataHistory) AS n_history, (SELECT COUNT(*) FROM TsDynDataTransaction) AS n_transactions, "
    "(SELECT COUNT(*) FROM TsDynDataContentType) AS n_types, (SELECT COUNT(*) FROM TsDynDataAttribute) AS n_attributes")
SQL_GRAINES = (
    "SELECT IDENT_CURRENT('TsDynDataContentType') AS type_seed, IDENT_CURRENT('TsDynDataAttribute') AS attribute_seed, "
    "IDENT_CURRENT('TsDynDataTransaction') AS transaction_seed, CAST(DB_NAME() AS nvarchar(128)) AS db_name")
SQL_APPLICATION = "SELECT AppId, Name, ZoneId FROM TsDynDataApp WHERE AppId = %d" % APP_ID
SQL_PRESENCE = ("SELECT ContentTypeId, StaticName, Name, TransCreatedId, TransDeletedId FROM TsDynDataContentType "
                "WHERE AppId = @app AND (StaticName IN (@s1, @s2) OR Name IN (@n1, @n2))")
SQL_TYPE_VIVANTS = ("SELECT COUNT(*) AS n_live FROM TsDynDataContentType "
                    "WHERE AppId = %d AND TransDeletedId IS NULL" % APP_ID)
SQL_DECLARATIONS = "SELECT Type FROM TsDynDataAttributeType ORDER BY Type"
SQL_DECLENCHEURS = (
    "SELECT t.name, t.parent_class_desc, OBJECT_NAME(t.parent_id) AS tbl, t.is_disabled FROM sys.triggers t "
    "WHERE t.parent_class = 0 OR OBJECT_NAME(t.parent_id) IN "
    "('TsDynDataContentType', 'TsDynDataAttribute', 'TsDynDataTransaction')")
# Where the relationships of this base live. Measured 2026-12-14 on the
# pre-production copy: TsDynDataRelationship holds rows, TsDynDataValue holds
# NONE typed Entity -- so the reader's relation query, which joins the values,
# prints `relation, aucune valeur` for every Entity field whatever it points to.
SQL_RELATIONS = (
    "SELECT (SELECT COUNT(*) FROM TsDynDataRelationship) AS n_relationship_rows, "
    "(SELECT COUNT(*) FROM TsDynDataValue v JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
    "WHERE a.Type = 'Entity') AS n_entity_values")
SQL_COLONNES = (
    "SELECT TABLE_NAME AS table_name, COLUMN_NAME AS column_name FROM INFORMATION_SCHEMA.COLUMNS "
    "WHERE TABLE_NAME IN (%s)" % ", ".join("'%s'" % t for t in TABLES_INVENTAIRE))
SQL_USAGE = (
    "SELECT (SELECT COUNT(*) FROM TsDynDataEntity WHERE ContentTypeId IN "
    "(SELECT ContentTypeId FROM TsDynDataContentType WHERE AppId = @app AND StaticName IN (@s1, @s2))) AS entities, "
    "(SELECT COUNT(*) FROM TsDynDataValue WHERE AttributeId IN "
    "(SELECT AttributeId FROM TsDynDataAttribute WHERE ContentTypeId IN "
    "(SELECT ContentTypeId FROM TsDynDataContentType WHERE AppId = @app AND StaticName IN (@s1, @s2)))) AS n_values, "
    "(SELECT COUNT(*) FROM TsDynDataRelationship WHERE AttributeId IN "
    "(SELECT AttributeId FROM TsDynDataAttribute WHERE ContentTypeId IN "
    "(SELECT ContentTypeId FROM TsDynDataContentType WHERE AppId = @app AND StaticName IN (@s1, @s2)))) AS n_relationships")


def etapes_inventaire():
    return [
        {"label": "compteurs", "collect": "rows", "sql": SQL_COMPTEURS, "params": {}},
        {"label": "graines", "collect": "rows", "sql": SQL_GRAINES, "params": {}},
        {"label": "application", "collect": "rows", "sql": SQL_APPLICATION, "params": {}},
        {"label": "presence", "collect": "rows", "sql": SQL_PRESENCE, "params": parametres_noms()},
        {"label": "type_vivants", "collect": "rows", "sql": SQL_TYPE_VIVANTS, "params": {}},
        {"label": "declarations", "collect": "rows", "sql": SQL_DECLARATIONS, "params": {}},
        {"label": "declencheurs", "collect": "rows", "sql": SQL_DECLENCHEURS, "params": {}},
        {"label": "colonnes", "collect": "rows", "sql": SQL_COLONNES, "params": {}},
        {"label": "relations", "collect": "rows", "sql": SQL_RELATIONS, "params": {}},
    ]


def lire_inventaire(res):
    """The nine rowsets of `etapes_inventaire` -> one dict."""
    return {"compteurs": res[0]["rows"][0], "graines": res[1]["rows"][0], "application": res[2]["rows"],
            "presence": res[3]["rows"], "types_vivants": res[4]["rows"][0]["n_live"],
            "declarations": sorted(r["Type"] for r in res[5]["rows"]), "declencheurs": res[6]["rows"],
            "colonnes": {(r["table_name"], r["column_name"]) for r in res[7]["rows"]},
            "relations": res[8]["rows"][0]}


def inventaire(cs):
    """READ ONLY: one transaction, READ UNCOMMITTED, rolled back."""
    return lire_inventaire(executer(cs, "rollback", etapes_inventaire(), lecture=True)["results"])


def ecarts_compteurs(avant, apres, attendus):
    """The counters whose move is not the one expected. [] = every move is as expected."""
    ecarts = []
    for cle in sorted(set(avant) | set(apres)):
        delta = apres.get(cle, 0) - avant.get(cle, 0)
        if delta != attendus.get(cle, 0):
            ecarts.append("%s : %s -> %s (attendu %s)" % (cle, avant.get(cle), apres.get(cle),
                                                          avant.get(cle, 0) + attendus.get(cle, 0)))
    return ecarts


def garde_avant_pose(inv):
    """Refuses before any write: a type already there, a trigger, a field type
    the base does not declare, a missing application, a missing column."""
    if not inv["application"]:
        raise SystemExit("REFUS: l'application %d est absente de cette base" % APP_ID)
    if inv["presence"]:
        raise SystemExit("REFUS: un des deux types existe deja (%s) : rien ecrit"
                         % "; ".join("%s / id %s" % (r["StaticName"], r["ContentTypeId"]) for r in inv["presence"]))
    if inv["declencheurs"]:
        raise SystemExit("REFUS: un declencheur est declare sur les tables ecrites (%s) : effet non mesure"
                         % "; ".join(str(r["tbl"] or r["parent_class_desc"]) + " / " + str(r["name"])
                                     for r in inv["declencheurs"]))
    manquants = sorted({typ for t in TYPES for _n, typ, _x in t["Fields"]} - set(inv["declarations"]))
    if manquants:
        raise SystemExit("REFUS: type(s) de champ non declare(s) par la base : %s" % ", ".join(manquants))
    absentes = sorted(set(COLONNES_LOTS) - set(inv["colonnes"]))
    if absentes:
        raise SystemExit("REFUS: colonne(s) absente(s) de la base, les lots n y compileraient pas : %s"
                         % ", ".join("%s.%s" % c for c in absentes))


def garde_feu_vert(texte, geste="la pose"):
    if not texte or len(texte) < 12 or not _RE_FEU_VERT.search(texte):
        raise SystemExit("REFUS: --feu-vert doit citer sa source (un commentaire GitHub, ou l identifiant "
                         "d un message du dashboard) : %s n a pas de feu vert nomme" % geste)


# ------------------------------------------------------------------ documents
def ecrire_jeu(dossier, jeu, texte, code, meta):
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, rows in jeu.items():
        with (dossier / ("%s.jsonl" % nom)).open("w", encoding="utf-8", newline="\n") as fh:
            for row in rows or []:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    (dossier / "document.txt").write_text(texte + "\n", encoding="utf-8", newline="\n")
    (dossier / "meta.json").write_text(json.dumps(dict(meta, resultat=code), ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8", newline="\n")


def jeu_document(lecteur, colonnes, rowsets, dossier=None, meta=None):
    """The document built from rowsets the harness has just read. -> (text, exit code)"""
    jeu = {"columns": colonnes}
    for (nom, _sql), rows in zip(lecteur.emit(None, lecteur.columns_by_table(colonnes), "tsql"), rowsets):
        jeu[nom] = rows
    texte, code = lecteur.build_report(jeu)
    if dossier is not None:
        ecrire_jeu(dossier, jeu, texte, code, meta or {})
    return texte, code


def lire_document(cs, lecteur, dossier, meta):
    """The reader's document, read from the base: READ UNCOMMITTED, rolled back.
    -> (text, exit code, columns rowset)"""
    colonnes = executer(cs, "rollback", [{"label": "columns", "collect": "rows",
                                          "sql": lecteur.query_columns("tsql"), "params": {}}],
                        lecture=True)["results"][0]["rows"]
    res = executer(cs, "rollback", etapes_lectures(lecteur, lecteur.columns_by_table(colonnes)), lecture=True)["results"]
    return jeu_document(lecteur, colonnes, [r["rows"] for r in res], dossier, meta) + (colonnes,)


def lire_texte_document(lecteur, chemin):
    """(text, reader's exit code) from a `document.txt`, or from a folder of rowsets."""
    p = pathlib.Path(chemin)
    if p.is_file():
        texte = p.read_text(encoding="utf-8-sig").rstrip("\n")
        m = re.search(r"^RESULTAT: (\d)$", texte, re.M)
        return texte, int(m.group(1)) if m else None
    if not p.is_dir():
        raise SystemExit("document introuvable : %s" % p)
    return lecteur.build_report(lecteur.load_sets(p))


# ------------------------------------------------------------------ comparator
def analyser(texte):
    """A document -> its types (id -> name, static name, fields), the lines that
    are not a type, and whether the reader flagged a problem."""
    types, autres, courant = {}, [], None
    probleme = False
    for ligne in texte.splitlines():
        if not ligne.strip():
            continue
        m = _RE_ENTETE.match(ligne)
        if m:
            courant = int(m.group(2))
            types[courant] = {"nom": m.group(1), "statique": m.group(3), "entites": int(m.group(5)), "champs": []}
            continue
        m = _RE_CHAMP.match(ligne)
        if m and courant is not None:
            marques = m.group(4).strip()
            titre = marques == "titre" or marques.startswith("titre · ")
            types[courant]["champs"].append({"nom": m.group(1), "type": m.group(2), "ordre": int(m.group(3)),
                                             "titre": titre, "marques": marques})
            continue
        courant = None
        if ligne.startswith("PROBLEME"):
            probleme = True
        m = _RE_TETE.match(ligne)
        if m:
            autres.append(_LIGNE_TETE)
            autres.append("   supprime(s) ecarte(s) : " + m.group(2))
            continue
        autres.append(ligne)
    return {"types": types, "autres": autres, "probleme": probleme}


def _cle(champ):
    return (champ["nom"], champ["type"], champ["ordre"], champ["titre"])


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


def comparer_documents(avant, apres, attendu=TYPES):
    """Criterion 2 of #2580. The two documents differ on the new types only; the
    others are unchanged FIELD BY FIELD (name, type, order, title). Entity counts
    and value marks of the existing types are content: noted, never enforced."""
    a, b = analyser(avant), analyser(apres)
    problemes, notes = [], []
    if a["probleme"] or b["probleme"]:
        problemes.append("PROBLEME : un document porte un probleme du lecteur")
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
        if [_cle(c) for c in ta["champs"]] != [_cle(c) for c in tb["champs"]]:
            problemes.append("CHAMPS MODIFIES : %s (id %s)" % (ta["nom"], i))
        if ta["entites"] != tb["entites"]:
            notes.append("entites de %s : %s -> %s (contenu, non exige)" % (ta["nom"], ta["entites"], tb["entites"]))
    nouveaux = [i for i in b["types"] if i not in a["types"]]
    statiques = sorted(b["types"][i]["statique"] for i in nouveaux)
    if statiques != sorted(t["StaticName"] for t in attendu):
        problemes.append("NOUVEAUX TYPES : %s, attendu %s" % (statiques, sorted(t["StaticName"] for t in attendu)))
    for i in nouveaux:
        t = b["types"][i]
        plan = next((p for p in attendu if p["StaticName"] == t["statique"]), None)
        if plan is None:
            continue
        if t["champs"] != _champs_voulus(plan):
            problemes.append("CHAMPS DU PLAN : %s porte des champs differents du plan" % t["statique"])
        if t["entites"] != 0:
            problemes.append("ENTITES NOUVELLES : %s porte %s entite(s), attendu 0" % (t["statique"], t["entites"]))
        if t["nom"] != plan["Name"]:
            problemes.append("NOM DU PLAN : %s s affiche << %s >>, attendu << %s >>"
                             % (t["statique"], t["nom"], plan["Name"]))
    return {"ok": not problemes, "problemes": problemes, "notes": notes,
            "nouveaux": [(i, b["types"][i]["nom"], len(b["types"][i]["champs"])) for i in nouveaux],
            "types_avant": len(a["types"]), "types_apres": len(b["types"])}


def _sans_notes(c):
    return {k: v for k, v in c.items() if k != "notes"}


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
        "identites_posees": ids_pose, "retour_arriere": ids_retour,
    }
    ok = (cmp_["ok"] and rap["document_apres_retour_identique"] and rap["document_hors_transaction_identique"]
          and rap["compteurs"]["identiques"] and list(codes) == [0, 0, 0, 0]
          and ids_pose.get("Attributes") == N_CHAMPS and ids_pose.get("DistinctAttributeIds") == N_CHAMPS
          and ids_retour.get("Attributes") == N_CHAMPS and ids_retour.get("TransactionDeleted") == 1)
    rap["ok"] = ok
    return ok, rap


def resume_comparaison(c):
    print("  comparaison : %s (%d type(s) avant, %d apres)"
          % ("OK" if c["ok"] else "ECART", c["types_avant"], c["types_apres"]))
    for i, nom, k in c["nouveaux"]:
        print("    nouveau : %s (id %s), %d champ(s)" % (nom, i, k))
    for p in c["problemes"]:
        print("    ECART : %s" % p)
    for n in c["notes"]:
        print("    note : %s" % n)


# ------------------------------------------------------------------ modes
def plan_mode(sortie_json):
    marque = PREFIXE + "plan-" + horloge()
    sql_pose, _p = lot_pose(marque, "2026-12-14T00:00:00")
    sql_retour, _q = lot_retour_arriere()
    if sortie_json:
        print(json.dumps({"lignes": lignes_plan(marque), "pose": sql_pose, "retour_arriere": sql_retour},
                         ensure_ascii=False, indent=1))
        return 0
    print("PLAN #2580 -- %d lignes en UNE transaction (application %d)" % (1 + len(TYPES) + N_CHAMPS, APP_ID))
    for n, l in enumerate(lignes_plan(marque), 1):
        print("  %2d. %s : %s" % (n, l["table"], json.dumps({k: v for k, v in l.items() if k != "table"},
                                                           ensure_ascii=False)))
    print("\nLOT DE POSE (les valeurs sont des parametres @x, jamais des litteraux) :")
    print(sql_pose)
    print("\nLOT DE RETOUR ARRIERE (ecrit avant la pose) :")
    print(sql_retour)
    return 0


def inventaire_mode(cs, lecteur, dossier, sortie_json):
    inv = inventaire(cs)
    garde = "PASSE"
    try:
        garde_avant_pose(inv)
    except SystemExit as exc:
        garde = str(exc.code)
    texte, code, _cols = lire_document(cs, lecteur, dossier, dict(empreintes(), mode="inventaire"))
    colonnes = sorted("%s.%s" % c for c in inv["colonnes"])
    if sortie_json:
        print(json.dumps({"inventaire": dict(inv, colonnes=colonnes), "garde_avant_pose": garde,
                          "document": texte, "resultat": code}, ensure_ascii=False, indent=1))
        return 0
    print("INVENTAIRE -- lecture seule, transaction annulee")
    print("  base : %s ; application %d : %s" % (inv["graines"]["db_name"], APP_ID,
                                                 "absente" if not inv["application"] else "presente"))
    print("  compteurs : %s" % json.dumps(inv["compteurs"]))
    print("  graines d identite : %s" % json.dumps({k: v for k, v in inv["graines"].items() if k != "db_name"}))
    print("  types vivants de l application : %s" % inv["types_vivants"])
    print("  types du plan deja presents : %s" % len(inv["presence"]))
    print("  types de champ declares : %s" % ", ".join(inv["declarations"]))
    print("  declencheurs sur les tables ecrites : %s" % len(inv["declencheurs"]))
    print("  colonnes nommees par les lots : %d sur %d"
          % (sum(1 for c in COLONNES_LOTS if c in inv["colonnes"]), len(COLONNES_LOTS)))
    print("  relations : %s -- le lecteur P23-69 lit les valeurs de type Entity, pas la table "
          "des relations : sa marque 'relation, aucune valeur' ne dit rien des relations reelles"
          % json.dumps(inv["relations"]))
    print("  garde avant pose : %s" % garde)
    print("  document : %s (%s ligne(s), resultat du lecteur %s)" % (dossier / "document.txt",
                                                                     len(texte.splitlines()), code))
    return 0 if code == 0 and garde == "PASSE" else 1


def repetition_mode(cs, lecteur, dossier, marque, sortie_json):
    """The dry run. Nothing is committed: the harness rolls the transaction back."""
    inv_avant = inventaire(cs)
    garde_avant_pose(inv_avant)
    meta = dict(empreintes(), mode="repetition", marque=marque, horloge_utc=horloge())
    avant, code_avant, colonnes = lire_document(cs, lecteur, dossier / "avant", meta)
    vu = lecteur.columns_by_table(colonnes)
    sql_pose, p_pose = lot_pose(marque)
    sql_retour, p_retour = lot_retour_arriere()
    compiler_lots(cs, [("pose", sql_pose, p_pose), ("retour-arriere", sql_retour, p_retour)])
    etapes = [{"label": "pose", "collect": "rows", "sql": sql_pose, "params": p_pose}] + etapes_lectures(lecteur, vu)
    etapes.append({"label": "retour-arriere", "collect": "rows", "sql": sql_retour, "params": p_retour})
    etapes += etapes_lectures(lecteur, vu)
    data = executer(cs, "rollback", etapes)
    r = data["results"]
    n = len(lecteur.QUERIES)
    ids_pose, ids_retour = r[0]["rows"][0], r[n + 1]["rows"][0]
    texte_pose, code_pose = jeu_document(lecteur, colonnes, [x["rows"] for x in r[1:n + 1]], dossier / "apres-pose", meta)
    texte_retour, code_retour = jeu_document(lecteur, colonnes, [x["rows"] for x in r[n + 2:]],
                                             dossier / "apres-retour", meta)
    hors, code_hors, _c = lire_document(cs, lecteur, dossier / "hors-transaction", meta)
    inv_apres = inventaire(cs)
    cmp_ = comparer_documents(avant, texte_pose)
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
        print("REPETITION #2580 -- transaction %s : rien ne persiste" % str(data["mode"]).upper())
        print("  base : %s ; application %d ; marque : %s" % (rapport["base"], APP_ID, marque))
        print("  pose (dans la transaction, puis annulee) : %s" % json.dumps(ids_pose))
        print("  retour arriere (dans la meme transaction) : %s" % json.dumps(ids_retour))
        resume_comparaison(cmp_)
        print("  document apres retour arriere identique a l avant : %s" % rap["document_apres_retour_identique"])
        print("  document hors transaction identique a l avant : %s" % rap["document_hors_transaction_identique"])
        print("  compteurs avant = apres : %s (%s)" % (rap["compteurs"]["identiques"], json.dumps(rap["compteurs"]["avant"])))
        print("  graines d identite consommees : %s" % json.dumps(rap["graines"]["consommees"]))
        print("  VERDICT : %s" % ("VERT" if ok else "ROUGE"))
    return 0 if ok else 1


def comparer_mode(lecteur, avant, apres, sortie_json):
    ta, ca = lire_texte_document(lecteur, avant)
    tb, cb = lire_texte_document(lecteur, apres)
    c = comparer_documents(ta, tb)
    c["diff"] = [d for d in difflib.unified_diff(ta.splitlines(), tb.splitlines(), "avant", "apres", lineterm="", n=0)][:80]
    c["resultat_lecteur"] = [ca, cb]
    ok = c["ok"] and ca == 0 and cb == 0
    if sortie_json:
        print(json.dumps(dict(c, ok=ok), ensure_ascii=False, indent=1))
    else:
        print("COMPARAISON -- critere 2 de #2580 (hors ligne)")
        resume_comparaison(c)
        print("  resultat du lecteur (avant, apres) : %s" % c["resultat_lecteur"])
        print("  difference des deux documents (%d ligne(s) affichee(s) au plus) :" % len(c["diff"]))
        for d in c["diff"]:
            print("    " + d)
        print("  VERDICT : %s" % ("VERT" if ok else "ROUGE"))
    return 0 if ok else 1


def retour_arriere_mode(cs, lecteur, dossier, avant, appliquer, sortie_json, feu_vert=""):
    sql, params = lot_retour_arriere()
    if not appliquer:
        res = executer(cs, "rollback", [{"label": "presence", "collect": "rows", "sql": SQL_PRESENCE, "params": params},
                                        {"label": "usage", "collect": "rows", "sql": SQL_USAGE, "params": params}],
                       lecture=True)["results"]
        presence, usage = res[0]["rows"], res[1]["rows"][0]
        print("RETOUR ARRIERE -- ECRIT, NON APPLIQUE (lecture seule)")
        print("  types du plan presents : %s" % json.dumps(presence))
        print("  ce qui en depend : %s" % json.dumps(usage))
        print("  le lot supprime %d champ(s), 2 types, puis la transaction si plus rien ne la refere ; "
              "il refuse sur toute entite, valeur, relation ou historique." % N_CHAMPS)
        compiler_lots(cs, [("retour-arriere", sql, params)])
        print("  le lot compile sur ce serveur (SET NOEXEC ON) : rien execute")
        return 0
    # P23-99: the heaviest gesture of the tool is guarded like the pose. The named
    # green light, refused before a base is looked for.
    garde_feu_vert(feu_vert, "le retour arriere")

    data = executer(cs, "commit", [{"label": "retour-arriere", "collect": "rows", "sql": sql, "params": params}])
    ids = data["results"][0]["rows"][0]
    ok = ids.get("Attributes") == N_CHAMPS and ids.get("TransactionDeleted") in (0, 1)
    rapport = {"mode": "retour arriere (transaction commit)", "identites": ids, "horloge_utc": horloge(),
               "empreintes": empreintes()}
    if dossier:
        texte, code, _c = lire_document(cs, lecteur, dossier, dict(empreintes(), mode="retour-arriere"))
        rapport["resultat_lecteur"] = code
        ok = ok and code == 0
        if avant:
            identique = lire_texte_document(lecteur, avant)[0] == texte
            rapport["document_identique_a_avant_pose"] = identique
            ok = ok and identique
    if sortie_json:
        print(json.dumps(dict(rapport, ok=ok), ensure_ascii=False, indent=1))
    else:
        print("RETOUR ARRIERE -- APPLIQUE : %s" % json.dumps(ids))
        print("  VERDICT : %s" % ("VERT" if ok else "ROUGE"))
    return 0 if ok else 1


def pose_mode(cs, lecteur, dossier, marque, feu_vert, appliquer, sortie_json):
    garde_feu_vert(feu_vert)
    if not appliquer:
        print("POSE #2580 -- rien fait : --appliquer absent. La pose exige --appliquer ET --feu-vert <source>.")
        return 0
    marque = marque or (PREFIXE + "pose-" + horloge())
    print("POSE #2580 -- etape 1/2 : repetition annulee")
    if repetition_mode(cs, lecteur, dossier / "repetition", marque + "-repetition", False) != 0:
        raise SystemExit("REFUS: la repetition annulee est rouge -- rien n est commite")
    inv = inventaire(cs)
    garde_avant_pose(inv)
    meta = dict(empreintes(), mode="pose", marque=marque, feu_vert=feu_vert, horloge_utc=horloge())
    avant, code_avant, colonnes = lire_document(cs, lecteur, dossier / "avant", meta)
    vu = lecteur.columns_by_table(colonnes)
    sql_pose, params = lot_pose(marque)
    compiler_lots(cs, [("pose", sql_pose, params), ("retour-arriere", *lot_retour_arriere())])
    print("POSE #2580 -- etape 2/2 : lot commite (feu vert : %s)" % feu_vert)
    data = executer(cs, "commit", [{"label": "pose", "collect": "rows", "sql": sql_pose, "params": params}]
                    + etapes_lectures(lecteur, vu))
    r = data["results"]
    n = len(lecteur.QUERIES)
    ids = r[0]["rows"][0]
    texte_pose, code_pose = jeu_document(lecteur, colonnes, [x["rows"] for x in r[1:n + 1]], dossier / "pose", meta)
    apres, code_apres, _c = lire_document(cs, lecteur, dossier / "apres", meta)
    inv_apres = inventaire(cs)
    ecarts = ecarts_compteurs(inv["compteurs"], inv_apres["compteurs"], DELTA_COMPTEURS)
    dans = comparer_documents(avant, texte_pose)
    hors = comparer_documents(avant, apres)
    ok = (dans["ok"] and hors["ok"] and code_avant == 0 and code_pose == 0 and code_apres == 0 and not ecarts
          and ids.get("Attributes") == N_CHAMPS and ids.get("DistinctAttributeIds") == N_CHAMPS)
    rapport = {"mode": "pose (transaction commit)", "base": inv["graines"]["db_name"], "marque": marque,
               "feu_vert": feu_vert, "horloge_utc": meta["horloge_utc"], "identites_posees": ids,
               "comparaison_dans_la_transaction": _sans_notes(dans), "comparaison_hors_transaction": _sans_notes(hors),
               "compteurs": {"avant": inv["compteurs"], "apres": inv_apres["compteurs"],
                             "attendus": dict(DELTA_COMPTEURS), "ecarts": ecarts},
               "resultat_lecteur": [code_avant, code_pose, code_apres], "empreintes": empreintes()}
    (dossier / "rapport-pose.json").write_text(json.dumps(dict(rapport, ok=ok), ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf-8", newline="\n")
    if sortie_json:
        print(json.dumps(dict(rapport, ok=ok), ensure_ascii=False, indent=1))
    else:
        print("POSE #2580 -- commitee : %s" % json.dumps(ids))
        print("  dans la transaction :")
        resume_comparaison(dans)
        print("  hors transaction :")
        resume_comparaison(hors)
        print("  compteurs : deplacement attendu des types (%d), des champs (%d) et des transactions (1) ; %s"
              % (DELTA_COMPTEURS["n_types"], DELTA_COMPTEURS["n_attributes"],
                 "aucun autre ecart" if not ecarts else "ECARTS : " + " ; ".join(ecarts)))
        print("  VERDICT : %s" % ("VERT" if ok else "ROUGE"))
    if not ok:
        print("ECART APRES COMMIT -- retour arriere requis :")
        print("  " + COMMANDE_RETOUR % pathlib.Path(__file__).name)
    return 0 if ok else 1


# ------------------------------------------------------------------ self-test
def _passe(fonction, *args):
    try:
        fonction(*args)
    except SystemExit:
        return False
    return True


class Bilan:
    """Counts the controls of the self-test; a red one prints its name."""

    def __init__(self):
        self.ok = 0
        self.total = 0

    def check(self, nom, condition):
        self.total += 1
        if condition:
            self.ok += 1
        else:
            print("  ROUGE : " + nom)

    def passe(self, nom, fonction, *args):
        self.total += 1
        try:
            fonction(*args)
        except SystemExit as exc:
            print("  ROUGE (refuse a tort : %s) : %s" % (exc.code, nom))
        else:
            self.ok += 1

    def rouge(self, nom, fonction, *args, motif=None):
        """`fonction(*args)` must refuse, by a SystemExit whose text carries `motif`."""
        self.total += 1
        try:
            fonction(*args)
        except SystemExit as exc:
            if motif is None or motif in str(exc.code):
                self.ok += 1
            else:
                print("  ROUGE (refus d un autre motif : %s) : %s" % (exc.code, nom))
        else:
            print("  ROUGE (aucun refus) : " + nom)


GUIDS = {"App-Resources": "App-Resources", "App-Settings": "App-Settings",
         "Comment": "11111111-1111-1111-1111-111111111111",
         "Fallacy": "22222222-2222-2222-2222-222222222222",
         "Old Type": "33333333-3333-3333-3333-333333333333"}


def _colonnes_fictives(lecteur):
    colonnes, vues = [], set()
    for requete in lecteur.REQUIRED.values():
        for table, cols in requete.items():
            for c in cols:
                if (table, c) not in vues:
                    vues.add((table, c))
                    colonnes.append({"table_name": table, "column_name": c, "data_type": "int",
                                     "ordinal": len(vues), "is_nullable": "YES"})
    return colonnes


def jeux_fictifs(lecteur, avec_nouveaux=True):
    """An in-memory base on the measured shape of application 60 (2026-12-14):
    system types with a readable static name, user types with a GUID, one title
    per type, orders from 0, Entity attributes. `avec_nouveaux` adds the plan as
    the pose would write it."""
    types = [
        {"type_id": 369, "type_name": "App-Resources", "static_name": GUIDS["App-Resources"], "deleted_id": None, "entities": 1},
        {"type_id": 370, "type_name": "App-Settings", "static_name": GUIDS["App-Settings"], "deleted_id": None, "entities": 1},
        {"type_id": 374, "type_name": "Comment", "static_name": GUIDS["Comment"], "deleted_id": None, "entities": 12},
        {"type_id": 376, "type_name": "Fallacy", "static_name": GUIDS["Fallacy"], "deleted_id": None, "entities": 175},
        {"type_id": 380, "type_name": "Old Type", "static_name": GUIDS["Old Type"], "deleted_id": 700, "entities": 0},
    ]
    attrs = [
        {"attribute_id": 1894, "attribute_name": "Key", "attribute_type": "String", "sort_order": 0, "is_title": True, "type_id": 369, "deleted_id": None},
        {"attribute_id": 1895, "attribute_name": "Value", "attribute_type": "String", "sort_order": 1, "is_title": False, "type_id": 369, "deleted_id": None},
        {"attribute_id": 1900, "attribute_name": "Text", "attribute_type": "String", "sort_order": 0, "is_title": True, "type_id": 374, "deleted_id": None},
        {"attribute_id": 1901, "attribute_name": "ParentTopic", "attribute_type": "Entity", "sort_order": 1, "is_title": False, "type_id": 374, "deleted_id": None},
        {"attribute_id": 1902, "attribute_name": "CreatedAt", "attribute_type": "DateTime", "sort_order": 2, "is_title": False, "type_id": 374, "deleted_id": None},
        {"attribute_id": 1910, "attribute_name": "Title", "attribute_type": "String", "sort_order": 0, "is_title": True, "type_id": 376, "deleted_id": None},
        {"attribute_id": 1911, "attribute_name": "Family", "attribute_type": "Entity", "sort_order": 1, "is_title": False, "type_id": 376, "deleted_id": None},
        {"attribute_id": 1912, "attribute_name": "Pk", "attribute_type": "Number", "sort_order": 2, "is_title": False, "type_id": 376, "deleted_id": None},
        {"attribute_id": 1999, "attribute_name": "Gone", "attribute_type": "String", "sort_order": 0, "is_title": False, "type_id": 376, "deleted_id": 700},
    ]
    if avec_nouveaux:
        aid = 2117
        for i, t in enumerate(TYPES):
            types.append({"type_id": 391 + i, "type_name": t["Name"], "static_name": t["StaticName"],
                          "deleted_id": None, "entities": 0})
            for k, (nom, typ, titre) in enumerate(t["Fields"]):
                attrs.append({"attribute_id": aid, "attribute_name": nom, "attribute_type": typ, "sort_order": k,
                              "is_title": titre, "type_id": 391 + i, "deleted_id": None})
                aid += 1
    return {"columns": _colonnes_fictives(lecteur), "types": types, "attributes": attrs,
            "translations": [{"type_id": 374, "attribute_name": "Text", "translated_values": 3, "dimensions": 2}],
            "relations": [{"owner_type_id": 374, "attribute_name": "ParentTopic", "target_type_name": "Fallacy",
                           "target_type_id": 376, "entities": 12}],
            "valueshape": [{"owner_type_id": 374, "attribute_name": "ParentTopic", "n_values": 12},
                           {"owner_type_id": 376, "attribute_name": "Family", "n_values": 0}],
            "dimensions": [{"dimension_id": 1, "zone_id": 3, "name": "French", "external_key": "fr-fr",
                            "culture_code": "fr-fr", "active": True}]}


def _champ(jeu, type_id, nom):
    return next(a for a in jeu["attributes"] if a["type_id"] == type_id and a["attribute_name"] == nom)


def _type(jeu, statique):
    return next(t for t in jeu["types"] if t["static_name"] == statique)


# (name, mutation of the after-sets, the label the comparator must raise -- None for
# a change of content, which must stay green).
MUTANTS_COMPARATEUR = (
    ("un ancien type change le type d un champ",
     lambda j: _champ(j, 376, "Pk").__setitem__("attribute_type", "String"), "CHAMPS MODIFIES"),
    ("un ancien type change l ordre d un champ",
     lambda j: _champ(j, 376, "Pk").__setitem__("sort_order", 3), "CHAMPS MODIFIES"),
    ("un ancien type deplace son titre",
     lambda j: _champ(j, 376, "Title").__setitem__("is_title", False), "CHAMPS MODIFIES"),
    ("un ancien type gagne un champ",
     lambda j: j["attributes"].append({"attribute_id": 2200, "attribute_name": "Sneaky", "attribute_type": "String",
                                       "sort_order": 3, "is_title": False, "type_id": 376, "deleted_id": None}),
     "CHAMPS MODIFIES"),
    ("un champ du plan manque",
     lambda j: j.__setitem__("attributes", [a for a in j["attributes"]
                                            if not (a["type_id"] == 391 and a["attribute_name"] == "Reason")]),
     "CHAMPS DU PLAN"),
    ("un champ du plan change de type",
     lambda j: _champ(j, 392, "Value").__setitem__("attribute_type", "String"), "CHAMPS DU PLAN"),
    ("le titre du plan se deplace",
     lambda j: (_champ(j, 392, "Voter").__setitem__("is_title", False), _champ(j, 392, "Proposal").__setitem__("is_title", True)),
     "CHAMPS DU PLAN"),
    ("un troisieme type apparait",
     lambda j: j["types"].append({"type_id": 393, "type_name": "Intruder", "static_name": "Intruder",
                                  "deleted_id": None, "entities": 0}), "NOUVEAUX TYPES"),
    ("un ancien type disparait",
     lambda j: j.__setitem__("types", [t for t in j["types"] if t["type_id"] != 374]), "TYPE DISPARU"),
    ("un ancien type est renomme",
     lambda j: _type(j, GUIDS["Fallacy"]).__setitem__("type_name", "Fallacy Renamed"), "TYPE RENOMME"),
    ("un type nouveau porte une entite",
     lambda j: _type(j, "Vote").__setitem__("entities", 1), "ENTITES NOUVELLES"),
    ("un type nouveau change de nom affiche",
     lambda j: _type(j, "ChangeProposal").__setitem__("type_name", "ChangeProposalX"), "NOM DU PLAN"),
    ("une ligne hors des types change",
     lambda j: j["dimensions"][0].__setitem__("name", "Francais"), "HORS TYPES"),
    ("un type supprime de plus est ecarte (l en-tete est normalise, son compte non)",
     lambda j: j["types"].append({"type_id": 381, "type_name": "Deleted Too", "static_name": GUIDS["Old Type"],
                                  "deleted_id": 701, "entities": 0}), "HORS TYPES"),
    ("le nombre d entites d un ancien type change",
     lambda j: _type(j, GUIDS["Fallacy"]).__setitem__("entities", 176), None),
    ("une marque de traduction apparait sur un ancien champ",
     lambda j: j["translations"].append({"type_id": 376, "attribute_name": "Title", "translated_values": 2,
                                         "dimensions": 1}), None),
)


def _inventaire_fictif():
    return {"compteurs": {"entities": 11550, "n_values": 16257, "n_dimensions": 6987, "n_relationships": 2403,
                          "n_history": 12260, "n_transactions": 866, "n_types": 371, "n_attributes": 1893},
            "graines": {"type_seed": 390, "attribute_seed": 2116, "transaction_seed": 894, "db_name": "Fixture"},
            "application": [{"AppId": 60, "Name": "x", "ZoneId": 3}], "presence": [], "types_vivants": 13,
            "declarations": list(TYPES_DECLARES), "declencheurs": [],
            "colonnes": set(COLONNES_LOTS), "relations": {"n_relationship_rows": 2403, "n_entity_values": 0}}


def _ids():
    return ({"TransactionId": 895, "Type1Id": 391, "Type2Id": 392, "Attributes": 14, "DistinctAttributeIds": 14},
            {"Type1Id": 391, "Type2Id": 392, "Attributes": 14, "TransactionDeleted": 1})


def selftest():
    b = Bilan()
    lecteur = charger_lecteur()

    # ---- the plan
    lignes = lignes_plan(PREFIXE + "selftest")
    b.check("plan : 17 lignes = 1 transaction + 2 types + 14 champs", len(lignes) == 17 and N_CHAMPS == 14)
    b.check("plan : chaque type a exactement un titre",
            all(sum(1 for _n, _t, ti in t["Fields"] if ti) == 1 for t in TYPES))
    b.check("plan : les titres sont ProposedValue et Voter",
            [next(n for n, _t, ti in t["Fields"] if ti) for t in TYPES] == ["ProposedValue", "Voter"])
    b.check("plan : noms de champs uniques par type",
            all(len({n for n, _t, _x in t["Fields"]}) == len(t["Fields"]) for t in TYPES))
    b.check("plan : chaque type de champ est declare par la base",
            not {ty for t in TYPES for _n, ty, _x in t["Fields"]} - set(TYPES_DECLARES))
    b.check("plan : Value est un nombre, Proposal une relation, PrUrl un lien, CreatedAt une date",
            [(n, ty) for n, ty, _x in VOTE["Fields"]] == [("Proposal", "Entity"), ("Voter", "String"),
                                                          ("Value", "Number"), ("CreatedAt", "DateTime")]
            and [(n, ty) for n, ty, _x in PROPOSITION["Fields"] if ty != "String"] == [("PrUrl", "Hyperlink"),
                                                                                        ("CreatedAt", "DateTime")])
    b.check("plan : application 60, portee Default, pas globale, rien d herite ni de JSON",
            all(l["AppId"] == APP_ID and l["Scope"] == "Default" and l["IsGlobal"] is False
                and l["InheritContentTypeId"] is None and l["Json"] is None and l["SysSettings"] is None
                for l in lignes if l["table"] == "TsDynDataContentType"))
    b.check("plan : les ordres vont de 0 a n-1 par type",
            all([l["SortOrder"] for l in lignes if l["table"] == "TsDynDataAttribute"
                 and l["ContentTypeId"] == "<type %s>" % t["StaticName"]] == list(range(len(t["Fields"])))
                for t in TYPES))

    # ---- the pose lot
    sql, params = lot_pose(PREFIXE + "selftest", "2026-12-14T00:00:00")
    b.check("pose : 1 INSERT transaction, 2 INSERT types, 14 INSERT champs",
            (sql.count("INSERT INTO TsDynDataTransaction"), sql.count("INSERT INTO TsDynDataContentType"),
             sql.count("INSERT INTO TsDynDataAttribute")) == (1, 2, N_CHAMPS))
    b.check("pose : aucune ecriture hors INSERT",
            not re.search(r"\b(UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|REVOKE|DENY)\b", sql, re.I))
    b.check("pose : 6 gardes THROW", sql.count("THROW ") == 6)
    b.check("pose : refuse si un type du plan existe deja",
            "THROW 50014" in sql and "StaticName IN (@s1, @s2) OR Name IN (@n1, @n2)" in sql)
    b.check("pose : le compte de champs ecrits est garde", "IF @na <> %d THROW 50015" % N_CHAMPS in sql)
    b.check("pose : les noms du plan sont des parametres, jamais des litteraux",
            all(str(v) not in sql for v in params.values()))
    b.passe("pose : le lot passe la garde des etapes", verifie_etapes, [{"label": "pose", "sql": sql, "params": params}], False)
    b.rouge("pose : refuse comme plan de lecture", verifie_etapes, [{"label": "pose", "sql": sql, "params": params}], True)
    b.rouge("pose : une marque etrangere est refusee", garde_marque, "etranger-pose", motif="marque")
    b.passe("pose : une marque de l outil passe", garde_marque, PREFIXE + "selftest")

    # ---- the rollback lot
    sql_r, params_r = lot_retour_arriere()
    b.check("retour : supprime 14 champs, 2 types, 1 transaction conditionnelle",
            "IF @@ROWCOUNT <> @na THROW 50006" in sql_r and "IF @@ROWCOUNT <> 2 THROW 50007" in sql_r
            and "DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx1" in sql_r and sql_r.count("DELETE FROM ") == 3)
    b.check("retour : refuse sur historique et sur un nombre de champs inattendu",
            all(s in sql_r for s in ("THROW 50004, 'historique present", "THROW 50005, 'nombre de champs inattendu")))
    b.check("retour : les gardes d usage sont atomiques -- un champ est marque seulement s il n a ni valeur "
            "ni relation, un type seulement s il n a pas d entite, et le compte marque est exige",
            sql_r.count("UPDATE TsDynDataAttribute SET TransDeletedId = @tx1") == 1
            and "AND NOT EXISTS (SELECT 1 FROM TsDynDataValue v WHERE v.AttributeId = TsDynDataAttribute.AttributeId) " in sql_r
            and "AND NOT EXISTS (SELECT 1 FROM TsDynDataRelationship r " in sql_r
            and sql_r.count("UPDATE TsDynDataContentType SET TransDeletedId = @tx1") == 1
            and "AND NOT EXISTS (SELECT 1 FROM TsDynDataEntity e " in sql_r
            and "IF @@ROWCOUNT <> @na THROW 50002" in sql_r and "IF @@ROWCOUNT <> 2 THROW 50001" in sql_r
            and sql_r.index("UPDATE TsDynDataAttribute SET TransDeletedId") < sql_r.index("DELETE FROM TsDynDataAttribute")
            and sql_r.index("UPDATE TsDynDataContentType SET TransDeletedId") < sql_r.index("DELETE FROM TsDynDataContentType"))
    b.check("retour : refuse une pose incomplete ou ambigue",
            all(s in sql_r for s in ("aucun des deux types n est present", "un seul des deux types est present",
                                     "le meme type", "pas de la meme transaction", "rien devine")))
    queue = sql_r[sql_r.index("IF NOT EXISTS (SELECT 1 FROM TsDynDataContentType WHERE TransCreatedId = @tx1"):]
    b.check("retour : la transaction n est supprimee que si plus rien ne la refere (types, champs, historique)",
            queue.count("IF NOT EXISTS (SELECT 1 FROM ") == 1 and queue.count("AND NOT EXISTS (SELECT 1 FROM ") == 2
            and "TsDynDataHistory WHERE TransactionId = @tx1" in queue
            and "BEGIN DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx1" in queue and queue.rstrip().count("END") >= 1
            and "SELECT @ct1 AS Type1Id" in queue)
    b.check("retour : aucune insertion, exactement les deux marquages, aucune instruction incisee",
            not re.search(r"\b(INSERT|MERGE|DROP|ALTER|CREATE|TRUNCATE)\b", sql_r, re.I)
            and sql_r.count("UPDATE TsDynData") == 2)
    b.passe("retour : le lot passe la garde des etapes", verifie_etapes, [{"label": "retour", "sql": sql_r, "params": params_r}], False)
    b.rouge("retour : refuse comme plan de lecture", verifie_etapes, [{"label": "retour", "sql": sql_r, "params": params_r}], True)
    b.check("retour : refuse une pose dont la transaction ne porte pas la marque de l outil, avant toute ecriture",
            sql_r.count(GARDE_PROVENANCE) == 1 and params_r.get("@pre") == PREFIXE
            and sql_r.index(GARDE_PROVENANCE) < sql_r.index("UPDATE TsDynDataAttribute SET TransDeletedId")
            and sql_r.index(GARDE_PROVENANCE) < sql_r.index("DELETE FROM TsDynDataAttribute"))
    b.check("retour : la commande conseillee apres un ecart de pose porte le feu vert et --appliquer",
            COMMANDE_RETOUR.count("--feu-vert <source>") == 1 and COMMANDE_RETOUR.endswith("--appliquer"))

    # ---- the statement guards
    for nom, lot in (("un SELECT seul", "SELECT 1 AS n"), ("un SELECT a parametres", SQL_PRESENCE),
                     ("un mot d ecriture dans une chaine litterale", "SELECT 'DELETE me' AS s"),
                     ("les six requetes du lecteur", " ; ".join(
                         s for _n, s in lecteur.emit(None, lecteur.columns_by_table(_colonnes_fictives(lecteur)), "tsql")))):
        b.passe("lecture : %s passe" % nom, verifie_select_seuls, lot)
    for nom, lot in (("un UPDATE apres un SELECT", "SELECT 1 AS n; UPDATE t SET a = 1"), ("un DELETE", "DELETE FROM t"),
                     ("un EXEC", "SELECT 1 AS n; EXEC sp_who"), ("un PRINT", "PRINT 'a'"),
                     ("un DELETE apres une CTE", "WITH a AS (SELECT 1 AS n) DELETE FROM t"),
                     ("un SELECT INTO", "SELECT 1 AS n INTO t2"), ("un lot vide", "  ;  "),
                     ("une procedure etendue", "SELECT 1 AS n; EXEC xp_cmdshell 'dir'")):
        b.rouge("lecture : %s est refuse" % nom, verifie_select_seuls, lot)
    b.rouge("lecture : une etape DECLARE est refusee dans un plan de lecture", verifie_etapes,
            [{"label": "x", "sql": "DECLARE @a int", "params": {}}], True)
    b.rouge("etapes : une etape qui n ecrit ni ne lit est refusee", verifie_etapes,
            [{"label": "x", "sql": "PRINT 'a'", "params": {}}], False)
    b.rouge("etapes : une valeur de parametre ecrite dans le texte est refusee", verifie_etapes,
            [{"label": "x", "sql": "SELECT 1 AS n WHERE 'x' = 'ChangeProposal'", "params": {"@s1": "ChangeProposal"}}], False)
    # ---- the interpolation guard has no length threshold (P23-99): a value of one, two
    # or three characters is seen like a long one, and each has its healthy twin.
    for k in (1, 2, 3):
        v = "z" * k
        b.passe("interpolation : une valeur de %d caractere(s) absente du texte passe" % k, verifie_etapes,
                [{"label": "x", "sql": "SELECT @a AS n", "params": {"@a": v}}], False)
        b.rouge("interpolation : une valeur de %d caractere(s) ecrite dans le texte est refusee" % k, verifie_etapes,
                [{"label": "x", "sql": "SELECT @a AS n, '%s' AS lettre" % v, "params": {"@a": v}}], False,
                motif="est ecrite dans le texte")
    b.rouge("etapes : un parametre sans valeur est refuse", verifie_etapes,
            [{"label": "x", "sql": "SELECT @a AS n", "params": {"@a": ""}}], False, motif="est vide")
    b.check("inventaire : chaque etape passe la garde des etapes, parametres compris",
            all(_passe(verifie_etapes, [e], True) for e in etapes_inventaire()))
    b.rouge("transaction : un plan de lecture ne se commite pas", executer, "Server=none", "commit",
            [{"label": "x", "sql": "SELECT 1 AS n", "params": {}}], True, motif="ne se commite pas")
    b.rouge("transaction : un mode inconnu est refuse", executer, "Server=none", "autre",
            [{"label": "x", "sql": "SELECT 1 AS n", "params": {}}], motif="mode de transaction inattendu")
    # ---- reserved words and the compile pre-flight. 2026-12-14: `AS Transaction` broke the
    # rollback lot on its first rehearsal. The self-test plays no T-SQL; the server's
    # parser does, in `compiler_lots`, before the first INSERT.
    for nom, texte in (("pose", sql), ("retour", sql_r)):
        alias = {a.upper() for a in re.findall(r"\bAS\s+(\w+)", texte)}
        b.check("lots : %s -- aucun alias dans la liste reservee que porte le lecteur (plancher hors ligne ; "
                "la grammaire, c est le serveur)" % nom,
                len(alias) > 0 and not (alias & set(lecteur.REFUSED_KEYWORDS))
                and "TRANSACTION" in set(lecteur.REFUSED_KEYWORDS))
    b.check("lots : le compte de la transaction supprimee porte un alias qui n est pas un mot reserve",
            "@ntx AS TransactionDeleted" in sql_r and "AS Transaction;" not in sql_r)
    etapes_c = etapes_compilage([("pose", sql, params), ("retour", sql_r, params_r)])
    b.check("compilation : six etapes -- NOEXEC ON, le lot, NOEXEC OFF, deux fois ; rien a collecter",
            [e["sql"] for e in etapes_c] == ["SET NOEXEC ON", sql, "SET NOEXEC OFF", "SET NOEXEC ON", sql_r,
                                             "SET NOEXEC OFF"] and all(e["collect"] == "none" for e in etapes_c))
    b.passe("compilation : les six etapes passent la garde", verifie_etapes, etapes_c, False)
    b.rouge("etapes : un SET autre que NOEXEC est refuse", verifie_etapes,
            [{"label": "x", "sql": "SET NOCOUNT ON", "params": {}}], False)
    b.rouge("etapes : un SET NOEXEC qui en fait plus est refuse", verifie_etapes,
            [{"label": "x", "sql": "SET NOEXEC ON; DELETE FROM t", "params": {}}], False)
    b.rouge("lecture : SET NOEXEC est refuse dans un plan de lecture", verifie_etapes,
            [{"label": "x", "sql": "SET NOEXEC ON", "params": {}}], True)
    b.check("harnais : le script PowerShell est ASCII (joue par -File, jamais sur la ligne de commande)",
            PS_HARNAIS.isascii())

    # ---- the green light
    b.rouge("feu vert : vide refuse", garde_feu_vert, "")
    b.rouge("feu vert : trop court refuse", garde_feu_vert, "oui")
    b.rouge("feu vert : une phrase sans source est refusee", garde_feu_vert,
            "ai-01 a dit oui sur le dashboard hier soir")
    b.rouge("feu vert : un numero d issue n est pas un feu vert", garde_feu_vert, "#2580")
    b.passe("feu vert : un commentaire GitHub passe", garde_feu_vert, "#issuecomment-7682582650")
    b.passe("feu vert : un identifiant de message du dashboard passe", garde_feu_vert,
            "messageId:po2023-argumentum-done-20261214T0001Z")
    # ---- the green light of the applied rollback (P23-99): the guard of the pose, before
    # the commit. The witness that the guard does not refuse too much (a named green light
    # reaches the base) is played through the command line, in the suite of this tool.
    def _code_retour(*args):
        try:
            retour_arriere_mode(*args)
        except SystemExit as exc:
            return str(exc.code)
        return None

    for nom, feu in (("vide", ""), ("un numero d issue", "#2580")):
        code = _code_retour("Server=none", None, None, None, True, False, feu)
        b.check("retour applique : sans feu vert nomme (%s), refuse avant de chercher une base" % nom,
                code is not None and "feu vert" in code and "EXECUTION" not in code and "TRANSACTION" not in code)

    # ---- the inventory and its guard
    fictif = _inventaire_fictif()
    res = [{"rows": [fictif["compteurs"]]}, {"rows": [fictif["graines"]]}, {"rows": fictif["application"]},
           {"rows": []}, {"rows": [{"n_live": 13}]}, {"rows": [{"Type": t} for t in TYPES_DECLARES]}, {"rows": []},
           {"rows": [{"table_name": t, "column_name": c} for t, c in sorted(COLONNES_LOTS)]},
           {"rows": [fictif["relations"]]}]
    inv = lire_inventaire(res)
    b.check("inventaire : compteurs, graines, presence, types vivants, colonnes et relations sont lus",
            inv["types_vivants"] == 13 and inv["presence"] == [] and inv["graines"]["type_seed"] == 390
            and inv["compteurs"]["n_attributes"] == 1893 and inv["declarations"] == sorted(TYPES_DECLARES)
            and inv["colonnes"] == set(COLONNES_LOTS) and inv["relations"]["n_entity_values"] == 0)
    b.check("inventaire : les colonnes nommees par les lots sont celles d un schema reel (27 couples, 7 tables ; "
            "l inventaire lit 8 tables avec le catalogue des types)",
            len(COLONNES_LOTS) == 27 and len({t for t, _c in COLONNES_LOTS}) == 7
            and ("TsDynDataRelationship", "AttributeId") in COLONNES_LOTS
            and len(set(TABLES_INVENTAIRE)) == 8 and TABLES_INVENTAIRE[0] == "TsDynDataAttribute"
            and TABLES_INVENTAIRE[1] == "TsDynDataAttributeType")
    b.passe("garde : un inventaire sain laisse passer", garde_avant_pose, inv)
    for nom, cle, valeur, motif in (
            ("garde : un type du plan deja present refuse", "presence",
             [{"StaticName": "Vote", "ContentTypeId": 390}], "existe deja"),
            ("garde : un declencheur sur les tables ecrites refuse", "declencheurs",
             [{"name": "t", "parent_class_desc": "OBJECT", "tbl": "TsDynDataAttribute", "is_disabled": False}], "declencheur"),
            ("garde : un type de champ non declare refuse", "declarations",
             [t for t in TYPES_DECLARES if t != "Hyperlink"], "non declare"),
            ("garde : l application absente refuse", "application", [], "absente"),
            ("garde : une colonne nommee par les lots absente refuse", "colonnes",
             set(COLONNES_LOTS) - {("TsDynDataRelationship", "AttributeId")}, "colonne(s) absente(s)")):
        i2 = copy.deepcopy(inv)
        i2[cle] = valeur
        b.rouge(nom, garde_avant_pose, i2, motif=motif)
    b.check("inventaire : chaque lecture est un SELECT seul passe par la garde",
            all(_passe(verifie_select_seuls, e["sql"]) for e in etapes_inventaire()))
    b.check("inventaire : la requete des declencheurs lit la colonne reelle de sys.triggers (parent_id)",
            "t.parent_id" in SQL_DECLENCHEURS and "parent_object_id" not in SQL_DECLENCHEURS)

    # ---- the counters of a committed pose
    base_c = fictif["compteurs"]
    pose_ok = dict(base_c, n_types=373, n_attributes=1907, n_transactions=867)
    b.check("compteurs : une pose qui deplace les types (+2), les champs (+14) et les transactions (+1), rien d autre, "
            "n est pas un ecart", ecarts_compteurs(base_c, pose_ok, DELTA_COMPTEURS) == [])
    for cle in sorted(base_c):
        derive = dict(pose_ok)
        derive[cle] += 1
        b.check("compteurs : un deplacement de plus sur %s est un ecart nomme" % cle,
                any(l.startswith(cle + " : ") for l in ecarts_compteurs(base_c, derive, DELTA_COMPTEURS)))
    b.check("compteurs : un champ de moins est un ecart",
            any(l.startswith("n_attributes : ") for l in ecarts_compteurs(base_c, dict(pose_ok, n_attributes=1906),
                                                                          DELTA_COMPTEURS)))

    # ---- the comparator, on documents the reader itself builds
    avant = lecteur.build_report(jeux_fictifs(lecteur, False))[0]
    apres = lecteur.build_report(jeux_fictifs(lecteur, True))[0]
    c = comparer_documents(avant, apres)
    b.check("comparateur : sain est vert, 4 types avant, 6 apres, 2 nouveaux",
            c["ok"] and (c["types_avant"], c["types_apres"]) == (4, 6) and len(c["nouveaux"]) == 2)
    b.check("comparateur : les deux nouveaux types portent 10 et 4 champs",
            sorted(k for _i, _n, k in c["nouveaux"]) == [4, 10] and c["notes"] == [])
    b.check("comparateur : le document d avant porte bien 4 types vivants (un supprime ecarte)",
            "supprime(s) ecarte(s)" in avant and avant.count("\n-- ") == 4)
    for nom, mutation, etiquette in MUTANTS_COMPARATEUR:
        jeu = jeux_fictifs(lecteur, True)
        mutation(jeu)
        c2 = comparer_documents(avant, lecteur.build_report(jeu)[0])
        if etiquette is None:
            b.check("comparateur : %s reste vert (contenu, note)" % nom, c2["ok"])
        else:
            # The label must OPEN a line of `problemes`. A substring was too loose
            # (2026-12-14, mutant battery): a document carrying the reader's PROBLEME
            # block also raises HORS TYPES, whose line quotes the block -- so "PROBLEME"
            # was found there, and the guard that names it could be removed unseen.
            b.check("comparateur : %s est rouge" % nom, not c2["ok"] and any(p.startswith(etiquette) for p in c2["problemes"]))
    # The reader's own problem block: a document that carries one is neither a
    # "before" nor an "after", whatever its types say.
    bloc_probleme = ("\nPROBLEME (jointure a zero, ce n'est pas une absence) :\n   un type sans ligne d attribut\n"
                     "RESULTAT: 1")
    for nom, doc_a, doc_b in (("apres", avant, apres.replace("\nRESULTAT: 0", bloc_probleme)),
                              ("avant", avant.replace("\nRESULTAT: 0", bloc_probleme), apres)):
        cp = comparer_documents(doc_a, doc_b)
        b.check("comparateur : un bloc PROBLEME du lecteur dans le document %s est un ecart nomme" % nom,
                bloc_probleme in (doc_b if nom == "apres" else doc_a)
                and not cp["ok"] and any(p.startswith("PROBLEME") for p in cp["problemes"]))
    jeu = jeux_fictifs(lecteur, True)
    _type(jeu, GUIDS["Fallacy"])["entities"] = 176
    c_note = comparer_documents(avant, lecteur.build_report(jeu)[0])
    b.check("comparateur : un nombre d entites change est note, non exige",
            c_note["ok"] and len(c_note["notes"]) == 1 and "entites de" in c_note["notes"][0])
    b.check("comparateur : sans les deux types, un document n est pas un apres-pose",
            not comparer_documents(avant, avant)["ok"])
    b.check("comparateur : un texte sans en-tete de type ne passe pas", not comparer_documents("x", "y")["ok"])

    # ---- the verdict of the rehearsal
    i_pose, i_retour = _ids()
    faux = jeux_fictifs(lecteur, True)
    _type(faux, "Vote")["entities"] = 1
    sain = comparer_documents(avant, apres)
    rouge = comparer_documents(avant, lecteur.build_report(faux)[0])

    def verdict(cmp_=sain, retour=avant, hors=avant, apres_inv=None, pose=None, retour_ids=None, codes=(0, 0, 0, 0)):
        ok, _rap = verdict_repetition(cmp_, retour, avant, hors, _inventaire_fictif(), apres_inv or _inventaire_fictif(),
                                      pose or i_pose, retour_ids or i_retour, codes)
        return ok

    def avec_compteurs(**kw):
        i = _inventaire_fictif()
        i["compteurs"] = dict(i["compteurs"], **kw)
        return i
    b.check("verdict : la repetition saine est verte", verdict())
    b.check("verdict : une comparaison rouge rend la repetition rouge", verdict(cmp_=rouge) is False)
    b.check("verdict : un document different apres retour arriere rend la repetition rouge", verdict(retour=apres) is False)
    b.check("verdict : un document different hors transaction rend la repetition rouge", verdict(hors=apres) is False)
    b.check("verdict : des compteurs differents rendent la repetition rouge",
            verdict(apres_inv=avec_compteurs(n_types=373)) is False)
    b.check("verdict : un lecteur rouge rend la repetition rouge", verdict(codes=(0, 0, 1, 0)) is False)
    b.check("verdict : 13 champs poses rendent la repetition rouge",
            verdict(pose=dict(i_pose, Attributes=13, DistinctAttributeIds=13)) is False)
    # Each conjunct on its own (2026-12-14, mutant battery: the line above sets both
    # counts to 13, so the first conjunct had no witness of its own).
    b.check("verdict : 13 champs poses mais 14 identites distinctes rendent la repetition rouge",
            verdict(pose=dict(i_pose, Attributes=13)) is False)
    b.check("verdict : deux identites de champ egales rendent la repetition rouge",
            verdict(pose=dict(i_pose, DistinctAttributeIds=13)) is False)
    b.check("verdict : une transaction non supprimee rend la repetition rouge",
            verdict(retour_ids=dict(i_retour, TransactionDeleted=0)) is False)
    apres_graines = _inventaire_fictif()
    apres_graines["graines"] = {"type_seed": 392, "attribute_seed": 2130, "transaction_seed": 895, "db_name": "Fixture"}
    ok, rap = verdict_repetition(sain, avant, avant, avant, _inventaire_fictif(), apres_graines, i_pose, i_retour, (0, 0, 0, 0))
    b.check("verdict : les graines d identite consommees sont dites (2, 14, 1) et le verdict reste vert",
            ok and rap["graines"]["consommees"] == {"type_seed": 2, "attribute_seed": 14, "transaction_seed": 1})

    print("SELFTEST: %d/%d" % (b.ok, b.total))
    return 0 if b.ok == b.total else 1


# ------------------------------------------------------------------ entry
def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(
        description="Types 2sxc proposition et vote de l application 60 (#2580) : essai a blanc, pose, retour arriere.")
    ap.add_argument("mode", nargs="?", default="selftest",
                    choices=["selftest", "plan", "inventaire", "repetition", "comparer", "retour-arriere", "pose"])
    ap.add_argument("--config", type=pathlib.Path, help="web.config de la base visee")
    ap.add_argument("--dir", type=pathlib.Path, help="dossier de sortie (documents, rowsets, rapport)")
    ap.add_argument("--avant", type=pathlib.Path, help="comparer / retour-arriere : le document d avant")
    ap.add_argument("--apres", type=pathlib.Path, help="comparer : le document d apres")
    ap.add_argument("--marque", default=None, help="valeur de TsDynDataTransaction.User (defaut : p2580-<mode>-<UTC>) ; doit commencer par p2580-")
    ap.add_argument("--feu-vert", default="", help="la source du feu vert nomme (commentaire GitHub, message du dashboard) : pose, retour-arriere --appliquer")
    ap.add_argument("--appliquer", action="store_true", help="pose / retour-arriere : executer, avec --feu-vert")
    ap.add_argument("--selftest", action="store_true", help="l auto-test hors ligne (le mode par defaut)")
    ap.add_argument("--json", action="store_true", help="sortie JSON")
    args = ap.parse_args(argv)
    mode = "selftest" if args.selftest else args.mode

    if mode == "selftest":
        return selftest()
    if mode == "plan":
        return plan_mode(args.json)
    lecteur = charger_lecteur()
    if mode == "comparer":
        if not args.avant or not args.apres:
            raise SystemExit("comparer exige --avant et --apres")
        return comparer_mode(lecteur, args.avant, args.apres, args.json)
    if not args.config:
        raise SystemExit("%s exige --config <web.config>" % mode)
    if mode in ("inventaire", "repetition", "pose") and not args.dir:
        raise SystemExit("%s exige --dir" % mode)
    cs = lire_connection_string(args.config)
    marque = args.marque or (PREFIXE + mode + "-" + horloge())
    garde_marque(marque)
    if mode == "inventaire":
        return inventaire_mode(cs, lecteur, args.dir, args.json)
    if mode == "repetition":
        return repetition_mode(cs, lecteur, args.dir, marque, args.json)
    if mode == "retour-arriere":
        return retour_arriere_mode(cs, lecteur, args.dir, args.avant, args.appliquer, args.json, args.feu_vert)
    return pose_mode(cs, lecteur, args.dir, args.marque, args.feu_vert, args.appliquer, args.json)


if __name__ == "__main__":
    sys.exit(main())
