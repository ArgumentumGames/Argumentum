#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web2 / W2-71 (#2471) -- anatomie d'une entite 2sxc SERVIE, en lecture seule.

Releve, sur la base servie, tout ce qui fait exister une entite `News` : ses lignes dans
chaque table du magasin EAV, les champs remplis et leurs langues, son etat publie, le
journal, ses relations, et ses liens de rendu (reglages 2sxc du module, onglet, onglets
localises, groupe de contenu, vue). C'est la mesure demandee a P23-97 pour reproduire la
forme quand il dessinera la creation de l'entite de l'article 8.

Lecture seule PAR CONSTRUCTION, et pour les lots que CE script construit :
  - tout SQL passe par `select_seul`, qui refuse, avant d'atteindre la base, tout lot qui
    n'est pas un SELECT seul ou qui porte un mot d'ecriture, un commentaire, un appel a un
    serveur lie, la lecture d'une sequence, un `GO` (auto-test : la liste des lots, puis
    `run_query` et `releve` sur des faux -- aucune base, aucun reseau) ;
  - le lecteur ouvre UNE transaction READ UNCOMMITTED et l'annule dans un bloc `finally` :
    rien n'y est jamais commite (auto-test : le script du lecteur joue tel quel sur une
    connexion factice, l'annulation est VUE, pas lue) ;
  - un seul SELECT par lot, un lot par processus ;
  - la sortie va hors depot et hors arbre servi (`--out`), jamais ailleurs.

Ce qui n'est JAMAIS recopie : la chaine de connexion (lue, passee par variable
d'environnement, jamais imprimee ni ecrite) ; une valeur de contenu plus longue que
`--verbatim-max` (rendue par longueur, empreinte et prefixe court) ; les colonnes `User`
du journal et `Owner` de l'entite (rendues par leur FORME, ou par empreinte si la forme
n'est pas structuree).

usage:
  2471-w271-news-anatomy.py selftest        (ou --selftest)
  2471-w271-news-anatomy.py releve --config <web.config servi> --out <repertoire> [--guid <GUID>] [--verbatim-max N]

Sans mode : l'auto-test, jamais le releve -- le contact avec la base demande son nom.

`--out` recoit le releve en JSON (deja reduit) ; le rapport Markdown va sur la sortie
standard. Le web.config servi se donne en argument ; aucun chemin propre a un siege
n'est code en dur.

CE QUE CET OUTIL NE PROUVE PAS : la semantique 2sxc des lignes lues (un nom de colonne
n'est pas un comportement) ; ce que la page sert -- un releve HTTP le mesure a part ;
l'effet d'une creation.
"""
import argparse
import collections
import copy
import datetime
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")

GUID_DEFAUT = "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF"  # article 6, app 52, type News
REG_REL = "docs/dnn-localization/eav-content.csv"
NOMS_DNN = ("ModuleSettings", "TabModules", "Modules", "ModuleDefinitions",
            "Tabs", "TabUrls", "TabSettings", "Languages")
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
DIM_VERS_LANG = {"en-US": "en", "ru-RU": "ru", "pt-BR": "pt", "es-ES": "es",
                 "ar-SA": "ar", "fa-IR": "fa", "zh-CN": "zh"}
MOTS_ECRITURE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|INTO|"
    r"GRANT|REVOKE|DENY|BACKUP|RESTORE|REINDEX)\b|\b(XP|SP)_", re.I)
# Ce qu'un SELECT seul peut quand meme cacher ou faire : un commentaire (une apostrophe dedans
# desoriente la lecture des litteraux : c'est la qu'un mot d'ecriture se cache), un appel a un
# serveur lie (il execute ce qu'on lui passe), la lecture d'une sequence (elle l'avance), un
# `GO` seul sur sa ligne (un lecteur qui le reconnait y voit deux lots). Cherches hors litteraux,
# comme les mots d'ecriture.
INTERDITS = (
    ("un commentaire", re.compile(r"--|/\*|\*/")),
    ("un appel a un serveur lie", re.compile(r"\bOPEN(?:QUERY|ROWSET|DATASOURCE|EXECUTE)\b", re.I)),
    ("la lecture d'une sequence", re.compile(r"\bNEXT\s+VALUE\s+FOR\b", re.I)),
    ("un separateur de lot", re.compile(r"(?im)^\s*GO\s*$")),
)
_RE_GUID = re.compile(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}")
_RE_MARQUE = re.compile(r"^[a-z0-9:;=,\-_./ \[\]]+$")
_RE_DATE = re.compile(r"^(\d{2})/(\d{2})/(\d{4}) (\d{2}:\d{2}:\d{2})$")

# Un lecteur, UNE transaction READ UNCOMMITTED, TOUJOURS annulee ; NULL et chaine vide
# restent distincts (null / "").
PS_LECTEUR = r"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Data
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture
$sql = [System.IO.File]::ReadAllText($env:W271_SQL_FILE)
$enc = New-Object System.Text.UTF8Encoding($false)
$writer = New-Object System.IO.StreamWriter($env:W271_JSONL, $false, $enc)
$conn = New-Object System.Data.SqlClient.SqlConnection($env:W271_CS)
$tx = $null
try {
    $conn.Open()
    $tx = $conn.BeginTransaction([System.Data.IsolationLevel]::ReadUncommitted)
    $cmd = $conn.CreateCommand()
    $cmd.Transaction = $tx
    $cmd.CommandTimeout = 600
    $cmd.CommandText = $sql
    $reader = $cmd.ExecuteReader()
    $names = @()
    for ($i = 0; $i -lt $reader.FieldCount; $i++) { $names += $reader.GetName($i) }
    while ($reader.Read()) {
        $row = [ordered]@{}
        for ($i = 0; $i -lt $names.Count; $i++) {
            if ($reader.IsDBNull($i)) { $row[$names[$i]] = $null }
            else { $row[$names[$i]] = [string]$reader.GetValue($i) }
        }
        $writer.WriteLine(($row | ConvertTo-Json -Compress))
    }
    $reader.Close()
}
finally {
    if ($null -ne $tx) { $tx.Rollback() }
    $conn.Close()
    $writer.Close()
}
"""

# Auto-test du lecteur : PS_LECTEUR est joue TEL QUEL, dans PowerShell, sur une connexion
# factice. `New-Object` y est masque par une fonction du meme nom, qui ne substitue que
# SqlConnection et rend tout le reste au cmdlet veritable. Rien n'est ouvert, rien n'est lu :
# chaque appel a la connexion factice s'inscrit dans un journal, que l'auto-test relit.
PS_CONNEXION_FACTICE = r"""
$script:journal = Microsoft.PowerShell.Utility\New-Object 'System.Collections.Generic.List[string]'
function New-Object {
    param($TypeName, $ArgumentList)
    if ($TypeName -ne 'System.Data.SqlClient.SqlConnection') {
        return Microsoft.PowerShell.Utility\New-Object -TypeName $TypeName -ArgumentList $ArgumentList
    }
    $script:__tx = [pscustomobject]@{}
    $script:__tx | Add-Member -MemberType ScriptMethod -Name Rollback -Value { $script:journal.Add('Rollback') }
    $script:__tx | Add-Member -MemberType ScriptMethod -Name Commit -Value { $script:journal.Add('Commit') }
    $script:__cmd = [pscustomobject]@{ Transaction = $null; CommandTimeout = 0; CommandText = '' }
    $script:__rangees = Microsoft.PowerShell.Utility\New-Object 'System.Collections.Generic.List[object]'
    $script:__rangees.Add(@('x', ''))
    $script:__rangees.Add(@($null, ''))
    $script:__rangee = -1
    $script:__lecteur = [pscustomobject]@{ FieldCount = 2 }
    $script:__lecteur | Add-Member -MemberType ScriptMethod -Name GetName -Value { param($i) return @('c1', 'c2')[$i] }
    $script:__lecteur | Add-Member -MemberType ScriptMethod -Name Read -Value {
        $script:__rangee++
        return ($script:__rangee -lt $script:__rangees.Count)
    }
    $script:__lecteur | Add-Member -MemberType ScriptMethod -Name IsDBNull -Value {
        param($i)
        return ($null -eq $script:__rangees[$script:__rangee][$i])
    }
    $script:__lecteur | Add-Member -MemberType ScriptMethod -Name GetValue -Value {
        param($i)
        return $script:__rangees[$script:__rangee][$i]
    }
    $script:__lecteur | Add-Member -MemberType ScriptMethod -Name Close -Value { $script:journal.Add('lecteur ferme') }
    $script:__cmd | Add-Member -MemberType ScriptMethod -Name ExecuteReader -Value {
        $ligne = 'lot lu : ' + $script:__cmd.CommandText
        $ligne = $ligne + ' ; timeout=' + $script:__cmd.CommandTimeout + ' ; lie=' + ($null -ne $script:__cmd.Transaction)
        $script:journal.Add($ligne)
        if ($env:W271_FAUSSE_LECTURE -eq 'echoue') {
            $secret = [regex]::Match($env:W271_CS, '(?i)(?:password|pwd)\s*=\s*([^;]*)').Groups[1].Value
            throw ('echec factice : mot de passe refuse = ' + $secret)
        }
        return $script:__lecteur
    }
    $conn = [pscustomobject]@{}
    $conn | Add-Member -MemberType ScriptMethod -Name Open -Value { $script:journal.Add('ouverte') }
    $conn | Add-Member -MemberType ScriptMethod -Name BeginTransaction -Value {
        param($isolement)
        $script:journal.Add('transaction ' + $isolement)
        return $script:__tx
    }
    $conn | Add-Member -MemberType ScriptMethod -Name CreateCommand -Value {
        $script:journal.Add('commande creee')
        return $script:__cmd
    }
    $conn | Add-Member -MemberType ScriptMethod -Name Close -Value { $script:journal.Add('fermee') }
    return $conn
}
try {
@@LECTEUR@@
}
finally {
    [System.IO.File]::WriteAllLines($env:W271_JOURNAL, [string[]]$script:journal)
}
"""


# ------------------------------------------------------------------ lecture seule

def select_seul(run_query, sql):
    """N'accepte qu'un lot de lecture : NOCOUNT, puis UN SEUL SELECT (ou WITH).

    C'est par construction que ce script ne peut pas ecrire : le refus est pris AVANT
    que le lot n'atteigne la base. Les mots cles d'ecriture -- et tout ce que refusent les
    motifs d'INTERDITS -- sont cherches HORS litteraux : un mot dans une chaine SQL
    (`N'UPDATE'`) n'est pas un mot d'ecriture. Un commentaire est refuse AVANT cette lecture :
    une apostrophe dans un commentaire ferait avaler au lecteur de litteraux le mot d'ecriture
    qui suit. La lecture des litteraux n'est sure qu'une fois les commentaires ecartes.
    """
    hors = re.sub(r"N?'(?:[^']|'')*'", "''", sql)
    for nom, motif in INTERDITS:
        if motif.search(hors):
            raise SystemExit(f"REFUS: {nom} dans un lot de lecture")
    lots = [s.strip() for s in hors.split(";") if s.strip()]
    if lots and re.sub(r"\s+", " ", lots[0]).upper() == "SET NOCOUNT ON":
        lots = lots[1:]
    if len(lots) != 1 or not re.match(r"(?is)^\(*\s*(SELECT|WITH)\b", lots[0]):
        raise SystemExit("REFUS: le lot n'est pas un SELECT seul")
    if MOTS_ECRITURE.search(lots[0]):
        raise SystemExit("REFUS: mot d'ecriture dans un lot de lecture")
    return run_query(sql)


def masque_secret(texte, connection_string):
    """Retire la valeur du mot de passe de tout texte destine a etre imprime."""
    m = re.search(r"(?i)(?:password|pwd)\s*=\s*([^;]*)", connection_string)
    if m and m.group(1):
        return texte.replace(m.group(1), "***")
    return texte


def run_query(connection_string, sql):
    """Joue UN lot SELECT dans une transaction READ UNCOMMITTED annulee ; rend des dicts."""
    with tempfile.TemporaryDirectory(prefix="w271-") as tmp:
        sql_file = pathlib.Path(tmp) / "q.sql"
        jsonl_file = pathlib.Path(tmp) / "rows.jsonl"
        sql_file.write_text(sql, encoding="utf-8")
        env = os.environ.copy()
        env.update(W271_CS=connection_string, W271_SQL_FILE=str(sql_file),
                   W271_JSONL=str(jsonl_file))
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_LECTEUR],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if proc.returncode != 0:
            texte = masque_secret((proc.stderr or proc.stdout)[:600], connection_string)
            raise SystemExit(f"lecture SQL echouee (rc={proc.returncode}): {texte}")
        rows = []
        if jsonl_file.is_file():
            with jsonl_file.open("r", encoding="utf-8") as h:
                for line in h:
                    line = line.strip()
                    if line:
                        rows.append(json.loads(line))
        return rows


