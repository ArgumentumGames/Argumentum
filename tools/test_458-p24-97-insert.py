#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Contrat de l'insertion triee par slot (P24-97, #458).

    python tools/test_458-p24-97-insert.py

POURQUOI. Mesuré par ai-01 le 06/12 : sur 9 PR prêtes, 5 seulement passent ensemble, et
chaque conflit est une rangée ajoutee AU MEME ENDROIT d'un fichier partagé. Git refuse deux
insertions au même point ; il fusionne sans rien dire deux insertions en deux points
différents. L'outil `tools/458-p24-97-insert.py` écrit donc chaque ajout à la place que lui
donne son SLOT (les deux premiers chiffres hexadecimaux du SHA-256 du nom du fichier), dans
une section balisée du fichier partagé.

CE QUI EST ÉPINGLÉ
   1. section — chaque index de record porte exactement une section d'index, et le workflow
      une section CI ; les deux sont bien formées (en-tête, ancres, ordre)
   2. rangée — une rangée de la section porte le slot de son nom, et les rangées sont dans
      l'ordre des slots (une rangée mal placée est vue)
   3. adoption — un fichier dont le nom porte une date du 2026-12-07 ou après est indexé
      dans la section, pas dans les tables d'avant (une rangée laissée dehors est vue)
   4. CI — un job déclaré hors de la section et absent de la liste des anciens est vu ;
      un job mal posé dans la section est vu
   5. témoins — deux branches qui ajoutent chacune une fiche, une rangée d'index et une
      suite CI fusionnent SANS CONFLIT dans les deux ordres (`git merge-tree`, sortie
      publiée) ; l'ancienne façon (rangée ajoutée au même endroit) CONFLITTE — le
      témoin inverse, sans quoi le « sans conflit » ne prouverait rien. Avec les ANCRES DE
      SEAU de l'index (P24-165, #458 — une rangée du tableau par seau, les mêmes seaux que
      la CI), deux rangées ajoutées à une section VIDE fusionnent dans les deux ordres, et
      la paire du 25/12 — #2726 modifie la rangée `7c`, #2729 ajoute la rangée `dc` juste
      derrière — aussi ; la même paire CONFLITTE sans les ancres. Ce qui reste : deux
      rangées du MÊME seau se rencontrent encore quand aucune rangée de ce seau ne les
      sépare (cas 25)
   6. limite — une section VIDE SANS ANCRES n'a qu'un intervalle : les deux premiers ajouts concurrents
      se rencontrent. Mesuré, pas caché
   7. identifiants — un identifiant de job que GitHub Actions refuse (qui ne commence pas par
      une lettre ou `_`) est vu par `check`, et l'outil refuse de l'écrire ; un identifiant déjà
      présent dans le workflow est refusé aussi (mesuré le 25/12, P24-160)
   8. lecteur — le lecteur de jobs voit tout identifiant que `JOB_KEY` accepte (`_` en tête
      compris), voit un job écrit en une ligne `cle: {…}`, et s'arrête à la fin du bloc `jobs:`
      (mesuré le 25/12, P24-166)
   9. casse — la casse ne distingue pas les identifiants de job : GitHub Actions REFUSE un
      workflow qui déclare deux jobs dont l'identifiant ne diffère que par la casse (mesuré le
      25/12, P24-166 : le parseur de GitHub répond 422 « is already defined »). `check` le
      signale, et `ci-job` refuse d'écrire la seconde

Les 5 et 6 sont des témoins inverses : l'instrument doit voir un conflit quand il y en a un.
Condition d'execution : std-lib seule, `git` present, hors ligne, aucun artefact.
"""
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKFLOW = ".github/workflows/python-tools-tests.yml"

# Les 26 jobs câblés AVANT P24-97 : ils restent hors de la section, la liste est fermée.
LEGACY_JOBS = (
    "accordion4-bs5-contract", "agent-docs-contracts", "crosslink-integrity",
    "cutover-day-controls-p2", "dataset-byte-contract", "dnn-2173-recette-articles",
    "dnn-i18n-offline", "eav-derive-run-registry", "eav-export-guards",
    "eav-reinject-guards", "fallacy-explorer-contract", "fallacies-i18n-hierarchy-contract",
    "font-coverage-probes", "mindmap-links-selftest", "page-title-articles-contract",
    "page-witness-contract", "p23-60-import-counts", "p23-66-csp-origins",
    "p23-69-app60-schema", "p23-70-fallacy-detail-contract", "pr-merge-gate-selftest",
    "r-site-git-s-verdict", "served-mindmap-inventory", "tree-guard-contract",
    "w2-42-pose-redirection-autotest", "w2-44-https-rewrite-contract",
)

_spec = importlib.util.spec_from_file_location("docs_index_contract",
                                               os.path.join(HERE, "test_docs-index-contract.py"))
index_contract = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(index_contract)

_spec_insert = importlib.util.spec_from_file_location("p24_97_insert",
                                                      os.path.join(HERE, "458-p24-97-insert.py"))
ins = importlib.util.module_from_spec(_spec_insert)
_spec_insert.loader.exec_module(ins)

docs = index_contract.docs
DATE_IN_NAME = re.compile(r"-(20\d\d-\d\d-\d\d)\.[A-Za-z0-9]+$")


# --- les helpers du contrat ---------------------------------------------------------

def git(root, *args):
    return subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True)


def section_range(raw):
    """(debut, fin) de la section d'index d'un README — la leve si elle n'y est pas."""
    lines = raw.split("\n")
    begin, end = ins.find_section(lines, ins.INDEX_BEGIN, ins.INDEX_END)
    return begin, end, lines


def rows_of(root, folder):
    """[(indice, ligne, cibles locales)] des lignes de tableau ou de liste d'un index."""
    raw = index_contract.read(root, folder + "/README.md")
    lines = docs.prose(raw).split("\n")
    out = []
    for i, line in enumerate(lines):
        if not line.lstrip().startswith(("|", "-", "*")):
            continue
        targets = []
        for target in docs.link_targets(line):
            path = docs.local_path(target)
            if path is None:
                continue
            where = path.lstrip("/") if path.startswith("/") else os.path.join(folder, path)
            where = os.path.normpath(where).replace(os.sep, "/")
            if docs.exists_exact(root, where):
                targets.append(where)
        if targets:
            out.append((i, line, targets))
    return out, raw


def dated(target):
    """La date qu'un nom de fichier porte en fin de nom, ou None."""
    match = DATE_IN_NAME.search(os.path.basename(target))
    return match.group(1) if match else None


def first_file_of(folder, targets):
    """La premiere cible qui est un fichier du dossier (pas un sous-dossier)."""
    for where in targets:
        if where.startswith(folder + "/") and not os.path.isdir(os.path.join(ROOT, *where.split("/"))):
            return where
    return None


# --- le dépôt réel --------------------------------------------------------------------

class DepotReel(unittest.TestCase):
    """Les index du dépôt et le workflow portent une section bien formée, et la règles d'adoption."""

    def test_01_every_index_carries_exactly_one_well_formed_section(self):
        folders = index_contract.indexes(ROOT)
        self.assertTrue(folders, "aucun index de record dans le dépôt")
        for folder in folders:
            raw = index_contract.read(ROOT, folder + "/README.md")
            problems = ins.index_problems(raw)
            self.assertEqual(problems, [], "%s : %s" % (folder, problems))

    def test_02_the_ci_section_holds_its_anchors_and_its_jobs(self):
        raw = index_contract.read(ROOT, WORKFLOW)
        self.assertEqual(ins.ci_problems(raw, LEGACY_JOBS), [])
        self.assertEqual(ins.ci_legacy_problems(raw, LEGACY_JOBS), [])

    def test_03_a_dated_file_is_indexed_in_a_section_not_in_the_older_tables(self):
        for folder in index_contract.indexes(ROOT):
            rows, raw = rows_of(ROOT, folder)
            begin, end, _ = section_range(raw)
            for i, line, targets in rows:
                subject = first_file_of(folder, targets)
                stamp = dated(subject) if subject else None
                if stamp and stamp >= ins.CUTOFF:
                    self.assertTrue(begin <= i <= end,
                                    "%s : la rangée de %s (%s) est hors de la section balisée"
                                    % (folder, subject, stamp))

    def test_04_the_site_index_carries_its_64_bucket_anchors(self):
        """P24-165 : le bloc `grain-fiches` de `docs/site/README.md` porte les ancres de seau
        que la section CI a déjà. Sans elles, #2726 (modifie la rangée `7c`) et #2729 (ajoute
        la rangée `dc` juste derrière) se sont heurtées le 25/12."""
        raw = index_contract.read(ROOT, "docs/site/README.md")
        labels = [label for _, label in ins.index_anchors(raw.split("\n"))]
        self.assertEqual(labels, ins.bucket_labels())
        self.assertEqual(len(labels), 64)
        self.assertEqual(ins.index_problems(raw), [])


