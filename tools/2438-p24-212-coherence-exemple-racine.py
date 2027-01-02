#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P24-212 — la coherence de l'exemple francais de la racine, du CSV aux cartes mentales.

Ce que l'outil verifie, sur l'arbre du depot :

1. **Les trois CSV portent le meme exemple.** Le CSV de reference
   (`Cards/Fallacies/…`) et ses deux copies de `Data/` doivent porter la meme
   valeur de `example_fr` pour la racine (`PK` 0), une fois les valeurs
   comparees apres normalisation.
2. **Chaque wrapper HTML in-line a l'octet pres le SVG qu'il annonce.** Pour
   chaque `*.html` d'un dossier de langue qui contient un bloc `<svg>…</svg>`,
   ce bloc doit etre identique, octet pour octet, a l'element `<svg>` de
   **exactement un** `*.content.svg` du meme dossier. C'est l'invariant que la
   regeneration ne tient pas d'elle-meme : le pipeline regenere les SVG et
   laisse les wrappers derrieres (`CLAUDE.md`, § *Pipeline Stages*, item 3).
3. **Aucun artefact ne porte une quote-partie de l'exemple.** Tout fichier du
   corpus qui porte une phrase de l'exemple de la racine doit les porter
   toutes ; sinon il est en retard sur le CSV.
4. **La formule perimee ne survit que dans l'ontologie figee.** La formule
   perimee se deduit de l'ontologie (`docs/ontology/**.owl`, figee avec la
   v2.0.1 publiee) : c'est la seule ou l'on peut lire l'ancienne formule
   encore en service. Elle ne doit plus se trouver ailleurs.

`docs/ontology/` est **fige** : il porte encore l'ancienne formule, et le
controle 3 ne le soumet pas. L'exclusion est nommee dans le rapport, jamais
silencieuse.

Sorties : **0** si tout tient, **1** si des fautes sont trouvees (elles sont
toutes nommees), **2** si un fichier manque ou n'est pas lisible (anomalie :
un instrument qui ne peut pas mesurer ne renvoie pas un vert).

Usage :
    python -I -X utf8 tools/2438-p24-212-coherence-exemple-racine.py
    python -I -X utf8 tools/2438-p24-212-coherence-exemple-racine.py --format json
"""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import os
import re
import sys

# --- les chemins, relatifs a la racine du depot -------------------------------

CSV_REFERENCE = "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"
COPIES_CSV = (
    "Generation/Converters/Argumentum.AssetConverter/Data/Mindmap/Argumentum Fallacies - Taxonomy.csv",
    "Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/Argumentum Fallacies - Taxonomy.csv",
)
TOUS_CSV = (CSV_REFERENCE,) + COPIES_CSV

CORPUS = (
    "Cards/Fallacies",
    "Generation/Converters/Argumentum.AssetConverter/Data",
)
ONTOLOGIE = "docs/ontology"

DOSSIER_MINDMAPS = "Cards/Fallacies/Mindmaps"
RACINE_PK = "0"
COLONNE_EXEMPLE = "example_fr"

BALISE = re.compile(r"<[^>]*>")
ESPACE = re.compile(r"\s+")
LITTERAL_FR = re.compile(r"<Literal[^>]*xml:lang=[\"']fr[\"'][^>]*>(.*?)</Literal>", re.S)


class Anomalie(Exception):
    """Un fichier manque, n'est pas lisible, ou n'a pas la forme attendue."""


# --- la normalisation --------------------------------------------------------


def normaliser(texte: str) -> str:
    """Enchaine les entites HTML/XML, retire les balises, recolle les espaces.

    Le meme texte apparait sous trois formes dans le corpus : en clair dans
    le CSV, echappe une fois dans le `.mm`, echappe deux fois dans le SVG
    (`&amp;#233;`). Sans cette normalisation, la comparaison dirait « different »
    a une phrase qui est la meme.
    """
    precedent = None
    while precedent != texte:
        precedent = texte
        texte = html.unescape(texte)
    texte = BALISE.sub(" ", texte)
    return ESPACE.sub(" ", texte).strip()


def phrases(texte: str) -> list:
    """Decoupe l'exemple en phrases."""
    morceaux = re.split(r"(?<=[.!?])\s+", texte.strip())
    return [m for m in morceaux if m]


# --- les lectures ------------------------------------------------------------


def lire_octets(chemin: str) -> bytes:
    try:
        with open(chemin, "rb") as f:
            return f.read()
    except OSError as e:
        raise Anomalie(f"{chemin} : illisible ({e.strerror})")


def exemple_racine_csv(chemin: str) -> str:
    """La valeur de `example_fr` de la racine (`PK` 0), brute."""
    octets = lire_octets(chemin)
    try:
        texte = octets.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise Anomalie(f"{chemin} : pas de l'UTF-8 ({e})")
    lignes = list(csv.reader(io.StringIO(texte, newline="")))
    if not lignes:
        raise Anomalie(f"{chemin} : vide")
    entete = lignes[0]
    if "PK" not in entete or COLONNE_EXEMPLE not in entete:
        raise Anomalie(f"{chemin} : colonnes `PK` ou `{COLONNE_EXEMPLE}` absentes")
    i_pk = entete.index("PK")
    i_ex = entete.index(COLONNE_EXEMPLE)
    for ligne in lignes[1:]:
        if len(ligne) <= max(i_pk, i_ex):
            continue
        if ligne[i_pk].strip() == RACINE_PK:
            return ligne[i_ex]
    raise Anomalie(f"{chemin} : aucune ligne de `PK` {RACINE_PK}")


