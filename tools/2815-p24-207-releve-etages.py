#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Relevé mensuel des étages du site — DNN, 2sxc, mini-applications (P24-207, #2815).

    python -I tools/2815-p24-207-releve-etages.py
    python -I tools/2815-p24-207-releve-etages.py --en-ligne
    python -I tools/2815-p24-207-releve-etages.py --format json --sortie releve.json

CE QUE L'OUTIL FAIT
    Il rend un tableau : pour chaque étage de la pile, la version installée, la dernière
    version publiée, de combien elle est en retard, et les avis de sécurité parus depuis
    le relevé. L'inventaire (ce qui est installé) est un fichier du dépôt ; les versions
    publiées et les avis viennent de GitHub.

    L'ENTREE est un inventaire CSV, une ligne par étage :
        etage,nom,version,date_releve,depot[,source]
    - `version` est celle lue sur le site (l'inventaire est rempli par ai-01, grain A01-20) ;
    - `date_releve` est le jour où cette version a été lue : les avis de sécurité sont
      ceux parus depuis ce jour ;
    - `depot` est le dépôt GitHub d'origine, `proprietaire/nom` ;
    - `source` (facultatif) dit d'où vient la version installée.

    L'INVENTAIRE EST UN ENTREE, PAS UNE MESURE DE L'OUTIL. L'outil ne lit pas le site :
    il rend le tableau que l'inventaire et GitHub permettent de rendre.

DEUX SORTIES DE L'ETAT DU MONDE
    Par défaut, l'outil rejoue les RÉPONSES ENREGISTRÉES committées au dépôt
    (`tools/2815-p24-207-reponses/`) : la commande rend le tableau sans réseau, et le
    banc rejoue la même chose. `--en-ligne` lit GitHub par `gh api` : c'est le relevé du
    mois. Les deux sont nommés dans le tableau rendu — on ne lit pas un relevé enregistré
    en croyant lire le site.

CE QUI N'EST JAMAIS « À JOUR »
    Un état « à jour » exige TOUT : une version installée lisible, une date de relevé
    lisible, la liste des versions publiées lue, ET la liste des avis lue. Chacun de ces
    quatre échecs a son état, nommé dans le tableau :
      VERSION_INLISIBLE   la version installée n'est pas une version (vide, « 22.01.00-beta », « inconnue »)
      DATE_INVALIDE       la date de relevé n'est pas une date ISO
      DEPOT_INTROUVABLE   le dépôt n'existe pas (404) — il ne se confond pas avec « pas de version »
      REPONSE_ABSENTE     la réponse n'a pas pu être lue (fichier absent, `gh` muet, 403, 500)
    Une préversion n'est pas une version publiée : elle ne compte pas dans le retard.
    Ce qui est écarté parce qu'illisible est NOMMÉ dans « À examiner », jamais seulement
    compté : une balise de version illisible ; un avis de sécurité dont la date est
    illisible (ni rangé dans « parus depuis », ni jeté).

    Le code de sortie vaut ce que le tableau dit : 0 rendu sans état inconnu, 3 rendu avec
    au moins un état inconnu, 2 inventaire illisible ou vide, 1 usage invalide.
    `--strict` ajoute « en retard » et « plus récente que la publiée » aux motifs de sortie 3.

DÉPENDANCES
    std-lib seule. Le mode `--en-ligne` appelle `gh` (le client GitHub) ; sans `gh`, il le
    dit et ne rend aucun « à jour ».
"""
import argparse
import csv
import datetime
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
INVENTAIRE_DEFAUT = HERE / "2815-p24-207-inventaire-etages.csv"
REPONSES_DEFAUT = HERE / "2815-p24-207-reponses"

COLONNES_REQUISES = ("etage", "nom", "version", "date_releve", "depot")

# --- les états, un par cause mesurable
A_JOUR = "A_JOUR"
EN_RETARD = "EN_RETARD"
AVANCE = "AVANCE"
VERSION_INLISIBLE = "VERSION_INLISIBLE"
VERSION_NON_FINAL = "VERSION_NON_FINAL"
DATE_INVALIDE = "DATE_INVALIDE"
DEPOT_INTROUVABLE = "DEPOT_INTROUVABLE"
REPONSE_ABSENTE = "REPONSE_ABSENTE"

ETATS_ETABLIS = (A_JOUR, EN_RETARD, AVANCE)
ETATS_INCONNUS = (VERSION_INLISIBLE, VERSION_NON_FINAL, DATE_INVALIDE,
                  DEPOT_INTROUVABLE, REPONSE_ABSENTE)

LIBELLES = {
    A_JOUR: "à jour",
    EN_RETARD: "en retard",
    AVANCE: "plus récente que la publiée",
    VERSION_INLISIBLE: "version installée illisible",
    VERSION_NON_FINAL: "version installée non finale",
    DATE_INVALIDE: "date de relevé illisible",
    DEPOT_INTROUVABLE: "dépôt introuvable",
    REPONSE_ABSENTE: "réponse non lue",
}

VERSION_RE = re.compile(r"^v?([0-9]+(?:\.[0-9]+)*)(?:[-+](.*))?$")
# Une version suffixée peut être une version publiée (`-lts` chez 2sxc) ou une
# préversion (`-rc2`, `-beta`) : seules les secondes ne sont pas des versions finales.
PREVERSION_RE = re.compile(r"^(rc|alpha|beta|pre|preview|dev|snapshot|m\d*)", re.IGNORECASE)
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")

# Ce que l'outil écarte parce qu'illisible est NOMMÉ dans « À examiner », jamais seulement
# compté : un compte seul oblige à rouvrir la réponse pour savoir quoi regarder.
SANS_OBJET = "(entrée sans objet)"


class Anomalie(Exception):
    """Une entrée illisible : l'outil refuse au lieu de rendre un tableau vide."""


# ------------------------------------------------------------------ les versions

def decouper_version(texte):
    """(version, suffixe) si la version est lisible ; None sinon.

    Lisible : `22.01.00`, `v10.5.0`, `10.5.0.1`, `v19.03.05-lts` (version 19.3.5,
    suffixe `lts`). Illisible : vide, `dernière`, `inconnue`, `10.4.1 (patche maison)`.

    Les zéros de tête ne comptent pas (`22.01` vaut `22.1`) et les zéros de queue
    tombent (`10.5.0` vaut `10.5`) : c'est ce qui permet de comparer la version
    installée (10.4.1) à la balise publiée (v10.5.0) sans tableau de correspondance.
    Le suffixe est rendu avec la version : une version suffixée est lisible, mais elle
    n'est pas une version finale — l'appelant en fait ce qu'il doit.
    """
    if texte is None:
        return None
    brut = str(texte).strip()
    trouve = VERSION_RE.match(brut)
    if trouve is None:
        return None
    composants = [int(partie) for partie in trouve.group(1).split(".")]
    while len(composants) > 1 and composants[-1] == 0:
        composants.pop()
    return (tuple(composants), (trouve.group(2) or "").strip())


def lire_version(texte):
    """La version seule (tuple d'entiers) ; None si elle est illisible."""
    decoupe = decouper_version(texte)
    return decoupe[0] if decoupe is not None else None


def comparer(premiere, seconde):
    """-1, 0 ou 1 — deux versions comparées composant par composant, complétées de zéros."""
    longueur = max(len(premiere), len(seconde))
    a = premiere + (0,) * (longueur - len(premiere))
    b = seconde + (0,) * (longueur - len(seconde))
    return (a > b) - (a < b)


def versions_publiees(releases):
    """(les versions publiées, les balises illisibles NOMMÉES) d'une réponse de versions.

    Une préversion n'est pas une version publiée : la compter dirait « vous êtes en
    retard » sur une version que personne n'a publiée. Une balise illisible est
    comptée à part : elle est nommée, jamais absorbée.

    Les préversions et les brouillons sont écartés AVANT le test de lisibilité : une
    préversion à balise illisible n'a jamais été une version publiée, elle n'est donc
    pas à signaler. Conséquence, à connaître quand on lit « À examiner » : la balise
    nommée est celle d'une version qui se donnait pour publiée.
    """
    publiees, illisibles = [], []
    for reponse in releases or []:
        if not isinstance(reponse, dict):
            illisibles.append(SANS_OBJET)
            continue
        if reponse.get("draft") or reponse.get("prerelease"):
            continue
        version = lire_version(reponse.get("tag_name"))
        if version is None:
            illisibles.append(str(reponse.get("tag_name") or "(balise absente)"))
            continue
        publiees.append((version, reponse.get("tag_name"), reponse.get("published_at")))
    return publiees, illisibles


def retard(installee, publiees):
    """(nombre de versions publiées plus récentes que l'installée, la dernière publiée).

    La dernière publiée est la plus grande version, pas la première de la liste : une
    réponse GitHub n'est pas promise dans l'ordre.
    """
    if not publiees:
        return (0, None)
    plus_recente = max(publiees, key=lambda item: item[0])
    compte = sum(1 for item in publiees if comparer(item[0], installee) > 0)
    return (compte, plus_recente)


def advisories_depuis(avis, date_releve):
    """(les avis parus depuis le relevé, les avis dont la date est illisible)."""
    retenus, sans_date = [], []
    for reponse in avis or []:
        if not isinstance(reponse, dict):
            sans_date.append(reponse)
            continue
        publie = reponse.get("published_at")
        jour = str(publie)[:10] if publie else ""
        if not DATE_RE.match(jour):
            sans_date.append(reponse)
            continue
        if jour >= date_releve:
            retenus.append(reponse)
    return (retenus, sans_date)


# ------------------------------------------------------------------ les entrées

def lire_inventaire(chemin):
    """Les lignes de l'inventaire. Une entrée illisible est une `Anomalie`, pas un tableau vide.

    Un inventaire vide ne prouve pas que la pile est à jour : il prouve qu'on n'a rien
    lu. Les deux sont refusés.
    """
    if not chemin.is_file():
        raise Anomalie("inventaire absent : %s" % chemin)
    with chemin.open("r", encoding="utf-8-sig", newline="") as handle:
        lecteur = csv.DictReader(handle)
        entete = lecteur.fieldnames or []
        if not entete:
            raise Anomalie("inventaire sans en-tête : %s" % chemin)
        manquantes = [colonne for colonne in COLONNES_REQUISES if colonne not in entete]
        if manquantes:
            raise Anomalie("inventaire sans colonne(s) %s : %s"
                           % (", ".join(manquantes), chemin))
        lignes = []
        for numero, brut in enumerate(lecteur, start=2):
            if all((valeur or "").strip() == "" for valeur in brut.values() if valeur):
                continue
            # Une ligne plus large que l'en-tête est une ligne mal formée : un champ de trop
            # veut dire que quelqu'un a mis une virgule dans une valeur. Le tronquer en
            # silence ferait dire « source : #2815 (table des etages » et croirait que
            # c'est tout.
            if brut.get(None):
                raise Anomalie("ligne %d de l'inventaire : %d champ(s) de trop pour %d colonne(s)"
                               % (numero, len(brut[None]), len(entete)))
            ligne = {colonne: (brut.get(colonne) or "").strip() for colonne in COLONNES_REQUISES}
            ligne["source"] = (brut.get("source") or "").strip()
            ligne["numero"] = numero
            if not ligne["nom"]:
                raise Anomalie("ligne %d de l'inventaire : nom vide" % numero)
            lignes.append(ligne)
    if not lignes:
        raise Anomalie("inventaire vide : %s" % chemin)
    return lignes


# ------------------------------------------------------------------ les réponses

def nom_reponse(depot, point):
    """Le nom du fichier d'une réponse : `repos__<proprietaire>__<nom>__<point>.json`."""
    return "repos__%s__%s.json" % (depot.replace("/", "__"), point)


def reponse_enregistree(dossier, depot, point):
    """('ok', charge) | ('absent', None) | ('introuvable', None) — une réponse lue du dépôt."""
    chemin = dossier / nom_reponse(depot, point)
    if not chemin.is_file():
        return ("absent", None)
    try:
        charge = json.loads(chemin.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return ("absent", None)
    if isinstance(charge, dict) and "__erreur__" in charge:
        return ("introuvable", None)
    return ("ok", charge)


def reponse_en_ligne(depot, point):
    """('ok', charge) | ('absent', None) | ('introuvable', None) — une réponse lue de GitHub.

    Un 404 veut dire « ce dépôt n'existe pas » ; tout autre échec (403, 500, `gh` absent,
    réseau coupé) veut dire « je n'ai pas su lire ». Les deux sont distincts, et aucun
    des deux n'est « à jour ».
    """
    if point == "releases":
        chemin = "repos/%s/releases?per_page=100" % depot
    else:
        chemin = "repos/%s/security-advisories?per_page=100" % depot
    try:
        proc = subprocess.run(["gh", "api", "--paginate", "--slurp", chemin],
                              capture_output=True, text=True, encoding="utf-8")
    except OSError:
        return ("absent", None)
    if proc.returncode != 0:
        erreur = proc.stderr or ""
        if "404" in erreur or "Not Found" in erreur:
            return ("introuvable", None)
        return ("absent", None)
    try:
        charge = json.loads(proc.stdout or "[]")
    except ValueError:
        return ("absent", None)
    if isinstance(charge, list) and charge and all(isinstance(page, list) for page in charge):
        charge = [item for page in charge for item in page]
    return ("ok", charge)


def lire_reponses(dossier, depot, point, en_ligne):
    """La réponse d'un dépôt, selon le mode. La couche réseau est ici, et nulle part ailleurs."""
    if en_ligne:
        return reponse_en_ligne(depot, point)
    return reponse_enregistree(dossier, depot, point)


# ------------------------------------------------------------------ la ligne

def etat_de(ligne, publiees, illisibles, avis, date_releve):
    """(état, motif, dernière publiée, retard) — l'état d'un étage, et pourquoi.

    `illisibles` et `avis` ne servent pas au calcul de l'état : ils sont reportés tels
    quels par le mesureur. Les garder en paramètres explicite evite de les recalculer.
    """
    installee = decouper_version(ligne["version"])
    if installee is None:
        return (VERSION_INLISIBLE,
                "version installée %r : illisible" % ligne["version"], None, 0)
    version, suffixe = installee
    if suffixe and PREVERSION_RE.match(suffixe):
        return (VERSION_NON_FINAL,
                "version installée %r : préversion (%s), pas une version finale"
                % (ligne["version"], suffixe), None, 0)
    installee = version
    if not DATE_RE.match(date_releve):
        return (DATE_INVALIDE,
                "date de relevé %r : illisible" % date_releve, None, 0)
    if not ligne["depot"]:
        return (REPONSE_ABSENTE, "aucun dépôt dans l'inventaire", None, 0)
    if not publiees:
        return (REPONSE_ABSENTE,
                "aucune version publiée lue pour %s" % ligne["depot"], None, 0)
    compte, plus_recente = retard(installee, publiees)
    if comparer(installee, plus_recente[0]) > 0:
        etat = AVANCE
    elif comparer(installee, plus_recente[0]) == 0:
        etat = A_JOUR
    else:
        etat = EN_RETARD
    return (etat, "", plus_recente, compte)


def mesurer(ligne, dossier, en_ligne):
    """La ligne complète d'un étage : état, motif, dernière publiée, retard, avis."""
    depot = ligne["depot"]
    date_releve = ligne["date_releve"]
    if not depot:
        return {"ligne": ligne, "etat": REPONSE_ABSENTE,
                "motif": "aucun dépôt dans l'inventaire", "derniere": None,
                "derniere_le": None, "retard": 0, "avis": [], "avis_sans_date": [],
                "balises_illisibles": 0, "noms_balises_illisibles": [],
                "avis_lus": False, "versions_lues": False}
    etat_versions, charge_versions = lire_reponses(dossier, depot, "releases", en_ligne)
    etat_avis, charge_avis = lire_reponses(dossier, depot, "advisories", en_ligne)
    if etat_versions == "introuvable":
        return {"ligne": ligne, "etat": DEPOT_INTROUVABLE,
                "motif": "dépôt %s introuvable (404)" % depot, "derniere": None,
                "derniere_le": None, "retard": 0, "avis": [], "avis_sans_date": [],
                "balises_illisibles": 0, "noms_balises_illisibles": [],
                "avis_lus": False, "versions_lues": False}
    publiees, noms_illisibles = (versions_publiees(charge_versions)
                                 if etat_versions == "ok" else ([], []))
    avis_retenus, avis_sans_date = (advisories_depuis(charge_avis, date_releve)
                                    if etat_avis == "ok" else ([], []))
    etat, motif, plus_recente, compte = etat_de(ligne, publiees, noms_illisibles,
                                                 charge_avis, date_releve)
    # Une version publiée lue mais un avis non lu : l'étage n'est pas connu au entier.
    if etat in ETATS_ETABLIS and etat_avis != "ok":
        etat = REPONSE_ABSENTE
        motif = "versions lues, avis non lus (%s)" % etat_avis
    return {"ligne": ligne, "etat": etat, "motif": motif,
            "derniere": plus_recente[1] if plus_recente else None,
            "derniere_le": plus_recente[2] if plus_recente else None,
            "retard": compte, "avis": avis_retenus, "avis_sans_date": avis_sans_date,
            "balises_illisibles": len(noms_illisibles),
            "noms_balises_illisibles": noms_illisibles,
            "avis_lus": etat_avis == "ok", "versions_lues": etat_versions == "ok"}


# ------------------------------------------------------------------ le rendu

def echapper(texte):
    """Un `|` dans une cellule de tableau markdown la coupe en deux : il est échappé."""
    return str(texte).replace("|", "\\|")


def nom_avis(avis):
    """Le nom d'un avis : son identifiant, ou la marque d'une entrée sans objet."""
    if not isinstance(avis, dict):
        return SANS_OBJET
    return str(avis.get("ghsa_id") or "(avis sans identifiant)")


def nommer(noms):
    """Des noms rendus en clair, séparés par une virgule, chacun dans un code."""
    return ", ".join("`%s`" % echapper(nom) for nom in noms)


def decrire_derniere(mesure):
    if not mesure["derniere"]:
        return "—"
    if mesure["derniere_le"]:
        return "%s (%s)" % (mesure["derniere"], str(mesure["derniere_le"])[:10])
    return str(mesure["derniere"])


def tableau_markdown(mesures, source):
    """Le relevé rendu : le tableau des étages, celui des avis, et ce qui reste à examiner."""
    lignes = []
    lignes.append("## Relevé des étages — %s" % source["titre"])
    lignes.append("")
    lignes.append("Source des versions et des avis : %s." % source["origine"])
    lignes.append("")
    lignes.append("| Étage | Composant | Installée | Relevé le | Dernière publiée | "
                  "En retard de | Avis depuis le relevé | État |")
    lignes.append("|---|---|---|---|---|---|---|---|")
    for mesure in mesures:
        ligne = mesure["ligne"]
        etat = "%s (%s)" % (LIBELLES[mesure["etat"]], mesure["etat"])
        if mesure["motif"]:
            etat = "%s — %s" % (etat, mesure["motif"])
        lignes.append("| %s | %s | %s | %s | %s | %s | %d | %s |" % (
            echapper(ligne["etage"]), echapper(ligne["nom"]),
            echapper(ligne["version"] or "—"), echapper(ligne["date_releve"] or "—"),
            echapper(decrire_derniere(mesure)),
            ("%d version(s)" % mesure["retard"]) if mesure["etat"] == EN_RETARD else "—",
            len(mesure["avis"]), echapper(etat)))
    lignes.append("")
    avis_plats = [(mesure, avis) for mesure in mesures for avis in mesure["avis"]]
    if avis_plats:
        lignes.append("### Avis de sécurité parus depuis le relevé")
        lignes.append("")
        lignes.append("| Composant | Avis | Publié le | Gravité | Résumé |")
        lignes.append("|---|---|---|---|---|")
        for mesure, avis in avis_plats:
            lignes.append("| %s | %s | %s | %s | %s |" % (
                echapper(mesure["ligne"]["nom"]), echapper(avis.get("ghsa_id") or "?"),
                echapper(str(avis.get("published_at") or "?")[:10]),
                echapper(avis.get("severity") or "?"),
                echapper(avis.get("summary") or "")))
        lignes.append("")
    a_examiner = []
    for mesure in mesures:
        if mesure["etat"] in ETATS_INCONNUS:
            a_examiner.append("- **%s** : %s — %s" % (mesure["ligne"]["nom"],
                                                      LIBELLES[mesure["etat"]],
                                                      mesure["motif"] or "sans motif"))
        if mesure["balises_illisibles"]:
            a_examiner.append("- **%s** : %d balise(s) de version illisible(s), non comptées : %s"
                              % (mesure["ligne"]["nom"], mesure["balises_illisibles"],
                                 nommer(mesure["noms_balises_illisibles"])))
        if mesure["avis_sans_date"]:
            a_examiner.append("- **%s** : %d avis de sécurité de date illisible, ni comptés "
                              "ni jetés : %s"
                              % (mesure["ligne"]["nom"], len(mesure["avis_sans_date"]),
                                 nommer(nom_avis(avis) for avis in mesure["avis_sans_date"])))
    if a_examiner:
        lignes.append("### À examiner")
        lignes.append("")
        lignes.extend(a_examiner)
        lignes.append("")
    compte = {}
    for mesure in mesures:
        compte[mesure["etat"]] = compte.get(mesure["etat"], 0) + 1
    lignes.append("### Compte par état")
    lignes.append("")
    for etat in list(ETATS_ETABLIS) + list(ETATS_INCONNUS):
        if compte.get(etat):
            lignes.append("- %s : %d" % (LIBELLES[etat], compte[etat]))
    lignes.append("")
    return "\n".join(lignes)


def tableau_json(mesures, source):
    """La même chose, pour une machine."""
    return {
        "source": source,
        "lignes": [{
            "etage": mesure["ligne"]["etage"],
            "nom": mesure["ligne"]["nom"],
            "version_installee": mesure["ligne"]["version"],
            "date_releve": mesure["ligne"]["date_releve"],
            "depot": mesure["ligne"]["depot"],
            "source_inventaire": mesure["ligne"].get("source", ""),
            "derniere_publiee": mesure["derniere"],
            "derniere_publiee_le": mesure["derniere_le"],
            "retard": mesure["retard"],
            "avis": mesure["avis"],
            "avis_sans_date": mesure["avis_sans_date"],
            "balises_illisibles": mesure["balises_illisibles"],
            "noms_balises_illisibles": mesure["noms_balises_illisibles"],
            "etat": mesure["etat"],
            "motif": mesure["motif"],
        } for mesure in mesures],
    }


def decrire_source(dossier, en_ligne):
    """Ce que le tableau dit de sa propre source — un relevé enregistré ne se lit pas comme un relevé du jour."""
    if en_ligne:
        return {"titre": "lecture en ligne de GitHub",
                "origine": "GitHub, lu au moment de la commande (`gh api`)"}
    meta = dossier / "_meta.json"
    moment = "date d'enregistrement inconnue"
    if meta.is_file():
        try:
            charge = json.loads(meta.read_text(encoding="utf-8"))
            if isinstance(charge, dict) and charge.get("enregistre_le"):
                moment = str(charge["enregistre_le"])
        except (ValueError, OSError):
            moment = "date d'enregistrement illisible"
    return {"titre": "réponses enregistrées",
            "origine": "réponses enregistrées au dépôt (%s), enregistrées le %s — "
                       "ce n'est pas une lecture du site" % (dossier.name, moment)}


# ------------------------------------------------------------------ la commande

def main(argv=None):
    analyseur = argparse.ArgumentParser(
        description="Relevé mensuel des étages du site (P24-207, #2815)")
    analyseur.add_argument("--inventaire", default=str(INVENTAIRE_DEFAUT),
                            help="inventaire CSV (etage,nom,version,date_releve,depot[,source])")
    analyseur.add_argument("--reponses", default=str(REPONSES_DEFAUT),
                            help="dossier des réponses enregistrées")
    analyseur.add_argument("--en-ligne", action="store_true",
                            help="lire GitHub par `gh api` au lieu de rejouer les réponses enregistrées")
    analyseur.add_argument("--format", choices=("markdown", "json"), default="markdown")
    analyseur.add_argument("--sortie", help="écrire le rendu dans ce fichier")
    analyseur.add_argument("--strict", action="store_true",
                            help="sortir en 3 si un étage est en retard ou plus récent que la publiée")
    arguments = analyseur.parse_args(argv)

    dossier = pathlib.Path(arguments.reponses)
    try:
        lignes = lire_inventaire(pathlib.Path(arguments.inventaire))
    except Anomalie as anomalie:
        sys.stderr.write("inventaire illisible : %s\n" % anomalie)
        return 2
    source = decrire_source(dossier, arguments.en_ligne)
    mesures = [mesurer(ligne, dossier, arguments.en_ligne) for ligne in lignes]
    if arguments.format == "json":
        rendu = json.dumps(tableau_json(mesures, source), indent=2, ensure_ascii=False)
    else:
        rendu = tableau_markdown(mesures, source)
    if arguments.sortie:
        chemin = pathlib.Path(arguments.sortie)
        chemin.write_text(rendu + "\n", encoding="utf-8")
        sys.stderr.write("relevé écrit : %s\n" % chemin)
    else:
        print(rendu)

    inconnus = [mesure for mesure in mesures if mesure["etat"] in ETATS_INCONNUS]
    if inconnus:
        return 3
    if arguments.strict:
        autres = [mesure for mesure in mesures if mesure["etat"] != A_JOUR]
        if autres:
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
