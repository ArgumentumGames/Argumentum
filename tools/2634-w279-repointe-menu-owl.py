#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-79 (#2634) -- repointer l'onglet de menu nav-171 vers la page lisible de l'ontologie.

L'onglet « Ontologie fallacieuse » est une ligne de la table `Tabs` de la base servie (TabID 171,
UniqueId 36d80458-...) : sa colonne `Url` est la cible des ancres `nav-171` des menus et du chemin
de l'onglet. Cet outil change cette colonne, et rien d'autre.

MODES
  selftest          hors ligne : formes, gardes, plan, comparateur, lecteur de temoin
                    (aucune base, aucun reseau)
  lecture           lecture seule : la ligne de l'onglet, les autres onglets a URL .owl, le reglage
                    de cache
  blanc             le plan COMPLET dans une transaction ANNULEE, puis relecture hors transaction ;
                    `--simuler-ecart` joint une etape fausse pour voir la garde ANNULER
  pose              le plan COMMITE : gardes `--go`, `--autorisation`, fenetre 00:00-05:00Z, siege,
                    etat attendu, taille du web.config servi ; journal reserve (creation exclusive)
                    AVANT la transaction ; verdict et etat relu imprimes meme si sa reecriture echoue
  retour-arriere    ecrit ; `--appliquer` l'execute (memes gardes que pose)
  temoin            HTTP : ancres nav-171 des 8 pages d'accueil, redirection du chemin de l'onglet,
                    cible, les deux copies .owl (HEAD)

LECTURE SEULE PAR CONSTRUCTION (modes lecture et temoin) : le texte envoye au lecteur est l'un des
deux lots constants de l'outil (liste fermee), chaque lot verifie SELECT seul AVANT la base ; la
connexion ouvre une transaction READ UNCOMMITTED toujours annulee ; la chaine de connexion n'est
jamais imprimee ni ecrite.

ECRITURE (modes blanc, pose, retour-arriere) : UN lot parametre, UNE transaction, `ROLLBACK` sauf
dans pose et retour-arriere --appliquer. Les valeurs ecrites passent toutes par des parametres.
Chaque etape numerotee porte son resultat attendu : un ecart est leve PAR LE HARNAIS, qui annule la
transaction avant toute validation. L'UPDATE ne reprend la ligne que si elle porte encore l'URL
attendue (`AND Url = @source`) : une ligne differente n'est jamais ecrite.

CE QUE CET OUTIL NE FAIT PAS : il ne vide pas le cache de l'application -- le menu servi suit a
l'expiration du cache d'onglets de DNN ou au recyclage suivant ; il ne touche ni les deux copies
.owl du site, ni les libelles, ni un autre onglet ; il ne prouve pas pourquoi un libelle est traduit.
"""
import argparse
import datetime
import hashlib
import html
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

SOURCE = None   # texte charge par un banc ; None en execution reelle (l'outil se lit lui-meme)

# ------------------------------------------------------------------ le geste, en constantes
TAB, PORTAL = 171, 1
GUID = "36d80458-2821-4e8d-8b09-1f5792c6ec10"
NOM = "Ontologie fallacieuse"
AVANT = "http://argumentum.games/argumentum_fallacies.owl"
APRES = "https://argumentumgames.github.io/Argumentum/docs/ontology/"
CHEMIN = "/Argumentation/Ontologie-fallacieuse"
BASE = "https://www.argumentum.games"
COPIES = ("/argumentum_fallacies.owl", "/argumentum_virtues.owl")   # gardees telles quelles
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
PREFIXE = {"fr": ""}            # le francais n'a pas de prefixe de langue dans le chemin
FENETRE = (0, 5)                # heures UTC, borne finale exclue
LANE = "myia-web2"
MODIFICATEUR = -1               # ce que DNN ecrit pour « le systeme »
UA = "argumentum-w279-temoin/1.0"

SQL_ETAT = ("SELECT TabID, PortalID, TabName, Url, CultureCode, IsDeleted, UniqueId, LastModifiedOnDate "
            "FROM dbo.Tabs WHERE TabID = %d AND UniqueId = '%s';" % (TAB, GUID))
SQL_LECTURE = (SQL_ETAT + "\n"
               "SELECT TabID, TabName, Url FROM dbo.Tabs WHERE PortalID = %d AND IsDeleted = 0 "
               "AND Url LIKE '%%owl%%';\n"
               "SELECT SettingName, SettingValue FROM dbo.HostSettings WHERE SettingName = 'PerformanceSetting';" % PORTAL)
_CLAUSE = "TabID = @tab AND UniqueId = @guid AND IsDeleted = @supprime"
SQL_UPDATE = "UPDATE dbo.Tabs SET Url = @cible WHERE " + _CLAUSE + " AND Url = @source"
SQL_UPDATE_HORODATE = ("UPDATE dbo.Tabs SET Url = @cible, LastModifiedOnDate = GETDATE(), "
                       "LastModifiedByUserID = @modificateur WHERE " + _CLAUSE + " AND Url = @source")
SQL_COMPTE = "SELECT COUNT(*) FROM dbo.Tabs WHERE " + _CLAUSE + " AND Url = @valeur"

_RE_CONFIG = re.compile(r'<add\s+name="SiteSqlServer"[^>]*connectionString="([^"]+)"')
_RE_GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_RE_URL = re.compile(r"^https?://[^\s'\"<>]+$")
_RE_FEU_VERT = re.compile(r"^https://github\.com/ArgumentumGames/Argumentum/(?:issues|pull)/\d+#issuecomment-\d+$")
_RE_SHA = re.compile(r"^[0-9a-f]{64}$")
_MOTS_ECRITURE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|"
    r"REVOKE|DENY|BACKUP|RESTORE|REINDEX|INTO|DBCC|SHUTDOWN|WAITFOR|"
    r"OPENQUERY|OPENROWSET|OPENDATASOURCE|OPENXML)\b|\b(XP|SP)_", re.I)
_RE_ANCRE = re.compile(r"<li\b[^>]*\bclass=\"[^\"]*\bnav-171\b[^\"]*\"[^>]*>\s*<a\b([^>]*)>(.*?)</a>",
                       re.S | re.I)
_RE_HREF = re.compile(r"href=(['\"])(.*?)\1", re.S | re.I)
_RE_TITRE = re.compile(r"<title>(.*?)</title>", re.S | re.I)

# ------------------------------------------------------------------ harnais PowerShell
# Un lecteur : N SELECT, UNE transaction READ UNCOMMITTED, TOUJOURS annulee.
PS_LECTEUR = r"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Data
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture
$sql = [System.IO.File]::ReadAllText($env:W279_SQL_FILE)
$conn = New-Object System.Data.SqlClient.SqlConnection($env:W279_CS)
$tx = $null
try {
    $conn.Open()
    $tx = $conn.BeginTransaction([System.Data.IsolationLevel]::ReadUncommitted)
    $cmd = $conn.CreateCommand()
    $cmd.Transaction = $tx
    $cmd.CommandTimeout = 600
    $cmd.CommandText = $sql
    $reader = $cmd.ExecuteReader()
    $resultats = New-Object System.Collections.ArrayList
    do {
        $names = @()
        for ($i = 0; $i -lt $reader.FieldCount; $i++) { $names += $reader.GetName($i) }
        $rows = New-Object System.Collections.ArrayList
        while ($reader.Read()) {
            $row = [ordered]@{}
            for ($i = 0; $i -lt $names.Count; $i++) {
                if ($reader.IsDBNull($i)) { $row[$names[$i]] = $null }
                else { $row[$names[$i]] = [string]$reader.GetValue($i) }
            }
            [void]$rows.Add($row)
        }
        [void]$resultats.Add($rows)
    } while ($reader.NextResult())
    $reader.Close()
    $json = (@{ ok = $true; results = $resultats } | ConvertTo-Json -Depth 12 -Compress)
    [System.IO.File]::WriteAllText($env:W279_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
}
finally {
    if ($null -ne $tx) { try { $tx.Rollback() } catch { } }
    $conn.Close()
}
"""