# --- le mécanisme ----------------------------------------------------------------------

README_HEAD = ("# Area\n\n" + index_contract.MARKER + "\n\n"
                "| File | Status |\n|---|---|\n"
                "| [a.md](a.md) | `current` |\n"
                "| [b.md](b.md) | `current` |\n"
                "| [c.md](c.md) | `current` |\n")

# La prose d'un index ecrit avant P24-165 : son paragraphe de la limite est celui d'avant,
# celui que `index-anchors` reconnait et remplace.
LEGACY_PROSE = ins.INDEX_PROSE_HEAD + ins.INDEX_LIMIT_LEGACY + ins.INDEX_PROSE_TAIL


def seeded_readme(rows=("a.md", "b.md", "c.md", "d.md", "e.md", "f.md"), anchored=False):
    """Un index de témoin : trois fichiers cites, et la section deja peuplee.
    anchored=False : la forme SANS ancres, celle des index ecrits avant P24-165 : ses
    intervalles sont ses rangees, une section VIDE n'en a qu'un (cf. le cas limite).
    anchored=True : la forme que `init-index` ecrit depuis P24-165 (64 ancres de seau),
    obtenue par la migration de l'outil."""
    text = README_HEAD
    body = ""
    for name in sorted(rows, key=lambda n: (ins.slot_of(n), n)):
        body += ins.row_line(name, "2026-12-01", "current", "graine") + "\n"
    text += LEGACY_PROSE + "\n" + ins.INDEX_BEGIN + "\n" + "\n".join(ins.INDEX_HEADER) + \
        "\n" + body + ins.INDEX_END + "\n"
    return ins.anchor_index(text) if anchored else text


def seeded_workflow():
    """Un workflow de témoin : la section CI, 64 ancres, deux jobs dedans, un ancien dehors."""
    text = ("name: tools\n\non:\n  push:\n\njobs:\n  tree-guard-contract:\n"
            "    runs-on: ubuntu-latest\n    steps:\n      - run: echo legacy\n")
    text = ins.init_ci(text)
    first, second = two_buckets()
    for job in (first, second):
        text = ins.insert_ci_job(text, job, "Graine", "echo graine", [], "actions/checkout@0000000")
    return text


def row_line_at(text, name):
    """L'indice de ligne de la rangée de `name` après insertion."""
    new = ins.insert_index_row(text, name, "2026-12-07", "current", "temoin")
    for i, line in enumerate(new.split("\n")):
        match = ins.ROW.match(line)
        if match and match.group(2) == name:
            return i
    return None


def job_line_at(text, name):
    """L'indice de ligne du job `name` après insertion."""
    new = ins.insert_ci_job(text, name, "Témoin", "echo temoin", [], "actions/checkout@0000000")
    for i, line in enumerate(new.split("\n")):
        match = ins.JOB.match(line)
        if match and match.group(1) == name:
            return i
    return None


def lines_after(text, marker, extra):
    """Le texte avec les lignes `extra` insérées juste après la première ligne égale à `marker`."""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line == marker:
            return "\n".join(lines[:i + 1] + extra + lines[i + 1:])
    raise AssertionError("ligne absente du témoin : %r" % marker)


def keys_of(text):
    """Les clés des jobs que le lecteur voit, dans l'ordre du fichier."""
    return [name for _, name in ins.workflow_jobs(text.split("\n"))]


