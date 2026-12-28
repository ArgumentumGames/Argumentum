#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde des verdicts de banc du workflow python-tools-tests.yml (#458, P24-178).

Ce que ce banc regarde
----------------------
1. L'INVENTAIRE : chaque banc que le workflow appelle doit exister dans le depot, et
   le nombre de bancs appeles ne doit pas descendre sous le plancher releve au compte
   reel. Un banc retire (fichier supprime, ou etape effacee du workflow) fait donc
   rougir le job qui porte cette garde.
2. LA RECETTE : les trois blocs designates (marques `# P24-178-BLOCK <id>`) doivent
   declarer `set -euo pipefail`, lancer le banc par `python -I -X utf8`, lire le verdict
   par `grep -E '^OK( \\(skipped=[0-9]+\\))?$'` et porter un plancher de cas.
3. LES ESSAIS : chaque bloc est rejoue quatre fois sur un banc de substitution --
   temoin (VERT attendu), banc qui echoue, banc vide, banc retire. Les trois derniers
   doivent ROUGIR le bloc. Un bloc deja rouge ne prouve rien : le temoin passe avant.

Les essais rejouent le script DU BLOC, tire du workflow, verbatim : seule la copie du
banc est substituee, dans un repertoire de travail a part. La recette ne peut donc pas
diverger du bloc qu'elle surveille.

Std-lib seule, hors ligne, aucun artefact, aucun reseau. Sortie : 0 si tout est vert,
1 sinon.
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

WORKFLOW_RELPATH = ".github/workflows/python-tools-tests.yml"

# Les trois blocs dont la recette est imposee (grain P24-178, #458). Chacun porte un
# marqueur `# P24-178-BLOCK <id>` DANS son script : le marqueur est donc relu par le
# workflow lui-meme, qui ne le voit pas.
BLOCS_ATTENDUS = ("mailchimp", "package-names", "insert-97")

# Plancher du nombre de bancs appeles par le workflow : releve au compte reel le
# 2026-12-28 sur la branche du grain -- 72 bancs appeles, cette garde comprise. En
# dessous, c'est qu'un banc a ete retire (fichier supprime, ou etape effacee).
PLANCHER_BANCS = 72

MARQUEUR = "# P24-178-BLOCK "

# Le verdict, lu comme ai-01 l'a demande : une ligne qui est exactement `OK` ou
# `OK (skipped=N)`. Pas `tail -n 1` : le banc d'insertion ecrit ses temoins APRES le
# verdict, un `tail` lirait une autre ligne.
VERDICT_SOUTENU = "^OK( \\(skipped=[0-9]+\\))?$"

RE_BANC = re.compile(r"(?<![\w./-])(tools/[\w][\w./-]*\.py)")
RE_PLANCHER = re.compile(r"-ge\s+([0-9]+)")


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
    """Les chemins de banc appeles par le workflow, commentaires exclus."""
    trouves = set()
    for nature, texte_item in items:
        for ln in texte_item.splitlines():
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            for m in RE_BANC.finditer(s):
                trouves.add(m.group(1))
    return sorted(trouves)


# ---------------------------------------------------------------------- controles

def controle_inventaire(racine, items):
    """Chaque banc appele existe ; le nombre de bancs ne descend pas sous le plancher."""
    problems = []
    appels = bancs_appeles(items)
    absents = [p for p in appels if not (racine / p).is_file()]
    if absents:
        problems.append("banc(s) appele(s) mais absent(s) du depot : " + ", ".join(absents))
    if len(appels) < PLANCHER_BANCS:
        problems.append(
            "%d banc(s) appele(s) : plancher %d" % (len(appels), PLANCHER_BANCS)
        )
    return problems, len(appels), len(absents)


def controle_recette(ident, script):
    """La recette imposee au bloc, et son banc."""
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
    planchers = RE_PLANCHER.findall(script)
    if not planchers:
        problems.append("aucun plancher de cas")
    m = RE_BANC.search(script)
    if not m:
        problems.append("aucun banc nomme dans le bloc")
    return problems, planchers, (m.group(1) if m else None)


# -------------------------------------------------------------------------- essais

def banc_de_substitution(nb_cas, echec=False):
    """Un banc unittest de substitution : `nb_cas` cas, le premier en echec si demande.

    A zero cas, la classe porte `pass` : une classe vide serait une IndentationError, et le
    banc crashing rougirait le bloc pour la MAUVAISE raison -- l'essai doit mesurer le
    plancher, pas une faute de syntaxe du banc de substitution.
    """
    lignes = ["import unittest", "", "", "class BancSubstitution(unittest.TestCase):"]
    if nb_cas == 0:
        lignes.append("    pass")
    for i in range(nb_cas):
        lignes.append("")
        lignes.append("    def test_%03d(self):" % i)
        if echec and i == 0:
            lignes.append("        self.fail('echec volontaire du banc de substitution')")
        else:
            lignes.append("        pass")
    lignes += ["", "", 'if __name__ == "__main__":', "    unittest.main()", ""]
    return "\n".join(lignes)