# Un ecrivain : des etapes preparees, UNE transaction, COMMIT ou ROLLBACK explicite.
# Une etape qui porte `attendu` et lit autre chose LEVE : le catch annule la transaction.
PS_ECRIVAIN = r"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Data
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture
$plan = [System.IO.File]::ReadAllText($env:W279_PLAN) | ConvertFrom-Json
$conn = New-Object System.Data.SqlClient.SqlConnection($env:W279_CS)
$tx = $null
$results = New-Object System.Collections.ArrayList
try {
    $conn.Open()
    $tx = $conn.BeginTransaction()
    foreach ($step in $plan.steps) {
        $cmd = $conn.CreateCommand()
        $cmd.Transaction = $tx
        $cmd.CommandTimeout = 600
        $cmd.CommandText = [string]$step.sql
        if ($null -ne $step.params) {
            foreach ($p in $step.params.PSObject.Properties) {
                $v = $p.Value
                if ($null -eq $v) { [void]$cmd.Parameters.AddWithValue($p.Name, [System.DBNull]::Value) }
                else { [void]$cmd.Parameters.AddWithValue($p.Name, [string]$v) }
            }
        }
        $coll = [string]$step.collect
        $entry = [ordered]@{ label = [string]$step.label; collect = $coll }
        if ($coll -eq "verdict") {
            $s = $cmd.ExecuteScalar()
            if ($null -eq $s -or $s -is [System.DBNull]) { $entry.value = $null }
            else { $entry.value = [string]$s }
        }
        elseif ($coll -eq "rows") {
            $rd = $cmd.ExecuteReader()
            $names = @()
            for ($i = 0; $i -lt $rd.FieldCount; $i++) { $names += $rd.GetName($i) }
            $rows = New-Object System.Collections.ArrayList
            while ($rd.Read()) {
                $row = [ordered]@{}
                for ($i = 0; $i -lt $names.Count; $i++) {
                    if ($rd.IsDBNull($i)) { $row[$names[$i]] = $null }
                    else { $row[$names[$i]] = [string]$rd.GetValue($i) }
                }
                [void]$rows.Add($row)
            }
            $rd.Close()
            $entry.rows = $rows
        }
        else {
            $entry.affected = $cmd.ExecuteNonQuery()
        }
        if ($null -ne $step.PSObject.Properties['attendu']) {
            $lu = $null
            if ($coll -eq "verdict") { $lu = $entry.value }
            elseif ($coll -eq "rows") { $lu = @($entry.rows).Count }
            else { $lu = $entry.affected }
            if ([string]$lu -ne [string][int64]$step.attendu) {
                throw ("W279: REFUS -- etape '" + [string]$step.label + "' : " + [string]$lu + " lu, " + [string]$step.attendu + " attendu")
            }
        }
        [void]$results.Add($entry)
    }
    if ([string]$plan.mode -eq "commit") { $tx.Commit(); $mode = "commit" }
    else { $tx.Rollback(); $mode = "rollback" }
    $json = (@{ ok = $true; mode = $mode; results = $results } | ConvertTo-Json -Depth 12 -Compress)
    [System.IO.File]::WriteAllText($env:W279_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
}
catch {
    $msg = $_.Exception.Message
    if ($null -ne $tx) { try { $tx.Rollback() } catch { } }
    $json = (@{ ok = $false; error = $msg } | ConvertTo-Json -Compress)
    [System.IO.File]::WriteAllText($env:W279_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
    exit 2
}
finally { $conn.Close() }
"""


# ------------------------------------------------------------------ bas niveau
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


LOTS_LECTURE = (SQL_ETAT, SQL_LECTURE)   # les SEULS textes que l'outil envoie au lecteur (liste fermee)


def verifie_lot_select(lot):
    """Refus AVANT la base : un lot de lecture est un SELECT seul (ou un WITH ... SELECT), sans mot d'ecriture."""
    if not re.match(r"(?is)^\(*\s*(SELECT|WITH)\b", lot):
        raise SystemExit("REFUS: un lot n'est pas un SELECT seul")
    if _MOTS_ECRITURE.search(lot):
        raise SystemExit("REFUS: mot d'ecriture dans un lot de lecture")


def verifie_select_seuls(sql):
    """Refus AVANT la base : le texte doit etre l'un des lots constants de l'outil (liste fermee,
    comme les trois formes d'ecriture), ET chacun de ses lots n'est qu'un SELECT sans mot d'ecriture."""
    if sql not in LOTS_LECTURE:
        raise SystemExit("REFUS: lot de lecture hors des %d lots constants de l'outil" % len(LOTS_LECTURE))
    hors = re.sub(r"N?'(?:[^']|'')*'", "''", sql)
    lots = [s.strip() for s in hors.split(";") if s.strip()]
    if not lots:
        raise SystemExit("REFUS: lot vide")
    for lot in lots:
        verifie_lot_select(lot)


def run_select(cs, sql):
    verifie_select_seuls(sql)
    with tempfile.TemporaryDirectory(prefix="w279-lec-") as tmp:
        sql_file = pathlib.Path(tmp) / "q.sql"
        out_file = pathlib.Path(tmp) / "out.json"
        sql_file.write_text(sql, encoding="utf-8")
        env = os.environ.copy()
        env.update(W279_CS=cs, W279_SQL_FILE=str(sql_file), W279_OUT=str(out_file))
        proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_LECTEUR],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if proc.returncode != 0 or not out_file.exists():
            raise SystemExit("LECTURE ECHOUEE: " + masque((proc.stderr or proc.stdout)[:800], cs))
        data = json.loads(out_file.read_text(encoding="utf-8-sig"))
        return data["results"]


def verifie_forme_etapes(steps):
    """Refus AVANT la base : une etape est l'une des TROIS formes admises (l'UPDATE de la seule
    colonne `Url`, sa forme horodatee, le comptage), et aucune valeur n'est interpolee dans le SQL
    (elles passent par des parametres)."""
    for s in steps:
        if s["sql"] not in (SQL_UPDATE, SQL_UPDATE_HORODATE, SQL_COMPTE):
            raise SystemExit("REFUS: etape hors des trois formes admises: " + s["label"])
        if "'" in s["sql"] or '"' in s["sql"]:
            raise SystemExit("REFUS: litteral dans une etape d'ecriture (%s)" % s["label"])
        for v in (s.get("params") or {}).values():
            if v is not None and len(str(v)) >= 4 and str(v) in s["sql"]:
                raise SystemExit("REFUS: une valeur est interpolee dans le SQL (etape %s)" % s["label"])


def run_ecriture(cs, mode, steps):
    """Joue les etapes dans UNE transaction ; `mode` = rollback | commit."""
    verifie_forme_etapes(steps)
    plan = {"mode": mode, "steps": steps}
    with tempfile.TemporaryDirectory(prefix="w279-ecr-") as tmp:
        plan_file = pathlib.Path(tmp) / "plan.json"
        out_file = pathlib.Path(tmp) / "out.json"
        plan_file.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        env = os.environ.copy()
        env.update(W279_CS=cs, W279_PLAN=str(plan_file), W279_OUT=str(out_file))
        proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_ECRIVAIN],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if out_file.exists():
            data = json.loads(out_file.read_text(encoding="utf-8-sig"))
            if not data.get("ok"):
                raise SystemExit("ECRITURE ANNULEE: " + masque(str(data.get("error"))[:1200], cs))
            return data
        raise SystemExit("ECRITURE ECHOUEE (rc=%s): %s"
                         % (proc.returncode, masque(((proc.stderr or "") + (proc.stdout or ""))[:1200], cs)))


