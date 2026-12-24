#!/usr/bin/env python3
"""Dépouille le « banc d'essai » : quelles cartes les joueurs trouvent faciles ou dures (#2652, P24-142).

Chaque vendredi, un formulaire montre six ou sept cartes et pose deux questions : la plus facile à
placer, la plus dure. (Une troisième, facultative : la plus drôle.) Cet outil lit l'export CSV du
formulaire et rend, par carte : combien de fois elle a été montrée, choisie facile, choisie dure, et
si les votes suffisent pour en dire quelque chose.

    python tools/2652-banc-essai.py --reponses 1=semaine-1.csv
    python tools/2652-banc-essai.py --reponses 1=semaine-1.csv --reponses 2=semaine-2.csv --sortie bilan.md
    python tools/2652-banc-essai.py --verifier-paquets

Dans Google Forms : onglet Réponses, menu ⋮, « Télécharger les réponses (.csv) ».

L'export ne dit pas quelles cartes étaient proposées : une carte que personne ne choisit n'y figure
pas. La liste de chaque semaine vit donc dans `2652-banc-essai-paquets.json` ; si un post change de
cartes, c'est ce fichier qu'on corrige. Un vote pour une carte absente du paquet arrête l'outil : c'est
le signe d'un mauvais fichier ou d'une mauvaise semaine, et le compte serait faux.

Seules les réponses aux deux questions comptent : le calcul oppose les deux choix d'une même personne,
et une question sautée passerait pour une voix opposée absente. Dans le formulaire, rendre ces deux
questions obligatoires.

Hors ligne, bibliothèque standard seulement. Les autres colonnes de l'export (date, adresse) ne sont
ni affichées ni recopiées ; l'export lui-même ne se dépose pas dans le dépôt, qui est public.

Codes de sortie : 0 = dépouillé ; 1 = refusé, avec la raison.
"""
import argparse
import csv
import io
import json
import re
import sys
import unicodedata
from math import comb
from pathlib import Path
from statistics import median

RACINE = Path(__file__).resolve().parent.parent
PAQUETS = Path(__file__).resolve().with_name("2652-banc-essai-paquets.json")
TAXONOMIE = RACINE / "Cards" / "Fallacies" / "Argumentum Fallacies - Taxonomy.csv"

MINIMUM = 30     # réponses en dessous desquelles aucune carte n'est classée
RISQUE = 0.05    # risque total de classer une carte à tort, partagé entre les cartes du paquet

QUESTIONS = {
    "facile": re.compile(r"\bfaciles?\b"),
    "dure": re.compile(r"\b(dures?|difficiles?)\b"),
    "drole": re.compile(r"\b(droles?|rire|amuse|amusante)\b"),
}
FACULTATIVES = {"drole"}


class Refus(Exception):
    """Le dépouillement s'arrête : un compte faux est pire que pas de compte."""


def cle(texte):
    """Un titre de carte ou un intitulé, comparable : casse, espaces, apostrophes, forme Unicode."""
    texte = unicodedata.normalize("NFC", texte or "").replace("\u2019", "'").replace("\u00a0", " ")
    return " ".join(texte.split()).casefold()


def sans_accent(texte):
    return "".join(c for c in unicodedata.normalize("NFD", cle(texte)) if not unicodedata.combining(c))


# --- lecture -------------------------------------------------------------------------------------

def lire_csv(octets, nom):
    """Les rangées d'un export, qu'il sorte de Google Forms (virgule) ou d'un tableur (point-virgule)."""
    try:
        texte = octets.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Refus(f"{nom} : pas en UTF-8. Reprendre l'export du formulaire, sans l'ouvrir dans un tableur.")
    # Le bon séparateur est celui qui découpe le mieux les intitulés : ils peuvent contenir une virgule.
    lectures = [[r for r in csv.reader(io.StringIO(texte, newline=""), delimiter=separateur) if any(c.strip() for c in r)]
                for separateur in (",", ";", "\t")]
    rangees = max(lectures, key=lambda rs: len(rs[0]) if rs else 0)
    if rangees and len(rangees[0]) > 1:
        return rangees[0], rangees[1:]
    raise Refus(f"{nom} : aucune colonne reconnue. Est-ce bien l'export CSV du formulaire ?")


