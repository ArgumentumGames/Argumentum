#!/usr/bin/env python3
"""Contrat de `tools/2539-crosslink-obstructions-check.py` (#2539). Bibliothèque standard, hors ligne.

    python tools/test_2539-crosslink-obstructions-check.py

Trois terrains : les CSV du dépôt contre la liste connue ; un corpus fabriqué qui porte un cas de chaque
obstruction ; les CSV du dépôt modifiés en mémoire, comme le ferait une PR. Les mutants retirent ensuite
une à une les gardes du contrôle : chacun doit faire échouer au moins un scénario.
"""
import csv
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "2539-crosslink-obstructions-check.py")
FILES = {layer: os.path.join(HERE, "..", "Cards", "Fallacies", "Argumentum %s - Taxonomy.csv" % name)
         for layer, name in (("fallacies", "Fallacies"), ("virtues", "Virtues"))}
LIVE = {layer: open(path, "rb").read() for layer, path in FILES.items()}


def load(swap=None):
    """Le contrôle, tel quel ou avec un remplacement de source (qui doit exister une seule fois)."""
    with io.open(SOURCE, encoding="utf-8") as handle:
        source = handle.read()
    if swap:
        if source.count(swap[0]) != 1:
            raise AssertionError("mutant mal formé : %r trouvé %d fois" % (swap[0], source.count(swap[0])))
        source = source.replace(*swap)
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("check", loader=None))
    module.__file__ = SOURCE
    exec(compile(source, SOURCE, "exec"), module.__dict__)
    return module


def rows_of(layer):
    """Les lignes du CSV du dépôt, réduites aux colonnes que la grammaire lit (le reste ne pèse que
    sur la durée du test ; les octets entiers sont joués une fois, tels quels)."""
    read = ("pk", "path", "famille", "family_fr", "carte", "card", "text_fr", "title_fr", "desc_fr",
            "description_fr")
    return [{c: v for c, v in row.items() if c.lower() in read or c.startswith("crossLink_")}
            for row in csv.DictReader(io.StringIO(LIVE[layer].decode("utf-8-sig"), newline=""))]


ROWS = {layer: rows_of(layer) for layer in LIVE}


def edited(layer, change):
    """Les octets du CSV du dépôt après `change(lignes par path)`."""
    rows = [dict(row) for row in ROWS[layer]]
    change({row["path"]: row for row in rows})
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, list(rows[0]), lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(rows)
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


SHORT = {layer: edited(layer, lambda rows: None) for layer in LIVE}


def with_link(verb, src, tgt):
    def change(rows):
        cell = rows[src]["crossLink_" + verb]
        rows[src]["crossLink_" + verb] = cell + ";" + tgt if cell else tgt
    return change


def without_link(verb, src, tgt):
    def change(rows):
        tokens = [x.strip() for x in rows[src]["crossLink_" + verb].split(";")]
        tokens.remove(tgt)
        rows[src]["crossLink_" + verb] = ";".join(tokens)
    return change


def moved(old, new):
    """Un nœud sans enfant change de chemin, et tous les liens qui le visent suivent."""
    def change(rows):
        assert new not in rows and not any(p.startswith(old + ".") for p in rows)
        rows[old]["path"] = new
        for row in rows.values():
            for column in row:
                if column.startswith("crossLink_") and row[column]:
                    row[column] = ";".join(new if x.strip() == old else x for x in row[column].split(";"))
    return change


CACHE = {}


def grammar(check):
    """`W.measure`, une fois par CSV : la grammaire n'est jamais mutée ici, seul le contrôle l'est."""
    original = check.W.measure

    def measure(lay):
        key = lay.sha256, lay.inter_verbs
        if key not in CACHE:
            CACHE[key] = original(lay)
        return CACHE[key]
    return measure


class Seen(Exception):
    """Un scénario a échoué : pour un mutant, le premier suffit."""