# ------------------------------------------------------------------ reduction

def sha(s, n=16):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:n]


def racte(s, n):
    """Chaine courte : verbatim. Longue : longueur, empreinte, prefixe."""
    if not isinstance(s, str) or len(s) <= n:
        return s
    return {"lg": len(s), "sha256_16": sha(s), "prefixe": s[:80]}


def iso(s):
    """Une date rendue par le lecteur (MM/dd/yyyy HH:mm:ss, culture invariante) -> ISO."""
    if isinstance(s, str):
        m = _RE_DATE.match(s)
        if m and 1 <= int(m.group(1)) <= 12 and 1 <= int(m.group(2)) <= 31:
            return f"{m.group(3)}-{m.group(1)}-{m.group(2)}T{m.group(4)}"
    return s


def forme(v):
    """Forme d'une marque (User du journal, Owner de l'entite) : jamais le texte."""
    if not isinstance(v, str) or v == "":
        return v
    if _RE_MARQUE.match(v):
        return re.sub(r"\d", "#", v) + f" (lg={len(v)})"
    return {"lg": len(v), "sha256_8": sha(v, 8)}


def reduit(x, n):
    if isinstance(x, dict):
        return {k: (forme(v) if k.lower() in ("user", "owner") else reduit(v, n))
                for k, v in x.items()}
    if isinstance(x, list):
        return [reduit(v, n) for v in x]
    if isinstance(x, str):
        return racte(iso(x), n)
    return x


def enveloppe(texte, n=40):
    """Resume le Json 2sxc d'une entite : toutes les cles, les feuilles courtes seules."""
    def res(x, prof):
        if isinstance(x, dict):
            return {k: (forme(v) if k.lower() in ("user", "owner") else res(v, prof + 1))
                    for k, v in x.items()}
        if isinstance(x, list):
            sortie = [res(v, prof + 1) for v in x[:12]]
            return sortie + ([f"... +{len(x) - 12}"] if len(x) > 12 else [])
        if isinstance(x, str):
            return x if len(x) <= n else {"lg": len(x), "sha256_16": sha(x)}
        return x
    try:
        return res(json.loads(texte), 0)
    except (TypeError, ValueError) as e:
        return {"illisible": str(e)[:80]}


# ------------------------------------------------------------------ SQL

def in_ids(ids):
    return "(" + ", ".join(str(int(i)) for i in ids) + ")"


def in_str(vals):
    return "(" + ", ".join("'" + str(v).replace("'", "''") + "'" for v in vals) + ")"


def filtre_guid(guid):
    return f"CONVERT(nvarchar(64), EntityGuid) = '{guid}'"


def sql_census(prefixes, noms):
    likes = " OR ".join(f"t.name LIKE '{p}%'" for p in prefixes)
    liste = ", ".join(f"'{n}'" for n in noms)
    cond = " OR ".join(c for c in (likes, f"t.name IN ({liste})" if liste else "") if c)
    return f"""SET NOCOUNT ON;
SELECT t.name AS tbl, c.column_id AS ord, c.name AS col, ty.name AS typ, c.max_length AS lg,
       CAST(c.is_nullable AS int) AS nullable,
       (SELECT COUNT(*) FROM sys.default_constraints dc
        WHERE dc.parent_object_id = t.object_id AND dc.parent_column_id = c.column_id) AS defaut
FROM sys.tables t
JOIN sys.columns c ON c.object_id = t.object_id
JOIN sys.types ty ON ty.user_type_id = c.user_type_id
WHERE {cond}
ORDER BY t.name, c.column_id;"""


def sql_valeurs(ids):
    return f"""SET NOCOUNT ON;
SELECT v.*, a.StaticName AS champ, a.Type AS champ_type,
       vd.DimensionId AS dim_id, d.ExternalKey AS dim_ext, vd.ReadOnly AS dim_ro
FROM TsDynDataValue v
JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId
LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId
LEFT JOIN TsDynDataDimension d ON d.DimensionId = vd.DimensionId
WHERE v.EntityId IN {in_ids(ids)}
ORDER BY v.ValueId, vd.DimensionId;"""


def sql_liste_dnn():
    """Les tables DNN candidates, par nom terminal : le prefixe (objectQualifier) est une
    propriete de la base, pas une chose a deviner depuis une chaine de connexion."""
    return "SET NOCOUNT ON;\nSELECT DISTINCT name FROM sys.tables WHERE " + " OR ".join(
        f"name LIKE '%{n}'" for n in NOMS_DNN) + " ORDER BY name;"


def resoudre_tables(liste):
    """Rend {nom attendu: table reelle} et les ambiguïtes, sans supposer de prefixe.

    Le nom exact gagne ; sinon une seule table prefixee (`DNN_Tabs`), en excluant les
    autres noms attendus (`Modules` ne se resout pas vers `TabModules`)."""
    res, ambigus = {}, []
    attendus = set(NOMS_DNN)
    for n in NOMS_DNN:
        c = [t for t in liste if t == n] or sorted(
            t for t in liste if t.endswith(n) and t not in attendus)
        if len(c) == 1:
            res[n] = c[0]
        elif c:
            ambigus.append([n, c])
    return res, ambigus


def sous(chemin, racine):
    try:
        pathlib.Path(chemin).resolve().relative_to(pathlib.Path(racine).resolve())
    except (ValueError, OSError):
        return False
    return True


def porte_sortie(out, racine, arbre_servi):
    # chemin reseau : refuse sans etre resolu (un hote absent ne doit pas faire attendre)
    if str(out).startswith("\\\\"):
        return False, "chemin reseau"
    motifs = []
    if sous(out, arbre_servi):
        motifs.append("dans l'arbre servi")
    if sous(out, racine):
        motifs.append("dans le depot")
    return (not motifs), ", ".join(motifs) if motifs else "hors depot et hors arbre servi"


def colonne(T, table, candidats):
    """Premiere colonne de `table` qui existe parmi `candidats`, sinon None."""
    for c in candidats:
        if c in T.get(table, {}):
            return c
    return None


def arbore(racine, limite):
    """Noms et tailles seulement, profondeur 3 au plus, `limite` entrees au plus."""
    sortie = []
    racine = pathlib.Path(racine)
    if not racine.is_dir():
        return None
    for dirpath, dirnames, filenames in os.walk(racine):
        d = pathlib.Path(dirpath)
        prof = len(d.relative_to(racine).parts)
        dirnames[:] = sorted(x for x in dirnames if x.lower() not in ("app_data", "bin", "node_modules"))
        if prof >= 3:
            dirnames[:] = []
        for f in sorted(filenames):
            rel = d / f
            if len(rel.relative_to(racine).parts) > 3:
                continue
            try:
                sortie.append((str(rel.relative_to(racine)).replace("\\", "/"), (d / f).stat().st_size))
            except OSError:
                sortie.append((str(rel.relative_to(racine)).replace("\\", "/"), None))
            if len(sortie) >= limite:
                sortie.append(("... (tronque)", None))
                return sortie
    return sortie


def charger_export(racine):
    spec = importlib.util.spec_from_file_location(
        "exp", pathlib.Path(racine) / "tools" / "458-eav-content-export.py")
    EXP = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(EXP)
    return EXP


def norm_guid(s):
    return re.sub(r"[^0-9A-F]", "", str(s).upper())


# ------------------------------------------------------------------ releve

