#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde des verdicts de banc des workflows (#458, P24-178).

Ce que ce banc regarde
----------------------
1. L'INVENTAIRE, nominal. Il porte sur tous les workflows de `.github/workflows/` (un banc
   joue par `w289-pose-liste.yml` ou `web2-windows-benches.yml` est joue) :
   a. chaque banc qu'un workflow appelle existe dans le depot ;
   b. chaque fichier `test_*.py` suivi par git est appele par un workflow, ou figure dans
      EXEMPTIONS, avec ce qui se mesure de lui ;
   c. chaque exemption est encore vraie : son fichier est suivi, et aucun workflow ne le joue ;
   d. les scripts appeles dont le nom n'est pas `test_*.py` sont nommes un a un dans
      SCRIPTS_HORS_TEST.
   Un banc retire d'un workflow, un banc ajoute au depot sans etre branche, une exemption vide
   ou perimee : chacun rougit, et est nomme.
2. LA RECETTE : les trois blocs designates (marques `# P24-178-BLOCK <id>`) doivent declarer
   `set -euo pipefail`, lancer le banc par `python -I -X utf8`, lire le verdict par
   `grep -E '^OK( \\(skipped=[0-9]+\\))?$'`, plafonner les sauts et plancher les cas joues
   (`cas - sautes`). Le plafond est BORNE : sa valeur ne peut pas depasser PLAFOND_MAX
   (P24-198, #1460) -- la garde eprouvait sa presence, pas sa valeur.
3. LES ESSAIS DES BLOCS : chaque bloc est rejoue huit fois sur un banc de substitution --
   temoin (VERT attendu), puis banc qui echoue, banc vide, banc retire, banc qui ecrit `OK`
   puis sort en 1, banc qui ecrit `FAILED` puis sort en 0, banc tout en sautes, banc qui
   joue le plancher et saute plus que le plafond (ROUGE attendu). Un bloc deja rouge ne
   prouve rien : le temoin passe avant, et s'il est rouge les sept essais qui suivent sont
   declares NON PROUVES.
4. LES ESSAIS DE L'INVENTAIRE : le controle est rejoue sur des donnees mutees une a une
   (un banc retire, un banc ajoute, une exemption vide, une exemption sans raison,
   une exemption perimee, une exemption orpheline, un script appele non nomme, une
   racine absente). Un controle que l'on neutralise et qui reste vert ne prouve rien.

Les essais rejouent le script DU BLOC, tire du workflow, verbatim : seule la copie du
banc est substituee, dans un repertoire de travail a part. La recette ne peut donc pas
diverger du bloc qu'elle surveille.

Std-lib seule, hors ligne, aucun artefact, aucun reseau ; git pour lire la liste des
fichiers suivis. Sortie : 0 si tout est vert, 1 sinon. Un montage impossible (bash,
python ou git introuvable) est un rouge nomme : rien n'a ete mesure.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WORKFLOWS_RELPATH = ".github/workflows"

# Les trois blocs dont la recette est imposee (grain P24-178, #458). Chacun porte un
# marqueur `# P24-178-BLOCK <id>` DANS son script : le marqueur est donc relu par le
# workflow lui-meme, qui ne le voit pas.
BLOCS_ATTENDUS = ("mailchimp", "package-names", "insert-97")

MARQUEUR = "# P24-178-BLOCK "

# Le verdict, lu comme ai-01 l'a demande : une ligne qui est exactement `OK` ou
# `OK (skipped=N)`. Pas `tail -n 1` : le banc d'insertion ecrit ses temoins APRES le
# verdict, un `tail` lirait une autre ligne.
VERDICT_SOUTENU = "^OK( \\(skipped=[0-9]+\\))?$"

RE_BANC = re.compile(r"(?<![\w./-])(tools/[\w][\w./-]*\.py)")

# Le plafond de sauts est BORNE (P24-198, #1460). Mesure du 2026-12-29 : les trois blocs
# du depot plafonnent a 0, 0 et 2 -- le seul qui tolere des sauts est le banc mailchimp,
# dont les deux cas de compilation 2sxc ne sont pas joues sans le binaire. Un bloc qui
# tolere plus de deux sauts ne controle plus ses cas, et la garde ne le voyait pas : elle
# eprouvait la PRESENCE du plafond, pas sa VALEUR (point P3 de web2 sur #2769, 29/12 :
# les mutations `plafond 0 -> 99` et `plafond 2 -> 99` laissaient la garde verte).
PLAFOND_MAX = 2
RE_FICHIER_TEST = re.compile(r"(^|/)test_[^/]*\.py$")
RE_PLANCHER = re.compile(r"^\s*test \$\(\(cas - sautes\)\) -ge ([0-9]+)\s*$", re.M)
RE_PLAFOND = re.compile(r'^\s*test "\$sautes" -le ([0-9]+)\s*$', re.M)
RE_TEMOIN = re.compile(r"-ge\s+([0-9]+)")

# Les bancs `test_*.py` du depot qu'AUCUN workflow ne joue. Mesure du 2026-12-28 : sur
# `origin/master` (`ff1ae137`), 71 fichiers `test_*.py` suivis par git, tous sous tools/ ; 60 joues
# par un workflow ; ces 11-ci non. Sur la branche du grain (le garde s'y ajoute), 72 suivis,
# 61 joues, 11 exemptes.
# Mesure du 2026-12-29, sur `origin/master` (`0a24a16b`) : 72 suivis, 61 joues, 11 exemptes. Sur
# la branche du grain P24-179 (#2472 : les quatre bancs de la boutique sont joues en CI), 72 suivis,
# 65 joues, 7 exemptes : les exemptions de W2-100, W2-104, W2-108 et W2-109 tombent -- la garde les
# avait nommees perimees (un workflow les joue desormais).
# Mesure du 2026-12-29 (P24-199), sur la branche qui publie le contrat des mnemoniques :
# 72 suivis, 62 joues, 10 exemptes -- le contrat `tools/test_mnemonics_to_latin.py` est
# devenu joue par un workflow, son exemption a donc ete retiree (la garde l'avait nomme
# comme perimee avant qu'on la retire).
# Mesure du 2026-12-29, sur l'arbre fusionne (master `128fa0a0` + P24-199) : 72 suivis,
# 66 joues, 6 exemptes -- aux 61 joues de `0a24a16b` s'ajoutent les quatre bancs de la
# boutique (P24-179) et le contrat des mnemoniques (P24-199) ; 11 - 5 exemptions restent.
# Mesure du 2026-12-29, sur le second arbre fusionne (master `5d6c0cc7` + P24-199) : 74 suivis,
# 67 joues, 7 exemptes -- deux bancs `test_*.py` de plus depuis `128fa0a0` : celui des guillemets
# (#2778) est joue par un workflow, celui des types de W2-70 (#2767) reste exempt ; la garde y
# joue 38 controles (trois de plus : le plancher et le plafond de sauts de chaque bloc).
# Mesure du 2026-12-30, sur la branche du census P23-104 (#2607) : 75 test_*.py suivis,
# 67 joues, 8 exemptes -- le banc du census module -> vue s'ajoute, non joue en CI
# (le jeton de ce siege n'a pas la portee `workflow`) ; la garde y joue 38 controles.
# Mesure du 2026-12-31, sur l'arbre fusionne (master `16b4aabd` + W2-115 #2820) : 77 suivis,
# 68 joues, 9 exemptes -- le banc des vues servies de P23-104 (W2-115) s'ajoute aux 8 exemptions
# de `16b4aabd` (mesure le meme jour : 76 suivis, 68 joues, 8 exemptes) ; la garde y joue
# 38 controles.
# Aucun d'eux ne donne une raison de son absence, ni dans son en-tete ni dans une fiche : ils
# n'ont pas ete branchees a leur livraison, et les brancher est un autre grain (ai-01,
# relecture du 28/12). Cette garde n'invente pas la raison ; elle nomme le banc et ce qui se
# lit de lui. Le jour ou un workflow appelle l'un d'eux, l'exemption devient fausse et la
# garde rougit : il faut alors la retirer.
EXEMPTIONS = {
    "tools/dnn-visual-diff/test_visual_diff.py":
        "banc de l'outil dnn-visual-diff ; importe Pillow (`from PIL import Image`) et le module "
        "voisin `visual_diff` : pas un banc std-lib autonome",
    "tools/test_2173-fr-prefix-links.py":
        "contrat hors ligne, std-lib, de tools/2173-fr-prefix-links.py (#2173, P24-75) ; pas un "
        "banc unittest : il n'ecrit ni `Ran N tests` ni verdict, son verdict est son code de sortie",
    "tools/test_2173-http-https-probe.py":
        "contrat hors ligne (unittest) de la sonde HTTP de #2173 (P24-82)",
    "tools/test_2607-p23-104-vues-servees.py":
        "banc (unittest, std-lib) de l'outil des vues servies de P23-104 (W2-115, #2607) : "
        "Windows seulement -- attributs Win32 et jonctions NTFS, qu'un runner Linux ne peut "
        "jouer ; deux de ses cas (le temoin du lien symbolique reel) sautent sur un poste "
        "sans droit de creer un lien symbolique, avec leur raison ; le brancher au workflow "
        "des bancs Windows est le grain de la lane de coordination (web2 ne pousse pas "
        "`.github/workflows/**`)",
    "tools/test_2642-w299-sendmail-service.py":
        "contrat hors ligne (unittest) du service de journal de SendMail.cs (W2-99, #2642)",
    "tools/test_2652-w2-118-visites-site.py":
        "banc hors ligne (unittest, std-lib) de tools/2652-w2-118-visites-site.py (W2-118, #2652) : "
        "il mesure la regle de lecture des journaux W3C sur des journaux SYNTHETIQUES -- aucun "
        "journal reel, aucun reseau, aucun fichier servi -- et joue 46 mutants de cette regle ; "
        "le brancher dans un workflow est le grain de la lane de coordination (web2 ne peut pas "
        "pousser .github/workflows/**)",
    "tools/test_1460-lancements-enfants-utf8.py":
        "contrat (unittest, std-lib + git, trois enfants) des lancements de l'interprete : chacun dit "
        "`-X utf8`, et la lecture dit son encodage (#1460, P24-202) ; non joue en CI a ce jour, le "
        "cablage est le geste d'ai-01 -- commande : python -I -X utf8 "
        "tools/test_1460-lancements-enfants-utf8.py",
    "tools/test_986-virtues-cadrage-recount.py":
        "contrat (unittest, std-lib + git) de tools/986-virtues-cadrage-recount.py",
    "tools/test_validate_taxonomy_annotations.py":
        "contrat (unittest, std-lib) de validate_taxonomy_annotations.py (#518)",
    "tools/test_2607-p23-104-census-module-vue.py":
        "banc du census module -> vue du site 2sxc servi (P23-104, #2607) : std-lib seule, "
        "hors ligne, aucune base, aucun reseau, aucune ecriture ; il lit le releve commite "
        "(docs/dnn/releve-2607-census-module-vue-2026-12-30/) et joue 17 controles de "
        "l'outil tools/2607-p23-104-census-module-vue.py, plus une campagne de 20 mutants "
        "jouee sur une COPIE EN MEMOIRE de l'outil (le fichier du depot n'est jamais "
        "ecrit). Non joue en CI a ce jour : le cablage est un autre grain -- le jeton de ce "
        "siege n'a pas la portee `workflow` (Q-WORKFLOW-SCOPE, 24/12) ; la commande du job "
        "est dans la fiche docs/dnn/2607-p23-104-census-module-vue-2026-12-30.md",
}

# Les scripts appeles par un workflow -- dans un item `run:` -- dont le nom n'est pas
# `test_*.py` (mesure du 2026-12-28 : 18). La regle 1b ne les voit pas : ils sont donc nommes
# un a un. Un script de cette liste qu'aucun workflow n'appelle plus, ou un script appele hors
# `test_*.py` qui n'y est pas, rougit. Un chemin cite dans un filtre `paths:` du declencheur
# d'un workflow n'est pas un appel : il ne figure pas ici.
SCRIPTS_HORS_TEST = (
    "tools/131-p23-66-origines-csp.py",
    "tools/131-w238-mindmap-links.py",
    "tools/134-p24-150-espaces-insecables.py",
    "tools/135-p23-72-create-link-entities.py",
    "tools/2173-w242-mutant-campaign.py",
    "tools/2455-mindmap-links-vs-csv.py",
    "tools/2457-p23-69-app60-schema.py",
    "tools/2471-p23-97-news-creation.py",
    "tools/2495-six-pages-fr-check.py",
    "tools/2539-crosslink-obstructions-check.py",
    "tools/2581-p24-147-compte-cles-base.py",
    "tools/2585-theme-example-text-guard.py",
    "tools/2586-seo-sondes.py",
    "tools/2616-owl-seealso-vs-csv.py",
    "tools/2634-w278-liens-owl.py",
    "tools/458-eav-translate.py",
    "tools/large-blob-guard.py",
    "tools/p24-178-campagne-verdits.py",
    "tools/pin-arabic-fonts.py",
)

BANC_FICTIF = "tools/test_zzz-p24-178-ajoute-par-essai.py"


class Anomalie(Exception):
    """Erreur de montage (fichier absent, bash introuvable) : rien n'a ete mesure."""


# ---------------------------------------------------------------- lecture du workflow

def parse_workflow(texte):
    """Retourne (items, blocs).

    items : liste de ("bloc", script) et ("ligne", commande) -- tout ce qui est reellement
            execute par le workflow, commentaires exclus.
    blocs : {identifiant: script} pour les blocs qui portent un marqueur P24-178.
    """
    lignes = texte.splitlines()
    items = []
    i = 0
    while i < len(lignes):
        m = re.match(r"^(\s*)run:\s*(.*)$", lignes[i])
        if not m:
            i += 1
            continue
        indent = len(m.group(1))
        reste = m.group(2).strip()
        if reste in ("|", "|-", "|+", ">", ">-"):
            corps = []
            indent_corps = None
            j = i + 1
            while j < len(lignes):
                ln = lignes[j]
                if not ln.strip():
                    corps.append("")
                    j += 1
                    continue
                decalage = len(ln) - len(ln.lstrip(" "))
                if decalage <= indent:
                    break
                if indent_corps is None:
                    indent_corps = decalage
                corps.append(ln[indent_corps:])
                j += 1
            items.append(("bloc", "\n".join(corps)))
            i = j
            continue
        if reste:
            items.append(("ligne", reste))
        i += 1

    blocs = {}
    for nature, texte_item in items:
        if nature != "bloc":
            continue
        for ln in texte_item.splitlines():
            s = ln.strip()
            if s.startswith(MARQUEUR):
                blocs[s[len(MARQUEUR):].strip()] = texte_item
    return items, blocs


def bancs_appeles(items):
    """Les chemins de banc appeles par un workflow, commentaires exclus."""
    trouves = set()
    for nature, texte_item in items:
        for ln in texte_item.splitlines():
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            for m in RE_BANC.finditer(s):
                trouves.add(m.group(1))
    return sorted(trouves)


def lire_workflows(racine):
    """{nom: texte} de chaque workflow du depot."""
    dossier = racine / WORKFLOWS_RELPATH
    if not dossier.is_dir():
        raise Anomalie("dossier %s absent : aucun workflow lu" % WORKFLOWS_RELPATH)
    textes = {}
    for fichier in sorted(dossier.iterdir()):
        if fichier.is_file() and fichier.suffix in (".yml", ".yaml"):
            textes[fichier.name] = fichier.read_text(encoding="utf-8")
    if not textes:
        raise Anomalie("aucun workflow dans %s" % WORKFLOWS_RELPATH)
    return textes


def appels_par_banc(workflows):
    """{chemin de banc: [workflows qui l'appellent]}.

    Items `run:` seulement : un chemin cite dans un filtre `paths:` du declencheur n'est
    pas un banc joue.
    """
    trouves = {}
    for nom, texte in sorted(workflows.items()):
        items, _ = parse_workflow(texte)
        for chemin in bancs_appeles(items):
            trouves.setdefault(chemin, []).append(nom)
    return trouves


def blocs_marques(workflows):
    """({identifiant: script}, [identifiants ports par deux blocs ou plus])."""
    blocs = {}
    doubles = []
    for nom, texte in sorted(workflows.items()):
        _, marques = parse_workflow(texte)
        for ident, script in marques.items():
            if ident in blocs:
                doubles.append(ident)
            else:
                blocs[ident] = script
    return blocs, sorted(set(doubles))


def fichiers_tests(racine):
    """Les fichiers `test_*.py` SUIVIS par git.

    Le depot, pas le disque : un fichier de travail non suivi n'est pas un banc du depot, et
    une copie de travail (un worktree sous .tmp/, par exemple) n'est pas un banc a part.
    """
    try:
        proc = subprocess.run(["git", "-C", str(racine), "ls-files", "-z"], capture_output=True)
    except OSError as exc:
        raise Anomalie("git introuvable (%s) : l'inventaire des test_*.py n'a pas ete lu" % exc)
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise Anomalie(
            "git ls-files a echoue dans %s : l'inventaire des test_*.py n'a pas ete lu (%s)"
            % (racine, message[-1] if message else "code %d" % proc.returncode)
        )
    noms = proc.stdout.decode("utf-8", "replace").split("\0")
    return sorted(n for n in noms if n and RE_FICHIER_TEST.search(n))


# ---------------------------------------------------------------------- controles

def controle_inventaire(racine, fichiers, appels, exemptions, hors_test):
    """Les problemes d'inventaire, nommes (liste vide = vert).

    Fonction pure de ses arguments : les essais de l'inventaire la rejouent sur des copies
    mutees des donnees.
    """
    problems = []
    appeles = set(appels)
    absents = sorted(p for p in appeles if not (racine / p).is_file())
    if absents:
        problems.append(
            "banc(s) appele(s) par un workflow mais absent(s) du depot : " + ", ".join(absents)
        )
    non_branches = [p for p in fichiers if p not in appeles and p not in exemptions]
    if non_branches:
        problems.append(
            "%d test_*.py suivi(s) par git qu'AUCUN workflow ne joue et qui ne sont pas "
            "exempte(s) -- le brancher, ou l'exempter avec sa raison : %s"
            % (len(non_branches), ", ".join(non_branches))
        )
    sans_raison = sorted(p for p, raison in exemptions.items() if not raison.strip())
    if sans_raison:
        problems.append("exemption(s) sans raison : " + ", ".join(sans_raison))
    orphelines = sorted(p for p in exemptions if p not in fichiers)
    if orphelines:
        problems.append(
            "exemption(s) d'un fichier qui n'est plus suivi par git -- la retirer : "
            + ", ".join(orphelines)
        )
    perimees = sorted(p for p in exemptions if p in appeles)
    if perimees:
        problems.append(
            "exemption(s) perimee(s) : desormais joue(s) par un workflow -- la retirer : "
            + ", ".join("%s (%s)" % (p, ", ".join(appels[p])) for p in perimees)
        )
    appeles_hors_test = {p for p in appeles if not RE_FICHIER_TEST.search(p)}
    retires = sorted(set(hors_test) - appeles_hors_test)
    if retires:
        problems.append(
            "script(s) de SCRIPTS_HORS_TEST qu'aucun workflow n'appelle plus : " + ", ".join(retires)
        )
    nouveaux = sorted(appeles_hors_test - set(hors_test))
    if nouveaux:
        problems.append(
            "script(s) appele(s) par un workflow, hors test_*.py, et absents de "
            "SCRIPTS_HORS_TEST -- les y nommer : " + ", ".join(nouveaux)
        )
    return problems


def controle_recette(script):
    """La recette imposee au bloc, et son banc : (problems, plancher, nom du banc)."""
    problems = []
    utiles = [
        ln.strip()
        for ln in script.splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    if not utiles or utiles[0] != "set -euo pipefail":
        problems.append("la premiere ligne utile n'est pas `set -euo pipefail`")
    if not re.search(r"python\s+-I\s+-X\s+utf8", script):
        problems.append("le banc n'est pas lance par `python -I -X utf8`")
    if "grep -E" not in script or VERDICT_SOUTENU not in script:
        problems.append("le verdict n'est pas lu par `grep -E '%s'`" % VERDICT_SOUTENU)
    plancher = RE_PLANCHER.search(script)
    if not plancher:
        problems.append("aucun plancher de cas joues (`test $((cas - sautes)) -ge N`)")
    plafond = RE_PLAFOND.search(script)
    if not plafond:
        problems.append("aucun plafond de sauts (`test \"$sautes\" -le N`)")
    else:
        # Le PLAFOND est borne : sa VALEUR, pas seulement sa presence.
        valeur_plafond = int(plafond.group(1))
        if valeur_plafond > PLAFOND_MAX:
            problems.append("le plafond de sauts %d depasse le maximum admis (%d) : "
                            "un bloc qui tolere autant de sauts ne controle plus ses cas"
                            % (valeur_plafond, PLAFOND_MAX))
    banc = RE_BANC.search(script)
    if not banc:
        problems.append("aucun banc nomme dans le bloc")
    # Les essais jouent meme quand la recette est fautive : ils montrent alors ce que le bloc
    # fait. Le nombre de cas du temoin est le premier plancher `-ge N` du bloc, tel qu'ecrit.
    temoin = RE_TEMOIN.search(script)
    return (problems, int(temoin.group(1)) if temoin else 1,
            banc.group(1) if banc else None)


# -------------------------------------------------------------------------- essais

def essais_inventaire(racine, fichiers, appels, exemptions, hors_test):
    """Le controle d'inventaire rejoue sur des donnees mutees une a une.

    Rend [(libelle, conforme, detail)], le temoin en tete. Chaque essai exige que le
    probleme attendu NOMME la cible : un rouge pour une autre raison n'est pas une vue.
    """
    def controle(**mutable):
        arguments = dict(racine=racine, fichiers=fichiers, appels=appels,
                         exemptions=exemptions, hors_test=hors_test)
        arguments.update(mutable)
        return controle_inventaire(**arguments)

    def vu(problems, cible):
        return any(cible in p for p in problems)

    temoin = controle()
    resultats = [("temoin", "conforme" if not temoin else "non conforme", " ; ".join(temoin))]

    def ajoute(libelle, problems, cible):
        resultats.append((libelle, "vu" if vu(problems, cible) else "NON VU", " ; ".join(problems)))

    joues_test = sorted(p for p in appels if RE_FICHIER_TEST.search(p))
    if not joues_test:
        raise Anomalie(
            "aucun banc test_*.py n'est appele par un workflow : les essais de l'inventaire "
            "n'ont pas de cible"
        )
    cible = joues_test[0]
    appele = sorted(appels)[0]

    # un banc test_*.py que plus aucun workflow n'appelle
    retire = dict(appels)
    retire.pop(cible)
    ajoute("banc test_*.py retire d un workflow", controle(appels=retire), cible)

    # un script de la liste nominale que plus aucun workflow n'appelle
    cible_hors = sorted(set(hors_test) & set(appels))
    if cible_hors:
        retire = dict(appels)
        retire.pop(cible_hors[0])
        ajoute("script hors test_*.py retire d un workflow", controle(appels=retire), cible_hors[0])
    else:
        resultats.append(("script hors test_*.py retire d un workflow", "sans objet",
                          "aucun script hors test_*.py n'est appele"))

    # un script appele hors test_*.py qui n'est pas nomme dans SCRIPTS_HORS_TEST :
    # le controle qui le signale doit exister, sinon un script non nomme passe.
    if cible_hors:
        sans = [p for p in hors_test if p != cible_hors[0]]
        ajoute("script appele hors test_*.py non nomme", controle(hors_test=sans), cible_hors[0])
    else:
        resultats.append(("script appele hors test_*.py non nomme", "sans objet",
                          "aucun script hors test_*.py n'est appele"))

    # un banc suivi par git, jamais branche
    ajoute("banc test_*.py ajoute au depot sans workflow",
           controle(fichiers=fichiers + [BANC_FICTIF]), BANC_FICTIF)

    # la liste d'exemptions videe : chaque exempte doit alors etre nomme
    if exemptions:
        problems = controle(exemptions={})
        resultats.append((
            "liste d exemptions videe",
            "vu" if all(vu(problems, p) for p in exemptions) else "NON VU",
            " ; ".join(problems),
        ))
        cible_ex = sorted(exemptions)[0]
        # une exemption qui perd sa raison : le banc reste exempte, donc le controle des
        # bancs non branches ne le nomme pas. Seul le controle de la raison peut le voir.
        sans_raison = dict(exemptions)
        sans_raison[cible_ex] = ""
        ajoute("exemption sans raison", controle(exemptions=sans_raison), cible_ex)
        ajoute("exemption d un banc desormais joue",
               controle(appels=dict(appels, **{cible_ex: ["essai.yml"]})), cible_ex)
        ajoute("exemption d un fichier disparu du depot",
               controle(fichiers=[p for p in fichiers if p != cible_ex]), cible_ex)
    else:
        for libelle in ("liste d exemptions videe", "exemption sans raison",
                        "exemption d un banc desormais joue",
                        "exemption d un fichier disparu du depot"):
            resultats.append((libelle, "sans objet", "la liste d'exemptions est vide"))

    # un banc appele que le depot n'a plus : racine absente, tous le sont
    ajoute("banc appele absent du depot",
           controle(racine=racine / "p24-178-racine-absente"), appele)
    return resultats


def banc_de_substitution(nb_cas, echec=False, sautes=0, apres_verdict=0, code=None):
    """Un banc unittest de substitution.

    nb_cas        : nombre de cas ; le premier echoue si `echec`. A zero cas, la classe porte
                    `pass` : une classe vide serait une IndentationError, et le banc
                    crashant rougirait le bloc pour la MAUVAISE raison.
    sautes        : les `sautes` premiers cas portent `@unittest.skip` -> `OK (skipped=N)`.
    apres_verdict : lignes ecrites APRES le bilan, comme le banc d'insertion, qui ecrit ses
                    temoins apres son verdict.
    code          : code de sortie force (None : celui d'unittest, 1 si un cas echoue).
    """
    lignes = ["import sys", "import unittest", "", "",
              "class BancSubstitution(unittest.TestCase):"]
    if nb_cas == 0:
        lignes.append("    pass")
    for i in range(nb_cas):
        lignes.append("")
        if i < sautes:
            lignes.append("    @unittest.skip('saut volontaire du banc de substitution')")
        lignes.append("    def test_%03d(self):" % i)
        if echec and i == 0:
            lignes.append("        self.fail('echec volontaire du banc de substitution')")
        else:
            lignes.append("        pass")
    lignes += ["", "", 'if __name__ == "__main__":',
               "    resultat = unittest.main(exit=False, verbosity=0)",
               "    reussi = resultat.result.wasSuccessful()"]
    for k in range(apres_verdict):
        lignes.append("    print('temoin apres verdict %d')" % k)
    lignes.append("    sys.exit(%s)" % ("0 if reussi else 1" if code is None else code))
    lignes.append("")
    return "\n".join(lignes)


def banc_vide_legacy():
    """Un banc VIDE qui se comporte comme un Python anterieur a 3.12.

    Mesure du 2026-12-28 (Python 3.13) : `unittest` avec zero cas ecrit `Ran 0 tests` puis
    `NO TESTS RAN` et sort en 5 -- le bloc rougit alors sur le CODE DE SORTIE, pas sur le
    plancher. Mais un Python anterieur a 3.12 ecrivait `OK` et sortait en 0 : le banc vide
    y etait VERT. C'est le plancher de cas qui ferme cette porte, et lui seul. L'essai
    'banc vide' rejoue le comportement du vieux Python : sans plancher, le bloc
    resterait vert.
    """
    return (
        "import sys\n"
        "sys.stderr.write('----------------------------------------------------------------------\\n')\n"
        "sys.stderr.write('Ran 0 tests in 0.001s\\n')\n"
        "sys.stderr.write('\\n')\n"
        "sys.stderr.write('OK\\n')\n"
        "sys.exit(0)\n"
    )


def trouver_interpreteur(nom):
    """Un interpreteur des essais, cherche dans le PATH puis sous le repertoire d'installation
    des programmes (bash de Git sous Windows). Absent : rien n'a ete joue."""
    trouve = shutil.which(nom)
    if trouve:
        return trouve
    if nom == "bash":
        for racine in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
            if not racine:
                continue
            for relatif in ("Git" + os.sep + "bin" + os.sep + "bash.exe",
                            "Git" + os.sep + "usr" + os.sep + "bin" + os.sep + "bash.exe"):
                candidat = os.path.join(racine, relatif)
                if os.path.exists(candidat):
                    return candidat
    raise Anomalie("%s introuvable : les essais n'ont pas ete joues" % nom)


def ecrire_lf(chemin, contenu):
    """Ecrit un fichier en LF explicite : sous Windows, `write_text` translating les fins
    de ligne en CRLF, et bash ne lit pas un script CRLF."""
    with open(str(chemin), "w", encoding="utf-8", newline="\n") as f:
        f.write(contenu)


def rejouer(bash, script, nom_banc, contenu, present):
    """Rejoue le script du bloc dans un repertoire a part ; rend (code, sortie)."""
    with tempfile.TemporaryDirectory(prefix="p24-178-") as brut:
        racine = Path(brut)
        (racine / "tools").mkdir(parents=True, exist_ok=True)
        if present:
            ecrire_lf(racine / "tools" / nom_banc, contenu)
        fichier = racine / "bloc.sh"
        ecrire_lf(fichier, script)
        proc = subprocess.run(
            [bash, "bloc.sh"],
            cwd=str(racine),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def essais_du_bloc(bash, script, nom_banc, plancher):
    """Les huit lectures du bloc : temoin VERT, puis sept ROUGE.

    (libelle, contenu du banc, banc present, vert attendu, attendu). Le temoin porte le
    nombre de cas du plancher (au moins un) : avec un plancher nul, un temoin a zero cas
    serait le banc vide lui-meme.

    La HUITIEME lecture rend le plafond DECISIF (P24-198, #1460) : un banc qui joue le
    plancher de cas et en saute plus que le plafond doit rougir le bloc. Le nombre de
    sauts est celui du plafond MAXIMAL admis (PLAFOND_MAX + 1) et jamais celui du bloc :
    un banc qui en saute un de plus que le plafond maximum ne peut pas passer, et un
    bloc dont le plafond est RELACHE ne le rouge pas non plus -- l'essai le verrait
    (point P3 de web2 sur #2769, 29/12 : les mutations `plafond 0 -> 99` et `plafond 2 ->
    99` laissaient la garde verte).
    """
    nb = max(plancher, 1)
    sautes_max = PLAFOND_MAX + 1
    essais = [
        ("temoin", banc_de_substitution(nb), True, True, "un bloc temoin doit etre VERT"),
        ("banc qui echoue", banc_de_substitution(nb, echec=True), True, False, "un banc qui echoue doit rougir le bloc"),
        ("banc vide", banc_vide_legacy(), True, False, "un banc vide doit rougir le bloc"),
        ("banc retire", "", False, False, "un banc retire doit rougir le bloc"),
        ("banc qui ecrit OK puis sort en 1", banc_de_substitution(nb, apres_verdict=8, code=1), True, False, "un banc qui ecrit OK puis sort en 1 doit rougir le bloc"),
        ("banc qui ecrit FAILED puis sort en 0", banc_de_substitution(nb, echec=True, code=0), True, False, "un banc qui ecrit FAILED puis sort en 0 doit rougir le bloc"),
        ("banc tout en sautes", banc_de_substitution(nb, sautes=nb), True, False, "un banc dont tous les cas sautent doit rougir le bloc"),
        ("banc qui joue le plancher et saute plus que le plafond",
         banc_de_substitution(nb + sautes_max, sautes=sautes_max), True, False,
         "un banc qui saute plus que le plafond doit rougir le bloc"),
    ]
    resultats = []
    temoin_vert = False
    for libelle, contenu, present, vert_attendu, attendu in essais:
        code, sortie = rejouer(bash, script, nom_banc, contenu, present)
        if libelle == "temoin":
            temoin_vert = (code == 0)
            resultats.append((libelle, code, sortie, temoin_vert, attendu))
        elif not temoin_vert:
            resultats.append((libelle, code, sortie, False, "NON PROUVE : le temoin est rouge"))
        else:
            resultats.append((libelle, code, sortie, (code == 0) == vert_attendu, attendu))
    return resultats


# ------------------------------------------------------------------------- principal

def main(argv=None):
    parseur = argparse.ArgumentParser(description="Garde des verdicts de banc (P24-178)")
    parseur.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="racine du depot (defaut : la racine de l'outil)",
    )
    parseur.add_argument("--bash", default=None, help="interpreteur bash a utiliser")
    parseur.add_argument(
        "--liste", action="store_true", help="liste les bancs appeles et les exemptions, sans juger"
    )
    args = parseur.parse_args(argv)

    racine = Path(args.root).resolve()
    verts = 0
    rouges = 0
    lignes = []

    def vert(message):
        nonlocal verts
        verts += 1
        lignes.append("[VERT] %s" % message)

    def rouge(message):
        nonlocal rouges
        rouges += 1
        lignes.append("[ROUGE] %s" % message)

    def rendu(code):
        print("Banc P24-178 : garde des verdicts de banc de %s" % WORKFLOWS_RELPATH)
        for ln in lignes:
            print(ln)
        print("BANC : %d controles joues, %d OK, %d rouges" % (verts + rouges, verts, rouges))
        return code

    # 0. la lecture
    try:
        workflows = lire_workflows(racine)
        appels = appels_par_banc(workflows)
        fichiers = fichiers_tests(racine)
    except Anomalie as exc:
        rouge("lecture : %s" % exc)
        return rendu(1)

    if args.liste:
        for nom in sorted(workflows):
            joues = sorted(p for p, par in appels.items() if nom in par)
            print("%s : %d banc(s)" % (nom, len(joues)))
            for chemin in joues:
                print("    %-62s %s" % (chemin, "present" if (racine / chemin).is_file() else "ABSENT"))
        print("%s" % ("-" * 78))
        for chemin, raison in sorted(EXEMPTIONS.items()):
            etat = "exempte" if chemin in fichiers else "NON SUIVI"
            if chemin in appels:
                etat = "JOUE par %s -- exemption perimee" % ", ".join(appels[chemin])
            print("%-62s %s" % (chemin, etat))
            print("    %s" % raison)
        return 0

    # 1. l'inventaire et ses essais
    problems = controle_inventaire(racine, fichiers, appels, EXEMPTIONS, SCRIPTS_HORS_TEST)
    if problems:
        for p in problems:
            rouge("inventaire : %s" % p)
    else:
        joues_test = [p for p in fichiers if p in appels]
        verts += 1
        lignes.append(
            "[VERT] inventaire : %d banc(s) appele(s) par %d workflow(s), tous presents ; "
            "%d test_*.py suivis : %d joues, %d exemptes ; %d scripts hors test_*.py nommes"
            % (len(appels), len(workflows), len(fichiers), len(joues_test),
               len(fichiers) - len(joues_test), len(set(appels) - set(fichiers)))
        )
    try:
        essais = essais_inventaire(racine, fichiers, appels, EXEMPTIONS, SCRIPTS_HORS_TEST)
    except Anomalie as exc:
        rouge("inventaire / essais : %s" % exc)
        essais = []
    for libelle, etat, detail in essais:
        if etat in ("conforme", "vu"):
            vert("inventaire / %s : %s" % (libelle, etat))
        elif etat == "sans objet":
            vert("inventaire / %s : sans objet (%s)" % (libelle, detail))
        else:
            if len(detail) > 400:
                detail = detail[:400] + " [...]"
            attendu = ("aucun probleme" if etat == "non conforme"
                       else "un probleme nommant la cible")
            rouge("inventaire / %s : NON VU (attendu : %s) -- %s"
                  % (libelle, attendu, detail or "le controle n'a rien rappele"))

    # 2. la recette des trois blocs et leurs essais
    blocs, doubles = blocs_marques(workflows)
    for ident in doubles:
        rouge("bloc %s : marqueur porte par deux blocs ou plus" % ident)
    try:
        bash = args.bash or trouver_interpreteur("bash")
        trouver_interpreteur("python")
    except Anomalie as exc:
        rouge("essais : %s" % exc)
        bash = None

    for ident in BLOCS_ATTENDUS:
        script = blocs.get(ident)
        if script is None:
            rouge("bloc %s : absent du workflow (marqueur %smanquant)" % (ident, MARQUEUR))
            continue
        problems, nb_temoin, nom_banc = controle_recette(script)
        if problems:
            for p in problems:
                rouge("bloc %s : %s" % (ident, p))
        else:
            plafond = RE_PLAFOND.search(script)
            vert(
                "bloc %s : set -euo pipefail, python -I -X utf8, verdict par grep -E, plancher %d, "
                "plafond de sauts %d, banc %s"
                % (ident, nb_temoin, int(plafond.group(1)), nom_banc)
            )
        if bash is None or not nom_banc:
            continue
        for libelle, code, sortie, conforme, attendu in essais_du_bloc(
            bash, script, Path(nom_banc).name, nb_temoin
        ):
            if conforme:
                vert("bloc %s / %s : conforme" % (ident, libelle))
            else:
                rouge("bloc %s / %s : code %d (attendu : %s)" % (ident, libelle, code, attendu))
                for ln in [x for x in sortie.splitlines() if x.strip()][-6:]:
                    lignes.append("        | %s" % ln)

    return rendu(1 if rouges else 0)


if __name__ == "__main__":
    sys.exit(main())