class Mecanisme(unittest.TestCase):
    """L'insertion triée : placement, refus, et ce qu'elle voit mal."""

    def test_10_two_rows_take_two_slots_and_the_section_holds(self):
        text = seeded_readme([])
        one = ins.insert_index_row(text, "2600-alpha.md", "2026-12-07", "current", "un")
        two = ins.insert_index_row(one, "2601-beta.md", "2026-12-08", "current", "deux")
        self.assertEqual(ins.index_problems(two), [])
        rows = ins.index_rows(two.split("\n"))
        keys = [(slot, name) for _, slot, name, _ in rows]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(keys), 2)

    def test_11_a_duplicate_is_refused_and_nothing_is_written(self):
        text = seeded_readme([])
        one = ins.insert_index_row(text, "2600-alpha.md", "2026-12-07", "current", "un")
        with self.assertRaises(ValueError):
            ins.insert_index_row(one, "2600-alpha.md", "2026-12-07", "current", "un")

    def test_12_the_contract_reddens_on_a_row_misplaced(self):
        text = seeded_readme([])
        one = ins.insert_index_row(text, "2600-alpha.md", "2026-12-07", "current", "un")
        two = ins.insert_index_row(one, "2601-beta.md", "2026-12-08", "current", "deux")
        self.assertEqual(ins.index_problems(two), [])
        # M1 : les deux rangées sont interverties
        lines = two.split("\n")
        first = next(i for i, l in enumerate(lines) if ins.ROW.match(l))
        second = next(i for i, l in enumerate(lines) if i > first and ins.ROW.match(l))
        lines[first], lines[second] = lines[second], lines[first]
        self.assertTrue(ins.index_problems("\n".join(lines)))
        # M2 : le slot écrit ne vaut pas le slot du nom
        lines = two.split("\n")
        for i, line in enumerate(lines):
            match = ins.ROW.match(line)
            if match:
                lines[i] = line.replace("`%s`" % match.group(1), "`00`", 1)
                break
        self.assertTrue(ins.index_problems("\n".join(lines)))
        # M3 : une rangée mal formée
        lines = two.split("\n")
        for i, line in enumerate(lines):
            if ins.ROW.match(line):
                lines[i] = "| `zz` | pas une rangée |"
                break
        self.assertTrue(ins.index_problems("\n".join(lines)))

    def test_13_the_ci_job_lands_in_front_of_its_anchor(self):
        text = seeded_workflow()
        self.assertEqual(ins.ci_problems(text, LEGACY_JOBS), [])
        new = ins.insert_ci_job(text, "p24-97-temoin", "Témoin", "echo temoin", [],
                                "actions/checkout@0000000")
        self.assertEqual(ins.ci_problems(new, LEGACY_JOBS), [])
        lines = new.split("\n")
        anchor = next(i for i, l in enumerate(lines) if l.strip() == "# --- slots %s ---"
                      % ins.bucket_of_name("p24-97-temoin"))
        job = next(i for i, l in enumerate(lines) if l == "  p24-97-temoin:")
        self.assertTrue(job < anchor)
        # M4 : le job est deplace dans un autre seau
        other = next(i for i, l in enumerate(lines) if l.strip() == "# --- slots 00-03 ---")
        moved = lines[:job] + lines[job + 1:other] + [lines[job]] + lines[other:]
        self.assertTrue(ins.ci_problems("\n".join(moved), LEGACY_JOBS))
        # M5 : un job declare hors de la section, et absent de la liste des anciens
        outside = new + "\n  p24-97-hors-section:\n    runs-on: ubuntu-latest\n    steps:\n"
        self.assertTrue(ins.ci_legacy_problems(outside, LEGACY_JOBS))
        self.assertEqual(ins.ci_legacy_problems(outside, LEGACY_JOBS + ("p24-97-hors-section",)), [])

    def test_14_the_tool_refuses_what_would_break_the_contract(self):
        text = seeded_readme([])
        with self.assertRaises(ValueError):
            ins.insert_index_row(text, "2600-alpha.md", "2026-12-07", "current", "un `current` ici")
        with self.assertRaises(ValueError):
            ins.insert_index_row(text, "2600-alpha.md", "2026-12-07", "current", "un | deux")

    def test_15_a_multi_step_job_does_not_swallow_the_new_job(self):
        """Defaut mesure le 2026-12-21 (P24-134) : quand le dernier job du seau a plusieurs
        pas separes par des lignes vides (w278-liens-owl-bench), l'outil posait le job neuf a
        la PREMIERE ligne vide, au milieu du job precedent — ses pas restants tombaient
        dans le job neuf. Le job neuf vient apres le dernier pas et devant l'ancre."""
        holder = "p24-97-temoin"
        label = ins.bucket_of_name(holder)
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
        newcomer = None
        for a in alphabet:
            for b in alphabet:
                if ins.bucket_of_name("p24-97-%s%s" % (a, b)) == label:
                    newcomer = "p24-97-%s%s" % (a, b)
                    break
            if newcomer:
                break
        self.assertTrue(newcomer, "aucun nom temoin dans le seau %s" % label)
        lines = seeded_workflow().split("\n")
        anchor = next(i for i, l in enumerate(lines) if l.strip() == "# --- slots %s ---" % label)
        holder_block = ["  %s:" % holder, "    name: T", "    runs-on: ubuntu-latest", "    steps:",
                        "      - name: un", "        run: echo un", "",
                        "      - name: deux", "        run: echo deux", ""]
        text = "\n".join(lines[:anchor] + holder_block + lines[anchor:])
        self.assertEqual(ins.ci_problems(text, LEGACY_JOBS), [])
        new = ins.insert_ci_job(text, newcomer, "Temoin", "echo temoin", [],
                                "actions/checkout@0000000")
        self.assertEqual(ins.ci_problems(new, LEGACY_JOBS), [])
        lines = new.split("\n")
        anchor = next(i for i, l in enumerate(lines) if l.strip() == "# --- slots %s ---" % label)
        job = next(i for i, l in enumerate(lines) if l == "  %s:" % newcomer)
        un = next(i for i, l in enumerate(lines) if l == "        run: echo un")
        deux = next(i for i, l in enumerate(lines) if l == "        run: echo deux")
        run = next(i for i, l in enumerate(lines) if l == '        run: "echo temoin"')
        self.assertTrue(un < deux < job < run < anchor,
                        "le job neuf doit suivre le dernier pas du job precedent, pas le couper")

    def test_16_the_tool_refuses_a_job_key_github_actions_refuses(self):
        """Defaut mesure le 2026-12-25 (P24-160) : un identifiant de job qui commence par un
        chiffre n'est pas « un job casse », c'est un workflow que GitHub Actions n'analyse pas
        (le run meurt sans aucun job). L'outil l'acceptait et l'ecrivait."""
        text = seeded_workflow()
        with self.assertRaises(ValueError):
            ins.insert_ci_job(text, "134-p24-160-banc", "Temoin", "echo temoin", [],
                              "actions/checkout@0000000")
        # rien n'a ete ecrit : le fichier de depart est intact
        self.assertEqual(text, seeded_workflow())

    def test_17_the_tool_refuses_a_job_key_already_present(self):
        """Defaut mesure le 2026-12-25 (P24-160) : `ci-job` ecrivait un second bloc sous un
        identifiant deja present. Le lecteur YAML garde la seconde declaration : le job reel
        disparaissait sans lever d'erreur. Rien n'est ecrit, et le refus le nomme."""
        text = seeded_workflow()
        premier, _ = two_buckets()
        with self.assertRaises(ValueError) as caught:
            ins.insert_ci_job(text, premier, "Temoin", "echo temoin", [],
                              "actions/checkout@0000000")
        self.assertIn(premier, str(caught.exception))

    def test_18_check_names_an_invalid_key_and_a_duplicate(self):
        """Defaut mesure le 2026-12-25 (P24-160) : `check` ne voyait ni un identifiant que
        GitHub Actions refuse, ni deux jobs de meme identifiant — 0 probleme dans les deux cas."""
        text = seeded_workflow()
        self.assertEqual(ins.ci_problems(text, LEGACY_JOBS), [])
        lines = text.split("\n")
        # M6 : un identifiant refuse par GitHub Actions, pose la ou l'outil l'aurait
        # pose (devant l'ancre de son seau) : sans la garde, `check` rendait VERT.
        refuse = "134-p24-160-banc"
        ancre = next(i for i, l in enumerate(lines)
                     if l.strip() == "# --- slots %s ---" % ins.bucket_of_name(refuse))
        invalide = lines[:ancre] + ["  %s:" % refuse, "    runs-on: ubuntu-latest",
                                    "    steps:"] + lines[ancre:]
        problemes = ins.ci_problems("\n".join(invalide), LEGACY_JOBS)
        self.assertEqual(len(problemes), 1, problemes)
        self.assertIn(refuse, problemes[0])
        self.assertIn("refuse par GitHub Actions", problemes[0])
        # M7 : deux jobs de meme identifiant
        job, name = ins.workflow_jobs(lines)[0]
        doublon = lines[:job + 1] + lines[job:]
        problemes = ins.ci_problems("\n".join(doublon), LEGACY_JOBS)
        self.assertEqual(len(problemes), 1, problemes)
        self.assertIn("%s est declare deux fois" % name, problemes[0])

    def test_19_the_reader_sees_a_key_that_starts_with_an_underscore(self):
        """Défaut mesuré le 2026-12-25 (P24-166) : le motif JOB ne reconnaissait pas un
        identifiant qui commence par `_`, alors que GitHub Actions l'accepte — JOB_KEY le dit.
        Un tel job était invisible : `check` ne le comptait pas, et `ci-job` en écrivait un
        second du même nom — la seconde déclaration remplace la première (P24-160)."""
        text = seeded_workflow()
        pose = lines_after(text, "jobs:", ["  _p24-166-sous-tiret:", "    runs-on: ubuntu-latest",
                                          "    steps:"])
        self.assertIn("_p24-166-sous-tiret", keys_of(pose))
        with self.assertRaises(ValueError) as caught:
            ins.insert_ci_job(pose, "_p24-166-sous-tiret", "Témoin", "echo temoin", [],
                              "actions/checkout@0000000")
        self.assertIn("_p24-166-sous-tiret", str(caught.exception))
        # L'outil écrit un tel identifiant quand il n'est pas là : GitHub Actions l'accepte
        # (regle de sa documentation — le refus d'un chiffre en tete est, lui, mesure, #2717).
        new = ins.insert_ci_job(text, "_p24-166-sous-tiret", "Témoin", "echo temoin", [],
                                "actions/checkout@0000000")
        self.assertEqual(ins.ci_problems(new, LEGACY_JOBS), [])

    def test_20_the_reader_sees_a_job_declared_on_one_line(self):
        """Défaut mesuré le 2026-12-25 (P24-166) : un job écrit en une ligne, `cle: {…}`,
        était invisible. Un identifiant refusé et un doublon sous cette forme passaient `check`."""
        text = seeded_workflow()
        une_ligne = "  p24-166-inline: {name: T, runs-on: ubuntu-latest, steps: [{run: echo un}]}"
        pose = lines_after(text, "jobs:", [une_ligne])
        self.assertIn("p24-166-inline", keys_of(pose))
        refuse = lines_after(pose, "jobs:", ["  134-p24-166-inline: {runs-on: ubuntu-latest}"])
        problemes = ins.ci_problems(refuse, LEGACY_JOBS)
        self.assertEqual(len(problemes), 1, problemes)
        self.assertIn("134-p24-166-inline", problemes[0])
        self.assertIn("refuse par GitHub Actions", problemes[0])
        doublon = lines_after(pose, "jobs:", [une_ligne])
        problemes = ins.ci_problems(doublon, LEGACY_JOBS)
        self.assertEqual(len(problemes), 1, problemes)
        self.assertIn("p24-166-inline est declare deux fois", problemes[0])
        # Dans la section, un job en une ligne est placé et compté comme les autres.
        lines = text.split("\n")
        ancres = [(i, l.strip()) for i, l in enumerate(lines) if ins.ANCHOR.match(l)]
        sienne = "# --- slots %s ---" % ins.bucket_of_name("p24-166-inline")
        sien = next(i for i, l in ancres if l == sienne)
        autre = next(i for i, l in ancres if l != sienne)
        mal_pose = lines[:autre] + [une_ligne] + lines[autre:]
        problemes = ins.ci_problems("\n".join(mal_pose), LEGACY_JOBS)
        self.assertEqual(len(problemes), 1, problemes)
        self.assertIn("p24-166-inline mal pose", problemes[0])
        bien_pose = "\n".join(lines[:sien] + [une_ligne] + lines[sien:])
        self.assertEqual(ins.ci_problems(bien_pose, LEGACY_JOBS), [])
        ancien = ins.ci_problems(bien_pose, LEGACY_JOBS + ("p24-166-inline",))
        self.assertEqual(len(ancien), 1, ancien)
        self.assertIn("p24-166-inline est dans la section ET dans la liste des anciens", ancien[0])

    def test_21_the_reader_stops_at_the_end_of_the_jobs_block(self):
        """Défaut mesuré le 2026-12-25 (P24-166) : le lecteur allait jusqu'à la FIN du fichier.
        Un bloc de premier niveau écrit après `jobs:` (`env:`, `concurrency:`…) a, lui aussi,
        des clés en retrait de deux espaces : une clé sans valeur était lue comme un job."""
        text = seeded_workflow()
        # Témoin : dans le bloc `jobs:`, la clé est vue.
        dans = lines_after(text, "jobs:", ["  p24-166-dans-le-bloc:", "    runs-on: ubuntu-latest"])
        self.assertIn("p24-166-dans-le-bloc", keys_of(dans))
        # Après un bloc de premier niveau, la même clé n'est pas un job.
        apres = dans + "\nenv:\n  P24_166_LANG: fr\n  p24-166-hors-du-bloc:\n"
        cles = keys_of(apres)
        self.assertIn("p24-166-dans-le-bloc", cles)
        self.assertNotIn("p24-166-hors-du-bloc", cles)
        self.assertEqual([p for p in ins.ci_problems(apres, LEGACY_JOBS)
                          if "p24-166-hors-du-bloc" in p], [])

    def test_22_two_keys_that_differ_only_by_case_are_the_same_job(self):
        """Mesuré le 2026-12-26 (P24-166) : GitHub Actions ne distingue pas la casse des
        identifiants de job. Une sonde jetable portant `p24-166-Sonde` et `p24-166-sonde` a été
        REFUSÉE par le parseur de GitHub (422 : « 'p24-166-sonde' is already defined »). Deux
        clés qui ne diffèrent que par la casse sont donc le même job : `check` doit le dire, et
        `ci-job` doit refuser d'écrire la seconde — le workflow ne serait pas analysé."""
        text = seeded_workflow()
        majuscule = ["  p24-166-Casse:", "    runs-on: ubuntu-latest"]
        minuscule = ["  p24-166-casse:", "    runs-on: ubuntu-latest"]
        pose = lines_after(text, "jobs:", majuscule + minuscule)
        problemes = [p for p in ins.ci_problems(pose, LEGACY_JOBS) if "p24-166-casse" in p]
        self.assertEqual(len(problemes), 1, problemes)
        self.assertIn("ne different que par la casse", problemes[0])
        self.assertIn("p24-166-Casse", problemes[0])
        # Témoin : la même clé écrite deux fois reste le doublon exact, et lui seul.
        doublon = lines_after(text, "jobs:", majuscule + majuscule)
        problemes = [p for p in ins.ci_problems(doublon, LEGACY_JOBS) if "p24-166-Casse" in p]
        self.assertEqual(len(problemes), 1, problemes)
        self.assertIn("est declare deux fois", problemes[0])
        # `ci-job` refuse d'écrire la variante de casse d'un job déjà là.
        with self.assertRaises(ValueError) as caught:
            ins.insert_ci_job(pose, "p24-166-casse", "Témoin", "echo temoin", [],
                              "actions/checkout@0000000")
        self.assertIn("p24-166-casse", str(caught.exception))
        self.assertIn("p24-166-Casse", str(caught.exception))