def scenarios(check, stop_at_first=False):
    """Noms des scénarios qui échouent (vide : le contrôle tient son contrat)."""
    failed = []
    check.W.measure = mesure = grammar(check)
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "connues.json")

        def play(data, known=None, *options):
            """(code, sortie) du contrôle sur ces octets et cette liste."""
            if known is not None:
                with io.open(path, "w", encoding="utf-8") as handle:
                    handle.write(known if isinstance(known, str) else json.dumps(known))
            lines = []
            check.W.read_bytes = lambda args: (data[args.layer], {})
            try:
                code = check.main(["--reference", path] + list(options), lines.append)
            except (Exception, SystemExit) as error:      # une trace Python sort en 1 : elle se lirait « violation »
                code = type(error).__name__
            return code, "\n".join(lines)

        def fail(text):
            failed.append(text)
            if stop_at_first:
                raise Seen(text)

        def expect(name, got, code, *texts):
            if got[0] != code or not all(text in got[1] for text in texts):
                fail("%s : code %s au lieu de %s — %s" % (name, got[0], code, got[1][-300:]))

        # ── les CSV du dépôt, octets entiers
        with io.open(check.REFERENCE, encoding="utf-8") as handle:
            connues = json.load(handle)
        expect("CSV du dépôt", play(LIVE, connues), 0, "0 nouvelle(s), 0 disparue(s)")

        # ── le corpus fabriqué : chaque obstruction, absente de la liste puis en trop dans la liste
        made = {"fallacies": check.W.fixture_bytes(check.W.CELLS),
                "virtues": check.W.vfixture_bytes(check.W.VCELLS)}
        if os.path.exists(path):
            os.remove(path)
        expect("liste absente", play(made), 2)
        expect("liste absente, réduction demandée", play(made, None, "--write-reference"), 2, "AVEUGLE")
        if os.path.exists(path):
            fail("--write-reference a créé la liste absente")
        expect("liste créée sur demande", play(made, None, "--create-reference"), 0, "liste créée", "à relire")
        expect("liste déjà là, création refusée", play(made, None, "--create-reference"), 2, "existe déjà")
        with io.open(path, encoding="utf-8") as handle:
            full = json.load(handle)
        for name in full["fallacies"]:
            if not full["fallacies"][name]:
                fail("le corpus fabriqué ne porte aucun cas de %s" % name)
            for at, key in enumerate(full["fallacies"][name]):
                known = json.loads(json.dumps(full))
                del known["fallacies"][name][at]
                expect("%s non connue" % name, play(made, known), 1, "NOUVELLE  fallacies %s" % name, key)
            known = json.loads(json.dumps(full))
            known["virtues"][name].append("Leverages 1>999")
            expect("%s disparue" % name, play(made, known), 3, "DISPARUE  virtues %s" % name)

        # ── une PR qui modifie le CSV
        def pr(layer, change):
            return dict(SHORT, **{layer: edited(layer, change)})

        expect("CSV réécrit sans changement", play(pr("fallacies", lambda rows: None), connues), 0)
        expect("retour sur « exploite »",
               play(pr("fallacies", with_link("Leverages", "1.3.2.1.1", "4.3.1.1.4.1")), connues), 1,
               "NOUVELLE  fallacies O-ALT", "Leverages 155<>767")
        expect("« est apparenté à » entre frères",
               play(pr("virtues", with_link("IsRelatedTo", "1.1", "1.2")), connues), 1,
               "NOUVELLE  virtues O-FRE", "—est apparenté à→")
        expect("cible introuvable",
               play(pr("fallacies", with_link("Allows", "1.1", "9.9.9.9")), connues), 1,
               "NOUVELLE  fallacies O-NR", "chemin 9.9.9.9")
        expect("lien sain", play(pr("fallacies", with_link("Allows", "1.1.1.1", "5.2.1")), connues), 0)
        expect("violation corrigée",
               play(pr("fallacies", without_link("Leverages", "4.3.1.1.4.1", "1.3.2.1.1")), connues), 3,
               "DISPARUE  fallacies O-NOM-C [Leverages 767>155]", "--write-reference")
        expect("nœud déplacé, liens suivis",
               play(pr("fallacies", moved("4.3.1.1.4.1", "4.3.1.1.4.99")), connues), 0)

        # ── la liste ne se réduit que de ce qui a disparu, et n'admet rien d'elle-même
        def both(rows):
            without_link("Leverages", "4.3.1.1.4.1", "1.3.2.1.1")(rows)
            with_link("Allows", "1.1", "9.9.9.9")(rows)
        expect("réduction avec une violation nouvelle",
               play(pr("fallacies", both), connues, "--write-reference"), 1, "O-NR")
        with io.open(path, encoding="utf-8") as handle:
            after = json.load(handle)
        want = json.loads(json.dumps(connues))
        want["fallacies"]["O-NOM-C"].remove("Leverages 767>155")
        if after != want:
            fail("--write-reference a écrit autre chose que la réduction")

        # ── l'instrument aveugle ne rend jamais « conforme » ni « violation »
        def column_gone(data, name):
            return data.replace(name.encode(), b"absente", 1)

        def no_link(rows):
            for row in rows.values():
                for column in row:
                    if column.startswith("crossLink_"):
                        row[column] = ""

        def same(column, value):
            def change(rows):
                for p in ("1.1", "1.2"):
                    rows[p][column] = value
            return change

        def renamed(data, name, other):
            assert data.count(name.encode()) == 1
            return data.replace(name.encode(), other.encode())

        def one_more_verb(rows):
            for row in rows.values():
                row["crossLink_Precedes"] = "1.1"

        blind = {
            "verbe inconnu de la grammaire": pr("fallacies", one_more_verb),
            "verbe inconnu, autre casse": dict(SHORT, virtues=renamed(
                pr("virtues", one_more_verb)["virtues"], "crossLink_Precedes", "CrossLink_precedes")),
            "colonne de verbe absente": dict(SHORT, fallacies=column_gone(SHORT["fallacies"], "crossLink_Allows")),
            "aucun lien": pr("virtues", no_link),
            "pk répété": pr("virtues", same("pk", "7")),
            "pk vide": pr("virtues", lambda rows: rows["1.1"].update(pk="")),
            "chemin répété": pr("virtues", lambda rows: rows["1.2"].update(path="1.1")),
            "octets illisibles": dict(SHORT, virtues=b"\xff\xfe\x00"),
            "fichier vide": dict(SHORT, virtues=b""),
        }
        for name, data in blind.items():
            expect(name, play(data, connues), 2, "AVEUGLE")
        short = json.loads(json.dumps(connues))
        del short["virtues"]["O-SOI"]
        flat = json.loads(json.dumps(connues))
        flat["virtues"]["O-SOI"] = 0
        wide = json.loads(json.dumps(connues))
        wide["virtues"]["O-ANCIENNE"] = ["Leverages 1>2"]
        for name, known in (("liste illisible", "{"), ("liste sans un jeu", {"fallacies": connues["fallacies"]}),
                            ("liste avec un jeu de trop", dict(connues, scenarii={})),
                            ("liste sans une obstruction", short), ("liste mal typée", flat),
                            ("liste avec une obstruction de trop", wide)):
            expect(name, play(SHORT, known), 2, "AVEUGLE")

        # ── la grammaire bouge sans le contrôle : obstruction ajoutée ou retirée, ou compte différent
        for name, change in (
                ("obstruction inconnue du contrôle", lambda rows: rows + [dict(rows[0], id="O-NEUVE")]),
                ("obstruction retirée de la grammaire", lambda rows: rows[1:]),
                ("compte différent", lambda rows: [dict(rows[0], violants=rows[0]["violants"] + 1)] + rows[1:])):
            check.W.measure = lambda lay, change=change: dict(
                mesure(lay), **{"O-BILAN": change(mesure(lay)["O-BILAN"])})
            expect(name, play(SHORT, connues), 2, "AVEUGLE")
    return failed


