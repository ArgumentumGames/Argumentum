#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Campagne de mutations de la garde des verdicts de banc (P24-178, #458).

Rejouable par la contre-revue : chaque mutation remplace le workflow PRIS dans un
miroir (racine factice : le workflow copie, plus un dossier `tools/` de fichiers vides,
un par banc appele), et la garde `tools/test_458-p24-178-verdicts.py` est ensuite jouee
sur ce miroir. Une mutation qui ne fait PAS rougir la garde est un defaut de la garde :
elle ne verrait pas ce qu'elle pretend surveiller.

    python -I -X utf8 tools/p24-178-campagne-verdits.py

Sortie : 0 si toutes les mutations sont vues, 1 sinon. Le detail des lectures de chaque
bloc (temoin, echec, vide, retire) est produit par la garde elle-meme.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
WORKFLOW_REL = ".github/workflows/python-tools-tests.yml"
GARDE = ICI / "test_458-p24-178-verdicts.py"

RE_BANC = re.compile(r"(?<![\w./-])(tools/[\w][\w./-]*\.py)")


def bancs_appeles(texte):
    trouve = set()
    for m in RE_BANC.finditer(texte):
        chemin = m.group(1)
        if chemin:
            trouve.add(chemin)
    return sorted(trouve)


def preparer_miroir(racine_miroir, src):
    (racine_miroir / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (racine_miroir / "tools").mkdir(parents=True, exist_ok=True)
    (racine_miroir / WORKFLOW_REL).write_text(src, encoding="utf-8", newline="")
    for chemin in bancs_appeles(src):
        (racine_miroir / chemin).parent.mkdir(parents=True, exist_ok=True)
        (racine_miroir / chemin).write_text("", encoding="utf-8")


def retablir_miroir(racine_miroir, src):
    (racine_miroir / WORKFLOW_REL).write_text(src, encoding="utf-8", newline="")
    for chemin in bancs_appeles(src):
        (racine_miroir / chemin).parent.mkdir(parents=True, exist_ok=True)
        (racine_miroir / chemin).write_text("", encoding="utf-8")


def jouer(racine_miroir, mutation, src):
    retablir_miroir(racine_miroir, src)
    mutation(racine_miroir)
    proc = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(GARDE),
         "--root", str(racine_miroir), "--workflow", WORKFLOW_REL],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    rouges = [ln for ln in proc.stdout.splitlines() if ln.startswith("[ROUGE]")]
    return proc.returncode, rouges


# --- les mutations -------------------------------------------------------------------

def mut_plancher_retire(racine):
    p = racine / WORKFLOW_REL
    t = p.read_text(encoding="utf-8")
    p.write_text(t.replace("          test $((cas - sautes)) -ge 22\n", "", 1),
                 encoding="utf-8", newline="")


def mut_set_retire(racine):
    p = racine / WORKFLOW_REL
    t = p.read_text(encoding="utf-8")
    p.write_text(t.replace("          set -euo pipefail\n", "", 1),
                 encoding="utf-8", newline="")


def mut_verdict_par_tail(racine):
    p = racine / WORKFLOW_REL
    t = p.read_text(encoding="utf-8")
    p.write_text(t.replace(
        "          grep -E '^OK( \\(skipped=[0-9]+\\))?$' banc.log >/dev/null "
        "|| { echo \"VERDICT ILLISIBLE\"; exit 1; }\n",
        "          tail -n 1 banc.log >/dev/null\n", 1),
        encoding="utf-8", newline="")


def mut_banc_absent(racine):
    (racine / "tools" / "test_2642-w283-mailchimp-journal.py").unlink()


def mut_banc_retire(racine):
    p = racine / WORKFLOW_REL
    t = p.read_text(encoding="utf-8")
    p.write_text(t.replace(
        "        run: python -I -X utf8 tools/test_458-p24-178-verdicts.py\n", "", 1),
        encoding="utf-8", newline="")


def mut_plancher_neutre(racine):
    """Le plancher existe mais ne mord plus (0) : le banc vide passe."""
    p = racine / WORKFLOW_REL
    t = p.read_text(encoding="utf-8")
    p.write_text(t.replace("          test $((cas - sautes)) -ge 22\n",
                            "          test $((cas - sautes)) -ge 0\n", 1),
                 encoding="utf-8", newline="")


MUTATIONS = (
    ("M1 plancher retire du bloc mailchimp", mut_plancher_retire),
    ("M2 `set -euo pipefail` retire", mut_set_retire),
    ("M3 verdict lu par `tail -n 1` au lieu de grep -E", mut_verdict_par_tail),
    ("M4 fichier d un banc supprime", mut_banc_absent),
    ("M5 banc retire du workflow", mut_banc_retire),
    ("M6 plancher neutralise (0) : le banc vide passe", mut_plancher_neutre),
)


def main():
    src = (RACINE / WORKFLOW_REL).read_text(encoding="utf-8")
    print("Campagne de mutations de la garde P24-178")
    print("racine : %s" % RACINE)
    print("")
    with tempfile.TemporaryDirectory(prefix="p24-178-campagne-") as brut:
        miroir = Path(brut)
        preparer_miroir(miroir, src)
        code, rouges = jouer(miroir, lambda r: None, src)
        print("TEMOIN (aucune mutation) : exit=%d, %d ligne(s) ROUGE -- attendu : 0 et 0"
              % (code, len(rouges)))
        table = [("temoin", code, len(rouges), code == 0 and not rouges)]
        for nom, mutation in MUTATIONS:
            code, rouges = jouer(miroir, mutation, src)
            ok = code != 0 and len(rouges) >= 1
            print("")
            print("%s : exit=%d, %d ligne(s) ROUGE -> %s" % (nom, code, len(rouges), "VU" if ok else "NON VU"))
            for ln in rouges:
                print("   " + ln)
            table.append((nom, code, len(rouges), ok))
    print("")
    vues = sum(1 for r in table if r[3])
    print("BILAN : %d/%d mutations vues par la garde" % (vues, len(table)))
    return 0 if vues == len(table) else 1


if __name__ == "__main__":
    sys.exit(main())