# ------------------------------------------------------------------ empreinte, horloge, siege
def empreinte(texte):
    """sha256 du texte, fins de ligne ramenees a LF : celle du BLOB sous git."""
    return hashlib.sha256(texte.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def empreinte_outil():
    if SOURCE is not None:
        return empreinte(SOURCE)
    return empreinte(pathlib.Path(__file__).read_text(encoding="utf-8"))


def maintenant():
    return datetime.datetime.now(datetime.timezone.utc)


def hote():
    return socket.gethostname().strip().lower()


def dans_fenetre(heure):
    return FENETRE[0] <= heure < FENETRE[1]


# ------------------------------------------------------------------ gardes
def garde_autorisation(doc, blob):
    """Rend la liste des ecarts ; vide = l'autorisation cite ce feu vert et CET outil."""
    if not isinstance(doc, dict):
        return ["autorisation : objet JSON attendu, %s" % ("absent" if doc is None else "lu : %r" % (doc,))]
    ecarts = []
    if doc.get("lane") != LANE:
        ecarts.append("autorisation.lane: %r lu, %r attendu" % (doc.get("lane"), LANE))
    if not _RE_FEU_VERT.match(doc.get("feu_vert") or ""):
        ecarts.append("autorisation.feu_vert : adresse d'un commentaire de l'issue attendue")
    if doc.get("par") != "ai-01":
        ecarts.append("autorisation.par: %r lu, 'ai-01' attendu" % (doc.get("par"),))
    if doc.get("blob") != blob:
        ecarts.append("autorisation.blob : l'empreinte nommee par le feu vert n'est pas celle de l'outil execute")
    return ecarts


def charger_autorisation(valeur):
    if not valeur:
        return None
    try:
        if valeur.startswith("@"):
            valeur = pathlib.Path(valeur[1:]).read_text(encoding="utf-8-sig")
        return json.loads(valeur)
    except (OSError, ValueError) as e:
        return {"erreur": str(e)[:120]}


def garde_journal(chemin):
    """La trace de pose : un fichier nommé, a creer, hors de tout depot git. Que le dossier existe
    et que le fichier s'ecrive n'est pas suppose : c'est la reservation, AVANT la transaction,
    qui le prouve (voir reserve_journal)."""
    if not chemin:
        return ["--journal absent : aucune trace de pose ecrite"]
    p = pathlib.Path(chemin)
    if p.exists():
        return ["journal deja present : %s n'est pas ecrase" % p.name]
    if any((a / ".git").exists() for a in p.resolve().parents):
        return ["journal dans un depot git : %s" % p.name]
    return []


def gardes_production(args):
    """Gardes SANS base d'une ecriture commitee sur le site servi."""
    ecarts = []
    if not args.go:
        ecarts.append("--go absent")
    if args.lane != LANE:
        ecarts.append("--lane %r : seule la lane %r pose" % (args.lane, LANE))
    if hote() != args.lane:
        ecarts.append("siege %r : la pose se fait depuis %r" % (hote(), args.lane))
    horloge = maintenant()
    if not dans_fenetre(horloge.hour):
        ecarts.append("hors fenetre %02d:00-%02d:00Z (%s)" % (FENETRE[0], FENETRE[1], horloge.strftime("%Y-%m-%d %H:%M:%SZ")))
    ecarts += garde_autorisation(charger_autorisation(args.autorisation), empreinte_outil())
    lue = os.path.getsize(args.config)
    if args.webconfig_size is None or lue != args.webconfig_size:
        ecarts.append("web.config servi : %d o lus, %s epinglees (--webconfig-size)" % (lue, args.webconfig_size))
    ecarts += garde_journal(args.journal)
    return ecarts


# ------------------------------------------------------------------ etat de la ligne
IDENTITE = (("TabID", str(TAB)), ("PortalID", str(PORTAL)), ("TabName", NOM),
            ("UniqueId", GUID), ("IsDeleted", "False"), ("CultureCode", None))


def qualifie(lignes, source, cible):
    """'avant' | 'apres' | 'deroge' + les motifs ; la ligne doit etre LA ligne de l'onglet."""
    if len(lignes) != 1:
        return "deroge", ["lignes lues: %d, 1 attendue" % len(lignes)]
    r = lignes[0]
    ecarts = []
    for cle, attendu in IDENTITE:
        lu = r.get(cle)
        if attendu is None:
            if lu is not None:
                ecarts.append("%s: %r lu, NULL attendu" % (cle, lu))
        elif (lu or "").lower() != attendu.lower():
            ecarts.append("%s: %r lu, %r attendu" % (cle, lu, attendu))
    if ecarts:
        return "deroge", ecarts
    url = r.get("Url")
    if url == source:
        return "avant", []
    if url == cible:
        return "apres", []
    return "deroge", ["Url: %r lu" % url]


def lire_etat(cs):
    return run_select(cs, SQL_ETAT)[0]


def exige_avant(lignes, source, cible):
    """La ligne lue doit etre LA ligne de l'onglet, portant encore `source`."""
    etat, motifs = qualifie(lignes, source, cible)
    if etat != "avant":
        raise SystemExit("REFUS: la ligne est « %s » ; ce geste exige qu'elle porte encore %s%s"
                         % (etat, source, " (" + " ; ".join(motifs) + ")" if motifs else ""))


def params_identite():
    return {"@tab": str(TAB), "@guid": GUID, "@supprime": "0"}


def plan(source, cible, horodater=False, simuler_ecart=False):
    """Les etapes d'UN changement d'URL, dans l'ordre ou le harnais les joue."""
    sql_update = SQL_UPDATE_HORODATE if horodater else SQL_UPDATE
    params = {**params_identite(), "@cible": cible, "@source": source}
    if horodater:
        params["@modificateur"] = str(MODIFICATEUR)
    compte_cible = {**params_identite(), "@valeur": cible}
    compte_source = {**params_identite(), "@valeur": source}
    steps = [
        {"label": "remplace", "collect": "affected", "attendu": 1, "sql": sql_update, "params": params},
        {"label": "relit-cible", "collect": "verdict", "attendu": 1, "sql": SQL_COMPTE, "params": compte_cible},
        {"label": "controle-inverse", "collect": "affected", "attendu": 0, "sql": sql_update, "params": params},
        {"label": "relit-residu", "collect": "verdict", "attendu": 0, "sql": SQL_COMPTE, "params": compte_source},
    ]
    if simuler_ecart:
        steps.append({"label": "simu-ecart", "collect": "verdict", "attendu": 1, "sql": SQL_COMPTE,
                      "params": {**params_identite(), "@valeur": "w279-valeur-jamais-ecrite"}})
    return steps


def verifie_resultats(steps, data):
    """Relit les nombres du harnais cote Python : le harnais a deja annule sur ecart. Une entree par
    etape et dans l'ordre : un resultat tronque, allonge ou desordonne est un ecart."""
    entrees = data.get("results")
    if not isinstance(entrees, list) or len(entrees) != len(steps):
        return ["resultats du harnais : %s entree(s) lue(s), %d attendue(s)"
                % (len(entrees) if isinstance(entrees, list) else repr(entrees)[:40], len(steps))]
    ecarts = []
    for s, entree in zip(steps, entrees):
        if not isinstance(entree, dict) or entree.get("label") != s["label"]:
            ecarts.append("etape %s : entree %r lue" % (s["label"], entree.get("label") if isinstance(entree, dict) else entree))
            continue
        if "attendu" not in s:
            continue
        if entree["collect"] == "verdict":
            lu = entree.get("value")
        elif entree["collect"] == "rows":
            lu = len(entree.get("rows") or [])
        else:
            lu = entree.get("affected")
        if lu is None or int(lu) != s["attendu"]:
            ecarts.append("etape %s: %r lu, %d attendu" % (s["label"], lu, s["attendu"]))
    return ecarts


def _ouvrir(chemin, mode):
    """Le seul point d'ouverture des fichiers du journal (le banc y branche un echec simule)."""
    return open(chemin, mode, encoding="utf-8")


ETAT_RESERVE = ("RESERVE avant la transaction : tant que « verdict » lit RESERVE, la pose a pu etre jouee ou non ; "
                "relire la ligne (mode lecture) avant toute decision, ne pas rejouer a l'aveugle")


def reserve_journal(chemin, contenu):
    """Cree le journal AVANT la transaction, en creation exclusive : c'est la seule preuve, avant
    d'ecrire dans la base, que le dossier existe et que le fichier s'ecrit. Un echec ici est un
    REFUS sans aucune ecriture, ni sur le site ni dans le journal."""
    p = pathlib.Path(chemin)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with _ouvrir(str(p), "x") as f:
            json.dump(dict(contenu, verdict="RESERVE", a_lire=ETAT_RESERVE), f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
    except FileExistsError:
        if p.exists():
            raise SystemExit("REFUS: le journal existe deja (%s), rien n'a ete ecrit" % p.name)
        raise SystemExit("REFUS: journal non inscriptible, rien n'a ete ecrit (dossier impossible : %s)" % p.parent.name)
    except (OSError, ValueError) as e:
        raise SystemExit("REFUS: journal non inscriptible, rien n'a ete ecrit (%s : %s)" % (type(e).__name__, e))
    return p


def complete_journal(chemin, contenu):
    """Reecrit le journal RESERVE (jamais un autre fichier : `r+` ne cree rien)."""
    with _ouvrir(chemin, "r+") as f:
        f.seek(0)
        f.truncate()
        json.dump(contenu, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())


# ------------------------------------------------------------------ temoin HTTP
class _SansRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener()
_OPENER_SANS = urllib.request.build_opener(_SansRedirection)


def http(url, suivre=True, methode="GET"):
    """(code, entetes en minuscules, corps, url finale). Une redirection non suivie est un code 3xx."""
    req = urllib.request.Request(url, method=methode,
                                 headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    ouvre = _OPENER if suivre else _OPENER_SANS
    try:
        with ouvre.open(req, timeout=40) as r:
            return int(r.status), {k.lower(): v for k, v in r.headers.items()}, r.read(), r.geturl()
    except urllib.error.HTTPError as e:
        return int(e.code), {k.lower(): v for k, v in e.headers.items()}, e.read()[:200000], url


def libelle(texte):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", texte)).split())


def temoin(lire, base=BASE):
    """Le releve servi ; `lire(url, suivre, methode)` rend ce que rend `http`."""
    pages = []
    for lg in LANGS:
        url = base + "/" + PREFIXE.get(lg, lg).strip("/")
        code, _ent, corps, finale = lire(url, True)
        page = corps.decode("utf-8", "replace")
        n_avant = n_apres = n_autre = 0
        libelles = set()
        for attrs, texte in _RE_ANCRE.findall(page):
            m = _RE_HREF.search(attrs)
            href = html.unescape(m.group(2)) if m else ""
            if href == AVANT:
                n_avant += 1
            elif href == APRES:
                n_apres += 1
            else:
                n_autre += 1
            libelles.add(libelle(texte))
        if code != 200:
            etat = "erreur"
        elif n_avant + n_apres + n_autre == 0:
            etat = "absent"
        elif n_avant and not n_apres and not n_autre:
            etat = "avant"
        elif n_apres and not n_avant and not n_autre:
            etat = "apres"
        else:
            etat = "mixte"
        pages.append({"langue": lg, "url": url, "code": code, "avant": n_avant, "apres": n_apres,
                      "autres": n_autre, "libelles": sorted(libelles), "etat": etat, "finale": finale})
    code, ent, _corps, _url = lire(base + CHEMIN, False)
    loc = ent.get("location", "")
    chemin = {"url": base + CHEMIN, "code": code, "location": loc,
              "etat": "avant" if loc == AVANT else "apres" if loc == APRES else "autre"}
    code, ent, corps, _url = lire(APRES, True)
    m = _RE_TITRE.search(corps.decode("utf-8", "replace"))
    cible = {"url": APRES, "code": code, "type": ent.get("content-type", ""), "octets": len(corps),
             "titre": libelle(m.group(1))[:120] if m else ""}
    copies = []
    for chemin_owl in COPIES:
        code, _ent, _corps, _url = lire(base + chemin_owl, True, "HEAD")
        copies.append({"url": base + chemin_owl, "chemin": chemin_owl, "code": code})
    etats = [p["etat"] for p in pages]
    if etats == ["apres"] * len(LANGS) and chemin["etat"] == "apres":
        bascule = "apres"
    elif etats == ["avant"] * len(LANGS) and chemin["etat"] == "avant":
        bascule = "avant"
    else:
        bascule = "partiel"
    return {"pages": pages, "chemin": chemin, "cible": cible, "copies": copies, "bascule": bascule}


def imprime_temoin(t):
    print("TEMOIN W279 -- %d pages d'accueil, chemin de l'onglet, cible, copies .owl" % len(t["pages"]))
    for p in t["pages"]:
        print("  %-3s code=%s ancres=%d avant=%d apres=%d autres=%d etat=%s | %s"
              % (p["langue"], p["code"], p["avant"] + p["apres"] + p["autres"], p["avant"], p["apres"],
                 p["autres"], p["etat"], " / ".join(p["libelles"])))
    c = t["chemin"]
    print("  chemin %s : %s -> %s (%s)" % (CHEMIN, c["code"], c["location"] or "(pas de Location)", c["etat"]))
    b = t["cible"]
    print("  cible %s : %s %s %d o | titre : %s" % (APRES, b["code"], b["type"], b["octets"], b["titre"]))
    print("  copies .owl : " + " | ".join("%s : %s" % (x["chemin"], x["code"]) for x in t["copies"]))
    par = {}
    for p in t["pages"]:
        par[p["etat"]] = par.get(p["etat"], 0) + 1
    print("BASCULE: %s (%s ; chemin %s)" % (t["bascule"], ", ".join("%s=%d" % kv for kv in sorted(par.items())), c["etat"]))


# ------------------------------------------------------------------ modes
def mode_lecture(cs):
    res = run_select(cs, SQL_LECTURE)
    etat, motifs = qualifie(res[0], AVANT, APRES)
    print("ONGLET : etat=%s (%s)" % (etat, " ; ".join(motifs) if motifs else "ligne unique, identite conforme"))
    for cle, val in res[0][0].items() if res[0] else []:
        print("  %-20s %r" % (cle, val))
    print("AUTRES ONGLETS A URL .owl : %d" % len(res[1]))
    for r in res[1]:
        print("  TabID=%s %s -> %s" % (r["TabID"], r["TabName"], r["Url"]))
    perf = res[2][0]["SettingValue"] if res[2] else "?"
    try:
        delai = 20 * int(perf)
    except ValueError:
        delai = None
    print("CACHE D'ONGLETS : PerformanceSetting=%s -> delai DNN %s min (constante TabCacheTimeOut=20 x reglage ; regle lue dans la source publique de DNN)"
          % (perf, delai if delai is not None else "?"))


def mode_blanc(cs, args, source, cible):
    exige_avant(lire_etat(cs), source, cible)
    steps = plan(source, cible, args.horodater, args.simuler_ecart)
    print("BLANC W279 -- transaction ROLLBACK, %d etapes" % len(steps))
    for s in steps:
        print("  %-17s %-8s attendu=%s" % (s["label"], s["collect"], s.get("attendu")))
    annulee = None
    try:
        data = run_ecriture(cs, "rollback", steps)
    except SystemExit as e:
        annulee = str(e)
    if args.simuler_ecart:
        if annulee is None or "simu-ecart" not in annulee:
            raise SystemExit("GARDE INERTE: l'etape fausse n'a pas annule la transaction (%r)" % annulee)
        print("  garde d'ecart : JOUE -- %s" % annulee.replace("\n", " ")[:200])
    else:
        if annulee is not None:
            raise SystemExit(annulee)
        ecarts = verifie_resultats(steps, data)
        if ecarts or data.get("mode") != "rollback":
            raise SystemExit("ECART APRES LA TRANSACTION: %s mode=%s" % (" ; ".join(ecarts), data.get("mode")))
        print("  transaction : %s ; nombres lus : %s" % (
            data["mode"], " ".join("%s=%s" % (e["label"], e.get("affected", e.get("value"))) for e in data["results"])))
    lignes2 = lire_etat(cs)
    etat2, motifs2 = qualifie(lignes2, source, cible)
    print("  relecture hors transaction : etat=%s" % etat2)
    if etat2 != "avant":
        raise SystemExit("ECRITURE RESIDUELLE: la ligne a change (%s)" % " ; ".join(motifs2))
    print("BLANC: OK")
    return 0


RETOUR_ARRIERE = "  retour arriere : python -I tools/2634-w279-repointe-menu-owl.py retour-arriere --appliquer ..."


def clot_pose(nom_mode, journal, chemin_journal, constatee, etat, motifs):
    """Verdict d'une transaction COMMITEE, et sa trace. Le verdict est calcule AVANT l'ecriture du
    journal et imprime meme si elle echoue : un journal qui ne s'ecrit plus ne cache jamais l'etat relu."""
    journal = dict(journal, verdict="constatee" if constatee else "NON CONSTATEE",
                   utc_fin=maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"), constatee=bool(constatee))
    journal.pop("a_lire", None)
    probleme = ""
    try:
        complete_journal(chemin_journal, journal)
    except (OSError, ValueError) as e:
        probleme = "%s : %s" % (type(e).__name__, str(e)[:200])
    if constatee:
        print("%s CONSTATE : %s -> %s (%s)" % (nom_mode.upper(), journal["source"], journal["cible"],
                                               journal.get("mode_harnais")))
    else:
        print("%s NON CONSTATE: etat=%s ; %s" % (nom_mode.upper(), etat, " ; ".join(str(m) for m in motifs)))
    if probleme:
        print("  JOURNAL INCOMPLET (%s) : etat relu = %s ; garder cette sortie" % (probleme, etat))
    else:
        print("  journal : %s" % pathlib.Path(chemin_journal).name)
    if not constatee or probleme:
        print(RETOUR_ARRIERE)
    if constatee and not probleme:
        print("  cache de l'application non vide par cet outil : le menu servi suit a l'expiration du cache d'onglets ou au recyclage suivant")
        print("  temoin : python -I tools/2634-w279-repointe-menu-owl.py temoin")
    return 1 if (not constatee or probleme) else 0


def mode_pose(cs, args, source, cible, nom_mode):
    ecarts = gardes_production(args)
    if ecarts:
        raise SystemExit("REFUS: " + " ; ".join(ecarts))
    lignes = lire_etat(cs)
    if qualifie(lignes, source, cible)[0] == "apres":
        print("DEJA POSE: rien a faire (Url = %s)" % cible)
        return 0
    exige_avant(lignes, source, cible)
    steps = plan(source, cible, args.horodater)
    journal = {"mode": nom_mode, "utc": maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"),
               "hote": hote(), "empreinte_outil": empreinte_outil(),
               "horodater": bool(args.horodater), "source": source, "cible": cible,
               "autorisation": charger_autorisation(args.autorisation),
               "avant": lignes[0] if len(lignes) == 1 else lignes}
    reserve_journal(args.journal, journal)   # creation exclusive AVANT la base : inscriptible, ou REFUS sans rien ecrire
    try:
        data = run_ecriture(cs, "commit", steps)
    except SystemExit as e:
        # Le harnais n'a pas rendu de resultat. Ne pas SUPPOSER que rien n'a ete ecrit : relire.
        try:
            relues = lire_etat(cs)
        except SystemExit as e2:
            print("ETAT NON RELU apres un echec du harnais (%s) : %s" % (str(e)[:200], str(e2)[:200]))
            print("  journal reserve conserve : %s -- relire la ligne (mode lecture) avant toute nouvelle tentative"
                  % pathlib.Path(args.journal).name)
            raise
        etat_lu, motifs_lu = qualifie(relues, source, cible)
        if etat_lu != "apres":
            # La ligne ne porte pas la cible : notre UPDATE n'est pas visible (inchangee, ou changee par un autre).
            try:
                os.remove(args.journal)   # rien n'a ete ecrit par nous : pas de trace a garder
            except OSError as e3:
                print("RESERVATION NON RETIREE (%s) : %s -- %s" % (type(e3).__name__, e3, pathlib.Path(args.journal).name))
            raise
        journal.update(apres=relues[0] if len(relues) == 1 else relues, erreur=str(e)[:600])
        return clot_pose(nom_mode, journal, args.journal, False, etat_lu, ["echec du harnais : " + str(e)[:300]] + motifs_lu)
    # Ici le harnais a rendu sa reponse apres son COMMIT : plus rien ne sort sans verdict ni trace.
    lignes2 = None
    try:
        ecarts = verifie_resultats(steps, data)
        lignes2 = lire_etat(cs)
        etat2, motifs2 = qualifie(lignes2, source, cible)
    except (SystemExit, Exception) as e:   # verdict obligatoire apres un commit
        ecarts, etat2, motifs2 = ["verdict non calculable : %s" % str(e)[:300]], "inconnu", []
    journal.update(etapes=data.get("results"), mode_harnais=data.get("mode"),
                   apres=(lignes2[0] if len(lignes2) == 1 else lignes2) if lignes2 is not None else None)
    constatee = not ecarts and data.get("mode") == "commit" and etat2 == "apres"
    return clot_pose(nom_mode, journal, args.journal, constatee, etat2, ecarts + motifs2)


def imprime_plan(source, cible, horodater):
    print("PLAN : %s -> %s%s" % (source, cible, " (horodate)" if horodater else ""))
    for s in plan(source, cible, horodater):
        print("  %-17s %-8s attendu=%s | %s | %s" % (s["label"], s["collect"], s.get("attendu"), s["sql"],
                                                    " ".join("%s=%s" % kv for kv in sorted((s.get("params") or {}).items()))))


# ------------------------------------------------------------------ auto-test hors ligne
def selftest():
    total = [0]
    ok = [0]

    def verifie(nom, condition):
        total[0] += 1
        if condition:
            ok[0] += 1
        else:
            print("  ECART: " + nom)

    verifie("constantes", TAB == 171 and PORTAL == 1 and _RE_GUID.match(GUID) and GUID.islower()
            and AVANT.startswith("http://") and APRES.startswith("https://") and FENETRE == (0, 5)
            and _RE_URL.match(AVANT) and _RE_URL.match(APRES) and len(LANGS) == 8 and PREFIXE == {"fr": ""})
    verifie("lots de lecture acceptes", _accepte(verifie_select_seuls, SQL_ETAT, SQL_LECTURE))
    for lot in ("SELECT 1; UPDATE dbo.Tabs SET Url = 'x'", "DELETE FROM dbo.Tabs", "SELECT 1; TRUNCATE TABLE t",
                "SELECT 1; DROP TABLE dbo.Tabs"):
        try:
            verifie_select_seuls(lot)
            verifie("garde SELECT-seuls inerte sur: " + lot, False)
        except SystemExit as e:
            verifie("refus vu: " + lot, "REFUS" in str(e))
    steps = plan(AVANT, APRES)
    verifie("plan : 4 etapes dans l'ordre", [s["label"] for s in steps] == ["remplace", "relit-cible", "controle-inverse", "relit-residu"]
            and [s["attendu"] for s in steps] == [1, 1, 0, 0] and [s["collect"] for s in steps] == ["affected", "verdict", "affected", "verdict"])
    verifie("plan : valeurs en parametres seulement",
            all(AVANT not in s["sql"] and APRES not in s["sql"] for s in steps)
            and all(set(re.findall(r"@\w+", s["sql"])) == set(s["params"]) for s in steps))
    verifie("plan : une seule colonne ecrite", all(re.match(r"^UPDATE dbo\.Tabs SET Url = @cible WHERE", s["sql"]) for s in steps
                                                   if s["collect"] == "affected"))
    verifie("plan : garde de source dans l'UPDATE", all(" AND Url = @source" in s["sql"] for s in steps if s["collect"] == "affected"))
    verifie("plan : horodatage en option, absent par defaut",
            "LastModifiedOnDate" not in steps[0]["sql"] and "LastModifiedOnDate = GETDATE()" in plan(AVANT, APRES, True)[0]["sql"]
            and "@modificateur" in plan(AVANT, APRES, True)[0]["params"] and "@modificateur" not in steps[0]["params"])
    verifie("plan : ecart simule en 5e etape seulement", len(plan(AVANT, APRES, False, True)) == 5 and "simu-ecart" not in json.dumps(steps))
    verifie("etapes : formes acceptees",
            _accepte(verifie_forme_etapes, steps + plan(AVANT, APRES, True) + plan(AVANT, APRES, False, True)))
    for mauvaise in ({"label": "x", "collect": "affected", "sql": "DELETE FROM dbo.Tabs"},
                     {"label": "x", "collect": "affected", "sql": "UPDATE dbo.Tabs SET TabName = @cible WHERE TabID = @tab"},
                     {"label": "x", "collect": "affected", "sql": "SELECT Url FROM dbo.Tabs WHERE TabID = @tab"},
                     {"label": "x", "collect": "affected", "sql": SQL_UPDATE + " AND '" + AVANT + "' <> ''"},
                     {"label": "x", "collect": "affected", "sql": SQL_UPDATE.replace("@cible", "'" + APRES + "'")}):
        try:
            verifie_forme_etapes([mauvaise])
            verifie("etapes : forme refusee -- " + mauvaise["sql"][:48], False)
        except SystemExit as e:
            verifie("etapes : forme refusee -- " + mauvaise["sql"][:48], "REFUS" in str(e))
    texte = "a\r\nb\nC"
    verifie("empreinte : CRLF et LF donnent la meme valeur", empreinte(texte) == empreinte("a\nb\nC")
            and _RE_SHA.match(empreinte(texte)))
    ref = {"TabID": "171", "PortalID": "1", "TabName": NOM, "Url": AVANT, "CultureCode": None,
           "IsDeleted": "False", "UniqueId": GUID, "LastModifiedOnDate": "02/14/2024 13:40:42"}
    verifie("qualifie : avant", qualifie([ref], AVANT, APRES) == ("avant", []))
    verifie("qualifie : apres", qualifie([dict(ref, Url=APRES)], AVANT, APRES) == ("apres", []))
    for cle, valeur in (("TabID", "172"), ("PortalID", "2"), ("TabName", "Autre"), ("UniqueId", GUID.upper() + "0"),
                        ("IsDeleted", "True"), ("CultureCode", "fr-FR"), ("Url", APRES + "x")):
        etat, motifs = qualifie([dict(ref, **{cle: valeur})], AVANT, APRES)
        verifie("qualifie : deroge si %s change" % cle, etat == "deroge" and len(motifs) == 1)
    verifie("qualifie : ligne absente ou double", qualifie([], AVANT, APRES)[0] == "deroge" and qualifie([ref, ref], AVANT, APRES)[0] == "deroge")
    blob = empreinte(texte)
    bon = {"lane": LANE, "feu_vert": "https://github.com/ArgumentumGames/Argumentum/issues/2634#issuecomment-1", "par": "ai-01", "blob": blob}
    verifie("autorisation : acceptee", garde_autorisation(bon, blob) == [])
    for cas in (None, "texte", {}, dict(bon, lane="autre"), dict(bon, feu_vert="https://example.com/x"),
                dict(bon, par="web2"), dict(bon, blob="0" * 64), {"erreur": "fichier absent"}):
        verifie("autorisation : refusee %r" % (cas,), len(garde_autorisation(cas, blob)) >= 1)
    verifie("fenetre : bornes", dans_fenetre(0) and dans_fenetre(4) and not dans_fenetre(5) and not dans_fenetre(23))
    verifie("harnais : le COMMIT n'est joue que sur le mode commit",
            PS_ECRIVAIN.count("$tx.Commit()") == 1
            and re.search(r'if \(\[string\]\$plan\.mode -eq "commit"\) \{ \$tx\.Commit\(\); \$mode = "commit" \}', PS_ECRIVAIN) is not None
            and re.search(r'\$tx\.Rollback\(\); \$mode = "rollback"', PS_ECRIVAIN) is not None)
    verifie("harnais : le lecteur ouvre une transaction READ UNCOMMITTED toujours annulee",
            "IsolationLevel]::ReadUncommitted)" in PS_LECTEUR
            and PS_LECTEUR.count("$tx.Rollback()") == 1 and "Commit()" not in PS_LECTEUR)
    verifie("harnais : l'ecrivain annule dans le catch et sur le mode non-commit",
            PS_ECRIVAIN.count("$tx.Rollback()") == 2 and "catch {" in PS_ECRIVAIN)
    for lot in ("SELECT Url INTO dbo.Copie FROM dbo.Tabs",
                "WITH l AS (SELECT Url FROM dbo.Tabs) SELECT * INTO dbo.Copie FROM l",
                "SELECT * FROM OPENQUERY(lnk, N'SELECT 1')",
                "SELECT * FROM OPENROWSET(BULK N'x', SINGLE_BLOB) AS f",
                "SELECT 1; SHUTDOWN", "WITH x AS (DELETE FROM dbo.Tabs) SELECT * FROM x"):
        try:
            verifie_lot_select(lot)
            verifie("lot de lecture refuse: " + lot[:46], False)
        except SystemExit as e:
            verifie("lot de lecture refuse: " + lot[:46], "REFUS" in str(e))
    verifie("lots de lecture : liste fermee", _accepte(verifie_select_seuls, SQL_ETAT, SQL_LECTURE)
            and not _accepte(verifie_select_seuls, "SELECT * FROM dbo.Tabs"))
    _bons = [{"label": s["label"], "collect": s["collect"], "affected": s["attendu"], "value": str(s["attendu"])}
             for s in steps]
    verifie("resultats : une entree par etape, dans l'ordre",
            verifie_resultats(steps, {"results": _bons}) == []
            and verifie_resultats(steps, {"results": []}) != []
            and verifie_resultats(steps, {"results": _bons[:3]}) != []
            and verifie_resultats(steps, {"results": [dict(e, label="autre") for e in _bons]}) != [])
    with tempfile.TemporaryDirectory(prefix="w279-st-") as d:
        depot = os.path.join(d, "depot")
        os.makedirs(os.path.join(depot, ".git"))
        verifie("journal : refuse absent, present, en depot ; accepte ailleurs",
                len(garde_journal(None)) == 1 and garde_journal(os.path.join(d, "a.json")) == []
                and len(garde_journal(d)) == 1 and len(garde_journal(os.path.join(depot, "b.json"))) == 1)
        jr = os.path.join(d, "sous", "pose.json")
        reserve_journal(jr, {"mode": "pose", "source": AVANT, "cible": APRES})
        with open(jr, encoding="utf-8") as f:
            _reserve = json.load(f)
        verifie("journal : reserve AVANT la transaction, en creation exclusive",
                _reserve.get("verdict") == "RESERVE" and _reserve.get("source") == AVANT and "apres" not in _reserve)
        try:
            reserve_journal(jr, {"mode": "pose"})
            verifie("journal : reserve refuse un fichier existant", False)
        except SystemExit as e:
            verifie("journal : reserve refuse un fichier existant", "REFUS" in str(e))
        complete_journal(jr, {"mode": "pose", "verdict": "constatee", "apres": {"Url": APRES}})
        with open(jr, encoding="utf-8") as f:
            _fini = json.load(f)
        verifie("journal : complete reecrit le fichier reserve", _fini.get("verdict") == "constatee" and _fini["apres"]["Url"] == APRES)
        _bloque = os.path.join(d, "un-fichier")
        with open(_bloque, "w", encoding="utf-8") as f:
            f.write("x")
        try:
            reserve_journal(os.path.join(_bloque, "pose.json"), {"mode": "pose"})
            verifie("journal : dossier impossible -> REFUS avant toute ecriture", False)
        except SystemExit as e:
            verifie("journal : dossier impossible -> REFUS avant toute ecriture",
                    "REFUS" in str(e) and "non inscriptible" in str(e))

    def page(href, libelle, fois=2):
        return ("<li class=\"nav-item nav-171 last inactive\">\n <a class=\"dropdown-item\" target='_self' "
                "href='%s'>%s</a>\n </li>" % (href, libelle)) * fois

    def table_etat(href, location):
        t = {BASE + "/" + PREFIXE.get(lg, lg): (200, {}, page(href, "libelle-%s" % lg).encode("utf-8")) for lg in LANGS}
        t[BASE + CHEMIN] = (302, {"location": location}, b"")
        t[APRES] = (200, {"content-type": "text/html; charset=utf-8"},
                    "<html><head><title>T — OWL</title></head></html>".encode("utf-8"))
        for c in COPIES:
            t[BASE + c] = (200, {}, b"")
        return t

    def lecture_de(t):
        def lire(url, suivre=True, methode="GET"):
            if methode not in ("GET", "HEAD") or url not in t:
                raise AssertionError("URL non prevue : %s" % url)
            code, ent, corps = t[url]
            return code, dict(ent), corps if methode == "GET" else b"", url
        return lire

    t = temoin(lecture_de(table_etat(AVANT, AVANT)))
    verifie("temoin : avant, 8 pages a 2 ancres, chemin avant",
            t["bascule"] == "avant" and [p["etat"] for p in t["pages"]] == ["avant"] * 8
            and [p["avant"] for p in t["pages"]] == [2] * 8 and t["chemin"]["etat"] == "avant")
    verifie("temoin : libelles lus et titre de la cible",
            [p["libelles"] for p in t["pages"]] == [["libelle-%s" % lg] for lg in LANGS] and t["cible"]["titre"] == "T — OWL")
    t = temoin(lecture_de(table_etat(APRES, APRES)))
    verifie("temoin : apres, 8 pages a 2 ancres, chemin apres", t["bascule"] == "apres" and [p["apres"] for p in t["pages"]] == [2] * 8)
    t = temoin(lecture_de(table_etat(APRES, AVANT)))
    verifie("temoin : chemin encore a l ancienne adresse = partiel", t["bascule"] == "partiel")
    mixte = table_etat(APRES, APRES)
    mixte[BASE + "/en"] = (200, {}, (page(APRES, "a") + page(AVANT, "b")).encode("utf-8"))
    verifie("temoin : une page mixte = mixte, partiel", (lambda u: u["pages"][1]["etat"] == "mixte" and u["bascule"] == "partiel")(temoin(lecture_de(mixte))))
    for nom, code, corps in (("absent", 200, b"<nav><ul></ul></nav>"), ("erreur", 500, b""), ("autre-cible", 200, page("https://example.org/x", "c").encode("utf-8"))):
        u = table_etat(APRES, APRES)
        u[BASE + "/ru"] = (code, {}, corps)
        r = temoin(lecture_de(u))
        verifie("temoin : page %s vue, partiel" % nom, r["pages"][2]["etat"] == {"absent": "absent", "erreur": "erreur", "autre-cible": "mixte"}[nom]
                and r["bascule"] == "partiel")
    return total, ok


def _accepte(garde, *lots):
    """Vrai si la garde accepte chaque lot sans lever."""
    for lot in lots:
        try:
            garde(lot)
        except SystemExit:
            return False
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description="W2-79 (#2634) : repointer l'onglet de menu nav-171 vers la page lisible de l'ontologie.")
    ap.add_argument("mode", choices=("selftest", "lecture", "temoin", "blanc", "pose", "retour-arriere"))
    ap.add_argument("--config", help="web.config servi : la chaine de connexion y est lue, jamais imprimee")
    ap.add_argument("--base-url", dest="base_url", default=BASE, help="racine servie (temoin)")
    ap.add_argument("--horodater", action="store_true",
                    help="ecrit aussi LastModifiedOnDate (et l'auteur -1, « le systeme ») ; par defaut : l'URL seule")
    ap.add_argument("--simuler-ecart", dest="simuler_ecart", action="store_true",
                    help="blanc : joint une etape fausse ; la transaction doit etre annulee par la garde")
    ap.add_argument("--go", action="store_true", help="autorise le lanceur a commiter (pose, retour-arriere --appliquer)")
    ap.add_argument("--autorisation", help="JSON (ou @fichier) : lane, feu_vert, par, blob de l'outil")
    ap.add_argument("--lane", default=LANE, help="siege attendu pour une ecriture commitee (defaut : %s)" % LANE)
    ap.add_argument("--webconfig-size", dest="webconfig_size", type=int, help="taille epinglee du web.config servi (octets)")
    ap.add_argument("--journal", help="fichier JSON de la pose, cree par elle, jamais ecrase")
    ap.add_argument("--appliquer", action="store_true", help="retour-arriere : EXECUTE (gardes de pose)")
    args = ap.parse_args(argv)
    if args.mode == "selftest":
        total, ok = selftest()
        print("SELFTEST W279: %d/%d OK" % (ok[0], total[0]))
        return 0 if ok[0] == total[0] else 1
    if args.mode == "temoin":
        imprime_temoin(temoin(http, args.base_url))
        return 0
    if not args.config:
        raise SystemExit("REFUS: --config <web.config servi> est requis pour %s" % args.mode)
    cs = lire_connection_string(args.config)
    if args.mode == "lecture":
        mode_lecture(cs)
        return 0
    if args.mode == "blanc":
        return mode_blanc(cs, args, AVANT, APRES)
    if args.mode == "pose":
        return mode_pose(cs, args, AVANT, APRES, "pose")
    imprime_plan(APRES, AVANT, args.horodater)
    if not args.appliquer:
        return mode_blanc(cs, args, APRES, AVANT)
    return mode_pose(cs, args, APRES, AVANT, "retour arriere")


if __name__ == "__main__":
    sys.exit(main())