# --- les témoins : deux branches, les deux ordres, et l'ancienne façon -------------------

CANDIDATE_FILES = ("2600-alpha.md", "2601-beta.md", "2602-gamma.md", "2603-delta.md",
                   "2604-epsilon.md", "2605-zeta.md", "2606-eta.md", "2607-theta.md",
                   "2608-iota.md", "2609-kappa.md", "2610-lambda.md", "2611-mu.md",
                   "2612-nu.md", "2613-xi.md", "2614-omicron.md", "2615-pi.md",
                   "2616-rho.md", "2617-sigma.md", "2618-tau.md", "2619-upsilon.md",
                   "2620-phi.md", "2621-chi.md", "2622-psi.md", "2623-omega.md")
CANDIDATE_JOBS = ("p24-97-a", "p24-97-b", "p24-97-c", "p24-97-d", "p24-97-e", "p24-97-f",
                  "p24-97-g", "p24-97-h")


def two_buckets():
    """Deux cles de job dans deux seaux differents (le seau decide de la place)."""
    for a in CANDIDATE_JOBS:
        for b in CANDIDATE_JOBS:
            if a < b and ins.bucket_of_name(a) != ins.bucket_of_name(b):
                return a, b
    raise AssertionError("aucune paire de cles dans deux seaux differents")


def two_free_jobs(workflow):
    """Deux cles de job dans deux seaux differents, absentes du workflow de base."""
    present = set(name for _, name in ins.workflow_jobs(workflow.split("\n")))
    for a in CANDIDATE_JOBS:
        for b in CANDIDATE_JOBS:
            if a < b and a not in present and b not in present \
                    and ins.bucket_of_name(a) != ins.bucket_of_name(b):
                return a, b
    raise AssertionError("aucune paire de cles libres dans deux seaux differents")


def two_bucket_names():
    """Deux noms de fiche dans deux seaux differents (le seau decide de la ligne)."""
    for a in CANDIDATE_FILES:
        for b in CANDIDATE_FILES:
            if a < b and ins.bucket_of_name(a) != ins.bucket_of_name(b):
                return a, b
    raise AssertionError("aucun couple de noms dans deux seaux differents")


def same_bucket_names():
    """Deux noms de fiche dans le MEME seau — la limite qui reste."""
    for a in CANDIDATE_FILES:
        for b in CANDIDATE_FILES:
            if a < b and ins.bucket_of_name(a) == ins.bucket_of_name(b):
                return a, b
    raise AssertionError("aucun couple de noms dans le meme seau")


# --- les ancres de seau de l'index (P24-165, #458) ------------------------------------------