def trouver_colonnes(entetes, imposees, nom):
    """La colonne de chaque question, reconnue à son intitulé ou imposée par son intitulé exact."""
    colonnes = {}
    for question, motif in QUESTIONS.items():
        if imposees.get(question):
            candidates = [i for i, e in enumerate(entetes) if cle(e) == cle(imposees[question])]
        else:
            candidates = [i for i, e in enumerate(entetes) if motif.search(sans_accent(e))]
        if len(candidates) == 1:
            colonnes[question] = candidates[0]
        elif candidates or question not in FACULTATIVES or imposees.get(question):
            raise Refus(
                f"{nom} : {len(candidates)} colonne(s) pour la question « {question} » au lieu d'une. "
                f"Intitulés lus : {' | '.join(entetes)}. Préciser avec --entete-{question} \"<intitulé exact>\".")
    if len(set(colonnes.values())) != len(colonnes):
        raise Refus(f"{nom} : un même intitulé porte deux questions. Préciser avec --entete-facile et --entete-dure.")
    return colonnes


def lire_paquets(chemin):
    return json.loads(Path(chemin).read_text(encoding="utf-8"))


def lire_niveaux(chemin=TAXONOMIE):
    """Titre français de chaque carte du jeu -> niveau de difficulté donné par les auteurs (1 à 9), ou None.

    Colonne `niveau`. Il n'est pas imprimé : le chiffre en bas à droite des cartes est `depth_max4`, la
    profondeur dans l'arbre, et une carte profonde peut être facile. Les nœuds hors jeu sont ignorés.
    """
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        return {cle(r["text_fr"]): int(r["niveau"]) if r["niveau"].strip() else None
                for r in csv.DictReader(f) if r["carte"].strip()}


def verifier_paquets(paquets, niveaux):
    """Les cartes des paquets qui ne sont pas des cartes du jeu, ou qui y sont deux fois."""
    defauts = []
    for semaine, paquet in paquets.items():
        cles = [cle(c) for c in paquet["cartes"]]
        defauts += [f"semaine {semaine} : « {c} » n'est pas le titre d'une carte du jeu"
                    for c in paquet["cartes"] if cle(c) not in niveaux]
        defauts += [f"semaine {semaine} : « {c} » n'a pas de niveau, il n'y a rien à lui comparer"
                    for c in paquet["cartes"] if cle(c) in niveaux and niveaux[cle(c)] is None]
        defauts += [f"semaine {semaine} : « {c} » y est deux fois"
                    for i, c in enumerate(paquet["cartes"]) if cle(c) in cles[:i]]
        if len(cles) < 2:
            defauts.append(f"semaine {semaine} : moins de deux cartes, il n'y a rien à comparer")
    return defauts


# --- compte --------------------------------------------------------------------------------------

def compter(rangees, colonnes, cartes, nom, jeu=()):
    """Les votes d'une semaine. Une réponse compte si elle nomme une carte à chaque question, et pas la même.

    `jeu` : les titres du jeu, les seuls qu'un refus recopie. Le reste peut être du texte libre d'un votant.
    """
    noms = {cle(c): c for c in cartes}
    votes = {c: {"facile": 0, "dure": 0, "drole": 0} for c in cartes}
    bilan = {"retenues": 0, "vides": 0, "incompletes": 0, "contradictoires": 0, "drole": "drole" in colonnes}
    inconnues = {}
    for numero, rangee in enumerate(rangees, 1):
        choix = {}
        for question, i in colonnes.items():
            valeur = cle(rangee[i]) if i < len(rangee) else ""
            if not valeur:
                continue
            if valeur not in noms:
                inconnues.setdefault(valeur, []).append(numero)
                continue
            choix[question] = noms[valeur]
        if "facile" not in choix and "dure" not in choix:
            bilan["vides"] += 1
        elif "facile" not in choix or "dure" not in choix:
            bilan["incompletes"] += 1
        elif choix["facile"] == choix["dure"]:
            bilan["contradictoires"] += 1
        else:
            bilan["retenues"] += 1
            for question, carte in choix.items():
                votes[carte][question] += 1
    if inconnues:
        exemples = ", ".join((f"« {v} »" if v in jeu else "un texte qui n'est pas une carte du jeu")
                             + f" ({len(n)} ; réponse n° {', '.join(map(str, n[:5]))}{'…' if len(n) > 5 else ''})"
                             for v, n in sorted(inconnues.items(), key=lambda x: -len(x[1]))[:5])
        raise Refus(f"{nom} : {sum(map(len, inconnues.values()))} vote(s) pour une carte absente du paquet : {exemples}. "
                    "Mauvaise semaine, mauvais fichier, ou paquet à corriger.")
    return votes, bilan


