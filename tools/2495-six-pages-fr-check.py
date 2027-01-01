#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat des six pages FR du site (#2472, grain P24-95) — std-lib, hors ligne.

    python tools/2495-six-pages-fr-check.py              # le registre committé tient-il ?
    python tools/2495-six-pages-fr-check.py --self-test  # contrôle inverse par mutants

POURQUOI CE FICHIER EXISTE. Le grain P24-95 inscrit les textes français proposés des six
pages du site dans la colonne `fr` du registre EAV (`docs/dnn-localization/eav-content.csv`).
Ce contrat épingle le RÉSULTAT de ce geste, cellule par cellule : un texte repris,
retouché, ou perdu plus tard rougit au lieu de passer inaperçu. Il est lisible par
n'importe qui, sans base et sans réseau.

CE QUI EST ÉPINGLÉ
  1. Les 14 cellules écrites par le grain : l'empreinte sha256[:16] de leur valeur `fr`.
     Un accent ou une espace suffisent à la changer.
  2. La 15e cellule écrite PAR SUITE (décision owner du 07/12/2026, deux jeux × deux PDF) :
     la description du Poker léger, épinglée à part pour garder l'historique du grain lisible.
  3. Les 4 points RÉSERVÉS à l'owner : l'empreinte de leur valeur `fr`, celle que le site
     sert aujourd'hui. Le grain ne les touche pas — les modifier, c'est inventer un fait ou
     un droit que l'owner n'a pas donné.
  4. Les 7 colonnes autres que `fr`, sur les 685 enregistrements, dans un digest unique :
     le grain d'origine n'écrit qu'en français ; toute autre colonne qui bouge est un
     accident. Depuis P24-100 puis P24-120 (#2471), 35 traductions y sont entrées par
     décision — 14 de l'article 6, 21 de l'article 8. Puis P24-112 (#2472) : les 105
     cellules (15 clés × 7 langues : les 14 cellules `WRITTEN` du grain et la cellule
     dérivée `8BF57CB5…|Description`) traduites par la chaîne de #2182 — 35 + 105 = 140.
     Puis P24-137 (#2471) : 70 cellules (la légende des 8 articles, et titre, chapô, corps
     de l'article 8) ; P24-101 (#135) : 77 cellules (liens et titres des cartes de
     téléchargement) ; P24-184 (#2471, #135) : 42 cellules (les corps des articles 5, 7 et
     8, et titre, chapô, corps de l'article 9).
     Puis P24-188 (#2471, #135) : 16 cellules (les corps des articles 9 et 5 dans les 7 langues,
     et le corps des articles 7 et 8 en arabe) corrigées — les cinq jeux que l'article 9 annonce
     y portent le nom de leur carte, celui que l'article 5 cite aussi, et les guillemets arabes
     prennent l'espace insécable.
  5. Toutes les valeurs `fr` non écrites (les enregistrements, moins les clés de `WRITTEN` et la
     cellule dérivée), dans un digest unique : rien d'autre n'a bougé. Leur nombre n'est pas
     écrit ici : cette ligne en a porté un périmé deux fois. Une cellule de moins dans ce
     digest n'est pas une valeur disparue : c'est une cellule désormais épinglée une à une
     (`WRITTEN`).
  6. La FORME des valeurs écrites : pas de `**` (marquage markdown resté dans le HTML),
     pas de renvoi interne `§4` (le grain a retiré la référence au brouillon), balisage
     HTML équilibré.
  7. La TYPOGRAPHIE FRANÇAISE des valeurs écrites (grain P24-102) : aucune apostrophe
     droite U+0027 dans le texte (hors balise HTML), aucune espace simple U+0020 devant
     `?` `!` `:` `;`, aucune espace simple juste après `«` ou juste avant `»`. La règle
     opère HORS BALISE : le `:` de `style="font-weight: 400;"` ou d'un `href` n'est pas
     du texte, et l'apostrophe droite d'un attribut n'est pas une faute de typographie.
     Les GUILLEMETS s'y lisent sur le RENDU : les formes en entité `&laquo;` `&raquo;`
     `&#171;` `&#187;` comptent comme `«` et `»` (contre-revue du 07/12 : une paire en
     entité portait deux espaces simples que la lecture brute ne voyait pas). Le masque
     de balise reste calculé sur le texte brut : une entité d'attribut ne peut donc pas
     créer de frontière de balise. Limites mesurées le 07/12 dans la colonne `fr` :
     `&apos;` / `&#39;` et `&#32;` — 0 occurrence ; non décodées, elles resteraient
     invisibles à la règle.
  8. L'APPARIEMENT des deux entités de la page d'accueil (`PAIRS`, grain P24-107) : `22735AB5…`
     et `39622E28…` portent le même champ `Text` — P24-95 avait noté la seconde comme le
     « doublon exact non servi ». Mesuré le 08/12, l'exactitude était déjà entamée : les huit
     colonnes de langue différaient (dont `fr` : 642 caractères d'un côté, 500 de l'autre —
     506 octets). Ce grain ferme l'écart du `fr` ; les sept autres langues restent en report,
     comme celles de P24-95. La règle
     porte sur `fr` seule, et c'est un contrôle À PART des empreintes : deux empreintes justes
     peuvent s'écarter si l'une est ré-épinglée sans l'autre, et c'est ce qui s'était produit.

CE QUI N'EST PAS ÉPINGLÉ (et le reste ailleurs)
  - Le rendu de la page servie : aucune base n'est lue, aucun site n'est demandé.
  - Le détail des 7 autres langues des 15 clés traduites : P24-112 (#2472) les a reprises
    par la chaîne de #2182 (105 cellules) ; elles vivent dans le digest 4 et, pour les quatre
    cartes de téléchargement, dans la garde C# DnnDownloadCardsCanonGuardTests — pas cellule
    à cellule ici.
  - Le contenu de la fiche `docs/dnn-localization/2472-p24-95-six-pages-fr-2026-12-06.md`.

CONTRÔLES INVERSES (--self-test). Chaque règle est éprouvée sur un registre MUTÉ, et
chaque mutant est rendu VERT quand la règle qu'il vise est neutralisée : une garde qui ne
serait pas nécessaire ne verrait pas la différence.

    mutant                                     règle visée        neutralisée -> vert
    ---------------------------------------------------------------------------------
    une cellule écrite modifiée d'un caractère   1 (sha)          oui
    la cellule dérivée modifiée d'un caractère   2 (sha)          oui
    une description du jeu complet modifiée     1 (sha)          oui
    une cellule de l'article 8 modifiée         1 (sha)          oui
    une cellule réservée modifiée                3 (sha)          oui
    une colonne autre que `fr` modifiée          4 (digest)       oui
    une traduction de l'article 8 modifiée      4 (digest)       oui
    une valeur `fr` non écrite modifiée          5 (digest)       oui
    `**` laissé dans une cellule écrite          6 (forme)        oui
    balisage HTML cassé dans une cellule écrite  6 (forme)        oui
    une apostrophe droite remise (’ -> ')        7 (typo)         oui
    une espace simple remise avant `:`           7 (typo)         oui
    une espace simple derrière `&laquo;` (entité) 7 (typo)         oui
    une apostrophe droite dans une cellule NON écrite 7 (typo, étendue) oui
    les deux cellules de l'accueil divergent      8 (appariement)  oui

    le registre tel quel                        aucune           --           vert

Condition d'exécution : std-lib seule, hors ligne, aucun artefact, aucune base.
"""
import argparse
import csv
import hashlib
import io
import os
import pathlib
import sys
import tempfile
from html.parser import HTMLParser

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
REGISTRY = ROOT / "docs" / "dnn-localization" / "eav-content.csv"

HEADER = ["key", "app_id", "content_type", "entity_guid", "field", "field_type",
          "value_kind", "fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
FR = "fr"
LANGS = ("en", "ru", "pt", "es", "ar", "fa", "zh")
RECORDS = 685

# Les 14 cellules écrites par le grain P24-95 (colonne `fr` seulement), plus les deux
# descriptions du jeu complet écrites par P24-103 (les quatre descriptions présentent
# désormais les deux jeux Print and Play : le allégé dit sa sélection de cartes, le complet
# son absence de sélection).
# Ré-épinglées au grain P24-102 (typographie fr, 2026-12-07) : mêmes textes, apostrophe
# typographique et insécable avant `?!:;` appliquées. Seule `C50AC298…|Title` garde son
# empreinte : il n'y avait rien à y corriger.
# Ré-épinglées au grain P24-103 (libellés des deux jeux, 2026-12-07).
# Ré-épinglée au grain P24-104 (2026-12-08) : `2538A3F0…|Text` perd la phrase qui pendait
# (« Pour savoir lequel choisir, le guide ci-dessous dit à qui s'adresse chaque jeu et combien
# de joueurs il demande. ») — renvoi à un guide qui n'existe plus sous ce texte ; première
# phrase conservée. Le grain P24-104 applique aussi la typographie fr au RESTE de la colonne
# (55 cellules, règle 7), digest `DIGEST_FR_KEPT` ré-épinglé en conséquence.
# Ajoutée au grain P24-107 (2026-12-08) : `39622E28…|Text` reçoit, à l'octet près, la valeur
# `fr` de `22735AB5…|Text`. P24-95 avait noté la première comme le « doublon exact non servi » ;
# mesuré le 08/12, les huit colonnes de langue différaient déjà. Ce grain ferme l'écart du `fr` :
# même valeur, même empreinte. Ce qui est nouveau n'est pas l'empreinte mais l'APPARIEMENT
# (PAIRS), qui interdit aux deux `fr` de diverger de nouveau.
WRITTEN = {
    "3D017BC3-9694-4E2B-B86D-6020B293B24D|Text": "a71e72d9febf7112",
    "5451FB78-16F8-4653-B602-8890F81439BE|Text": "85ef13a1e22875e3",
    "22735AB5-C812-4F51-8EC6-D6D361F26562|Text": "7ce62f21ae22dac1",
    "89A1007F-D665-4EAE-8BF5-F46D142E1258|Text": "a671bb7dd26595f3",
    "BD9C25CE-07D7-48A8-8D63-C0A1E1F8B9BC|Text": "ab793490b408c3c4",
    "6A24AE92-8177-44EF-841B-6A7C41937597|Description": "f8b1370fe201d48c",
    "D19EAD6C-D6AB-46F3-ADB4-EC6FA0AFA360|Description": "c7c2535445a94fc2",
    "C50AC298-0283-46F8-A86D-72E5115F7BF5|Title": "9084a6ef920cf7e1",
    "C50AC298-0283-46F8-A86D-72E5115F7BF5|Description": "248d8bd1a4677b4d",
    "C0CAF546-D178-4E1C-BA6E-33E8AA692516|Description": "10dac0a0eb13f5e9",
    "39622E28-FD7B-4262-8FC8-0AD395C5B203|Text": "7ce62f21ae22dac1",
    "2538A3F0-9785-458E-9F8A-EDF4001B1BBE|Text": "5d78ae37141b09b3",
    "F94D9E30-C4B6-4A5C-98D1-3C14F369BE50|Text": "193a27f94e211888",
    "3FEDE42F-E494-4BE6-BFB6-08C1CE79F910|Summary": "e72770141464550e",
    "8A8636A4-069A-4692-A139-4773B161931B|Text": "4e2119293c8200c8",
    "AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F|Description": "00f2616244357f20",
    "494AB453-EC8B-4372-A6F7-A4A13A142153|Description": "00f2616244357f20",
    # Ajoutées au grain P24-100 (#2471, 2026-12-09) : les deux cellules de l'article 6 que le
    # grain réécrit dans la colonne `fr` — `Teaser` (396 -> 414 caractères) et `Content`
    # (6 350 -> 8 437). Elles n'étaient épinglées nulle part : le digest `fr_kept` les couvrait
    # comme « le reste de la colonne », donc une dérive y aurait été absorbée à la première
    # ré-épingle. Les voici nommées, avec leur empreinte.
    "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF|Teaser": "906b50ea90ae60dd",
    "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF|Content": "acc283d3d681921b",
    # Ajoutées au grain P24-120 (#2471, 2026-12-15) : l'article 8 entre au registre — une entité
    # News, 6 rangées nouvelles, 27 cellules. Les 6 valeurs `fr` sont épinglées ici, une à une,
    # dès l'écriture ; les 21 traductions (7 langues × Title, Teaser, Content) sont dans
    # `DIGEST_OTHER`. Même raison qu'au grain P24-100 : une cellule que rien ne nomme vit dans
    # le « reste de la colonne », et une dérive y serait absorbée à la première ré-épingle.
    "B9492027-7B72-44CE-82C0-937C491B44EC|Title": "9ee815793a515cbc",
    "B9492027-7B72-44CE-82C0-937C491B44EC|Image": "f9bc6e79ea10dd4d",
    "B9492027-7B72-44CE-82C0-937C491B44EC|CropAnchor": "3ad07da36ffde6b0",
    "B9492027-7B72-44CE-82C0-937C491B44EC|Teaser": "b3ed04009e966225",
    "B9492027-7B72-44CE-82C0-937C491B44EC|Content": "e14ea6dadbc918c9",
    "B9492027-7B72-44CE-82C0-937C491B44EC|UrlKey": "1535293ecd84f804",
    # Ajoutées au grain P24-137 (#2471, 2026-12-23) : les cellules `fr` que ce grain écrit et que
    # rien ne nommait encore — l'image de l'article 6, les corps des articles 1 à 5 et 7 (leur
    # légende dit ce que montre l'image, plus le chemin du fichier) et `C43A15A6…|Content`
    # (« cœurs »). Les 6 clés déjà nommées que le grain touche sont ré-épinglées à leur place :
    # 4 de l'article 8, le corps de l'article 6, `8A8636A4…|Text` (« mise en œuvre »).
    "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF|Image": "2c7c48c0cdeee1de",
    "D6A2A0CF-B256-4545-AAFC-DF8D222E282B|Content": "003a63c8d87327b4",
    "39355C1D-4E9E-47F3-822E-92B1B9880770|Content": "15ef57481fd2384a",
    "F2D87598-EEC5-44DA-A10B-E4CFEC2B8491|Content": "767dfaa283291cf3",
    "84094BAE-CA49-4881-A99E-9F11E83671B1|Content": "d3a31a6b040ec493",
    # Ré-épinglées au grain P24-184 (#2471, #135, 2026-12-27) : les légendes retouchées
    # (P24-151, contre-revue de #2708) des articles 5 et 7, et les sources de l'article 8
    # (pointeur `CrossLinkResolver.cs` rétabli) ; le corps de l'article 7 est repris de #2711.
    "3F913BF3-F0F7-47F7-AB49-6256F76AA55E|Content": "602ece0e4c5e6712",
    "2E10F534-92EC-41FD-A9BE-767FD992DB78|Content": "ead581f529dfe23d",
    "C43A15A6-63C3-47F5-A392-D86ABEEFD57D|Content": "9bab668f5cfaf1b0",
    # Ajoutées au grain P24-101 (#135) : les liens des huit cartes de téléchargement, vers la
    # dernière release publiée (leurs adresses exactes sont tenues par 458-derive-run-registry.py),
    # et le titre de la carte « petit format », dont l'archive n'est pas plus légère que l'autre.
    "CA1C2089-710E-4F85-8C6B-EDE5BDE53253|Link": "b87b19d88595d6ed",
    "D19EAD6C-D6AB-46F3-ADB4-EC6FA0AFA360|Link": "cdbc664a8a6e6863",
    "C0CAF546-D178-4E1C-BA6E-33E8AA692516|Link": "8f0bace39bc96f4a",
    "C50AC298-0283-46F8-A86D-72E5115F7BF5|Link": "2053c68c90b269a7",
    "AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F|Link": "e7a62b0e46f41ac0",
    "6A24AE92-8177-44EF-841B-6A7C41937597|Link": "64f3e17898815e4a",
    "494AB453-EC8B-4372-A6F7-A4A13A142153|Link": "b5527b5ea1f5f863",
    "8BF57CB5-4AC3-4E21-902C-32700B3C66BC|Link": "007b017ca2a5a0f5",
    "D19EAD6C-D6AB-46F3-ADB4-EC6FA0AFA360|Title": "6fb71f3af1a691fa",
    # Ajoutées au grain P24-184 (#2471, #135, 2026-12-27) : l'article 9 (l'annonce de la
    # version 2.0.0) entre au registre — une entité News, 6 rangées nouvelles, 27 cellules.
    # Les 6 valeurs `fr` sont épinglées ici une à une (même raison qu'à P24-120) ; les 21
    # traductions (7 langues × Title, Teaser, Content) sont dans `DIGEST_OTHER`. L'image de
    # l'article est ré-épinglée sur le commit de fusion de #2711 (`b0dd38d8`).
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|Title": "b1e337ebd4695187",
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|Image": "2e72177afacd26f3",
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|CropAnchor": "3ad07da36ffde6b0",
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|Teaser": "ad8cf2cac758ca57",
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|Content": "3979c61f82f82cb5",
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|UrlKey": "0f2696ea6ffcaa22",
}

# La cellule écrite PAR SUITE, sur décision owner du 07/12/2026 (deux jeux, allégé et complet,
# chacun en deux PDF) : la description du Poker léger reçoit le texte du Tarot léger avec deux
# substitutions mesurées (paquet, nombre de pages). Épinglée à part pour que l'historique du
# grain (14 cellules) reste lisible ; la règle de substitution elle-même est tenue par
# DnnDownloadCardsCanonGuardTests (C#), pas ici.
DERIVED = {
    "8BF57CB5-4AC3-4E21-902C-32700B3C66BC|Description": "d592cdbbaec20da7",
}

# Les 4 points réservés à l'owner : le grain garde ce que le site sert aujourd'hui.
KEPT = {
    "CA1C2089-710E-4F85-8C6B-EDE5BDE53253|Description": "eb405a9bc293322c",
    "830C93A5-68F0-423B-B385-20E72251A3CC|Description": "9160a21516944624",
    "BB66F63A-C403-4DA7-A62D-65BBF2AA418F|Title": "3d81082cadfc399a",
    "3FEDE42F-E494-4BE6-BFB6-08C1CE79F910|Title": "51a4d8a35d69f624",
}

# Ré-épinglés au grain P24-100 (#2471, 2026-12-09). Un digest qui bouge est un fait à dire,
# pas une valeur à recopier : `DIGEST_OTHER` couvre les 7 colonnes de langue autres que `fr`,
# et 14 traductions de l'article 6 y sont entrées par décision ; `DIGEST_FR_KEPT` couvre le
# `fr` des enregistrements que le grain n'écrit pas, et les deux cellules de cet article y
# vivaient. Les deux sont désormais dans `WRITTEN` : le digest a été RECALCULÉ APRÈS leur
# entrée dans l'ensemble exclu, pas avant — sinon épingler une cellule ne la retirerait pas
# du « reste » et deux contrôles se recouvriraient.
# Re-épinglé au grain de la chaîne de P24-120 (#2471, 2026-12-15) — le grain P24-120
# lui-même est décrit au bloc de `DIGEST_FR_KEPT` ci-dessous : 4 des 21 traductions de
# l'article 8 y sont remplacées par la sortie de la chaîne de #2182 (`Title` en et es,
# `Teaser` en et pt), les 17 autres restent celles de la séance. Seul CE digest bouge
# (mesuré : un seul défaut, le digest des colonnes hors `fr`).
# Re-épinglé à la passe 2 de P24-120 (#2471, 2026-12-16) : les 21 traductions de
# l'article 8 sont remplacées (20 par la sortie de la chaîne de #2182 avec le glossaire
# du site, 1 cellule de séance gardée : `Content` zh) et la note d'illustration quitte
# les 8 `Content` — dont le `fr`, dont l'épingle `WRITTEN` bouge elle aussi (mesuré : 2
# défauts avant ré-épinglage, cette épingle et CE digest ; `DIGEST_FR_KEPT` inchangé).
# Re-épinglé au grain P24-112 (#2472, 2026-12-18) : les 105 cellules des 7 colonnes hors `fr`
# (15 clés × 7 langues) sont remplacées par la sortie de la chaîne de #2182, vérifiée cellule
# par cellule puis contre-relue. Mesuré avant ré-épinglage : UN SEUL défaut, ce digest ;
# `DIGEST_FR_KEPT` et toutes les empreintes `fr` sont inchangés (aucune cellule `fr` touchée).
# Re-épinglé au grain P24-137 (#2471, 2026-12-23) : 70 cellules hors `fr` — la légende des
# 8 articles et les titres, chapôs et corps de l'article 8, dans les 7 langues.
# Re-épinglé au grain P24-101 (#135) : 77 cellules hors `fr` — les liens des huit cartes de
# téléchargement, un titre et deux descriptions, dans les 7 langues.
# Re-épinglé au grain P24-184 (#2471, #135, 2026-12-27) : 42 cellules hors `fr` — les corps
# des articles 5, 7 et 8 (21 cellules, qui remplacent leur traduction d'avant) et le titre,
# le chapô et le corps de l'article 9 (21 cellules nouvelles). Mesuré avant ré-épinglage :
# UN SEUL défaut, ce digest ; `DIGEST_FR_KEPT` et toutes les empreintes `fr` sont inchangés
# (les 3 `fr` touchés — corps des articles 5, 7 et 8 — étaient déjà nommés dans `WRITTEN` et
# ré-épinglés à leur place ; aucune autre valeur `fr` ne bouge).
# Re-épinglé au grain P24-185 (#2471, #135, 2026-12-27) : 14 cellules hors `fr` — les corps des
# articles 8 et 9 dans les 7 langues. Deux corrections sur ces cellules : (1) leurs 35 liens de
# page menaient aux pages françaises (`fallacies_fr.html`, `/Règles`, `/Téléchargements` sans
# segment de langue) — ils prennent le segment de la cellule ; (2) seconde lecture indépendante
# des 14 cellules (revue structurante de #2761) : 7 lectures acceptées, 1 acceptée en partie,
# 1 refusée, 5 sans défaut. Mesuré avant ré-épinglage : UN SEUL défaut, ce digest ;
# `DIGEST_FR_KEPT` et toutes les empreintes `fr` sont inchangés (aucune cellule `fr` touchée).
# Re-épinglé au grain P24-188 (#2471, #135, 2026-12-28) : 16 cellules hors `fr` — les corps
# des articles 9 et 5 dans les 7 langues, et le corps des articles 7 et 8 en arabe. Corrections :
# (1) l'article 9 annonce les cinq jeux sous des noms qui n'étaient pas ceux de leurs cartes
# (28 cas sur 35 paires langue×jeu : le nom cité n'était pas le titre de la carte
# `Rules_01/07/09/11/13` dans la langue de la cellule) — ils prennent ce titre, et deux accords
# de genre suivent le nom (ru, pt) ; (2) le nom de la page, en russe, est celui du menu
# (« Загрузки ») et non celui d'une autre page ; (3) l'article 9, en espagnol, ne mêle plus
# tutoiement et vouvoiement — le vouvoiement de la dernière phrase tombe, la page des règles
# tutoie déjà ; (4) l'article 5 cite le jeu `Rules_11` sous un nom qui n'était pas le sien
# (7 cas) ; (5) les guillemets arabes des articles 7, 8 et 9 (21 paires) prennent l'espace
# insécable, comme ceux des deux autres langues de ces articles. Mesuré avant ré-épinglage :
# UN SEUL défaut, ce digest ; `DIGEST_FR_KEPT` et toutes les empreintes `fr` sont inchangés
# (aucune cellule `fr` touchée : le `fr` des articles 5 et 9 portait déjà les noms de leurs
# cartes).
# Re-épinglé au grain A01-14 (#2471, 2026-12-28) : 7 cellules hors `fr` — la légende de l'article 6
# dans les 7 langues, qui suit la nouvelle image choisie par l'owner (deux fables, un même loup).
# Mesuré avant ré-épinglage : TROIS défauts, ce digest et les deux empreintes `fr` de l'article 6
# (`Content`, `Image`), déjà nommées dans `WRITTEN` et ré-épinglées à leur place ;
# `DIGEST_FR_KEPT` est inchangé (aucune autre valeur `fr` ne bouge).
# Re-épinglé au grain P24-194 (#2471, #135, 2026-12-28, portugais ajouté le 29/12) : 10
# cellules hors `fr` — les corps des articles 7, 8 et 9, en espagnol et en arabe (42 paires de
# guillemets), puis en portugais, et le chapô d'une actualité hors série, en portugais. Les 42
# espaces insécables (U+00A0) disparaissent : #2761 les avait posées en espagnol, #2766 en
# arabe « comme en es et pt », alors que la forme du projet est «mot», sans espace intérieure —
# celle de l'outil de référence `tools/2227-guillemets-en-pt-es.py` et celle des six autres
# articles. En portugais la forme est “mot” : 22 paires « » (21 avec l'insécable) deviennent
# “ ” sans espace intérieure, comme `fix_pt` le fait dans l'outil de référence.
# Mesuré avant ré-épinglage : UN SEUL défaut, ce digest ; `DIGEST_FR_KEPT` et toutes les
# empreintes `fr` sont inchangés (aucune cellule `fr` touchée : les 10 cellules sont en `es`,
# en `ar` et en `pt`).
# Recalcule au 29/12 apres la fusion de `master` : les deux grains ci-dessus epinglent le
# meme digest sur deux registres differents (A01-14 : la legende de l'article 6 ; P24-194 :
# les guillemets des articles 7, 8 et 9 en es, ar et pt). La valeur ci-dessous est mesuree sur
# le registre fusionne -- elle ne peut pas etre celle de l'un des deux grains pris seul.
# Re-épinglé au grain P24-192 (#2471, 2026-12-31) : 1 cellule hors `fr` — le corps en chinois
# de l'article 6 (`8EC968E1…|Content`), qui citait le titre de l'article 8 entre “ ” au lieu des
# 《 》 réservés aux titres d'ouvrage (demande d'ai-01 du 29/12). Mesuré avant ré-épinglage :
# UN SEUL défaut, ce digest ; `DIGEST_FR_KEPT` et toutes les empreintes `fr` sont inchangés
# (aucune cellule `fr` touchée).
DIGEST_OTHER = "f6b3225243f2bfa6c66f05d6e0905b6ffc674077cd9331274534c5d711c7000f"
# Re-épinglés au grain P24-120 (#2471, 2026-12-15), l'article 8 : 6 rangées nouvelles.
# `DIGEST_OTHER` a bougé — les 21 traductions y entrent par décision. `DIGEST_FR_KEPT` est
# RECALCULÉ APRÈS l'entrée des 6 clés dans `WRITTEN`, et il est INCHANGÉ (mesuré : la même
# valeur qu'avant le grain) : aucun `fr` d'avant n'a bougé, et les 6 rangées nouvelles n'y
# vivent pas.
# P24-137 (2026-12-23) : RECALCULÉ APRÈS l'entrée de 8 clés de plus dans `WRITTEN`. Il bouge
# parce que ces 8 cellules en sortent, et pour cette seule raison : recalculé sur le registre
# d'avant avec les mêmes clés exclues, il redonne la même valeur (mesuré).
# P24-101 : recalculé après l'entrée de 9 clés dans `WRITTEN` (8 liens, 1 titre) ; aucune autre
# valeur `fr` ne bouge (même contrôle).
# P24-184 (2026-12-27) : inchangé — les 3 `fr` touchés étaient déjà dans `WRITTEN`, les 6 clés
# de l'article 9 y sont entrées avant le recalcul, et aucune autre valeur `fr` ne bouge.
DIGEST_FR_KEPT = "168f4226a53dd7a9818e4ff06352807b80bee2abd26a994acc97799f2f40f09b"

# PAIRES : deux clés dont la valeur `fr` doit rester IDENTIQUE (P24-107, 2026-12-08).
# La page d'accueil du site est portée par deux entités — `22735AB5…` et `39622E28…` — qui
# portent le même champ `Text` dans chaque langue. Les empreintes de WRITTEN disent quelles
# valeurs sont attendues ; elles ne disent PAS que les deux doivent être égales : deux
# empreintes peuvent rester justes l'une et l'autre tout en s'écartant, si l'une est
# ré-épinglée sans l'autre. C'est exactement le défaut observé — `fr` était resté à 642 caractères
# d'un côté et 500 de l'autre (506 octets), et rien ne le voyait puisque la cellule n'était épinglée nulle
# part. La paire est donc un contrôle à part, avec son propre mutant (M11).
PAIRS = (
    ("22735AB5-C812-4F51-8EC6-D6D361F26562|Text", "39622E28-FD7B-4262-8FC8-0AD395C5B203|Text"),
)

STRAIGHT_APOS = "'"
TYPO_APOS = "’"
SPACE = " "
NBSP = " "
FR_PUNCT = "?!:;"
LAQUO, RAQUO = "«", "»"

# Contre-revue du 07/12 (P24-102) : le navigateur rend ces entités comme les guillemets.
# Les reconnaître ici ne change RIEN au texte brut ni au masque de balise (calculé sur le
# brut) : seule la lecture de la règle 7 voit le rendu.
ENTITY_QUOTES = (
    ("&laquo;", LAQUO),
    ("&#171;", LAQUO),
    ("&raquo;", RAQUO),
    ("&#187;", RAQUO),
)

VOID_TAGS = {"br", "img", "hr", "meta", "link", "input"}


def tag_mask(text):
    """True pour chaque caractère qui appartient à une balise HTML (attributs compris)."""
    mask = [False] * len(text)
    in_tag = False
    quote = ""
    for i, ch in enumerate(text):
        if not in_tag:
            if ch == "<":
                in_tag = True
                quote = ""
                mask[i] = True
        else:
            mask[i] = True
            if quote:
                if ch == quote:
                    quote = ""
            elif ch in "\"'":
                quote = ch
            elif ch == ">":
                in_tag = False
    return mask


def typography_view(text):
    """(caractères rendus, positions brutes) : chaque entité de guillemet devient le caractère
    qu'elle rend, à la position de son premier caractère brut. Tout le reste est inchangé."""
    chars = []
    positions = []
    i = 0
    n = len(text)
    while i < n:
        for form, rendered in ENTITY_QUOTES:
            if text.startswith(form, i):
                chars.append(rendered)
                positions.append(i)
                i += len(form)
                break
        else:
            chars.append(text[i])
            positions.append(i)
            i += 1
    return chars, positions


def typography_problems(key, value):
    """Règle 7 : typographie française, HORS BALISE, guillemets lus sur le RENDU (littéraux et
    formes en entité). Liste vide = la valeur la respecte."""
    problems = []
    raw_mask = tag_mask(value)
    chars, positions = typography_view(value)
    mask = [raw_mask[p] for p in positions]
    for i, ch in enumerate(chars):
        if mask[i]:
            continue
        if ch == STRAIGHT_APOS:
            problems.append("%s : apostrophe droite U+0027 dans le texte (position %d)" % (key, positions[i]))
        elif ch == SPACE and i + 1 < len(chars) and chars[i + 1] in FR_PUNCT and not mask[i + 1]:
            problems.append("%s : espace simple avant %r (position %d)" % (key, chars[i + 1], positions[i]))
        elif ch == LAQUO and i + 1 < len(chars) and chars[i + 1] == SPACE:
            problems.append("%s : espace simple après « (position %d)" % (key, positions[i + 1]))
        elif ch == RAQUO and i > 0 and chars[i - 1] == SPACE and not mask[i - 1]:
            problems.append("%s : espace simple avant » (position %d)" % (key, positions[i - 1]))
    return problems



def sha16(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def digest_other(rows, hdr):
    """Digest des 7 colonnes autres que `fr`, sur tous les enregistrements, dans l'ordre."""
    h = hashlib.sha256()
    others = [i for i, name in enumerate(hdr) if name != FR]
    for row in rows:
        for i in others:
            h.update(("%s\x00%s\x00" % (hdr[i], row[i])).encode("utf-8"))
    return h.hexdigest()


def digest_fr_kept(rows, hdr, written):
    """Digest des valeurs `fr` des enregistrements que le grain n'a pas écrits."""
    h = hashlib.sha256()
    i_fr = hdr.index(FR)
    for row in rows:
        if row[hdr.index("key")] not in written:
            h.update(row[i_fr].encode("utf-8"))
    return h.hexdigest()


def read_registry(path):
    raw = pathlib.Path(path).read_bytes()
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8"), newline="")))
    return raw, rows


def write_registry(rows):
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue().encode("utf-8")


class Balance(HTMLParser):
    """Repère un balisage non équilibré : ouvert non fermé, fermé trop tôt."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.errors.append("</%s> sans ouverture" % tag)
        elif self.stack[-1] != tag:
            self.errors.append("</%s> alors que <%s> est ouvert" % (tag, self.stack[-1]))
            self.stack.pop()
        else:
            self.stack.pop()


def shape_problems(key, value):
    problems = []
    if "**" in value:
        problems.append("%s : marquage markdown ** resté dans le HTML" % key)
    if "§4" in value:
        problems.append("%s : renvoi interne §4 resté dans le texte servi" % key)
    parser = Balance()
    parser.feed(value)
    parser.close()
    for err in parser.errors:
        problems.append("%s : %s" % (key, err))
    for tag in parser.stack:
        problems.append("%s : <%s> jamais fermée" % (key, tag))
    return problems


def check(path, overrides=None, use_sha=True, use_shape=True, use_typo=True, use_pairs=True):
    """Les défauts du registre — liste vide = il tient."""
    overrides = overrides or {}
    problems = []
    raw = pathlib.Path(path).read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        problems.append("BOM : le registre ne doit pas en porter")
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8"), newline="")))
    if not rows:
        return ["registre vide"]
    hdr = rows[0]
    if hdr != HEADER:
        problems.append("en-tête inattendu : %r" % (hdr,))
        return problems
    body = rows[1:]
    if len(body) != RECORDS:
        problems.append("%d enregistrements (attendu %d)" % (len(body), RECORDS))
    i_fr = hdr.index(FR)
    i_key = hdr.index("key")
    by_key = {}
    for row in body:
        if row[i_key] in by_key:
            problems.append("clé dupliquée : %s" % row[i_key])
        by_key[row[i_key]] = row
    written = set(WRITTEN) | set(DERIVED)

    for key, expected in sorted(WRITTEN.items()):
        row = by_key.get(key)
        if row is None:
            problems.append("cellule écrite absente : %s" % key)
            continue
        value = row[i_fr]
        if use_sha:
            want = overrides.get(key, expected)
            got = sha16(value)
            if got != want:
                problems.append("%s : empreinte %s (attendue %s)" % (key, got, want))
        if use_shape:
            problems.extend(shape_problems(key, value))
        if use_typo:
            problems.extend(typography_problems(key, value))

    for key, expected in sorted(DERIVED.items()):
        row = by_key.get(key)
        if row is None:
            problems.append("cellule dérivée absente : %s" % key)
            continue
        value = row[i_fr]
        if use_sha:
            want = overrides.get(key, expected)
            got = sha16(value)
            if got != want:
                problems.append("%s (dérivée) : empreinte %s (attendue %s)" % (key, got, want))
        if use_shape:
            problems.extend(shape_problems(key, value))
        if use_typo:
            problems.extend(typography_problems(key, value))

    for key, expected in sorted(KEPT.items()):
        row = by_key.get(key)
        if row is None:
            problems.append("cellule réservée absente : %s" % key)
            continue
        if use_sha:
            want = overrides.get(key, expected)
            got = sha16(row[i_fr])
            if got != want:
                problems.append("%s (réservé) : empreinte %s (attendue %s)" % (key, got, want))

    # Règle d'appariement (P24-107) : deux entités portent la même page, leur `fr` doit rester
    # identique. Indépendante de `use_sha` : même avec toutes les empreintes surchargées, deux
    # valeurs qui divergent restent un défaut.
    if use_pairs:
        for left, right in PAIRS:
            if left not in by_key or right not in by_key:
                problems.append("paire incomplète : %s / %s" % (left, right))
                continue
            if by_key[left][i_fr] != by_key[right][i_fr]:
                problems.append("%s et %s divergent (deux entités de la même page, valeurs différentes)"
                                % (left, right))

    if use_sha:
        want = overrides.get("digest_other", DIGEST_OTHER)
        got = digest_other(body, hdr)
        if got != want:
            problems.append("colonnes hors fr : digest %s (attendu %s)" % (got[:16], want[:16]))
        want = overrides.get("digest_fr_kept", DIGEST_FR_KEPT)
        got = digest_fr_kept(body, hdr, written)
        if got != want:
            problems.append("fr non écrits : digest %s (attendu %s)" % (got[:16], want[:16]))

    # Règle 7 étendue au RESTE de la colonne `fr` (grain P24-104, 2026-12-08) : la typographie
    # française tient sur TOUTE la colonne, pas seulement sur les cellules écrites. Seules les
    # 4 cellules réservées à l'owner (KEPT) en sont exemptées — l'owner n'a pas donné de texte à
    # y retoucher, elles gardent leurs 6 apostrophes droites mesurées. Toute apostrophe droite,
    # espace simple devant `?!:;` ou dans `« »` ailleurs rougit ici.
    if use_typo:
        for row in body:
            key = row[i_key]
            if key in KEPT:
                continue
            value = row[i_fr]
            if value:
                problems.extend(typography_problems(key, value))

    return problems


# ------------------------------------------------------------------ auto-test

def mutant_rows(rows, hdr, key, column, value):
    out = [list(r) for r in rows]
    i_key = hdr.index("key")
    i_col = hdr.index(column)
    for row in out[1:]:
        if row[i_key] == key:
            row[i_col] = value
            return out
    raise SystemExit("clé introuvable pour le mutant : %s" % key)


def selftest():
    """Chaque mutant doit rougir, et redevenir vert quand sa règle est neutralisée."""
    raw, rows = read_registry(REGISTRY)
    hdr = rows[0]
    i_fr = hdr.index(FR)
    by_key = {r[hdr.index("key")]: r for r in rows[1:]}
    failures = []

    # Pré-condition : la reconstruction du registre est fidèle octet pour octet.
    # Sans cela, un mutant serait construit sur un fichier que le contrat ne lit pas.
    if write_registry(rows) != raw:
        failures.append("pré-condition : la réécriture du registre n'est pas fidèle (octets)")
        return failures

    written_key = "2538A3F0-9785-458E-9F8A-EDF4001B1BBE|Text"
    kept_key = "830C93A5-68F0-423B-B385-20E72251A3CC|Description"
    other_key = "3D017BC3-9694-4E2B-B86D-6020B293B24D|Text"
    untouched_key = next(k for k in by_key
                         if k not in WRITTEN and k not in DERIVED and k not in KEPT and by_key[k][i_fr])

    cases = []

    # M1 — une cellule écrite modifiée d'un caractère (règle 1).
    m1 = mutant_rows(rows, hdr, written_key, FR, by_key[written_key][i_fr] + " ")
    cases.append(("cellule écrite modifiée", m1, {}, True, True))

    # M1b — la cellule dérivée (deux jeux) modifiée d'un caractère (règle 2).
    derived_key = next(iter(DERIVED))
    m1b = mutant_rows(rows, hdr, derived_key, FR, by_key[derived_key][i_fr] + " ")
    cases.append(("cellule dérivée modifiée", m1b, {}, True, True))

    # M1c — une description du jeu complet écrite par P24-103, modifiée d'un caractère
    # (règle 1) : les deux clés ajoutées sont réellement tenues, pas seulement présentes.
    full_key = "494AB453-EC8B-4372-A6F7-A4A13A142153|Description"
    m1c = mutant_rows(rows, hdr, full_key, FR, by_key[full_key][i_fr] + " ")
    cases.append(("description du jeu complet modifiée", m1c, {}, True, True))

    # M1d (P24-120) — une cellule `fr` de l'article 8, rangées nouvelles de ce grain, modifiée
    # d'un caractère (règle 1) : les 6 clés ajoutées sont tenues, pas seulement présentes.
    art8_key = "B9492027-7B72-44CE-82C0-937C491B44EC|Content"
    m1d = mutant_rows(rows, hdr, art8_key, FR, by_key[art8_key][i_fr] + " ")
    cases.append(("cellule de l'article 8 modifiée", m1d, {}, True, True))

    # M3b (P24-120) — une traduction de l'article 8 modifiée (règle 4) : les 21 cellules non
    # `fr` de ces rangées tiennent par le digest, pas par leur seule présence au registre.
    m3b = mutant_rows(rows, hdr, art8_key, "zh", by_key[art8_key][hdr.index("zh")] + " ")
    cases.append(("traduction de l'article 8 modifiée", m3b, {}, True, True))

    # M2 — une cellule réservée modifiée (règle 2).
    m2 = mutant_rows(rows, hdr, kept_key, FR, by_key[kept_key][i_fr] + " ")
    cases.append(("cellule réservée modifiée", m2, {}, True, True))

    # M3 — une colonne autre que `fr` modifiée (règle 3).
    m3 = mutant_rows(rows, hdr, other_key, "en", by_key[other_key][hdr.index("en")] + " ")
    cases.append(("colonne hors fr modifiée", m3, {}, True, True))

    # M4 — une valeur `fr` non écrite modifiée (règle 4).
    m4 = mutant_rows(rows, hdr, untouched_key, FR, by_key[untouched_key][i_fr] + " ")
    cases.append(("fr non écrit modifié", m4, {}, True, True))

    # M5 — `**` laissé dans une valeur écrite (règle 5, la forme).
    value = by_key[written_key][i_fr]
    m5 = mutant_rows(rows, hdr, written_key, FR, value.replace("<strong>", "**", 1))
    cases.append(("marquage markdown restant", m5,
                  {written_key: sha16(value.replace("<strong>", "**", 1))}, True, True))

    # M6 — balisage HTML cassé dans une valeur écrite (règle 5, la forme).
    broken = value.replace("</p>", "", 1)
    m6 = mutant_rows(rows, hdr, written_key, FR, broken)
    cases.append(("balisage HTML cassé", m6, {written_key: sha16(broken)}, True, True))

    with tempfile.TemporaryDirectory() as td:
        path = pathlib.Path(td) / "mutant.csv"
        for label, mutated, overrides, use_sha, use_shape in cases:
            path.write_bytes(write_registry(mutated))
            found = check(path, overrides=overrides, use_sha=use_sha, use_shape=use_shape)
            if not found:
                failures.append("%s : le mutant passe (aucun défaut vu)" % label)
            # La règle visée neutralisée : le mutant doit redevenir VERT. C'est elle qui
            # le voyait, pas une autre règle qui passerait par hasard.
            if use_shape and label in ("marquage markdown restant", "balisage HTML cassé"):
                # l'empreinte est neutralisée par la surcharge : la FORME est seule à voir
                only_shape = check(path, overrides=overrides, use_sha=False, use_shape=True)
                if not only_shape:
                    failures.append("%s : la forme seule ne voit pas le mutant" % label)
                # la forme neutralisée, l'empreinte surchargée : plus rien ne doit rougir
                without_shape = check(path, overrides=overrides, use_sha=True, use_shape=False)
                if without_shape:
                    failures.append("%s : le mutant rouge sans la forme (%s)"
                                    % (label, without_shape[0]))
            elif use_sha:
                quiet = check(path, overrides=overrides, use_sha=False, use_shape=False)
                if quiet:
                    failures.append("%s : le mutant rouge sans aucune règle (%s)" % (label, quiet[0]))

    # M7/M8 — la TYPOGRAPHIE (règle 7) : une apostrophe droite remise, une espace simple remise
    # avant `:`. Ces mutants portent une surcharge d'empreinte : seule la règle 7 peut les voir.
    # M9 — le RENDU (contre-revue du 07/12) : une espace simple remise derrière un `&laquo;` en
    # entité, dans la cellule qui en porte une paire — invisible à la lecture brute d'avant.
    typo_cases = []
    at = value.index(TYPO_APOS)
    typo_cases.append(("apostrophe droite remise", written_key, value[:at] + STRAIGHT_APOS + value[at + 1:]))
    at = value.index(NBSP + ":")
    typo_cases.append(("espace simple remise avant ':'", written_key, value[:at] + SPACE + value[at + 1:]))
    quote_key = "8A8636A4-069A-4692-A139-4773B161931B|Text"
    quote_value = by_key[quote_key][i_fr]
    typo_cases.append(("espace simple remise derrière &laquo; en entité", quote_key,
                       quote_value.replace("&laquo; ", "&laquo; ", 1)))
    for label, key, mutated_value in typo_cases:
        if mutated_value == by_key[key][i_fr]:
            failures.append("%s : le mutant est identique à la valeur committée (ancre absente)" % label)
            continue
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "typo-mutant.csv"
            path.write_bytes(write_registry(mutant_rows(rows, hdr, key, FR, mutated_value)))
            overrides = {key: sha16(mutated_value)}
            seen_typo = check(path, overrides=overrides, use_sha=True, use_shape=False, use_typo=True)
            if not seen_typo:
                failures.append("%s : la typographie seule ne voit pas le mutant" % label)
            without_typo = check(path, overrides=overrides, use_sha=True, use_shape=True, use_typo=False)
            if without_typo:
                failures.append("%s : le mutant rouge sans la typographie (%s)" % (label, without_typo[0]))

    # M10 (P24-104) — la règle 7 ÉTENDUE au reste de la colonne : une apostrophe droite remise
    # dans une cellule NON écrite et NON réservée. Le sha et le digest `fr_kept` sont surchargés
    # pour absorber la mutation : seule la règle 7 étendue peut voir ce défaut. Sans elle, une
    # apostrophe droite n'importe où hors des cellules écrites passerait inaperçue.
    rest_key = next(k for k in by_key
                    if k not in WRITTEN and k not in DERIVED and k not in KEPT
                    and TYPO_APOS in by_key[k][i_fr])
    rest_value = by_key[rest_key][i_fr]
    at = rest_value.index(TYPO_APOS)
    rest_mutated = rest_value[:at] + STRAIGHT_APOS + rest_value[at + 1:]
    with tempfile.TemporaryDirectory() as td:
        path = pathlib.Path(td) / "rest-typo-mutant.csv"
        mrows = mutant_rows(rows, hdr, rest_key, FR, rest_mutated)
        path.write_bytes(write_registry(mrows))
        # Surcharge du digest fr_kept : la mutation est absorbée, seule la règle 7 peut parler.
        overrides = {"digest_fr_kept": digest_fr_kept(mrows[1:], hdr, set(WRITTEN) | set(DERIVED))}
        seen = check(path, overrides=overrides, use_sha=True, use_shape=False, use_typo=True)
        if not any(rest_key in p and "apostrophe droite" in p for p in seen):
            failures.append("apostrophe droite dans une cellule non écrite : la règle 7 étendue ne la voit pas")
        quiet = check(path, overrides=overrides, use_sha=True, use_shape=True, use_typo=False)
        if quiet:
            failures.append("apostrophe droite non écrite : rouge sans la typographie (%s)" % quiet[0])

    # M11 (P24-107) — l'APPARIEMENT : la valeur `fr` de `39622E28…|Text` s'écarte d'un caractère
    # de celle de `22735AB5…|Text`, alors que les deux servent la même page. Son empreinte est
    # surchargée : le sha ne peut pas le voir. Le digest `fr_kept` non plus, la clé étant
    # désormais épinglée. Seule la paire rougit — et neutralisée (`use_pairs=False`), tout
    # redevient vert : c'est bien elle qui tenait la ligne.
    left_key, right_key = PAIRS[0]
    right_value = by_key[right_key][i_fr]
    assert right_value == by_key[left_key][i_fr], "pré-condition : la paire committée doit être égale"
    pair_mutated = right_value + " "
    with tempfile.TemporaryDirectory() as td:
        path = pathlib.Path(td) / "pair-mutant.csv"
        path.write_bytes(write_registry(mutant_rows(rows, hdr, right_key, FR, pair_mutated)))
        overrides = {right_key: sha16(pair_mutated)}
        seen_pair = check(path, overrides=overrides, use_sha=True, use_shape=True, use_typo=True)
        if not any(right_key in p and left_key in p for p in seen_pair):
            failures.append("paire divergente : l'appariement ne la voit pas (%r)" % (seen_pair,))
        quiet = check(path, overrides=overrides, use_sha=True, use_shape=True, use_typo=True,
                      use_pairs=False)
        if quiet:
            failures.append("paire divergente : rouge sans l'appariement (%s)" % quiet[0])

    # Le témoin : le registre tel quel tient.
    found = check(REGISTRY)
    if found:
        failures.append("témoin : le registre committé ne tient pas (%s)" % found[0])
    return failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default=str(REGISTRY))
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        failures = selftest()
        for line in failures:
            print("FAIL", line)
        print("auto-test :", "VERT" if not failures else "ROUGE (%d)" % len(failures))
        return 1 if failures else 0
    found = check(args.registry)
    for line in found:
        print("FAIL", line)
    if found:
        print("contrat : ROUGE (%d défauts)" % len(found))
        return 1
    print("contrat : VERT (%d cellules écrites, %d dérivée(s), %d réservées, %d enregistrements)"
          % (len(WRITTEN), len(DERIVED), len(KEPT), RECORDS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
