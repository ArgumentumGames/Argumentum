#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Campagne de mutants de l'outil de pose W2-44 (#2173, grain P24-93).

Ce que c'est
------------
La fiche `docs/dnn/2173-w242-pose-redirection-https-2026-12-05.md` (section 7) annonce
des mutants d'implementation : « 37 joues, 37 tues ». Ce chiffre n'etait pas REJOUABLE :
rien dans le depot ne portait l'ancre de chaque mutant, sa forme mutante, ni le cas qui
doit le tuer. Une fiche qui dit un compte mais ne dit pas comment le recomputer est un
compte que personne ne peut verifier.

Ce script est ce harnais. Chaque mutant y est une entree :
  - `fichier`  : le fichier mute (outil, banc ou module de droits) ;
  - `ancre`    : le texte d'origine, verifie AVANT toute ecriture (il doit apparaitre
                 EXACTEMENT une fois : une ancre fausse avorte la campagne plutot que de
                 muter le mauvais endroit) ;
  - `mutant`   : le texte de remplacement ;
  - `attendu`  : le cas du banc qui doit ROUGIR (regex sur les libelles rouges) ;
  - `plateforme`: `windows` quand le cas tueur n'existe que sur Windows (descripteur de
                 securite) — ailleurs le mutant est « hors perimetre », pas « survive » ;
  - `pwsh_min` : PowerShell 7 exige par le cas tueur (P3 est declare non applicable
                 sous Windows PowerShell 5.1) ;
  - `ci`       : le mutant est rejoue dans la CI ubuntu (peu de mutants : la CI est
                 lente ; la campagne complete est une commande locale).