def hasard(facile, dure):
    """La chance qu'une carte ni facile ni dure donne un partage au moins aussi net (test du signe, bilatéral)."""
    n = facile + dure
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(facile, dure) + 1)) / 2 ** n)


def lecture(facile, dure, montree, nb_cartes, minimum):
    """Ce que les votes permettent de dire d'une carte."""
    if montree < minimum:
        return "trop peu de réponses"
    if hasard(facile, dure) > RISQUE / nb_cartes:
        return "au milieu, ou partagée"
    return "plutôt facile" if facile > dure else "plutôt dure"


def desaccord(verdict, niveau, niveaux_du_paquet):
    """Vrai quand les joueurs placent la carte du côté opposé à son niveau."""
    milieu = median(niveaux_du_paquet)
    return (verdict == "plutôt facile" and niveau > milieu) or (verdict == "plutôt dure" and niveau < milieu)


# --- rapport -------------------------------------------------------------------------------------

def en_tete_du_vote(votes, question):
    """Les cartes en tête d'une question et leur nombre de voix ; plusieurs en cas d'égalité."""
    voix = max(v[question] for v in votes.values())
    return ([c for c, v in votes.items() if v[question] == voix], voix) if voix else ([], 0)


def phrase_publique(votes, bilan, minimum):
    n = bilan["retenues"]
    if n == 0:
        return "Aucune réponse exploitable cette semaine."
    morceaux = []
    for question, debut in (("facile", "la plus facile à placer"), ("dure", "la plus dure"), ("drole", "la plus drôle")):
        cartes, voix = en_tete_du_vote(votes, question)
        if cartes:
            egalite = ", à égalité" if len(cartes) > 1 else ""
            morceaux.append(f"{debut} : {' et '.join(cartes)} ({voix} voix{egalite})")
    phrase = f"Sur {n} réponse{'s' if n > 1 else ''}, " + " ; ".join(morceaux) + "."
    if n < minimum:
        phrase += " (Peu de réponses : à présenter comme un premier retour, pas comme un résultat.)"
    return phrase


def reserve(votes, bilan, minimum):
    """Les cartes que la phrase publique met en tête alors que leurs propres votes ne les séparent pas."""
    if bilan["retenues"] < minimum:
        return []     # la phrase publique porte déjà sa réserve
    incertaines = []
    for question, attendu in (("facile", "plutôt facile"), ("dure", "plutôt dure")):
        for carte in en_tete_du_vote(votes, question)[0]:
            v = votes[carte]
            if lecture(v["facile"], v["dure"], bilan["retenues"], len(votes), minimum) != attendu:
                incertaines.append(f"{carte} ({v['facile']} fois la plus facile, {v['dure']} fois la plus dure)")
    return incertaines