def element_svg(octets: bytes):
    """Le bloc `<svg>…</svg>` d'un fichier, ou None."""
    i = octets.find(b"<svg")
    j = octets.rfind(b"</svg>")
    if i < 0 or j < 0:
        return None
    return octets[i:j + 6]


def fichiers_du_dossier(dossier: str):
    for nom in sorted(os.listdir(dossier)):
        chemin = os.path.join(dossier, nom)
        if os.path.isfile(chemin):
            yield chemin


def fichiers_ontology(racine: str) -> list:
    """Les `.owl` de l'ontologie : le fige, avec la v2.0.1 publiee."""
    base = os.path.join(racine, ONTOLOGIE.replace("/", os.sep))
    trouves = []
    for dossier, _, fichiers in os.walk(base):
        for nom in sorted(fichiers):
            if nom.endswith(".owl"):
                chemin = os.path.join(dossier, nom)
                trouves.append((os.path.relpath(chemin, racine).replace(os.sep, "/"), chemin))
    return sorted(trouves)


# --- les controles -----------------------------------------------------------


def controler_exemples(fautes: list, racine: str) -> dict:
    """Controle 1 : les trois CSV portent le meme exemple de la racine."""
    exemples = {}
    for relatif in TOUS_CSV:
        chemin = os.path.join(racine, relatif.replace("/", os.sep))
        exemples[relatif] = normaliser(exemple_racine_csv(chemin))
    reference = exemples[CSV_REFERENCE]
    for relatif in COPIES_CSV:
        if exemples[relatif] != reference:
            fautes.append(
                f"{relatif} : l'exemple de la racine ne vaut pas celui de {CSV_REFERENCE}\n"
                f"    reference : {reference}\n"
                f"    trouve    : {exemples[relatif]}"
            )
    return {"exemple": reference, "exemples_par_csv": exemples}


def controler_wrappers(fautes: list, racine: str) -> list:
    """Controle 2 : chaque bloc `<svg>` d'un wrapper in-line le SVG du dossier."""
    base = os.path.join(racine, DOSSIER_MINDMAPS.replace("/", os.sep))
    paires = []
    if not os.path.isdir(base):
        raise Anomalie(f"{DOSSIER_MINDMAPS} : dossier absent")
    for langue in sorted(os.listdir(base)):
        dossier = os.path.join(base, langue)
        if not os.path.isdir(dossier):
            continue
        elements = {}
        for chemin in fichiers_du_dossier(dossier):
            if not chemin.endswith(".content.svg"):
                continue
            bloc = element_svg(lire_octets(chemin))
            if bloc is not None:
                elements[os.path.basename(chemin)] = bloc
        for chemin in fichiers_du_dossier(dossier):
            if not chemin.endswith(".html"):
                continue
            bloc = element_svg(lire_octets(chemin))
            if bloc is None:
                continue
            nom = os.path.basename(chemin)
            matchs = sorted(c for c, e in elements.items() if e == bloc)
            if len(matchs) != 1:
                fautes.append(
                    f"{DOSSIER_MINDMAPS}/{langue}/{nom} : le bloc `<svg>` in-line "
                    f"{len(matchs)} `.content.svg` du dossier "
                    f"({', '.join(matchs) if matchs else 'aucun'}) au lieu d'exactement un"
                )
            else:
                paires.append(f"{DOSSIER_MINDMAPS}/{langue}/{nom} = {DOSSIER_MINDMAPS}/{langue}/{matchs[0]}")
    return paires


def controler_phrases(fautes: list, racine: str, exemple: str) -> list:
    """Controle 3 : aucun artefact ne porte une quote-partie de l'exemple."""
    attendu = phrases(exemple)
    if not attendu:
        raise Anomalie("l'exemple de la racine ne contient aucune phrase")
    retards = []
    for racine_corpus in CORPUS:
        base = os.path.join(racine, racine_corpus.replace("/", os.sep))
        for dossier, _, fichiers in os.walk(base):
            for nom in sorted(fichiers):
                chemin = os.path.join(dossier, nom)
                relatif_fichier = os.path.relpath(chemin, racine).replace(os.sep, "/")
                if relatif_fichier in TOUS_CSV:
                    continue
                texte = normaliser(lire_octets(chemin).decode("utf-8", errors="replace"))
                presentes = [p for p in attendu if p in texte]
                if presentes and len(presentes) != len(attendu):
                    manquantes = [p for p in attendu if p not in presentes]
                    fautes.append(
                        f"{relatif_fichier} : porte {len(presentes)} phrase(s) de l'exemple "
                        f"de la racine sur {len(attendu)} ; manque : {manquantes[0][:80]}"
                    )
                    retards.append(relatif_fichier)
    return retards