class Ancres(unittest.TestCase):
    """La forme ancree : ce que l'outil ecrit, ce qu'il refuse, et ce que `check` voit."""

    def test_30_init_index_writes_the_anchored_section(self):
        text = ins.init_index(README_HEAD)
        self.assertEqual(ins.index_problems(text), [])
        lines = text.split("\n")
        labels = [label for _, label in ins.index_anchors(lines)]
        self.assertEqual(labels, ins.bucket_labels())
        self.assertEqual(len(labels), 64)
        self.assertEqual(labels[0], "00-03")
        self.assertEqual(labels[-1], "fc-ff")
        self.assertEqual(ins.index_rows(lines), [])
        # 64 zones des le premier jour : les 24 candidates ne tombent pas au meme endroit.
        # Mesure : 16 seaux distincts pour ces 24 noms.
        where = set(row_line_at(text, name) for name in CANDIDATE_FILES)
        self.assertEqual(len(where), 16)

    def test_31_a_row_lands_in_its_bucket_in_front_of_its_anchor(self):
        text = seeded_readme(anchored=True)
        for name in CANDIDATE_FILES:
            text = ins.insert_index_row(text, name, "2026-12-07", "current", "témoin")
        self.assertEqual(ins.index_problems(text), [])
        lines = text.split("\n")
        rows = ins.index_rows(lines)
        keys = [(slot, name) for _, slot, name, _ in rows]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(rows), 6 + len(CANDIDATE_FILES))
        for i, slot, name, _ in rows:
            following = next(label for j, label in ins.index_anchors(lines) if j > i)
            self.assertEqual(following, ins.bucket_label(slot), name)

    def test_32_check_sees_a_broken_anchor_set(self):
        text = seeded_readme(anchored=True)
        self.assertEqual(ins.index_problems(text), [])
        lines = text.split("\n")
        anchors = ins.index_anchors(lines)
        held = [row[0] for row in ins.index_rows(lines)]
        # Les mutations portent sur des zones VIDES : le defaut est alors le seul probleme.
        free = [n for n in range(1, len(anchors) - 1)
                if not any(anchors[n - 1][0] < i < anchors[n + 1][0] for i in held)]
        self.assertTrue(free, "aucune paire de zones vides dans la section temoin")
        n = free[0]
        at, label = anchors[n]
        # M8 : une ancre absente
        problems = ins.index_problems("\n".join(lines[:at] + lines[at + 1:]))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(label, problems[0])
        self.assertIn("absentes", problems[0])
        # M9 : toutes les ancres sont la, deux voisines sont interverties
        swapped = list(lines)
        swapped[anchors[n][0]], swapped[anchors[n + 1][0]] = lines[anchors[n + 1][0]], lines[at]
        problems = ins.index_problems("\n".join(swapped))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(label, problems[0])
        self.assertIn("mauvais ordre", problems[0])
        # M10 : une ancre en double
        twice = lines[:at + 1] + [lines[at]] + lines[at + 1:]
        problems = ins.index_problems("\n".join(twice))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(label, problems[0])
        self.assertIn("en double", problems[0])
        # M11 : la derniere rangee, derriere la derniere ancre
        last = held[-1]
        moved = [line for i, line in enumerate(lines) if i != last]
        moved.insert(anchors[-1][0], lines[last])
        problems = ins.index_problems("\n".join(moved))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("est hors de son seau", problems[0])
        self.assertIn("apres la derniere", problems[0])
        # M12 : l'ancre ecrite comme P24-97 craignait — un commentaire seul sur sa ligne,
        # la forme qui coupe la table au rendu
        cut = list(lines)
        cut[at] = "<!-- slots %s -->" % label
        problems = ins.index_problems("\n".join(cut))
        self.assertEqual(len(problems), 2, problems)
        self.assertIn("ancre mal formee en ligne %d" % (at + 1), " ".join(problems))
        self.assertIn("absentes ['%s']" % label, " ".join(problems))

    def test_37_an_anchor_is_a_row_of_the_table(self):
        """P24-97 n'avait pas mis d'ancres dans les index : un commentaire seul sur sa ligne
        coupe la table au rendu GFM. L'ancre est donc une RANGEE — une barre en tete et en
        queue, autant de cellules que l'en-tete — et le motif qui la relit l'exige."""
        row = ins.anchor_row("00-03")
        self.assertTrue(row.startswith("| ") and row.endswith(" |"), row)
        self.assertEqual(row.count("|") - 1, ins.INDEX_HEADER[0].count("|") - 1)
        self.assertEqual(ins.INDEX_ANCHOR.match(row).groups(), ("00", "03"))
        # le commentaire seul sur sa ligne n'est PAS une ancre : il couperait la table
        self.assertIsNone(ins.INDEX_ANCHOR.match("<!-- slots 00-03 -->"))
        # une cellule de moins, une de plus : plus une rangée de CETTE table
        self.assertIsNone(ins.INDEX_ANCHOR.match("| `00-03` | <!-- slots 00-03 --> | | |"))
        self.assertIsNone(ins.INDEX_ANCHOR.match("| `00-03` | <!-- slots 00-03 --> | | | | |"))

    def test_33_the_migration_keeps_every_line_and_adds_the_64_anchors(self):
        old = seeded_readme()
        new = ins.anchor_index(old)
        # la prose : le paragraphe de la limite change de sens
        prose = old.replace(ins.INDEX_LIMIT_LEGACY, ins.INDEX_LIMIT)
        self.assertNotEqual(prose, old)
        self.assertEqual(ins.index_problems(new), [])
        self.assertEqual(len(new.split("\n")), len(prose.split("\n")) + 64)
        stripped = "\n".join(line for line in new.split("\n") if not ins.INDEX_ANCHOR.match(line))
        # Tout est a l'octet pres, sauf ce paragraphe.
        self.assertEqual(stripped, prose)
        # refus : la section porte deja ses ancres
        with self.assertRaises(ValueError) as caught:
            ins.anchor_index(new)
        self.assertIn("deja ses ancres", str(caught.exception))
        # refus : une section mal triee ne se migre pas
        lines = old.split("\n")
        first = next(i for i, line in enumerate(lines) if ins.ROW.match(line))
        second = next(i for i, line in enumerate(lines) if i > first and ins.ROW.match(line))
        lines[first], lines[second] = lines[second], lines[first]
        with self.assertRaises(ValueError) as caught:
            ins.anchor_index("\n".join(lines))
        self.assertIn("pas saine", str(caught.exception))
        # refus : pas de section du tout
        with self.assertRaises(ValueError):
            ins.anchor_index(README_HEAD)

    def test_34_a_migrated_index_equals_a_fresh_one(self):
        """Un index migre et un index neuf portent la meme forme : une seule facon d'etre
        ancree, quelqu'en soit le chemin."""
        names = list(CANDIDATE_FILES[:9])
        fresh = ins.init_index(README_HEAD)
        for name in names:
            fresh = ins.insert_index_row(fresh, name, "2026-12-01", "current", "graine")
        self.assertEqual(fresh, ins.anchor_index(seeded_readme(names)))

    def test_35_nothing_is_written_without_the_anchor_of_its_bucket(self):
        text = seeded_readme(anchored=True)
        name = CANDIDATE_FILES[0]
        label = ins.bucket_of_name(name)
        lines = text.split("\n")
        at = next(i for i, other in ins.index_anchors(lines) if other == label)
        broken = "\n".join(lines[:at] + lines[at + 1:])
        self.assertTrue(ins.index_problems(broken))
        with self.assertRaises(ValueError) as caught:
            ins.insert_index_row(broken, name, "2026-12-07", "current", "témoin")
        self.assertIn(label, str(caught.exception))
        self.assertIn("complete", str(caught.exception))
        # par la ligne de commande : refus (code 2), et le fichier est intact
        root = tempfile.mkdtemp(prefix="p24-165-refus-")
        try:
            path = os.path.join(root, "README.md")
            with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(broken)
            out = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(HERE, "458-p24-97-insert.py"),
                                  "index-row", path, "--file", name, "--date", "2026-12-07",
                                  "--status", "current", "--what", "temoin"],
                                 capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
            with io.open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), broken)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_36_the_command_line_migrates_once_then_refuses(self):
        root = tempfile.mkdtemp(prefix="p24-165-migration-")
        try:
            path = os.path.join(root, "README.md")
            with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(seeded_readme())
            tool = [sys.executable, "-I", "-X", "utf8", os.path.join(HERE, "458-p24-97-insert.py")]
            out = subprocess.run(tool + ["index-anchors", path], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
            self.assertIn("64 ancres de seau posees", out.stdout)
            self.assertIn("6 rangees conservees", out.stdout)
            self.assertNotIn("pas ete reconnu", out.stdout)
            with io.open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), ins.anchor_index(seeded_readme()))
            out = subprocess.run(tool + ["check", path], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
            # une seconde migration est refusee, et n'ecrit rien
            out = subprocess.run(tool + ["index-anchors", path], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
            self.assertIn("deja ses ancres", out.stdout)
            with io.open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), ins.anchor_index(seeded_readme()))
        finally:
            shutil.rmtree(root, ignore_errors=True)