def rapport_semaine(semaine, paquet, votes, bilan, niveaux, minimum, non_lues=()):
    cartes = paquet["cartes"]
    n = bilan["retenues"]
    du_paquet = [niveaux[cle(c)] for c in cartes]
    lignes = [f"## Semaine {semaine} : {paquet['titre']}", ""]
    ecartees = []
    if bilan["contradictoires"]:
        ecartees.append(f"{bilan['contradictoires']} avec la même carte aux deux questions")
    if bilan["incompletes"]:
        ecartees.append(f"{bilan['incompletes']} à une seule des deux questions")
    if bilan["vides"]:
        ecartees.append(f"{bilan['vides']} sans choix")
    lignes += [f"{n} réponse(s) retenue(s)" + (f" ; écartées : {', '.join(ecartees)}" if ecartees else "") + ".", "",
               f"**À publier** : {phrase_publique(votes, bilan, minimum)}", ""]
    incertaines = reserve(votes, bilan, minimum)
    if incertaines:
        lignes += ["⚠ Avant de publier : en tête, mais sans écart net : " + " ; ".join(incertaines)
                   + ". Présenter la phrase comme le résultat d'un vote, pas comme une propriété de la carte.", ""]
    if non_lues:
        lignes += [f"Colonnes de l'export non lues : {' | '.join(non_lues)}", ""]
    lignes += ["**Pour l'équipe** (le niveau donné par les auteurs ne se montre pas aux votants) :", "",
               "| Carte | Niveau des auteurs | Montrée | La plus facile | La plus dure |"
               + (" La plus drôle |" if bilan["drole"] else "") + " Ce qu'on peut en dire |",
               "|---|---:|---:|---:|---:|" + ("---:|" if bilan["drole"] else "") + "---|"]
    contredites, separees = [], []
    for carte in sorted(cartes, key=lambda c: (votes[c]["dure"] - votes[c]["facile"], cle(c))):
        v, niveau = votes[carte], niveaux[cle(carte)]
        verdict = lecture(v["facile"], v["dure"], n, len(cartes), minimum)
        if desaccord(verdict, niveau, du_paquet):
            contredites.append(f"{carte} (niveau {niveau}, {verdict})")
        if verdict.startswith("plutôt"):
            separees.append(f"{carte} ({verdict})")
        lignes.append(f"| {carte} | {niveau} | {n} | {v['facile']} | {v['dure']} |"
                      + (f" {v['drole']} |" if bilan["drole"] else "") + f" {verdict} |")
    lignes.append("")
    if n < minimum:
        lignes.append(f"⚠ {n} réponse(s), moins que les {minimum} demandées : aucune carte n'est classée.")
    elif len(set(du_paquet)) == 1:
        lignes.append(f"Toutes ces cartes ont le niveau {du_paquet[0]}. "
                      + ("Les joueurs les séparent pourtant : " + " ; ".join(separees) + "." if separees
                         else "Les joueurs ne les séparent pas nettement non plus."))
    elif contredites:
        lignes.append("Les joueurs et les auteurs ne sont pas d'accord : " + " ; ".join(contredites) + ".")
    else:
        lignes.append("Aucun désaccord net avec le niveau donné par les auteurs.")
    return lignes + [""]


def rapport_cumul(resultats, minimum):
    """Les cartes montrées plusieurs semaines. Les paquets diffèrent : c'est un indice, pas une moyenne."""
    cumul = {}
    for semaine, (votes, bilan) in resultats.items():
        for carte, v in votes.items():
            c = cumul.setdefault(cle(carte), {"nom": carte, "semaines": [], "montree": 0, "facile": 0, "dure": 0})
            c["semaines"].append(semaine)
            c["montree"] += bilan["retenues"]
            c["facile"] += v["facile"]
            c["dure"] += v["dure"]
    revues = [c for c in cumul.values() if len(c["semaines"]) > 1]
    if not revues:
        return []
    lignes = ["## Cartes montrées plusieurs semaines", "",
              "Chaque semaine la comparait à d'autres cartes : la plus facile d'un paquet dur n'est pas forcément "
              "facile. Ce tableau ne compare pas au niveau des auteurs ; chaque semaine le fait plus haut.", "",
              "| Carte | Semaines | Montrée | La plus facile | La plus dure | Ce qu'on peut en dire |",
              "|---|---|---:|---:|---:|---|"]
    for c in sorted(revues, key=lambda c: cle(c["nom"])):
        lignes.append(f"| {c['nom']} | {', '.join(c['semaines'])} | {c['montree']} | {c['facile']} | {c['dure']} | "
                      f"{lecture(c['facile'], c['dure'], c['montree'], len(revues), minimum)} |")
    return lignes + [""]


