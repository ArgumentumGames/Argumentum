#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sortie du contrat explorateur de sophismes (#136) - stdlib, hors ligne.

    python tools/test_136-contract-exit.py

Le contrat `tools/test_136-fallacy-explorer-contract.py` a un `--self-test`, mais celui-ci eprouve
sa fonction `verdict()` : il ne peut pas voir un contrat qui imprime « KO » puis sort en 0, ni un
self-test qui ne joue plus rien (mesure par po-2024 le 2026-12-01). Cet instrument est HORS du
contrat : il le lance en sous-processus et lit son code de sortie et sa ligne de compte.

  1. sur la vue du depot : code 0 ;
  2. sur une COPIE cassee de la vue (source remise sur App.Query) : code 1, « KO » ;
  3. `--self-test` : code 0, et exactement len(regles) + 3 controles joues.

Ne touche a aucun fichier du depot : la copie cassee vit dans un dossier temporaire.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
CONTRACT = HERE / "test_136-fallacy-explorer-contract.py"


def run(*args):
    proc = subprocess.run([sys.executable, "-X", "utf8", str(CONTRACT), *args], capture_output=True, text=True, encoding="utf-8")
    return proc.returncode, proc.stdout


def main():
    sys.path.insert(0, str(HERE))
    import importlib
    contract = importlib.import_module("test_136-fallacy-explorer-contract")
    view, old, new = contract.VIEW, 'App.Data["Fallacy"]', 'App.Query["FallaciesFromCSV"].List'
    text = view.read_text(encoding="utf-8")
    expected_controls = len(contract.CHECKS) + 3
    results = []

    code, out = run()
    results.append(("vue du depot : code 0", code == 0, "code %d" % code))

    broken = text.replace(old, new, 1)
    if broken == text:
        results.append(("copie cassee : motif a remplacer introuvable", False, old))
    else:
        with tempfile.TemporaryDirectory(prefix="136-exit-") as tmp:
            path = pathlib.Path(tmp) / "broken.cshtml"
            path.write_text(broken, encoding="utf-8")
            code, out = run("--view", str(path))
            results.append(("copie cassee : code 1", code == 1, "code %d" % code))
            results.append(("copie cassee : le contrat dit KO", "KO : " in out, out.strip().splitlines()[-1][:80] if out.strip() else "vide"))

    code, out = run("--self-test")
    results.append(("self-test : code 0", code == 0, "code %d" % code))
    m = re.search(r"self-test : (\d+) controle\(s\), (\d+) echec\(s\)", out)
    played = int(m.group(1)) if m else -1
    failed = int(m.group(2)) if m else -1
    results.append(("self-test : %d controles joues" % expected_controls, played == expected_controls,
                    "%d joues" % played))
    results.append(("self-test : 0 echec", failed == 0, "%d echecs" % failed))

    bad = 0
    for name, ok, detail in results:
        print("%s %s%s" % ("OK" if ok else "ECHEC", name, "" if ok else " - " + detail))
        bad += 0 if ok else 1
    print("%s : %d controles, %d echec(s)" % ("OK" if not bad else "KO", len(results), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