class Temoins(unittest.TestCase):
    """Deux branches témoins, dans les deux ordres — et le témoin inverse."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="p24-97-temoin-")
        self.git("init", "-q", "-b", "main")
        self.write("docs/area/README.md", seeded_readme())
        for name in ("a.md", "b.md", "c.md", "d.md", "e.md", "f.md"):
            self.write("docs/area/%s" % name, "# %s\n" % name)
        self.write(WORKFLOW, seeded_workflow())
        self.git("add", "-A")
        self.commit("base")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def git(self, *args):
        return subprocess.run(["git", "-C", self.root] + list(args), capture_output=True, text=True)

    def commit(self, message):
        out = subprocess.run(["git", "-C", self.root, "-c", "user.name=temoin",
                              "-c", "user.email=temoin@example.invalid", "commit", "-q", "-m", message],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)

    def write(self, rel, text):
        full = os.path.join(self.root, *rel.split("/"))
        if not os.path.isdir(os.path.dirname(full)):
            os.makedirs(os.path.dirname(full))
        with io.open(full, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def read(self, rel):
        with io.open(os.path.join(self.root, *rel.split("/")), encoding="utf-8") as handle:
            return handle.read()

    def branch(self, name, readme, workflow):
        self.git("checkout", "-q", "-b", name)
        self.write("docs/area/README.md", readme)
        self.write(WORKFLOW, workflow)
        self.git("add", "-A")
        self.commit(name)
        return self.git("rev-parse", "HEAD").stdout.strip()

    def pick(self):
        """Le couple de noms dont les insertions tombent a deux endroits distincts et
        separes par au moins une ligne deja presente."""
        base_readme = seeded_readme()
        base_workflow = seeded_workflow()
        files = None
        for a in CANDIDATE_FILES:
            for b in CANDIDATE_FILES:
                if a >= b:
                    continue
                first, second = row_line_at(base_readme, a), row_line_at(base_readme, b)
                if first is None or second is None or first == second:
                    continue
                files = (a, b)
                break
            if files:
                break
        jobs = None
        # Les cles deja posees dans le workflow de base ne sont pas candidates : depuis P24-160
        # l'outil refuse un identifiant deja present (avant, le temoin doublait `p24-97-a` et
        # `p24-97-b` sans le savoir).
        presentes = set(name for _, name in ins.workflow_jobs(base_workflow.split("\n")))
        for a in CANDIDATE_JOBS:
            for b in CANDIDATE_JOBS:
                if a >= b or a in presentes or b in presentes:
                    continue
                if ins.bucket_of_name(a) == ins.bucket_of_name(b):
                    continue
                jobs = (a, b)
                break
            if jobs:
                break
        self.assertTrue(files and jobs, "aucun couple de noms dans deux intervalles distincts")
        return files, jobs

    def make_witness(self, name_file, name_job, other_file, other_job, old_way=False):
        """Une branche temoin : une fiche, une rangee d'index, une suite CI."""
        readme = self.read("docs/area/README.md")
        workflow = self.read(WORKFLOW)
        if old_way:
            readme = readme.replace(ins.INDEX_BEGIN,
                                    "| [%s](%s) | 2026-12-07 | `current` | ancien |\n%s"
                                    % (name_file, name_file, ins.INDEX_BEGIN))
            workflow = workflow + "\n  %s:\n    runs-on: ubuntu-latest\n    steps:\n" \
                                   "      - run: echo ancien\n" % name_job
        else:
            readme = ins.insert_index_row(readme, name_file, "2026-12-07", "current", "temoin")
            workflow = ins.insert_ci_job(workflow, name_job, "Témoin", "echo temoin", [],
                                         "actions/checkout@0000000")
        self.write("docs/area/%s" % name_file, "# temoin\n")
        return readme, workflow

    def test_20_two_witness_branches_merge_in_both_orders(self):
        (file_a, file_b), (job_a, job_b) = self.pick()
        self.git("checkout", "-q", "main")
        readme_a, workflow_a = self.make_witness(file_a, job_a, file_b, job_b)
        head_a = self.branch("temoin-a", readme_a, workflow_a)
        self.git("checkout", "-q", "main")
        readme_b, workflow_b = self.make_witness(file_b, job_b, file_a, job_a)
        head_b = self.branch("temoin-b", readme_b, workflow_b)
        self.git("checkout", "-q", "main")
        for first, second in ((head_a, head_b), (head_b, head_a)):
            out = self.git("merge-tree", "--write-tree", first, second)
            self.assertEqual(out.returncode, 0,
                             "merge-tree %s %s : %s" % (first[:8], second[:8], out.stdout))
            self.assertNotIn("CONFLICT", out.stdout)
            print("temoin : merge-tree %s %s -> sans conflit" % (first[:8], second[:8]))

    def test_21_the_old_way_still_conflicts(self):
        """Le temoin inverse : sans le tri, les deux branches ecrivent au meme endroit."""
        (file_a, file_b), (job_a, job_b) = self.pick()
        self.git("checkout", "-q", "main")
        readme_a, workflow_a = self.make_witness(file_a, job_a, file_b, job_b, old_way=True)
        head_a = self.branch("ancien-a", readme_a, workflow_a)
        self.git("checkout", "-q", "main")
        readme_b, workflow_b = self.make_witness(file_b, job_b, file_a, job_a, old_way=True)
        head_b = self.branch("ancien-b", readme_b, workflow_b)
        self.git("checkout", "-q", "main")
        out = self.git("merge-tree", "--write-tree", head_a, head_b)
        self.assertNotEqual(out.returncode, 0,
                            "l'ancienne façon ne conflicte plus : le témoin ne prouve rien")
        print("temoin inverse : merge-tree (ancienne façon) -> conflit")

    def test_22_an_empty_section_still_collides_once(self):
        """La limite mesuree : une section VIDE n'a qu'un intervalle."""
        self.git("checkout", "-q", "main")
        self.write("docs/area/README.md", seeded_readme([]))
        self.git("add", "-A")
        self.commit("base-vide")
        base = self.git("rev-parse", "HEAD").stdout.strip()
        heads = []
        for name, other in (("vide-a", "2600-alpha.md"), ("vide-b", "2601-beta.md")):
            self.git("checkout", "-q", "-b", name, base)
            readme = ins.insert_index_row(self.read("docs/area/README.md"), other,
                                          "2026-12-07", "current", "temoin")
            self.write("docs/area/README.md", readme)
            self.write("docs/area/%s" % other, "# temoin\n")
            self.git("add", "-A")
            self.commit(name)
            heads.append(self.git("rev-parse", "HEAD").stdout.strip())
        self.git("checkout", "-q", "main")
        out = self.git("merge-tree", "--write-tree", heads[0], heads[1])
        self.assertNotEqual(out.returncode, 0,
                            "la limite mesuree n'a plus lieu d'etre : le tableau change de forme")
        print("limite : deux premieres rangees dans une section vide SANS ANCRES -> conflit")

    # --- P24-165 : la forme ancree ------------------------------------------------------

    def codes_of_two_additions(self, readme, names, tag):
        """Deux branches qui ajoutent chacune une rangee (et sa fiche) sur `readme` : les
        codes de sortie de `git merge-tree --write-tree`, dans les deux ordres."""
        self.git("checkout", "-q", "main")
        self.write("docs/area/README.md", readme)
        self.git("add", "-A")
        self.commit("base-%s" % tag)
        base = self.git("rev-parse", "HEAD").stdout.strip()
        heads = []
        for k, name in enumerate(names):
            self.git("checkout", "-q", "-b", "%s-%d" % (tag, k), base)
            self.write("docs/area/README.md", ins.insert_index_row(
                self.read("docs/area/README.md"), name, "2026-12-26", "current", "temoin"))
            self.write("docs/area/%s" % name, "# temoin\n")
            self.git("add", "-A")
            self.commit("%s-%d" % (tag, k))
            heads.append(self.git("rev-parse", "HEAD").stdout.strip())
        self.git("checkout", "-q", "main")
        return [self.git("merge-tree", "--write-tree", one, two).returncode
                for one, two in ((heads[0], heads[1]), (heads[1], heads[0]))]

    def codes_of_a_modified_row_and_an_added_one(self, readme, mail, mobile, tag):
        """La paire du 25/12 : une branche MODIFIE la rangee de `mail` (#2726), l'autre AJOUTE
        celle de `mobile` par l'outil (#2729). Codes de sortie des deux ordres de fusion."""
        self.git("checkout", "-q", "main")
        self.write("docs/area/README.md", readme)
        self.git("add", "-A")
        self.commit("base-%s" % tag)
        base = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("checkout", "-q", "-b", "%s-modifie" % tag, base)
        lines = readme.split("\n")
        at = next(i for i, line in enumerate(lines)
                  if ins.ROW.match(line) and ins.ROW.match(line).group(2) == mail)
        lines[at] = ins.row_line(mail, "2026-12-24 -> 12-27", "current", "W2-83 : la fiche a change")
        self.write("docs/area/README.md", "\n".join(lines))
        self.git("add", "-A")
        self.commit("%s-modifie" % tag)
        head_a = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("checkout", "-q", "-b", "%s-ajoute" % tag, base)
        self.write("docs/area/README.md", ins.insert_index_row(
            readme, mobile, "2026-12-25", "current", "W2-100 : temoin"))
        self.write("docs/site/%s" % mobile, "# temoin\n")
        self.git("add", "-A")
        self.commit("%s-ajoute" % tag)
        head_b = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("checkout", "-q", "main")
        return [self.git("merge-tree", "--write-tree", one, two).returncode
                for one, two in ((head_a, head_b), (head_b, head_a))]

    def test_23_an_empty_anchored_section_no_longer_meets_two_rows_of_two_buckets(self):
        """P24-165 : une section vide SANS ancres n'a qu'un intervalle (cas 22). Avec ses 64
        ancres de seau elle en a 64 : deux rangees de deux seaux differents ne se rencontrent
        plus. La MEME paire de noms — celle du cas 22 — conflitte sans les ancres."""
        first, second = two_bucket_names()
        self.assertEqual((first, second), ("2600-alpha.md", "2601-beta.md"))
        legacy = seeded_readme([])
        anchored = ins.anchor_index(legacy)
        self.assertEqual(ins.index_problems(anchored), [])
        self.assertNotEqual(ins.bucket_of_name(first), ins.bucket_of_name(second))
        codes = self.codes_of_two_additions(legacy, (first, second), "vide-sans-ancres")
        self.assertNotEqual(codes, [0, 0], "sans ancres, la section vide doit se rencontrer")
        codes = self.codes_of_two_additions(anchored, (first, second), "vide-ancree")
        self.assertEqual(codes, [0, 0],
                         "deux seaux differents doivent fusionner dans les deux ordres")
        print("temoin : section VIDE ancree, deux seaux differents -> sans conflit dans les deux ordres")

    def test_24_the_pair_of_the_25th_no_longer_conflicts(self):
        """La paire rapportee par ai-01 dans #458 : #2726 MODIFIE la rangee `7c`, #2729 AJOUTE
        la rangee `dc`. Sans ancres, l'ajout tombe sur la ligne qui suit la rangee modifiee :
        conflit. Avec les ancres, la rangee `dc` se pose dans son seau, `dc-df`, loin de `7c`."""
        mail = "2642-w283-mailchimp-journal-2026-12-24.md"
        mobile = "2472-w2-100-mobile-articles-2026-12-25.md"
        base_names = ["2642-w280-garde-anti-robot-formulaire-contact-2026-12-19.md",
                      "2642-w284-formulaire-utilisable-apres-erreur-2026-12-21.md",
                      mail,
                      "2642-w281-bouton-envoi-formulaire-contact-2026-12-20.md"]
        self.assertEqual([ins.slot_of(name) for name in base_names], ["2f", "6f", "7c", "e4"])
        self.assertEqual(ins.slot_of(mobile), "dc")
        self.assertEqual((ins.bucket_of_name(mail), ins.bucket_of_name(mobile)),
                         ("7c-7f", "dc-df"))
        codes = self.codes_of_a_modified_row_and_an_added_one(
            seeded_readme(base_names), mail, mobile, "paire-25-sans-ancres")
        self.assertNotEqual(codes, [0, 0], "sans ancres, la paire du 25/12 doit se rencontrer")
        codes = self.codes_of_a_modified_row_and_an_added_one(
            seeded_readme(base_names, anchored=True), mail, mobile, "paire-25-ancree")
        self.assertEqual(codes, [0, 0],
                         "avec les ancres, la paire du 25/12 doit fusionner dans les deux ordres")
        print("temoin : la paire du 25/12 (rangee modifiee + rangee ajoutee) -> sans conflit "
              "dans les deux ordres avec les ancres, conflit sans")

    def test_25_two_rows_of_the_same_bucket_still_meet(self):
        """La limite qui RESTE, mesuree : deux rangees du MEME seau ecrivent sur la meme ligne
        tant qu'aucune rangee de ce seau ne les separe — 1 paire sur 64, table vide."""
        first, second = same_bucket_names()
        anchored = ins.anchor_index(seeded_readme([]))
        codes = self.codes_of_two_additions(anchored, (first, second), "meme-seau")
        self.assertNotEqual(codes, [0, 0],
                            "la limite mesuree n'a plus lieu d'etre : le tableau change de forme")
        print("limite : deux rangees du MEME seau dans une section vide ancree -> conflit")

    def test_26_the_two_witness_branches_merge_on_an_anchored_index_too(self):
        """Le temoin du cas 20 sur la forme ancree : une fiche, une rangee d'index et une suite
        CI par branche, sur un index deja peuple."""
        file_a, file_b = two_bucket_names()
        self.git("checkout", "-q", "main")
        job_a, job_b = two_free_jobs(self.read(WORKFLOW))
        self.write("docs/area/README.md", ins.anchor_index(self.read("docs/area/README.md")))
        self.git("add", "-A")
        self.commit("base-ancree")
        self.git("checkout", "-q", "-b", "temoin-ancre-a")
        readme_a, workflow_a = self.make_witness(file_a, job_a, file_b, job_b)
        head_a = self.branch("temoin-ancre-a", readme_a, workflow_a)
        self.git("checkout", "-q", "main")
        readme_b, workflow_b = self.make_witness(file_b, job_b, file_a, job_a)
        head_b = self.branch("temoin-ancre-b", readme_b, workflow_b)
        self.git("checkout", "-q", "main")
        for first, second in ((head_a, head_b), (head_b, head_a)):
            out = self.git("merge-tree", "--write-tree", first, second)
            self.assertEqual(out.returncode, 0,
                             "merge-tree %s %s : %s" % (first[:8], second[:8], out.stdout))
            self.assertNotIn("CONFLICT", out.stdout)
            print("temoin : merge-tree %s %s (index ancree) -> sans conflit" % (first[:8], second[:8]))