MUTANTS = {
    "nouvelle ignorée": ("    if new:\n        out(\"Corriger", "    if False:\n        out(\"Corriger"),
    "disparue ignorée": ("    if gone:\n        out(\"Réduire", "    if False:\n        out(\"Réduire"),
    "une clé connue couvre toutes les suivantes": ("left[key] -= 1", "pass"),
    "écriture qui admet tout": ("    if args.create_reference:", "    if args.create_reference or args.write_reference:"),
    "création par-dessus une liste": ("        if os.path.exists(args.reference):", "        if False:"),
    "création muette": ("        out(\"liste créée", "        str(\"liste créée"),
    "verbe inconnu accepté": ("    if unknown:", "    if False:"),
    "casse de la colonne exigée": ("c.lower().startswith(\"crosslink_\")", "c.startswith(\"crossLink_\")"),
    "réduction non écrite": ("        write_reference(args.reference, known)\n        out(", "        out("),
    "chemins répétés acceptés": ("    if lay.anomalies:", "    if False:"),
    "jeu sans lien accepté": ("    if not lay.links:", "    if False:"),
    "obstructions non comparées au document": ("    if set(summary) != set(found):", "    if False:"),
    "comptes non recoupés": ('        if len(found[name]) != row["violants"]:', "        if False:"),
    "pk vides acceptés": (" or not all(pks)", ""),
    "pk répétés acceptés": (" or len(set(pks)) != len(pks)", ""),
    "jeux de la liste non contrôlés": (" or set(known) != set(measured)", ""),
    "obstructions de la liste non contrôlées": (" or set(known[layer]) != set(found)", ""),
    "types de la liste non contrôlés": ("            if not isinstance(keys, list)", "            if False"),
    "erreur de colonne non rattrapée": ("except (Blind, SystemExit, ", "except (Blind, "),
    "erreur de lecture non rattrapée": ("OSError, ValueError, KeyError", "OSError, KeyError"),
    "clé en chemin au lieu du pk": ('return "%s %s>%s" % (it["verb"], pk[it["src"]], pk[it["tgt"]]), W',
                                    'return "%s %s>%s" % (it["verb"], it["src"], it["tgt"]), W'),
    "aller-retour compté deux fois": ("both_ways.setdefault(key,", "both_ways.setdefault(key + it[\"src\"],"),
    "un seul verbe dirigé pour les cycles": ('for verb in sorted(W.DIRECTED) for c in res["Y-V"][verb]]',
                                            'for verb in ("Allows",) for c in res["Y-V"][verb]]'),
}


class Contract(unittest.TestCase):
    maxDiff = None

    def test_contrat(self):
        self.assertEqual(scenarios(load()), [])

    def test_chaque_mutant_est_vu(self):
        for name, swap in MUTANTS.items():
            with self.subTest(mutant=name):
                with self.assertRaises(Seen, msg="mutant vivant"):
                    scenarios(load(swap), stop_at_first=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    unittest.main(verbosity=2)