def banc_vide_legacy():
    """Un banc VIDE qui se comporte comme un Python anterieur a 3.12.

    Mesure du 2026-12-28 (Python 3.13) : `unittest` avec zero cas ecrit `Ran 0 tests` puis
    `NO TESTS RAN` et sort en 5 -- le bloc rougit alors sur le CODE DE SORTIE, pas sur le
    plancher. Mais un Python anterieur a 3.12 ecrivait `OK` et sortait en 0 : le banc vide
    y etait VERT. C'est le plancher de cas qui ferme cette porte, et lui seul. L'essai
    'banc vide' rejoue donc le comportement du vieux Python : sans plancher, le bloc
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


def trouver_bash():
    """L'interpreteur bash des essais. Sous Windows, le bash de Git n'est pas toujours
    dans le PATH : on le cherche alors sous le repertoire d'installation des programmes
    (variable d'environnement), sans chemin machine ecrit en dur."""
    trouve = shutil.which("bash")
    if trouve:
        return trouve
    for racine in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if not racine:
            continue
        for relatif in ("Git" + os.sep + "bin" + os.sep + "bash.exe",
                        "Git" + os.sep + "usr" + os.sep + "bin" + os.sep + "bash.exe"):
            candidat = os.path.join(racine, relatif)
            if os.path.exists(candidat):
                return candidat
    raise Anomalie("bash introuvable : les essais n'ont pas ete joues")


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


def essais_du_bloc(bash, ident, script, nom_banc, plancher):
    """Les quatre lectures du bloc : temoin VERT, puis echec / vide / retire ROUGE."""
    # Le temoin porte le nombre de cas du plancher (au moins un) : il doit passer.
    # Avec un plancher nul, un temoin a zero cas serait le banc vide lui-meme -- le
    # temoin n'aurait plus de sens.
    nb_temoin = max(plancher, 1)
    resultats = []
    code, sortie = rejouer(bash, script, nom_banc, banc_de_substitution(nb_temoin), True)
    resultats.append(("temoin", code, sortie, code == 0, "un bloc temoin doit etre VERT"))
    code, sortie = rejouer(bash, script, nom_banc, banc_de_substitution(nb_temoin, True), True)
    resultats.append(
        ("banc qui echoue", code, sortie, code != 0, "un banc qui echoue doit rougir le bloc")
    )
    code, sortie = rejouer(bash, script, nom_banc, banc_vide_legacy(), True)
    resultats.append(("banc vide", code, sortie, code != 0, "un banc vide doit rougir le bloc"))
    code, sortie = rejouer(bash, script, nom_banc, "", False)
    resultats.append(
        ("banc retire", code, sortie, code != 0, "un banc retire doit rougir le bloc")
    )
    return resultats


# ------------------------------------------------------------------------- principal

def main(argv=None):
    parseur = argparse.ArgumentParser(description="Garde des verdicts de banc (P24-178)")
    parseur.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="racine du depot (defaut : la racine de l'outil)",
    )
    parseur.add_argument("--workflow", default=WORKFLOW_RELPATH, help="chemin du workflow")
    parseur.add_argument("--bash", default=None, help="interpreteur bash a utiliser")
    parseur.add_argument(
        "--liste", action="store_true", help="liste les bancs appeles par le workflow"
    )
    args = parseur.parse_args(argv)

    racine = Path(args.root).resolve()
    workflow = racine / args.workflow
    if not workflow.is_file():
        print("[ROUGE] workflow absent : %s" % workflow)
        return 1
    texte = workflow.read_text(encoding="utf-8")
    items, blocs = parse_workflow(texte)

    if args.liste:
        for chemin in bancs_appeles(items):
            present = "present" if (racine / chemin).is_file() else "ABSENT"
            print("%-70s %s" % (chemin, present))
        return 0

    verts = 0
    rouges = 0
    lignes = []

    # 1. l'inventaire
    problems, nb_appeles, nb_absents = controle_inventaire(racine, items)
    if problems:
        rouges += len(problems)
        for p in problems:
            lignes.append("[ROUGE] inventaire : %s" % p)
    else:
        verts += 1
        lignes.append(
            "[VERT] inventaire : %d banc(s) appele(s), %d present(s), plancher %d"
            % (nb_appeles, nb_appeles - nb_absents, PLANCHER_BANCS)
        )

    # 2. la recette des trois blocs
    try:
        bash = args.bash or trouver_bash()
    except Anomalie as exc:
        lignes.append("[ROUGE] %s" % exc)
        rouges += 1
        bash = None

    for ident in BLOCS_ATTENDUS:
        script = blocs.get(ident)
        if script is None:
            rouges += 1
            lignes.append("[ROUGE] bloc %s : absent du workflow (marqueur %smanquant)" % (ident, MARQUEUR))
            continue
        problems, planchers, nom_banc = controle_recette(ident, script)
        if problems:
            rouges += len(problems)
            for p in problems:
                lignes.append("[ROUGE] bloc %s : %s" % (ident, p))
            continue
        plancher = int(planchers[0])
        verts += 1
        lignes.append(
            "[VERT] bloc %s : set -euo pipefail, python -I -X utf8, verdict par grep -E, plancher %d, banc %s"
            % (ident, plancher, nom_banc)
        )
        if bash is None:
            continue
        for libelle, code, sortie, conforme, attendu in essais_du_bloc(
            bash, ident, script, Path(nom_banc).name, plancher
        ):
            if conforme:
                verts += 1
                lignes.append("[VERT] bloc %s / %s : %s" % (ident, libelle, "conforme"))
            else:
                rouges += 1
                lignes.append(
                    "[ROUGE] bloc %s / %s : code %d (attendu : %s)" % (ident, libelle, code, attendu)
                )
                for ln in [x for x in sortie.splitlines() if x.strip()][-6:]:
                    lignes.append("        | %s" % ln)

    print("Banc P24-178 : garde des verdicts de %s" % args.workflow)
    for ln in lignes:
        print(ln)
    print(
        "BANC : %d controles joues, %d OK, %d rouges" % (verts + rouges, verts, rouges)
    )
    return 1 if rouges else 0


if __name__ == "__main__":
    sys.exit(main())
