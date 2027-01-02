#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P24-215 — le plan d'application des verdicts de la famille « Tricherie » (#2438).

Les six tranches de la famille « Tricherie » (P24-183) ont juge ses 210 liens
sortants, un par un. Ce dossier est un document : il ne touche pas le corpus.
L'outil ci-dessous lit ces six documents, les confronte a la couche `crossLink_*`
du CSV des Sophismes, et produit le **plan d'application** : une operation par
lien juge, avec la cellule du CSV avant et apres.

CE QUE L'OUTIL NE FAIT PAS
  Il n'ecrit jamais le CSV. Il verifie et il decrit ; l'ecriture est un autre
  grain, apres la fusion de #2852 (une seule PR a la fois sur ce CSV) et apres
  la regeneration des cartes mentales (#2546 a touche 66 fichiers pour 18 liens).

LES SEPT CONTROLES (tous doivent passer, sinon sortie 2)
  C1 — chaque tranche a autant de lignes au §5 que son titre en annonce, et les
       parts du §6.1 (compte ET liste des n°) concordent avec la table du §5 ;
  C2 — chaque lien juge existe dans le CSV, tel que le document le dit
       (source, verbe, cible) ;
  C3 — l'union des six tranches est exactement l'ensemble des liens sortants de
       la famille dans le CSV : aucun lien juge deux fois, aucun lien non juge ;
  C4 — chaque lien « changer le verbe » porte un nouveau verbe unique, deduit de
       la mention du §6.1 (→ `verbe`), confirme par la raison du §5, et different
       du verbe d'origine ;
  C5 — le nom porte par le document est le nom du noeud dans le CSV
       (colonne `text_fr`) ;
  C6 — la cellule visee ne contient pas deja la cible (un changement de verbe ne
       peut pas creer un doublon).
  C7 — le lien inverse du septieme verdict « inverser le sens » n'existe pas
       deja dans le CSV (inverser ne peut pas creer un doublon) et son noeud
       existe.

LE SEPTIEME VERDICT
  « Inverser le sens » (arbitrage du 06/12, §1.3) n'est pas un retrait : le lien
  s'ecrit dans l'autre sens. L'operation porte alors deux cellules — celle de la
  source, qui perd la cible, et celle de l'autre bout, qui la recoit — et la
  seconde est parfois hors de la famille : l'outil lit donc TOUS les noeuds du
  CSV, pas seulement ceux de la famille.

USAGE
  python tools/2438-p24-215-plan-liens.py
      # controle seul : rapport sur stdout, aucune ecriture. Sortie 0 si les sept
      # controles passent, 2 sinon.

  python tools/2438-p24-215-plan-liens.py --emit docs/taxonomy/2438-p24-215-plan-tricherie.json
      # ecrit en plus le plan (JSON). Refuse si un controle echoue.

  python tools/2438-p24-215-plan-liens.py --docs <dossier> --csv <chemin>
      # lecture ailleurs (par exemple les documents d'une branche pas encore
      # fusionnee). Les chemins par defaut sont ceux du depot.

DEPENDANCES : Python 3, bibliotheque standard seule (csv, json, hashlib, re, os, sys).
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys

# ─────────────────────────────────────────────────────────────────────────────
# Les six tranches de la famille « Tricherie »
# ─────────────────────────────────────────────────────────────────────────────

TRANCHES = [
    ("6.1", "2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md"),
    ("6.2", "2438-pilote-liens-transverses-tricherie-6-2-2027-01-01.md"),
    ("6.3.1.1", "2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01.md"),
    ("6.3.1.2", "2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01.md"),
    ("6.3.2", "2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01.md"),
    ("6.3.3", "2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01.md"),
]

FAMILLE = "Tricherie"
RACINE = "6"

CSV_DEFAUT = os.path.join("Cards", "Fallacies", "Argumentum Fallacies - Taxonomy.csv")
DOCS_DEFAUT = "docs/taxonomy"

# Les huit verbes de la couche transverse, et leur colonne.
VERBES = {
    "PredatesOn": "crossLink_PredatesOn",
    "Denounces": "crossLink_Denounces",
    "Leverages": "crossLink_Leverages",
    "Allows": "crossLink_Allows",
    "Opposes": "crossLink_Opposes",
    "Inverts": "crossLink_Inverts",
    "Mirrors": "crossLink_Mirrors",
    "IsRelatedTo": "crossLink_IsRelatedTo",
}

# Les libelles francais que les documents emploient pour nommer un verbe.
LIBELLES = {
    "est apparenté à": "IsRelatedTo",
    "exploite": "Leverages",
    "permet": "Allows",
    "s'oppose à": "Opposes",
    "inverse": "Inverts",
    "précède": "PredatesOn",
    "dénonce": "Denounces",
    "reflète": "Mirrors",
}

VERDICTS = ("garder", "retirer", "changer", "inverser le sens")

def normaliser_verdict(texte):
    """'**changer le verbe**' -> 'changer'."""
    valeur = normaliser(texte).replace("*", "").strip().lower()
    if valeur.startswith("changer"):
        return "changer"
    return valeur


class Anomalie(Exception):
    """Une faute de lecture : l'outil s'arrete et la nomme."""


# ─────────────────────────────────────────────────────────────────────────────
# Utilitaires de texte
# ─────────────────────────────────────────────────────────────────────────────

def normaliser(texte):
    """Apostrophes typographiques et espaces insecables -> equivalents ASCII."""
    return (texte.replace("’", "'").replace(" ", " ")
            .replace(" ", " "))

def nom_et_chemin(cellule):
    """'Dogmatisme (6.3.3.1)' -> ('Dogmatisme', '6.3.3.1')."""
    m = re.match(r"^(?P<nom>.*?)\s*\((?P<chemin>\d+(?:\.\d+)*)\)\s*$", cellule.strip())
    if not m:
        raise Anomalie("cellule illisible (nom et chemin attendus) : %r" % cellule)
    return m.group("nom").strip(), m.group("chemin")

def verifier_chemin(chemin):
    if not re.match(r"^\d+(?:\.\d+)*$", chemin):
        raise Anomalie("chemin de noeud illisible : %r" % chemin)
    return chemin

def comparer_chemins(a, b):
    """Compare deux chemins de noeud par segment numerique."""
    return [int(x) for x in a.split(".")] < [int(x) for x in b.split(".")]

# ─────────────────────────────────────────────────────────────────────────────
# Le CSV des Sophismes
# ─────────────────────────────────────────────────────────────────────────────

def lire_csv(chemin):
    """-> (entetes, lignes, octets). Lecture seule, BOM decode, lignes logiques."""
    with open(chemin, "rb") as f:
        octets = f.read()
    texte = octets.decode("utf-8-sig")
    lignes = list(csv.reader(io.StringIO(texte, newline="")))
    if not lignes:
        raise Anomalie("CSV vide : %s" % chemin)
    entetes = lignes[0]
    return entetes, lignes[1:], octets

def sha256(octets):
    return hashlib.sha256(octets).hexdigest()

def nom_du_noeud(entetes, ligne):
    """Le nom du noeud tel que le CSV le porte (colonne `text_fr`)."""
    for colonne in ("text_fr", "nom", "name"):
        if colonne in entetes:
            valeur = ligne[entetes.index(colonne)]
            return valeur.strip()
    return ""

def noms_par_chemin(entetes, lignes):
    """{chemin: nom} pour tous les noeuds du CSV."""
    i_path = entetes.index("path")
    noms = {}
    for ligne in lignes:
        if len(ligne) > i_path and ligne[i_path].strip():
            noms[ligne[i_path].strip()] = nom_du_noeud(entetes, ligne)
    return noms

def liens_de_tous_les_noeuds(entetes, lignes):
    """{chemin: {colonne: [cibles]}} pour tous les noeuds du CSV.

    Une cible est un chemin de noeud. La couche est `crossLink_*` ; chaque cellule
    porte des cibles separees par `;`. Ce dict porte TOUS les noeuds : le
    septieme verdict ecrit dans la cellule de l'autre bout du lien, qui est
    parfois hors famille.
    """
    colonnes = [(c, entetes.index(c)) for c in entetes if c.startswith("crossLink_")]
    if not colonnes:
        raise Anomalie("aucune colonne `crossLink_*` dans le CSV")
    i_path = entetes.index("path")
    liens = {}
    for ligne in lignes:
        if len(ligne) <= i_path or not ligne[i_path].strip():
            continue
        chemin = ligne[i_path].strip()
        par_verbe = {}
        for colonne, index in colonnes:
            if index >= len(ligne):
                continue
            valeur = ligne[index].strip()
            if not valeur:
                continue
            cibles = [c.strip() for c in valeur.split(";") if c.strip()]
            if cibles:
                par_verbe[colonne] = cibles
        if par_verbe:
            liens[chemin] = par_verbe
    return liens


def liens_de_la_famille(entetes, lignes):
    """{chemin source: {verbe: [cibles]}} pour les noeuds de la famille.

    La famille est choisie par la racine du chemin (6 = Tricherie) ; le noeud
    `6` lui-meme est la racine.
    """
    tous = liens_de_tous_les_noeuds(entetes, lignes)
    i_fam = entetes.index("Famille") if "Famille" in entetes else None
    i_path = entetes.index("path")
    liens = {}
    hors_racine = []
    for ligne in lignes:
        if len(ligne) <= i_path or not ligne[i_path].strip():
            continue
        chemin = ligne[i_path].strip()
        # la famille est choisie par la racine du chemin (6 = Tricherie)
        if chemin != RACINE and not chemin.startswith(RACINE + "."):
            continue
        if i_fam is not None:
            famille = ligne[i_fam].strip()
            if chemin != RACINE and famille != FAMILLE:
                hors_racine.append("%s (Famille : %r)" % (chemin, famille))
        par_verbe = tous.get(chemin)
        if par_verbe:
            liens[chemin] = par_verbe
    return liens, hors_racine

def tous_les_liens(liens):
    """L'ensemble {(source, verbe, cible)} de la famille."""
    sortie = set()
    for source, par_verbe in liens.items():
        for colonne, cibles in par_verbe.items():
            for cible in cibles:
                sortie.add((source, colonne, cible))
    return sortie

# ─────────────────────────────────────────────────────────────────────────────
# Les documents de tranche
# ─────────────────────────────────────────────────────────────────────────────

def trouver_table(texte, entete_prefixe):
    """Les lignes de la table markdown qui suit un titre."""
    lignes = texte.splitlines()
    depart = None
    for i, ligne in enumerate(lignes):
        if ligne.startswith(entete_prefixe):
            depart = i
            break
    if depart is None:
        raise Anomalie("titre introuvable : %r" % entete_prefixe)
    table = []
    for ligne in lignes[depart + 1:]:
        if not ligne.startswith("|"):
            if table:
                break
            continue
        table.append(ligne)
    return table

def cellules(ligne):
    """Les cellules d'une ligne de tableau markdown."""
    parties = ligne.strip().split("|")
    if parties and not parties[0].strip():
        parties = parties[1:]
    if parties and not parties[-1].strip():
        parties = parties[:-1]
    return [p.strip() for p in parties]

def _numbers(texte):
    return [int(x) for x in re.findall(r"\d+", texte)]

def _expandir(item):
    """'01 a 28 sauf 29' -> [1..28] sauf 29."""
    exclus = []
    if " sauf " in item:
        item, ex = item.split(" sauf ", 1)
        exclus = _numbers(ex)
    if " à " in item:
        bas, haut = item.split(" à ", 1)
        nums = list(range(int(bas.strip()), int(haut.strip()) + 1))
    else:
        nums = _numbers(item)
    return [n for n in nums if n not in exclus]

def parser_numeros(texte):
    """'01, 08, 30 a 39' -> [1, 8, 30..39]."""
    sortie = []
    for part in re.split(r",|\bet\b", texte):
        if part.strip():
            sortie.extend(_expandir(part.strip()))
    return sortie

def parser_changements(texte):
    """'06 (-> `inverse`), 17 et 26 (-> `est apparente a`)' -> {6: 'inverse', 17: ..., 26: ...}."""
    morceaux = re.split(r"\(→ `([^`]+)`\)", texte)
    resultat = {}
    sans_verbe = []
    for i in range(0, len(morceaux) - 1, 2):
        segment, verbe = morceaux[i], morceaux[i + 1]
        for n in parser_numeros(segment):
            resultat[n] = verbe
    if len(morceaux) % 2 == 1:
        for n in parser_numeros(morceaux[-1]):
            sans_verbe.append(n)
    return resultat, sans_verbe

def lire_tranche(texte, nom):
    """-> dict : n_attendu, verdicts [{n, source, chemin_source, verbe, cible,
    chemin_cible, verdict, raison}], comptes {verdict: (nombre, [nos])}."""
    m = re.search(r"^## 5\. Les (\d+) verdicts\s*$", texte, re.M)
    if not m:
        raise Anomalie("%s : titre « §5. Les N verdicts » introuvable" % nom)
    n_attendu = int(m.group(1))

    table = trouver_table(texte, "## 5. Les ")
    verdicts = []
    for ligne in table:
        if re.match(r"^\|[\s|:-]+\|$", ligne):
            continue
        c = cellules(ligne)
        if len(c) != 6:
            raise Anomalie("%s : ligne §5 a %d cellules (6 attendues) : %r"
                           % (nom, len(c), ligne[:120]))
        numero = c[0].strip()
        if not re.match(r"^\d+$", numero):
            continue  # ligne d'entete
        nom_source, chemin_source = nom_et_chemin(c[1])
        verbe = c[2].strip().strip("`")
        if verbe not in VERBES:
            raise Anomalie("%s : verbe inconnu %r (n° %s)" % (nom, verbe, numero))
        nom_cible, chemin_cible = nom_et_chemin(c[3])
        verdict = normaliser_verdict(c[4])
        if verdict not in VERDICTS:
            raise Anomalie("%s : verdict inconnu %r (n° %s)" % (nom, verdict, numero))
        verdicts.append({
            "n": int(numero),
            "source": nom_source,
            "chemin_source": verifier_chemin(chemin_source),
            "verbe": verbe,
            "cible": nom_cible,
            "chemin_cible": verifier_chemin(chemin_cible),
            "verdict": verdict,
            "raison": c[5],
        })

    # --- les comptes du §6.1 -------------------------------------------------
    table = trouver_table(texte, "### 6.1")
    comptes = {}
    changements = {}
    sans_verbe = []
    for ligne in table:
        c = cellules(ligne)
        if len(c) < 4:
            continue
        cle = normaliser_verdict(c[0])
        if cle not in VERDICTS:
            continue
        nombres = _numbers(c[1])
        if not nombres:
            continue
        comptes[cle] = {"nombre": nombres[0], "nos": []}
        if cle == "changer":
            changements, sans_verbe = parser_changements(normaliser(c[3]))
            comptes[cle]["nos"] = sorted(changements)
        else:
            comptes[cle]["nos"] = sorted(parser_numeros(normaliser(c[3])))

    return {
        "document": nom,
        "n_attendu": n_attendu,
        "verdicts": verdicts,
        "comptes": comptes,
        "changements": changements,
        "sans_verbe": sans_verbe,
    }

# ─────────────────────────────────────────────────────────────────────────────
# Les controles
# ─────────────────────────────────────────────────────────────────────────────

def controler_tranche(tranche, anomalies):
    """C1 : la table §5 et les parts du §6.1 concordent."""
    nom = tranche["document"]
    n_rows = len(tranche["verdicts"])
    if n_rows != tranche["n_attendu"]:
        anomalies.append("%s : %d lignes au §5, titre en annonce %d"
                         % (nom, n_rows, tranche["n_attendu"]))
    nums = [v["n"] for v in tranche["verdicts"]]
    if len(set(nums)) != len(nums):
        anomalies.append("%s : numero de verdict repete" % nom)
    if sorted(nums) != list(range(1, n_rows + 1)):
        anomalies.append("%s : les numeros de verdict ne sont pas 1..%d" % (nom, n_rows))
    comptes = tranche["comptes"]
    if not comptes:
        anomalies.append("%s : table §6.1 introuvable ou illisible" % nom)
        return
    total = 0
    for verdict in VERDICTS:
        reel = sum(1 for v in tranche["verdicts"] if v["verdict"] == verdict)
        if verdict not in comptes:
            # un verdict absent du §6.1 n'est tolere que si la tranche n'en porte aucun
            if reel:
                anomalies.append("%s : le §6.1 ne compte pas le verdict %r" % (nom, verdict))
            continue
        if comptes[verdict]["nombre"] != reel:
            anomalies.append("%s : §6.1 compte %d liens %r, la table §5 en porte %d"
                             % (nom, comptes[verdict]["nombre"], verdict, reel))
        if sorted(comptes[verdict]["nos"]) != sorted(v["n"] for v in tranche["verdicts"]
                                                     if v["verdict"] == verdict):
            anomalies.append("%s : la liste des n° %r du §6.1 ne vaut pas la table §5"
                             % (nom, verdict))
        total += comptes[verdict]["nombre"]
    if total != tranche["n_attendu"]:
        anomalies.append("%s : les parts du §6.1 font %d, le titre en annonce %d"
                         % (nom, total, tranche["n_attendu"]))

def controler_against_csv(tranche, liens_csv, noms, anomalies):
    """C2 et C5 : chaque lien juge existe, et porte les bons noms."""
    nom = tranche["document"]
    for v in tranche["verdicts"]:
        source = v["chemin_source"]
        colonne = VERBES[v["verbe"]]
        par_verbe = liens_csv.get(source, {})
        if colonne not in par_verbe:
            anomalies.append("%s n° %02d : la source %s n'a aucune cible en %s dans le CSV"
                             % (nom, v["n"], source, colonne))
            continue
        if v["chemin_cible"] not in par_verbe[colonne]:
            anomalies.append("%s n° %02d : %s ne porte pas %s en %s dans le CSV"
                             % (nom, v["n"], source, v["chemin_cible"], colonne))
            continue
        vrai = noms.get(source, "")
        if vrai and vrai != v["source"]:
            anomalies.append("%s n° %02d : le nom du document (%r) n'est pas celui du CSV (%r)"
                             % (nom, v["n"], v["source"], vrai))
        vrai = noms.get(v["chemin_cible"], "")
        if vrai and vrai != v["cible"]:
            anomalies.append("%s n° %02d : le nom de la cible (%r) n'est pas celui du CSV (%r)"
                             % (nom, v["n"], v["cible"], vrai))

def controler_couverture(tranches, liens_csv, anomalies):
    """C3 : l'union des tranches est exactement la couche de la famille."""
    juges = {}
    for tranche in tranches:
        for v in tranche["verdicts"]:
            cle = (v["chemin_source"], VERBES[v["verbe"]], v["chemin_cible"])
            if cle in juges:
                anomalies.append("lien juge deux fois : %s (%s n° %02d et %s n° %02d)"
                                 % (cle, juges[cle][0], juges[cle][1],
                                    tranche["document"], v["n"]))
            else:
                juges[cle] = (tranche["document"], v["n"])
    presents = tous_les_liens(liens_csv)
    for cle in sorted(presents - set(juges)):
        anomalies.append("lien du CSV non juge : %s" % (cle,))
    for cle in sorted(set(juges) - presents):
        anomalies.append("lien juge absent du CSV : %s" % (cle,))
    return juges

def controler_verbes(tranches, liens_csv, anomalies):
    """C4 : chaque changement de verbe porte un verbe unique et confirme."""
    for tranche in tranches:
        nom = tranche["document"]
        for v in tranche["verdicts"]:
            if v["verdict"] != "changer":
                continue
            nouveau = tranche["changements"].get(v["n"])
            if not nouveau:
                anomalies.append("%s n° %02d : changement de verbe sans verbe nomme"
                                 % (nom, v["n"]))
                continue
            nouveau = normaliser(nouveau).strip()
            if nouveau not in LIBELLES:
                anomalies.append("%s n° %02d : libelle de verbe inconnu %r"
                                 % (nom, v["n"], nouveau))
                continue
            if LIBELLES[nouveau] == v["verbe"]:
                anomalies.append("%s n° %02d : le nouveau verbe est l'ancien (%s)"
                                 % (nom, v["n"], v["verbe"]))
            raison = normaliser(v["raison"])
            if nouveau.lower() not in raison.lower():
                anomalies.append("%s n° %02d : la raison ne nomme pas le nouveau verbe (%r)"
                                 % (nom, v["n"], nouveau))
            # C6 : la cellule d'accueil ne porte pas deja la cible
            colonne_cible = VERBES[LIBELLES[nouveau]]
            accueil = liens_csv.get(v["chemin_source"], {}).get(colonne_cible, [])
            if v["chemin_cible"] in accueil:
                anomalies.append("%s n° %02d : %s porte deja %s en %s"
                                 % (nom, v["n"], v["chemin_source"],
                                    v["chemin_cible"], colonne_cible))
        for n in tranche["sans_verbe"]:
            anomalies.append("%s n° %02d : changement de verbe sans verbe nomme dans le §6.1"
                             % (nom, n))

def controler_inversions(tranches, noms, liens_tous, anomalies):
    """C7 : le lien inverse du septieme verdict n'existe pas deja.

    Inverser le sens ecrit le lien dans l'autre sens : si cet autre sens est
    deja porte par le CSV, l'operation creerait un doublon.
    """
    for tranche in tranches:
        nom = tranche["document"]
        for v in tranche["verdicts"]:
            if v["verdict"] != "inverser le sens":
                continue
            colonne = VERBES[v["verbe"]]
            if v["chemin_cible"] not in noms:
                anomalies.append("%s n° %02d : le noeud %s n'existe pas dans le CSV"
                                 % (nom, v["n"], v["chemin_cible"]))
                continue
            accueil = liens_tous.get(v["chemin_cible"], {}).get(colonne, [])
            if v["chemin_source"] in accueil:
                anomalies.append("%s n° %02d : le lien inverse existe deja (%s porte %s en %s)"
                                 % (nom, v["n"], v["chemin_cible"],
                                    v["chemin_source"], colonne))


# ─────────────────────────────────────────────────────────────────────────────
# Le plan
# ─────────────────────────────────────────────────────────────────────────────

def construire_plan(tranches, liens_tous):
    """Les operations, puis les cellules visees (avant -> apres).

    `liens_tous` porte TOUS les noeuds du CSV : le septieme verdict ecrit
    dans la cellule de l'autre bout du lien, qui est parfois hors famille.
    """
    operations = []
    cellules_modifiees = {}
    for tranche in tranches:
        for v in tranche["verdicts"]:
            if v["verdict"] == "garder":
                continue
            colonne = VERBES[v["verbe"]]
            nouveau_verbe = None
            if v["verdict"] == "changer":
                nouveau_verbe = LIBELLES[normaliser(tranche["changements"][v["n"]]).strip()]
            inverser = (v["verdict"] == "inverser le sens")
            operations.append({
                "tranche": tranche["tranche"],
                "document": tranche["document"],
                "n": v["n"],
                "source": v["chemin_source"],
                "source_nom": v["source"],
                "verbe": v["verbe"],
                "colonne": colonne,
                "cible": v["chemin_cible"],
                "cible_nom": v["cible"],
                "verdict": v["verdict"],
                "nouveau_verbe": nouveau_verbe,
                "sens_inverse": inverser,
                "source_apres": v["chemin_cible"] if inverser else v["chemin_source"],
                "cible_apres": v["chemin_source"] if inverser else v["chemin_cible"],
            })
            # la cellule source : on retire la cible
            cle = (v["chemin_source"], colonne)
            avant = cellules_modifiees.get(cle, None)
            if avant is None:
                avant = list(liens_tous.get(v["chemin_source"], {}).get(colonne, []))
            if v["chemin_cible"] in avant:
                avant = [c for c in avant if c != v["chemin_cible"]]
            cellules_modifiees[cle] = avant
            # la cellule d'accueil : on ajoute la cible, classee
            if nouveau_verbe:
                cle2 = (v["chemin_source"], VERBES[nouveau_verbe])
                avant2 = cellules_modifiees.get(cle2, None)
                if avant2 is None:
                    avant2 = list(liens_tous.get(v["chemin_source"], {}).get(cle2[1], []))
                if v["chemin_cible"] not in avant2:
                    avant2 = avant2 + [v["chemin_cible"]]
                avant2.sort(key=lambda c: [int(x) for x in c.split(".")])
                cellules_modifiees[cle2] = avant2
            if inverser:
                # le lien s'ecrit dans l'autre sens : la cellule de l'autre bout
                # recoit la source
                cle3 = (v["chemin_cible"], colonne)
                avant3 = cellules_modifiees.get(cle3, None)
                if avant3 is None:
                    avant3 = list(liens_tous.get(v["chemin_cible"], {}).get(colonne, []))
                if v["chemin_source"] not in avant3:
                    avant3 = avant3 + [v["chemin_source"]]
                avant3.sort(key=lambda c: [int(x) for x in c.split(".")])
                cellules_modifiees[cle3] = avant3
    cellules = []
    for (source, colonne), apres in sorted(cellules_modifiees.items()):
        avant = liens_tous.get(source, {}).get(colonne, [])
        if avant == apres:
            continue
        cellules.append({
            "source": source,
            "colonne": colonne,
            "avant": ";".join(avant),
            "apres": ";".join(apres),
        })
    return operations, cellules

# ─────────────────────────────────────────────────────────────────────────────
# Le rapport
# ─────────────────────────────────────────────────────────────────────────────

def rapporter(tranches, liens_csv, operations, cellules, sha, taille, anomalies):
    sortie = []
    sortie.append("P24-215 — plan d'application des verdicts de la famille « %s »" % FAMILLE)
    sortie.append("CSV : %s — %d octets, sha256 %s" % (CSV_DEFAUT, taille, sha))
    total = 0
    for tranche in tranches:
        verdicts = tranche["verdicts"]
        par_verdict = {v: sum(1 for x in verdicts if x["verdict"] == v) for v in VERDICTS}
        total += len(verdicts)
        sortie.append("  tranche %-9s %2d liens  (garder %2d, retirer %2d, changer %2d, "
                      "inverser %d)  %s"
                      % (tranche["tranche"], len(verdicts), par_verdict["garder"],
                         par_verdict["retirer"], par_verdict["changer"],
                         par_verdict["inverser le sens"], tranche["document"]))
    sortie.append("  famille    : %d liens de la couche, %d operations, %d cellules visees"
                  % (total, len(operations), len(cellules)))
    if anomalies:
        sortie.append("")
        sortie.append("ANOMALIES (%d) :" % len(anomalies))
        for a in anomalies:
            sortie.append("  - " + a)
    else:
        sortie.append("Les sept controles passent.")
    return "\n".join(sortie)

# ─────────────────────────────────────────────────────────────────────────────
# Le main
# ─────────────────────────────────────────────────────────────────────────────

def executer(dossier_docs, chemin_csv, tranches_defaut=TRANCHES, ecrire=None):
    """Le fond : controle, plan, rapport. -> (code, rapport, plan ou None).

    `tranches_defaut` est la liste des (etiquette, fichier) a lire ; le banc
    passe la sienne (un mini document), la ligne de commande passe les six.
    """
    entetes, lignes, octets = lire_csv(chemin_csv)
    noms = noms_par_chemin(entetes, lignes)
    liens_tous = liens_de_tous_les_noeuds(entetes, lignes)
    liens_csv, hors_racine = liens_de_la_famille(entetes, lignes)

    tranches = []
    anomalies = []
    for etiquette, fichier in tranches_defaut:
        chemin = os.path.join(dossier_docs, fichier)
        if not os.path.exists(chemin):
            anomalies.append("document absent : %s" % chemin)
            continue
        with open(chemin, encoding="utf-8") as f:
            texte = f.read()
        tranche = lire_tranche(texte, fichier)
        tranche["tranche"] = etiquette
        tranches.append(tranche)

    if hors_racine:
        anomalies.append("%d noeud(s) sous la racine %s ne portent pas la famille « %s » : %s"
                         % (len(hors_racine), RACINE, FAMILLE, ", ".join(sorted(hors_racine)[:5])))

    for tranche in tranches:
        controler_tranche(tranche, anomalies)
    if tranches:
        for tranche in tranches:
            controler_against_csv(tranche, liens_csv, noms, anomalies)
        controler_couverture(tranches, liens_csv, anomalies)
        controler_verbes(tranches, liens_csv, anomalies)
        controler_inversions(tranches, noms, liens_tous, anomalies)

    operations, cellules = ([], [])
    if not anomalies:
        operations, cellules = construire_plan(tranches, liens_tous)

    sha = sha256(octets)
    rapport = rapporter(tranches, liens_csv, operations, cellules, sha, len(octets), anomalies)

    plan = None
    if not anomalies:
        plan = {
            "outil": "2438-p24-215-plan-liens.py",
            "csv": {"chemin": chemin_csv, "taille": len(octets), "sha256": sha},
            "famille": {"nom": FAMILLE, "racine": RACINE},
            "totaux": {
                "liens": sum(len(t["verdicts"]) for t in tranches),
                "operations": len(operations),
                "cellules": len(cellules),
            },
            "tranches": [
                {
                    "tranche": t["tranche"],
                    "document": t["document"],
                    "liens": len(t["verdicts"]),
                    "garder": sum(1 for v in t["verdicts"] if v["verdict"] == "garder"),
                    "retirer": sum(1 for v in t["verdicts"] if v["verdict"] == "retirer"),
                    "changer": sum(1 for v in t["verdicts"] if v["verdict"] == "changer"),
                    "inverser": sum(1 for v in t["verdicts"]
                                    if v["verdict"] == "inverser le sens"),
                }
                for t in tranches
            ],
            "operations": operations,
            "cellules": cellules,
        }

    if ecrire:
        if anomalies:
            rapport += "\nREFUS : le plan n'est pas ecrit, %d anomalie(s)." % len(anomalies)
        else:
            with open(ecrire, "w", encoding="utf-8", newline="\n") as f:
                json.dump(plan, f, ensure_ascii=False, indent=1, sort_keys=False)
                f.write("\n")
            rapport += "\nPlan ecrit : %s" % ecrire

    return (2 if anomalies else 0), rapport, plan


def main(argv=None):
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("--docs", default=DOCS_DEFAUT,
                            help="dossier des documents de tranche (defaut : %s)" % DOCS_DEFAUT)
    analyseur.add_argument("--csv", default=CSV_DEFAUT,
                            help="CSV des Sophismes (defaut : %s)" % CSV_DEFAUT)
    analyseur.add_argument("--emit", default=None,
                            help="ecrire le plan en JSON a ce chemin")
    args = analyseur.parse_args(argv)

    code, rapport, _ = executer(args.docs, args.csv, TRANCHES, args.emit)
    print(rapport)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Anomalie as e:
        sys.stderr.write("ANOMALIE : %s\n" % e)
        sys.exit(2)