# --- le YAML ecrit par l'outil (P24-198, #1460) --------------------------------------------
#
# Le banc ne depend d'aucun paquet tiers : son propre lecteur de valeurs entre guillemets
# est ecrit ici, et PyYAML, QUAND IL EST PRESENT, en est la confirmation independante.
# Le banc dit toujours quel instrument il a employe ; il ne se tait jamais.

try:
    import yaml
except ImportError:
    yaml = None

LECTEUR = "pyyaml" if yaml is not None else "lecteur du banc"

WORKFLOWS_RELPATH = ".github/workflows"


def workflows_reels(root):
    """[(nom, chemin)] des fichiers de workflow du depot, dans l'ordre."""
    dossier = os.path.join(root, WORKFLOWS_RELPATH)
    return [(n, os.path.join(dossier, n))
            for n in sorted(os.listdir(dossier)) if n.endswith((".yml", ".yaml"))]


def valeur_guillemet(ligne):
    """La valeur d'un scalaire YAML ecrit entre guillemets doubles, lue par le lecteur du
    banc. Les seuls echappements que l'ecrit l'outil sont `\\"` et `\\\\`."""
    pos = ligne.find(":")
    if pos < 0:
        raise ValueError("pas de separateur : %r" % ligne)
    valeur = ligne[pos + 1:].strip()
    if len(valeur) < 2 or not valeur.startswith('"') or not valeur.endswith('"'):
        raise ValueError("pas un scalaire entre guillemets : %r" % ligne)
    corps = valeur[1:-1]
    out = []
    i = 0
    while i < len(corps):
        caractere = corps[i]
        if caractere == "\\" and i + 1 < len(corps) and corps[i + 1] in ('"', "\\"):
            out.append(corps[i + 1])
            i += 2
            continue
        out.append(caractere)
        i += 1
    return "".join(out)


def _separateur(corps):
    """L'indice du separateur `:` d'une ligne de mapping, ou -1. Le separateur est le
    premier `:` suivi d'une espace ou en fin de ligne, HORS guillemets."""
    dans = None
    for i, caractere in enumerate(corps):
        if dans is not None:
            if caractere == dans:
                dans = None
            continue
        if caractere in ('"', "'"):
            dans = caractere
            continue
        if caractere == ":" and (i + 1 == len(corps) or corps[i + 1] in " \t"):
            return i
    return -1