def releve(cs, guid, n_verbatim, racine, limite_arbre):
    def q(sql):
        return select_seul(lambda s: run_query(cs, s), sql)

    def section(nom, fn):
        try:
            return fn()
        except SystemExit as e:
            return {"ERREUR": str(e)[:200]}

    R = collections.OrderedDict(guid=guid)
    R["horloge"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    liste_dnn = [r["name"] for r in q(sql_liste_dnn())]
    DNN, dnn_ambigus = resoudre_tables(liste_dnn)
    R["tables_dnn"] = {"lues": DNN, "ambigues": dnn_ambigus,
                       "candidates_vues": len(liste_dnn)}
    dnn = list(DNN.values())

    T = collections.defaultdict(dict)
    for r in q(sql_census(["TsDynData", "ToSIC"], dnn)):
        T[r["tbl"]][r["col"]] = r
    R["census"] = {t: {c: [v["typ"], int(v["lg"]), int(v["nullable"]), int(v["defaut"])]
                       for c, v in sorted(d.items(), key=lambda kv: int(kv[1]["ord"]))}
                   for t, d in sorted(T.items())}

    ents = q(f"SET NOCOUNT ON;\nSELECT * FROM TsDynDataEntity WHERE {filtre_guid(guid)}")
    if not ents:
        raise SystemExit("AUCUNE ENTITE: le GUID n'a aucune ligne dans TsDynDataEntity")
    R["entites"] = reduit(ents, n_verbatim)
    R["enveloppes"] = [enveloppe(e.get("Json")) if e.get("Json") else None for e in ents]
    ids = sorted({int(e["EntityId"]) for e in ents})
    apps = sorted({int(e["AppId"]) for e in ents})
    cts = sorted({int(e["ContentTypeId"]) for e in ents})

    def f_types():
        return reduit(q(f"SET NOCOUNT ON;\nSELECT * FROM TsDynDataContentType "
                        f"WHERE ContentTypeId IN {in_ids(cts)}"), n_verbatim)
    R["types"] = section("types", f_types)

    def f_attributs():
        tri = ""
        if "SortOrder" in T.get("TsDynDataAttribute", {}):
            tri = " ORDER BY a.SortOrder, a.AttributeId"
        return reduit(q(f"SET NOCOUNT ON;\nSELECT a.* FROM TsDynDataAttribute a "
                        f"WHERE a.ContentTypeId IN {in_ids(cts)}{tri}"), n_verbatim)
    R["attributs"] = section("attributs", f_attributs)

    def f_valeurs():
        return reduit(q(sql_valeurs(ids)), n_verbatim)
    R["valeurs"] = section("valeurs", f_valeurs)

    def f_dimensions():
        return reduit(q("SET NOCOUNT ON;\nSELECT * FROM TsDynDataDimension ORDER BY DimensionId;"),
                      n_verbatim)
    R["dimensions"] = section("dimensions", f_dimensions)

    def f_journal():
        tx = set()
        for e in ents:
            for c in ("TransCreatedId", "TransModifiedId", "TransDeletedId"):
                if e.get(c) not in (None, ""):
                    tx.add(int(e[c]))
        if not tx:
            return []
        return reduit(q(f"SET NOCOUNT ON;\nSELECT * FROM TsDynDataTransaction "
                        f"WHERE TransactionId IN {in_ids(sorted(tx))}"), n_verbatim)
    R["journal"] = section("journal", f_journal)

    def f_cible():
        if "TsDynDataTargetType" not in T:
            return {"absent": "table TsDynDataTargetType inconnue de cette base"}
        c = colonne(T, "TsDynDataTargetType", ("TargetTypeId", "Id"))
        vals = sorted({str(e.get("TargetTypeId")) for e in ents
                       if e.get("TargetTypeId") not in (None, "")})
        if not c or not vals:
            return {"absent": "aucun TargetTypeId sur l'entite"}
        return reduit(q(f"SET NOCOUNT ON;\nSELECT * FROM TsDynDataTargetType "
                        f"WHERE {c} IN {in_ids(vals)}"), n_verbatim)
    R["cible_de_l_entite"] = section("cible", f_cible)

    def f_historique():
        t = "TsDynDataHistory"
        if t not in T:
            return {"absent": "table TsDynDataHistory inconnue de cette base"}
        s_id = colonne(T, t, ("SourceId", "EntityId"))
        s_g = colonne(T, t, ("SourceGuid", "EntityGuid"))
        conds = []
        if s_id:
            conds.append(f"{s_id} IN {in_ids(ids)}")
        if s_g:
            conds.append(f"CONVERT(nvarchar(64), {s_g}) = '{guid}'")
        if not conds:
            return {"absent": "ni SourceId ni SourceGuid dans " + t}
        cols = ", ".join(c for c in ("HistoryId", "SourceTable", "SourceId", "Operation",
                                     "Timestamp", "TransactionId") if c in T[t])
        return reduit(q(f"SET NOCOUNT ON;\nSELECT {cols} FROM {t} WHERE "
                        + " OR ".join(conds) + " ORDER BY HistoryId;"), n_verbatim)
    R["historique"] = section("historique", f_historique)

    def f_relations():
        t = "TsDynDataRelationship"
        if t not in T:
            return {"absent": "table TsDynDataRelationship inconnue de cette base"}
        de = colonne(T, t, ("ParentEntityId", "FromEntityId", "SourceEntityId", "FromId"))
        vers = colonne(T, t, ("ChildEntityId", "ToEntityId", "TargetEntityId", "ToId"))
        if not de or not vers:
            return {"absent": f"colonnes de relation introuvenues dans {t}: "
                              + ", ".join(sorted(T[t]))}
        s = lambda sql: reduit(q("SET NOCOUNT ON;\n" + sql), n_verbatim)
        sortantes = s(f"SELECT r.*, a.StaticName AS champ FROM {t} r "
                      f"LEFT JOIN TsDynDataAttribute a ON a.AttributeId = r.AttributeId "
                      f"WHERE r.{de} IN {in_ids(ids)} ORDER BY r.{vers}")
        entrantes = s(f"SELECT r.*, a.StaticName AS champ, e.AppId AS depuis_app "
                      f"FROM {t} r "
                      f"LEFT JOIN TsDynDataAttribute a ON a.AttributeId = r.AttributeId "
                      f"LEFT JOIN TsDynDataEntity e ON e.EntityId = r.{de} "
                      f"WHERE r.{vers} IN {in_ids(ids)} ORDER BY r.{de}")
        # les cibles : quel type, quel titre -- une relation est un lien, il se lit
        cibles_ids = sorted({int(r[vers]) for r in sortantes if r.get(vers) not in (None, "")})
        cibles = {}
        if cibles_ids:
            for r in q("SET NOCOUNT ON;\nSELECT e.EntityId, ct.Name AS type, e.IsPublished AS publie, "
                       "CONVERT(nvarchar(64), e.EntityGuid) AS g FROM TsDynDataEntity e "
                       "JOIN TsDynDataContentType ct ON ct.ContentTypeId = e.ContentTypeId "
                       f"WHERE e.EntityId IN {in_ids(cibles_ids)};"):
                cibles[r["EntityId"]] = dict(r)
            for r in q("SET NOCOUNT ON;\nSELECT v.EntityId, a.StaticName AS champ, "
                       "CONVERT(nvarchar(max), v.Value) AS val, vd.DimensionId AS dim "
                       "FROM TsDynDataValue v JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
                       "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId "
                       f"WHERE v.EntityId IN {in_ids(cibles_ids)} "
                       "AND (a.IsTitle = 1 OR a.StaticName IN ('Name', 'Title')) "
                       "ORDER BY v.EntityId, v.ValueId;"):
                e = cibles.setdefault(r["EntityId"], {})
                e.setdefault("valeurs", []).append(
                    reduit({"champ": r["champ"], "val": r["val"], "dim": r["dim"]}, n_verbatim))
        return {"colonnes": [de, vers], "sortantes": sortantes, "entrantes": entrantes,
                "cibles": cibles}
    R["relations"] = section("relations", f_relations)

    def f_app():
        if "TsDynDataApp" not in T:
            return {"absent": "table TsDynDataApp inconnue de cette base"}
        c = colonne(T, "TsDynDataApp", ("AppId", "AppID", "Id"))
        if not c:
            return {"absent": "colonne d'identifiant introuvue dans TsDynDataApp"}
        return reduit(q(f"SET NOCOUNT ON;\nSELECT * FROM TsDynDataApp "
                        f"WHERE {c} IN {in_ids(apps)}"), n_verbatim)
    R["app"] = section("app", f_app)

    def f_comptage():
        return reduit(q("SET NOCOUNT ON;\nSELECT e.IsPublished AS publie, e.TargetTypeId AS cible, "
                        "COUNT(*) AS lignes, "
                        f"COUNT(DISTINCT CONVERT(nvarchar(64), e.EntityGuid)) AS guides "
                        "FROM TsDynDataEntity e "
                        f"WHERE e.AppId IN {in_ids(apps)} AND e.ContentTypeId IN {in_ids(cts)} "
                        "GROUP BY e.IsPublished, e.TargetTypeId ORDER BY e.IsPublished;"),
                      n_verbatim)
    R["comptage_du_type"] = section("comptage", f_comptage)

    def f_vues():
        return reduit(q("SET NOCOUNT ON;\nSELECT e.EntityId, CONVERT(nvarchar(64), e.EntityGuid) AS g, "
                        "a.StaticName AS champ, v.ValueId, "
                        "CONVERT(nvarchar(max), v.Value) AS val, vd.DimensionId AS dim_id "
                        "FROM TsDynDataEntity e "
                        "JOIN TsDynDataContentType ct ON ct.ContentTypeId = e.ContentTypeId "
                        "JOIN TsDynDataValue v ON v.EntityId = e.EntityId "
                        "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
                        "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId "
                        f"WHERE e.AppId IN {in_ids(apps)} AND ct.Name = 'ViewConfiguration' "
                        "AND e.TransDeletedId IS NULL ORDER BY e.EntityId, v.ValueId, vd.DimensionId;"),
                      n_verbatim)
    R["vues_de_l_app"] = section("vues", f_vues)

    # ---- liens module et page : reglages 2sxc des modules
    def t_dnn(nom):
        t = DNN.get(nom)
        return t if t in T else None

    def f_modules():
        tm = t_dnn("ModuleSettings")
        if not tm:
            return {"absent": "table ModuleSettings introuvable (aucune candidate unique dans sys.tables)"}
        s = lambda sql: reduit(q("SET NOCOUNT ON;\n" + sql), n_verbatim)
        reglages = q(f"SET NOCOUNT ON;\nSELECT * FROM {tm} "
                     "WHERE SettingName IN ('TsDynDataApp', 'TsDynDataContentGroup');")
        par_module = collections.defaultdict(dict)
        for r in reglages:
            par_module[int(r["ModuleID"])][r["SettingName"]] = r.get("SettingValue")
        guid_app = None
        if isinstance(R.get("app"), list) and R["app"]:
            c = colonne(T, "TsDynDataApp", ("Guid", "AppGuid", "Name"))
            if c and R["app"][0].get(c) and _RE_GUID.fullmatch(str(R["app"][0][c]).upper()):
                guid_app = norm_guid(R["app"][0][c])
        groupes = sorted({norm_guid(v.get("TsDynDataContentGroup"))
                          for v in par_module.values() if v.get("TsDynDataContentGroup")})
        entites_groupes = {}
        if groupes:
            for r in q(f"SET NOCOUNT ON;\nSELECT e.EntityId, e.AppId, e.ContentTypeId, "
                       f"CONVERT(nvarchar(64), e.EntityGuid) AS g FROM TsDynDataEntity e "
                       f"WHERE CONVERT(nvarchar(64), e.EntityGuid) IN {in_str(groupes)};"):
                entites_groupes[norm_guid(r["g"])] = r
        retenus = {}
        for mid, v in sorted(par_module.items()):
            g = entites_groupes.get(norm_guid(v.get("TsDynDataContentGroup")))
            par_app = guid_app is not None and norm_guid(v.get("TsDynDataApp")) == guid_app
            par_groupe = g is not None and int(g["AppId"]) in apps
            if par_app or par_groupe:
                retenus[mid] = {"reglages": v, "groupe": g, "par": ("app" if par_app else "")
                                                  + ("+groupe" if par_groupe else "")}
        out = {"modules_du_site_avec_reglages_2sxc": len(par_module), "retenus": retenus,
               "tables_contentgroup": [t for t in R["census"] if "contentgroup" in t.lower()],
               "reglages_des_non_retenus": {str(k): {a: (racte(iso(b), 60) if isinstance(b, str) else b)
                                                     for a, b in v.items()}
                                            for k, v in sorted(par_module.items()) if k not in retenus}}
        if not retenus:
            return out
        mids = sorted(retenus)
        if not (t_dnn("TabModules") and t_dnn("Modules")):
            out["absent"] = "TabModules ou Modules non resolu (sys.tables)"
            return out
        out["tables"] = {n: t_dnn(n) for n in ("TabModules", "Modules", "ModuleDefinitions",
                                               "Tabs", "TabSettings", "TabUrls")}
        out["tabmodules"] = s(f"SELECT * FROM {t_dnn('TabModules')} WHERE ModuleID IN {in_ids(mids)};")
        out["modules"] = s(f"SELECT * FROM {t_dnn('Modules')} WHERE ModuleID IN {in_ids(mids)};")
        defs = sorted({int(r["ModuleDefID"]) for r in out["modules"]
                       if r.get("ModuleDefID") not in (None, "")})
        if defs and t_dnn("ModuleDefinitions"):
            out["definitions"] = s(f"SELECT * FROM {t_dnn('ModuleDefinitions')} "
                                   f"WHERE ModuleDefID IN {in_ids(defs)};")
        tabs = sorted({int(r["TabID"]) for r in out["tabmodules"]
                       if r.get("TabID") not in (None, "")})
        if tabs and t_dnn("Tabs"):
            out["tabs"] = s(f"SELECT * FROM {t_dnn('Tabs')} WHERE TabID IN {in_ids(tabs)};")
        if tabs and t_dnn("TabSettings"):
            out["tabsettings"] = s(f"SELECT * FROM {t_dnn('TabSettings')} WHERE TabID IN {in_ids(tabs)};")
        if tabs and t_dnn("TabUrls"):
            c = colonne(T, t_dnn("TabUrls"), ("TabID", "TabId"))
            if c:
                out["taburls"] = s(f"SELECT * FROM {t_dnn('TabUrls')} WHERE {c} IN {in_ids(tabs)};")
        gids = sorted({int(v["groupe"]["EntityId"]) for v in retenus.values() if v["groupe"]})
        if gids:
            out["groupes_valeurs"] = reduit(q(sql_valeurs(gids)), n_verbatim)
            out["groupes_enveloppes"] = [enveloppe(r["Json"]) if r.get("Json") else None for r in
                                         q(f"SET NOCOUNT ON;\nSELECT EntityId, Json FROM TsDynDataEntity "
                                           f"WHERE EntityId IN {in_ids(gids)};")]
        return out
    R["modules_et_pages"] = section("modules", f_modules)

    def f_langues():
        tl = t_dnn("Languages")
        if not tl:
            return {"absent": "table Languages introuvable (aucune candidate unique dans sys.tables)"}
        return reduit(q(f"SET NOCOUNT ON;\nSELECT * FROM {tl};"), n_verbatim)
    R["langues_du_portail"] = section("langues", f_langues)

    def f_arbre():
        base = pathlib.Path(racine) / "Portals"
        racines = sorted({p for p in base.glob("*/2sxc/*") if p.is_dir()}) if base.is_dir() else []
        retour = {"applications_presentes": sorted(
            {str(p.relative_to(pathlib.Path(racine))).replace("\\", "/") for p in racines})}
        guid_app = None
        if isinstance(R.get("app"), list):
            for a in R["app"]:
                for c in ("Name", "Guid", "AppGuid"):
                    v = a.get(c)
                    if isinstance(v, str) and _RE_GUID.fullmatch(v.upper()):
                        guid_app = norm_guid(v)
                        break
        # le dossier servi ne se deduit pas du GUID trouve nulle part : on le MESURE,
        # fichier par fichier (profondeur 2), et une absence de fichier se dit
        cites, vus, cites_racines = [], 0, set()
        if guid_app:
            for p in racines:
                for f in sorted(p.glob("*.json")) + sorted(p.glob("App_Data/*.json")):
                    try:
                        if f.stat().st_size > 200_000:
                            continue
                        vus += 1
                        if guid_app.lower().replace("-", "") in f.read_text(
                                encoding="utf-8", errors="ignore").lower().replace("-", ""):
                            cites.append(str(f.relative_to(pathlib.Path(racine))).replace("\\", "/"))
                            cites_racines.add(p)
                    except OSError:
                        continue
        retour["guid_app"] = guid_app
        retour["fichiers_json_lus"] = vus
        retour["fichiers_citant_le_guid"] = cites
        if cites_racines:
            retour["dossier"] = {str(p.relative_to(pathlib.Path(racine))).replace("\\", "/"):
                                 arbore(p, limite_arbre) for p in sorted(cites_racines)}
        return retour
    R["dossier_serve_de_l_app"] = section("arbre", f_arbre)
    return R


# ------------------------------------------------------------------ rapport

def cell(v):
    if v is None:
        return "∅"
    if v == "":
        return "« vide »"
    if isinstance(v, (dict, list)):
        v = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    s = str(v).replace("\\", "\\\\").replace("|", "\\|").replace("\r", "").replace("\n", "⏎")
    return s if len(s) <= 90 else s[:87] + "…"


def table(lignes, colonnes=None):
    if not lignes:
        return "_aucune ligne_\n"
    colonnes = colonnes or list(lignes[0].keys())
    out = ["| " + " | ".join(colonnes) + " |", "|" + "---|" * len(colonnes)]
    for l in lignes:
        out.append("| " + " | ".join(cell(l.get(c)) for c in colonnes) + " |")
    return "\n".join(out) + "\n"


def limes(lignes):
    """Une ligne de donnees par rangee : colonne=valeur, colonnes vides omissions."""
    if not lignes:
        return "_aucune ligne_\n"
    out = []
    for i, l in enumerate(lignes, 1):
        pleines = [f"{k}={cell(v)}" for k, v in l.items() if v not in (None, "")]
        vides = [k for k, v in l.items() if v in (None, "")]
        out.append(f"- rangée {i} : " + " ; ".join(pleines) + (f" ; (vides : {', '.join(vides)})" if vides else ""))
    return "\n".join(out) + "\n"


def langues_de(dims):
    if not dims or all(d is None for d in dims):
        return "sans dimension"
    out = []
    for d in dims:
        if d is None:
            out.append("sans dimension")
        else:
            ext = d[1] or "?"
            l = DIM_VERS_LANG.get(ext)
            out.append(f"{l or ext} (`{ext}`, {d[0]})")
    return ", ".join(out)


def rapport(R, n_verbatim):
    L = [f"# Anatomie de l'entite `{R['guid']}` — lecture seule, base servie, {R['horloge']}",
         "", f"Valeurs de plus de {n_verbatim} caractères : longueur, empreinte sha256[:16], préfixe.", ""]
    L += ["## 1. Lignes d'entité (`TsDynDataEntity`)", limes(R["entites"])]
    L += ["## 2. Enveloppe `Json`", "```json", json.dumps(R["enveloppes"], ensure_ascii=False,
                                                          indent=1), "```"]
    L += ["## 3. Content type", limes(R["types"] if isinstance(R["types"], list) else [R["types"]])]
    remplis = set()
    if isinstance(R["valeurs"], list):
        remplis = {v["champ"] for v in R["valeurs"]}
    # une relation rempli un champ au meme titre qu'une valeur (Categories, InnerContent...)
    if isinstance(R.get("relations"), dict):
        remplis |= {r.get("champ") for r in R["relations"].get("sortantes") or [] if r.get("champ")}
    if isinstance(R["attributs"], list):
        att = []
        for a in R["attributs"]:
            b = {k: a.get(k) for k in ("AttributeId", "StaticName", "Type", "SortOrder",
                                       "IsTitle", "TransDeletedId") if k in a}
            b["rempli_sur_l_entite"] = "oui" if a.get("StaticName") in remplis else "non"
            att.append(b)
        L += ["## 4. Attributs du type (remplis sur l'entité : "
              f"{sum(1 for a in att if a['rempli_sur_l_entite'] == 'oui')} / {len(att)})", table(att)]
    else:
        L += ["## 4. Attributs du type", f"`{R['attributs']}`"]
    if isinstance(R["valeurs"], list):
        par = collections.OrderedDict()
        for r in R["valeurs"]:
            d = par.setdefault(int(r["ValueId"]), {"Champ": r["champ"], "Type": r["champ_type"],
                                                   "dims": [], "ro": r.get("dim_ro"),
                                                   "Valeur": racte(iso(r.get("Value")), n_verbatim),
                                                   "EntityId": r.get("EntityId")})
            d["dims"].append(None if r["dim_id"] in (None, "") else (int(r["dim_id"]), r["dim_ext"]))
        vals = [{"Champ": d["Champ"], "Type": d["Type"], "Langues": langues_de(d["dims"]),
                 "ReadOnly (dim)": d["ro"] if d["ro"] not in (None, "") else "∅",
                 "Valeur": d["Valeur"], "ValueId": vid, "EntityId": d["EntityId"]}
                for vid, d in par.items()]
        L += [f"## 5. Valeurs ({len(vals)} valeur(s), {len(R['valeurs'])} rangée(s) dimension comprises)",
              table(vals, ["Champ", "Type", "Langues", "ReadOnly (dim)", "Valeur", "ValueId", "EntityId"])]
    else:
        L += ["## 5. Valeurs", f"`{R['valeurs']}`"]
    L += ["## 6. Dimensions de la zone", limes(R["dimensions"] if isinstance(R["dimensions"], list)
                                              else [R["dimensions"]])]
    L += ["## 7. Journal (`TsDynDataTransaction` ; `User` rendu par sa forme)",
          limes(R["journal"] if isinstance(R["journal"], list) else [R["journal"]])]
    L += ["## 7a. Cible de l'entité (`TsDynDataTargetType`)",
          limes(R["cible_de_l_entite"] if isinstance(R["cible_de_l_entite"], list) else [R["cible_de_l_entite"]])]
    L += ["## 7b. Historique (`TsDynDataHistory`)",
          limes(R["historique"] if isinstance(R["historique"], list) else [R["historique"]])]
    L += ["## 8. Relations", "```json", json.dumps(R["relations"], ensure_ascii=False, indent=1), "```"]
    L += ["## 9. App", limes(R["app"] if isinstance(R["app"], list) else [R["app"]])]
    L += ["## 10. Lignes du type dans l'app (toutes, supprimées comprises)",
          limes(R["comptage_du_type"] if isinstance(R["comptage_du_type"], list) else [R["comptage_du_type"]])]
    L += ["## 11. Vues de l'app (`ViewConfiguration`)", limes(R["vues_de_l_app"] if isinstance(
        R["vues_de_l_app"], list) else [R["vues_de_l_app"]])]
    L += ["## 12. Modules et pages", "```json", json.dumps(R["modules_et_pages"], ensure_ascii=False, indent=1), "```"]
    L += ["## 13. Langues du portail", limes(R["langues_du_portail"] if isinstance(
        R["langues_du_portail"], list) else [R["langues_du_portail"]])]
    L += ["## 14. Dossier servi de l'app", "```json",
          json.dumps(R["dossier_serve_de_l_app"], ensure_ascii=False, indent=1), "```"]
    L += ["## 15. Census des tables (`**gras**` = NOT NULL sans défaut)"]
    L.append("Tables DNN résolues (lues dans `sys.tables`, aucun préfixe supposé) : "
             + ", ".join(f"`{n}` → `{t}`" for n, t in R["tables_dnn"]["lues"].items())
             + (" ; ambiguës : " + json.dumps(R["tables_dnn"]["ambigues"], ensure_ascii=False)
                if R["tables_dnn"]["ambigues"] else "; aucune ambiguïté")
             + f" ; {R['tables_dnn']['candidates_vues']} candidate(s) vue(s)")
    for t, d in R["census"].items():
        L.append(f"- `{t}` ({len(d)}) : " + ", ".join(f"**{c}**" if (v[2] == 0 and v[3] == 0) else c
                                                   for c, v in d.items()))
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ auto-test

def selftest():
    ok = total = 0
    vrai_run_query, vrai_subprocess_run = run_query, subprocess.run

    def attendu(nom, cond):
        nonlocal ok, total
        total += 1
        ok += int(bool(cond))
        print(("  OK    " if cond else "  ECHEC ") + nom)

    appels = []
    acceptes = 0

    def faux_run(sql):
        appels.append(sql)
        return [{"x": 1}]

    # (nom, lot, doit passer, debut du motif de refus attendu -- None quand le lot passe)
    for nom, sql, doit_passer, motif in (
        ("SELECT seul : accepte", "SET NOCOUNT ON;\nSELECT 1 AS x", True, None),
        ("SELECT sous parenthese : accepte", "(SELECT 1 AS x)", True, None),
        ("mot d'ecriture DANS un litteral : accepte", "SET NOCOUNT ON; SELECT N'UPDATE' AS mot", True, None),
        ("deux SELECT : refuse (un lot, UN select)", "SELECT 1 AS x; SELECT 2 AS y", False, "le lot n'est pas un SELECT seul"),
        ("NOCOUNT seul : refuse (un lot vide n'est pas une lecture)", "SET NOCOUNT ON;", False, "le lot n'est pas un SELECT seul"),
        ("CTE + DELETE : refuse (commence par WITH, mais ecrit)", "WITH c AS (SELECT 1 AS a) DELETE FROM t", False,
         "mot d'ecriture"),
        ("UPDATE : refuse", "SET NOCOUNT ON;\nUPDATE TsDynDataValue SET [Value] = N'x'", False, "le lot n'est pas un SELECT seul"),
        ("DELETE : refuse", "DELETE FROM TsDynDataEntity", False, "le lot n'est pas un SELECT seul"),
        ("INSERT : refuse", "INSERT INTO TsDynDataValue (EntityId) VALUES (1)", False, "le lot n'est pas un SELECT seul"),
        ("SELECT INTO : refuse", "SELECT * INTO t2 FROM t", False, "mot d'ecriture"),
        ("deux instructions : refuse", "SELECT 1 AS x; DROP TABLE t", False, "le lot n'est pas un SELECT seul"),
        ("CTE + UPDATE : refuse", "WITH c AS (SELECT 1 AS a) UPDATE t SET a = 1", False, "mot d'ecriture"),
        ("EXEC : refuse", "EXEC sp_who", False, "le lot n'est pas un SELECT seul"),
        ("TRUNCATE : refuse", "TRUNCATE TABLE t", False, "le lot n'est pas un SELECT seul"),
        ("MERGE : refuse", "MERGE INTO t USING s ON t.a = s.a WHEN MATCHED THEN UPDATE SET a = 1", False,
         "le lot n'est pas un SELECT seul"),
        ("DROP : refuse", "DROP TABLE t", False, "le lot n'est pas un SELECT seul"),
        # un commentaire : une apostrophe dedans desoriente la lecture des litteraux, et le mot
        # d'ecriture se cache entre les deux apostrophes -- le lot ci-dessous n'en montre aucun
        ("commentaire de ligne : refuse (un DELETE cache entre deux apostrophes de commentaire)",
         "SELECT 1 -- a'b\nDELETE FROM t -- c'd'", False, "un commentaire"),
        ("commentaire encadre : refuse (meme mecanisme)", "SELECT 1 /* a'b */ DELETE FROM t /* c'd' */", False,
         "un commentaire"),
        ("OPENQUERY : refuse (un serveur lie execute ce qu'on lui passe)",
         "SELECT * FROM OPENQUERY(lnk, 'DELETE FROM t')", False, "un appel a un serveur lie"),
        ("OPENROWSET : refuse (idem)", "SELECT * FROM OPENROWSET('SQLNCLI', 'Server=x;', 'DELETE FROM t')", False,
         "un appel a un serveur lie"),
        ("NEXT VALUE FOR : refuse (lire une sequence l'avance)", "SELECT NEXT VALUE FOR dbo.seq", False,
         "la lecture d'une sequence"),
        ("GO seul sur sa ligne : refuse (un lecteur qui le reconnait y voit deux lots)",
         "SELECT 1 AS x\nGO\nPRINT 'x'", False, "un separateur de lot"),
        ("un commentaire DANS un litteral : accepte (du texte, pas un commentaire)", "SELECT N'a -- b' AS t", True, None),
        ("un appel a un serveur lie ecrit DANS un litteral : accepte", "SELECT N'OPENQUERY(lnk, ''x'')' AS t", True, None),
        # sans SELECT ni WITH, sans aucun mot d'ecriture : seul « un lot commence par SELECT ou WITH » les refuse
        ("PRINT : refuse (n'est pas un SELECT)", "PRINT 'en route'", False, "le lot n'est pas un SELECT seul"),
        ("WAITFOR DELAY : refuse", "WAITFOR DELAY '00:00:05'", False, "le lot n'est pas un SELECT seul"),
        ("SET IDENTITY_INSERT : refuse", "SET IDENTITY_INSERT dbo.t ON", False, "le lot n'est pas un SELECT seul"),
        ("DBCC CHECKIDENT : refuse", "DBCC CHECKIDENT ('dbo.t', RESEED, 1)", False, "le lot n'est pas un SELECT seul"),
        ("KILL : refuse", "KILL 55", False, "le lot n'est pas un SELECT seul"),
        ("CHECKPOINT : refuse", "CHECKPOINT", False, "le lot n'est pas un SELECT seul"),
        ("SHUTDOWN : refuse", "SHUTDOWN WITH NOWAIT", False, "le lot n'est pas un SELECT seul"),
        ("SET TRANSACTION ISOLATION LEVEL : refuse", "SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED", False,
         "le lot n'est pas un SELECT seul"),
        ("DECLARE @t TABLE : refuse", "DECLARE @t TABLE (a int)", False, "le lot n'est pas un SELECT seul"),
    ):
        avant = len(appels)
        try:
            select_seul(faux_run, sql)
            vu = None
        except SystemExit as e:
            vu = str(e)
        # accepte : le lecteur est atteint ; refuse : il ne l'est pas, et par la cause attendue
        attendu(nom, (vu is None) == doit_passer and len(appels) == avant + int(doit_passer)
                and (motif is None or (vu or "").startswith("REFUS: " + motif)))
        acceptes += int(doit_passer)
    attendu("un lot refuse n'atteint jamais le lecteur (les acceptes, oui)", len(appels) == acceptes)

    # ---- run_query sur un faux processus : le fichier du lecteur, ses lignes vides
    def faux_processus(argv, **kw):
        pathlib.Path(kw["env"]["W271_JSONL"]).write_text('{"a": "1"}\n\n   \n{"b": null}\n', encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    subprocess.run = faux_processus
    try:
        lignes = run_query("FIXTURE-SANS-BASE", "SELECT 1 AS x")
    finally:
        subprocess.run = vrai_subprocess_run
    attendu("run_query : une ligne du lecteur = un dict ; les lignes vides sont ignorees ; NULL reste NULL",
            lignes == [{"a": "1"}, {"b": None}])

    # ---- le lecteur, joue TEL QUEL dans PowerShell sur la connexion factice : l'annulation est VUE
    faux_cs = "Server=x;Database=y;User Id=u;Password=FIXTURE-PAS-UN-SECRET;objectQualifier=DNN_;"
    vu_lecteur = {}

    def jouer_lecteur(scenario, sql):
        """run_query pour de vrai ; seul le script du lecteur est enveloppe par la connexion factice."""
        with tempfile.TemporaryDirectory(prefix="w271-j-") as tmp:
            journal = pathlib.Path(tmp) / "journal.txt"

            def run_factice(argv, **kw):
                argv = list(argv)
                vu_lecteur["argv"] = argv
                argv[-1] = PS_CONNEXION_FACTICE.replace("@@LECTEUR@@", argv[-1])
                kw["env"] = dict(kw["env"], W271_JOURNAL=str(journal), W271_FAUSSE_LECTURE=scenario)
                proc = vrai_subprocess_run(argv, **kw)
                vu_lecteur["erreur"] = (proc.stderr or proc.stdout or "")[:400] if proc is not None else ""
                return proc

            subprocess.run = run_factice
            try:
                try:
                    res = run_query(faux_cs, sql)
                except SystemExit as e:
                    res = e
            finally:
                subprocess.run = vrai_subprocess_run
            if journal.is_file():
                return res, journal.read_text(encoding="utf-8").splitlines()
            # un journal absent n'est pas un journal vide : la cause est montree, pas remplacee
            print("         connexion factice sans journal : " + str(vu_lecteur.get("erreur", "")).replace("\n", " | "))
            return res, None

    try:
        res, journal = jouer_lecteur("reussit", "SELECT 1 AS x")
    except OSError as e:
        print(f"  ABSENT powershell ({type(e).__name__}) : le lecteur n'a pas ete joue sur la connexion factice")
    else:
        attendu("lecteur factice : la connexion factice a tenu son journal (PowerShell a joue le lecteur)",
                journal is not None)
        if journal is not None:
            attendu("lecteur factice : passe a PowerShell sans profil, le script en argument",
                vu_lecteur["argv"][:4] == ["powershell", "-NoProfile", "-NonInteractive", "-Command"]
                and len(vu_lecteur["argv"]) == 5)
            attendu("lecteur factice : la transaction READ UNCOMMITTED s'ouvre apres la connexion, avant la commande",
                    journal[:3] == ["ouverte", "transaction ReadUncommitted", "commande creee"])
            attendu("lecteur factice : le lot passe tel quel, lie a la transaction, timeout 600",
                    journal[3] == "lot lu : SELECT 1 AS x ; timeout=600 ; lie=True")
            attendu("lecteur factice : la transaction est annulee apres la lecture, jamais commise ; la connexion fermee apres",
                    journal[4:] == ["lecteur ferme", "Rollback", "fermee"])
            attendu("lecteur factice : une ligne par rangee ; NULL et chaine vide restent distincts",
                    res == [{"c1": "x", "c2": ""}, {"c1": None, "c2": ""}])
            res, journal = jouer_lecteur("echoue", "SELECT 1 AS x")
            attendu("lecteur factice : une lecture qui echoue annule la transaction et ferme la connexion quand meme",
                    journal == ["ouverte", "transaction ReadUncommitted", "commande creee",
                                "lot lu : SELECT 1 AS x ; timeout=600 ; lie=True", "Rollback", "fermee"])
            attendu("lecteur factice : une lecture qui echoue est un arret qui le dit, jamais une liste vide ; "
                    "le mot de passe du message est masque",
                    isinstance(res, SystemExit) and str(res).startswith("lecture SQL echouee (rc=")
                    and "FIXTURE-PAS-UN-SECRET" not in str(res) and "***" in str(res))

    longue = "<p>" + "abcdefghij" * 40 + "</p>"
    r = racte(longue, 240)
    attendu("chaine longue : longueur, empreinte, prefixe",
            r == {"lg": len(longue), "sha256_16": sha(longue), "prefixe": longue[:80]})
    attendu("chaine courte : verbatim", racte("abc", 240) == "abc")
    attendu("None et vide passent tels quels", racte(None, 240) is None and racte("", 240) == "")
    r2 = racte(longue, 100000)
    attendu("seuil eleve : la meme chaine passe verbatim (le seuil decide, pas la nature)", r2 == longue)
    # jour 31 : seul mm/jj passe, un jj/mm ne peut pas se confondre avec lui
    attendu("date du lecteur -> ISO, mois d'abord (jj=31 : jj/mm impossible)",
            iso("12/31/2026 10:27:03") == "2026-12-31T10:27:03")
    attendu("date en jour/mois (31 en mois) : hors bornes, laissee telle quelle",
            iso("31/12/2026 10:27:03") == "31/12/2026 10:27:03")
    attendu("une chaine qui n'est pas une date reste telle quelle", iso("12/06/2026") == "12/06/2026")
    f = forme("dnn:userid=42")
    attendu("marque structuree : forme (chiffres masques) + longueur", f == "dnn:userid=## (lg=13)")
    f = forme("Jean Dupont")
    attendu("texte non structure (nom) : empreinte seule", isinstance(f, dict) and set(f) == {"lg", "sha256_8"}
            and "Jean" not in json.dumps(f))
    attendu("User None ou vide : tels quels", forme(None) is None and forme("") == "")
    x = {"User": "argumentum-tool:135-p23-72", "Owner": "dnn:userid=1", "t": longue,
         "l": [{"v": longue[:10]}], "d": "12/13/2026 00:49:58"}
    y = reduit(x, 240)
    attendu("reduit : User et Owner par leur forme",
            y["User"] == "argumentum-tool:###-p##-## (lg=26)" and y["Owner"] == "dnn:userid=# (lg=12)")
    attendu("reduit : longue chaine reduite a tous les niveaux, courte gardee, date en ISO",
            isinstance(y["t"], dict) and y["l"] == [{"v": longue[:10]}] and y["d"] == "2026-12-13T00:49:58")
    e = enveloppe(json.dumps({"Entity": {"Id": 5, "Owner": "dnn:userid=1", "Attributes": {
        "Title": {"*": ["un titre", longue]}}}}))
    att = e["Entity"]["Attributes"]["Title"]["*"]
    attendu("enveloppe : cles gardees, feuille longue reduite, feuille courte gardee, Owner par sa forme",
            att[0] == "un titre" and isinstance(att[1], dict) and e["Entity"]["Owner"] == "dnn:userid=# (lg=12)"
            and e["Entity"]["Id"] == 5)
    attendu("enveloppe : liste tronquee a 12 + compte",
            enveloppe(json.dumps(list(range(15)))) == list(range(12)) + ["... +3"])
    attendu("enveloppe illisible : dit pourquoi", "illisible" in enveloppe("{pas du json"))

    try:
        in_ids(["1); DROP TABLE t"])
        attendu("in_ids : refuse un identifiant qui n'est pas un entier", False)
    except ValueError:
        attendu("in_ids : refuse un identifiant qui n'est pas un entier", True)
    attendu("in_ids : entiers seulement", in_ids(["12", 3]) == "(12, 3)")
    attendu("in_str : quote doublee", in_str(["a'b"]) == "('a''b')")
    attendu("filtre_guid : porte le GUID", "8EC968E1" in filtre_guid(GUID_DEFAUT))
    for nom, sql in (("census", sql_census(["TsDynData", "ToSIC"], ["DNN_Tabs"])),
                     ("valeurs", sql_valeurs([1, 2]))):
        try:
            select_seul(faux_run, sql)
            attendu(f"SQL {nom} : un SELECT seul accepte par la garde", True)
        except SystemExit:
            attendu(f"SQL {nom} : un SELECT seul accepte par la garde", False)
    attendu("census : LIKE et liste de noms presents",
            "LIKE 'TsDynData%'" in sql_census(["TsDynData"], ["DNN_Tabs"]) and "IN ('DNN_Tabs')" in sql_census([], ["DNN_Tabs"]))

    attendu("lecteur : transaction READ UNCOMMITTED", "ReadUncommitted" in PS_LECTEUR)
    lignes_ps = [l.strip() for l in PS_LECTEUR.splitlines()]
    attendu("lecteur : annulation dans le finally, jamais de commit, sous la seule condition qu'une transaction soit ouverte",
            "finally {" in lignes_ps
            and lignes_ps[lignes_ps.index("finally {") + 1] == "if ($null -ne $tx) { $tx.Rollback() }"
            and re.search(r"\.Commit\(\)", PS_LECTEUR) is None and "XACT_ABORT" not in PS_LECTEUR)
    attendu("lecteur : la commande est liee a la transaction", "$cmd.Transaction = $tx" in PS_LECTEUR)
    attendu("lecteur : NULL et vide distincts", 'if ($reader.IsDBNull($i)) { $row[$names[$i]] = $null }' in PS_LECTEUR)
    ps = None
    try:
        with tempfile.TemporaryDirectory(prefix="w271-ps-") as tmp:
            p = pathlib.Path(tmp) / "lecteur.ps1"
            p.write_text(PS_LECTEUR, encoding="utf-8")
            ps = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "$e = $null; $t = $null; [void][System.Management.Automation.Language.Parser]::"
                 "ParseInput([System.IO.File]::ReadAllText($env:W271_PS), [ref]$t, [ref]$e); "
                 "if ($e.Count -gt 0) { $e | ForEach-Object { $_.Message }; exit 1 } else { exit 0 }"],
                capture_output=True, text=True, env=dict(os.environ, W271_PS=str(p)))
    except (OSError, subprocess.SubprocessError):
        ps = None
    if ps is None:
        print("  ABSENT powershell : syntaxe du lecteur non verifiee")
    else:
        attendu("lecteur : se parse sans erreur sous PowerShell", ps.returncode == 0)

    attendu("secret : la valeur du mot de passe est masquee dans un message d'erreur",
            masque_secret("login failed for password=FIXTURE-PAS-UN-SECRET", faux_cs)
            == "login failed for password=***")
    attendu("secret : un texte qui ne le porte pas est rendu tel quel",
            masque_secret("timeout apres 15 s", faux_cs) == "timeout apres 15 s")
    attendu("secret : une chaine de connexion sans mot de passe ne masque rien",
            masque_secret("password=FIXTURE", "Server=x;Database=y;") == "password=FIXTURE")
    attendu("resolution : le nom exact gagne, l'autre nom attendu n'est pas pris pour un prefixe",
            resoudre_tables(["Modules", "TabModules"]) == ({"Modules": "Modules", "TabModules": "TabModules"}, [])
            and "Modules" not in resoudre_tables(["TabModules"])[0])
    attendu("resolution : une table prefixee se resout seule",
            resoudre_tables(["DNN_ModuleSettings", "DNN_Tabs"])[0]
            == {"ModuleSettings": "DNN_ModuleSettings", "Tabs": "DNN_Tabs"})
    attendu("resolution : deux candidates = ambigu, nommees (pas de choix muet)",
            resoudre_tables(["A_Tabs", "B_Tabs"]) == ({}, [["Tabs", ["A_Tabs", "B_Tabs"]]]))
    try:
        select_seul(faux_run, sql_liste_dnn())
        attendu("liste DNN : un SELECT seul, chaque nom attendu present", all(n in sql_liste_dnn() for n in NOMS_DNN))
    except SystemExit:
        attendu("liste DNN : un SELECT seul, chaque nom attendu present", False)

    with tempfile.TemporaryDirectory(prefix="w271-t-") as tmp:
        base = pathlib.Path(tmp)
        depot, servi, dehors = base / "depot", base / "servi", base / "dehors"
        for d in (depot / "tools", servi / "sous", dehors / "w271"):
            d.mkdir(parents=True)
        attendu("porte de sortie : hors depot et hors arbre servi => accepte",
                porte_sortie(dehors / "w271", depot, servi) == (True, "hors depot et hors arbre servi"))
        attendu("porte de sortie : dans le depot => refuse, nomme la cause",
                porte_sortie(depot / ".tmp" / "x", depot, servi) == (False, "dans le depot"))
        attendu("porte de sortie : dans l'arbre servi => refuse, nomme la cause",
                porte_sortie(servi / "sous" / "x", depot, servi) == (False, "dans l'arbre servi"))
        attendu("porte de sortie : chemin reseau => refuse",
                porte_sortie("\\\\h\\partage\\x", depot, servi) == (False, "chemin reseau"))
        attendu("GUID : forme exigee ; une quote, un espace, un bout manquant ne passent pas",
                bool(_RE_GUID.fullmatch(GUID_DEFAUT)) and bool(_RE_GUID.fullmatch(GUID_DEFAUT.lower().upper()))
                and not any(_RE_GUID.fullmatch(g) for g in (
                    GUID_DEFAUT + "'", GUID_DEFAUT.replace("-", " ", 1), GUID_DEFAUT[:-2])))
        # web.config ABSENT : la porte doit refuser la sortie AVANT qu'il soit cherche,
        # et le laisser chercher quand la sortie est recevable (deux mondes, pas un refuse-tout)
        ici = pathlib.Path(__file__).resolve().parent
        cfg = servi / "web.config"
        for nom, out, cause in (
            ("dans le depot", ici / "sortie-interdite", "dans le depot"),
            ("dans l'arbre servi", servi / "sous" / "x", "dans l'arbre servi"),
            ("chemin reseau", "\\\\h\\partage\\x", "chemin reseau"),
        ):
            try:
                main(["releve", "--config", str(cfg), "--out", str(out)])
                attendu(f"mode releve : sortie {nom} refusee avant tout acces au web.config", False)
            except SystemExit as e:
                attendu(f"mode releve : sortie {nom} refusee avant tout acces au web.config",
                        str(e) == f"REFUS: --out {cause}")
        try:
            main(["releve", "--config", str(cfg), "--out", str(dehors / "w271")])
            attendu("mode releve : porte passee hors depot ; le web.config absent est dit absent, rien n'est lu", False)
        except SystemExit as e:
            attendu("mode releve : porte passee hors depot ; le web.config absent est dit absent, rien n'est lu",
                    str(e).startswith("web.config introuvable"))
        try:
            main(["releve", "--config", str(cfg), "--out", str(dehors / "w271"), "--guid", GUID_DEFAUT + "'"])
            attendu("mode releve : GUID mal forme refuse", False)
        except SystemExit as e:
            attendu("mode releve : GUID mal forme refuse", str(e) == "REFUS: GUID mal forme")

        rac = base / "News5"
        (rac / "Views" / "a").mkdir(parents=True)
        (rac / "Views" / "List.cshtml").write_text("x" * 10, encoding="utf-8")
        (rac / "Views" / "a" / "Profond.cshtml").write_text("y" * 3, encoding="utf-8")
        (rac / "Views" / "a" / "encore").mkdir()
        (rac / "Views" / "a" / "encore" / "TropProfond.cshtml").write_text("z", encoding="utf-8")
        (rac / "App_Data").mkdir()
        (rac / "App_Data" / "secret.bin").write_bytes(b"zz")
        a = arbore(rac, 200)
        noms = [n for n, _ in a]
        attendu("arbre : chemins relatifs a la racine, taille avec",
                ("Views/List.cshtml", 10) in a)
        attendu("arbre : App_Data jamais liste", not any("App_Data" in n for n in noms))
        attendu("arbre : profondeur bornee a 3 (le fichier de niveau 4 n'est pas liste)",
                "Views/a/Profond.cshtml" in noms and "Views/a/encore/TropProfond.cshtml" not in noms)
        attendu("arbre : borne d'entrees, et le dit", arbore(rac, 2)[-1] == ("... (tronque)", None))
        attendu("arbre : racine absente => None (pas une liste vide lue comme « rien »)", arbore(base / "absent", 5) is None)

    T = {"TsDynDataRelationship": {"FromEntityId": {}, "ToEntityId": {}}}
    attendu("colonne : premiere candidate existante", colonne(T, "TsDynDataRelationship", ("SourceEntityId", "FromEntityId")) == "FromEntityId")
    attendu("colonne : table absente => None", colonne(T, "Ailleurs", ("FromEntityId",)) is None)
    attendu("cell : NULL, vide, pipe et retour a la ligne distincts",
            cell(None) == "∅" and cell("") == "« vide »" and cell("a|b") == "a\\|b" and cell("a\nb") == "a⏎b")
    attendu("table : en-tete, separateur, une ligne par rangee",
            table([{"A": 1, "B": None}]) == "| A | B |\n|---|---|\n| 1 | ∅ |\n")
    attendu("limes : colonnes vides nommees a part",
            "pleine=oui" in limes([{"pleine": "oui", "vide": None}]) and "(vides : vide)" in limes([{"pleine": "oui", "vide": None}]))
    attendu("langues_de : sans dimension le dit",
            langues_de([None]) == "sans dimension" and langues_de([]) == "sans dimension")
    attendu("langues_de : dimension resolue par ExternalKey, pas par identifiant",
            langues_de([(31, "en-US")]) == "en (`en-US`, 31)" and "31" in langues_de([(31, "xx-YY")]))

    # ---- releve sur des reponses factices : le VRAI releve, la VRAIE garde, aucune base.
    # Un lot sans reponse factice est une erreur : le releve a change, la fixture non.
    def colonnes(table, noms):
        return [{"tbl": table, "ord": str(i), "col": c, "typ": "nvarchar", "lg": "0", "nullable": "1",
                 "defaut": "0"} for i, c in enumerate(noms, 1)]

    G_APP, G_GROUPE, G_CIBLE = ("FEDCBA98-7654-3210-FEDC-BA9876543210", "11111111-2222-3333-4444-555555555555",
                                "AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE")
    CENSUS = (
        colonnes("TsDynDataEntity", ("EntityId", "AppId", "ContentTypeId", "TargetTypeId", "Owner", "IsPublished",
                                     "TransCreatedId", "TransModifiedId", "TransDeletedId", "EntityGuid"))
        + colonnes("TsDynDataContentType", ("ContentTypeId", "Name"))
        + colonnes("TsDynDataAttribute", ("AttributeId", "ContentTypeId", "StaticName", "Type", "SortOrder", "IsTitle"))
        + colonnes("TsDynDataValue", ("ValueId", "EntityId", "AttributeId", "Value"))
        + colonnes("TsDynDataValueDimension", ("ValueId", "DimensionId", "ReadOnly"))
        + colonnes("TsDynDataDimension", ("DimensionId", "ExternalKey"))
        + colonnes("TsDynDataTransaction", ("TransactionId", "Timestamp", "User"))
        + colonnes("TsDynDataRelationship", ("AttributeId", "ParentEntityId", "ChildEntityId", "SortOrder"))
        + colonnes("TsDynDataApp", ("AppId", "Name", "Guid"))
        + colonnes("TsDynDataTargetType", ("TargetTypeId", "Name"))
        + colonnes("TsDynDataHistory", ("HistoryId", "SourceId", "Operation"))
        + colonnes("ModuleSettings", ("ModuleID", "SettingName", "SettingValue"))
        + colonnes("TabModules", ("ModuleID", "TabID")) + colonnes("Modules", ("ModuleID", "ModuleDefID"))
        + colonnes("ModuleDefinitions", ("ModuleDefID",)) + colonnes("Tabs", ("TabID", "TabName"))
        + colonnes("TabSettings", ("TabID",)) + colonnes("TabUrls", ("TabID",))
        + colonnes("Languages", ("LanguageID", "CultureCode")))
    # (extrait qui designe le lot, lignes rendues) -- tout est factice, rien ne vient d'une base
    REPONSES = (
        ("%ModuleSettings'", [{"name": n} for n in NOMS_DNN]),
        ("FROM sys.tables t", CENSUS),
        ("SELECT * FROM TsDynDataEntity WHERE",
         [{"EntityId": "101", "AppId": "7", "ContentTypeId": "9", "TargetTypeId": "1", "Owner": "dnn:userid=4242",
           "IsPublished": "True", "TransCreatedId": "55", "TransModifiedId": "56", "TransDeletedId": None,
           "EntityGuid": GUID_DEFAUT, "Json": None}]),
        ("FROM TsDynDataContentType WHERE", [{"ContentTypeId": "9", "Name": "News"}]),
        ("FROM TsDynDataAttribute a WHERE",
         [{"AttributeId": "31", "ContentTypeId": "9", "StaticName": "Teaser", "Type": "String", "SortOrder": "2",
           "IsTitle": "False"},
          {"AttributeId": "30", "ContentTypeId": "9", "StaticName": "Title", "Type": "String", "SortOrder": "1",
           "IsTitle": "True"}]),
        ("WHERE v.EntityId IN (101)",
         [{"ValueId": "501", "EntityId": "101", "AttributeId": "30", "Value": "Titre factice", "champ": "Title",
           "champ_type": "String", "dim_id": None, "dim_ext": None, "dim_ro": None},
          {"ValueId": "502", "EntityId": "101", "AttributeId": "30", "Value": "Fake title", "champ": "Title",
           "champ_type": "String", "dim_id": "31", "dim_ext": "en-US", "dim_ro": "False"}]),
        ("FROM TsDynDataDimension ORDER BY",
         [{"DimensionId": "30", "ExternalKey": "fr-FR"}, {"DimensionId": "31", "ExternalKey": "en-US"}]),
        ("FROM TsDynDataTransaction WHERE",
         [{"TransactionId": "55", "Timestamp": "12/13/2026 00:49:58", "User": "dnn:userid=4242"},
          {"TransactionId": "56", "Timestamp": "12/13/2026 00:52:10", "User": "Jean Factice"}]),
        ("FROM TsDynDataTargetType WHERE", [{"TargetTypeId": "1", "Name": "Default"}]),
        ("FROM TsDynDataHistory WHERE", []),
        ("WHERE r.ParentEntityId IN (101)",
         [{"AttributeId": "32", "ParentEntityId": "101", "ChildEntityId": "202", "SortOrder": "0", "champ": "Categories"}]),
        ("LEFT JOIN TsDynDataEntity e ON e.EntityId = r.ParentEntityId", []),
        ("ct.Name AS type, e.IsPublished AS publie",
         [{"EntityId": "202", "type": "Category", "publie": "True", "g": G_CIBLE}]),
        ("AS val, vd.DimensionId AS dim", [{"EntityId": "202", "champ": "Name", "val": "Évolution", "dim": None}]),
        ("FROM TsDynDataApp WHERE", [{"AppId": "7", "Name": "Content", "Guid": G_APP}]),
        ("COUNT(*) AS lignes", [{"publie": "True", "cible": "1", "lignes": "3", "guides": "3"}]),
        ("ct.Name = 'ViewConfiguration'", []),
        ("FROM ModuleSettings WHERE SettingName IN",
         [{"ModuleID": "88", "SettingName": "TsDynDataApp", "SettingValue": G_APP},
          {"ModuleID": "88", "SettingName": "TsDynDataContentGroup", "SettingValue": G_GROUPE},
          {"ModuleID": "99", "SettingName": "TsDynDataApp", "SettingValue": G_CIBLE}]),
        ("CONVERT(nvarchar(64), e.EntityGuid) IN (",
         [{"EntityId": "303", "AppId": "7", "ContentTypeId": "9", "g": G_GROUPE}]),
        ("FROM TabModules WHERE ModuleID IN", [{"ModuleID": "88", "TabID": "148"}]),
        ("FROM Modules WHERE ModuleID IN", [{"ModuleID": "88", "ModuleDefID": "140"}]),
        ("FROM ModuleDefinitions WHERE", [{"ModuleDefID": "140"}]),
        ("FROM Tabs WHERE TabID IN", [{"TabID": "148", "TabName": "Onglet factice"}]),
        ("FROM TabSettings WHERE", []),
        ("FROM TabUrls WHERE", []),
        ("WHERE v.EntityId IN (303)", []),
        ("SELECT EntityId, Json FROM TsDynDataEntity WHERE", [{"EntityId": "303", "Json": None}]),
        ("FROM Languages;", [{"LanguageID": "1", "CultureCode": "fr-FR"}]),
    )

    with tempfile.TemporaryDirectory(prefix="w271-f-") as tmp:
        racine = pathlib.Path(tmp) / "servi"
        (racine / "Portals" / "0" / "2sxc" / "Content").mkdir(parents=True)
        (racine / "Portals" / "0" / "2sxc" / "Content" / "app.json").write_text(G_APP.lower(), encoding="utf-8")

        def releve_factice(panne=None, vide=None, avec_tri=True):
            lots = []
            reponses = REPONSES if avec_tri else tuple(
                (m, [r for r in rows if r.get("col") != "SortOrder"]) if m == "FROM sys.tables t" else (m, rows)
                for m, rows in REPONSES)

            def run_factice(cs, sql):
                lots.append(sql)
                if panne and panne in sql:
                    raise SystemExit("REFUS factice: " + panne)
                for marquer, lignes in reponses:
                    if marquer in sql:
                        return [] if vide and vide in sql else copy.deepcopy(lignes)
                raise AssertionError("lot sans reponse factice : " + sql[:80])

            g = globals()
            g["run_query"] = run_factice
            try:
                return releve("FIXTURE-SANS-BASE", GUID_DEFAUT, 240, str(racine), 50), lots
            finally:
                g["run_query"] = vrai_run_query

        R, lots = releve_factice()
        attendu("releve factice : 28 lots, tous passes par la garde, aucun ne porte de commentaire "
                "(c'est cette absence qui rend la lecture des litteraux sure)",
                len(lots) == 28 and not any("--" in l or "/*" in l for l in lots))
        if len(lots) != 28:
            print(f"         lots vus : {len(lots)} (28 attendus) -- un lot nouveau n'a pas de reponse factice ?")
        attendu("releve factice : l'entite, son type, ses valeurs et leur langue",
                [e["EntityId"] for e in R["entites"]] == ["101"]
                and R["types"] == [{"ContentTypeId": "9", "Name": "News"}]
                and [(v["champ"], v["dim_ext"]) for v in R["valeurs"]] == [("Title", None), ("Title", "en-US")])
        attendu("releve factice : le GUID passe par CONVERT(nvarchar(64), EntityGuid), dans UN seul lot",
                sum(GUID_DEFAUT in l for l in lots) == 1
                and f"CONVERT(nvarchar(64), EntityGuid) = '{GUID_DEFAUT}'" in lots[2])
        attendu("releve factice : les valeurs gardent leurs deux LEFT JOIN (une valeur sans dimension reste une ligne)",
                "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId" in lots[5]
                and "LEFT JOIN TsDynDataDimension d ON d.DimensionId = vd.DimensionId" in lots[5])
        attendu("releve factice : les attributs sont tries quand le census porte SortOrder, pas autrement",
                " ORDER BY a.SortOrder, a.AttributeId" in lots[4]
                and not any("ORDER BY a.SortOrder" in l for l in releve_factice(avec_tri=False)[1]))
        attendu("releve factice : Owner et User rendus par leur forme, jamais le texte ; la date en ISO",
                R["entites"][0]["Owner"] == "dnn:userid=#### (lg=15)"
                and [t["User"] for t in R["journal"]] == ["dnn:userid=#### (lg=15)",
                                                          {"lg": 12, "sha256_8": sha("Jean Factice", 8)}]
                and R["journal"][0]["Timestamp"] == "2026-12-13T00:49:58")
        attendu("releve factice : une relation sortante se lit par sa cible et son titre",
                [r["champ"] for r in R["relations"]["sortantes"]] == ["Categories"]
                and R["relations"]["cibles"]["202"]["valeurs"] == [{"champ": "Name", "val": "Évolution", "dim": None}])
        attendu("releve factice : module retenu par l'app ET par le groupe ; l'autre range parmi les non retenus",
                R["modules_et_pages"]["retenus"][88]["par"] == "app+groupe"
                and list(R["modules_et_pages"]["reglages_des_non_retenus"]) == ["99"]
                and R["modules_et_pages"]["tabs"][0]["TabName"] == "Onglet factice")
        attendu("releve factice : les tables DNN portent le prefixe lu dans sys.tables, jamais un prefixe suppose",
                set(R["tables_dnn"]["lues"].values()) == set(NOMS_DNN)
                and "FROM TabModules WHERE ModuleID IN (88)" in lots[19])
        attendu("releve factice : le dossier servi se mesure, fichier par fichier",
                R["dossier_serve_de_l_app"]["fichiers_json_lus"] == 1
                and R["dossier_serve_de_l_app"]["fichiers_citant_le_guid"] == ["Portals/0/2sxc/Content/app.json"]
                and [n for n, _ in R["dossier_serve_de_l_app"]["dossier"]["Portals/0/2sxc/Content"]] == ["app.json"])
        texte = rapport(R, 240)
        attendu("rapport : se rend sur un releve, les 15 sections y sont",
                sum(1 for l in texte.splitlines() if re.match(r"^## \d+\.", l)) == 15 and "## 14." in texte)
        R2, _ = releve_factice(panne="FROM TsDynDataContentType WHERE")
        attendu("releve factice : une section refusee est rendue ERREUR, jamais comme une liste vide "
                "(et le rapport se rend quand meme)",
                R2["types"] == {"ERREUR": "REFUS factice: FROM TsDynDataContentType WHERE"}
                and rapport(R2, 240).count("## 3. Content type") == 1)
        try:
            releve_factice(vide="SELECT * FROM TsDynDataEntity WHERE")
            attendu("releve factice : sans ligne d'entite, le releve s'arrete en le disant, il ne rend pas un dossier vide",
                    False)
        except SystemExit as e:
            attendu("releve factice : sans ligne d'entite, le releve s'arrete en le disant, il ne rend pas un dossier vide",
                    str(e).startswith("AUCUNE ENTITE"))

    print(f"SELFTEST: {ok}/{total} OK")
    return 0 if ok == total else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Anatomie en lecture seule d'une entite 2sxc servie (W2-71).")
    ap.add_argument("mode", nargs="?", default="selftest", choices=["selftest", "releve"])
    ap.add_argument("--config", type=pathlib.Path, help="web.config servi (lit SiteSqlServer)")
    ap.add_argument("--out", type=pathlib.Path, help="repertoire de sortie, hors depot et hors arbre servi")
    ap.add_argument("--guid", default=GUID_DEFAUT, help=f"GUID de l'entite (defaut : article 6)")
    ap.add_argument("--verbatim-max", type=int, default=240,
                    help="longueur maximale recopiee (defaut 240)")
    ap.add_argument("--limite-arbre", type=int, default=200, help="entrees du dossier servi (defaut 200)")
    ap.add_argument("--selftest", action="store_true", help="raccourci du mode selftest")
    a = ap.parse_args(argv)
    if a.selftest or a.mode == "selftest":
        return selftest()
    if not a.config or not a.out:
        ap.error("--config et --out sont requis en mode releve")
    guid = a.guid.upper()
    if not _RE_GUID.fullmatch(guid):
        raise SystemExit("REFUS: GUID mal forme")
    racine = pathlib.Path(__file__).resolve().parent.parent
    ok, cause = porte_sortie(a.out, racine, a.config.parent)
    if not ok:
        raise SystemExit(f"REFUS: --out {cause}")
    EXP = charger_export(racine)
    cs = EXP.read_connection_string(a.config)
    R = releve(cs, guid, a.verbatim_max, a.config.parent, a.limite_arbre)
    a.out.mkdir(parents=True, exist_ok=True)
    sortie = a.out / f"anatomie-{guid[:8]}-{R['horloge'].replace(':', '').replace('-', '')}.json"
    sortie.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    print(rapport(R, a.verbatim_max))
    print(f"VERDICT: RELEVE ECRIT -- {sortie.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