def formule_perimee(racine: str, exemple: str) -> list:
    """La formule perimee, deduite de l'ontologie figee.

    L'ontologie publiee avec la v2.0.1 porte encore l'ancienne formule ; c'est
    la seule source qui la contient apres la correction du corpus.
    """
    attendu = phrases(exemple)
    variantes = {}
    for relatif, chemin in fichiers_ontology(racine):
        texte = lire_octets(chemin).decode("utf-8", errors="replace")
        for brut in LITTERAL_FR.findall(texte):
            candidat = normaliser(brut)
            if not candidat or candidat == exemple:
                continue
            if any(p in candidat for p in attendu):
                variantes[candidat] = relatif
    return {k: variantes[k] for k in sorted(variantes)}


def controler_perimee(fautes: list, racine: str, exemple: str) -> dict:
    """Controle 4 : la formule perimee ne survit que dans l'ontologie figee."""
    variantes = formule_perimee(racine, exemple)
    survivants = []
    for variante, origine in variantes.items():
        for relatif in CORPUS:
            base = os.path.join(racine, relatif.replace("/", os.sep))
            for dossier, _, fichiers in os.walk(base):
                for nom in sorted(fichiers):
                    chemin = os.path.join(dossier, nom)
                    relatif_fichier = os.path.relpath(chemin, racine).replace(os.sep, "/")
                    if relatif_fichier in TOUS_CSV:
                        continue
                    texte = normaliser(lire_octets(chemin).decode("utf-8", errors="replace"))
                    if variante in texte:
                        fautes.append(
                            f"{relatif_fichier} : porte encore la formule perimee "
                            f"lue dans {origine} : {variante[:80]}"
                        )
                        survivants.append(relatif_fichier)
    return {"variantes": variantes, "survivants": sorted(set(survivants))}


# --- la marche d'ensemble ----------------------------------------------------


def verifier(racine: str) -> dict:
    fautes = []
    rapport = {
        "racine": racine,
        "fautes": fautes,
        "exemple": "",
        "exemples_par_csv": {},
        "csv": list(TOUS_CSV),
        "wrappers": [],
        "retards": [],
        "variantes_perimees": {},
        "survivants": [],
        "ontology": [],
    }
    details = controler_exemples(fautes, racine)
    rapport["exemple"] = details["exemple"]
    rapport["exemples_par_csv"] = details["exemples_par_csv"]
    rapport["wrappers"] = controler_wrappers(fautes, racine)
    rapport["retards"] = controler_phrases(fautes, racine, details["exemple"])
    perimee = controler_perimee(fautes, racine, details["exemple"])
    rapport["variantes_perimees"] = perimee["variantes"]
    rapport["survivants"] = perimee["survivants"]
    rapport["ontology"] = [r for r, _ in fichiers_ontology(racine)]
    return rapport


def rendre_texte(rapport: dict) -> str:
    lignes = [
        "## 1. L'exemple francais de la racine",
        "",
        f"- racine : `{rapport['exemple']}`",
    ]
    for relatif, valeur in rapport.get("exemples_par_csv", {}).items():
        lignes.append(f"- `{relatif}` : {valeur[:100]}")
    lignes += [
        "",
        "## 2. Les wrappers et les SVG qu'ils in-line",
        "",
        f"- {len(rapport['wrappers'])} paire(s) (wrapper, SVG) a l'octet pres",
    ]
    for paire in rapport["wrappers"]:
        lignes.append(f"- {paire}")
    lignes += [
        "",
        "## 3. Les artefacts en retard sur le CSV",
        "",
        f"- {len(rapport['retards'])} artefact(s) en retard",
    ]
    for retard in rapport["retards"]:
        lignes.append(f"- {retard}")
    lignes += [
        "",
        "## 4. La formule perimee, lue dans l'ontologie figee",
        "",
        f"- {len(rapport['variantes_perimees'])} variante(s) perimee(s)",
    ]
    for variante, origine in rapport["variantes_perimees"].items():
        lignes.append(f"- `{origine}` : {variante[:100]}")
    lignes += [
        f"- {len(rapport['survivants'])} survivant(s) hors de l'ontologie figee",
    ]
    for survivant in rapport["survivants"]:
        lignes.append(f"- {survivant}")
    lignes += [
        "",
        "## 5. Les fautes",
        "",
    ]
    if rapport["fautes"]:
        for faute in rapport["fautes"]:
            lignes.append(f"- {faute}")
    else:
        lignes.append("Aucune.")
    return "\n".join(lignes) + "\n"


def main(argv=None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("--racine", default=None, help="la racine du depot")
    analyseur.add_argument("--format", choices=("texte", "json"), default="texte")
    args = analyseur.parse_args(argv)
    racine = args.racine or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        rapport = verifier(racine)
    except Anomalie as e:
        sys.stderr.write(f"ANOMALIE : {e}\n")
        return 2
    if args.format == "json":
        sys.stdout.write(json.dumps(rapport, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(rendre_texte(rapport))
    return 1 if rapport["fautes"] else 0


if __name__ == "__main__":
    sys.exit(main())
