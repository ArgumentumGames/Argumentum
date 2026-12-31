#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aucun pas de CI ne se tait quand son banc echoue (#1460, A01-21).

    python -I -X utf8 tools/test_1460-pas-muets.py

LE DEFAUT. GitHub joue un pas avec `bash -eo pipefail` : le premier echec arrete le script.
Un pas qui range la sortie de son banc dans un journal, puis l'imprime a la ligne suivante,
n'atteint donc jamais cette ligne le jour ou le banc echoue. Le job est rouge et le journal
est vide : personne ne sait pourquoi. Le 2026-12-31, dix pas sur vingt-six etaient dans ce
cas, sous trois formes :
  - `banc > x.log 2>&1` puis `rc=$?` a la ligne suivante, jamais atteinte ;
  - le code de sortie est bien garde, mais seul `tail -3` est imprime : le cas rouge est plus haut ;
  - `grep motif x.log` : si le banc a plante, aucune ligne ne correspond, `grep` sort en 1 et
    arrete le pas.

LA MESURE. Chaque pas qui range une sortie dans un `*.log` est REJOUE tel quel, dans un dossier
jetable, avec un `python` factice qui ecrit une ligne temoin, vingt lignes de bruit, puis sort
en 1. La ligne temoin doit arriver sur la sortie du pas, et le pas doit rougir.

CE QUE CE BANC NE FAIT PAS. Il ne joue aucun vrai banc. Il n'eprouve que l'echec du PREMIER
appel d'un pas. Les pas PowerShell ne sont pas lus. Condition : std-lib + bash, hors ligne,
aucune ecriture dans le depot.
"""
import importlib.util
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

RACINE = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "garde_verdicts", RACINE / "tools" / "test_458-p24-178-verdicts.py")
garde = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(garde)      # la lecture de workflow deja eprouvee par P24-178

TEMOIN = "TEMOIN-ECHEC-DU-BANC"
RE_JOURNAL = re.compile(r">\s*[\w./-]+\.log\s+2>&1")
RE_POWERSHELL = re.compile(r"\$LASTEXITCODE|\$env:|Out-File")
PLANCHER = 20                         # 26 pas mesures le 2026-12-31 ; un effondrement rougit

# Le `python` factice. Trois appels ne sont pas le banc et repondent juste ce qu'il faut pour
# que le pas arrive jusqu'a lui : `--contrat` (JSON des comptes), `-c` (lecture de ce JSON) et
# `-` (un script lu sur l'entree standard, qui fabrique une copie du banc).
FACTICE = r'''#!/usr/bin/env bash
for a in "$@"; do [ "$a" = --contrat ] && { echo '{"cas": 99, "mutants": 99}'; exit 0; }; done
[ "$1" = -c ] && { echo 99; exit 0; }
[ "$1" = --version ] && { echo factice; exit 0; }
if { [ "$3" = - ] || [ "$4" = - ]; } && [ $# -gt 4 ]; then : > "${@: -1}"; exit 0; fi
echo TEMOIN
for i in $(seq 20); do echo "bruit $i"; done
exit 1
'''.replace("TEMOIN", TEMOIN)


def pas_a_journal():
    """[(workflow, script)] des pas bash qui rangent une sortie dans un journal."""
    trouves = []
    for nom, texte in garde.lire_workflows(RACINE).items():
        for nature, script in garde.parse_workflow(texte)[0]:
            if (nature == "bloc" and "python" in script and RE_JOURNAL.search(script)
                    and not RE_POWERSHELL.search(script)):
                trouves.append((nom, script))
    return trouves


def rejouer(script):
    """(code, temoin vu) : le pas tel que GitHub le joue, son banc remplace par le factice."""
    bash = garde.trouver_interpreteur("bash")
    with tempfile.TemporaryDirectory() as dossier:
        d = pathlib.Path(dossier)
        (d / "b").mkdir()
        garde.ecrire_lf(d / "b" / "python", FACTICE)
        os.chmod(d / "b" / "python", 0o755)
        garde.ecrire_lf(d / "pas.sh", 'export PATH="$PWD/b:$PATH"\ncp() { :; }\n' + script + "\n")
        r = subprocess.run([bash, "--noprofile", "--norc", "-eo", "pipefail", "pas.sh"], cwd=dossier,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
                           encoding="utf-8", errors="replace")
        return r.returncode, TEMOIN in r.stdout


def nom_du_pas(script):
    m = re.search(r"tools/[\w./-]+\.py[^>\n]*", script)
    return m.group(0).strip() if m else script.strip().splitlines()[0]


class PasMuets(unittest.TestCase):
    def test_aucun_pas_du_depot_n_est_muet(self):
        muets, verts = [], []
        for nom, script in pas_a_journal():
            code, vu = rejouer(script)
            if not vu:
                muets.append("%s : %s" % (nom, nom_du_pas(script)))
            if code == 0:
                verts.append("%s : %s" % (nom, nom_du_pas(script)))
        self.assertEqual(muets, [], "l'echec du banc n'arrive pas dans le journal du job")
        self.assertEqual(verts, [], "le banc echoue et le pas reste vert")

    def test_l_instrument_lit_les_pas(self):
        self.assertGreaterEqual(len(pas_a_journal()), PLANCHER)


class FormesEprouvees(unittest.TestCase):
    """Chaque forme fautive est vue, chaque forme juste passe : un 0 veut dire quelque chose."""

    BANC = "python -I tools/test_x.py > x.log 2>&1"

    def joue(self, *lignes):
        return rejouer("\n".join(lignes))

    def test_code_lu_a_la_ligne_suivante(self):
        self.assertEqual(self.joue(self.BANC, "rc=$?", "cat x.log", "test $rc -eq 0"), (1, False))

    def test_seule_la_fin_du_journal(self):
        code, vu = self.joue(self.BANC + " && rc=0 || rc=$?", "tail -3 x.log", "test $rc -eq 0")
        self.assertEqual((code, vu), (1, False))

    def test_grep_sans_correspondance(self):
        code, vu = self.joue("rc=0", self.BANC + " || rc=$?", "grep '^BANC' x.log", "cat x.log")
        self.assertEqual((code, vu), (1, False))

    def test_pas_reste_vert(self):
        code, vu = self.joue(self.BANC + " || true", "cat x.log")
        self.assertEqual((code, vu), (0, True))

    def test_formes_justes(self):
        for lecture in ("cat x.log", "if [ $rc -eq 0 ]; then tail -3 x.log; else cat x.log; fi",
                        "grep '^BANC' x.log || cat x.log"):
            with self.subTest(lecture=lecture):
                self.assertEqual(self.joue(self.BANC + " && rc=0 || rc=$?", lecture,
                                           "test $rc -eq 0"), (1, True))


if __name__ == "__main__":
    unittest.main(verbosity=1 if "-v" not in sys.argv else 2)