def depouiller(exports, paquets, niveaux, imposees=None, minimum=MINIMUM):
    """exports : liste de (semaine, nom, octets). Rend le rapport Markdown."""
    resultats, lignes = {}, ["# Banc d'essai : dépouillement", ""]
    for semaine, nom, octets in exports:
        if semaine not in paquets:
            raise Refus(f"semaine {semaine} : aucun paquet de ce nom (connus : {', '.join(paquets)}).")
        if semaine in resultats:
            raise Refus(f"semaine {semaine} : donnée deux fois, ses votes compteraient double.")
        paquet = paquets[semaine]
        entetes, rangees = lire_csv(octets, nom)
        colonnes = trouver_colonnes(entetes, imposees or {}, nom)
        resultats[semaine] = compter(rangees, colonnes, paquet["cartes"], nom, niveaux)
        lignes += rapport_semaine(semaine, paquet, *resultats[semaine], niveaux, minimum,
                                  [e for i, e in enumerate(entetes) if i not in colonnes.values()])
    lignes += rapport_cumul(resultats, minimum)
    lignes += ["## Comment lire", "",
               f"- **Montrée** : le nombre de réponses retenues ; chaque réponse a vu tout le paquet.",
               f"- Une carte n'est dite facile ou dure qu'à partir de {minimum} réponses, et si l'écart entre ses deux "
               f"colonnes a moins de {RISQUE:.0%} de chances, pour tout le paquet, d'être dû au hasard.",
               "- Le formulaire ne reconnaît pas les personnes : quelqu'un qui vote deux fois compte deux fois.",
               "- Ceux qui répondent ont choisi de répondre : c'est l'avis des abonnés de la page, pas celui de tous les joueurs.", ""]
    return "\n".join(lignes)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--reponses", action="append", default=[], metavar="SEMAINE=FICHIER.csv",
                    help="l'export d'une semaine ; à répéter pour en lire plusieurs")
    ap.add_argument("--paquets", type=Path, default=PAQUETS, help="les cartes montrées chaque semaine (JSON)")
    ap.add_argument("--minimum", type=int, default=MINIMUM, help=f"réponses requises pour classer une carte (défaut {MINIMUM})")
    ap.add_argument("--sortie", type=Path, help="écrire le rapport dans ce fichier au lieu de l'afficher")
    ap.add_argument("--verifier-paquets", action="store_true", help="contrôler seulement que les paquets nomment des cartes du jeu")
    for question in QUESTIONS:
        ap.add_argument(f"--entete-{question}", metavar="INTITULÉ", help=f"intitulé exact de la question « {question} »")
    a = ap.parse_args(argv)
    try:
        paquets, niveaux = lire_paquets(a.paquets), lire_niveaux()
        defauts = verifier_paquets(paquets, niveaux)
        if defauts:
            raise Refus("paquets à corriger :\n  " + "\n  ".join(defauts))
        if a.verifier_paquets:
            print(f"{len(paquets)} paquet(s), toutes les cartes sont dans le jeu.")
            return 0
        if not a.reponses:
            raise Refus("aucun export : --reponses SEMAINE=FICHIER.csv")
        if a.minimum < 1:
            raise Refus("--minimum doit valoir au moins 1")
        exports = []
        for r in a.reponses:
            semaine, separateur, fichier = r.partition("=")
            if not separateur or not Path(fichier).is_file():
                raise Refus(f"--reponses {r} : attendu SEMAINE=FICHIER.csv, avec un fichier qui existe")
            exports.append((semaine.strip(), Path(fichier).name, Path(fichier).read_bytes()))
        rapport = depouiller(exports, paquets, niveaux,
                             {q: getattr(a, f"entete_{q}") for q in QUESTIONS}, a.minimum)
    except Refus as refus:
        print(f"REFUSÉ : {refus}", file=sys.stderr)
        return 1
    if a.sortie:
        a.sortie.write_text(rapport, encoding="utf-8", newline="\n")
        print(f"Rapport écrit : {a.sortie}")
    else:
        print(rapport)
    return 0


if __name__ == "__main__":
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(encoding="utf-8")
    sys.exit(main())
