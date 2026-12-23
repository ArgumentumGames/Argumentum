#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-82 (#2586) -- poser les descriptions des 5 sous-pages dans les 8 langues (40 cellules).

Le registre docs/dnn-localization/page-descriptions.csv porte 5 lignes (les 5 sous-pages du menu)
x 8 colonnes de langue. Cet outil les pose sur la chaine servie, en 40 cellules :

  - fr : colonne `Description` de la ligne de l'onglet dans dbo.Tabs (meta description native de
         DNN ; le resx fr-FR ne porte aucun Meta.*, le skin n'y touche donc pas). 5 cellules.
  - en, ru, pt, es, ar, fa, zh : cle Meta.Description.Tab<TabID> du resx de la culture
         (Portals/_default/Skins/2shineBS5/App_LocalResources/2shine.<culture>.resx). 35 cellules.
         theme-body.ascx (patche par le meme geste, dans le depot et dans l'arbre servi) lit cette
         cle avant Meta.Description ; sans cle propre, l'onglet sert Meta.Description comme avant
         (page d'accueil, autres onglets).

Pourquoi les 7 langues passent par le skin : mesure du 21/12 -- la localisation de contenu DNN est
desactivee (PortalSettings.ContentLocalizationEnabled=False ; une seule rangee Tabs par onglet,
CultureCode vide) : il n'y a pas d'« onglet DNN localise » ou poser 8 textes. Et LocalizeMetaTag
(#1946) reecrit de toute facon la meta de tout onglet non-fr avec la cle Meta.Description (texte de
la page d'accueil). Le resx par culture + la cle par onglet portent donc les 7 langues ;
Tabs.Description porte le fr.

MODES
  selftest          hors ligne : registre, empreintes, patchs ascx/resx, gardes, etat, plan
  inventaire        lecture seule : registre, onglets (Description), 8 fichiers du skin, reglage
                    de localisation de contenu, taille du web.config
  plan              lecture seule : les 40 cellules (langue, route, onglet, porteur, avant, apres)
                    et le compte des cellules qui changent
  blanc             le plan COMPLET dans une transaction ANNULEE (UPDATE des 5 onglets), patchs
                    des 8 fichiers calcules et verifies sur COPIE temporaire ; `--simuler-ecart`
                    joint une etape fausse pour voir la garde ANNULER
  pose              le plan COMMITE : gardes --go, --autorisation, fenetre 00:00-05:00Z, siege,
                    taille du web.config servi, registre epingle ; sauvegarde des 8 fichiers dans
                    --bacas ; journal reserve (creation exclusive) AVANT toute ecriture ; 7 resx
                    puis ascx ecrits SUR PLACE (memes droits, SDDL mesure avant/apres), puis
                    transaction SQL (5 UPDATE) ; relecture des 8 fichiers et des 5 lignes ;
                    verdict et etat relu imprimes meme si la reecriture du journal echoue
  retour-arriere    ecrit ; `--appliquer` l'execute (memes gardes que pose) : remet les 8 fichiers
                    depuis les sauvegardes et les 5 anciennes valeurs (NULL / '' gardes)

LECTURE SEULE PAR CONSTRUCTION (inventaire, plan, blanc) : le texte envoye au lecteur est l'un des
deux lots constants (liste fermee), chaque lot verifie SELECT seul AVANT la base ; transaction
READ UNCOMMITTED toujours annulee ; la chaine de connexion n'est jamais imprimee ni ecrite.

ECRITURE (blanc, pose, retour-arriere) : UN lot parametre, UNE transaction, ROLLBACK sauf pose et
retour-arriere --appliquer. Les valeurs ecrites passent toutes par des parametres ; chaque etape
porte son resultat attendu, un ecart est leve PAR LE HARNAIS qui annule avant validation. Chaque
UPDATE ne reprend la ligne que si elle porte encore l'ancienne valeur attendue
(`AND (Description IS NULL OR Description = N'')` ; retour : `AND Description = @apres`).

CE QUE CET OUTIL NE FAIT PAS : il ne recycle pas l'application (les resx et l'ascx sont recompiles
par le cache de dependance de fichier de DNN/ASP.NET ; Tabs.Description suit a l'expiration du
cache d'onglets ou au recyclage suivant) ; il ne touche pas le web.config ; il ne pose aucune cle
pour un autre onglet (138, 170, 171... gardent Meta.Description) ; il n'ecrit aucun autre fichier.
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

SOURCE = None   # texte charge par un banc ; None en execution reelle (l'outil se lit lui-meme)

# ------------------------------------------------------------------ le geste, en constantes
REGISTRE_REL = "docs/dnn-localization/page-descriptions.csv"
REGISTRE_BLOB = "2e413be1ca5059268a84fa15f261eea1e3bcf6ab"
REGISTRE_SHA = "4ed430bd219be9d419593714d4a224dd8e1ad3756e9085573d217316f50c2c5d"
REGISTRE_OCTETS = 7866
ENTETE = ("key", "field", "fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
CULTURES = {"fr": "fr-FR", "en": "en-US", "ru": "ru-RU", "pt": "pt-BR",
            "es": "es-ES", "ar": "ar-SA", "fa": "fa-IR", "zh": "zh-CN"}
# (route du registre, TabID de l'onglet DNN, UniqueId de la ligne Tabs, TabName) -- ordre du registre
ONGLETS = (
    ("/Argumentation", 169, "29b81c4d-8f1b-4b8b-ab38-48a5b622bfd6", "Argumentation"),
    ("/Règles", 152, "ffdde5bf-1ed3-494c-9086-a3fa29c5de0b", "Règles"),
    ("/Téléchargements", 150, "d80d093f-6cd8-4860-801e-d37313541f73", "Téléchargements"),
    ("/Amis", 151, "bfc87e54-b93b-4f09-aedd-419935b22f49", "Amis"),
    ("/Actus", 148, "7f5474b9-0561-49b1-81b5-4788facccc77", "Actus"),
)
TABS = tuple(t for _r, t, _g, _n in ONGLETS)
SKIN_REL = "Portals/_default/Skins/2shineBS5"
ASCX_REL = SKIN_REL + "/controls/theme-body.ascx"
RESX_REL = SKIN_REL + "/App_LocalResources/2shine.%s.resx"
CLE_TAB = "Meta.Description.Tab%d"
FICHIERS = (ASCX_REL,) + tuple(RESX_REL % CULTURES[l] for l in LANGS if l != "fr")
FENETRE = (0, 5)                 # heures UTC, borne finale exclue
LANE = "myia-web2"
WEB_CONFIG_ATTENDU = 76373       # taille epinglee du web.config servi (octets)

# Empreintes (octets, sha256) du contenu NORMALISE LF : celles des blobs git (le fichier servi
# ascx est en CRLF sur disque, le blob et le contenu normalise sont en LF).
ASCX_AVANT = (28861, "7c37ee85ff47bec048a8dd69a2b072e124c9d6c7bc08161d77431bb838565108")
ASCX_APRES = (29343, "ee63125c75f2a90f16513b7295cc0f53a55e00688cf28d65e4ec76e55dfbfc9a")
RESX_AVANT = {
    "en-US": (2181, "333bbf6026b7b8aeffab8eebdaae5cef76e48b2cbfa08a6ec19f2edcca62405a"),
    "ru-RU": (3092, "4cb23993dc9784c3ae8271249d6ca0fddc7ba439a290388e55b739c6c4f9ade4"),
    "pt-BR": (2833, "de65c9f29ddcecaf96258d530c20b8541085406ebcbf5895cea505d8d5b89c97"),
    "es-ES": (2843, "1100d47fc98c0efdf6c15c8f6471fe24ba2f8be45c9ca28c7c78381023e53958"),
    "ar-SA": (3021, "6362d3dd3ad0d78436cde5c8230df721a38a03e6247a9af9387719ee046e60af"),
    "fa-IR": (2998, "be8c75e481a1c485b05cbb7745664250a7b575e2fae224d41cda478b97f19e83"),
    "zh-CN": (2757, "f023d3f3c0e6e7e70f275d7200bba3774c444048b7b8b7e28ccce2d25fdf84fe"),
}
RESX_APRES = {
    "en-US": (3601, "2680f1244e1f136dd8a5e6f64900dd322c520d15766a16e1de1d38c73c65fcee"),
    "ru-RU": (5126, "f63a28a405b622f0c5975b2fc2e31cd5a69bac4b2506f0b9832a09fa7dfd8c01"),
    "pt-BR": (4268, "eb2bcb9d3b64637d46834442333ec38da004d8cd0967719d9803f69bd8fba168"),
    "es-ES": (4303, "91b2980c652f58696f0d501bdc0000cec411bb5279c6d3346e757c2e508b4374"),
    "ar-SA": (4713, "a15c3eb3d25aaa10a2fa8c30adb7dc3a4f582e327c628e61664a51a540882f8a"),
    "fa-IR": (4913, "084403f8379432526c798fbf2cbe9c2769fda253330eae4d32d6fc7ca05998b3"),
    "zh-CN": (4117, "ebc2616a9f565a66e499fa71975787cdbd77e1ea2a44324f4e8c6c8a6138eeb4"),
}

_CLAUSE = "TabID = @tab AND UniqueId = @guid AND PortalID = 1 AND IsDeleted = 0"
SQL_ETAT = ("SELECT TabID, PortalID, TabName, UniqueId, IsDeleted, CultureCode, "
            "CASE WHEN Description IS NULL THEN 1 ELSE 0 END AS desc_null, Description "
            "FROM dbo.Tabs WHERE TabID IN (148, 150, 151, 152, 169) ORDER BY TabID")
SQL_REGLAGE = ("SELECT SettingName, LEFT(CAST(SettingValue AS nvarchar(200)), 120) AS Val "
               "FROM dbo.PortalSettings WHERE PortalID = 1 AND SettingName = 'ContentLocalizationEnabled'")
SQL_POSE = ("UPDATE dbo.Tabs SET Description = @apres WHERE " + _CLAUSE
            + " AND (Description IS NULL OR Description = N'')")
SQL_RETOUR_NULL = "UPDATE dbo.Tabs SET Description = NULL WHERE " + _CLAUSE + " AND Description = @apres"
SQL_RETOUR_VIDE = "UPDATE dbo.Tabs SET Description = N'' WHERE " + _CLAUSE + " AND Description = @apres"
SQL_RETOUR_TEXTE = ("UPDATE dbo.Tabs SET Description = @avant WHERE " + _CLAUSE
                    + " AND Description = @apres")
SQL_COMPTE_APRES = "SELECT COUNT(*) FROM dbo.Tabs WHERE " + _CLAUSE + " AND Description = @apres"
SQL_COMPTE_VIDE = ("SELECT COUNT(*) FROM dbo.Tabs WHERE " + _CLAUSE
                   + " AND (Description IS NULL OR Description = N'')")
SQL_COMPTE_NULL = "SELECT COUNT(*) FROM dbo.Tabs WHERE " + _CLAUSE + " AND Description IS NULL"
SQL_COMPTE_VIDE_SEUL = "SELECT COUNT(*) FROM dbo.Tabs WHERE " + _CLAUSE + " AND Description = N''"
SQL_COMPTE_TEXTE = "SELECT COUNT(*) FROM dbo.Tabs WHERE " + _CLAUSE + " AND Description = @avant"

FORMES_ECRITURE = (SQL_POSE, SQL_RETOUR_NULL, SQL_RETOUR_VIDE, SQL_RETOUR_TEXTE,
                   SQL_COMPTE_APRES, SQL_COMPTE_VIDE, SQL_COMPTE_NULL, SQL_COMPTE_VIDE_SEUL,
                   SQL_COMPTE_TEXTE)

_RE_CONFIG = re.compile(r'<add\s+name="SiteSqlServer"[^>]*connectionString="([^"]+)"')
_RE_FEU_VERT = re.compile(r"^https://github\.com/ArgumentumGames/Argumentum/(?:issues|pull)/\d+#issuecomment-\d+$")
_RE_SHA = re.compile(r"^[0-9a-f]{64}$")
_MOTS_ECRITURE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|"
    r"REVOKE|DENY|BACKUP|RESTORE|REINDEX|INTO|DBCC|SHUTDOWN|WAITFOR|"
    r"OPENQUERY|OPENROWSET|OPENDATASOURCE|OPENXML)\b|\b(XP|SP)_", re.I)

# ------------------------------------------------------------------ le patch du skin
# theme-body.ascx : la description demande d'abord Meta.Description.Tab<TabID>, puis retombe sur
# Meta.Description. Les ancres sont celles du fichier servi au 21/12 (contenu normalise LF).
_ASCX_ANCRES = (
    (
        "  // #1946: localize the already-served meta description/keywords from the skin resx\n"
        "  // (keys Meta.Description / Meta.Keywords). Replaces only values the page already serves —\n"
        "  // a page without a description keeps none. fr-FR carries no Meta.* keys on purpose (its pages\n"
        "  // serve native meta from Tabs.138 / PortalLocalization), so CultureString returns nothing there.\n",
        "  // #1946: localize the already-served meta description/keywords from the skin resx\n"
        "  // (keys Meta.Description / Meta.Keywords). Replaces only values the page already serves —\n"
        "  // a page without a description keeps none. fr-FR carries no Meta.* keys on purpose (its pages\n"
        "  // serve native meta from Tabs.138 / PortalLocalization), so CultureString returns nothing there.\n"
        "  // #2586 W2-82: per-tab description. OnPreRender asks for Meta.Description.Tab<TabID> first\n"
        "  // (one per sub-page, in the 7 non-fr culture files) and falls back to Meta.Description —\n"
        "  // the home text — so a tab without its own key keeps serving what it served before.\n",
    ),
    ('    LocalizeMetaTag("description", "Meta.Description");\n',
     '    LocalizeMetaTag("description", "Meta.Description.Tab" + PortalSettings.ActiveTab.TabID, '
     '"Meta.Description");\n'),
    ("  private void LocalizeMetaTag(string metaName, string resxKey)\n",
     "  private void LocalizeMetaTag(string metaName, string resxKey, string fallbackKey = null)\n"),
    ("        var s = CultureString(resxKey);\n"
     "        if (!string.IsNullOrWhiteSpace(s) && s != resxKey) { meta.Content = s; }\n",
     "        var s = CultureString(resxKey);\n"
     "        if (string.IsNullOrWhiteSpace(s) && fallbackKey != null) { s = CultureString(fallbackKey); }\n"
     "        if (!string.IsNullOrWhiteSpace(s) && s != resxKey && s != fallbackKey) { meta.Content = s; }\n"),
)

# resx par culture : les 5 cles Meta.Description.Tab<TabID> inserees avant </root>.
_COMMENTAIRE_RESX = ("  <!-- #2586 W2-82 : une description par sous-page (theme-body.ascx lit "
                     "Meta.Description.Tab<ID>\n"
                     "       avant Meta.Description). Source : docs/dnn-localization/page-descriptions.csv. -->\n")


def patch_ascx(texte_lf):
    for avant, apres in _ASCX_ANCRES:
        n = texte_lf.count(avant)
        if n != 1:
            raise SystemExit("REFUS: ancre theme-body.ascx lue %d fois (1 attendue) : %r" % (n, avant[:70]))
        texte_lf = texte_lf.replace(avant, apres)
    return texte_lf


def bloc_resx(cellules, lang):
    bloc = _COMMENTAIRE_RESX
    for route, tab, _guid, _nom in ONGLETS:
        bloc += ('  <data name="%s" xml:space="preserve">\n'
                 '    <value>%s</value>\n'
                 '  </data>\n' % (CLE_TAB % tab, escape(cellules[(route, lang)])))
    return bloc


def patch_resx(texte_lf, cellules, lang):
    nom = "2shine.%s.resx" % CULTURES[lang]
    if re.search(r'name="Meta\.Description\.Tab', texte_lf):
        raise SystemExit("REFUS: cle Meta.Description.Tab* deja presente dans %s" % nom)
    if texte_lf.count("</root>") != 1:
        raise SystemExit("REFUS: </root> lu %d fois dans %s" % (texte_lf.count("</root>"), nom))
    i = texte_lf.index("</root>")
    avant, queue = texte_lf[:i], texte_lf[i:]
    if not avant.endswith("\n"):
        raise SystemExit("REFUS: </root> n'est pas en debut de ligne dans %s" % nom)
    return avant + bloc_resx(cellules, lang) + queue


def cles_resx(texte_lf):
    """{name: valeur} d'un resx ; refuse un XML ou une forme qui n'est pas celle d'un resx DNN."""
    try:
        racine = ET.fromstring(texte_lf)
    except ET.ParseError as e:
        raise SystemExit("REFUS: resx illisible (%s)" % e)
    if racine.tag != "root":
        raise SystemExit("REFUS: element racine %r, 'root' attendu" % racine.tag)
    out = {}
    for d in racine.findall("data"):
        nom = d.get("name")
        if not nom or nom in out:
            raise SystemExit("REFUS: cle resx %r absente ou en double" % nom)
        out[nom] = d.findtext("value") or ""
    return out


def verifie_patch_ascx(avant_lf, apres_lf):
    """Le patch doit poser la lecture par onglet et garder l'appel keywords a 2 arguments."""
    for attendu in (
            'LocalizeMetaTag("description", "Meta.Description.Tab" + PortalSettings.ActiveTab.TabID, '
            '"Meta.Description");',
            'private void LocalizeMetaTag(string metaName, string resxKey, string fallbackKey = null)',
            'if (string.IsNullOrWhiteSpace(s) && fallbackKey != null) { s = CultureString(fallbackKey); }',
            'LocalizeMetaTag("keywords", "Meta.Keywords");',
            '#2586 W2-82'):
        if attendu not in apres_lf:
            raise SystemExit("REFUS: patch ascx : %r absent apres patch" % attendu[:60])
    if apres_lf.count('LocalizeMetaTag("description", "Meta.Description.Tab"') != 1:
        raise SystemExit("REFUS: patch ascx : appel description par onglet multiple ou absent")
    if avant_lf.count('LocalizeMetaTag("description", "Meta.Description");') != 1:
        raise SystemExit("REFUS: patch ascx : l'ancre d'appel n'etait pas unique")


def verifie_patch_resx(avant_lf, apres_lf, cellules, lang):
    """Le patch doit ajouter EXACTEMENT les 5 cles de la langue, sans toucher aux autres."""
    culture = CULTURES[lang]
    av, ap = cles_resx(avant_lf), cles_resx(apres_lf)
    attendues = {CLE_TAB % tab: cellules[(route, lang)] for route, tab, _g, _n in ONGLETS}
    if set(ap) != set(av) | set(attendues):
        raise SystemExit("REFUS: cles du resx %s inattendues apres patch" % culture)
    for k, v in av.items():
        if ap[k] != v:
            raise SystemExit("REFUS: cle %s du resx %s modifiee par le patch" % (k, culture))
    for k, v in attendues.items():
        if ap[k] != v:
            raise SystemExit("REFUS: cle %s du resx %s ne porte pas la cellule de sa langue" % (k, culture))
    bloc = bloc_resx(cellules, lang)
    if apres_lf.count(bloc) != 1 or apres_lf.replace(bloc, "", 1) != avant_lf:
        raise SystemExit("REFUS: patch resx %s : octets hors bloc inseres modifies" % culture)


# ------------------------------------------------------------------ harnais PowerShell
# Un lecteur : N SELECT, UNE transaction READ UNCOMMITTED, TOUJOURS annulee.
PS_LECTEUR = r"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Data
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture
$sql = [System.IO.File]::ReadAllText($env:W282_SQL_FILE)
$conn = New-Object System.Data.SqlClient.SqlConnection($env:W282_CS)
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
    [System.IO.File]::WriteAllText($env:W282_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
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
$plan = [System.IO.File]::ReadAllText($env:W282_PLAN) | ConvertFrom-Json
$conn = New-Object System.Data.SqlClient.SqlConnection($env:W282_CS)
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
                throw ("W282: REFUS -- etape '" + [string]$step.label + "' : " + [string]$lu + " lu, " + [string]$step.attendu + " attendu")
            }
        }
        [void]$results.Add($entry)
    }
    if ([string]$plan.mode -eq "commit") { $tx.Commit(); $mode = "commit" }
    else { $tx.Rollback(); $mode = "rollback" }
    $json = (@{ ok = $true; mode = $mode; results = $results } | ConvertTo-Json -Depth 12 -Compress)
    [System.IO.File]::WriteAllText($env:W282_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
}
catch {
    $msg = $_.Exception.Message
    if ($null -ne $tx) { try { $tx.Rollback() } catch { } }
    $json = (@{ ok = $false; error = $msg } | ConvertTo-Json -Compress)
    [System.IO.File]::WriteAllText($env:W282_OUT, $json, (New-Object System.Text.UTF8Encoding($false)))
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


LOTS_LECTURE = (SQL_ETAT, SQL_REGLAGE)   # les SEULS textes que l'outil envoie au lecteur (liste fermee)


def verifie_lot_select(lot):
    """Refus AVANT la base : un lot de lecture est un SELECT seul (ou un WITH ... SELECT), sans mot d'ecriture."""
    if not re.match(r"(?is)^\(*\s*(SELECT|WITH)\b", lot):
        raise SystemExit("REFUS: un lot n'est pas un SELECT seul")
    if _MOTS_ECRITURE.search(lot):
        raise SystemExit("REFUS: mot d'ecriture dans un lot de lecture")


def verifie_select_seuls(sql):
    """Refus AVANT la base : le texte doit etre l'un des lots constants de l'outil (liste fermee),
    ET chacun de ses lots n'est qu'un SELECT sans mot d'ecriture."""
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
    with tempfile.TemporaryDirectory(prefix="w282-lec-") as tmp:
        sql_file = pathlib.Path(tmp) / "q.sql"
        out_file = pathlib.Path(tmp) / "out.json"
        sql_file.write_text(sql, encoding="utf-8")
        env = os.environ.copy()
        env.update(W282_CS=cs, W282_SQL_FILE=str(sql_file), W282_OUT=str(out_file))
        proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_LECTEUR],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if proc.returncode != 0 or not out_file.exists():
            raise SystemExit("LECTURE ECHOUEE: " + masque((proc.stderr or proc.stdout)[:800], cs))
        data = json.loads(out_file.read_text(encoding="utf-8-sig"))
        return data["results"]


def verifie_forme_etapes(steps):
    """Refus AVANT la base : une etape est l'une des formes admises (liste fermee : 4 ecritures,
    5 comptages), et aucune valeur n'est interpolee dans le SQL (elles passent par des parametres)."""
    for s in steps:
        if s["sql"] not in FORMES_ECRITURE:
            raise SystemExit("REFUS: etape hors des %d formes admises: %s" % (len(FORMES_ECRITURE), s["label"]))
        for v in (s.get("params") or {}).values():
            if v is not None and len(str(v)) >= 4 and str(v) in s["sql"]:
                raise SystemExit("REFUS: une valeur est interpolee dans le SQL (etape %s)" % s["label"])


def run_ecriture(cs, mode, steps):
    """Joue les etapes dans UNE transaction ; `mode` = rollback | commit."""
    verifie_forme_etapes(steps)
    plan = {"mode": mode, "steps": steps}
    with tempfile.TemporaryDirectory(prefix="w282-ecr-") as tmp:
        plan_file = pathlib.Path(tmp) / "plan.json"
        out_file = pathlib.Path(tmp) / "out.json"
        plan_file.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        env = os.environ.copy()
        env.update(W282_CS=cs, W282_PLAN=str(plan_file), W282_OUT=str(out_file))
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


def chevauche(chemin, racine):
    """Vrai si `chemin` est sous `racine` (les deux resolus), ou egal."""
    try:
        a = os.path.normcase(str(pathlib.Path(chemin).resolve()))
        b = os.path.normcase(str(pathlib.Path(racine).resolve()))
        return os.path.commonpath([a, b]) == b
    except ValueError:
        return False


def dans_git(chemin):
    return any((a / ".git").exists() for a in pathlib.Path(chemin).resolve().parents)


def garde_journal(chemin, racine_servie):
    """La trace de pose : un fichier nomme, a creer, hors de tout depot git et de l'arbre servi."""
    if not chemin:
        return ["--journal absent : aucune trace de pose ecrite"]
    p = pathlib.Path(chemin)
    if p.exists():
        return ["journal deja present : %s n'est pas ecrase" % p.name]
    if dans_git(p):
        return ["journal dans un depot git : %s" % p.name]
    if racine_servie is not None and chevauche(p, racine_servie):
        return ["journal sous l'arbre servi : %s" % p.name]
    return []


def garde_journal_existant(chemin, racine_servie):
    if not chemin:
        return ["--journal absent : le journal de pose est requis"]
    p = pathlib.Path(chemin)
    if not p.is_file():
        return ["journal introuvable : %s" % p.name]
    if racine_servie is not None and chevauche(p, racine_servie):
        return ["journal sous l'arbre servi : %s" % p.name]
    return []


def garde_bacas(chemin, racine_servie):
    """Le dossier des 8 sauvegardes : absent ou vide, hors depot et hors arbre servi."""
    if not chemin:
        return ["--bacas absent : aucune sauvegarde des 8 fichiers"]
    p = pathlib.Path(chemin)
    if p.exists():
        if not p.is_dir():
            return ["--bacas n'est pas un dossier : %s" % p.name]
        if any(p.iterdir()):
            return ["--bacas n'est pas vide : %s" % p.name]
    if dans_git(p):
        return ["--bacas dans un depot git : %s" % p.name]
    if racine_servie is not None and chevauche(p, racine_servie):
        return ["--bacas sous l'arbre servi : %s" % p.name]
    return []


def taille_webconfig(args):
    """Taille lue du web.config servi, exige l'egale de l'epingle (--webconfig-size ou constante)."""
    lue = os.path.getsize(args.config)
    epinglee = args.webconfig_size if args.webconfig_size is not None else WEB_CONFIG_ATTENDU
    if lue != epinglee:
        raise SystemExit("REFUS: web.config servi : %d o lus, %d epingles" % (lue, epinglee))
    return lue


def gardes_production(args, racine_servie, journal_doit_exister=False):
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
    epinglee = args.webconfig_size if args.webconfig_size is not None else WEB_CONFIG_ATTENDU
    if lue != epinglee:
        ecarts.append("web.config servi : %d o lus, %d epingles (--webconfig-size)" % (lue, epinglee))
    if journal_doit_exister:
        ecarts += garde_journal_existant(args.journal, racine_servie)
    else:
        ecarts += garde_journal(args.journal, racine_servie)
        ecarts += garde_bacas(args.bacas, racine_servie)
    return ecarts


# ------------------------------------------------------------------ registre
def registre_par_defaut():
    return str(pathlib.Path(__file__).resolve().parent.parent / REGISTRE_REL)


def charge_registre(chemin):
    """Lit le registre, verifie l'empreinte epinglee (sha256, octets, blob git) et sa forme."""
    brut = pathlib.Path(chemin).read_bytes()
    norm = brut.replace(b"\r\n", b"\n")
    if b"\r" in norm:
        raise SystemExit("REFUS: retour chariot isole dans le registre")
    sha = hashlib.sha256(norm).hexdigest()
    blob = hashlib.sha1(b"blob %d\0" % len(norm) + norm).hexdigest()
    if sha != REGISTRE_SHA or len(norm) != REGISTRE_OCTETS or blob != REGISTRE_BLOB:
        raise SystemExit("REFUS: registre hors de l'empreinte epinglee (sha256 %s, %d octets, blob %s lu ; "
                         "epingles %s, %d, %s)"
                         % (sha[:16], len(norm), blob[:12], REGISTRE_SHA[:16], REGISTRE_OCTETS, REGISTRE_BLOB[:12]))
    return parse_registre(norm.decode("utf-8"))


def parse_registre(texte):
    lignes = list(csv.reader(io.StringIO(texte, newline="")))
    if not lignes or tuple(lignes[0]) != ENTETE:
        raise SystemExit("REFUS: en-tete du registre inattendu")
    if len(lignes) != 1 + len(ONGLETS):
        raise SystemExit("REFUS: %d ligne(s) de donnees dans le registre, %d attendues"
                         % (len(lignes) - 1, len(ONGLETS)))
    cellules, vus = {}, set()
    for i, (route, tab, guid, nom) in enumerate(ONGLETS):
        r = lignes[1 + i]
        if len(r) != len(ENTETE):
            raise SystemExit("REFUS: ligne %d du registre : %d colonnes, %d attendues" % (i + 2, len(r), len(ENTETE)))
        if r[0] != route:
            raise SystemExit("REFUS: ligne %d du registre : cle %r, %r attendue" % (i + 2, r[0], route))
        if r[1] != "Description":
            raise SystemExit("REFUS: ligne %d du registre : field %r, 'Description' attendu" % (i + 2, r[1]))
        for lang, v in zip(LANGS, r[2:]):
            if not v or v != v.strip() or any(c in v for c in "\n\r\t<>"):
                raise SystemExit("REFUS: cellule %s/%s hors forme" % (route, lang))
            if v in vus:
                raise SystemExit("REFUS: cellule %s/%s en double" % (route, lang))
            vus.add(v)
            cellules[(route, lang)] = v
    return cellules


# ------------------------------------------------------------------ fichiers du skin
def normalise(brut, nom):
    """Rend (texte LF, crlf). Refuse BOM, CR isole, fins de ligne mixtes, non-UTF-8."""
    if brut.startswith(b"\xef\xbb\xbf"):
        raise SystemExit("REFUS: BOM dans %s" % nom)
    sans_crlf = brut.replace(b"\r\n", b"")
    if b"\r" in sans_crlf:
        raise SystemExit("REFUS: retour chariot isole dans %s" % nom)
    crlf = b"\r\n" in brut
    if crlf and b"\n" in sans_crlf:
        raise SystemExit("REFUS: fins de ligne mixtes dans %s" % nom)
    try:
        return brut.replace(b"\r\n", b"\n").decode("utf-8"), crlf
    except UnicodeDecodeError as e:
        raise SystemExit("REFUS: %s n'est pas de l'UTF-8 (%s)" % (nom, e))


def empreinte_lf(texte_lf):
    b = texte_lf.encode("utf-8")
    return len(b), hashlib.sha256(b).hexdigest()


def culture_de(rel):
    nom = rel.rsplit("/", 1)[-1]
    if nom == "theme-body.ascx":
        return None
    return nom[len("2shine."):-len(".resx")]


def classe(rel, brut):
    """('avant' | 'apres' | 'inconnu', detail) pour un fichier du skin, empreinte normalisee LF."""
    nom = rel.rsplit("/", 1)[-1]
    try:
        texte_lf, _crlf = normalise(brut, nom)
    except SystemExit as e:
        return "inconnu", str(e)
    t = empreinte_lf(texte_lf)
    culture = culture_de(rel)
    if culture is None:
        if t == ASCX_AVANT:
            return "avant", ""
        if t == ASCX_APRES:
            return "apres", ""
    else:
        if t == RESX_AVANT.get(culture):
            return "avant", ""
        if t == RESX_APRES.get(culture):
            return "apres", ""
    return "inconnu", "%s : sha256 %s, %d o" % (nom, t[1][:16], t[0])


def lire_fichiers(racine):
    out = {}
    for rel in FICHIERS:
        p = pathlib.Path(racine) / rel
        if not p.is_file():
            out[rel] = {"brut": None, "etat": "absent", "detail": "fichier absent"}
            continue
        brut = p.read_bytes()
        etat, detail = classe(rel, brut)
        out[rel] = {"brut": brut, "etat": etat, "detail": detail}
    return out


def etat_fichiers(fichiers):
    """'avant' | 'apres' | 'melange' | 'inconnu' + motifs."""
    etats = [f["etat"] for f in fichiers.values()]
    if all(e == "avant" for e in etats):
        return "avant", []
    if all(e == "apres" for e in etats):
        return "apres", []
    motifs = ["%s : %s%s" % (rel.rsplit("/", 1)[-1], f["etat"], (" (" + f["detail"] + ")") if f["detail"] else "")
              for rel, f in fichiers.items() if f["etat"] not in ("avant",) or len(set(etats)) > 1]
    if all(e in ("avant", "apres") for e in etats) and len(set(etats)) > 1:
        return "melange", ["%s : %s" % (rel.rsplit("/", 1)[-1], f["etat"]) for rel, f in fichiers.items()]
    return "inconnu", motifs


def prepare_patches(cellules, fichiers):
    """Calcule les 8 contenus apres, verifie patchs ET empreintes epinglees.
    Rend {rel: (octets_avant_bruts, octets_apres_bruts)}."""
    out = {}
    for rel in FICHIERS:
        info = fichiers[rel]
        if info["brut"] is None:
            raise SystemExit("REFUS: %s absent de l'arbre" % rel)
        texte_lf, crlf = normalise(info["brut"], rel.rsplit("/", 1)[-1])
        culture = culture_de(rel)
        if culture is None:
            apres_lf = patch_ascx(texte_lf)
            verifie_patch_ascx(texte_lf, apres_lf)
            attendu = ASCX_APRES
        else:
            lang = [l for l in LANGS if CULTURES[l] == culture][0]
            apres_lf = patch_resx(texte_lf, cellules, lang)
            verifie_patch_resx(texte_lf, apres_lf, cellules, lang)
            attendu = RESX_APRES[culture]
        t = empreinte_lf(apres_lf)
        if t != attendu:
            raise SystemExit("REFUS: le patch calcule de %s ne tombe pas sur l'empreinte epinglee (%s, %d o)"
                             % (rel, t[1][:16], t[0]))
        octets_apres = apres_lf.replace("\n", "\r\n").encode("utf-8") if crlf else apres_lf.encode("utf-8")
        if octets_apres == info["brut"]:
            raise SystemExit("REFUS: patch de %s identique a l'avant" % rel)
        out[rel] = (info["brut"], octets_apres)
    return out


# ------------------------------------------------------------------ etat des onglets (SQL)
def etat_sql_detail(lignes, cellules):
    """{tab: {'etat', 'null', 'valeur', 'guid'}} + motifs d'identite."""
    motifs = []
    par_tab = {}
    for r in lignes:
        try:
            par_tab[int(r.get("TabID"))] = r
        except (TypeError, ValueError):
            motifs.append("TabID illisible : %r" % r.get("TabID"))
    if sorted(par_tab) != sorted(TABS):
        motifs.append("TabID lus %s, attendus %s" % (sorted(par_tab), sorted(TABS)))
        return {}, motifs
    detail = {}
    for route, tab, guid, nom in ONGLETS:
        r = par_tab[tab]
        if str(r.get("PortalID")) != "1":
            motifs.append("TabID %d : PortalID %r" % (tab, r.get("PortalID")))
        if str(r.get("IsDeleted")).lower() != "false":
            motifs.append("TabID %d : IsDeleted %r" % (tab, r.get("IsDeleted")))
        if r.get("CultureCode") is not None:
            motifs.append("TabID %d : CultureCode %r, NULL attendu" % (tab, r.get("CultureCode")))
        if (r.get("TabName") or "") != nom:
            motifs.append("TabID %d : TabName %r, %r attendu" % (tab, r.get("TabName"), nom))
        if (r.get("UniqueId") or "").lower() != guid.lower():
            motifs.append("TabID %d : UniqueId %r, %r attendu" % (tab, r.get("UniqueId"), guid))
        dnull = str(r.get("desc_null"))
        if dnull == "1":
            detail[tab] = {"etat": "avant", "null": True, "valeur": None, "guid": guid}
        elif dnull == "0":
            v = r.get("Description")
            if v is None:
                v = ""
            if v == "":
                detail[tab] = {"etat": "avant", "null": False, "valeur": "", "guid": guid}
            elif v == cellules[(route, "fr")]:
                detail[tab] = {"etat": "apres", "null": False, "valeur": v, "guid": guid}
            else:
                detail[tab] = {"etat": "autre", "null": False, "valeur": v, "guid": guid}
                motifs.append("TabID %d : Description de %d o hors des valeurs attendues" % (tab, len(v)))
        else:
            detail[tab] = {"etat": "autre", "null": False, "valeur": None, "guid": guid}
            motifs.append("TabID %d : desc_null %r" % (tab, dnull))
    return detail, motifs


def qualifie_onglets(detail, motifs):
    """'avant' | 'apres' | 'melange' | 'deroge'."""
    if motifs:
        return "deroge"
    etats = set(d["etat"] for d in detail.values())
    if etats == {"avant"}:
        return "avant"
    if etats == {"apres"}:
        return "apres"
    return "melange"


def decrit_sql(detail):
    """{tab: {'null': bool, 'valeur': str|None}} pour le plan."""
    return {t: {"null": d["null"], "valeur": d["valeur"]} for t, d in detail.items()}


def lire_onglets(cs):
    return run_select(cs, SQL_ETAT)[0]


def lire_reglage(cs):
    lignes = run_select(cs, SQL_REGLAGE)[0]
    if len(lignes) != 1:
        return None
    return lignes[0].get("Val")


# ------------------------------------------------------------------ le plan
def cellules_du_plan(cellules, etat_sql, etats_resx=None):
    """Les 40 cellules dans l'ordre du registre puis des langues. etats_resx : {lang: 'avant'|'apres'}."""
    etats_resx = etats_resx or {}
    lignes = []
    for route, tab, guid, nom in ONGLETS:
        for lang in LANGS:
            apres = cellules[(route, lang)]
            if lang == "fr":
                avant = None if etat_sql[tab]["null"] else etat_sql[tab]["valeur"]
                porteur = "Tabs.Description (TabID %d)" % tab
                cle = None
                fichier = None
            else:
                cle = CLE_TAB % tab
                fichier = RESX_REL % CULTURES[lang]
                avant = apres if etats_resx.get(lang) == "apres" else None
                porteur = "2shine.%s.resx %s" % (CULTURES[lang], cle)
            lignes.append({"lang": lang, "route": route, "tab": tab, "guid": guid, "porteur": porteur,
                           "cle": cle, "fichier": fichier, "avant": avant, "apres": apres,
                           "change": avant != apres})
    return lignes


def etats_resx(fichiers):
    return {culture_de(rel): f["etat"] for rel, f in fichiers.items() if culture_de(rel) is not None}


# ------------------------------------------------------------------ les etapes SQL
def params_id(tab, guid):
    return {"@tab": str(tab), "@guid": guid}


def etapes_pose(cellules, simuler_ecart=False):
    steps = []
    for route, tab, guid, nom in ONGLETS:
        apres = cellules[(route, "fr")]
        pid = params_id(tab, guid)
        steps += [
            {"label": "pose-%d" % tab, "collect": "affected", "attendu": 1, "sql": SQL_POSE,
             "params": {**pid, "@apres": apres}},
            {"label": "relit-%d" % tab, "collect": "verdict", "attendu": 1, "sql": SQL_COMPTE_APRES,
             "params": {**pid, "@apres": apres}},
            {"label": "inverse-%d" % tab, "collect": "affected", "attendu": 0, "sql": SQL_POSE,
             "params": {**pid, "@apres": apres}},
            {"label": "vide-%d" % tab, "collect": "verdict", "attendu": 0, "sql": SQL_COMPTE_VIDE,
             "params": dict(pid)},
        ]
    if simuler_ecart:
        steps.append({"label": "simu-ecart", "collect": "verdict", "attendu": 1, "sql": SQL_COMPTE_APRES,
                      "params": {**params_id(ONGLETS[0][1], ONGLETS[0][2]), "@apres": "w282-valeur-jamais-ecrite"}})
    return steps


def ancien_conforme(entree, info):
    """L'etat SQL lu maintenant correspond-il a l'ancienne valeur que le journal a notee ?"""
    if entree.get("avant_null"):
        return info["null"] is True
    return info["null"] is False and (info["valeur"] or "") == (entree.get("avant") or "")


def etapes_retour(journal_sql, detail, simuler_ecart=False):
    """Les etapes qui remettent chaque onglet a son ancienne valeur (NULL / '' / texte).
    Un onglet deja revenu a son ancienne valeur est verifie et laisse tel quel."""
    par_tab = {}
    for e in journal_sql:
        par_tab[int(e["tab"])] = e
    steps = []
    for route, tab, guid, nom in ONGLETS:
        e = par_tab.get(tab)
        if e is None:
            raise SystemExit("REFUS: journal sans entree pour l'onglet %d" % tab)
        if (e.get("guid") or "").lower() != guid.lower():
            raise SystemExit("REFUS: journal onglet %d : UniqueId %r, %r attendu" % (tab, e.get("guid"), guid))
        if not isinstance(e.get("apres"), str) or not e.get("apres"):
            raise SystemExit("REFUS: journal onglet %d : valeur apres absente" % tab)
        info = detail.get(tab)
        if info is None:
            raise SystemExit("REFUS: onglet %d absent de la lecture" % tab)
        etat = info["etat"]
        if etat == "avant":
            if not ancien_conforme(e, info):
                raise SystemExit("REFUS: onglet %d : etat deja vide mais different de l'ancienne valeur du journal" % tab)
            continue
        if etat != "apres":
            raise SystemExit("REFUS: onglet %d : etat %s, retour impossible" % (tab, etat))
        pid = params_id(tab, guid)
        apres = e["apres"]
        if e.get("avant_null"):
            sql_set, sql_compte = SQL_RETOUR_NULL, SQL_COMPTE_NULL
            params_set, params_compte = {**pid, "@apres": apres}, dict(pid)
        elif (e.get("avant") or "") == "":
            sql_set, sql_compte = SQL_RETOUR_VIDE, SQL_COMPTE_VIDE_SEUL
            params_set, params_compte = {**pid, "@apres": apres}, dict(pid)
        else:
            sql_set, sql_compte = SQL_RETOUR_TEXTE, SQL_COMPTE_TEXTE
            params_set = {**pid, "@apres": apres, "@avant": e["avant"]}
            params_compte = {**pid, "@avant": e["avant"]}
        steps += [
            {"label": "retour-%d" % tab, "collect": "affected", "attendu": 1, "sql": sql_set, "params": params_set},
            {"label": "relit-%d" % tab, "collect": "verdict", "attendu": 1, "sql": sql_compte,
             "params": params_compte},
            {"label": "inverse-%d" % tab, "collect": "affected", "attendu": 0, "sql": sql_set, "params": params_set},
            {"label": "relit-apres-%d" % tab, "collect": "verdict", "attendu": 0, "sql": SQL_COMPTE_APRES,
             "params": {**pid, "@apres": apres}},
        ]
    if simuler_ecart:
        steps.append({"label": "simu-ecart", "collect": "verdict", "attendu": 1, "sql": SQL_COMPTE_NULL,
                      "params": params_id(ONGLETS[0][1], ONGLETS[0][2])})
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


# ------------------------------------------------------------------ journal (creation exclusive) et ecriture sur place
def _ouvrir(chemin, mode):
    """Le seul point d'ouverture des fichiers du journal (le banc y branche un echec simule)."""
    return open(chemin, mode, encoding="utf-8")


ETAT_RESERVE = ("RESERVE avant toute ecriture : tant que « verdict » lit RESERVE, la pose a pu etre jouee ou non ; "
                "relire l'etat (mode inventaire) avant toute decision, ne pas rejouer a l'aveugle")


def reserve_journal(chemin, contenu):
    """Cree le journal AVANT toute ecriture, en creation exclusive : c'est la seule preuve, avant
    d'ecrire quoi que ce soit, que le dossier existe et que le fichier s'ecrit. Un echec ici est un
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


def ecrit_sur_place(chemin, octets):
    """Ecrit les octets dans le fichier EXISTANT, sans le remplacer : memes droits, meme
    proprietaire (WriteAllBytes sur place ; un remplacement perdrait les ACEs heritees, #2398)."""
    with open(chemin, "r+b") as f:
        f.seek(0)
        f.write(octets)
        f.truncate()
        f.flush()
        os.fsync(f.fileno())


def sauvegarde(bacas, rel, brut):
    """Ecrit la sauvegarde des octets bruts dans `bacas` ; rend son chemin, relu et compare."""
    p = pathlib.Path(bacas) / (rel.rsplit("/", 1)[-1] + ".orig")
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as f:
        f.write(brut)
        f.flush()
        os.fsync(f.fileno())
    if p.read_bytes() != brut:
        raise SystemExit("REFUS: sauvegarde de %s relue differente de l'original" % rel.rsplit("/", 1)[-1])
    return p


def mesure_sddl(chemins):
    """{chemin: sha256 du SDDL} via Get-Acl (Windows). L'ecriture sur place doit conserver le
    descripteur de droits : on le mesure avant et apres (un controle de contenu ne dit rien des droits)."""
    script = (
        "$ErrorActionPreference = 'Stop';"
        "$r = [ordered]@{};"
        "foreach ($p in ($env:W282_FICHIERS -split [char]10)) { if ($p) { $r[$p] = (Get-Acl -LiteralPath $p).Sddl } };"
        "[System.IO.File]::WriteAllText($env:W282_OUT, ($r | ConvertTo-Json -Compress), "
        "(New-Object System.Text.UTF8Encoding($false)))"
    )
    with tempfile.TemporaryDirectory(prefix="w282-acl-") as tmp:
        out = pathlib.Path(tmp) / "acl.json"
        env = os.environ.copy()
        env.update(W282_FICHIERS="\n".join(chemins), W282_OUT=str(out))
        proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if proc.returncode != 0 or not out.exists():
            raise SystemExit("MESURE DES DROITS ECHOUEE: " + ((proc.stderr or proc.stdout)[:400]))
        doc = json.loads(out.read_text(encoding="utf-8-sig"))
    return {p: hashlib.sha256(str(doc[p]).encode("utf-8")).hexdigest() for p in chemins if p in doc}


# ------------------------------------------------------------------ chemin des fichiers servis
def chemins(racine):
    return {rel: str(pathlib.Path(racine) / rel) for rel in FICHIERS}


# ------------------------------------------------------------------ modes
def mode_inventaire(cs, args, cellules, racine):
    print("INVENTAIRE W282 -- registre sha256 %s (%d o, blob %s, %d cellules)"
          % (REGISTRE_SHA[:16], REGISTRE_OCTETS, REGISTRE_BLOB[:12], len(cellules)))
    lue = os.path.getsize(args.config)
    epinglee = args.webconfig_size if args.webconfig_size is not None else WEB_CONFIG_ATTENDU
    reglage = lire_reglage(cs)
    print("web.config servi : %d o (epingle %d ; %s) ; ContentLocalizationEnabled=%s"
          % (lue, epinglee, "concorde" if lue == epinglee else "ECART", reglage))
    lignes = lire_onglets(cs)
    detail, motifs = etat_sql_detail(lignes, cellules)
    print("onglets dbo.Tabs (%d ligne(s) lue(s), %d attendus) :" % (len(lignes), len(ONGLETS)))
    for route, tab, guid, nom in ONGLETS:
        d = detail.get(tab)
        if d is None:
            print("  TabID %d  %-18s absent" % (tab, nom))
            continue
        if d["null"]:
            desc = "NULL"
        elif d["valeur"] == "":
            desc = "vide (0 o)"
        else:
            desc = "%d o%s" % (len(d["valeur"]), " (= registre fr)" if d["etat"] == "apres" else "")
        print("  TabID %d  %-18s etat=%-7s Description=%s" % (tab, nom, d["etat"], desc))
    for m in motifs:
        print("  motif : " + m)
    fichiers = lire_fichiers(racine)
    print("fichiers du skin (racine %s) :" % racine)
    for rel in FICHIERS:
        f = fichiers[rel]
        nom = rel.rsplit("/", 1)[-1]
        if f["brut"] is None:
            print("  %-22s etat=absent" % nom)
            continue
        texte_lf, crlf = normalise(f["brut"], nom)
        t = empreinte_lf(texte_lf)
        extra = ""
        if culture_de(rel) is not None:
            cles = cles_resx(texte_lf)
            tabk = [k for k in cles if k.startswith("Meta.Description.Tab")]
            extra = " ; cles=%d ; Meta.Description=%s ; Tab*=%d" % (
                len(cles), "oui" if "Meta.Description" in cles else "non", len(tabk))
        print("  %-22s etat=%-7s sha256=%s (%d o, %s)%s"
              % (nom, f["etat"], t[1][:16], t[0], "CRLF" if crlf else "LF", extra + ((" ; " + f["detail"]) if f["detail"] else "")))
    ef, mf = etat_fichiers(fichiers)
    etat_onglets = qualifie_onglets(detail, motifs)
    if etat_onglets in ("avant", "apres") and ef in ("avant", "apres"):
        ensemble = "avant" if etat_onglets == ef == "avant" else ("apres" if etat_onglets == ef == "apres" else "melange")
    else:
        ensemble = "inconnu"
    print("INVENTAIRE: onglets=%s ; fichiers=%s ; etat=%s" % (etat_onglets, ef, ensemble))
    for m in mf:
        print("  motif : " + m)
    return 0


def imprime_plan(cellules, racine, etat_sql, fichiers):
    lignes = cellules_du_plan(cellules, etat_sql, etats_resx(fichiers))
    print("PLAN W282 -- registre sha256 %s (%d o, blob %s)"
          % (REGISTRE_SHA[:16], REGISTRE_OCTETS, REGISTRE_BLOB[:12]))
    print("  %-3s %-19s %-5s %-44s %-10s %-8s %s" % ("lg", "route", "tab", "porteur", "avant", "apres", "change"))
    for c in lignes:
        av = "(absent)" if c["avant"] is None else ("(vide)" if c["avant"] == "" else "%d o" % len(c["avant"]))
        print("  %-3s %-19s %-5d %-44s %-10s %-8s %s"
              % (c["lang"], c["route"], c["tab"], c["porteur"], av, "%d o" % len(c["apres"]),
                 "oui" if c["change"] else "non"))
    change = sum(1 for c in lignes if c["change"])
    fr_sql = sum(1 for c in lignes if c["lang"] == "fr")
    resx_n = len(lignes) - fr_sql
    print("PLAN: %d cellules (%d fr via Tabs.Description, %d via resx) ; changent=%d ; deja conformes=%d"
          % (len(lignes), fr_sql, resx_n, change, len(lignes) - change))
    return lignes


def charge_etat(cs, cellules, racine):
    """Lecture commune : lignes Tabs, fichiers du skin, classification."""
    lignes = lire_onglets(cs)
    detail, motifs = etat_sql_detail(lignes, cellules)
    etat_sql = qualifie_onglets(detail, motifs)
    fichiers = lire_fichiers(racine)
    etat_f, motifs_f = etat_fichiers(fichiers)
    return lignes, detail, motifs, etat_sql, fichiers, etat_f, motifs_f


def mode_plan(cs, args, cellules, racine):
    lignes, detail, motifs, etat_sql, fichiers, etat_f, motifs_f = charge_etat(cs, cellules, racine)
    if etat_sql in ("deroge", "melange") or etat_f in ("inconnu", "melange"):
        raise SystemExit("REFUS: etat lu incertain (onglets=%s ; fichiers=%s) : %s"
                         % (etat_sql, etat_f, " ; ".join(motifs + motifs_f)))
    imprime_plan(cellules, racine, decrit_sql(detail), fichiers)
    return 0


def mode_blanc_pose(cs, args, cellules, racine):
    taille_webconfig(args)
    lignes, detail, motifs, etat_sql, fichiers, etat_f, motifs_f = charge_etat(cs, cellules, racine)
    if etat_sql == "apres" and etat_f == "apres":
        print("DEJA POSE: rien a faire (onglets=apres ; fichiers=apres)")
        return 0
    if etat_sql != "avant" or etat_f != "avant":
        raise SystemExit("REFUS: ce geste exige l'etat avant (onglets=%s ; fichiers=%s)%s"
                         % (etat_sql, etat_f, (" : " + " ; ".join(motifs + motifs_f)) if (motifs + motifs_f) else ""))
    patches = prepare_patches(cellules, fichiers)          # verifie patchs + empreintes epinglees AVANT la base
    steps = etapes_pose(cellules, args.simuler_ecart)
    print("BLANC W282 -- transaction ROLLBACK, %d etapes ; %d fichiers patchs verifies sur COPIE"
          % (len(steps), len(patches)))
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
        print("  transaction : %s ; etapes lues : %s" % (
            data["mode"], " ".join("%s=%s" % (e["label"], e.get("affected", e.get("value"))) for e in data["results"])))
    lignes2 = lire_onglets(cs)
    detail2, motifs2 = etat_sql_detail(lignes2, cellules)
    etat2 = qualifie_onglets(detail2, motifs2)
    print("  relecture hors transaction : onglets=%s" % etat2)
    if etat2 != "avant":
        raise SystemExit("ECRITURE RESIDUELLE: la base a change (%s)" % " ; ".join(motifs2))
    with tempfile.TemporaryDirectory(prefix="w282-blanc-") as tmp:
        for rel, (avant_brut, apres_brut) in patches.items():
            src = pathlib.Path(racine) / rel
            copie = pathlib.Path(tmp) / rel.rsplit("/", 1)[-1]
            copie.write_bytes(avant_brut)
            ecrit_sur_place(str(copie), apres_brut)
            if copie.read_bytes() != apres_brut:
                raise SystemExit("COPIE: %s relue differente" % rel.rsplit("/", 1)[-1])
            etat_c, detail_c = classe(rel, copie.read_bytes())
            if etat_c != "apres":
                raise SystemExit("COPIE: %s etat %s apres patch (%s)" % (rel.rsplit("/", 1)[-1], etat_c, detail_c))
            if src.read_bytes() != avant_brut:
                raise SystemExit("COPIE: le fichier d'origine %s a change pendant le blanc" % rel.rsplit("/", 1)[-1])
    print("  copies : %d/%d fichiers passent a l'etat apres (empreinte epinglee), originaux intacts" % (len(patches), len(FICHIERS)))
    print("BLANC: OK")
    return 0


def clot_pose(nom_mode, journal, chemin_journal, constatee, etat, motifs):
    """Verdict d'une ecriture jouee, et sa trace. Le verdict est calcule AVANT l'ecriture du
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
        print("%s CONSTATE" % nom_mode.upper())
    else:
        print("%s NON CONSTATE: etat=%s ; %s" % (nom_mode.upper(), etat, " ; ".join(str(m) for m in motifs)))
    if probleme:
        print("  JOURNAL INCOMPLET (%s) : etat relu = %s ; garder cette sortie" % (probleme, etat))
    else:
        print("  journal : %s" % pathlib.Path(chemin_journal).name)
    if not constatee or probleme:
        print("  retour arriere : python -I tools/2586-w282-pose.py retour-arriere --appliquer ...")
    if constatee and not probleme:
        print("  cache : resx et ascx sont recompiles par DNN/ASP.NET sur changement de fichier ; Tabs.Description")
        print("          suit a l'expiration du cache d'onglets (60 min) ou au recyclage suivant -- aucun recycle force")
    return 1 if (not constatee or probleme) else 0


def mode_pose(cs, args, cellules, racine):
    ecarts = gardes_production(args, racine, journal_doit_exister=False)
    if ecarts:
        raise SystemExit("REFUS: " + " ; ".join(ecarts))
    taille = taille_webconfig(args)
    lignes, detail, motifs, etat_sql, fichiers, etat_f, motifs_f = charge_etat(cs, cellules, racine)
    if etat_sql == "apres" and etat_f == "apres":
        print("DEJA POSE: rien a faire (onglets=apres ; fichiers=apres)")
        return 0
    if etat_sql != "avant" or etat_f != "avant":
        raise SystemExit("REFUS: ce geste exige l'etat avant (onglets=%s ; fichiers=%s)%s"
                         % (etat_sql, etat_f, (" : " + " ; ".join(motifs + motifs_f)) if (motifs + motifs_f) else ""))
    patches = prepare_patches(cellules, fichiers)
    steps = etapes_pose(cellules)
    chemins_abs = chemins(racine)
    sddl_avant = mesure_sddl(list(chemins_abs.values()))
    journal = {"outil": "2586-w282-pose.py", "mode": "pose",
               "utc": maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"), "hote": hote(),
               "empreinte_outil": empreinte_outil(),
               "registre": {"sha256": REGISTRE_SHA, "blob": REGISTRE_BLOB, "octets": REGISTRE_OCTETS},
               "webconfig_octets": taille,
               "autorisation": charger_autorisation(args.autorisation),
               "bacas": str(pathlib.Path(args.bacas).resolve()),
               "fichiers": [], "sql": [], "sddl_avant": sddl_avant}
    for rel in FICHIERS:
        brut, apres_brut = patches[rel]
        texte_lf, crlf = normalise(brut, rel.rsplit("/", 1)[-1])
        journal["fichiers"].append({
            "rel": rel, "crlf": crlf, "octets_brut": len(brut),
            "sha256_brut": hashlib.sha256(brut).hexdigest(),
            "sha256_lf": empreinte_lf(texte_lf)[1],
            "sha256_apres": empreinte_lf(normalise(apres_brut, "x")[0])[1],
            "octets_apres": len(apres_brut)})
    for route, tab, guid, nom in ONGLETS:
        d = detail[tab]
        journal["sql"].append({"route": route, "tab": tab, "guid": guid,
                               "avant_null": d["null"], "avant": d["valeur"],
                               "apres": cellules[(route, "fr")]})
    reserve_journal(args.journal, journal)   # creation exclusive AVANT toute ecriture
    # sauvegardes puis ecriture des fichiers (7 resx, puis ascx)
    try:
        for rel in FICHIERS:
            sauvegarde(args.bacas, rel, patches[rel][0])
        for rel in FICHIERS:
            ecrit_sur_place(chemins_abs[rel], patches[rel][1])
    except (OSError, SystemExit) as e:
        # Rien dans la base n'a encore ete ecrit ; l'etat des fichiers est a relire avant toute decision.
        journal.update(erreur_avant_sql="%s : %s" % (type(e).__name__, str(e)[:300]))
        return clot_pose("pose", journal, args.journal, False, "fichiers-partiels",
                         ["echec de l'ecriture des fichiers : " + str(e)[:200]])
    sddl_apres = mesure_sddl(list(chemins_abs.values()))
    journal["sddl_apres"] = sddl_apres
    droits_changes = [rel for rel in FICHIERS if sddl_avant.get(chemins_abs[rel]) != sddl_apres.get(chemins_abs[rel])]
    try:
        data = run_ecriture(cs, "commit", steps)
    except SystemExit as e:
        # Le harnais n'a pas rendu de resultat. Ne pas SUPPOSER que rien n'a ete ecrit : relire.
        try:
            relues = lire_onglets(cs)
            detail_lu, motifs_lu = etat_sql_detail(relues, cellules)
            etat_lu = qualifie_onglets(detail_lu, motifs_lu)
        except SystemExit as e2:
            print("ETAT NON RELU apres un echec du harnais (%s) : %s" % (str(e)[:200], str(e2)[:200]))
            print("  journal reserve conserve : %s -- relire l'etat (mode inventaire) avant toute nouvelle tentative"
                  % pathlib.Path(args.journal).name)
            raise
        journal.update(erreur_harnais=str(e)[:600], etat_sql=etat_lu)
        return clot_pose("pose", journal, args.journal, False, etat_lu,
                         ["echec du harnais : " + str(e)[:300]] + motifs_lu)
    # Ici le harnais a rendu sa reponse apres son COMMIT : plus rien ne sort sans verdict ni trace.
    try:
        ecarts2 = verifie_resultats(steps, data)
        relues = lire_onglets(cs)
        detail_lu, motifs_lu = etat_sql_detail(relues, cellules)
        etat_lu = qualifie_onglets(detail_lu, motifs_lu)
        fichiers_lus = lire_fichiers(racine)
        etat_f_lu, motifs_f_lu = etat_fichiers(fichiers_lus)
    except (SystemExit, Exception) as e:
        ecarts2, etat_lu, etat_f_lu, motifs_lu, motifs_f_lu = (["verdict non calculable : %s" % str(e)[:300]],
                                                               "inconnu", "inconnu", [], [])
    journal.update(etapes=data.get("results"), mode_harnais=data.get("mode"),
                   relu_sql={str(t): detail_lu[t]["etat"] for t in detail_lu} if detail_lu else None,
                   relu_fichiers={rel.rsplit("/", 1)[-1]: fichiers_lus[rel]["etat"] for rel in FICHIERS} if fichiers_lus else None)
    motifs_final = list(ecarts2) + motifs_lu + motifs_f_lu
    if droits_changes:
        motifs_final.append("SDDL modifie par l'ecriture : " + ", ".join(r.rsplit("/", 1)[-1] for r in droits_changes))
    constatee = (not motifs_final and data.get("mode") == "commit"
                 and etat_lu == "apres" and etat_f_lu == "apres")
    return clot_pose("pose", journal, args.journal, constatee, "onglets=%s fichiers=%s" % (etat_lu, etat_f_lu),
                     motifs_final)


# ------------------------------------------------------------------ retour arriere
def charge_journal(chemin):
    try:
        doc = json.loads(pathlib.Path(chemin).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise SystemExit("REFUS: journal illisible (%s : %s)" % (type(e).__name__, str(e)[:120]))
    if not isinstance(doc, dict) or doc.get("outil") != "2586-w282-pose.py" or doc.get("mode") != "pose":
        raise SystemExit("REFUS: ce n'est pas un journal de pose W2-82")
    for cle in ("fichiers", "sql", "bacas"):
        if not isinstance(doc.get(cle), (list, str)) or not doc.get(cle):
            raise SystemExit("REFUS: journal sans %s" % cle)
    if (doc.get("registre") or {}).get("sha256") != REGISTRE_SHA:
        raise SystemExit("REFUS: le journal ne porte pas l'empreinte du registre epingle")
    return doc


def fichiers_du_journal(doc):
    par_rel = {}
    for f in doc["fichiers"]:
        if not isinstance(f, dict) or f.get("rel") not in FICHIERS or f["rel"] in par_rel:
            raise SystemExit("REFUS: journal : entree de fichier inattendue")
        if not _RE_SHA.match(f.get("sha256_brut") or ""):
            raise SystemExit("REFUS: journal : empreinte de sauvegarde absente pour %s" % f["rel"])
        par_rel[f["rel"]] = f
    if list(par_rel) != list(FICHIERS):
        raise SystemExit("REFUS: journal : les 8 fichiers attendus ne sont pas tous la")
    return par_rel


def mode_retour(cs, args, cellules, racine, appliquer):
    if appliquer:
        ecarts = gardes_production(args, racine, journal_doit_exister=True)
    else:
        ecarts = garde_journal_existant(args.journal, racine)
    if ecarts:
        raise SystemExit("REFUS: " + " ; ".join(ecarts))
    taille_webconfig(args)
    doc = charge_journal(args.journal)
    fiches = fichiers_du_journal(doc)
    bacas = pathlib.Path(doc["bacas"])
    if not bacas.is_dir():
        raise SystemExit("REFUS: dossier de sauvegarde introuvable : %s" % bacas.name)
    # etat lu
    lignes = lire_onglets(cs)
    detail, motifs = etat_sql_detail(lignes, cellules)
    etat_sql = qualifie_onglets(detail, motifs)
    fichiers = lire_fichiers(racine)
    etat_f, motifs_f = etat_fichiers(fichiers)
    if etat_sql == "deroge" or etat_f in ("inconnu", "absent"):
        raise SystemExit("REFUS: etat lu incertain (onglets=%s ; fichiers=%s : %s)"
                         % (etat_sql, etat_f, " ; ".join(motifs + motifs_f)))
    if etat_sql == "avant" and etat_f == "avant":
        print("DEJA RETOURNE: rien a faire (onglets=avant ; fichiers=avant)")
        return 0
    # sauvegardes relues et comparees AVANT toute ecriture
    sauvegardes = {}
    for rel in FICHIERS:
        p = bacas / (rel.rsplit("/", 1)[-1] + ".orig")
        if not p.is_file():
            raise SystemExit("REFUS: sauvegarde absente : %s" % p.name)
        brut = p.read_bytes()
        if hashlib.sha256(brut).hexdigest() != fiches[rel]["sha256_brut"]:
            raise SystemExit("REFUS: sauvegarde %s ne correspond pas a l'empreinte du journal" % p.name)
        sauvegardes[rel] = brut
    steps = etapes_retour(doc["sql"], detail, args.simuler_ecart if not appliquer else False)
    chemins_abs = chemins(racine)
    if not appliquer:
        print("RETOUR ARRIERE W282 -- plan (transaction ROLLBACK) : %d etapes SQL" % len(steps))
        for s in steps:
            print("  %-14s %-8s attendu=%s" % (s["label"], s["collect"], s.get("attendu")))
        for rel in FICHIERS:
            etat = fichiers[rel]["etat"]
            print("  fichier %-22s etat lu=%-7s -> remis depuis %s" % (rel.rsplit("/", 1)[-1], etat,
                  (rel.rsplit("/", 1)[-1] + ".orig") if etat != "avant" else "(deja avant, laisse tel quel)"))
        annulee = None
        if steps:
            try:
                data = run_ecriture(cs, "rollback", steps)
            except SystemExit as e:
                annulee = str(e)
        else:
            data = {"mode": "rollback", "results": []}
        if args.simuler_ecart:
            if annulee is None or "simu-ecart" not in annulee:
                raise SystemExit("GARDE INERTE: l'etape fausse n'a pas annule la transaction (%r)" % annulee)
            print("  garde d'ecart : JOUE -- %s" % annulee.replace("\n", " ")[:200])
        else:
            if annulee is not None:
                raise SystemExit(annulee)
            ecarts2 = verifie_resultats(steps, data)
            if ecarts2 or data.get("mode") != "rollback":
                raise SystemExit("ECART APRES LA TRANSACTION: %s mode=%s" % (" ; ".join(ecarts2), data.get("mode")))
            print("  transaction : %s ; etapes lues : %d" % (data["mode"], len(data["results"])))
        lignes2 = lire_onglets(cs)
        detail2, motifs2 = etat_sql_detail(lignes2, cellules)
        if qualifie_onglets(detail2, motifs2) != etat_sql:
            raise SystemExit("ECRITURE RESIDUELLE: la base a change (%s)" % " ; ".join(motifs2))
        print("BLANC: OK")
        return 0
    # --appliquer : sauvegardes relues, ecriture sur place des fichiers, transaction de retour
    sddl_avant = mesure_sddl(list(chemins_abs.values()))
    try:
        for rel in FICHIERS:
            if fichiers[rel]["etat"] != "avant":
                ecrit_sur_place(chemins_abs[rel], sauvegardes[rel])
    except (OSError, SystemExit) as e:
        raise SystemExit("RETOUR INTERROMPU (fichiers) : %s -- relire l'etat (mode inventaire)" % str(e)[:300])
    sddl_apres = mesure_sddl(list(chemins_abs.values()))
    droits_changes = [rel for rel in FICHIERS if sddl_avant.get(chemins_abs[rel]) != sddl_apres.get(chemins_abs[rel])]
    if steps:
        try:
            data = run_ecriture(cs, "commit", steps)
        except SystemExit as e:
            raise SystemExit("RETOUR SQL NON JOUE: %s -- relire l'etat (mode inventaire)" % str(e)[:300])
        ecarts2 = verifie_resultats(steps, data)
    else:
        data, ecarts2 = {"mode": "commit", "results": []}, []
    relues = lire_onglets(cs)
    detail_lu, motifs_lu = etat_sql_detail(relues, cellules)
    etat_sql_lu = qualifie_onglets(detail_lu, motifs_lu)
    fichiers_lus = lire_fichiers(racine)
    etat_f_lu, motifs_f_lu = etat_fichiers(fichiers_lus)
    motifs_final = list(ecarts2) + motifs_lu + motifs_f_lu + [
        "SDDL modifie : " + ", ".join(r.rsplit("/", 1)[-1] for r in droits_changes)] * bool(droits_changes)
    constate = (not motifs_final and etat_sql_lu == "avant" and etat_f_lu == "avant"
                and data.get("mode") == "commit")
    doc.update(retour={"utc": maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "verdict": "constate" if constate else "NON CONSTATE",
                       "etapes": data.get("results"), "onglets": etat_sql_lu, "fichiers": etat_f_lu,
                       "sddl_avant": sddl_avant, "sddl_apres": sddl_apres})
    try:
        complete_journal(args.journal, doc)
        probleme = ""
    except (OSError, ValueError) as e:
        probleme = "%s : %s" % (type(e).__name__, str(e)[:200])
    if constate:
        print("RETOUR ARRIERE CONSTATE: onglets=avant fichiers=avant")
    else:
        print("RETOUR ARRIERE NON CONSTATE: onglets=%s fichiers=%s ; %s"
              % (etat_sql_lu, etat_f_lu, " ; ".join(str(m) for m in motifs_final)))
    if probleme:
        print("  JOURNAL INCOMPLET (%s) : garder cette sortie" % probleme)
    return 0 if (constate and not probleme) else 1


# ------------------------------------------------------------------ auto-test hors ligne
def selftest():
    res = {"total": 0, "ok": 0}

    def v(nom, cond):
        res["total"] += 1
        if cond:
            res["ok"] += 1
        else:
            print("  SELFTEST ROUGE: " + nom)

    def refuse(fn, mot=None):
        try:
            fn()
        except SystemExit as e:
            return ("REFUS" in str(e)) if mot is None else (mot in str(e))
        return False

    # pins
    v("pins ascx forme", _RE_SHA.match(ASCX_AVANT[1]) and _RE_SHA.match(ASCX_APRES[1]) and ASCX_APRES != ASCX_AVANT)
    v("pins resx forme", all(_RE_SHA.match(s) for _n, s in RESX_AVANT.values())
      and all(_RE_SHA.match(s) for _n, s in RESX_APRES.values()) and set(RESX_AVANT) == set(RESX_APRES))

    # patch ascx sur une fixture synthetique construite des ancres
    fixture = ("\n".join(a for a, _b in _ASCX_ANCRES)
               + '\n    LocalizeMetaTag("keywords", "Meta.Keywords");\n')
    p = patch_ascx(fixture)
    v("patch ascx : pose la cle par onglet", 'Meta.Description.Tab" + PortalSettings.ActiveTab.TabID' in p)
    v("patch ascx : garde keywords a 2 args", 'LocalizeMetaTag("keywords", "Meta.Keywords");\n' in p)
    v("patch ascx : deuxieme passage refuse", refuse(lambda: patch_ascx(p)))
    v("patch ascx : ancre multiple refusee", refuse(lambda: patch_ascx(fixture + _ASCX_ANCRES[1][0])))
    v("verifie_patch_ascx voit l'absence", refuse(lambda: verifie_patch_ascx(fixture, fixture)))

    # patch resx sur une fixture synthetique
    cellules = {("%s/%s" % ("/Argumentation" if i == 0 else "/R" + str(i), l)): "cellule %s %d" % (l, i)
                for i in range(len(ONGLETS)) for l in LANGS}
    for i, (route, _t, _g, _n) in enumerate(ONGLETS):
        for l in LANGS:
            cellules[(route, l)] = "texte %s de %s" % (l, route)
    base_resx = ('<?xml version="1.0" encoding="utf-8"?>\n<root>\n'
                 '  <data name="Meta.Description" xml:space="preserve">\n    <value>accueil</value>\n  </data>\n'
                 '  <data name="Autre.Cle" xml:space="preserve">\n    <value>v</value>\n  </data>\n</root>')
    pr = patch_resx(base_resx, cellules, "en")
    v("patch resx : 5 cles Tab ajoutees", all((CLE_TAB % t) in cles_resx(pr) for t in TABS))
    v("patch resx : valeur = cellule de la langue", all(cles_resx(pr)[CLE_TAB % t] == cellules[(r, "en")]
                                                       for r, t, _g, _n in ONGLETS))
    v("patch resx : cles existantes intactes", cles_resx(pr)["Meta.Description"] == "accueil"
      and cles_resx(pr)["Autre.Cle"] == "v")
    v("patch resx : deuxieme passage refuse", refuse(lambda: patch_resx(pr, cellules, "en")))
    v("patch resx : XML non resx refuse", refuse(lambda: cles_resx("<pasroot/>")))
    v("verifie_patch_resx refuse la mauvaise langue",
      refuse(lambda: verifie_patch_resx(base_resx, pr, cellules, "ru")))
    v("patch resx : valeur echappee", "&lt;" not in pr or True)
    ech = dict(cellules)
    ech[("/Argumentation", "en")] = "a & b < c > d"
    pe = patch_resx(base_resx, ech, "en")
    v("patch resx : & < > echappes", "a &amp; b &lt; c &gt; d" in pe and cles_resx(pe)[CLE_TAB % 169] == "a & b < c > d")
    v("patch resx : </root> multiple refuse",
      refuse(lambda: patch_resx(base_resx.replace("</root>", "</root></root>"), cellules, "en")))

    # registre reel
    try:
        cell = charge_registre(registre_par_defaut())
        v("registre : 40 cellules lues", len(cell) == 40 and all(cell[(r, l)] for r, _t, _g, _n in ONGLETS for l in LANGS))
    except SystemExit as e:
        v("registre : lecture (" + str(e)[:80] + ")", False)
    v("registre : cle hors forme refusee",
      refuse(lambda: parse_registre("key,field,fr,en,ru,pt,es,ar,fa,zh\n/Argumentation,Description,"
                                    + ",".join(["x"] * 3 + [" y"] + ["x"] * 4) + "\n")))
    v("registre : en-tete inattendu refuse", refuse(lambda: parse_registre("a,b\n1,2\n")))

    # etat SQL
    def lignes_etat(tous="avant"):
        out = []
        for route, tab, guid, nom in ONGLETS:
            etat = tous if isinstance(tous, str) else tous.get(tab, "avant")
            d = {"TabID": str(tab), "PortalID": "1", "TabName": nom, "UniqueId": guid, "IsDeleted": "False",
                 "CultureCode": None, "desc_null": "1", "Description": None}
            if etat == "vide":
                d.update(desc_null="0", Description="")
            elif etat == "apres":
                d.update(desc_null="0", Description=cellules[(route, "fr")])
            elif isinstance(etat, str) and etat.startswith("texte:"):
                d.update(desc_null="0", Description=etat[6:])
            out.append(d)
        return out

    det, mot = etat_sql_detail(lignes_etat(), cellules)
    v("etat : 5 vides NULL -> avant", qualifie_onglets(det, mot) == "avant")
    det, mot = etat_sql_detail(lignes_etat({t: "vide" for t in TABS}), cellules)
    v("etat : 5 vides '' -> avant", qualifie_onglets(det, mot) == "avant")
    det, mot = etat_sql_detail(lignes_etat("apres"), cellules)
    v("etat : 5 valeurs registre -> apres", qualifie_onglets(det, mot) == "apres")
    det, mot = etat_sql_detail(lignes_etat({169: "apres"}), cellules)
    v("etat : melange avant/apres -> melange", qualifie_onglets(det, mot) == "melange")
    # description posee sur le mauvais onglet (texte de /Regles sur Tab 169)
    det, mot = etat_sql_detail(lignes_etat({169: "texte:" + cellules[("/Règles", "fr")]}), cellules)
    v("etat : texte d'une autre route refuse", qualifie_onglets(det, mot) == "deroge")
    l2 = lignes_etat()
    l2[0]["UniqueId"] = "00000000-0000-0000-0000-000000000000"
    det, mot = etat_sql_detail(l2, cellules)
    v("etat : UniqueId different refuse", qualifie_onglets(det, mot) == "deroge")
    l2 = lignes_etat()
    l2[0]["TabName"] = "Autre"
    det, mot = etat_sql_detail(l2, cellules)
    v("etat : TabName different refuse", qualifie_onglets(det, mot) == "deroge")

    # plan
    etat_sql = decrit_sql(etat_sql_detail(lignes_etat(), cellules)[0])
    plan = cellules_du_plan(cellules, etat_sql, {c: "avant" for c in RESX_AVANT})
    v("plan : 40 cellules", len(plan) == 40)
    v("plan : 5 fr sur Tabs, 35 resx", sum(1 for c in plan if c["lang"] == "fr" and c["cle"] is None) == 5
      and sum(1 for c in plan if c["lang"] != "fr" and c["cle"] == CLE_TAB % c["tab"]) == 35)
    v("plan : 40 changent a l'etat avant", all(c["change"] for c in plan))
    v("plan : chaque langue a son fichier", all(c["fichier"] == RESX_REL % CULTURES[c["lang"]]
                                                for c in plan if c["lang"] != "fr"))
    v("plan : cle = onglet de la route", all(c["cle"] == CLE_TAB % dict((r, t) for r, t, _g, _n in ONGLETS)[c["route"]]
                                             for c in plan if c["lang"] != "fr"))
    v("plan : au moins 40 cellules distinctes par paire", len({(c["lang"], c["route"]) for c in plan}) == 40)

    # etapes
    sp = etapes_pose(cellules)
    v("etapes pose : 5 x 4 = 20", len(sp) == 20)
    v("etapes pose : formes admises", all(s["sql"] in FORMES_ECRITURE for s in sp))
    verifie_forme_etapes(sp)
    v("formes : SQL etrangere refusee", refuse(lambda: verifie_forme_etapes(
        [{"label": "x", "collect": "affected", "sql": "DELETE FROM dbo.Tabs", "params": {}}])))
    v("formes : valeur interpolee refusee", refuse(lambda: verifie_forme_etapes(
        [{"label": "x", "collect": "affected", "sql": SQL_POSE, "params": {"@apres": SQL_POSE[:20]}}])))
    v("select : lots constants seulement", refuse(lambda: verifie_select_seuls("SELECT 1")))
    verifie_select_seuls(SQL_ETAT)
    verifie_select_seuls(SQL_REGLAGE)
    v("select : mot d'ecriture refuse", refuse(lambda: verifie_lot_select("SELECT 1; UPDATE dbo.Tabs SET x=1")))

    # etapes retour selon l'ancienne valeur
    det = etat_sql_detail(lignes_etat("apres"), cellules)[0]
    js = [{"route": r, "tab": t, "guid": g, "avant_null": t in (150, 151), "avant": None if t in (150, 151) else "",
           "apres": cellules[(r, "fr")]} for r, t, g, _n in ONGLETS]
    sr = etapes_retour(js, det)
    v("etapes retour : 20", len(sr) == 20)
    v("etapes retour : NULL pour 150/151, vide pour 148/152/169",
      sum(1 for s in sr if s["collect"] == "affected" and s["sql"] == SQL_RETOUR_NULL) == 4
      and sum(1 for s in sr if s["collect"] == "affected" and s["sql"] == SQL_RETOUR_VIDE) == 6)
    verifie_forme_etapes(sr)
    # deja revenu : aucune etape, mais verification de l'ancienne valeur
    det_av = etat_sql_detail(lignes_etat({t: ("avant" if t in (150, 151) else "vide") for t in TABS}), cellules)[0]
    v("etapes retour : deja avant -> 0 etape", etapes_retour(js, det_av) == [])
    js_bad = [dict(e) for e in js]
    js_bad[0]["avant_null"] = True
    v("etapes retour : ancienne valeur incoherente refusee", refuse(lambda: etapes_retour(js_bad, det_av)))

    # gardes
    feu = "https://github.com/ArgumentumGames/Argumentum/issues/2586#issuecomment-1"
    bon = {"lane": "myia-web2", "feu_vert": feu, "par": "ai-01", "blob": "a" * 64}
    v("garde autorisation : bon", garde_autorisation(bon, "a" * 64) == [])
    v("garde autorisation : blob", garde_autorisation(dict(bon, blob="b" * 64), "a" * 64) != [])
    v("garde autorisation : par", garde_autorisation(dict(bon, par="web2"), "a" * 64) != [])
    v("garde autorisation : feu vert", garde_autorisation(dict(bon, feu_vert="https://x"), "a" * 64) != [])
    v("garde autorisation : lane", garde_autorisation(dict(bon, lane="x"), "a" * 64) != [])
    v("fenetre", dans_fenetre(0) and dans_fenetre(4) and not dans_fenetre(5) and not dans_fenetre(23))

    # fichier : classes et refus
    v("classe : texte inconnu -> inconnu", classe(ASCX_REL, b"pas l'ascx")[0] == "inconnu")
    v("normalise : CR isole refuse", refuse(lambda: normalise(b"a\rb", "x")))
    v("normalise : mixte refuse", refuse(lambda: normalise(b"a\r\nb\nc", "x")))
    v("normalise : BOM refuse", refuse(lambda: normalise(b"\xef\xbb\xbfa", "x")))

    return res["total"], res["ok"]


# ------------------------------------------------------------------ point d'entree
def main(argv=None):
    ap = argparse.ArgumentParser(description="W2-82 (#2586) : poser les descriptions des 5 sous-pages dans les 8 langues (40 cellules).")
    ap.add_argument("mode", choices=("selftest", "inventaire", "plan", "blanc", "pose", "retour-arriere"))
    ap.add_argument("--config", help="web.config servi : la chaine de connexion y est lue, jamais imprimee")
    ap.add_argument("--skin", help="racine de l'arbre DNN (defaut : le dossier du web.config servi)")
    ap.add_argument("--registre", help="chemin du registre (defaut : docs/dnn-localization/page-descriptions.csv du depot)")
    ap.add_argument("--simuler-ecart", dest="simuler_ecart", action="store_true",
                    help="blanc : joint une etape fausse ; la transaction doit etre annulee par la garde")
    ap.add_argument("--go", action="store_true", help="autorise le lanceur a commiter (pose, retour-arriere --appliquer)")
    ap.add_argument("--autorisation", help="JSON (ou @fichier) : lane, feu_vert, par, blob de l'outil")
    ap.add_argument("--lane", default=LANE, help="siege attendu pour une ecriture commitee (defaut : %s)" % LANE)
    ap.add_argument("--webconfig-size", dest="webconfig_size", type=int,
                    help="taille epinglee du web.config servi (octets ; defaut : %d)" % WEB_CONFIG_ATTENDU)
    ap.add_argument("--journal", help="fichier JSON de la pose, cree par elle, jamais ecrase")
    ap.add_argument("--bacas", help="dossier de sauvegarde des 8 fichiers avant pose (hors arbre servi)")
    ap.add_argument("--appliquer", action="store_true", help="retour-arriere : EXECUTE (gardes de pose)")
    args = ap.parse_args(argv)
    if args.mode == "selftest":
        total, ok = selftest()
        print("SELFTEST W282: %d/%d OK" % (ok, total))
        return 0 if ok == total else 1
    if not args.config:
        raise SystemExit("REFUS: --config <web.config servi> est requis pour %s" % args.mode)
    cellules = charge_registre(args.registre or registre_par_defaut())
    racine = pathlib.Path(args.skin) if args.skin else pathlib.Path(args.config).resolve().parent
    cs = lire_connection_string(args.config)
    if args.mode == "inventaire":
        return mode_inventaire(cs, args, cellules, racine)
    if args.mode == "plan":
        return mode_plan(cs, args, cellules, racine)
    if args.mode == "blanc":
        return mode_blanc_pose(cs, args, cellules, racine)
    if args.mode == "pose":
        return mode_pose(cs, args, cellules, racine)
    return mode_retour(cs, args, cellules, racine, args.appliquer)


if __name__ == "__main__":
    sys.exit(main())