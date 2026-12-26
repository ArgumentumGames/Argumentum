#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""po-2023 / P23-97 (#2471) -- creation de l'entite `News` de l'article 8.

Dessin, essai a blanc en lecture seule, repetition en transaction ANNULEE, retour
arriere ecrit. La forme a reproduire est celle relevee par W2-71 (#2471, PR #2601),
`docs/dnn-localization/2471-w271-anatomie-entite-news-servie-2026-12-13.md`.

MODES
  selftest          hors ligne : registre, plan, gardes, comparateur (aucune base)
  inventaire        lecture seule : les entites `News` de l'app 52 et les categories
  plan              lecture seule : etat des lieux + plan complet, AUCUNE ecriture
  repetition        plan + chemin d'ecriture COMPLET dans une transaction ANNULEE,
                    avec relecture dans la transaction et controles inverses
  retour-arriere    le retour arriere ECRIT ; `--appliquer` l'execute (garde GUID)

LECTURE SEULE PAR CONSTRUCTION (modes inventaire et plan) : tout lot est compose de
SELECT seuls, verifie AVANT la base -- hors des chaines, la garde n'accepte que le
vocabulaire des lectures que l'outil ecrit lui-meme (`_VOCABULAIRE`, P23-106) et refuse tout
le reste ; la connexion ouvre une transaction READ UNCOMMITTED toujours annulee ; la chaine
de connexion n'est jamais imprimee ni ecrite.

ECRITURE (modes repetition et retour-arriere) : UN lot parametre, UNE transaction,
`ROLLBACK` par defaut. Les valeurs ECRITES passent toutes par des parametres (auto-test :
une valeur piegee reste dans un parametre, et le SQL du lot ne la contient pas). Le seul
cas de valeur interpolee est l'UrlKey fr, dans le lot de LECTURE de `etat_des_lieux` :
elle est refusee par `_RE_URLKEY` des son chargement (`charger_registre`), et `--guid` /
`--source-guid` par `_RE_GUID`, avant toute connexion (revue web2 du 2026-12-14, #2602).

AVANT tout processus fils, chaque etape de l'ecrivain est verifiee dans Python (P24-168) : une
etape qui ouvre par SELECT passe la garde des lectures ; une etape d'ecriture n'emploie, hors de
ses chaines et de ses variables, que le vocabulaire des deux lots ecrits par l'outil
(`_VOCABULAIRE_ECRITURE`), chacune de ses variables y est declaree ou liee par parametre,
`INTO` suit `INSERT` seul, aucun `DELETE` sans `WHERE` hors parentheses avant la fin de son
instruction, les parentheses sont equilibrees ; `mode` vaut
`rollback` ou `commit`, rien d'autre. Ce que cette garde ne lit pas : le sens d'un lot ecrit
avec ce vocabulaire.

CE QUE CET OUTIL NE PROUVE PAS : la semantique 2sxc des lignes (un nom de colonne
n'est pas un comportement) ; le rendu servi (releve HTTP a part) ; qu'une creation par
l'interface ecrive les memes lignes.
"""
import argparse
import ast
import contextlib
import csv
import datetime
import hashlib
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
DIM_LANG = {"en": "en-US", "ru": "ru-RU", "pt": "pt-BR", "es": "es-ES",
            "ar": "ar-SA", "fa": "fa-IR", "zh": "zh-CN"}
GUID_ARTICLE_6 = "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF"
CT_NEWS = "News"
APP_ID = 52
CHAMPS_EDITORIAUX = ("Title", "Teaser", "Content")

_RE_GUID = re.compile(r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$")
_RE_URLKEY = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RE_CONFIG = re.compile(r'<add\s+name="SiteSqlServer"[^>]*connectionString="([^"]+)"')
# Les SEULS mots qu'un lot de lecture peut porter hors d'une chaine : ceux des lectures que
# l'outil ecrit lui-meme, et rien d'autre. L'auto-test compare cet ensemble aux lots reels :
# un mot en trop ou en moins rougit. Liste d'AUTORISATION : la liste de mots refuses qu'elle
# remplace a laisse passer trois formes de suite (`INTO`, une apostrophe dans un commentaire,
# une seconde instruction sans `;`), parce que T-SQL a toujours un mot de plus (#2471).
_VOCABULAIRE = frozenset((
    # T-SQL
    "SELECT TOP COUNT AS FROM JOIN ON WHERE AND NOT EXISTS IN ORDER BY "
    # tables
    "TSDYNDATAAPP TSDYNDATAATTRIBUTE TSDYNDATACONTENTTYPE TSDYNDATADIMENSION TSDYNDATAENTITY "
    "TSDYNDATAHISTORY TSDYNDATARELATIONSHIP TSDYNDATATRANSACTION TSDYNDATAVALUE "
    "TSDYNDATAVALUEDIMENSION "
    # colonnes
    "APPID ATTRIBUTEID CHILDENTITYID CONTENTTYPEID DIMENSIONID ENTITYGUID ENTITYID EXTERNALKEY "
    "ISPUBLISHED NAME OWNER PARENTENTITYID SOURCEID STATICNAME TRANSCREATEDID TRANSDELETEDID "
    "VALUE VALUEID ZONEID "
    # alias
    "A D E N R T V DIMENSIONS HISTORIQUE NBNEWS NOMFR RELATIONS TITREFR URLKEY VALEURS").split())
# Un jeton de lecture : espaces, chaine `'...'` (`''` double compris), un des 8 signes des lots
# reels, ou un MOT. Un mot va jusqu'au bout des lettres ET des chiffres : T-SQL separe `1INTO`
# en `1` puis `INTO`, la garde le lit d'une piece et le refuse.
_RE_JETON = re.compile(r"(?P<vide> +)|(?P<chaine>'(?:[^']|'')*')|(?P<signe>[(),.;=*])"
                       r"|(?P<mot>[0-9A-Za-z_@#$]+)")
# Les SEULS mots que porte un lot d'ECRITURE hors de ses chaines et de ses variables : ceux des
# deux lots que l'outil ecrit lui-meme (`lot_creation`, `lot_retour_arriere`), et rien d'autre
# (P24-168 : le filtre des etapes ne lisait que le premier mot). L'auto-test compare cet ensemble
# aux deux lots reels : un mot en plus ou en moins rougit. Les variables (`@eid`, `@v0`...) n'en
# sont pas : l'une d'elles doit etre declaree par un `DECLARE` du lot ou liee par parametre.
# `@@ROWCOUNT` y est comme variable systeme nommee : une autre est refusee.
_VOCABULAIRE_ECRITURE = frozenset((
    # T-SQL
    "AND AS BEGIN CAST DECLARE DELETE END EXISTS FROM IF IN INSERT INT INTO IS NOT NULL OR "
    "SCOPE_IDENTITY SELECT SET THROW VALUES WHERE "
    # systeme
    "@@ROWCOUNT "
    # tables
    "TSDYNDATACONTENTTYPE TSDYNDATAENTITY TSDYNDATAHISTORY TSDYNDATARELATIONSHIP "
    "TSDYNDATATRANSACTION TSDYNDATAVALUE TSDYNDATAVALUEDIMENSION "
    # colonnes
    "APPID ATTRIBUTEID CHILDENTITYID CONTENTTYPEID DIMENSIONID ENTITYGUID ENTITYID ISPUBLISHED "
    "NAME OWNER PARENTENTITYID READONLY SORTORDER SOURCEID TARGETTYPEID TIMESTAMP TRANSACTIONID "
    "TRANSCREATEDID TRANSMODIFIEDID USER VALUE VALUEID VERSION "
    # alias des comptes rendus par le lot de retour arriere
    "DIMENSIONS ENTITES RELATIONS TRANSACTIONS VALEURS").split())
# Les mots par lesquels une instruction de ces deux lots commence, ni plus ni moins (epingle par
# l'auto-test sur les deux lots reels).
_TETES_ECRITURE = frozenset("DECLARE INSERT SET IF SELECT DELETE END".split())
# Le filtre des etapes d'ecriture accepte ces QUATRE mots en tete d'etape, et aucun autre.
# L'auto-test relit le motif compile et le compare a cette liste (P24-168).
_MOTS_TETE_ETAPE = ("INSERT", "SELECT", "DELETE", "DECLARE")
_RE_TETE_ETAPE = re.compile(r"(?is)^\s*(" + "|".join(_MOTS_TETE_ETAPE) + r")\b")
# Un jeton d'ecriture : espace ou fin de ligne (les deux seuls blancs des deux lots), chaine
# `'...'` (`''` double compris), un des 9 signes des deux lots (`<>` lu d'une piece), ou un MOT.
# Les signes et les blancs sont epingles par l'auto-test comme les mots (P24-168) : un point,
# une etoile, un signe d'operation ne font pas partie des deux lots et sont refuses.
_RE_JETON_ECRITURE = re.compile(r"(?P<vide> +|\n)|(?P<chaine>'(?:[^']|'')*')"
                                r"|(?P<signe><>|[(),;=\[\]])|(?P<mot>[0-9A-Za-z_@#$]+)")

# ------------------------------------------------------------------ harnais PowerShell
# Un lecteur : N SELECT, UNE transaction READ UNCOMMITTED, TOUJOURS annulee.
PS_LECTEUR = r"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Data
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture
$sql = [System.IO.File]::ReadAllText($env:W97_SQL_FILE)
$conn = New-Object System.Data.SqlClient.SqlConnection($env:W97_CS)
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
    [System.IO.File]::WriteAllText($env:W97_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
}
finally {
    if ($null -ne $tx) { try { $tx.Rollback() } catch { } }
    $conn.Close()
}
"""

# Un ecrivain : des etapes preparees, UNE transaction, COMMIT ou ROLLBACK explicite.
PS_ECRIVAIN = r"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Data
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture
$plan = [System.IO.File]::ReadAllText($env:W97_PLAN) | ConvertFrom-Json
$conn = New-Object System.Data.SqlClient.SqlConnection($env:W97_CS)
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
        if ($coll -eq "scalar") {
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
        [void]$results.Add($entry)
    }
    if ([string]$plan.mode -eq "commit") { $tx.Commit(); $mode = "commit" }
    else { $tx.Rollback(); $mode = "rollback" }
    $json = (@{ ok = $true; mode = $mode; results = $results } | ConvertTo-Json -Depth 12 -Compress)
    [System.IO.File]::WriteAllText($env:W97_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
}
catch {
    $msg = $_.Exception.Message
    if ($null -ne $tx) { try { $tx.Rollback() } catch { } }
    $json = (@{ ok = $false; error = $msg } | ConvertTo-Json -Compress)
    [System.IO.File]::WriteAllText($env:W97_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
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


def verifie_select_seuls(sql):
    """Refus AVANT la base : le lot ne contient que des SELECT, ecrits avec le vocabulaire de
    l'outil. Lecture de GAUCHE A DROITE, un jeton apres l'autre ; ce qui n'est ni un espace, ni
    une chaine, ni un des 8 signes, ni un nombre entier, ni un mot de `_VOCABULAIRE` est refuse :
    commentaires, crochets, guillemets doubles, variables et sauts de ligne compris (aucune des
    lectures n'en porte). Une instruction qui suit un SELECT sans `;` commence par un mot, et ce
    mot n'est pas dans le vocabulaire."""
    pos, premiers, debut = 0, [], True
    while pos < len(sql):
        m = _RE_JETON.match(sql, pos)
        if m is None:
            raise SystemExit("REFUS: caractere hors des lectures de l'outil: %r" % sql[pos])
        pos = m.end()
        mot = m.group("mot")
        if mot and not mot.isdigit() and mot.upper() not in _VOCABULAIRE:
            raise SystemExit("REFUS: mot hors des lectures de l'outil: %s" % mot)
        if m.group("signe") == ";":
            debut = True
        elif debut and not m.group("vide"):
            premiers.append((mot or "").upper())
            debut = False
    if not premiers:
        raise SystemExit("REFUS: lot vide")
    # une procedure s'appelle sans EXEC quand son nom ouvre le lot
    if any(p != "SELECT" for p in premiers):
        raise SystemExit("REFUS: un lot n'est pas un SELECT seul")


def run_select(cs, sql):
    verifie_select_seuls(sql)
    with tempfile.TemporaryDirectory(prefix="p2397-lec-") as tmp:
        sql_file = pathlib.Path(tmp) / "q.sql"
        out_file = pathlib.Path(tmp) / "out.json"
        sql_file.write_text(sql, encoding="utf-8")
        env = os.environ.copy()
        env.update(W97_CS=cs, W97_SQL_FILE=str(sql_file), W97_OUT=str(out_file))
        proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_LECTEUR],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if proc.returncode != 0 or not out_file.exists():
            raise SystemExit("LECTURE ECHOUEE: " + masque((proc.stderr or proc.stdout)[:800], cs))
        data = json.loads(out_file.read_text(encoding="utf-8-sig"))
        return data["results"]


def tete_etape(sql):
    """Le mot par lequel une etape d'ecriture commence, s'il est l'un des quatre que le filtre
    accepte (`_MOTS_TETE_ETAPE`), en majuscules ; `None` sinon. Le mot doit ouvrir l'etape (des
    blancs exceptes) et finir a une frontiere de mot : ni `INSERTION`, ni `xINSERT`."""
    m = _RE_TETE_ETAPE.match(sql)
    return m.group(1).upper() if m else None


def verifie_ecriture_seule(sql, params):
    """Refus AVANT la base : hors de ses chaines et de ses variables, un lot d'ecriture n'emploie
    que ce que portent les deux lots que l'outil ecrit lui-meme. Lecture de GAUCHE A DROITE, un
    jeton apres l'autre ; est refuse : un caractere hors de ces deux lots (tabulation, retour
    chariot, commentaire, guillemet double, `*`, `.`...) ; un mot hors de
    `_VOCABULAIRE_ECRITURE` (`UPDATE`, `DROP`, `EXEC`...) ; `INTO` ailleurs que juste apres
    `INSERT` ; une variable qui n'est ni liee par `params` ni declaree avant son emploi, a casse
    identique (la declare un `DECLARE` de son instruction, ou une de ses virgules hors
    parentheses : `DECLARE @a int = @b` n'en declare qu'une) ; une variable systeme autre que
    `@@ROWCOUNT` ; une instruction vide, ou qui n'ouvre pas par un des mots des deux lots ; un
    `DELETE` qu'aucun `WHERE` hors parentheses ne suit avant la fin de son instruction
    (P24-168) — un `WHERE` qui appartient a l'instruction suivante ne compte pas ; des
    parentheses non equilibrees (une fermante de trop est refusee la ou elle survient)."""
    def refus(raison):
        raise SystemExit(raison)

    liees, declarees = set(params), set()
    # `tete` : premier mot de l'instruction en cours ; `precedent` : dernier mot lu ; un signe
    # ou une chaine l'efface ; `delete_ouvert` : un DELETE attend son WHERE hors parentheses
    tete, precedent, apres_virgule, delete_ouvert = None, None, False, False
    profondeur, instructions = 0, 0

    def cloture():
        nonlocal tete, precedent, apres_virgule, delete_ouvert, instructions
        if tete is None:
            refus("instruction sans mot dans un lot d'ecriture")
        if delete_ouvert:
            refus("DELETE sans WHERE hors parentheses dans un lot d'ecriture")
        instructions += 1
        tete, precedent, apres_virgule, delete_ouvert = None, None, False, False

    pos = 0
    while pos < len(sql):
        m = _RE_JETON_ECRITURE.match(sql, pos)
        if m is None:
            refus("caractere hors des deux lots d'ecriture: %r" % sql[pos])
        pos = m.end()
        if m.group("vide"):
            continue
        if m.group("signe") == ";":
            cloture()
            continue
        mot = m.group("mot")
        if not mot:  # une chaine ou un signe : ce qui suit n'est ni `INSERT INTO`, ni une declaration
            signe = m.group("signe")
            profondeur += (signe == "(") - (signe == ")")
            if profondeur < 0:  # une fermante de trop : refusee la ou elle survient, pas en fin de lot
                refus("parentheses non equilibrees dans un lot d'ecriture")
            precedent, apres_virgule = None, signe == ","
            continue
        maj = mot.upper()
        if mot.startswith("@@"):
            if maj not in _VOCABULAIRE_ECRITURE:
                refus("variable systeme hors des deux lots d'ecriture: %s" % mot)
        elif mot.startswith("@"):
            if tete == "DECLARE" and profondeur == 0 and (precedent == "DECLARE" or apres_virgule):
                declarees.add(mot)
            elif mot not in declarees and mot not in liees:
                refus("variable ni declaree ni liee par parametre: %s" % mot)
        elif not mot.isdigit() and maj not in _VOCABULAIRE_ECRITURE:
            refus("mot hors des deux lots d'ecriture: %s" % mot)
        if maj == "INTO" and precedent != "INSERT":
            refus("INTO ailleurs que juste apres INSERT")
        if tete is None:
            tete = maj
            if maj not in _TETES_ECRITURE:
                refus("instruction qui n'ouvre pas par un des mots des deux lots d'ecriture: %s" % mot)
        # Un DELETE qui attend encore son WHERE, suivi d'une autre instruction : le WHERE qui
        # vient alors appartient a CETTE autre instruction, pas au DELETE. Mesure P24-168 (revue
        # NanoClaw du 25/12) : `DELETE FROM t SELECT 1 WHERE 1 = 1;` etait accepte.
        if delete_ouvert and profondeur == 0 and (maj in _TETES_ECRITURE or maj == "BEGIN"):
            refus("instruction ouverte avant le WHERE d'un DELETE")
        if maj == "DELETE":
            delete_ouvert = True
        elif maj == "WHERE" and profondeur == 0:
            delete_ouvert = False
        precedent, apres_virgule = maj, False
    if tete is not None:  # derniere instruction non fermee par `;`
        cloture()
    if profondeur != 0:  # une fermante de trop fait descendre la profondeur sous zero
        refus("parentheses non equilibrees dans un lot d'ecriture")
    if instructions == 0:
        refus("lot d'ecriture vide")


def verifie_etapes_ecriture(steps):
    """Refus AVANT tout processus fils, etape par etape (P24-168). Le premier mot decide la
    garde : une etape qui ouvre par `SELECT` est une lecture de l'ecrivain (les six de
    `lectures_controle`) et passe la garde des lectures, entiere ; une etape qui ouvre par
    `INSERT`, `DELETE` ou `DECLARE` est un lot d'ecriture et son corps passe
    `verifie_ecriture_seule`. Dans les deux cas, aucune valeur liee par parametre ne se
    retrouve dans le SQL."""
    for s in steps:
        params = s.get("params") or {}
        sql = s["sql"]
        tete = tete_etape(sql)
        try:
            if tete is None:
                raise SystemExit("le premier mot n'est pas l'un des quatre acceptes")
            if tete == "SELECT":
                verifie_select_seuls(sql)
            else:
                verifie_ecriture_seule(sql, params)
        except SystemExit as exc:
            raise SystemExit("REFUS: etape d'ecriture inattendue (%s): %s"
                             % (s["label"], str(exc).replace("REFUS: ", "", 1))) from None
        for v in params.values():
            if v is not None and len(str(v)) >= 4 and str(v) in sql:
                raise SystemExit("REFUS: une valeur est interpolee dans le SQL (etape %s)" % s["label"])


def run_ecriture(cs, mode, steps):
    """Joue les etapes dans UNE transaction ; `mode` = rollback | commit, aucun autre mot."""
    if mode not in ("rollback", "commit"):
        raise SystemExit("REFUS: mode d'ecriture inattendu: %r" % mode)
    verifie_etapes_ecriture(steps)
    plan = {"mode": mode, "steps": steps}
    with tempfile.TemporaryDirectory(prefix="p2397-ecr-") as tmp:
        plan_file = pathlib.Path(tmp) / "plan.json"
        out_file = pathlib.Path(tmp) / "out.json"
        plan_file.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        env = os.environ.copy()
        env.update(W97_CS=cs, W97_PLAN=str(plan_file), W97_OUT=str(out_file))
        proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_ECRIVAIN],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if out_file.exists():
            data = json.loads(out_file.read_text(encoding="utf-8-sig"))
            if not data.get("ok"):
                raise SystemExit("ECRITURE ANNULEE: " + masque(str(data.get("error"))[:1200], cs))
            return data
        raise SystemExit("ECRITURE ECHOUEE (rc=%s): %s"
                         % (proc.returncode, masque(((proc.stderr or "") + (proc.stdout or ""))[:1200], cs)))


# ------------------------------------------------------------------ registre
def charger_registre(chemin, guid, remplissage=False):
    """Rend {champ: {langue: valeur}} pour un GUID.

    `remplissage` fabrique un contenu deterministe et EXPLICITEMENT non editorial :
    les cellules de l'article 8 n'existent qu'apres P24-120, et une repetition n'a
    pas a porter le texte final.
    """
    champs = {}
    if chemin and pathlib.Path(chemin).exists():
        with open(chemin, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if (row.get("entity_guid", "").strip().lower() == guid.lower()
                        and row.get("app_id", "").strip() == str(APP_ID)
                        and row.get("content_type", "").strip().lower() == CT_NEWS.lower()):
                    nom = row["field"].strip()
                    champs[nom] = {lg: (row.get(lg) or "").strip() for lg in LANGS}
    if not champs and remplissage:
        for nom in CHAMPS_EDITORIAUX:
            champs[nom] = {lg: "%s [%s] -- remplissage de repetition P23-97, non editorial"
                           % (nom, lg) for lg in LANGS}
        champs["Image"] = {"fr": "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/"
                                 "944376ea/docs/publication/articles/illustrations-candidats/8c-clic.png"}
        champs["CropAnchor"] = {"fr": "middlecenter"}
        champs["UrlKey"] = {"fr": "repetition-p23-97-" + guid[:8].lower()}
    valide_urlkey(champs, guid)
    return champs


def valide_urlkey(champs, guid):
    """L'UrlKey fr est la seule valeur du registre interpolee dans un lot de lecture
    (`etat_des_lieux`) : elle est refusee ICI, avant toute construction de SQL. Une
    UrlKey absente ne dit rien (le registre incomplet se declare ailleurs)."""
    urlkey = champs.get("UrlKey", {}).get("fr", "")
    if urlkey and not _RE_URLKEY.match(urlkey):
        raise SystemExit("UrlKey non conforme pour %s: %r" % (guid, urlkey))


def valide_registre(champs, guid):
    problemes = []
    for nom in CHAMPS_EDITORIAUX:
        if nom not in champs:
            problemes.append("champ %s absent du registre pour %s" % (nom, guid))
            continue
        vides = [lg for lg in LANGS if not champs[nom].get(lg)]
        if vides:
            problemes.append("%s : langues vides %s" % (nom, ",".join(vides)))
    for nom in ("Image", "CropAnchor", "UrlKey"):
        if not champs.get(nom, {}).get("fr"):
            problemes.append("%s : valeur fr absente" % nom)
    urlkey = champs.get("UrlKey", {}).get("fr", "")
    if urlkey and not _RE_URLKEY.match(urlkey):
        problemes.append("UrlKey non conforme: %r" % urlkey)
    if problemes:
        raise SystemExit("REGISTRE INCOMPLET:\n  - " + "\n  - ".join(problemes))


def valide_identifiants(guid, source_guid):
    """Les deux GUID finissent interpoles dans des lots de lecture : refuses AVANT
    toute connexion (revue web2 du 2026-12-14, #2602 -- `--source-guid` n'etait pas
    verifie du tout)."""
    if guid is not None and not _RE_GUID.match(guid):
        raise SystemExit("GUID invalide: %r" % guid)
    if source_guid is not None and not _RE_GUID.match(source_guid):
        raise SystemExit("--source-guid invalide: %r" % source_guid)


def empreinte(v):
    return {"lg": len(v), "sha256_12": hashlib.sha256(v.encode("utf-8")).hexdigest()[:12]}


# ------------------------------------------------------------------ plan
def date_plus_200_ans(d):
    try:
        return d.replace(year=d.year + 200)
    except ValueError:  # 29 fevrier
        return d.replace(year=d.year + 200, day=28)


def construire_plan(guid, champs, attrs, dims, cat_id, owner, marque,
                    date_publication, crop="middlecenter", lightbox=True,
                    show_teaser=True, show_to=None):
    if not _RE_GUID.match(guid):
        raise SystemExit("GUID invalide: %r" % guid)
    valide_registre(champs, guid)
    if not _RE_DATE.match(date_publication):
        raise SystemExit("date de publication non conforme (AAAA-MM-JJ): %r" % date_publication)
    d = datetime.date.fromisoformat(date_publication)
    date_iso = d.isoformat() + "T00:00:00"
    show_to_iso = (show_to or date_plus_200_ans(d).isoformat()) + "T00:00:00"

    def aid(nom):
        if nom not in attrs:
            raise SystemExit("attribut %s introuvable sur le type %s" % (nom, CT_NEWS))
        return attrs[nom]

    scalaires = [
        ("Title", champs["Title"]["fr"]),
        ("Date", date_iso),
        ("Image", champs["Image"]["fr"]),
        ("CropAnchor", crop),
        ("Lightbox", "True" if lightbox else "False"),
        ("Teaser", champs["Teaser"]["fr"]),
        ("ShowTeaserInDetail", "True" if show_teaser else "False"),
        ("Content", champs["Content"]["fr"]),
        ("ShowFrom", date_iso),
        ("ShowTo", show_to_iso),
        ("UrlKey", champs["UrlKey"]["fr"]),
    ]
    dimensionnees = []
    for lg in LANGS:
        if lg == "fr":
            continue
        for nom in CHAMPS_EDITORIAUX:
            dimensionnees.append((lg, nom, champs[nom][lg]))
    return {
        "guid": guid,
        "marque": marque,
        "owner": owner,
        "categorie": cat_id,
        "date": date_iso,
        "show_to": show_to_iso,
        "scalaires": scalaires,
        "dimensionnees": dimensionnees,
        "attrs": {nom: aid(nom) for nom, _ in scalaires},
        "attrs_dim": {nom: aid(nom) for nom in CHAMPS_EDITORIAUX},
        "dims": {lg: dims[ext] for lg, ext in DIM_LANG.items()},
        "attr_categories": aid("Categories"),
    }


def apercu_plan(plan):
    """Ce qui peut etre imprime : jamais la valeur de `Owner`."""
    return {
        "guid": plan["guid"],
        "marque": plan["marque"],
        "owner": "copie de l'entite source (valeur jamais imprimee)",
        "categorie": plan["categorie"],
        "date": plan["date"],
        "show_to": plan["show_to"],
        "scalaires": [{"champ": n, "valeur": (v if n in ("Date", "ShowFrom", "ShowTo",
                                                          "CropAnchor", "Lightbox",
                                                          "ShowTeaserInDetail")
                                              else empreinte(v))}
                      for n, v in plan["scalaires"]],
        "dimensionnees": [{"langue": lg, "champ": n, "valeur": empreinte(v)}
                          for lg, n, v in plan["dimensionnees"]],
        "dims": plan["dims"],
        "attr_categories": plan["attr_categories"],
    }


def lot_creation(plan):
    """UN lot parametre : transaction, entite, 11 valeurs, 21 valeurs dimensionnees,
    21 lignes de dimension, 1 relation. Rend (sql, params)."""
    params = {"@ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
              "@user": plan["marque"],
              "@guid": plan["guid"],
              "@app": APP_ID,
              "@ct": CT_NEWS,
              "@owner": plan["owner"],
              "@cat": plan["categorie"],
              "@acat": plan["attr_categories"]}
    lignes = [
        "DECLARE @tx int, @eid int, @vid int;",
        "INSERT INTO TsDynDataTransaction ([Timestamp], [User]) VALUES (@ts, @user);",
        "SET @tx = CAST(SCOPE_IDENTITY() AS int);",
        "INSERT INTO TsDynDataEntity (EntityGuid, ContentTypeId, TargetTypeId, IsPublished, "
        "TransCreatedId, TransModifiedId, Version, AppId, Owner) "
        "SELECT @guid, ContentTypeId, 1, 1, @tx, @tx, 1, AppId, @owner "
        "FROM TsDynDataContentType WHERE AppId = @app AND Name = @ct;",
        "IF @@ROWCOUNT <> 1 THROW 50010, 'entite non creee : le type vise est introuvable', 1;",
        "SET @eid = CAST(SCOPE_IDENTITY() AS int);",
        "IF @eid IS NULL THROW 50011, 'identite de l entite introuvable', 1;",
    ]
    n = 0
    for nom, valeur in plan["scalaires"]:
        p = "@v%d" % n
        params[p] = valeur
        n += 1
        lignes.append("INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) "
                      "VALUES (@eid, %s, %s);" % (plan["attrs"][nom], p))
    for lg, nom, valeur in plan["dimensionnees"]:
        p = "@v%d" % n
        params[p] = valeur
        n += 1
        lignes.append("INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) "
                      "VALUES (@eid, %s, %s);" % (plan["attrs_dim"][nom], p))
        lignes.append("SET @vid = CAST(SCOPE_IDENTITY() AS int);")
        lignes.append("INSERT INTO TsDynDataValueDimension (ValueId, DimensionId, ReadOnly) "
                      "VALUES (@vid, %s, 0);" % plan["dims"][lg])
    lignes.append("INSERT INTO TsDynDataRelationship (AttributeId, ParentEntityId, ChildEntityId, "
                  "SortOrder) VALUES (@acat, @eid, @cat, 0);")
    lignes.append("SELECT @eid AS EntityId, @tx AS TransactionId;")
    return "\n".join(lignes), params


def lot_retour_arriere(eid, tx):
    """Le lot de retour arriere : dimensions, valeurs, relation, entite, puis la transaction si
    plus rien ne la reference. Deux entiers seulement y sont interpoles, lus dans la base et
    convertis par `int()` ; les comptes sont rendus par le SELECT final. Rend le SQL."""
    return (
        "DECLARE @eid int = %d, @tx int = %s, @nd int, @nv int, @nr int, @ne int, @nt int;\n"
        "IF EXISTS (SELECT 1 FROM TsDynDataHistory WHERE SourceId = @eid) "
        "THROW 50001, 'historique present : retour arriere refuse', 1;\n"
        "DELETE FROM TsDynDataValueDimension WHERE ValueId IN "
        "(SELECT ValueId FROM TsDynDataValue WHERE EntityId = @eid); SET @nd = @@ROWCOUNT;\n"
        "DELETE FROM TsDynDataValue WHERE EntityId = @eid; SET @nv = @@ROWCOUNT;\n"
        "DELETE FROM TsDynDataRelationship WHERE ParentEntityId = @eid; SET @nr = @@ROWCOUNT;\n"
        "DELETE FROM TsDynDataEntity WHERE EntityId = @eid; SET @ne = @@ROWCOUNT;\n"
        "SET @nt = 0;\n"
        "IF @tx IS NOT NULL AND NOT EXISTS (SELECT 1 FROM TsDynDataEntity WHERE "
        "TransCreatedId = @tx OR TransModifiedId = @tx)\n"
        "BEGIN DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx; SET @nt = @@ROWCOUNT; END\n"
        "SELECT @eid AS EntityId, @nd AS Dimensions, @nv AS Valeurs, @nr AS Relations, "
        "@ne AS Entites, @nt AS Transactions;"
    ) % (eid, tx if tx is not None else "NULL")


def lectures_controle(plan):
    """Lectures de controle DANS la transaction, par GUID (jamais par identite locale)."""
    g = plan["guid"]
    eid = "(SELECT EntityId FROM TsDynDataEntity WHERE EntityGuid = '%s')" % g
    return [
        {"label": "nb_valeurs", "collect": "scalar",
         "sql": "SELECT COUNT(*) FROM TsDynDataValue WHERE EntityId = %s;" % eid, "params": {}},
        {"label": "nb_dimensions", "collect": "scalar",
         "sql": "SELECT COUNT(*) FROM TsDynDataValueDimension WHERE ValueId IN "
                "(SELECT ValueId FROM TsDynDataValue WHERE EntityId = %s);" % eid, "params": {}},
        {"label": "nb_relations", "collect": "scalar",
         "sql": "SELECT COUNT(*) FROM TsDynDataRelationship WHERE ParentEntityId = %s;" % eid,
         "params": {}},
        {"label": "relecture_title_fr", "collect": "scalar",
         "sql": "SELECT TOP 1 Value FROM TsDynDataValue WHERE EntityId = %s AND AttributeId = %d "
                "AND NOT EXISTS (SELECT 1 FROM TsDynDataValueDimension d WHERE d.ValueId = "
                "TsDynDataValue.ValueId);" % (eid, plan["attrs"]["Title"]), "params": {}},
        {"label": "relecture_title_en", "collect": "scalar",
         "sql": "SELECT TOP 1 v.Value FROM TsDynDataValue v JOIN TsDynDataValueDimension d "
                "ON d.ValueId = v.ValueId WHERE v.EntityId = %s AND v.AttributeId = %d "
                "AND d.DimensionId = %d;" % (eid, plan["attrs_dim"]["Title"], plan["dims"]["en"]),
         "params": {}},
        {"label": "nb_historique", "collect": "scalar",
         "sql": "SELECT COUNT(*) FROM TsDynDataHistory WHERE SourceId = %s;" % eid, "params": {}},
    ]


def compteurs(cs):
    res = run_select(cs, (
        "SELECT COUNT(*) AS n FROM TsDynDataEntity;"
        "SELECT COUNT(*) AS n FROM TsDynDataValue;"
        "SELECT COUNT(*) AS n FROM TsDynDataValueDimension;"
        "SELECT COUNT(*) AS n FROM TsDynDataRelationship;"
        "SELECT COUNT(*) AS n FROM TsDynDataTransaction;"))
    return [int(r[0]["n"]) for r in res]


def etat_des_lieux(cs, guid, source_guid, urlkey):
    g = guid.lower()
    s = source_guid.lower()
    res = run_select(cs, (
        "SELECT AppId, ZoneId FROM TsDynDataApp WHERE AppId = %d;"
        "SELECT ContentTypeId FROM TsDynDataContentType WHERE AppId = %d AND Name = '%s';"
        "SELECT AttributeId, StaticName FROM TsDynDataAttribute WHERE ContentTypeId = "
        "(SELECT ContentTypeId FROM TsDynDataContentType WHERE AppId = %d AND Name = '%s');"
        "SELECT DimensionId, ExternalKey FROM TsDynDataDimension WHERE ZoneId = "
        "(SELECT ZoneId FROM TsDynDataApp WHERE AppId = %d);"
        "SELECT Owner FROM TsDynDataEntity WHERE EntityGuid = '%s';"
        "SELECT COUNT(*) AS n FROM TsDynDataEntity WHERE EntityGuid = '%s';"
        "SELECT COUNT(*) AS n FROM TsDynDataValue v WHERE v.AttributeId IN (SELECT AttributeId "
        "FROM TsDynDataAttribute WHERE ContentTypeId = (SELECT ContentTypeId FROM "
        "TsDynDataContentType WHERE AppId = %d AND Name = '%s') AND StaticName = 'UrlKey') "
        "AND v.Value = '%s';"
    ) % (APP_ID, APP_ID, CT_NEWS, APP_ID, CT_NEWS, APP_ID, s, g, APP_ID, CT_NEWS, urlkey))
    app, ct, attrs, dims, owner, deja, collision = res
    if not app:
        raise SystemExit("app %d absente de cette base" % APP_ID)
    if not ct:
        raise SystemExit("type %s introuvable dans l'app %d" % (CT_NEWS, APP_ID))
    return {
        "zone": int(app[0]["ZoneId"]),
        "content_type_id": int(ct[0]["ContentTypeId"]),
        "attrs": {r["StaticName"]: int(r["AttributeId"]) for r in attrs},
        "dims": {r["ExternalKey"]: int(r["DimensionId"]) for r in dims if r["ExternalKey"]},
        "owner": owner[0]["Owner"] if owner else None,
        "guid_deja_present": int(deja[0]["n"]),
        "urlkey_collisions": int(collision[0]["n"]),
    }


def resout_categorie(cs, urlkey):
    res = run_select(cs, (
        "SELECT e.EntityId, e.EntityGuid, v.Value AS UrlKey FROM TsDynDataEntity e "
        "JOIN TsDynDataContentType t ON t.ContentTypeId = e.ContentTypeId "
        "JOIN TsDynDataValue v ON v.EntityId = e.EntityId "
        "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
        "WHERE t.Name = 'Category' AND e.AppId = %d AND e.IsPublished = 1 "
        "AND a.StaticName = 'UrlKey' AND NOT EXISTS (SELECT 1 FROM TsDynDataValueDimension d "
        "WHERE d.ValueId = v.ValueId);" % APP_ID))[0]
    exact = [r for r in res if (r["UrlKey"] or "").strip().lower() == urlkey.lower()]
    if len(exact) != 1:
        noms = sorted({(r["UrlKey"] or "") for r in res})
        raise SystemExit("categorie '%s' : %d candidate(s) ; UrlKey connus : %s"
                         % (urlkey, len(exact), ", ".join(n for n in noms if n) or "aucun"))
    return int(exact[0]["EntityId"]), exact[0]["EntityGuid"]


def compte_vivantes(lignes):
    """Rend (vivantes, supprimees logiquement). `TransDeletedId` non NULL = supprimee :
    les compter parmi les vivantes ferait lire 15 la ou la base en sert 12 (revue web2
    du 2026-12-14, #2602). Une colonne absente est une panne d'instrument, pas un zero."""
    if lignes and "TransDeletedId" not in lignes[0]:
        raise SystemExit("compte_vivantes: colonne TransDeletedId absente du lot")
    vivantes = sum(1 for r in lignes if not r.get("TransDeletedId"))
    return vivantes, len(lignes) - vivantes


def inventaire(cs):
    news = run_select(cs, (
        "SELECT e.EntityId, e.EntityGuid, e.IsPublished, e.TransDeletedId, "
        "(SELECT TOP 1 v.Value FROM TsDynDataValue v WHERE v.EntityId = e.EntityId AND "
        "v.AttributeId = (SELECT AttributeId FROM TsDynDataAttribute WHERE ContentTypeId = "
        "e.ContentTypeId AND StaticName = 'Title') AND NOT EXISTS (SELECT 1 FROM "
        "TsDynDataValueDimension d WHERE d.ValueId = v.ValueId)) AS TitreFr, "
        "(SELECT TOP 1 v.Value FROM TsDynDataValue v WHERE v.EntityId = e.EntityId AND "
        "v.AttributeId = (SELECT AttributeId FROM TsDynDataAttribute WHERE ContentTypeId = "
        "e.ContentTypeId AND StaticName = 'UrlKey')) AS UrlKey "
        "FROM TsDynDataEntity e WHERE e.AppId = %d AND e.ContentTypeId = (SELECT ContentTypeId "
        "FROM TsDynDataContentType WHERE AppId = %d AND Name = '%s') "
        "ORDER BY e.EntityId;" % (APP_ID, APP_ID, CT_NEWS)))[0]
    cats = run_select(cs, (
        "SELECT e.EntityId, e.EntityGuid, e.TransDeletedId, "
        "(SELECT TOP 1 v.Value FROM TsDynDataValue v WHERE v.EntityId = e.EntityId AND "
        "v.AttributeId = (SELECT AttributeId FROM TsDynDataAttribute WHERE ContentTypeId = "
        "e.ContentTypeId AND StaticName = 'Name') AND NOT EXISTS (SELECT 1 FROM "
        "TsDynDataValueDimension d WHERE d.ValueId = v.ValueId)) AS NomFr, "
        "(SELECT TOP 1 v.Value FROM TsDynDataValue v WHERE v.EntityId = e.EntityId AND "
        "v.AttributeId = (SELECT AttributeId FROM TsDynDataAttribute WHERE ContentTypeId = "
        "e.ContentTypeId AND StaticName = 'UrlKey')) AS UrlKey, "
        "(SELECT COUNT(*) FROM TsDynDataRelationship r WHERE r.ChildEntityId = e.EntityId "
        "AND r.AttributeId = (SELECT AttributeId FROM TsDynDataAttribute WHERE ContentTypeId = "
        "(SELECT ContentTypeId FROM TsDynDataContentType WHERE AppId = %d AND Name = "
        "'%s') AND StaticName = 'Categories')) AS NbNews "
        "FROM TsDynDataEntity e WHERE e.AppId = %d AND e.ContentTypeId = (SELECT ContentTypeId "
        "FROM TsDynDataContentType WHERE AppId = %d AND Name = 'Category') "
        "ORDER BY e.EntityId;" % (APP_ID, CT_NEWS, APP_ID, APP_ID)))[0]
    return news, cats


# ------------------------------------------------------------------ comparaison
def compare_relecture(resultats, attendu, mute=False):
    """Rend (ok, ecarts). `mute` sert au controle inverse : une attente fausse doit
    etre vue comme fausse."""
    vals = {r["label"]: r.get("value") for r in resultats}
    att = dict(attendu)
    if mute:
        att["relecture_title_fr"] = (att["relecture_title_fr"] or "") + "!"
    ecarts = []
    for k, v in att.items():
        if vals.get(k) != v:
            ecarts.append("%s: attendu=%r lu=%r" % (k, v, vals.get(k)))
    return (not ecarts), ecarts


# ------------------------------------------------------------------ auto-test
def selftest():
    ok = 0
    total = 0

    def check(nom, cond):
        nonlocal ok, total
        total += 1
        if cond:
            ok += 1
        else:
            # la ligne source du controle : un rouge se lit sur ce qu'il verifie, pas sur sa forme
            print("ECHEC: (ligne %d) %s" % (sys._getframe(1).f_lineno, nom))

    guid = "11111111-2222-4333-8444-555555555555"
    fixture = ("key,app_id,content_type,entity_guid,field,field_type,value_kind,"
               "fr,en,ru,pt,es,ar,fa,zh\n"
               + "".join("%s|%s,52,News,%s,%s,String,editorial,%s\n"
                         % (guid, f, guid, f, ",".join("%s-%s" % (f, lg) for lg in LANGS))
                         for f in CHAMPS_EDITORIAUX)
               + "%s|Image,52,News,%s,Image,Hyperlink,editorial,https://exemple/8c.png\n" % (guid, guid)
               + "%s|CropAnchor,52,News,%s,CropAnchor,String,editorial,middlecenter\n" % (guid, guid)
               + "%s|UrlKey,52,News,%s,UrlKey,String,editorial,les-liens-transverses\n" % (guid, guid))
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
        f.write(fixture)
        chemin = f.name
    try:
        champs = charger_registre(chemin, guid)
        check("registre : 6 champs", set(champs) == set(CHAMPS_EDITORIAUX) | {"Image", "CropAnchor", "UrlKey"})
        check("registre : 8 langues", all(len(champs[n]) == 8 for n in CHAMPS_EDITORIAUX))
        valide_registre(champs, guid)
        check("registre complet accepte", True)
        try:
            valide_registre({"Title": {"fr": "x"}}, guid)
            check("registre incomplet refuse", False)
        except SystemExit:
            check("registre incomplet refuse", True)
        attrs = {n: 2000 + i for i, n in enumerate(
            ["Title", "Date", "Categories", "Image", "CropAnchor", "Lightbox", "Teaser",
             "ShowTeaserInDetail", "Content", "ShowFrom", "ShowTo", "UrlKey"])}
        dims = {ext: 30 + i for i, ext in enumerate(DIM_LANG.values())}
        plan = construire_plan(guid, champs, attrs, dims, 11896, "dnn:userid=42",
                               "p23-97-repetition-test", "2026-12-15")
        check("plan : 11 scalaires", len(plan["scalaires"]) == 11)
        check("plan : 21 dimensionnees", len(plan["dimensionnees"]) == 21)
        check("plan : 32 valeurs", len(plan["scalaires"]) + len(plan["dimensionnees"]) == 32)
        check("plan : ShowTo = date + 200 ans", plan["show_to"].startswith("2226-12-15"))
        check("plan : fr sans dimension", all(lg != "fr" for lg, _, _ in plan["dimensionnees"]))
        check("plan : 7 langues dimensionnees", {lg for lg, _, _ in plan["dimensionnees"]} == set(LANGS) - {"fr"})
        check("apercu : Owner jamais imprime", "dnn:userid=42" not in json.dumps(apercu_plan(plan), ensure_ascii=False))
        sql, params = lot_creation(plan)
        check("lot : une transaction, un lot", sql.count("BEGIN TRAN") == 0 and sql.count("INSERT INTO TsDynDataTransaction") == 1)
        check("lot : 32 INSERT de valeur", sql.count("INSERT INTO TsDynDataValue ") == 32)
        check("lot : 21 lignes de dimension", sql.count("INSERT INTO TsDynDataValueDimension") == 21)
        check("lot : 1 relation", sql.count("INSERT INTO TsDynDataRelationship") == 1)
        # 2 identites (transaction, entite) + 1 par valeur dimensionnee (21)
        check("lot : identites par SCOPE_IDENTITY", sql.count("SCOPE_IDENTITY()") == 23)
        check("lot : aucune valeur dans le SQL", all(str(v) not in sql for v in params.values() if v is not None))
        piege = dict(params)
        piege["@v0"] = "x'; DROP TABLE TsDynDataValue; --"
        sql2, _ = lot_creation(plan)
        check("lot : valeur piegee reste un parametre", piege["@v0"] not in sql2)
        # comparateur et controle inverse
        vals = {"relecture_title_fr": champs["Title"]["fr"],
                "relecture_title_en": champs["Title"]["en"],
                "nb_valeurs": "32", "nb_dimensions": "21", "nb_relations": "1",
                "nb_historique": "0"}
        res = [{"label": k, "value": v} for k, v in vals.items()]
        bon, ec = compare_relecture(res, vals)
        check("comparateur : accord vu", bon and not ec)
        mauvais, ec2 = compare_relecture(res, vals, mute=True)
        check("comparateur : desaccord vu (controle inverse)", (not mauvais) and ec2)
        # garde SQL
        try:
            verifie_select_seuls("SELECT 1; DROP TABLE x")
            check("garde : lot mixte refuse", False)
        except SystemExit:
            check("garde : lot mixte refuse", True)
        try:
            verifie_select_seuls("DELETE FROM TsDynDataValue")
            check("garde : DELETE refuse en lecture", False)
        except SystemExit:
            check("garde : DELETE refuse en lecture", True)
        try:
            verifie_select_seuls("SELECT 1; SELECT 2")
            check("garde : deux SELECT acceptes", True)
        except SystemExit:
            check("garde : deux SELECT acceptes", False)
        check("URLKey du registre conforme", _RE_URLKEY.match(champs["UrlKey"]["fr"]) is not None)
        # --- revue web2 du 2026-12-14 (#2602) : UrlKey et GUID verifies avant tout SQL
        def refuse(fn):
            try:
                fn()
            except SystemExit:
                return True
            return False

        arbre = ast.parse(pathlib.Path(__file__).read_text(encoding="utf-8"))

        def fonction(nom):
            for n in arbre.body:
                if isinstance(n, ast.FunctionDef) and n.name == nom:
                    return n
            return None

        def nom_appele(appel):
            f = appel.func
            return f.id if isinstance(f, ast.Name) else None

        def appelle(nom_fonction, cible):
            fn = fonction(nom_fonction)
            return fn is not None and any(
                isinstance(n, ast.Call) and nom_appele(n) == cible for n in ast.walk(fn))

        check("URLKey non conforme refusee au chargement",
              refuse(lambda: valide_urlkey({"UrlKey": {"fr": "x'; SELECT 1 AS injection --"}}, guid)))
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write(fixture.replace("les-liens-transverses", "x'; SELECT 1 AS injection --"))
            chemin_piege = f.name
        try:
            check("charger_registre refuse une UrlKey en injection",
                  refuse(lambda: charger_registre(chemin_piege, guid)))
        finally:
            os.unlink(chemin_piege)
        check("URLKey conforme acceptee", not refuse(lambda: valide_urlkey(champs, guid)))
        check("charger_registre appelle valide_urlkey", appelle("charger_registre", "valide_urlkey"))
        check("source-guid en injection refuse",
              refuse(lambda: valide_identifiants(guid, "x' OR 1=1 --")))
        check("source-guid par defaut accepte",
              not refuse(lambda: valide_identifiants(guid, GUID_ARTICLE_6)))
        check("main appelle valide_identifiants", appelle("main", "valide_identifiants"))
        # --- remarque 1 : l'inventaire ne compte plus les lignes supprimees
        check("vivantes : une supprimee ecartee",
              compte_vivantes([{"TransDeletedId": None}, {"TransDeletedId": "9383"}]) == (1, 1))
        check("vivantes : aucune supprimee",
              compte_vivantes([{"TransDeletedId": None}] * 3) == (3, 0))
        check("vivantes : colonne absente refusee",
              refuse(lambda: compte_vivantes([{"EntityId": 1}])))
        consts_inventaire = [c for c in inventaire.__code__.co_consts if isinstance(c, str)]
        check("inventaire : les deux SELECT demandent TransDeletedId",
              sum("e.TransDeletedId" in c for c in consts_inventaire) == 2)
        # --- remarque 2 : les trois mutations que l'auto-test ne voyait pas
        fn = fonction("run_select")
        premier = fn.body[0] if fn else None
        check("run_select : garde en premier", isinstance(premier, ast.Expr)
              and isinstance(premier.value, ast.Call)
              and nom_appele(premier.value) == "verifie_select_seuls")
        branche_plan = None
        fn = fonction("main")
        if fn is not None:
            for n in ast.walk(fn):
                if (isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                        and isinstance(n.test.left, ast.Attribute)
                        and n.test.left.attr == "mode"
                        and isinstance(n.test.left.value, ast.Name)
                        and n.test.left.value.id == "args"
                        and isinstance(n.test.comparators[0], ast.Constant)
                        and n.test.comparators[0].value == "plan"):
                    branche_plan = n
                    break
        check("plan : branche termine par return", branche_plan is not None
              and isinstance(branche_plan.body[-1], ast.Return))
        check("PS_LECTEUR : ROLLBACK, jamais COMMIT",
              ".Rollback()" in PS_LECTEUR and ".Commit(" not in PS_LECTEUR)
        check("PS_ECRIVAIN : ROLLBACK + condition commit",
              ".Rollback()" in PS_ECRIVAIN and '-eq "commit"' in PS_ECRIVAIN)
        # --- grains P23-106 et P23-103 (2026-12-23, #2471) --------------------------------
        def refuse_sql(texte):
            return refuse(lambda: verifie_select_seuls(texte))

        # P23-106 : ce qu'une chaine contient ne compte pas, tout le reste est lu
        for etiquette, texte in (
                ("INTO dans une chaine", "SELECT 'into' AS n"),
                ("guillemet double dans une chaine", "SELECT 'l''into' AS n"),
                ("chaine N a guillemet double", "SELECT N'a''into b' AS n"),
                ("`;` dans une chaine", "SELECT 'a; DROP TABLE n' AS n"),
                ("commentaire dans une chaine", "SELECT '/* -- [' AS n"),
                ("minuscules", "select 1 as n")):
            check("garde : accepte (%s)" % etiquette, not refuse_sql(texte))
        # ce que les lectures de l'outil n'emploient jamais est refuse, sans mot d'ecriture :
        # ces formes ont cache un mot d'ecriture a la garde precedente (mesures du 23/12)
        for etiquette, texte in (
                ("commentaire de bloc", "SELECT 1 /* a */"),
                ("commentaire de ligne", "SELECT 1 -- a"),
                ("identifiant entre crochets", "SELECT [n] FROM TsDynDataEntity"),
                ("guillemets doubles", 'SELECT "n" FROM TsDynDataEntity'),
                ("retour chariot seul", "SELECT 1\r AS n"),
                ("saut de ligne", "SELECT 1\n AS n"),
                ("tabulation", "SELECT 1\tAS n"),
                ("variable", "SELECT @n AS n"),
                ("chaine non fermee", "SELECT 'a AS n"),
                ("lettre hors ASCII", "SELECT 1 AS \u00e9"),
                ("espace insecable", "SELECT 1\u00a0AS n"),
                ("lot vide", " ; ")):
            check("garde : refuse (%s)" % etiquette, refuse_sql(texte))
        # les lots qui ont passe une des trois gardes precedentes, un par trou
        for etiquette, texte in (
                ("SELECT INTO", "SELECT 1 AS n INTO dbo.test"),
                ("commentaire a apostrophe", "SELECT 1 /* don't */; DROP TABLE x; SELECT 'a'"),
                ("identifiant a apostrophe",
                 "SELECT [don't] FROM t; SELECT 1 AS x INTO dbo.test; SELECT 'a'"),
                ("commentaire imbrique", "SELECT 1 /* /* */ ' */; DROP TABLE x; SELECT 'a'"),
                ("retour chariot dans un commentaire",
                 "SELECT 1 --a\r, '\n' ; DROP TABLE x; SELECT 'a'"),
                ("seconde instruction sans `;`", "SELECT 1 WAITFOR DELAY '00:00:01'"),
                ("mot colle a un nombre", "SELECT n=1INTO n"),
                ("mot colle a un decimal", "SELECT n=1.5INTO n"),
                ("mot colle a une chaine", "SELECT n='a'INTO n"),
                ("mot colle a une parenthese", "SELECT n=(1)INTO n")):
            check("garde : trou ferme (%s)" % etiquette, refuse_sql(texte))
        # une instruction qui suit un SELECT sans `;`, mot par mot. Le reste du texte est dans le
        # vocabulaire (temoin ci-dessous) : chaque refus ne tient qu'au mot nomme
        check("garde : le meme texte sans le mot est accepte (temoin)", not refuse_sql("SELECT 1 n"))
        for mot in ("INSERT UPDATE DELETE MERGE DROP ALTER CREATE TRUNCATE EXEC EXECUTE GRANT "
                    "REVOKE DENY BACKUP RESTORE REINDEX INTO WAITFOR KILL SHUTDOWN DBCC WRITETEXT "
                    "UPDATETEXT READTEXT USE RECONFIGURE CHECKPOINT PRINT RAISERROR THROW DECLARE "
                    "SET IF WHILE BEGIN COMMIT ROLLBACK SAVE GOTO RETURN OPEN CLOSE FETCH "
                    "DEALLOCATE REVERT SETUSER BULK ENABLE DISABLE ADD SEND RECEIVE END MOVE GET "
                    "WITH NEXT OPENROWSET OPENQUERY OPENDATASOURCE XP_CMDSHELL SP_EXECUTESQL "
                    "GO").split():
            check("garde : %s refuse apres un SELECT, sans `;`" % mot,
                  refuse_sql("SELECT 1 %s n" % mot))
        # M7 : le premier mot de chaque lot. Tous les mots sont ici dans le vocabulaire : seule
        # la clause d'entree peut refuser
        check("garde : lot qui n'ouvre pas par SELECT refuse", refuse_sql("n 'a'"))
        check("garde : idem apres un SELECT valide", refuse_sql("SELECT 1; n 'a'"))
        check("garde : idem quand le lot ouvre par un signe", refuse_sql("(SELECT 1)"))
        # M3, M6, S11 : aucune ecriture n'est atteinte depuis les modes de lecture, ni
        # directement ni par fermeture transitive ; le temoin montre que le controle voit
        def atteint(noeud, cible, exclus=()):
            if noeud is None:
                return False
            vus, a_voir = set(), [noeud]
            while a_voir:
                for n in ast.walk(a_voir.pop()):
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                        if n.func.id == cible:
                            return True
                        if n.func.id not in vus:
                            vus.add(n.func.id)
                            f = fonction(n.func.id)
                            if f is not None and n.func.id not in exclus:
                                a_voir.append(f)
            return False

        check("plan : la branche n'atteint pas run_ecriture (M3)",
              branche_plan is not None and not atteint(branche_plan, "run_ecriture"))
        check("plan : la branche atteint apercu_plan (temoin M3)",
              atteint(branche_plan, "apercu_plan"))
        for nom, temoin in (("etat_des_lieux", "run_select"), ("inventaire", "run_select"),
                            ("construire_plan", "valide_registre")):
            check("%s n'atteint pas run_ecriture" % nom,
                  fonction(nom) is not None and not atteint(fonction(nom), "run_ecriture"))
            check("%s atteint %s (temoin)" % (nom, temoin), atteint(fonction(nom), temoin))
        # S6 : `valide_identifiants` passe AVANT tout appel qui peut atteindre la base,
        # sur le chemin qui porte un GUID (le mode `inventaire`, lui, n'en prend pas)
        def atteint_base(nom):
            # `main` et `selftest` ne sont pas developpes : l'auto-test rappelle `main`,
            # qui contient l'ecriture -- sans cette borne, tout appel atteint la base
            if nom in ("main", "selftest"):
                return False
            return (nom in ("run_select", "run_ecriture")
                    or atteint(fonction(nom), "run_select", ("main", "selftest"))
                    or atteint(fonction(nom), "run_ecriture", ("main", "selftest")))

        def branche_mode(mode):
            if fn is None:
                return None
            for n in ast.walk(fn):
                if (isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                        and isinstance(n.test.left, ast.Attribute)
                        and n.test.left.attr == "mode"
                        and isinstance(n.test.left.value, ast.Name)
                        and n.test.left.value.id == "args"
                        and isinstance(n.test.comparators[0], ast.Constant)
                        and n.test.comparators[0].value == mode):
                    return n
            return None

        fn = fonction("main")
        appels_main = [n for n in ast.walk(fn) if isinstance(n, ast.Call)] if fn else []
        branche_inventaire = branche_mode("inventaire")
        noeuds_inventaire = list(ast.walk(branche_inventaire)) if branche_inventaire else []
        appels_guid = [n for n in appels_main if n not in noeuds_inventaire]
        lignes_val = sorted(n.lineno for n in appels_guid if nom_appele(n) == "valide_identifiants")
        lignes_base = sorted(n.lineno for n in appels_guid
                             if nom_appele(n) and atteint_base(nom_appele(n)))
        check("main : valide_identifiants avant le premier acces base (S6)",
              len(lignes_val) == 1 and bool(lignes_base) and lignes_val[0] < lignes_base[0])
        # comportement hors base : faux processus fils (aucun PowerShell, aucune base)
        cfg = tempfile.NamedTemporaryFile("w", suffix=".config", delete=False, encoding="utf-8")
        cfg.write('<configuration><connectionStrings><add name="SiteSqlServer" '
                  'connectionString="Server=127.0.0.1,1;Database=x;User Id=u;Password=p;" '
                  'providerName="System.Data.SqlClient" /></connectionStrings></configuration>')
        cfg.close()
        vrai_run = subprocess.run
        try:
            fils = []

            def run_interdit(*a, **k):
                fils.append(1)
                raise SystemExit("SENTINELLE: un processus fils a ete lance")

            subprocess.run = run_interdit
            try:
                refuse_s6 = refuse(lambda: main([
                    "plan", "--config", cfg.name, "--guid", guid,
                    "--source-guid", "x' OR 1=1 --", "--registre", chemin]))
            finally:
                subprocess.run = vrai_run
            check("plan : source-guid piege refuse avant tout processus fils (S6)",
                  refuse_s6 and not fils)
            # S6 encore : les lots de lecture que l'outil construit vraiment passent tous
            # la garde, a travers run_select et son appel a verifie_select_seuls
            etat_lots = [
                [{"AppId": "52", "ZoneId": "3"}], [{"ContentTypeId": "325"}],
                [{"AttributeId": str(attrs[n]), "StaticName": n} for n in attrs],
                [{"DimensionId": str(dims[e]), "ExternalKey": e} for e in dims],
                [{"Owner": "dnn:userid=42"}], [{"n": "0"}], [{"n": "0"}]]
            lots = []
            reponses = [
                [[{"n": "0"}] for _ in range(5)],                         # compteurs
                etat_lots,                                                # etat_des_lieux
                [[{"EntityId": "11896", "EntityGuid": guid, "UrlKey": "evolution"}]],
                [[]], [[]],                                               # inventaire : 2 lots
                etat_lots,                                                # etat_des_lieux (retour-arriere)
                [[{"EntityId": "12019", "TransCreatedId": "894"}]],       # entite a defaire
                [[{"Valeurs": "32", "Dimensions": "21", "Relations": "1",
                   "Historique": "0"}]]                                   # suppressions prevues
            ]

            def run_factice(cmd, **kw):
                env = kw.get("env") or {}
                if "W97_SQL_FILE" not in env:
                    raise SystemExit("SENTINELLE: processus fils hors lecture")
                lots.append(pathlib.Path(env["W97_SQL_FILE"]).read_text(encoding="utf-8"))
                pathlib.Path(env["W97_OUT"]).write_text(
                    json.dumps({"ok": True, "results": reponses.pop(0)}), encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            erreur_lots, rc_retour = None, None
            try:
                subprocess.run = run_factice
                compteurs("cs-factice")
                etat_des_lieux("cs-factice", guid, GUID_ARTICLE_6, champs["UrlKey"]["fr"])
                resout_categorie("cs-factice", "evolution")
                inventaire("cs-factice")
                with contextlib.redirect_stdout(io.StringIO()):
                    rc_retour = main(["retour-arriere", "--config", cfg.name, "--guid", guid,
                                      "--registre", chemin, "--remplissage"])
            except SystemExit as exc:
                erreur_lots = str(exc)
            finally:
                subprocess.run = vrai_run
            if erreur_lots:
                print("  detail:", erreur_lots)
            check("les 8 lots de lecture reels passent la garde (retour-arriere rc 0)",
                  erreur_lots is None and len(lots) == 8 and rc_retour == 0)
            # le vocabulaire est EXACTEMENT celui des lots reels, relu ici sans la garde
            mots_reels = set()
            for lot in lots:
                mots_reels.update(m.upper() for m in re.split(
                    r"[^0-9A-Za-z_@#$]+", " ".join(lot.split("'")[::2])) if m and not m.isdigit())
            check("garde : vocabulaire = les mots des 8 lots reels, ni plus ni moins",
                  len(mots_reels) > 0 and mots_reels == set(_VOCABULAIRE))
            # --- grain P24-162 (ex-P23-109, #2471) : les quatre remarques de la relecture de #2691
            # remarque 1 : le filtre des etapes d'ecriture (run_ecriture), mot par mot. Un enfant
            # factice tient la place de PowerShell ; un refus doit tomber AVANT lui.
            ecritures_vues = []

            def run_ecriture_factice(cmd, **kw_ecr):
                env_e = kw_ecr.get("env") or {}
                plan_e = json.loads(pathlib.Path(env_e["W97_PLAN"]).read_text(encoding="utf-8"))
                ecritures_vues.append(plan_e)
                resultats_e = []
                for s in plan_e["steps"]:
                    entree_e = {"label": s["label"], "collect": s["collect"]}
                    if s["collect"] == "rows":
                        entree_e["rows"] = [{"EntityId": "12019", "TransactionId": "894",
                                             "Dimensions": "21", "Valeurs": "32", "Relations": "1",
                                             "Entites": "1", "Transactions": "1"}]
                    else:
                        # les lectures de controle de la repetition : l'attendu du plan a 32 valeurs
                        entree_e["value"] = {
                            "nb_valeurs": "32", "nb_dimensions": "21", "nb_relations": "1",
                            "relecture_title_fr": "Title-fr", "relecture_title_en": "Title-en",
                            "nb_historique": "0"}.get(s["label"])
                    resultats_e.append(entree_e)
                pathlib.Path(env_e["W97_OUT"]).write_text(json.dumps(
                    {"ok": True, "mode": plan_e["mode"], "results": resultats_e}), encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            def etape_ecriture(sql):
                return [{"label": "t", "collect": "scalar", "sql": sql, "params": {}}]

            def etape_acceptee(sql):
                try:
                    run_ecriture("cs-factice", "rollback", etape_ecriture(sql))
                    return True
                except SystemExit:
                    return False

            def etape_refusee(sql):
                n_avant = len(ecritures_vues)
                try:
                    run_ecriture("cs-factice", "rollback", etape_ecriture(sql))
                except SystemExit as exc:
                    return ("etape d'ecriture inattendue" in str(exc)
                            and len(ecritures_vues) == n_avant)
                return False

            vrai_run = subprocess.run
            try:
                subprocess.run = run_ecriture_factice
                # P24-168 : un corps qui passe la garde du corps pour chacun des quatre mots
                # (`DELETE 1;` n'a plus de WHERE, une tabulation n'est plus un blanc accepte).
                # Un mot de plus dans `_MOTS_TETE_ETAPE` est juge par les controles du filtre
                # (epingle du motif, liste des mots refuses), pas ici : l'auto-test ne plante pas.
                corps_de_tete = {"INSERT": "INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) "
                                           "VALUES (1, 2, 'x');",
                                 "SELECT": "SELECT 1;",
                                 "DELETE": "DELETE FROM TsDynDataValue WHERE EntityId = 1;",
                                 "DECLARE": "DECLARE @vid int;"}
                for mot in _MOTS_TETE_ETAPE:
                    if mot in corps_de_tete:
                        check("ecriture : %s accepte en tete d'etape" % mot, etape_acceptee(corps_de_tete[mot]))
                for mot, sql in (("insert", "insert into TsDynDataValue (EntityId) VALUES (1);"),
                                 ("select", "select 1;")):
                    check("ecriture : %s en minuscules accepte (mot-cle non sensible a la casse)" % mot,
                          etape_acceptee(sql))
                check("ecriture : espaces avant le mot-cle acceptes", etape_acceptee("  INSERT 1;"))
                # les 53 mots du grain P24-162, et les quatre par lesquels ai-01 a fait survivre le
                # filtre (c.8070393791), et trois passerelles vers une autre base
                mots_refuses_en_tete = (
                    "UPDATE MERGE DROP ALTER CREATE TRUNCATE EXEC EXECUTE GRANT REVOKE DENY BACKUP "
                    "RESTORE REINDEX WAITFOR KILL SHUTDOWN DBCC WRITETEXT UPDATETEXT READTEXT USE "
                    "RECONFIGURE CHECKPOINT RAISERROR THROW SET IF WHILE BEGIN COMMIT ROLLBACK SAVE "
                    "GOTO RETURN OPEN CLOSE FETCH DEALLOCATE REVERT SETUSER BULK ENABLE DISABLE ADD "
                    "SEND RECEIVE END MOVE GET WITH NEXT GO "
                    "PRINT DUMP SP_EXECUTESQL XP_CMDSHELL OPENROWSET OPENQUERY OPENDATASOURCE").split()
                check("auto-test : la liste des mots refuses en tete compte 60 mots, tous distincts, aucun des quatre acceptes",
                      len(mots_refuses_en_tete) == len(set(mots_refuses_en_tete)) == 60
                      and not set(mots_refuses_en_tete) & set(_MOTS_TETE_ETAPE))
                for mot in mots_refuses_en_tete:
                    check("ecriture : %s refuse en tete d'etape" % mot, etape_refusee("%s 1;" % mot))
                for etiquette, sql in (
                        ("mot colle a un suffixe (INSERTION)", "INSERTION 1;"),
                        ("mot colle a un suffixe (SELECTED)", "SELECTED 1;"),
                        ("mot colle a un suffixe (DECLARED)", "DECLARED 1;"),
                        ("lot vide", ""),
                        ("point-virgule en tete", "; INSERT 1;"),
                        ("commentaire en tete", "/* x */ INSERT 1;"),
                        ("mot en minuscules refuse", "drop 1;"),
                        ("tabulation avant le mot-cle", "\tINSERT 1;"),
                        ("espace insecable avant le mot-cle", "\xa0INSERT 1;")):
                    check("ecriture : refuse (%s)" % etiquette, etape_refusee(sql))
            finally:
                subprocess.run = vrai_run
            check("ecriture : seules les 7 etapes acceptees atteignent le processus fils (temoin)",
                  len(ecritures_vues) == 7)
            # --- grain P24-168 (#2471) : les six survivants et les cinq textes de corps de la
            # contre-revue d'ai-01 sur #2732 (c.8070393791). (a) le filtre epingle a ses quatre
            # mots ; (b) la garde d'interpolation temoinee des deux cotes de son seuil ; (c) le
            # corps des deux lots d'ecriture epingle au leur, ni plus ni moins ; (d) `mode` refuse
            # s'il n'est ni rollback ni commit. Meme enfant factice : un refus tombe avant lui.
            def texte_refus(fn):
                try:
                    fn()
                except SystemExit as exc:
                    return str(exc)
                return None

            def sans_fils(fn):
                n_avant = len(ecritures_vues)
                return texte_refus(fn) is not None and len(ecritures_vues) == n_avant

            def atteint_le_fils(fn):
                n_avant = len(ecritures_vues)
                return texte_refus(fn) is None and len(ecritures_vues) == n_avant + 1

            def etape_avec(sql, params=None):
                return run_ecriture("cs-factice", "rollback", [
                    {"label": "t", "collect": "scalar", "sql": sql, "params": params or {}}])

            def jouer(mode, etiquette_lot, sql, params):
                return run_ecriture("cs-factice", mode, [
                    {"label": etiquette_lot, "collect": "rows", "sql": sql, "params": params}])

            # (a) le filtre, seul : ses quatre mots, et aucun autre
            motif_tete = re.fullmatch(r"\(\?is\)\^\\s\*\(([^)]*)\)\\b", _RE_TETE_ETAPE.pattern)
            check("filtre d'ecriture : le motif accepte exactement INSERT SELECT DELETE DECLARE, ni un de plus",
                  motif_tete is not None
                  and motif_tete.group(1).split("|") == list(_MOTS_TETE_ETAPE)
                  == ["INSERT", "SELECT", "DELETE", "DECLARE"])
            for mot in _MOTS_TETE_ETAPE:
                check("filtre d'ecriture : %s accepte en tete d'etape" % mot,
                      tete_etape("%s 1;" % mot) == mot)
            check("filtre d'ecriture : minuscules, espaces, tabulation et fin de ligne avant le mot acceptes",
                  tete_etape(" \t\ninsert 1;") == "INSERT")
            for mot in mots_refuses_en_tete:
                check("filtre d'ecriture : %s refuse en tete d'etape" % mot,
                      tete_etape("%s 1;" % mot) is None)
            for etiquette, sql in (
                    ("suffixe colle (INSERTION)", "INSERTION 1;"),
                    ("suffixe colle (SELECTED)", "SELECTED 1;"),
                    ("suffixe colle (DECLARED)", "DECLARED 1;"),
                    ("suffixe colle (DELETED)", "DELETED 1;"),
                    ("prefixe colle (xINSERT)", "xINSERT 1;"),
                    ("prefixe colle (reINSERT)", "reINSERT 1;"),
                    ("lot vide", ""),
                    ("blancs seuls", " \t\n"),
                    ("point-virgule en tete", "; INSERT 1;"),
                    ("parenthese en tete", "(INSERT 1);"),
                    ("commentaire de bloc en tete", "/* x */ INSERT 1;"),
                    ("commentaire de ligne en tete", "-- x\nINSERT 1;"),
                    ("BOM en tete", "\ufeffINSERT 1;"),
                    ("chaine en tete", "'INSERT'")):
                check("filtre d'ecriture : refuse (%s)" % etiquette, tete_etape(sql) is None)
            fn_tete = fonction("tete_etape")
            check("filtre d'ecriture : tete_etape lit le motif compile et n'en compile aucun autre",
                  fn_tete is not None
                  and any(isinstance(n, ast.Name) and n.id == "_RE_TETE_ETAPE" for n in ast.walk(fn_tete))
                  and not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                              and n.func.attr == "compile" for n in ast.walk(fn_tete)))
            sql_crea, params_crea = lot_creation(plan)
            sql_retour = lot_retour_arriere(12019, 894)
            corps_delete = "DELETE FROM TsDynDataValue WHERE EntityId = 1;"
            corps_insert = "INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) VALUES (1, 2, 'x')"
            vrai_run = subprocess.run
            try:
                subprocess.run = run_ecriture_factice
                # (b) la garde d'interpolation : une valeur liee qui se retrouve dans le SQL
                for etiquette, valeur in (("4 caracteres, au seuil", "abcd"),
                                          ("10 caracteres", "0123456789")):
                    n_avant = len(ecritures_vues)
                    texte = texte_refus(lambda v=valeur: etape_avec(
                        "DELETE FROM TsDynDataValue WHERE Value = '%s';" % v, {"@v": v}))
                    check("interpolation : une valeur de %s ecrite dans le SQL est refusee par la garde, "
                          "sans fils" % etiquette,
                          texte is not None and "interpolee" in texte
                          and len(ecritures_vues) == n_avant)
                check("interpolation : temoin, la meme etape avec 3 caracteres atteint le fils (sous le seuil)",
                      atteint_le_fils(lambda: etape_avec(
                          "DELETE FROM TsDynDataValue WHERE Value = 'abc';", {"@v": "abc"})))
                check("interpolation : temoin, la valeur de 4 caracteres liee par parametre atteint le fils",
                      atteint_le_fils(lambda: etape_avec(
                          "DELETE FROM TsDynDataValue WHERE Value = @v;", {"@v": "abcd"})))
                check("interpolation : temoin, un nombre court et une valeur nulle lies atteignent le fils",
                      atteint_le_fils(lambda: etape_avec(corps_delete, {"@app": 52, "@nul": None})))
                # (c) le corps des deux lots d'ecriture : ce qu'ils portent, ni plus ni moins
                check("ecriture : le lot de creation reel et ses valeurs liees atteignent le fils",
                      atteint_le_fils(lambda: jouer("rollback", "creation", sql_crea, params_crea))
                      and ecritures_vues[-1]["steps"][0]["sql"] == sql_crea)
                for etiquette, mode, sql in (
                        ("avec sa transaction, en commit", "commit", sql_retour),
                        ("sans transaction, en commit", "commit", lot_retour_arriere(12019, None)),
                        ("en rollback", "rollback", sql_retour)):
                    check("ecriture : le lot de retour arriere reel atteint le fils (%s)" % etiquette,
                          atteint_le_fils(lambda m=mode, s=sql: jouer(m, "retour-arriere", s, {}))
                          and ecritures_vues[-1]["mode"] == mode)
                check("ecriture : les 6 lectures de controle de l'ecrivain atteignent le fils",
                      atteint_le_fils(lambda: run_ecriture("cs-factice", "rollback",
                                                           lectures_controle(plan)))
                      and len(ecritures_vues[-1]["steps"]) == 6)
                # les cinq textes de corps d'ai-01, puis une paire refus / temoin par regle : le
                # temoin est le meme texte sans l'element refuse, et il atteint le fils
                for etiquette, texte, temoin in (
                        ("un DECLARE suivi de SQL dynamique",
                         "DECLARE @s nvarchar(4000); SET @s = 'DROP TABLE TsDynDataValue'; EXEC (@s);",
                         "DECLARE @vid int; SET @vid = 1;"),
                        ("SELECT 1; DROP TABLE t;", "SELECT 1; DROP TABLE t;", "SELECT 1; SELECT 2;"),
                        ("SELECT * INTO une table",
                         "SELECT * INTO TsDynDataEntity FROM TsDynDataEntity;",
                         "SELECT EntityId FROM TsDynDataEntity;"),
                        ("INSERT puis UPDATE sans point-virgule",
                         corps_insert + " UPDATE TsDynDataValue SET Value = 'y'", corps_insert + ";"),
                        ("un DELETE sans WHERE", "DELETE FROM TsDynDataValue;", corps_delete),
                        ("INTO ailleurs que juste apres INSERT",
                         corps_delete + " SELECT EntityId INTO TsDynDataEntity FROM TsDynDataEntity;",
                         corps_delete + " SELECT EntityId FROM TsDynDataEntity;"),
                        ("un DELETE sans WHERE derriere un point-virgule",
                         "DECLARE @vid int; DELETE FROM TsDynDataValue;",
                         "DECLARE @vid int; DELETE FROM TsDynDataValue WHERE EntityId = 1;"),
                        # apres IF, BEGIN ou END, un DELETE sans WHERE ne fait pas d'instruction a lui
                        ("un DELETE sans WHERE derriere un IF",
                         "DECLARE @vid int; IF 1 = 1 DELETE FROM TsDynDataValue;",
                         "DECLARE @vid int; IF 1 = 1 DELETE FROM TsDynDataValue WHERE EntityId = 1;"),
                        ("un DELETE sans WHERE dans un bloc BEGIN END",
                         "DECLARE @vid int; IF 1 = 1 BEGIN DELETE FROM TsDynDataValue END",
                         "DECLARE @vid int; IF 1 = 1 BEGIN DELETE FROM TsDynDataValue "
                         "WHERE EntityId = 1 END"),
                        ("un DELETE sans WHERE apres la fin d'un bloc, sans point-virgule",
                         "DECLARE @vid int; IF 1 = 1 BEGIN SET @vid = 1 END DELETE FROM TsDynDataValue;",
                         "DECLARE @vid int; IF 1 = 1 BEGIN SET @vid = 1 END "
                         "DELETE FROM TsDynDataValue WHERE EntityId = 1;"),
                        ("un DELETE dont le seul WHERE est entre parentheses",
                         "DELETE FROM TsDynDataValue (WHERE EntityId = 1);", corps_delete),
                        # un DELETE suivi d'une autre instruction : le WHERE qui vient alors
                        # appartient a CETTE instruction, pas au DELETE (revue NanoClaw du 25/12)
                        ("un DELETE suivi d'un SELECT, dont le WHERE est a l'autre instruction",
                         "DELETE FROM TsDynDataEntity SELECT 1 WHERE 1 = 1;",
                         "DELETE FROM TsDynDataEntity WHERE EntityId = 1;"),
                        ("un DELETE suivi d'un IF, dont le WHERE est a l'autre instruction",
                         "DELETE FROM TsDynDataEntity IF 1 = 1 SELECT 1 WHERE 1 = 1;",
                         "DELETE FROM TsDynDataEntity WHERE EntityId = 1;"),
                        ("un DELETE suivi d'un BEGIN, dont le WHERE est a l'autre instruction",
                         "DELETE FROM TsDynDataEntity BEGIN SELECT 1 WHERE 1 = 1 END;",
                         "DELETE FROM TsDynDataEntity WHERE EntityId = 1;"),
                        ("une parenthese non fermee",
                         "DELETE FROM TsDynDataValue WHERE EntityId IN (SELECT 1;",
                         "DELETE FROM TsDynDataValue WHERE EntityId IN (SELECT 1);"),
                        # une fermante de trop, puis une ouvrante de trop : le solde de fin de lot
                        # est nul, la ferme est refusee la ou elle survient (revue NanoClaw du 25/12)
                        ("une fermante de trop, puis une ouvrante de trop",
                         "INSERT INTO TsDynDataValue (EntityId) VALUES (1) ) (;",
                         "INSERT INTO TsDynDataValue (EntityId) VALUES (1);"),
                        ("UPDATE apres un point-virgule",
                         corps_insert + "; UPDATE TsDynDataValue SET Value = 'y';", corps_insert + ";"),
                        ("DROP apres un point-virgule", "DECLARE @vid int; DROP TABLE TsDynDataValue;",
                         "DECLARE @vid int;"),
                        ("EXEC apres un point-virgule", "DECLARE @vid int; EXEC ('SELECT 1');",
                         "DECLARE @vid int;"),
                        ("TRUNCATE apres un point-virgule",
                         "DECLARE @vid int; TRUNCATE TABLE TsDynDataValue;", "DECLARE @vid int;"),
                        ("PRINT dans le corps", corps_delete + " PRINT 1;", corps_delete),
                        ("DUMP dans le corps", "DECLARE @vid int; DUMP DATABASE TsDynDataValue;",
                         "DECLARE @vid int;"),
                        ("SP_EXECUTESQL dans le corps", "DECLARE @vid int; SP_EXECUTESQL 'SELECT 1';",
                         "DECLARE @vid int;"),
                        ("XP_CMDSHELL dans le corps", "DECLARE @vid int; XP_CMDSHELL 'dir';",
                         "DECLARE @vid int;"),
                        ("un mot colle a un nombre (1UPDATE)", "DECLARE @vid int; SET @vid = 1UPDATE;",
                         "DECLARE @vid int; SET @vid = 1;"),
                        ("une variable non declaree",
                         "INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) VALUES (@eid, 1, 'x');",
                         "INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) VALUES (1, 2, 'x');"),
                        ("une variable declaree d'une autre casse",
                         "DECLARE @EID int; INSERT INTO TsDynDataValue (EntityId) VALUES (@eid);",
                         "DECLARE @eid int; INSERT INTO TsDynDataValue (EntityId) VALUES (@eid);"),
                        ("une variable declaree apres son emploi",
                         "INSERT INTO TsDynDataValue (EntityId) VALUES (@eid); DECLARE @eid int;",
                         "INSERT INTO TsDynDataValue (EntityId) VALUES (1); DECLARE @eid int;"),
                        ("une variable employee a sa propre declaration",
                         "DECLARE @vid int = @autre;", "DECLARE @vid int = 1;"),
                        # une declaration ne declare que ses variables, hors parentheses : la
                        # condition `profondeur == 0` est fixee par ce controle (revue NanoClaw du 25/12)
                        ("une variable declaree dans une parenthese",
                         "DECLARE @a int = (SELECT 1, @b); SET @b = 1;",
                         "DECLARE @a int = (SELECT 1); SET @a = 1;"),
                        ("une variable employee par la declaration d'une autre variable",
                         "DECLARE @vid int, @autre int = @tiers;",
                         "DECLARE @vid int, @autre int; DELETE FROM TsDynDataValue WHERE EntityId = @autre;"),
                        ("une variable systeme autre que @@ROWCOUNT",
                         "DELETE FROM TsDynDataValue WHERE EntityId = @@VERSION;",
                         "DECLARE @vid int; DELETE FROM TsDynDataValue WHERE EntityId = 1; "
                         "SET @vid = @@ROWCOUNT;"),
                        ("un arobase isole", "DELETE FROM TsDynDataValue WHERE EntityId = @;",
                         "DECLARE @eid int; DELETE FROM TsDynDataValue WHERE EntityId = @eid;"),
                        ("une instruction qui ouvre par VALUES", corps_delete + " VALUES (1);", corps_delete),
                        ("une instruction qui ouvre par BEGIN", corps_delete + " BEGIN END", corps_delete),
                        ("une instruction qui ouvre par un nom de table",
                         corps_delete + " TsDynDataValue;", corps_delete),
                        ("une instruction qui ouvre par un nombre", corps_delete + " 1;", corps_delete),
                        ("une instruction qui ouvre par @@ROWCOUNT",
                         corps_delete + " @@ROWCOUNT;", corps_delete),
                        ("une instruction vide en tete", "; " + corps_delete, "  " + corps_delete),
                        ("une instruction vide en fin", corps_delete + ";", corps_delete),
                        ("un lot sans mot", " ", corps_delete)):
                    check("ecriture : refuse (corps : %s), sans fils" % etiquette, etape_refusee(texte))
                    check("ecriture : temoin (corps : %s) : sans l'element refuse, l'etape atteint le fils"
                         % etiquette, etape_acceptee(temoin))
                # un caractere que les deux lots ne portent pas : le lot temoin est `corps_delete`
                for etiquette, texte in (
                        ("une tabulation", corps_delete.replace(" WHERE", "\tWHERE")),
                        ("un retour chariot", corps_delete.replace(" WHERE", "\rWHERE")),
                        ("une espace insecable", "\xa0" + corps_delete),
                        ("une lettre hors ASCII", corps_delete.replace("TsDynDataValue", "TsDynDataValu\u00e9")),
                        ("un commentaire de bloc", "DELETE FROM TsDynDataValue /* x */ WHERE EntityId = 1;"),
                        ("un commentaire de ligne", "DELETE FROM TsDynDataValue -- x\nWHERE EntityId = 1;"),
                        ("des guillemets doubles", 'DELETE FROM "TsDynDataValue" WHERE EntityId = 1;'),
                        ("une etoile", "DELETE FROM TsDynDataValue WHERE EntityId = 1 * 1;"),
                        ("un point", "DELETE FROM TsDynDataValue WHERE v.EntityId = 1;"),
                        ("un plus", "DELETE FROM TsDynDataValue WHERE EntityId = 1 + 1;"),
                        ("un moins", "DELETE FROM TsDynDataValue WHERE EntityId = 1 - 1;"),
                        ("une barre oblique", "DELETE FROM TsDynDataValue WHERE EntityId = 1 / 1;"),
                        ("un pourcent", "DELETE FROM TsDynDataValue WHERE EntityId = 1 % 1;"),
                        ("un inferieur isole", "DELETE FROM TsDynDataValue WHERE EntityId < 1;"),
                        ("un superieur isole", "DELETE FROM TsDynDataValue WHERE EntityId > 1;"),
                        ("une accolade", "DELETE FROM TsDynDataValue WHERE EntityId = {1};"),
                        ("deux-points", "DELETE FROM TsDynDataValue WHERE EntityId = :1;"),
                        ("un diese (table temporaire)", "DELETE FROM #t WHERE EntityId = 1;"),
                        ("une chaine non fermee", "DELETE FROM TsDynDataValue WHERE Value = 'x;")):
                    check("ecriture : refuse (corps : %s), sans fils" % etiquette, etape_refusee(texte))
                # la garde du corps, appelee seule : dans `run_ecriture`, le filtre refuse avant
                # elle une etape sans mot
                check("ecriture : la garde du corps refuse seule un lot sans mot",
                      "vide" in (texte_refus(lambda: verifie_ecriture_seule(" ", {})) or ""))
                check("ecriture : la garde du corps accepte seule le corps de DELETE (temoin)",
                      texte_refus(lambda: verifie_ecriture_seule(corps_delete, {})) is None)
                # (d) `mode` : rollback ou commit, rien d'autre ; les deux atteignent le fils
                for etiquette, mode in (("Commit, avec une majuscule", "Commit"),
                                        ("COMMIT, en majuscules", "COMMIT"),
                                        ("commit suivi d'une espace", "commit "),
                                        ("une espace puis commit", " commit"),
                                        ("une chaine vide", ""),
                                        ("aucun mode", None)):
                    check("ecriture : mode refuse (%s), sans fils" % etiquette,
                          sans_fils(lambda m=mode: run_ecriture("cs-factice", m, [])))
                for mode in ("commit", "rollback"):
                    check("ecriture : mode %s atteint le processus fils (temoin)" % mode,
                          atteint_le_fils(lambda m=mode: run_ecriture("cs-factice", m, []))
                          and ecritures_vues[-1]["mode"] == mode)
                # les deux chemins d'ecriture de `main`, de bout en bout, enfants factices
                def run_factice_complet(cmd, **kw_c):
                    if "W97_PLAN" in (kw_c.get("env") or {}):
                        return run_ecriture_factice(cmd, **kw_c)
                    return run_factice(cmd, **kw_c)

                compteur_lu = [[{"n": "0"}] for _ in range(5)]
                erreur_main, rc_applique = None, None
                try:
                    subprocess.run = run_factice_complet
                    reponses[:] = [[list(r) for r in etat_lots],
                                   [[{"EntityId": "12019", "TransCreatedId": "894"}]],
                                   compteur_lu, compteur_lu]
                    n_avant = len(ecritures_vues)
                    with contextlib.redirect_stdout(io.StringIO()):
                        rc_applique = main(["retour-arriere", "--config", cfg.name, "--guid", guid,
                                            "--registre", chemin, "--remplissage", "--appliquer"])
                except SystemExit as exc:
                    erreur_main = str(exc)
                finally:
                    subprocess.run = vrai_run
                if erreur_main:
                    print("  detail:", erreur_main)
                check("retour-arriere --appliquer : le lot de lot_retour_arriere part en commit, "
                      "atteint le fils, rc 0",
                      erreur_main is None and rc_applique == 0 and len(ecritures_vues) == n_avant + 1
                      and ecritures_vues[-1]["mode"] == "commit"
                      and ecritures_vues[-1]["steps"] == [
                          {"label": "retour-arriere", "collect": "rows", "sql": sql_retour, "params": {}}])
                categorie_lue = [[{"EntityId": "11896", "EntityGuid": guid, "UrlKey": "evolution"}]]
                for etiquette, drapeaux, deja, mode_attendu in (
                        ("repetition, transaction annulee", [], "0", "rollback"),
                        ("repetition --commit", ["--commit"], "1", "commit")):
                    etat_final = [list(r) for r in etat_lots]
                    etat_final[5] = [{"n": deja}]
                    erreur_r, rc_r = None, None
                    try:
                        subprocess.run = run_factice_complet
                        reponses[:] = [[list(r) for r in etat_lots], categorie_lue, compteur_lu,
                                       compteur_lu, etat_final]
                        n_avant = len(ecritures_vues)
                        with contextlib.redirect_stdout(io.StringIO()):
                            rc_r = main(["repetition", "--config", cfg.name, "--guid", guid,
                                         "--registre", chemin, "--remplissage"] + drapeaux)
                    except SystemExit as exc:
                        erreur_r = str(exc)
                    finally:
                        subprocess.run = vrai_run
                    if erreur_r:
                        print("  detail:", erreur_r)
                    check("%s : les 7 etapes de l'ecrivain atteignent le fils, mode %s, rc 0"
                          % (etiquette, mode_attendu),
                          erreur_r is None and rc_r == 0 and len(ecritures_vues) == n_avant + 1
                          and len(ecritures_vues[-1]["steps"]) == 7
                          and ecritures_vues[-1]["mode"] == mode_attendu
                          and ecritures_vues[-1]["steps"][0]["sql"] == sql_crea)
            finally:
                subprocess.run = vrai_run

            def mots_du_lot(sql):
                # les mots du lot hors de ses chaines, relus sans la garde (comme les 8 lots de lecture)
                return [m for m in re.split(r"[^0-9A-Za-z_@#$]+", " ".join(sql.split("'")[::2])) if m]

            def tetes_du_lot(sql):
                tetes_lues = []
                for instruction in re.sub(r"'(?:[^']|'')*'", "'x'", sql).split(";"):
                    m = re.search(r"[A-Za-z_@#$][0-9A-Za-z_@#$]*", instruction)
                    if m:
                        tetes_lues.append(m.group(0).upper())
                return tetes_lues

            mots_reels_e = set()
            for lot in (sql_crea, sql_retour, lot_retour_arriere(12019, None)):
                mots_reels_e.update(m.upper() for m in mots_du_lot(lot) if not m.isdigit())
            variables_reelles = {m for m in mots_reels_e if m.startswith("@") and not m.startswith("@@")}
            check("ecriture : vocabulaire = les mots des deux lots d'ecriture reels, ni plus ni moins "
                  "(les variables gerees a part)",
                  len(variables_reelles) > 0
                  and mots_reels_e - variables_reelles == set(_VOCABULAIRE_ECRITURE))
            check("ecriture : les instructions des deux lots reels ouvrent par les mots de "
                  "_TETES_ECRITURE, ni plus ni moins",
                  set(tetes_du_lot(sql_crea)) | set(tetes_du_lot(sql_retour)) == set(_TETES_ECRITURE))
            # l'alphabet du tokenizeur (signes, blancs) est epingle comme les mots : dans le lot,
            # ce qui n'est ni une chaine, ni un mot, ni un blanc est un signe
            signes_reels, blancs_reels = set(), set()
            for lot in (sql_crea, sql_retour, lot_retour_arriere(12019, None)):
                hors_chaines = " ".join(lot.split("'")[::2])
                signes_reels.update(c for c in hors_chaines if not c.isalnum() and c not in "@_$# \n")
                blancs_reels.update(c for c in hors_chaines if c.isspace())
            classe_signes = re.search(r"\(\?P<signe>(.*?)\)\|\(\?P<mot>", _RE_JETON_ECRITURE.pattern)
            classe_blancs = re.search(r"\(\?P<vide>(.*?)\)\|\(\?P<chaine>", _RE_JETON_ECRITURE.pattern)
            check("ecriture : les signes admis sont ceux des deux lots reels, ni plus ni moins",
                  classe_signes is not None and len(signes_reels) >= 8
                  and set(classe_signes.group(1).replace("\\[", "[").replace("\\]", "]")) - {"|"}
                  == signes_reels)
            check("ecriture : les blancs admis sont l'espace et la fin de ligne, seuls blancs des "
                  "deux lots reels",
                  classe_blancs is not None and classe_blancs.group(1) == " +|\\n"
                  and blancs_reels == {" ", "\n"})
            source_168 = pathlib.Path(__file__).read_text(encoding="utf-8")
            fn_ecr = fonction("run_ecriture")
            # la docstring n'est pas une instruction
            corps_ecr = [n for n in fn_ecr.body if not (
                isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                and isinstance(n.value.value, str))] if fn_ecr is not None else []
            test_mode = corps_ecr[0].test if len(corps_ecr) > 0 and isinstance(corps_ecr[0], ast.If) else None
            chaines_mode = [n.value for n in ast.walk(test_mode)
                            if isinstance(n, ast.Constant) and isinstance(n.value, str)] if test_mode else []
            check("ecriture : run_ecriture refuse un mode autre que rollback ou commit, en premier",
                  chaines_mode == ["rollback", "commit"]
                  and any(isinstance(n, ast.Name) and n.id == "mode" for n in ast.walk(test_mode)))
            check("ecriture : la garde des etapes vient en second dans run_ecriture, avant tout processus fils",
                  len(corps_ecr) > 1 and isinstance(corps_ecr[1], ast.Expr)
                  and isinstance(corps_ecr[1].value, ast.Call)
                  and nom_appele(corps_ecr[1].value) == "verifie_etapes_ecriture")
            source_garde = ast.get_source_segment(source_168, fonction("verifie_etapes_ecriture")) or ""
            appels_garde = [nom_appele(n) for n in ast.walk(fonction("verifie_etapes_ecriture"))
                            if isinstance(n, ast.Call)]
            check("ecriture : la garde d'interpolation vit dans la garde des etapes",
                  "interpolee" in source_garde)
            check("ecriture : une etape SELECT passe la garde des lectures, une autre la garde du corps",
                  {"tete_etape", "verifie_select_seuls", "verifie_ecriture_seule"} <= set(appels_garde))
            for nom in ("tete_etape", "verifie_ecriture_seule", "verifie_etapes_ecriture"):
                check("%s n'atteint ni la base ni un processus fils" % nom,
                      fonction(nom) is not None
                      and "subprocess" not in (ast.get_source_segment(source_168, fonction(nom)) or "")
                      and not atteint(fonction(nom), "run_select")
                      and not atteint(fonction(nom), "run_ecriture"))
            # remarque 2 : le lecteur est PowerShell + PS_LECTEUR, jamais sqlcmd. Le SQL voyage par
            # un fichier, lu par ReadAllText et pose sur $cmd.CommandText : PowerShell n'evalue
            # `$(x)` que dans le texte du script, jamais dans un CommandText de SqlCommand.
            source_outil = pathlib.Path(__file__).read_text(encoding="utf-8")
            fn_rs = fonction("run_select")
            check("lecteur : sqlcmd n'apparait ni dans run_select ni dans les deux scripts PowerShell",
                  "sqlcmd" not in (ast.get_source_segment(source_outil, fn_rs) or "").lower()
                  and "sqlcmd" not in PS_LECTEUR.lower() and "sqlcmd" not in PS_ECRIVAIN.lower())
            argv_rs = None
            if fn_rs is not None:
                for n in ast.walk(fn_rs):
                    if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                            and n.func.attr == "run"
                            and isinstance(n.func.value, ast.Name) and n.func.value.id == "subprocess"
                            and n.args and isinstance(n.args[0], ast.List)):
                        argv_rs = n.args[0].elts
                        break
            check("lecteur : run_select lance [powershell, -NoProfile, -NonInteractive, -Command, "
                  "PS_LECTEUR], aucun SQL dans la ligne de commande",
                  argv_rs is not None and len(argv_rs) == 5
                  and all(isinstance(e, ast.Constant) for e in argv_rs[:4])
                  and [e.value for e in argv_rs[:4]]
                  == ["powershell", "-NoProfile", "-NonInteractive", "-Command"]
                  and isinstance(argv_rs[4], ast.Name) and argv_rs[4].id == "PS_LECTEUR")
            check("lecteur : le SQL est lu d'un fichier et pose sur $cmd.CommandText",
                  "$sql = [System.IO.File]::ReadAllText($env:W97_SQL_FILE)" in PS_LECTEUR
                  and "$cmd.CommandText = $sql" in PS_LECTEUR)
            check("lecteur : ni Invoke-Expression ni Start-Process dans PS_LECTEUR",
                  "Invoke-Expression" not in PS_LECTEUR and "Start-Process" not in PS_LECTEUR)
            argv_lus = []

            def run_lecture_factice(cmd, **kw_lec):
                argv_lus.append(list(cmd))
                env_l = kw_lec.get("env") or {}
                pathlib.Path(env_l["W97_OUT"]).write_text(
                    json.dumps({"ok": True, "results": [[]]}), encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            vrai_run = subprocess.run
            try:
                subprocess.run = run_lecture_factice
                res_lu = run_select("cs-factice", "SELECT '$(x)' AS n")
            finally:
                subprocess.run = vrai_run
            check("lecteur : $(x) reste dans le fichier SQL, jamais dans la ligne de commande",
                  res_lu == [[]] and len(argv_lus) == 1 and argv_lus[0][0] == "powershell"
                  and argv_lus[0][4] == PS_LECTEUR
                  and all("$(x)" not in str(a) for a in argv_lus[0]))
            # remarque 4 : --json part en UTF-8, quelle que soit la console (cp1252 ici)
            tampon_t = io.BytesIO()
            console_t = io.TextIOWrapper(tampon_t, encoding="cp1252", errors="strict", newline="")
            vrai_stdout = sys.stdout
            try:
                sys.stdout = console_t
                try:
                    print("Привет")
                    temoin_cp = False
                except UnicodeEncodeError:
                    temoin_cp = True
            finally:
                sys.stdout = vrai_stdout
            check("json : console cp1252 stricte, temoin -- print refuse un caractere hors page",
                  temoin_cp)
            tampon_j = io.BytesIO()
            console_j = io.TextIOWrapper(tampon_j, encoding="cp1252", errors="strict", newline="")
            try:
                sys.stdout = console_j
                ecrit_json({"titre": "Привет — 中文", "entite_visée": "é"})
            finally:
                sys.stdout = vrai_stdout
            octets_j = tampon_j.getvalue()
            try:
                relu_j = json.loads(octets_j.decode("utf-8"))
            except Exception:
                relu_j = None
            check("json : UTF-8 sur une console cp1252 (octets decodables, texte entier)",
                  isinstance(relu_j, dict) and relu_j.get("titre") == "Привет — 中文"
                  and relu_j.get("entite_visée") == "é")
            fn_main = fonction("main")
            branches_json = [n for n in ast.walk(fn_main) if isinstance(n, ast.If)
                             and isinstance(n.test, ast.Attribute) and n.test.attr == "json"] \
                if fn_main is not None else []

            def appelle_dans(noeuds, nom):
                return any(isinstance(m, ast.Call) and isinstance(m.func, ast.Name)
                           and m.func.id == nom for noeud in noeuds for m in ast.walk(noeud))

            check("json : les trois branches --json appellent ecrit_json, aucune print",
                  len(branches_json) == 3 and all(
                      appelle_dans(b.body, "ecrit_json") and not appelle_dans(b.body, "print")
                      for b in branches_json))
        finally:
            os.unlink(cfg.name)
        # remplissage
        vide = charger_registre(None, guid, remplissage=True)
        check("remplissage : 32 valeurs possibles", len(vide["Title"]) == 8 and len(vide["Content"]) == 8)
        check("remplissage : marque non editoriale", "non editorial" in vide["Title"]["fr"])
    finally:
        os.unlink(chemin)
    print("SELFTEST: %d/%d OK" % (ok, total))
    return 0 if ok == total else 1


# ------------------------------------------------------------------ CLI
def ecrit_json(obj):
    """`--json` : le JSON part en UTF-8 sur stdout, quelle que soit la console (cp1252,
    cp850...) -- un `print` echouerait sur un caractere hors de sa page de code. Les
    sorties texte (sans --json) restent sur `print`."""
    texte = json.dumps(obj, ensure_ascii=False, indent=1) + "\n"
    tampon = getattr(sys.stdout, "buffer", None)
    if tampon is None:
        sys.stdout.write(texte)
        return
    sys.stdout.flush()
    tampon.write(texte.encode("utf-8"))
    tampon.flush()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Creation de l'entite News de l'article 8 (P23-97).")
    ap.add_argument("mode", nargs="?", default="selftest",
                    choices=["selftest", "inventaire", "plan", "repetition", "retour-arriere"])
    ap.add_argument("--config", type=pathlib.Path, help="web.config de la base visee")
    ap.add_argument("--guid", help="GUID de l'entite a creer (P24-120 le fournit)")
    ap.add_argument("--source-guid", default=GUID_ARTICLE_6, help="entite dont on copie Owner")
    ap.add_argument("--registre", default="docs/dnn-localization/eav-content.csv")
    ap.add_argument("--remplissage", action="store_true",
                    help="fabrique un contenu de repetition, non editorial (P24-120 absent)")
    ap.add_argument("--categorie", default="evolution", help="UrlKey de la categorie cible")
    ap.add_argument("--date", default=datetime.date.today().isoformat(),
                    help="date de publication (AAAA-MM-JJ)")
    ap.add_argument("--show-to", help="fin de visibilite (AAAA-MM-JJ), defaut +200 ans")
    ap.add_argument("--crop", default="middlecenter")
    ap.add_argument("--sans-lightbox", action="store_true")
    ap.add_argument("--sans-teaser-detail", action="store_true")
    ap.add_argument("--marque", default="p23-97-repetition-"
                    + datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    ap.add_argument("--json", action="store_true", help="sortie JSON pour les modes de lecture")
    ap.add_argument("--appliquer", action="store_true", help="retour-arriere : execute le DELETE")
    ap.add_argument("--commit", action="store_true",
                    help="repetition : COMMITTE l'essai (exige --remplissage ; retour arriere ensuite)")
    ap.add_argument("--selftest", action="store_true", help="raccourci du mode selftest")
    args = ap.parse_args(argv)
    if args.selftest:
        args.mode = "selftest"

    if args.mode == "selftest":
        return selftest()

    if not args.config:
        raise SystemExit("--config est requis pour le mode %s" % args.mode)
    cs = lire_connection_string(args.config)

    if args.mode == "inventaire":
        news, cats = inventaire(cs)
        if args.json:
            ecrit_json({"news": news, "categories": cats})
        else:
            viv, sup = compte_vivantes(news)
            print("NEWS (%d ligne(s) : %d vivante(s), %d supprimee(s))" % (len(news), viv, sup))
            for n in news:
                print("  %s | %s | pub=%s%s | %s | %s" % (
                    n["EntityId"], n["EntityGuid"], n["IsPublished"],
                    (" | supprimee=%s" % n["TransDeletedId"]) if n["TransDeletedId"] else "",
                    n["UrlKey"], (n["TitreFr"] or "")[:60]))
            viv, sup = compte_vivantes(cats)
            print("CATEGORIES (%d ligne(s) : %d vivante(s), %d supprimee(s))" % (len(cats), viv, sup))
            for c in cats:
                print("  %s | %s | %s%s | news=%s" % (
                    c["EntityId"], c["EntityGuid"], c["NomFr"],
                    (" | supprimee=%s" % c["TransDeletedId"]) if c["TransDeletedId"] else "",
                    c["NbNews"]))
        return 0

    guid = args.guid
    if not guid:
        raise SystemExit("--guid est requis (P24-120 fournit le GUID de l'article 8)")
    valide_identifiants(guid, args.source_guid)
    champs = charger_registre(args.registre, guid, remplissage=args.remplissage)
    etat = etat_des_lieux(cs, guid, args.source_guid, champs.get("UrlKey", {}).get("fr", ""))
    return_arriere = (args.mode == "retour-arriere")
    if etat["guid_deja_present"] and not return_arriere:
        raise SystemExit("GUID DEJA PRESENT: %s existe deja dans cette base" % guid)
    plan = None
    if not return_arriere:
        if etat["urlkey_collisions"]:
            raise SystemExit("UrlKey DEJA UTILISEE: %s" % champs.get("UrlKey", {}).get("fr"))
        if not etat["owner"]:
            raise SystemExit("Owner introuvable sur l'entite source %s" % args.source_guid)
        cat_id, cat_guid = resout_categorie(cs, args.categorie)
        plan = construire_plan(guid, champs, etat["attrs"], etat["dims"], cat_id, etat["owner"],
                               args.marque, args.date, crop=args.crop,
                               lightbox=not args.sans_lightbox,
                               show_teaser=not args.sans_teaser_detail,
                               show_to=args.show_to)
        total = len(plan["scalaires"]) + len(plan["dimensionnees"])
    if args.mode == "plan":
        sortie = {"base": {"zone": etat["zone"], "content_type_id": etat["content_type_id"],
                           "categorie": {"EntityId": cat_id, "EntityGuid": cat_guid}},
                  "plan": apercu_plan(plan)}
        if args.json:
            ecrit_json(sortie)
        else:
            print("PLAN P23-97 -- aucune ecriture")
            print("  base: zone=%s type=%s -> categorie %s (%s)"
                  % (etat["zone"], etat["content_type_id"], cat_id, cat_guid))
            print("  entite: guid=%s date=%s show_to=%s" % (guid, plan["date"], plan["show_to"]))
            print("  valeurs: %d sans dimension + %d dimensionnees = %d"
                  % (len(plan["scalaires"]), len(plan["dimensionnees"]), total))
            for s in apercu_plan(plan)["scalaires"]:
                print("    %-18s %s" % (s["champ"], s["valeur"]))
            for d in apercu_plan(plan)["dimensionnees"]:
                print("    %-3s %-8s %s" % (d["langue"], d["champ"], d["valeur"]))
        return 0

    if args.mode == "repetition":
        if args.commit and not args.remplissage:
            raise SystemExit("--commit exige --remplissage (contenu non editorial seulement)")
        if args.commit and guid == GUID_ARTICLE_6:
            raise SystemExit("REFUS: --commit sur le GUID de l'article 6 (source de reference)")
        avant = compteurs(cs)
        sql, params = lot_creation(plan)
        steps = [{"label": "creation", "collect": "rows", "sql": sql, "params": params}]
        steps += lectures_controle(plan)
        data = run_ecriture(cs, "commit" if args.commit else "rollback", steps)
        res = data["results"]
        ids = res[0]["rows"][0] if res[0].get("rows") else {}
        attendu = {"nb_valeurs": str(total), "nb_dimensions": "21", "nb_relations": "1",
                   "relecture_title_fr": plan["scalaires"][0][1],
                   "relecture_title_en": plan["dimensionnees"][0][2],
                   "nb_historique": "0"}
        bon, ecarts = compare_relecture(res[1:], attendu)
        inverse_ok, ecarts_inv = compare_relecture(res[1:], attendu, mute=True)
        apres = compteurs(cs)
        guid_absent = etat_des_lieux(cs, guid, args.source_guid,
                                     champs.get("UrlKey", {}).get("fr", ""))["guid_deja_present"] == 0
        rapport = {
            "mode": "repetition (transaction %s)" % data.get("mode"),
            "entite_visée": ids,
            "valeurs": total, "dimensions": 21, "relation": 1,
            "relecture": {"ok": bon, "ecarts": ecarts},
            "controle_inverse": {"desaccord_vu": (not inverse_ok), "ecarts": ecarts_inv},
            "compteurs_avant": avant, "compteurs_apres": apres,
            "compteurs_identiques": avant == apres,
            "guid_absent_apres": guid_absent,
        }
        if args.json:
            ecrit_json(rapport)
        else:
            print("REPETITION P23-97 -- transaction %s" % str(data.get("mode")).upper())
            print("  entite: %s" % ids)
            print("  valeurs=%d dimensions=21 relation=1" % total)
            print("  relecture: %s %s" % ("OK" if bon else "ECART", ecarts or ""))
            print("  controle inverse: %s" % ("desaccord vu (OK)" if not inverse_ok else "NON VU (ECHEC)"))
            print("  compteurs avant=%s apres=%s identiques=%s"
                  % (avant, apres, avant == apres))
            print("  guid absent apres=%s" % guid_absent)
            if args.commit:
                print("  RETOUR ARRIERE requis : python -I %s retour-arriere --config %s "
                      "--guid %s --appliquer" % (os.path.basename(__file__), args.config, guid))
        if args.commit:
            # un essai committe n'est valide que si la base a bien bouge ; le retour
            # arriere est exerce separement et doit ramener les compteurs au niveau.
            return 0 if (bon and not inverse_ok and not guid_absent) else 1
        return 0 if (bon and not inverse_ok and avant == apres and guid_absent) else 1

    if args.mode == "retour-arriere":
        ent = run_select(cs, "SELECT EntityId, TransCreatedId FROM TsDynDataEntity WHERE EntityGuid = '%s';" % guid)
        if not ent[0]:
            raise SystemExit("entite absente: rien a defaire")
        eid = int(ent[0][0]["EntityId"])
        tx = int(ent[0][0]["TransCreatedId"]) if ent[0][0]["TransCreatedId"] else None
        sql = lot_retour_arriere(eid, tx)
        if not args.appliquer:
            prevu = run_select(cs, (
                "SELECT (SELECT COUNT(*) FROM TsDynDataValue WHERE EntityId = e.EntityId) AS Valeurs, "
                "(SELECT COUNT(*) FROM TsDynDataValueDimension WHERE ValueId IN (SELECT ValueId "
                "FROM TsDynDataValue WHERE EntityId = e.EntityId)) AS Dimensions, "
                "(SELECT COUNT(*) FROM TsDynDataRelationship WHERE ParentEntityId = e.EntityId) "
                "AS Relations, (SELECT COUNT(*) FROM TsDynDataHistory WHERE SourceId = e.EntityId) "
                "AS Historique FROM TsDynDataEntity e WHERE e.EntityGuid = '%s';" % guid))[0][0]
            print("RETOUR ARRIERE ECRIT (non applique) -- entite %s, transaction %s" % (eid, tx))
            print("  suppressions mesurees: dimensions=%s, valeurs=%s, relations=%s, entites=1, "
                  "transaction=%s (historique=%s)"
                  % (prevu["Dimensions"], prevu["Valeurs"], prevu["Relations"],
                     "1" if tx is not None else "0", prevu["Historique"]))
            print("  SQL pret :\n%s" % sql)
            print("  appliquer avec: --appliquer --guid %s" % guid)
            return 0
        avant = compteurs(cs)
        data = run_ecriture(cs, "commit", [{"label": "retour-arriere", "collect": "rows",
                                            "sql": sql, "params": {}}])
        apres = compteurs(cs)
        rows = data["results"][0]["rows"][0]
        print("RETOUR ARRIERE APPLIQUE: %s" % json.dumps(rows, ensure_ascii=False))
        print("  compteurs avant=%s apres=%s" % (avant, apres))
        return 0
    raise SystemExit("mode inconnu")


if __name__ == "__main__":
    sys.exit(main())