#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat hors ligne du verdict `git log -S` de l'instrument #1502 — stdlib, sans réseau.

    python tools/test_1502-r-site-git-s-verdict.py

CONDITION D'EXÉCUTION (pour le câblage dans python-tools-tests.yml) : stdlib seulement,
aucun réseau, aucun dépôt git requis, aucun artefact. Le module
`docs/corpus/rules-site-vs-cards.py` est chargé pour ses fonctions pures ; son `main()`
n'est jamais appelé (il télécharge les pages publiées et interroge git).

POURQUOI CE FICHIER EXISTE. L'instrument documente que « chaque verdict est CALCULÉ —
rien d'imprimé en chaîne fixe » (#1517 v1 : une conclusion figée avait traversé le
rc=0). La ligne `git -S` y dérogeait : elle imprimait la légende
« (0 = jamais existé dans la lignée cartes) » quelle que soit la valeur du compte. Pour
« 5 joueurs et plus » la ligne se lisait donc « 1 commit(s) (0 = jamais existé…) », et
cette légende a été relue comme un RÉSULTAT dans deux rapports publiés sur #1502
(c.6858054471 du 13/11, c.7000640223 du 19/11 : « 1 commit (jamais dans la lignée
cartes) ») alors que la phrase est dans le CSV — entrée par `80dccece` (#1862).

`-S` liste les commits où le NOMBRE d'occurrences a changé : « 1 commit » = UNE
variation, il ne dit rien seul sur la présence actuelle. Le verdict est désormais
calculé : compte des variations + présence mesurée dans le CSV lu.

CE QUI EST ÉPINGLÉ :
  1. 0 commit → « jamais existé dans la lignée cartes », et c'est le SEUL cas.
  2. 1 commit + phrase présente → verdict PRESENT, qui ne contient pas « jamais existé »
     (la régression : le défaut publié deux fois).
  3. 1 commit + phrase absente → verdict ABSENT.
  4. N commits → compte rendu tel quel, présence mesurée.
  5. git indisponible (None) → le verdict le dit, sans deviner.
  6. `count_occurrences` compte dans toutes les cartes, et rend 0 sur un absent
     (contrôle inverse : l'instrument aurait pu voir un 1).
  7. La légende accolée au compte ne revient pas dans la source de l'instrument.
  8. Les deux aiguilles mesurées par `main()` sont celles que le test éprouve
     (un renommage d'aiguille dans main() sans ce test rougit ici).
"""
import importlib.util
import pathlib
import re
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
TOOL = REPO / "docs" / "corpus" / "rules-site-vs-cards.py"
CSV = REPO / "Cards" / "Rules" / "Argumentum Rules - Cards.csv"

_spec = importlib.util.spec_from_file_location("rsite", TOOL)
rsite = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rsite)

SOURCE = TOOL.read_text(encoding="utf-8")
NEEDLES = ("3 ou 4 joueurs", "5 joueurs et plus")


class GitSVerdictContract(unittest.TestCase):

    def test_zero_commits_is_the_only_never_existed_case(self):
        for present in (0, 1, 2):
            verdict = rsite.git_s_verdict(0, present)
            self.assertIn("jamais existé dans la lignée cartes", verdict)
            self.assertIn("0 commit", verdict)
        for commits in (1, 2, 7):
            for present in (0, 1, 2):
                self.assertNotIn("jamais existé", rsite.git_s_verdict(commits, present),
                                 f"{commits} commit(s) ne doit jamais se lire « jamais existé »")

    def test_one_commit_present_is_read_as_present(self):
        verdict = rsite.git_s_verdict(1, 1)
        self.assertIn("PRESENT", verdict)
        self.assertNotIn("ABSENT", verdict)
        self.assertIn("1 commit", verdict)
        self.assertIn("1 occurrence", verdict)

    def test_one_commit_absent_is_read_as_absent(self):
        verdict = rsite.git_s_verdict(1, 0)
        self.assertIn("ABSENT", verdict)
        self.assertNotIn("PRESENT", verdict)

    def test_many_commits_are_reported_as_is(self):
        verdict = rsite.git_s_verdict(7, 2)
        self.assertIn("7 commit", verdict)
        self.assertIn("PRESENT", verdict)
        self.assertIn("2 occurrence", verdict)

    def test_git_unavailable_says_so(self):
        verdict = rsite.git_s_verdict(None, 3)
        self.assertIn("git indisponible", verdict)
        self.assertNotIn("PRESENT", verdict)
        self.assertNotIn("jamais existé", verdict)

    def test_count_occurrences_counts_every_card_and_sees_zero(self):
        rows = {"Rules_06": "* À 5 joueurs et plus, si la carte…\n* À 5 joueurs et plus, cas 2",
                "Rules_13": "rien ici"}
        self.assertEqual(rsite.count_occurrences("5 joueurs et plus", rows), 2)
        self.assertEqual(rsite.count_occurrences("phrase absente", rows), 0,
                         "contrôle inverse : un absent doit rendre 0")

    def test_glued_legend_does_not_come_back(self):
        self.assertNotIn("commit(s) (0 = jamais existé", SOURCE,
                         "la légende accolée au compte est le défaut publié deux fois sur #1502")
        self.assertEqual(SOURCE.count("git_s_verdict("), 3,
                         "définition + les DEUX lignes mesurées de main()")

    def test_needles_measured_by_main_are_the_tested_ones(self):
        for needle in NEEDLES:
            self.assertEqual(SOURCE.count(f'git_s_count("{needle}")'), 1, needle)
            self.assertEqual(SOURCE.count(f"count_occurrences('{needle}', rows)"), 1, needle)

    def test_grounding_on_committed_csv(self):
        """Grounding, NON asserté sur les comptes (le corpus est un contenu, pas un contrat) :
        ce que l'instrument imprimera sur le CSV committé."""
        import csv
        with open(CSV, encoding="utf-8-sig", newline="") as fh:
            rows = {r["pk"].strip(): r.get("Text") or "" for r in csv.DictReader(fh)}
        for needle in NEEDLES:
            print(f"  grounding {needle!r}: {rsite.count_occurrences(needle, rows)} "
                  f"occurrence(s) dans le CSV committé")


if __name__ == "__main__":
    unittest.main(verbosity=2)