Comment ça joue
--------------
1. Le depot n'est JAMAIS touche. L'outil, le banc, le module de droits et le gabarit
   sont COPIES dans un temporaire HORS de tout depot git (un `.git` dans un ancetre
   reveillerait les cas qui mesurent le depot de l'outil).
2. Temoin : le banc joue une fois la copie NON MUTEE. Il doit etre VERT. Un banc rouge
   ne prouve rien : la campagne s'arrete la.
3. Chaque mutant est applique sur la copie, le banc rejoue, puis la copie est restauree.
4. Un mutant est TUE quand le banc sort en code non nul ET qu un libelle rouge porte le
   cas attendu. Un code non nul seul ne compte pas (le banc peut mourir d'une autre
   cause) ; c'est la meme regle que dans la fiche.

Commande
--------
    python -I tools/2173-w242-mutant-campaign.py                  # campagne complete
    python -I tools/2173-w242-mutant-campaign.py --profil ci      # sous-ensemble CI
    python -I tools/2173-w242-mutant-campaign.py --ids x1-relecture-descripteur-desactivee
    python -I tools/2173-w242-mutant-campaign.py --shell powershell   # Windows PowerShell 5.1

Codes de sortie : 0 = campagne verte (tous les mutants joues sont tues) ; 1 = au moins
un mutant a survecu, une ancre est fausse, ou le temoin n'est pas vert ; 2 = REFUS (le
banc n'a pas rendu de bilan, ou sa ligne de bilan ne porte pas la plateforme ou la
version de PowerShell — le perimetre des mutants ne se deduit pas d'une lecture
absente : la campagne s'arrete avant de classer quoi que ce soit).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OUTIL = os.path.join("docs", "dnn", "2173-w242-pose-redirection-https.ps1")
BANC = os.path.join("docs", "dnn", "2173-w242-pose-redirection-https-autotest.ps1")
MODULE = os.path.join("docs", "dnn", "2398-acl-preserve.ps1")
GABARIT = os.path.join("DNNPlatform", "web.config.example")

# ---------------------------------------------------------------------------
# La campagne. Chaque entree porte son ANCRE (texte d'origine, verifie), sa FORME
# mutante, et le CAS qui doit la tuer.
# ---------------------------------------------------------------------------
CAMPAGNE = [
    # --- le quadrant C2 : le module rend la main sans lever --------------------
    {
        "id": "x1-relecture-descripteur-desactivee",
        "fichier": OUTIL,
        "ancre": "\n            if (-not (Test-FileDescriptorEqual $descriptor0 $dAfter)) { throw 'apres le remplacement, le descripteur relu n est pas le descripteur capture' }",
        "mutant": "\n            if ($false) { throw 'apres le remplacement, le descripteur relu n est pas le descripteur capture' }",
        "attendu": r"R6",
        "plateforme": "windows",
        "ci": False,
        "note": "La RELECTURE du descripteur par l outil desactivee : seul temoin du quadrant « module rend la main, droits non remis ».",
    },
    # --- le constat C3 : le seam fabrique un verdict --------------------------
    {
        "id": "c3-seam-refus-desactive",
        "fichier": OUTIL,
        "ancre": "\n        Fail $EXIT_REFUS 'REFUS' (\"ARGUMENTUM_W242_REGISTRY_ROOT est defini ('{0}') : c est le seam d auto-test de la sonde, et une ruche factice peut FABRIQUER un « module present ». Refus de poser sur un verdict fabrique (sans module reel, IIS refuse le fichier entier : 500.19). Retirer la variable, puis rejouer.\" -f $seam)",
        "mutant": "\n        Write-Output (\"ARGUMENTUM_W242_REGISTRY_ROOT est defini ('{0}') : c est le seam d auto-test de la sonde, et une ruche factice peut FABRIQUER un « module present ». Refus de poser sur un verdict fabrique (sans module reel, IIS refuse le fichier entier : 500.19). Retirer la variable, puis rejouer.\" -f $seam)",
        "attendu": r"P5",
        "plateforme": "toutes",
        "ci": True,
        "note": "Le refus de poser sur un verdict FABRIQUE (seam d auto-test) transforme en Write-Output : la pose passe.",
    },
    # --- la garde git (constat C1) --------------------------------------------
    {
        "id": "c1-git-motif-sensible-a-la-casse",
        "fichier": OUTIL,
        "ancre": "':(icase)web.config'",
        "mutant": "'web.config'",
        "attendu": r"G4",
        "plateforme": "toutes",
        "ci": True,
        "note": "Motif git sensible a la casse : la garde se tait sur un depot qui porte `Web.config`.",
    },
    # --- les refus de l'outil (M) ---------------------------------------------
    {
        "id": "m1-refus-module-absent-desactive",
        "fichier": OUTIL,
        "ancre": "\n    if (-not $module.Present) {\n        Fail $EXIT_REFUS 'REFUS' \"le module URL Rewrite n'est pas installe : IIS refuserait le fichier ENTIER (500.19, section rewrite illisible). Installer le module, puis rejouer.\"",
        "mutant": "\n    if ($false) {\n        Fail $EXIT_REFUS 'REFUS' \"le module URL Rewrite n'est pas installe : IIS refuserait le fichier ENTIER (500.19, section rewrite illisible). Installer le module, puis rejouer.\"",
        "attendu": r"M1",
        "plateforme": "toutes",
        "ci": False,
        "note": "Refus « module absent » desactive : la regle se pose sur un site ou IIS refusera le fichier entier.",
    },
    {
        "id": "m5-xml-illisible-traite-vide",
        "fichier": OUTIL,
        "ancre": "\n        Fail $EXIT_REFUS 'REFUS' (\"le web.config servi n'est pas du XML valide : {0}. Refus (on ne pose pas dans un fichier deja casse).\" -f $_.Exception.Message)",
        "mutant": "\n        Write-Output (\"le web.config servi n'est pas du XML valide : {0}. Refus (on ne pose pas dans un fichier deja casse).\" -f $_.Exception.Message)",
        "attendu": r"M5",
        "plateforme": "toutes",
        "ci": False,
        "note": "Le refus « XML invalide » devient un simple ecrit : la cause n est plus nommee par la ligne de refus.",
    },
    {
        "id": "m6-deux-rewrite-acceptes",
        "fichier": OUTIL,
        "ancre": "\n    if ($rewriteNodes.Count -gt 1) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M6",
        "plateforme": "toutes",
        "ci": False,
        "note": "Deux sections <rewrite> acceptees.",
    },
    {
        "id": "m8-sonde-indeterminee-acceptee",
        "fichier": OUTIL,
        "ancre": "\n    if (-not $module.Determined) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M8",
        "plateforme": "toutes",
        "ci": False,
        "note": "Sonde INDETERMINE acceptee (le garde ne decide plus).",
    },
    {
        "id": "m9-cible-absente-acceptee",
        "fichier": OUTIL,
        "ancre": "\n    if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M9",
        "plateforme": "toutes",
        "ci": False,
        "note": "Une cible sans web.config est acceptee.",
    },
    {
        "id": "m10-deja-posee-sans-module-accepte",
        "fichier": OUTIL,
        "ancre": "\n            if (-not $module.Present) {",
        "mutant": "\n            if ($false) {",
        "attendu": r"M10",
        "plateforme": "toutes",
        "ci": False,
        "note": "Regle deja posee MAIS module absent : l etat degrade n est plus signale.",
    },
    {
        "id": "m11-apply-sans-backupdir-accepte",
        "fichier": OUTIL,
        "ancre": "\n    if ([string]::IsNullOrWhiteSpace($BackupDir)) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M11",
        "plateforme": "toutes",
        "ci": False,
        "note": "-Apply sans -BackupDir accepte : la pose n aurait pas de retour arriere.",
    },
    {
        "id": "m12-dossier-de-sauvegarde-absent-accepte",
        "fichier": OUTIL,
        "ancre": "\n    if (-not (Test-Path -LiteralPath $BackupDir -PathType Container)) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M12",
        "plateforme": "toutes",
        "ci": False,
        "note": "Repertoire de sauvegarde inexistant accepte.",
    },
    {
        "id": "m13-gabarit-introuvable-accepte",
        "fichier": OUTIL,
        "ancre": "\n    if (-not (Test-Path -LiteralPath $Template -PathType Leaf)) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M13",
        "plateforme": "toutes",
        "ci": False,
        "note": "Gabarit introuvable accepte.",
    },
    {
        "id": "m14-racine-absente-acceptee",
        "fichier": OUTIL,
        "ancre": "\n    if (-not (Test-Path -LiteralPath $Root -PathType Container)) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M14",
        "plateforme": "toutes",
        "ci": False,
        "note": "Racine absente acceptee.",
    },
    {
        "id": "m15-gabarit-a-deux-rewrite-ajoute",
        "fichier": OUTIL,
        "ancre": "\n    if ($open.Count -ne 1 -or $close.Count -ne 1) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M15",
        "plateforme": "toutes",
        "ci": False,
        "note": "Gabarit a deux sections <rewrite> accepte.",
    },
    {
        "id": "m16-sans-systemwebserver-accepte",
        "fichier": OUTIL,
        "ancre": "\n    if ($webServerNodes.Count -ne 1) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M16",
        "plateforme": "toutes",
        "ci": False,
        "note": "Fichier servi sans <system.webServer> accepte.",
    },
    {
        "id": "m17-rewrite-sans-rules-accepte",
        "fichier": OUTIL,
        "ancre": "\n        if ($rulesNodes.Count -ne 1) {",
        "mutant": "\n        if ($false) {",
        "attendu": r"M17",
        "plateforme": "toutes",
        "ci": False,
        "note": "<rewrite> sans <rules> accepte.",
    },
    {
        "id": "m18-nom-multiple-accepte",
        "fichier": OUTIL,
        "ancre": "\n    if ($sameName.Count -gt 1) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M18",
        "plateforme": "toutes",
        "ci": False,
        "note": "Deux regles de meme nom acceptees.",
    },
    {
        "id": "m19-fins-de-ligne-mixtes-acceptees",
        "fichier": OUTIL,
        "ancre": "\n    if ($crlf -gt 0 -and $lfOnly -gt 0) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M19",
        "plateforme": "toutes",
        "ci": False,
        "note": "Fins de ligne mixtes acceptees.",
    },
    {
        "id": "m20-ancre-ambigue-acceptee",
        "fichier": OUTIL,
        "ancre": "\n            Fail $EXIT_REFUS 'REFUS' (\"{0} lignes </httpProtocol> : ancre ambigue, refus.\" -f $httpClose.Count)",
        "mutant": "\n            Write-Output (\"{0} lignes </httpProtocol> : ancre ambigue, refus.\" -f $httpClose.Count)",
        "attendu": r"M20",
        "plateforme": "toutes",
        "ci": False,
        "note": "Ancre ambigue acceptee (le refus devient un ecrit).",
    },
    {
        "id": "m21-octets-non-decodables-acceptes",
        "fichier": OUTIL,
        "ancre": "\n    if (-not $sameBytes) {",
        "mutant": "\n    if ($false) {",
        "attendu": r"M21",
        "plateforme": "toutes",
        "ci": False,
        "note": "Octets non decodables acceptes : l outil reecrirait le fichier avec U+FFFD.",
    },
    {
        "id": "m21-identite-comparee-sur-les-chaines",
        "fichier": OUTIL,
        "ancre": "\n    $sameBytes = ($rebuilt.Length -eq $body.Length)\n    if ($sameBytes) {\n        for ($k = 0; $k -lt $body.Length; $k++) { if ($rebuilt[$k] -ne $body[$k]) { $sameBytes = $false; break } }\n    }",
        "mutant": "\n    $sameBytes = $true",
        "attendu": r"M21",
        "plateforme": "toutes",
        "ci": False,
        "note": "Garde d identite des octets neutralisee ($sameBytes toujours vrai) : la relecture octet par octet disparait, la garde ne peut plus jamais refuser.",
    },
    {
        "id": "m22-module-de-droits-absent-accepte",
        "fichier": OUTIL,
        "ancre": "\n        if (-not (Test-Path -LiteralPath $aclModule)) {",
        "mutant": "\n        if ($false) {",
        "attendu": r"M22",
        "plateforme": "windows",
        "ci": False,
        "note": "Module de preservation des droits absent accepte : File.Replace perd les droits (incident du 2026-11-29).",
    },
    # --- W2-42 (3), 07/12 : le <system.webServer> de RACINE ---------------------
    # Un web.config servi porte un <system.webServer> par <location> (17 dans celui de
    # production, mesure du 06/12). Chacun de ces mutants remet UN des defauts d avant le
    # 07/12, qui refusait ce fichier (code 2) ou composait une pose dans un <location>.
    {
        "id": "l1-racine-lue-par-axe-descendant",
        "fichier": OUTIL,
        "ancre": "\n    $webServerNodes = @($tgtDoc.SelectNodes('/*[local-name()=\"configuration\"]/*[local-name()=\"system.webServer\"]'))",
        "mutant": "\n    $webServerNodes = @($tgtDoc.SelectNodes('//*[local-name()=\"system.webServer\"]'))",
        "attendu": r"A8",
        "plateforme": "toutes",
        "ci": True,
        "note": "Avant le 07/12 : tous les descendants lus comme racine (17 dans le fichier de production, qui etait refuse, code 2).",
    },
    {
        "id": "l2-racine-relue-par-axe-descendant",
        "fichier": OUTIL,
        "ancre": "\n    $newWebServer = @($newDoc.SelectNodes('/*[local-name()=\"configuration\"]/*[local-name()=\"system.webServer\"]'))",
        "mutant": "\n    $newWebServer = @($newDoc.SelectNodes('//*[local-name()=\"system.webServer\"]'))",
        "attendu": r"A8",
        "plateforme": "toutes",
        "ci": True,
        "note": "Relecture apres insertion sur l axe descendant : la pose juste est refusee en code 4 (3 elements la ou l outil en attend 1).",
    },
    {
        "id": "l3-ancres-cherchees-dans-tout-le-fichier",
        "fichier": OUTIL,
        "ancre": "\n    $inRoot = @($lines | Where-Object { $_.Index -ge $webServerOpen[0].Index -and $_.Index -le $webServerClose[0].Index })",
        "mutant": "\n    $inRoot = @($lines)",
        "attendu": r"A8",
        "plateforme": "toutes",
        "ci": True,
        "note": "Ancres cherchées hors de la racine : le </httpProtocol> d un <location> rend l ancre ambigue (refus) ; sur <rewrite> existant, le DERNIER </rewrite> du fichier est pris (celui d un <location>).",
    },
    {
        "id": "l4-tranche-de-racine-non-verifiee",
        "fichier": OUTIL,
        "ancre": "\n            if ($probe.DocumentElement.OuterXml -ceq $expected) {",
        "mutant": "\n            if ($null -ne $probe.DocumentElement) {",
        "attendu": r"A11",
        "plateforme": "toutes",
        "ci": False,
        "note": "La premiere paire bien formee est prise pour la racine : un <system.webServer> en commentaire, place avant, devient la racine.",
    },
    {
        "id": "l5-racine-introuvable-acceptee",
        "fichier": OUTIL,
        "ancre": "\n        Fail $EXIT_REFUS 'REFUS' (\"le <system.webServer> de racine est introuvable en texte (lignes <system.webServer> : {0}, </system.webServer> : {1}) : structure inattendue.\" -f $openLineCount, $closeLineCount)",
        "mutant": "\n        Write-Output (\"le <system.webServer> de racine est introuvable en texte (lignes <system.webServer> : {0}, </system.webServer> : {1}) : structure inattendue.\" -f $openLineCount, $closeLineCount)",
        "attendu": r"M23",
        "plateforme": "toutes",
        "ci": False,
        "note": "Refus devenu un ecrit : l outil continue sans tranche de racine.",
    },
    # --- la sonde REELLE (P) ---------------------------------------------------
    {
        "id": "p1-schema-iis-force-absent",
        "fichier": OUTIL,
        "ancre": "\n        if (Test-Path -LiteralPath $schema) { $present = $true; $evidence.Add(('schema IIS : {0}' -f $schema)) }",
        "mutant": "\n        if ($false) { $present = $true; $evidence.Add(('schema IIS : {0}' -f $schema)) }",
        "attendu": r"P1",
        "plateforme": "toutes",
        "ci": False,
        "note": "Le schema IIS factice ne decide plus : le temoin de P1 disparait.",
    },
    {
        "id": "p2-sonde-auto-annonce-present",
        "fichier": OUTIL,
        "ancre": "\n        if (Test-Path -LiteralPath $schema) { $present = $true; $evidence.Add(('schema IIS : {0}' -f $schema)) }",
        "mutant": "\n        if ($true) { $present = $true; $evidence.Add(('schema IIS : {0}' -f $schema)) }",
        "attendu": r"P2",
        "plateforme": "toutes",
        "ci": False,
        "note": "La sonde annonce « present » sans lire le disque : le refus « module absent » ne vient plus.",
    },
    {
        "id": "p3-branche-hors-windows-retiree",
        "fichier": OUTIL,
        "ancre": "\n    else { $determined = $false; $evidence.Add('dossier Windows : inconnu (ni windir ni SystemRoot) : etat indeterminable hors Windows') }",
        "mutant": "\n    else { $determined = $true; $evidence.Add('dossier Windows : inconnu (ni windir ni SystemRoot) : etat indeterminable hors Windows') }",
        "attendu": r"P3",
        "plateforme": "toutes",
        "pwsh_min": 6,
        "ci": False,
        "note": "La branche « hors Windows » retiree : l etat devient determinable alors qu il ne l est pas (fail-closed perdu).",
    },
    {
        "id": "p4-registre-ignore",
        "fichier": OUTIL,
        "ancre": "\n    if ([string]::IsNullOrEmpty($registryRoot)) { $registryRoot = 'HKLM:' }",
        "mutant": "\n    if ($true) { $registryRoot = 'HKLM:' }",
        "attendu": r"P4",
        "plateforme": "windows",
        "ci": False,
        "note": "La ruche factice n est plus lue : le registre decide (le temoin de P4 change).",
    },
    {
        "id": "fail-closed-refus-retire",
        "fichier": OUTIL,
        "ancre": "\n    if (-not $module.Determined) {\n        Fail $EXIT_REFUS 'REFUS' 'sonde du module URL Rewrite inexecutable : etat INDETERMINE. Refus (fail-closed) : sans module, IIS refuse le fichier entier (500.19).'\n    }",
        "mutant": "\n    if (-not $module.Determined) {\n        Write-Output 'sonde du module URL Rewrite inexecutable : etat INDETERMINE. Refus (fail-closed) : sans module, IIS refuse le fichier entier (500.19).'\n    }",
        "attendu": r"M8|P3",
        "plateforme": "toutes",
        "ci": False,
        "note": "Le fail-closed devient un simple ecrit : l etat n est plus decide.",
    },
    # --- la garde git (G) ------------------------------------------------------
    {
        "id": "g1-garde-suivi-par-git-desactivee",
        "fichier": OUTIL,
        "ancre": "\n    if ($tracked.State -eq 'tracked') {",
        "mutant": "\n    if ($false) {",
        "attendu": r"G1",
        "plateforme": "toutes",
        "ci": False,
        "note": "La garde « web.config suivi par git » desactivee.",
    },
    {
        "id": "g23-etat-git-inconnu-non-imprime",
        "fichier": OUTIL,
        "ancre": "\n        Write-Output ('[INFO] suivi git : NON EVALUABLE ({0}) — la garde « fichier suivi par git » n a pas d effet sur cette cible.' -f $tracked.Detail)",
        "mutant": "",
        "attendu": r"G2|G3",
        "plateforme": "toutes",
        "ci": False,
        "note": "L etat NON EVALUABLE n est plus imprime : la garde se tait sans le dire.",
    },
    # --- le retour arriere (R) -------------------------------------------------
    {
        "id": "r12-remise-du-descripteur-jamais-tentee",
        "fichier": OUTIL,
        "ancre": "\n                Restore-FileDescriptor -Path $Target -Descriptor0 $Descriptor0",
        "mutant": "",
        "attendu": r"R1",
        "plateforme": "windows",
        "ci": False,
        "note": "Le retour arriere ne remet plus les DROITS : il ne rend que les octets.",
    },
    {
        "id": "r13-octets-de-la-sauvegarde-jamais-rendus",
        "fichier": OUTIL,
        "ancre": "\n        [IO.File]::WriteAllBytes($Target, [IO.File]::ReadAllBytes($Backup))",
        "mutant": "\n        # mutant : les octets de la sauvegarde ne sont jamais rendus",
        "attendu": r"R1|R3",
        "plateforme": "windows",
        "ci": False,
        "note": "Les octets ne sont jamais rendus : le retour arriere n annule rien.",
    },
    {
        "id": "r5-droits-annonces-sans-relecture",
        "fichier": OUTIL,
        "ancre": "\n                $rightsOk = [bool](Test-FileDescriptorEqual $Descriptor0 (Get-FileDescriptor -Path $Target))",
        "mutant": "\n                $rightsOk = $true",
        "attendu": r"R5",
        "plateforme": "windows",
        "ci": False,
        "note": "Les droits sont annonces remis SANS relecture : une restauration promise, non lue.",
    },
    # --- les formes positives (A) ---------------------------------------------
    {
        "id": "a1-insertion-decalee-d-un-caractere",
        "fichier": OUTIL,
        "ancre": "\n            $insertPos = $anchor.Start",
        "mutant": "\n            $insertPos = $anchor.Start + 1",
        "attendu": r"A6",
        "plateforme": "toutes",
        "ci": False,
        "note": "Sur l ANCRE DE REPLI (sans </httpProtocol>), la regle est inseree un caractere plus loin : plus la tranche du gabarit, et l outil refuse.",
    },
    {
        "id": "a1-insertion-collee-a-httpProtocol",
        "fichier": OUTIL,
        "ancre": "\n            $insertPos = $anchor.End + $nl.Length",
        "mutant": "\n            $insertPos = $anchor.End",
        "attendu": r"A1|A2",
        "plateforme": "toutes",
        "ci": False,
        "note": "Sur l ancre principale, la regle est collee a </httpProtocol> sans le saut de ligne : ce n est plus la tranche du gabarit a sa position.",
    },
    {
        "id": "acme-attente-inversee",
        "fichier": OUTIL,
        "ancre": "Negate = 'true';  IgnoreCase = 'false' }",
        "mutant": "Negate = 'false'; IgnoreCase = 'false' }",
        "attendu": r"A1|M3",
        "plateforme": "toutes",
        "ci": False,
        "note": "L attente ACME est inversee dans l outil : le gabarit sans exemption passe.",
    },
    {
        "id": "tranche-ecrite-sans-son-saut-de-ligne",
        "fichier": OUTIL,
        "ancre": "\n        $insertText = $spans.RewriteBlock + $nl",
        "mutant": "\n        $insertText = $spans.RewriteBlock",
        "attendu": r"A2|A6",
        "plateforme": "toutes",
        "ci": False,
        "note": "La tranche ecrite perd son saut de ligne final.",
    },
    {
        "id": "bom-perdu-a-l-ecriture",
        "fichier": OUTIL,
        "ancre": "\n    if ($tgt.HasBOM) {\n        $withBom = New-Object byte[] ($tgt.BomBytes.Length + $newBytes.Length)\n        [Array]::Copy($tgt.BomBytes, 0, $withBom, 0, $tgt.BomBytes.Length)\n        [Array]::Copy($newBytes, 0, $withBom, $tgt.BomBytes.Length, $newBytes.Length)\n        $newBytes = $withBom\n    }\n    [IO.File]::WriteAllBytes($temp, $newBytes)",
        "mutant": "\n    [IO.File]::WriteAllBytes($temp, $newBytes)",
        "attendu": r"A2",
        "plateforme": "toutes",
        "ci": False,
        "note": "Le BOM du fichier servi est perdu a l ecriture.",
    },
    {
        "id": "rejeu-traite-comme-conflit",
        "fichier": OUTIL,
        "ancre": "\n        if ((Get-SemanticSignature $actualSem) -ceq (Get-SemanticSignature $tplSem)) {",
        "mutant": "\n        if ((Get-SemanticSignature $actualSem) -cne (Get-SemanticSignature $tplSem)) {",
        "attendu": r"A3|A5",
        "plateforme": "toutes",
        "ci": False,
        "note": "Le rejeu est traite comme un conflit : l idempotence est cassee.",
    },
]


class Echec(Exception):
    """Un refus de la campagne : ancre fausse, temoin rouge, mutant survive."""


def log(message):
    print(message)


def build_mirror(root):
    """Copie l'outil, le banc, le module de droits et le gabarit hors de tout depot."""
    for rel in (OUTIL, BANC, MODULE, GABARIT):
        src = os.path.join(REPO, rel)
        if not os.path.isfile(src):
            raise Echec("fichier absent du depot : %s" % rel)
        dst = os.path.join(root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
    return root


def read_text(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def split_endings(text):
    """(corps sans fins de ligne, style de fin de ligne)."""
    if "\r\n" in text:
        return text.replace("\r\n", "\n"), "\r\n"
    return text, "\n"


def apply_mutation(path, entry):
    """Applique le mutant. L'ancre doit apparaitre EXACTEMENT une fois.

    L'ancre peut commencer par un saut de ligne : elle designe alors un DEBUT DE LIGNE
    (et non un fragment qui se rencontrerait aussi au milieu d'une autre ligne).
    """
    text = read_text(path)
    body, ending = split_endings(text)
    anchor = entry["ancre"]
    mutant = entry["mutant"]
    count = body.count(anchor)
    if count != 1:
        raise Echec(
            "ancre fausse : le texte d'origine apparait %d fois dans %s (il doit en apparaitre exactement 1)"
            % (count, entry["fichier"])
        )
    mutated = body.replace(anchor, mutant)
    write_text(path, mutated.replace("\n", ending) if ending != "\n" else mutated)


def restore(path, pristine):
    write_text(path, pristine)


def run_banc(mirror, shell):
    banc = os.path.join(mirror, BANC)
    proc = subprocess.run(
        [shell, "-NoProfile", "-File", banc],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        errors="replace",
    )
    return proc.returncode, proc.stdout or ""


def red_labels(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("[ROUGE]")]


def banc_verdict(output):
    """(vert?, controles, fixtures) lus sur la ligne de bilan du banc."""
    match = re.search(r"AUTOTEST: (PASS|FAIL) \((\d+) controles?, (\d+) fixtures?\)", output)
    if not match:
        return None
    return match.group(1) == "PASS", int(match.group(2)), int(match.group(3))


def plateforme_de(output):
    """('Windows'|'autre OS', version majeure de PowerShell) lus sur la ligne de bilan.

    La ligne du banc est « AUTOTEST: PASS (n controles, m fixtures) — PowerShell 7.4.6,
    Windows ». Le TIRET CADRATIN n'est pas une ancre : une console en page de code 437 ou
    850 (celle de Windows PowerShell 5.1 en France) ne sait pas le representer et le
    transcode en `?` ou `-`. Lire la version et la plateforme chacune de son cote rend la
    lecture insensible a ce transcodage ; les deux valeurs cherchees sont ASCII et
    survivent.

    Une lecture partielle est rendue TELLE QUELLE ((None, 7) si seule la plateforme
    manque) : l'appelant refuse en nommant ce qui manque, au lieu de deduire un perimetre
    d'un `None` (defaut mesure en P24-93 : `None != "Windows"` excluait six mutants
    Windows-only avec un PASS).
    """
    lignes = [ligne for ligne in output.splitlines() if "AUTOTEST:" in ligne]
    if not lignes:
        return None, None
    ligne = lignes[-1]
    version = re.search(r"PowerShell\s+(\d+)\.\d+", ligne)
    plateforme = re.search(r"\b(Windows|autre OS)\b", ligne)
    return (
        plateforme.group(1) if plateforme else None,
        int(version.group(1)) if version else None,
    )


def hors_perimetre(entry, plateforme, version):
    """None = jouable ici ; sinon la raison nommee de l'exclusion.

    Une lecture qui manque LEVE, elle n'exclut pas : une plateforme inconnue comparee a
    "Windows" rend « different », ce qui ecarte un mutant Windows-only sans l'avoir joue.
    C'est le defaut mesure en P24-93 ; la campagne affichait alors PASS avec 6 mutants
    hors perimetre que rien n'avait mesures.
    """
    if plateforme is None:
        raise Echec("plateforme inconnue : un mutant ne s exclut pas d une lecture absente")
    if entry.get("plateforme") == "windows" and plateforme != "Windows":
        return "cas tueur Windows seulement (descripteur de securite)"
    minimum = entry.get("pwsh_min")
    if minimum:
        if version is None:
            raise Echec("version de PowerShell inconnue : le mutant %s declare un pwsh_min"
                        % entry.get("id"))
        if version < minimum:
            return "cas tueur declare non applicable sous PowerShell %d" % (minimum - 1)
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Campagne de mutants de l'outil de pose W2-44 (#2173).")
    parser.add_argument("--profil", choices=("siege", "ci", "tous"), default="siege",
                        help="siege = tous les mutants jouables ici ; ci = sous-ensemble rejoue en CI ; tous = tout, y compris hors perimetre")
    parser.add_argument("--ids", default="", help="liste d'identifiants de mutants a jouer (virgule)")
    parser.add_argument("--shell", default="auto", help="auto | pwsh | powershell")
    parser.add_argument("--garder", action="store_true", help="conserve le miroir temporaire")
    args = parser.parse_args(argv)

    if args.shell == "auto":
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if not shell:
            raise Echec("aucun PowerShell trouve (pwsh ou powershell)")
    else:
        shell = shutil.which(args.shell)
        if not shell:
            raise Echec("interpreteur introuvable : %s" % args.shell)

    selection = [e for e in CAMPAGNE if not args.ids or e["id"] in [i.strip() for i in args.ids.split(",")]]
    if args.ids and len(selection) != len([i for i in args.ids.split(",") if i.strip()]):
        raise Echec("identifiant de mutant inconnu (voir la liste des ids)")

    temp = tempfile.mkdtemp(prefix="w242-campagne-")
    mirror = build_mirror(os.path.join(temp, "miroir"))
    log("CAMPAGNE: miroir = %s" % mirror)
    log("CAMPAGNE: interpreteur = %s" % shell)
    try:
        # --- temoin : la copie NON MUTEE doit etre verte -----------------------
        code, sortie = run_banc(mirror, shell)
        vert, controles, fixtures = banc_verdict(sortie)
        if vert is None:
            raise Echec("le banc n a pas rendu de bilan (ligne AUTOTEST absente)")
        plateforme, version = plateforme_de(sortie)
        # Refus AVANT toute classification : le perimetre d'un mutant se deduit de cette
        # ligne, et une lecture absente ne classe RIEN. Sans ce refus, `None` comparait
        # different de "Windows" et les six mutants Windows-only partaient en HORS
        # PERIMETRE pendant que la campagne annoncait PASS (P24-93).
        manquants = [nom for nom, valeur in (("la plateforme", plateforme),
                                            ("la version de PowerShell", version))
                     if valeur is None]
        if manquants:
            raise Echec(
                "la ligne de bilan du banc ne porte pas %s : le perimetre des mutants ne se "
                "deduit pas d une lecture absente (aucun mutant n a ete joue)" % " ni ".join(manquants)
            )
        log("CAMPAGNE: temoin = %s (%d controles, %d fixtures) — PowerShell %s, %s"
            % ("VERT" if vert else "ROUGE", controles, fixtures, version, plateforme))
        if not vert:
            for label in red_labels(sortie):
                log("  [ROUGE] temoin : %s" % label)
            raise Echec("le temoin n est pas vert : une campagne jouee sur un banc rouge ne prouve rien")

        joues, tues, hors = 0, 0, 0
        echecs = []
        for entry in selection:
            if args.profil == "ci" and not entry.get("ci"):
                continue
            raison = hors_perimetre(entry, plateforme, version)
            if raison and args.profil != "tous":
                hors += 1
                log("MUTANT %s : HORS PERIMETRE (%s)" % (entry["id"], raison))
                continue
            cible = os.path.join(mirror, entry["fichier"])
            pristine = read_text(cible)
            try:
                apply_mutation(cible, entry)
            except Echec as exc:
                echecs.append("%s : %s" % (entry["id"], exc))
                log("MUTANT %s : ANCRE FAUSSE — %s" % (entry["id"], exc))
                restore(cible, pristine)
                continue
            try:
                code, sortie = run_banc(mirror, shell)
                labels = red_labels(sortie)
                attendu = re.compile(entry["attendu"])
                touches = [l for l in labels if attendu.search(l)]
                joues += 1
                if code != 0 and touches:
                    tues += 1
                    log("MUTANT %s : TUE (%s)" % (entry["id"], ", ".join(touches[:3])))
                else:
                    detail = "code %d, %d libelle(s) rouge(s)" % (code, len(labels))
                    echecs.append("%s : SURVIT (%s)" % (entry["id"], detail))
                    log("MUTANT %s : SURVIT — %s" % (entry["id"], detail))
                    for label in labels[:6]:
                        log("    %s" % label)
            finally:
                restore(cible, pristine)

        log("")
        log("CAMPAGNE: %s (%d mutants joues, %d tues, %d hors perimetre)"
            % ("PASS" if not echecs else "FAIL", joues, tues, hors))
        for echec in echecs:
            log("  - %s" % echec)
        return 1 if echecs else 0
    finally:
        if args.garder:
            log("CAMPAGNE: miroir conserve = %s" % mirror)
        else:
            shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Echec as exc:
        print("CAMPAGNE: REFUS — %s" % exc)
        sys.exit(2)