def _sans_commentaire(valeur):
    """La valeur sans son commentaire terminal (un ` #` hors guillemets)."""
    dans = None
    for i, caractere in enumerate(valeur):
        if dans is not None:
            if caractere == dans:
                dans = None
            continue
        if caractere in ('"', "'"):
            dans = caractere
            continue
        if caractere == "#" and i > 0 and valeur[i - 1] in " \t":
            return valeur[:i].strip()
    return valeur


def _saute_bloc(lignes, i, indent):
    """L'indice de la premiere ligne qui n'appartient plus au bloc litteral ouvert a
    `indent`. Le contenu d'un bloc litteral n'est pas une valeur : un `:` y est du texte."""
    while i < len(lignes):
        ligne = lignes[i]
        if not ligne.strip():
            i += 1
            continue
        if len(ligne) - len(ligne.lstrip(" ")) > indent:
            i += 1
            continue
        break
    return i


def valeurs_dangereuses(texte):
    """Les valeurs NON quotees qui portent `: ` — la classe que le YAML refuse.

    Un scalaire simple s'ecrit `cle: valeur` ; la valeur s'arrete au premier ` #` (un
    commentaire). Un `:` suivi d'une espace, dans une valeur non quotee, casse le
    fichier. Sont exclus : les valeurs deja entre guillemets, les collections en flux
    (`{...}`, `[...]`), les ancres et les balises (`&`, `*`, `!`), et les blocs litteraux
    (`|`, `>`) dont le contenu n'est pas une valeur.

    Rend [(ligne, cle, valeur)] — la ligne est celle du fichier, en base 1."""
    out = []
    lignes = texte.split("\n")
    i = 0
    while i < len(lignes):
        ligne = lignes[i].rstrip()
        numero = i + 1
        i += 1
        contenu = ligne.strip()
        if not contenu or contenu.startswith("#"):
            continue
        indent = len(ligne) - len(ligne.lstrip(" "))
        corps = contenu
        if corps.startswith("- "):
            corps = corps[2:].strip()
            indent += 2
        pos = _separateur(corps)
        if pos < 0:
            continue
        cle = corps[:pos].strip()
        valeur = corps[pos + 1:].strip()
        if not cle:
            continue
        if valeur.startswith(("|", ">")):
            i = _saute_bloc(lignes, i, indent)
            continue
        if valeur.startswith(('"', "'", "{", "[", "&", "*", "!")):
            continue
        valeur = _sans_commentaire(valeur)
        if ": " in valeur:
            out.append((numero, cle, valeur))
    return out


class YamlEcrit(unittest.TestCase):
    """Le YAML que l'outil ecrit, et celui du depot : ils se chargent (P24-198, #1460).

    Un titre ecrit sans guillemets qui porte `: ` casse le workflow entier : PyYAML leve
    `ScannerError: mapping values are not allowed here` et GitHub Actions refuse le
    fichier. Rien en CI ne lisait les workflows comme du YAML : c'est ce que ces cas
    ajoutent."""

    def test_40_le_titre_et_la_commande_sont_entre_guillemets(self):
        bloc = "\n".join(ins.job_block("p24-198-x", "Garde : le titre", "echo un",
                                        [], "actions/checkout@0000000"))
        self.assertIn('name: "Garde : le titre"', bloc)
        self.assertIn('- name: "Garde : le titre"', bloc)
        self.assertIn('run: "echo un"', bloc)
        self.assertEqual(valeurs_dangereuses(bloc), [],
                         "le bloc ecrit par l'outil porte une valeur non quotee qui porte `: `")

    def test_41_la_valeur_relu_vaut_le_titre(self):
        for titre in ("Garde : le titre", 'Un "guillemet"', "une barre \\ oblique", "simple"):
            bloc = "\n".join(ins.job_block("p24-198-x", titre, "echo un", [],
                                           "actions/checkout@0000000"))
            lignes = [l for l in bloc.split("\n") if l.strip().startswith("name:")]
            self.assertEqual(len(lignes), 1, "le bloc ne porte pas un seul `name:`")
            self.assertEqual(valeur_guillemet(lignes[0]), titre)

    def test_42_le_temoin_non_quote_casse_le_yaml(self):
        """Le temoin inverse : l'ecriture d'AVANT (sans guillemets) est VUE par le
        detecteur, et PyYAML la refuse. Le detecteur voit le fait, pas une signature."""
        ancien = ("  p24-198-x:\n"
                  "    name: Garde : le titre\n"
                  "    runs-on: ubuntu-latest\n"
                  "    steps:\n"
                  "      - name: Checkout\n"
                  "        uses: actions/checkout@0000000\n"
                  "      - name: Garde : le titre\n"
                  "        run: echo un\n")
        dangers = valeurs_dangereuses(ancien)
        self.assertTrue(dangers,
                        "le detecteur ne voit pas la valeur non quotee qui porte `: `")
        if yaml is not None:
            with self.assertRaises(yaml.YAMLError):
                yaml.safe_load(ancien)

    def test_43_le_detecteur_voit_les_quatre_formes(self):
        """Le detecteur est eprouve sur les formes qu'il doit voir et ne pas voir."""
        self.assertEqual(len(valeurs_dangereuses("    name: Garde : le titre\n")), 1)
        self.assertEqual(valeurs_dangereuses('    name: "Garde : le titre"\n'), [])
        self.assertEqual(valeurs_dangereuses("    run: echo a:b\n"), [])
        self.assertEqual(valeurs_dangereuses(
            "  p24-198-inline: {name: T, runs-on: ubuntu-latest}\n"), [])
        self.assertEqual(valeurs_dangereuses(
            "        run: |\n          echo \"une : deux\"\n          echo \"trois : quatre\"\n"), [])
        self.assertEqual(valeurs_dangereuses("        # une : deux\n"), [])

    def test_44_un_saut_de_ligne_est_refuse(self):
        for valeur in ("un\ndeux", "un\r\ndeux"):
            with self.assertRaises(ValueError):
                ins.yaml_guillemet(valeur)

    def test_45_le_bloc_insere_se_charge_comme_un_workflow(self):
        bloc = "\n".join(ins.job_block("p24-198-x", "Garde : le titre", "echo un", [],
                                       "actions/checkout@0000000"))
        fichier = "name: t\non: [push]\njobs:\n" + bloc
        if yaml is not None:
            data = yaml.safe_load(fichier)
            self.assertEqual(data["jobs"]["p24-198-x"]["name"], "Garde : le titre")
            self.assertEqual(data["jobs"]["p24-198-x"]["steps"][1]["name"],
                             "Garde : le titre")
        else:
            self.assertEqual(valeurs_dangereuses(fichier), [])

    def test_46_aucun_workflow_du_depot_ne_porte_le_defaut(self):
        for nom, chemin in workflows_reels(ROOT):
            with open(chemin, encoding="utf-8") as f:
                texte = f.read()
            dangers = valeurs_dangereuses(texte)
            self.assertEqual(dangers, [], "%s : %s" % (nom, dangers[:3]))

    def test_47_chaque_workflow_du_depot_se_charge(self):
        """Le controle que la CI n'avait pas : chaque fichier de `.github/workflows/`
        se charge comme du YAML et porte des jobs."""
        for nom, chemin in workflows_reels(ROOT):
            with open(chemin, encoding="utf-8") as f:
                texte = f.read()
            if yaml is None:
                # Sans PyYAML, le banc ne peut pas charger le fichier : il exige la
                # classe de defaut qu'il sait voir, et il le DIT.
                self.assertEqual(valeurs_dangereuses(texte), [], nom)
                continue
            data = yaml.safe_load(texte)
            self.assertIsInstance(data, dict, "%s : le fichier ne charge pas comme une table" % nom)
            self.assertTrue(data.get("jobs"), "%s : aucun job" % nom)
        print("LECTEUR : %s (%d workflow(s) lus)" % (LECTEUR, len(workflows_reels(ROOT))))


if __name__ == "__main__":
    unittest.main()
