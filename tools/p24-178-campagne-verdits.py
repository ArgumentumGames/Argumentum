#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Campagne de mutations de la garde des verdicts de banc (#458, P24-178).

Ce que la campagne prouve
-------------------------
La garde `tools/test_458-p24-178-verdicts.py` est verte sur le depot : cela ne
prouve pas qu'elle surveille quoi que ce soit. Une garde qui ne detecte rien
serait verte aussi. La campagne rejoue donc la garde sur un MIROIR du depot
dans lequel une seule chose est cassee, et exige que la garde ROUGISSE en
nommant sa cible.

Quatre familles de mutations :

1. LES BLOCS (36 : 9 par bloc P24-178). Le script d'un bloc -- `set -euo
   pipefail`, le lancement par `python -I -X utf8`, la lecture du verdict, le
   plancher, le plafond de sauts (retire ou relache), le controle du code de
   sortie, la lecture du compte de cas -- est casse dans le workflow du miroir,
   et la garde doit rougir.
2. L'INVENTAIRE (6). L'etat du miroir est casse : un banc appele disparait, un
   banc suivi n'est plus branche, une exemption devient perimee, une exemption
   orpheline, un script appele n'est pas nomme, un script nomme n'est plus
   appele. La garde doit rougir.
3. LA GARDE (7). Un controle de la garde est neutralise dans sa COPIE. La garde
   doit rougir quand meme : ses propres essais (joues sur des donnees mutatees)
   doivent voir le controle disparu. Un controle qu'on neutralise et qui
   laisse la garde verte est un controle decoratif.
4. LES COMBINAISONS (4 : une par bloc). DEUX mutations sont jouees ensemble : le
   plafond d'un bloc est RELACHE (0 -> 99) ET la BORNE qui plafonne la valeur de
   ce plafond est neutralisee dans la copie de la garde. La garde doit rougir
   malgre cela : c'est l'ESSAI du bloc (un banc qui joue le plancher et saute
   plus que le plafond) qui le voit. Cet essai montre que les deux detections
   sont INDEPENDANTES : ni la recipe ni l'essai ne peut disparaitre sans que
   l'autre reste.

Une mutation qui ne s'applique pas -- parce que la cible visait un etat que le
miroir ne presente pas -- est un ECHEC de la campagne, nomme comme tel : elle
ne peut pas etre comptee comme vue.

Le temoin -- aucune mutation -- doit rendre exit 0, aucune ligne ROUGE, et
exactement CONTROLES_ATTENDUS controles.

Std-lib seule, hors ligne, aucun artefact, aucun reseau. `git` sert a lister
les fichiers suivis du miroir. Sortie : 0 si toutes les mutations sont vues,
1 sinon.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
GARDE_REL = "tools/test_458-p24-178-verdicts.py"

# Le nombre de controles que la garde joue sur un miroir intact. Mesure du
# 2026-12-29 (P24-198) : 1 controle d'inventaire + 10 essais d'inventaire +
# 3 blocs x (1 recette + 8 lectures). Le huitieme essai est celui qui rend le
# plafond decisif (un banc qui joue le plancher et saute plus que le plafond).
# Le quatrieme bloc (P24-211, `accord-audience`) ajoute 9 controles :
# CONTROLES_ATTENDUS = 47.
CONTROLES_ATTENDUS = 47

RE_MARQUEUR = re.compile(r"^\s*#\s*P24-178-BLOCK\s+(\S+)\s*$")


class Anomalie(Exception):
    """Erreur de montage : rien n'a ete mesure."""


# ------------------------------------------------------------------ chargement

def charger_garde():
    """La garde du depot, chargee comme module (jamais executee)."""
    chemin = RACINE / GARDE_REL
    spec = importlib.util.spec_from_file_location("garde_p24_178", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------- le miroir

def lignes_bloc(texte, ident):
    """(debut, fin) des lignes du bloc `run:` qui porte le marqueur `ident`.

    Le marqueur est a la MEME indentation que le corps du bloc : le bloc s'etend
    donc jusqu'a la premiere ligne non vide moins indentee que lui (la cle du
    job suivant, a deux espaces).
    """
    lignes = texte.splitlines()
    for i, ln in enumerate(lignes):
        m = RE_MARQUEUR.match(ln)
        if not m or m.group(1) != ident:
            continue
        indent = len(ln) - len(ln.lstrip())
        fin = i + 1
        for j in range(i + 1, len(lignes)):
            if not lignes[j].strip():
                continue
            decalage = len(lignes[j]) - len(lignes[j].lstrip())
            if decalage < indent:
                break
            fin = j + 1
        return i, fin
    raise Anomalie("bloc %s : marqueur absent du workflow" % ident)


def muter_bloc(texte, ident, mutation):
    """Applique `mutation` (une fonction sur la liste des lignes du bloc)."""
    debut, fin = lignes_bloc(texte, ident)
    lignes = texte.splitlines()
    nouveaux = mutation(lignes[debut:fin])
    if nouveaux == lignes[debut:fin]:
        raise Anomalie("bloc %s : la mutation %s n'a rien change" % (ident, mutation.__name__))
    return "\n".join(lignes[:debut] + nouveaux + lignes[fin:]) + "\n"


def construire_miroir(garde, dest, mutations_blocs=None, mutations_garde=None):
    """Un miroir du depot : les workflows, la garde, et des fichiers vides.

    Les fichiers vides portent le NOM des bancs : la garde lit la liste des
    fichiers suivis par git et l'existence des bancs appeles. Un miroir sans
    ces fichiers serait rouge pour une raison etanche au defaut recherche.
    """
    mutations_blocs = mutations_blocs or {}
    mutations_garde = mutations_garde or []

    dossier_workflows = dest / ".github" / "workflows"
    dossier_workflows.mkdir(parents=True, exist_ok=True)
    (dest / "tools").mkdir(parents=True, exist_ok=True)

    for fichier in sorted((RACINE / ".github" / "workflows").iterdir()):
        if fichier.suffix not in (".yml", ".yaml"):
            continue
        texte = fichier.read_text(encoding="utf-8")
        for ident, mutation in mutations_blocs.items():
            if ident in texte:
                texte = muter_bloc(texte, ident, mutation)
        (dossier_workflows / fichier.name).write_text(texte, encoding="utf-8", newline="\n")

    # La garde, copiee (et parfois mutee)
    texte_garde = (RACINE / GARDE_REL).read_text(encoding="utf-8")
    for nom, remplacement in mutations_garde:
        if nom not in texte_garde:
            raise Anomalie("mutation de garde %r : motif absent" % nom)
        texte_garde = texte_garde.replace(nom, remplacement, 1)
    (dest / GARDE_REL).write_text(texte_garde, encoding="utf-8", newline="\n")

    # Les fichiers vides : tout `test_*.py` suivi, tout banc appele, tout script
    # nomme dans SCRIPTS_HORS_TEST.
    suivis = garde.fichiers_tests(RACINE)
    workflows = garde.lire_workflows(RACINE)
    appeles = garde.appels_par_banc(workflows)
    noms = set(suivis) | set(appeles) | set(garde.SCRIPTS_HORS_TEST)
    for nom in sorted(noms):
        chemin = dest / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        if not chemin.exists():
            chemin.write_text("", encoding="utf-8", newline="\n")

    # Un depot git, pour que `git ls-files` reponde comme dans le depot reel.
    subprocess.run(["git", "init", "-q", str(dest)], check=True)
    subprocess.run(["git", "-C", str(dest), "add", "-A"], check=True)
    return dest


# ------------------------------------------------------------------ mutations

def _retire(predicat):
    def mutation(lignes):
        restantes = [ln for ln in lignes if not predicat(ln)]
        if len(restantes) == len(lignes):
            raise Anomalie("mutation %s : aucune ligne ne correspond" % mutation.__name__)
        return restantes
    return mutation


def _remplace(predicat, nouveau):
    def mutation(lignes):
        trouve = False
        out = []
        for ln in lignes:
            if predicat(ln):
                if trouve:
                    raise Anomalie("mutation %s : deux lignes correspondent" % mutation.__name__)
                trouve = True
                out.append(nouveau)
            else:
                out.append(ln)
        if not trouve:
            raise Anomalie("mutation %s : aucune ligne ne correspond" % mutation.__name__)
        return out
    return mutation


def mutations_de_bloc():
    """Les huit mutations d'un bloc, et la cible que la garde doit nommer.

    La cible est un FRAGMENT de la ligne ROUGE que la garde doit produire.
    """
    mutations = [
        ("set-euo-retire",
         "la premiere ligne utile n'est pas `set -euo pipefail`",
         _retire(lambda ln: ln.strip() == "set -euo pipefail")),
        ("python-sans-options",
         "le banc n'est pas lance par `python -I -X utf8`",
         _remplace(lambda ln: "python -I -X utf8" in ln,
                   '          python "$BANC" > banc.log 2>&1 && rc=0 || rc=$?')),
        ("verdict-par-tail",
         "le verdict n'est pas lu par",
         _remplace(lambda ln: "VERDICT ILLISIBLE" in ln,
                   '          tail -n 1 banc.log >/dev/null')),
        ("plancher-retire",
         "aucun plancher de cas joues",
         _retire(lambda ln: "test $((cas - sautes)) -ge" in ln)),
        ("plafond-retire",
         "aucun plafond de sauts",
         _retire(lambda ln: 'test "$sautes" -le' in ln)),
        ("plafond-relache",
         "le plafond de sauts",
         _remplace(lambda ln: 'test "$sautes" -le' in ln,
                   '          test "$sautes" -le 99')),
        ("code-de-sortie-retire",
         "banc qui ecrit OK puis sort en 1",
         _retire(lambda ln: ln.strip() == "test $rc -eq 0")),
        ("plancher-neutralise",
         "banc vide",
         _remplace(lambda ln: "test $((cas - sautes)) -ge" in ln,
                   "          test $((cas - sautes)) -ge 0")),
        ("compte-de-cas-fige",
         "banc vide",
         _remplace(lambda ln: ln.strip().startswith("cas=$(grep"),
                   "          cas=999")),
    ]
    for nom, cible, fonction in mutations:
        fonction.__name__ = nom
    return mutations


# Les controles de la garde neutralises dans sa copie. Chaque motif est un
# fragment du texte source, remplace par un equivalent inerte. Le quatrieme
# champ est l'ESSAI de la garde qui doit voir le controle disparu : un controle
# neutralise et non vu par un essai est un controle decoratif.
MUTATIONS_GARDE = [
    ("G1 controle des bancs absents",
     """    absents = sorted(p for p in appeles if not (racine / p).is_file())
    if absents:
        problems.append(
            "banc(s) appele(s) par un workflow mais absent(s) du depot : " + ", ".join(absents)
        )""",
     "    absents = []",
     "banc appele absent du depot"),
    ("G2 controle des bancs non branches",
     """    non_branches = [p for p in fichiers if p not in appeles and p not in exemptions]
    if non_branches:
        problems.append(
            "%d test_*.py suivi(s) par git qu'AUCUN workflow ne joue et qui ne sont pas "
            "exempte(s) -- le brancher, ou l'exempter avec sa raison : %s"
            % (len(non_branches), ", ".join(non_branches))
        )""",
     "    non_branches = []",
     "banc test_*.py ajoute au depot sans workflow"),
    ("G3 controle des exemptions sans raison",
     """    sans_raison = sorted(p for p, raison in exemptions.items() if not raison.strip())
    if sans_raison:
        problems.append("exemption(s) sans raison : " + ", ".join(sans_raison))""",
     "    sans_raison = []",
     "exemption sans raison"),
    ("G4 controle des exemptions orphelines",
     """    orphelines = sorted(p for p in exemptions if p not in fichiers)
    if orphelines:
        problems.append(
            "exemption(s) d'un fichier qui n'est plus suivi par git -- la retirer : "
            + ", ".join(orphelines)
        )""",
     "    orphelines = []",
     "exemption d un fichier disparu du depot"),
    ("G5 controle des exemptions perimees",
     """    perimees = sorted(p for p in exemptions if p in appeles)
    if perimees:
        problems.append(
            "exemption(s) perimee(s) : desormais joue(s) par un workflow -- la retirer : "
            + ", ".join("%s (%s)" % (p, ", ".join(appels[p])) for p in perimees)
        )""",
     "    perimees = []",
     "exemption d un banc desormais joue"),
    ("G6 controle des scripts nommes trop nombreux",
     """    retires = sorted(set(hors_test) - appeles_hors_test)
    if retires:
        problems.append(
            "script(s) de SCRIPTS_HORS_TEST qu'aucun workflow n'appelle plus : " + ", ".join(retires)
        )""",
     "    retires = []",
     "script hors test_*.py retire d un workflow"),
    ("G7 controle des scripts appeles non nommes",
     """    nouveaux = sorted(appeles_hors_test - set(hors_test))
    if nouveaux:
        problems.append(
            "script(s) appele(s) par un workflow, hors test_*.py, et absents de "
            "SCRIPTS_HORS_TEST -- les y nommer : " + ", ".join(nouveaux)
        )""",
     "    nouveaux = []",
     "script appele hors test_*.py non nomme"),
]


# Les COMBINAISONS : deux mutations jouees ENSEMBLE. Le quatrieme champ est le
# fragment que la ligne ROUGE doit nommer. Ici, la BORNE qui plafonne la valeur
# du plafond de sauts est neutralisee dans la copie de la garde ; le plafond du
# bloc est RELACHE ; l'ESSAI du bloc doit le voir encore. Un essai qui ne voit
# rien une fois la borne retiree est decoratif.
COMBINAISONS = [
    ("borne-relachee",
     "        if valeur_plafond > PLAFOND_MAX:",
     "        if valeur_plafond > 99:",
     "un banc qui saute plus que le plafond doit rougir le bloc"),
]


# ------------------------------------------------------------------ inventaire

def _step(chemin_banc):
    """Un job de workflow qui joue un banc, ecrit comme le fait le depot.

    La forme compte : la garde lit les items `run:` ; une ligne `- run:` n'en
    est pas un (le `-` precede la cle).
    """
    return (
        "\n  p24-178-essai-campagne:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - name: essai de la campagne\n"
        "        run: python -I %s\n" % chemin_banc
    )


def mutations_inventaire(garde):
    """Les six mutations d'etat du miroir, et la cible nommee par la garde.

    Chaque action mute le miroir DEJA construit, puis VERIFIE que l'etat a
    bien changé : une mutation qui ne s'applique pas est un echec nomme, jamais
    une vue.
    """
    suivis = garde.fichiers_tests(RACINE)
    workflows = garde.lire_workflows(RACINE)
    appeles = garde.appels_par_banc(workflows)

    joues = [p for p in sorted(appeles)
             if garde.RE_FICHIER_TEST.search(p) and p != GARDE_REL]

    def appel_en_ligne_seule(candidats):
        """Le premier candidat joue par un SEUL workflow, sur un `run:` en ligne.

        Un banc joue par un seul workflow peut etre retire de ce workflow ; il
        faut aussi que l'appel soit une ligne `run:` (la forme du depot), pour
        que la ligne retiree soit la seule qui le joue.
        """
        for candidat in candidats:
            if len(appeles[candidat]) != 1:
                continue
            for texte in garde.lire_workflows(RACINE).values():
                for ln in texte.splitlines():
                    if candidat in ln and ln.strip().startswith("run:"):
                        return candidat
        return None

    uniques = [appel_en_ligne_seule(joues)]
    uniques = [c for c in uniques if c]
    hors_test = [c for c in [appel_en_ligne_seule(
        [p for p in sorted(appeles) if not garde.RE_FICHIER_TEST.search(p)])] if c]

    def etat(miroir):
        w = garde.lire_workflows(miroir)
        return garde.appels_par_banc(w), set(garde.fichiers_tests(miroir))

    def exempter(miroir, cible):
        """Ajoute `cible` a la table EXEMPTIONS de la COPIE de la garde.

        Les mutations A3 et A4 fabriquent leur exemption au lieu d'en prendre
        une dans la table du depot : la table se vide a mesure que les bancs
        sont branches, et une campagne qui en exigeait deux tombait en erreur
        de liste le jour ou il n'en restait qu'une.
        """
        copie = miroir / GARDE_REL
        texte = copie.read_text(encoding="utf-8")
        if texte.count("\nEXEMPTIONS = {\n") != 1:
            raise Anomalie("la table EXEMPTIONS de la garde n'a pas la forme attendue")
        copie.write_text(
            texte.replace("\nEXEMPTIONS = {\n",
                          '\nEXEMPTIONS = {\n    "%s": "exemption fabriquee",\n' % cible),
            encoding="utf-8", newline="\n")

    actions = []

    # A1 : un banc appele disparait du miroir
    def a1(miroir):
        cible = joues[0]
        (miroir / cible).unlink()
        appels_apres, _ = etat(miroir)
        if cible not in appels_apres or (miroir / cible).is_file():
            raise Anomalie("A1 : le banc appele n'a pas disparu du miroir")
        return cible
    actions.append(("banc appele absent du depot", a1))

    # A2 : un banc suivi n'est plus branche
    def a2(miroir):
        cible = uniques[0]
        for nom in sorted((miroir / ".github" / "workflows").iterdir()):
            texte = nom.read_text(encoding="utf-8")
            lignes = texte.splitlines()
            out = []
            change = False
            for ln in lignes:
                if not change and cible in ln and ln.strip().startswith("run:"):
                    change = True
                    continue
                out.append(ln)
            if change:
                nom.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
                break
        else:
            raise Anomalie("A2 : aucun `run:` ne joue %s" % cible)
        appels_apres, fichiers_apres = etat(miroir)
        if cible in appels_apres or cible not in fichiers_apres:
            raise Anomalie("A2 : %s est encore joue, ou n'est plus suivi" % cible)
        return cible
    actions.append(("banc suivi non branche", a2))

    # A3 : une exemption perimee (elle couvre un banc qu'un workflow joue)
    def a3(miroir):
        cible = joues[0]
        exempter(miroir, cible)
        appels_apres, _ = etat(miroir)
        if cible not in appels_apres:
            raise Anomalie("A3 : %s n'est pas joue" % cible)
        return cible
    actions.append(("exemption perimee", a3))

    # A4 : une exemption orpheline (elle couvre un fichier que git ne suit pas)
    def a4(miroir):
        cible = "tools/test_zzz-p24-178-orpheline.py"
        exempter(miroir, cible)
        _, fichiers_apres = etat(miroir)
        if cible in fichiers_apres:
            raise Anomalie("A4 : %s est suivi par git" % cible)
        return cible
    actions.append(("exemption orpheline", a4))

    # A5 : un script appele n'est pas nomme dans SCRIPTS_HORS_TEST
    def a5(miroir):
        cible = "tools/zzz-p24-178-nouveau.py"
        (miroir / cible).write_text("", encoding="utf-8", newline="\n")
        nom = miroir / ".github" / "workflows" / "python-tools-tests.yml"
        nom.write_text(nom.read_text(encoding="utf-8") + _step(cible), encoding="utf-8",
                       newline="\n")
        appels_apres, _ = etat(miroir)
        if cible not in appels_apres:
            raise Anomalie("A5 : %s n'est pas joue" % cible)
        return cible
    actions.append(("script appele non nomme", a5))

    # A6 : un script nomme n'est plus appele
    def a6(miroir):
        cible = hors_test[0]
        for nom in sorted((miroir / ".github" / "workflows").iterdir()):
            texte = nom.read_text(encoding="utf-8")
            lignes = texte.splitlines()
            out = []
            change = False
            for ln in lignes:
                if not change and cible in ln and ln.strip().startswith("run:"):
                    change = True
                    continue
                out.append(ln)
            if change:
                nom.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
                break
        else:
            raise Anomalie("A6 : aucun `run:` ne joue %s" % cible)
        appels_apres, _ = etat(miroir)
        if cible in appels_apres:
            raise Anomalie("A6 : %s est encore joue" % cible)
        return cible
    actions.append(("script nomme non appele", a6))

    return actions


# ------------------------------------------------------------------------ run

def jouer_garde(miroir):
    """Joue la garde du miroir ; rend (code, lignes de sortie)."""
    proc = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(miroir / GARDE_REL)],
        cwd=str(miroir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, ((proc.stdout or "") + (proc.stderr or "")).splitlines()


def ligne_bilan(lignes):
    for ln in lignes:
        if ln.startswith("BANC : "):
            return ln
    return ""


def controler_sortie(code, lignes, cible, attendu_rouge=True):
    """La garde a-t-elle vu le defaut, en nommant la cible ?

    Rend (vu, lignes ROUGE, ligne du bilan, premiere ligne ROUGE).
    """
    rouges = [ln for ln in lignes if ln.startswith("[ROUGE]")]
    bilan = ligne_bilan(lignes)
    if not attendu_rouge:
        return (code == 0 and not rouges), rouges, bilan, ""
    if code == 0 or not rouges:
        return False, rouges, bilan, ""
    nomme = any(cible in ln for ln in rouges)
    return nomme, rouges, bilan, rouges[0]


def main(argv=None):
    parseur = argparse.ArgumentParser(description="Campagne de mutations de la garde (P24-178)")
    parseur.add_argument("--liste", action="store_true", help="liste les mutations sans les jouer")
    args = parseur.parse_args(argv)

    garde = charger_garde()
    blocs = list(garde.BLOCS_ATTENDUS)

    if args.liste:
        for ident in blocs:
            for nom, cible, _ in mutations_de_bloc():
                print("bloc %-14s %-26s %s" % (ident, nom, cible))
        for libelle, _, _, essai in MUTATIONS_GARDE:
            print("garde %-42s essai attendu : %s" % (libelle, essai))
        return 0

    total = 0
    vues = 0
    echecs = []

    def joue(libelle, cible, miroir, attendu_rouge=True):
        nonlocal total, vues
        total += 1
        code, lignes = jouer_garde(miroir)
        ok, rouges, bilan, tueur = controler_sortie(code, lignes, cible, attendu_rouge)
        if ok:
            vues += 1
            print("[VERT] %-52s %s" % (libelle, bilan))
            if tueur:
                print("        tueur : %s" % tueur[:150])
        else:
            echecs.append(libelle)
            print("[ROUGE] %-52s %s" % (libelle, bilan))
            for ln in rouges[:4]:
                print("        | %s" % ln)

    with tempfile.TemporaryDirectory(prefix="p24-178-campagne-") as brut:
        # --- le temoin : le miroir intact doit etre VERT, et jouer exactement
        # le nombre de controles attendu.
        temoin = construire_miroir(garde, Path(brut) / "temoin")
        code, lignes = jouer_garde(temoin)
        bilan = ligne_bilan(lignes)
        rouges = [ln for ln in lignes if ln.startswith("[ROUGE]")]
        total += 1
        if code != 0 or rouges:
            print("[ROUGE] temoin : le miroir intact n'est pas vert (code %d)" % code)
            for ln in rouges[:6]:
                print("        | %s" % ln)
            echecs.append("temoin")
        elif ("%d controles joues" % CONTROLES_ATTENDUS) not in bilan:
            print("[ROUGE] temoin : %s (attendu %d controles)" % (bilan, CONTROLES_ATTENDUS))
            echecs.append("temoin : nombre de controles")
        else:
            vues += 1
            print("[VERT] %-52s %s" % ("temoin", bilan))

        # --- 1. les blocs
        for ident in blocs:
            for nom, cible, mutation in mutations_de_bloc():
                with tempfile.TemporaryDirectory(prefix="p24-178-campagne-") as sous:
                    miroir = construire_miroir(
                        garde, Path(sous) / "m",
                        mutations_blocs={ident: mutation},
                    )
                    joue("bloc %s / %s" % (ident, nom), cible, miroir)

        # --- 2. l'inventaire (l'etat du miroir)
        for libelle, action in mutations_inventaire(garde):
            with tempfile.TemporaryDirectory(prefix="p24-178-campagne-") as sous:
                miroir = construire_miroir(garde, Path(sous) / "m")
                try:
                    cible = action(miroir)
                except Anomalie as exc:
                    total += 1
                    echecs.append("inventaire / %s" % libelle)
                    print("[ROUGE] %-52s MUTATION NON APPLIQUEE : %s" % (libelle, exc))
                    continue
                joue("inventaire / %s" % libelle, cible, miroir)

        # --- 3. la garde (un controle neutralise dans sa copie)
        for libelle, motif, remplacement, essai in MUTATIONS_GARDE:
            with tempfile.TemporaryDirectory(prefix="p24-178-campagne-") as sous:
                miroir = construire_miroir(
                    garde, Path(sous) / "m",
                    mutations_garde=[(motif, remplacement)],
                )
                joue("garde / %s" % libelle, essai, miroir)

        # --- 4. les combinaisons (deux mutations jouees ensemble)
        for ident in blocs:
            for nom_bloc, _cible, mutation in mutations_de_bloc():
                if nom_bloc != "plafond-relache":
                    continue
                for nom_garde, motif, remplacement, essai in COMBINAISONS:
                    with tempfile.TemporaryDirectory(prefix="p24-178-campagne-") as sous:
                        miroir = construire_miroir(
                            garde, Path(sous) / "m",
                            mutations_blocs={ident: mutation},
                            mutations_garde=[(motif, remplacement)],
                        )
                        joue("bloc %s / %s + %s" % (ident, nom_bloc, nom_garde),
                             essai, miroir)

    print("CAMPAGNE : %d mutations jouees, %d vues, %d non vues" % (total, vues, len(echecs)))
    for libelle in echecs:
        print("  NON VUE : %s" % libelle)
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
