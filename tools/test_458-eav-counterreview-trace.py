#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Trace d'un FIX refuse par la regle dans `458-eav-counterreview.py` (#2471 P24-186) - stdlib, hors ligne.

    python -X utf8 -I tools/test_458-eav-counterreview-trace.py
    python -X utf8 -I tools/test_458-eav-counterreview-trace.py --mutants [<mutant>...]

POURQUOI CE FICHIER EXISTE. La contre-lecture demande un verdict par cellule a un modele
superieur ; un FIX n'est admissible que s'il passe la regle structurelle que la traduction
devait passer elle-meme. Refuse, le FIX ne laissait rien derriere lui : la proposition etait
perdue et le message de la regle, coupe a 140 caracteres, etait ecrit a la place du motif du
relecteur (P2 de la revue structurelle de #2761 : on ne pouvait pas dire quel lien la regle
avait protege). Desormais la proposition reste dans `fixed`, le motif du relecteur dans
`reason`, le message entier de la regle dans `validator`.

CE QUI EST EPINGLE :
  1. `judge` (pure) : un FIX refuse devient REJECTED et garde sa proposition, le motif du
     relecteur et le message ENTIER de la regle ; un FIX sans proposition est refuse sans
     consulter la regle ; la regle est consultee pour un FIX qui propose, avec la source
     `fr`, la proposition et la langue de la cellule.
  2. Le CSV de `--out` : sept colonnes, une rangee aussi large que l'en-tete, LF seul.
  3. Le tableau markdown : six colonnes, la classe des problemes de la regle sous
     « Validateur », les listes d'URL restant dans le CSV.
  4. Le vrai `main()` (cellules et reponse en boite, ni cle ni reseau) : ce qu'il ecrit
     est la trace.

AUCUN APPEL PAYANT ICI. `main()` n'est jamais lance contre quoi que ce soit : le pilote de
bout en bout remplace `call_api` et la lecture du registre. Les deux outils sont charges
comme modules apres un coup d'oeil a ce que leur import peut appeler (`import_calls`), et
sous un piege reseau (`load_quietly`).
"""
import ast
import concurrent.futures
import contextlib
import csv
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "458-eav-counterreview.py"
RULE = HERE / "458-eav-translate.py"
SELF = os.path.abspath(__file__)

# Posee dans l'environnement d'une suite jouee par la batterie : le cas qui joue la batterie
# s'y saute lui-meme, sinon batterie -> suite -> batterie -> ... ne s'arrete pas.
ENFANT = "P24_186_BATTERIE_ENFANT"

# What an import must never call: the network, a file of the repository or a key, the
# interpreter's exit, another process.
NEVER_AT_IMPORT = {"urlopen", "urlretrieve", "Request", "open", "load", "exit", "main",
                   "exec", "eval", "__import__", "system", "popen", "Popen", "run", "call",
                   "check_output", "read_text", "read_bytes", "load_tool", "remove", "unlink"}
NEVER_A_ROOT = {"urllib", "socket", "http", "subprocess", "ctypes"}


def _calls(nodes):
    """(name called, root of the chain) for every call under `nodes`."""
    for node in nodes:
        for c in ast.walk(node):
            if isinstance(c, ast.Call):
                f = c.func
                name = getattr(f, "id", None) or getattr(f, "attr", None)
                while isinstance(f, ast.Attribute):
                    f = f.value
                yield name, getattr(f, "id", None)


def import_calls(path):
    """What importing `path` can call: the calls of the module's own statements (outside
    the functions and the `__main__` guard) and those of the module functions they call."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    own, defs = [], {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs[n.name] = n
        elif isinstance(n, ast.ClassDef):
            continue
        elif isinstance(n, ast.If) and "__main__" in ast.dump(n.test):
            continue
        else:
            own.append(n)
    calls = set(_calls(own))
    todo = [name for name, _ in calls if name in defs]
    done = set()
    while todo:
        name = todo.pop()
        if name in done:
            continue
        done.add(name)
        sub = set(_calls(defs[name].body))
        calls |= sub
        todo += [n for n, _ in sub if n in defs]
    return calls


def unsafe_import_calls(path):
    return sorted(c for c in import_calls(path)
                  if c[0] in NEVER_AT_IMPORT or c[1] in NEVER_A_ROOT)


def _no_network(*args, **kwargs):
    raise AssertionError("this suite never reaches the network")


def load_quietly(path, name):
    """Load a tool as a module, under a network tripwire."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    real, urllib.request.urlopen = urllib.request.urlopen, _no_network
    try:
        spec.loader.exec_module(mod)
    finally:
        urllib.request.urlopen = real
    return mod


# What the guard refused, per tool: empty when the tool was loaded. A case that needs the
# tool is then refused as a FAILURE (see `OnTheTool.setUp`), never as an exception.
UNSAFE = {p.name: unsafe_import_calls(p) for p in (TOOL, RULE)}
cr = None if any(UNSAFE.values()) else load_quietly(TOOL, "eav_counterreview")
eav = None if any(UNSAFE.values()) else load_quietly(RULE, "eav_translate")


class OnTheTool(unittest.TestCase):
    """A case that needs the loaded tool."""

    def setUp(self):
        self.assertFalse(any(UNSAFE.values()),
                         "the tool is not loaded: its import can call %s" % UNSAFE)


# ---- Cellules, reponse et regle en boite -----------------------------------------------

KEY = "8241F383-5B59-4C4B-9DD3-0D1F5F5C7A21|Content"
SRC = ('<p><a href="/fr/Règles/Déroulement">Déroulement</a> · '
       '<a href="/fr/Règles/Fin-de-partie">Fin de partie</a> · '
       '<a href="/fr/Règles/Variantes">Variantes</a></p>')
PLAIN = "<p>Déroulement de la partie</p>"
# Trois liens localises par la cellule `ar`, dont un sous un prefixe etranger : la regle
# ne l'admet pas, et son message (trois URL de part et d'autre) depasse 140 caracteres.
FOREIGN = (SRC.replace('href="/fr/', 'href="/ar/')
           .replace('href="/ar/Règles/Variantes"', 'href="/de/Règles/Variantes"'))
# Ce que la regle admet : memes balises, memes attributs, memes URL que la source.
ADMITTED = ('<p><a href="/fr/Règles/Déroulement">How a game unfolds</a> · '
            '<a href="/fr/Règles/Fin-de-partie">End of the game</a> · '
            '<a href="/fr/Règles/Variantes">Variants</a></p>')
WHY = "le troisième lien garde un préfixe étranger"
PROPOSAL = "<p>a</p>"
WHOLE = "URLs differ: ['" + "u" * 300 + "'] -> []"
NO_PROPOSAL_TEXT = "FIX without a replacement: `fixed` is empty"


class Spy:
    """A stand-in for the rule: it records its calls and answers what it is told. Like the
    real `validate`, it returns a list and never raises."""

    def __init__(self, *problems):
        self.problems = list(problems)
        self.calls = []

    def __call__(self, source, target, lang):
        self.calls.append((source, target, lang))
        return list(self.problems)


def judge(answer, changed=("ar",), problems=(), source=PLAIN, field="Content"):
    rule = Spy(*problems)
    return rule, cr.judge(answer, list(changed), source, rule, KEY, field)


class Judge(OnTheTool):
    def test_a_fix_the_rule_admits_stays_a_fix(self):
        rule, rows = judge({"ar": {"verdict": "FIX", "reason": WHY, "fixed": "  <p>b</p>  "}})
        self.assertEqual([r["verdict"] for r in rows], ["FIX"])
        self.assertEqual((rows[0]["fixed"], rows[0]["validator"]), ("<p>b</p>", ""))
        self.assertEqual(rule.calls, [(PLAIN, "<p>b</p>", "ar")])

    def test_a_refused_fix_keeps_the_proposal(self):
        rule, rows = judge({"ar": {"verdict": "FIX", "reason": WHY, "fixed": PROPOSAL}},
                           problems=(WHOLE,))
        self.assertEqual(rows[0]["verdict"], "REJECTED")
        self.assertEqual(rows[0]["fixed"], PROPOSAL)

    def test_a_refused_fix_keeps_the_reviewers_reason(self):
        _, rows = judge({"ar": {"verdict": "FIX", "reason": WHY, "fixed": PROPOSAL}},
                        problems=(WHOLE,))
        self.assertEqual(rows[0]["reason"], WHY)
        self.assertNotIn(WHOLE[:40], rows[0]["reason"])

    def test_the_rule_message_is_kept_whole(self):
        _, rows = judge({"ar": {"verdict": "FIX", "reason": WHY, "fixed": PROPOSAL}},
                        problems=(WHOLE,))
        self.assertGreater(len(WHOLE), 140)
        self.assertEqual(rows[0]["validator"], WHOLE)

    def test_several_problems_are_joined_in_order(self):
        _, rows = judge({"ar": {"verdict": "FIX", "reason": WHY, "fixed": PROPOSAL}},
                        problems=("HTML tags differ: ['p'] -> []", WHOLE))
        self.assertEqual(rows[0]["validator"], "HTML tags differ: ['p'] -> []; " + WHOLE)

    def test_a_fix_without_proposal_is_rejected_and_the_rule_is_not_consulted(self):
        for empty in ("", "   ", None):
            with self.subTest(fixed=empty):
                rule, rows = judge({"ar": {"verdict": "FIX", "reason": WHY, "fixed": empty}})
                self.assertEqual(rows[0]["verdict"], "REJECTED")
                self.assertEqual((rows[0]["validator"], rows[0]["fixed"]),
                                 (cr.NO_PROPOSAL, ""))
                self.assertEqual(rule.calls, [])

    def test_an_ok_cell_is_not_checked_even_with_a_text_in_fixed(self):
        rule, rows = judge({"ar": {"verdict": "OK", "reason": WHY, "fixed": "<p>b</p>"}})
        self.assertEqual([r["verdict"] for r in rows], ["OK"])
        self.assertEqual(rule.calls, [])

    def test_a_language_the_answer_does_not_judge_stays_unjudged(self):
        rule, rows = judge({"ar": {"verdict": "OK", "reason": "bien", "fixed": ""}},
                           changed=("ar", "ru"))
        self.assertEqual([(r["lang"], r["verdict"], r["reason"], r["fixed"], r["validator"])
                          for r in rows],
                         [("ar", "OK", "bien", "", ""), ("ru", "?", "", "", "")])
        self.assertEqual(rule.calls, [])

    def test_the_reviewers_reason_is_cut_at_140(self):
        _, rows = judge({"ar": {"verdict": "FIX", "reason": "r" * 200, "fixed": "<p>b</p>"}})
        self.assertEqual(rows[0]["reason"], "r" * 140)

    def test_the_rule_is_asked_once_per_fix_with_its_own_language(self):
        rule, rows = judge({"ar": {"verdict": "FIX", "reason": WHY, "fixed": "<p>a</p>"},
                            "ru": {"verdict": "FIX", "reason": WHY, "fixed": "<p>я</p>"}},
                           changed=("ar", "ru"), source=SRC)
        self.assertEqual([r["verdict"] for r in rows], ["FIX", "FIX"])
        self.assertEqual(rule.calls, [(SRC, "<p>a</p>", "ar"), (SRC, "<p>я</p>", "ru")])

    def test_a_row_has_the_seven_columns_in_order(self):
        _, rows = judge({"ar": {"verdict": "OK", "reason": "bien", "fixed": ""}})
        self.assertEqual(list(rows[0]), ["key", "field", "lang", "verdict", "reason",
                                         "fixed", "validator"])
        self.assertEqual((rows[0]["key"], rows[0]["field"], rows[0]["lang"]),
                         (KEY, "Content", "ar"))

    def test_a_row_without_field_gives_an_empty_field(self):
        _, rows = judge({"ar": {"verdict": "OK", "reason": "bien", "fixed": ""}}, field=None)
        self.assertEqual(rows[0]["field"], "")

    def test_the_refusal_without_proposal_says_it(self):
        self.assertEqual(cr.NO_PROPOSAL, NO_PROPOSAL_TEXT)


class RuleHead(OnTheTool):
    def test_the_class_of_one_problem(self):
        self.assertEqual(cr.rule_head("URLs differ: ['/fr/a'] -> ['/de/a']"), "URLs differ")
        self.assertEqual(cr.rule_head(NO_PROPOSAL_TEXT), "FIX without a replacement")

    def test_the_same_class_twice_is_counted(self):
        self.assertEqual(cr.rule_head("URLs differ: a -> b; URLs differ: c -> d"),
                         "URLs differ ×2")

    def test_classes_keep_their_first_order(self):
        self.assertEqual(cr.rule_head("HTML tags differ: x; URLs differ: y; HTML tags differ: z"),
                         "HTML tags differ ×2; URLs differ")


def reported(verdicts):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cr.report(verdicts)
    return out.getvalue()


def table(verdicts):
    return [line for line in reported(verdicts).splitlines() if line.startswith("|")]


ROWS = [
    {"key": KEY, "field": "Content", "lang": "ar", "verdict": "REJECTED", "reason": WHY,
     "fixed": PROPOSAL, "validator": WHOLE},
    {"key": KEY, "field": "Content", "lang": "ru", "verdict": "REJECTED",
     "reason": "sans proposition", "fixed": "", "validator": NO_PROPOSAL_TEXT},
    {"key": KEY, "field": "Content", "lang": "en", "verdict": "FIX", "reason": "accord",
     "fixed": "<p>b</p>", "validator": ""},
    {"key": KEY, "field": "Content", "lang": "pt", "verdict": "OK", "reason": "bon",
     "fixed": "", "validator": ""},
]


class Report(OnTheTool):
    def test_every_line_of_the_table_has_six_cells(self):
        lines = table(ROWS)
        self.assertEqual(len(lines), 6)
        for line in lines:
            self.assertEqual(line.count("|"), 7, line)

    def test_the_table_shows_the_class_of_the_rule_not_its_lists(self):
        line = [line for line in table(ROWS) if " | ar | " in line][0]
        self.assertIn(" | **REJECTED** | ", line)
        self.assertIn(" | " + WHY + " | ", line)
        self.assertTrue(line.endswith(" | URLs differ |"), line)
        self.assertNotIn("u" * 50, line)
        self.assertNotIn(PROPOSAL, line)

    def test_the_key_is_shown_by_its_first_eight_characters(self):
        self.assertTrue(table(ROWS)[2].startswith("| `8241F383` | Content | ar | "), table(ROWS)[2])
        self.assertNotIn(KEY, "".join(table(ROWS)))

    def test_an_ok_cell_is_not_bold(self):
        line = [line for line in table(ROWS) if " | pt | " in line][0]
        self.assertIn(" | OK | ", line)
        self.assertNotIn("**", line)

    def test_a_refused_cell_is_explained_once_under_the_table(self):
        out = reported(ROWS)
        self.assertEqual(out.count("REJECTED = FIX refused by the structural rule"), 1)
        self.assertIn("`validator`", out)

    def test_no_refused_cell_no_explanation(self):
        self.assertNotIn("REJECTED =", reported(ROWS[2:]))


class WriteCsv(OnTheTool):
    def written(self, verdicts):
        d = tempfile.mkdtemp(prefix="p24186-csv-")
        self.addCleanup(shutil.rmtree, d, True)
        path = os.path.join(d, "trace.csv")
        with contextlib.redirect_stdout(io.StringIO()):
            cr.write_csv(path, verdicts)
        raw = pathlib.Path(path).read_bytes()
        with open(path, encoding="utf-8", newline="") as fh:
            return raw, list(csv.reader(fh))

    def test_the_header_is_the_columns_and_every_row_is_as_wide(self):
        _, rows = self.written(ROWS)
        self.assertEqual(rows[0], ["key", "field", "lang", "verdict", "reason", "fixed",
                                   "validator"])
        self.assertEqual(len(rows), 1 + len(ROWS))
        for row in rows[1:]:
            self.assertEqual(len(row), len(rows[0]), row)

    def test_the_refused_proposal_and_the_whole_message_are_written(self):
        _, rows = self.written(ROWS)
        self.assertEqual(rows[1], [KEY, "Content", "ar", "REJECTED", WHY, PROPOSAL, WHOLE])
        self.assertEqual(rows[2], [KEY, "Content", "ru", "REJECTED", "sans proposition", "",
                                   NO_PROPOSAL_TEXT])
        self.assertEqual(rows[4], [KEY, "Content", "pt", "OK", "bon", "", ""])

    def test_a_message_with_commas_and_quotes_round_trips(self):
        message = "URLs differ: ['/fr/a,b'] -> ['/ar/c,d']"
        _, rows = self.written([dict(ROWS[0], validator=message)])
        self.assertEqual(rows[0].count("validator"), 1, rows[0])
        self.assertEqual(rows[1], [KEY, "Content", "ar", "REJECTED", WHY, PROPOSAL, message])

    def test_lf_only_no_bom(self):
        raw, rows = self.written(ROWS)
        self.assertNotIn(b"\r", raw)
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), raw[:8])
        self.assertEqual(raw.count(b"\n"), len(rows))


class RealRule(OnTheTool):
    """The rule `main()` hands to `judge`: the `validate` of the translation tool, as it is."""

    def test_the_tool_names_the_translation_tool_as_its_rule(self):
        self.assertEqual(pathlib.PurePosixPath(cr.TOOL).name, RULE.name)
        self.assertTrue(callable(eav.validate))

    def test_a_foreign_prefix_is_refused_by_the_real_rule_and_kept_whole(self):
        problems = eav.validate(SRC, FOREIGN, "ar")
        self.assertEqual([p.split(":", 1)[0] for p in problems], ["URLs differ"])
        self.assertGreater(len(problems[0]), 140)
        rows = cr.judge({"ar": {"verdict": "FIX", "reason": WHY, "fixed": FOREIGN}}, ["ar"],
                        SRC, eav.validate, KEY, "Content")
        self.assertEqual(rows[0]["verdict"], "REJECTED")
        self.assertEqual(rows[0]["fixed"], FOREIGN)
        self.assertEqual(rows[0]["validator"], problems[0])
        self.assertEqual(cr.rule_head(rows[0]["validator"]), "URLs differ")

    def test_a_proposal_the_real_rule_admits_stays_a_fix(self):
        self.assertEqual(eav.validate(SRC, ADMITTED, "en"), [])
        rows = cr.judge({"en": {"verdict": "FIX", "reason": "accord", "fixed": ADMITTED}},
                        ["en"], SRC, eav.validate, KEY, "Content")
        self.assertEqual((rows[0]["verdict"], rows[0]["validator"]), ("FIX", ""))


# ---- Le vrai `main()`, sur cellules et reponse en boite ---------------------------------

DELEGATED = ("validate", "variant_clause", "render_site_terms", "max_tokens_key")

DRIVER = r'''
import contextlib, importlib.util, io, json, sys, types, urllib.request


def no_network(*args, **kwargs):
    raise AssertionError("network reached: the driver forbids it")


urllib.request.urlopen = no_network
tool_path, rule_path, rows_path, response_path, key_path, out_csv = sys.argv[1:7]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr, eav = load(tool_path, "cr"), load(rule_path, "eav")
with open(rows_path, encoding="utf-8") as fh:
    rows = json.load(fh)
with open(response_path, encoding="utf-8") as fh:
    response = json.load(fh)
fake = types.SimpleNamespace(
    load=lambda path: rows.pop(0),
    site_terms_for=lambda pairs, langs, cur: ({}, None),
    **{name: getattr(eav, name) for name in DELEGATED})
cr.load_tool = lambda path=None: fake
cr.call_api = lambda *args: response
sys.argv = ["458-eav-counterreview.py", "--rev", "WORKTREE", "--langs", "ar,ru,en,pt,es",
            "--key-path", key_path, "--out", out_csv]
out = io.StringIO()
with contextlib.redirect_stdout(out):
    rc = cr.main()
sys.stdout.write("RC=%s\n%s" % (rc, out.getvalue()))
'''.replace("DELEGATED", repr(DELEGATED))

BEFORE = {"key": KEY, "field": "Content", "fr": SRC, "ar": "", "ru": "", "en": "",
          "pt": "já relido", "es": "sin cambio"}
AFTER = dict(BEFORE, ar="بعد", ru="после", en="after", pt="revisado")
ANSWER = {
    "ar": {"verdict": "FIX", "reason": WHY, "fixed": FOREIGN},
    "ru": {"verdict": "FIX", "reason": "accord", "fixed": ""},
    "en": {"verdict": "FIX", "reason": "accord", "fixed": ADMITTED},
    "pt": {"verdict": "OK", "reason": "bon", "fixed": ""},
}
RESPONSE = {"usage": {"prompt_tokens": 1200, "completion_tokens": 300},
            "choices": [{"message": {"content": json.dumps(ANSWER, ensure_ascii=False)}}]}


class MainEndToEnd(OnTheTool):
    """The real `main()`, on canned rows and a canned answer: what it writes is the trace."""

    def run_main(self):
        d = tempfile.mkdtemp(prefix="p24186-e2e-")
        self.addCleanup(shutil.rmtree, d, True)

        def write(name, text):
            path = os.path.join(d, name)
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(text)
            return path

        # The real `load` returns the LIST of the rows: so does the stand-in, one list per
        # call (the working copy first, the pre-change pivot second under `--rev WORKTREE`).
        rows = write("rows.json", json.dumps([[AFTER], [BEFORE]], ensure_ascii=False))
        response = write("response.json", json.dumps(RESPONSE, ensure_ascii=False))
        key = write("key.txt", "NOT-A-KEY\n")
        out = os.path.join(d, "trace.csv")
        r = subprocess.run(
            [sys.executable, "-X", "utf8", "-I", "-c", DRIVER, str(TOOL), str(RULE), rows,
             response, key, out],
            capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=d)
        return r, out

    def test_a_refused_fix_stays_in_the_csv_written_by_main(self):
        r, out = self.run_main()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith("RC=0\n"), r.stdout)
        self.assertTrue(os.path.exists(out), "main() wrote no CSV for --out")
        with open(out, encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))
        self.assertEqual(rows[0], ["key", "field", "lang", "verdict", "reason", "fixed",
                                   "validator"])
        for row in rows:
            self.assertEqual(len(row), len(rows[0]), row)
        trace = [dict(zip(rows[0], row)) for row in rows[1:]]
        self.assertEqual(len(trace), 4)
        by_lang = {row["lang"]: row for row in trace}
        self.assertEqual(sorted(by_lang), ["ar", "en", "pt", "ru"])  # `es` n'a pas change
        self.assertEqual(by_lang["ar"]["verdict"], "REJECTED")
        self.assertEqual(by_lang["ar"]["fixed"], FOREIGN)
        self.assertEqual(by_lang["ar"]["reason"], WHY)
        self.assertEqual(by_lang["ar"]["validator"], eav.validate(SRC, FOREIGN, "ar")[0])
        self.assertEqual((by_lang["ru"]["verdict"], by_lang["ru"]["validator"]),
                         ("REJECTED", cr.NO_PROPOSAL))
        self.assertEqual((by_lang["en"]["verdict"], by_lang["en"]["fixed"],
                          by_lang["en"]["validator"]), ("FIX", ADMITTED, ""))
        self.assertEqual(by_lang["pt"]["verdict"], "OK")
        self.assertEqual({row["key"] for row in trace}, {KEY})
        self.assertNotIn("NOT-A-KEY", r.stdout + r.stderr)

    def test_the_table_of_main_has_six_columns_and_the_totals(self):
        r, _ = self.run_main()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        lines = [line for line in r.stdout.splitlines() if line.startswith("|")]
        self.assertEqual(len(lines), 6, r.stdout)
        for line in lines:
            self.assertEqual(line.count("|"), 7, line)
        self.assertIn("1 OK · 1 FIX · 2 REJECTED — tokens in=1200 out=300", r.stdout)
        self.assertEqual(r.stdout.count("REJECTED = FIX refused by the structural rule"), 1)

    def test_the_fake_eav_provides_everything_the_tool_asks_of_it(self):
        asked = set(re.findall(r"\beav\.(\w+)", TOOL.read_text(encoding="utf-8")))
        self.assertEqual(asked, {"load", "site_terms_for", *DELEGATED})
        for name in DELEGATED:
            self.assertTrue(callable(getattr(eav, name)), name)


class ImportGuard(unittest.TestCase):
    def test_the_import_of_the_two_tools_calls_nothing_unsafe(self):
        self.assertEqual(UNSAFE, {TOOL.name: [], RULE.name: []})
        self.assertEqual(unsafe_import_calls(TOOL), [])
        self.assertEqual(unsafe_import_calls(RULE), [])

    def test_the_guard_sees_a_network_call_and_the_tripwire_stops_it(self):
        d = tempfile.mkdtemp(prefix="p24186-guard-")
        self.addCleanup(shutil.rmtree, d, True)
        bad = pathlib.Path(d) / "bad_tool.py"
        bad.write_text('import urllib.request\n'
                       'urllib.request.urlopen("http://example.invalid/x")\n', encoding="utf-8")
        self.assertIn(("urlopen", "urllib"), unsafe_import_calls(bad))
        with self.assertRaises(AssertionError):
            load_quietly(bad, "bad_tool")


# ---- Controle inverse : la batterie de mutants -----------------------------------------

# (nom, ancre dans l'outil, remplacement, le cas qui doit rougir). L'ancre doit etre lue
# EXACTEMENT une fois : introuvable ou en double, le mutant n'est pas joue, et la batterie
# le compte comme un trou.
MUTANTS = [
    ("m01-proposition-refusee-abandonnee",
     '            "fixed": fixed,\n',
     '            "fixed": "" if refused else fixed,\n',
     "test_a_refused_fix_keeps_the_proposal"),
    ("m02-message-de-la-regle-coupe-a-140",
     '            "validator": refused,\n',
     '            "validator": refused[:140],\n',
     "test_the_rule_message_is_kept_whole"),
    ("m03-motif-du-relecteur-remplace-par-celui-de-la-regle",
     '            "reason": (v.get("reason") or "")[:140],\n',
     '            "reason": refused or (v.get("reason") or "")[:140],\n',
     "test_a_refused_fix_keeps_the_reviewers_reason"),
    ("m04-fix-sans-proposition-admis",
     '                refused = NO_PROPOSAL\n',
     '                pass\n',
     "test_a_fix_without_proposal_is_rejected_and_the_rule_is_not_consulted"),
    ("m05-refus-sans-changement-de-verdict",
     '            "verdict": "REJECTED" if refused else verdict,\n',
     '            "verdict": verdict,\n',
     "test_a_refused_fix_keeps_the_proposal"),
    ("m06-colonne-validator-absente-du-csv",
     'COLUMNS = ("key", "field", "lang", "verdict", "reason", "fixed", "validator")',
     'COLUMNS = ("key", "field", "lang", "verdict", "reason", "fixed")',
     "test_the_header_is_the_columns_and_every_row_is_as_wide"),
    ("m07-mauvaise-langue-a-la-regle",
     '                bad = validate(source_fr, fixed, lang)\n',
     '                bad = validate(source_fr, fixed, "fr")\n',
     "test_the_rule_is_asked_once_per_fix_with_its_own_language"),
    ("m08-colonne-validateur-absente-du-tableau",
     "f\"{v['reason']} | {rule_head(v['validator']) if v['validator'] else ''} |\")",
     'f"{v[\'reason\']} |")',
     "test_every_line_of_the_table_has_six_cells"),
    ("m09-une-classe-comptee-une-seule-fois",
     '        counts[head] = counts.get(head, 0) + 1\n',
     '        counts[head] = 1\n',
     "test_the_same_class_twice_is_counted"),
    ("m10-import-de-l-outil-qui-appelle-le-reseau",
     'TOOL = "tools/458-eav-translate.py"\n',
     'TOOL = "tools/458-eav-translate.py"\n'
     'urllib.request.urlopen("http://example.invalid/")\n',
     "test_the_import_of_the_two_tools_calls_nothing_unsafe"),
    ("m11-main-tend-une-regle-muette",
     'eav.validate, r["key"], r.get("field")))',
     'lambda source, target, lang: [], r["key"], r.get("field")))',
     "test_a_refused_fix_stays_in_the_csv_written_by_main"),
    ("m12-main-n-ecrit-plus-le-csv",
     '        write_csv(a.out, verdicts)\n',
     '        pass\n',
     "test_a_refused_fix_stays_in_the_csv_written_by_main"),
    ("m13-motif-du-relecteur-plus-coupe",
     'or "")[:140],',
     'or ""),',
     "test_the_reviewers_reason_is_cut_at_140"),
    ("m14-csv-ecrit-avec-crlf",
     r'csv.writer(f, lineterminator="\n")',
     'csv.writer(f)',
     "test_lf_only_no_bom"),
    ("m15-tableau-sans-la-phrase-qui-dit-ou-est-le-motif-entier",
     '    if any(v["verdict"] == "REJECTED" for v in verdicts):\n',
     '    if False:\n',
     "test_a_refused_cell_is_explained_once_under_the_table"),
]


def apply_mutation(src, old, new):
    """The source with `old` replaced by `new`, and how many times `old` was read."""
    return re.subn(re.escape(old), lambda m: new, src)[0], src.count(old)


def verdict_of(rc, killer_red, fails, errors):
    """The state of one played mutant: TUE only by the FAIL of the case it names. An
    exception, a compile error or another case going red says nothing about the mutant."""
    if errors:
        return "EXCEPTION"
    if killer_red:
        return "TUE"
    return "AUTRE" if fails or rc else "SURVIVANT"


def run_copy(tool_src):
    """Play the suite on a throwaway copy of the tool (with the rule and the suite).
    -> (code de sortie, lignes `FAIL:`, lignes `ERROR:`, lues sur les DEUX flux)."""
    d = tempfile.mkdtemp(prefix="mut24186-")
    try:
        tool, rule, test = [os.path.join(d, n) for n in (TOOL.name, RULE.name,
                                                         os.path.basename(SELF))]
        with open(tool, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(tool_src)
        shutil.copy(RULE, rule)
        shutil.copy(SELF, test)
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", test], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", cwd=d,
                           env=dict(os.environ, **{ENFANT: "1"}))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    fails, errors = [], []
    for flux in (r.stdout, r.stderr):
        fails += [l for l in flux.splitlines() if l.startswith("FAIL: ")]
        errors += [l for l in flux.splitlines() if l.startswith("ERROR: ")]
    return r.returncode, fails, errors


def play(name, old, new, killer):
    """Play ONE mutant. -> (nom, tueur, ancres lues, code de sortie, FAIL, ERROR)."""
    with open(TOOL, encoding="utf-8", newline=None) as fh:
        src = fh.read()
    mutated, n = apply_mutation(src, old, new)
    if n != 1:
        return name, killer, n, None, [], []
    rc, fails, errors = run_copy(mutated)
    return name, killer, n, rc, fails, errors


def mutants(names=None):
    """Batterie : chaque mutant doit allumer cette suite par le cas qu'il nomme. Le temoin
    sain (l'outil non mute) est joue d'abord : rouge, aucun mutant n'est mesure."""
    known = [m[0] for m in MUTANTS]
    unknown = [n for n in (names or ()) if n not in known]
    if unknown:
        print("MUTANT INCONNU : %s -- rien joue" % unknown)
        return 1
    with open(TOOL, encoding="utf-8", newline=None) as fh:
        rc, fails, errors = run_copy(fh.read())
    if rc != 0 or fails or errors:
        print("TEMOIN SAIN ROUGE (exit %s) -- AUCUN MUTANT MESURE" % rc)
        for line in (fails + errors)[:5]:
            print("  " + line)
        return 1
    print("temoin sain : vert (exit 0)")
    kept = [m for m in MUTANTS if names is None or m[0] in names]
    holes = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        for name, killer, n, rc, fails, errors in pool.map(lambda m: play(*m), kept):
            if n != 1:
                print("%s : ANCRE LUE %d FOIS (attendu 1) -- MUTANT NON JOUE" % (name, n))
                holes.append(name)
                continue
            red = any(l.startswith("FAIL: " + killer + " ") for l in fails)
            state = verdict_of(rc, red, fails, errors)
            print("%s : %s (exit %s)" % (name, state, rc))
            if state == "TUE":
                print("  tue par " + killer)
            for line in fails[:3]:
                print("  " + line)
            for line in errors[:3]:
                print("  " + line)
            if state != "TUE":
                holes.append(name)
    print()
    if holes:
        print("MUTANTS NON TUES : %d / %d -> %s" % (len(holes), len(kept), holes))
        return 1
    print("BATTERIE : %d mutants joues, %d tues" % (len(kept), len(kept)))
    return 0


class Battery(OnTheTool):
    def test_every_mutant_names_a_case_of_this_suite(self):
        cases = {name for cls in (Judge, RuleHead, Report, WriteCsv, RealRule, MainEndToEnd,
                                  ImportGuard)
                 for name in unittest.defaultTestLoader.getTestCaseNames(cls)}
        self.assertEqual(len({m[0] for m in MUTANTS}), len(MUTANTS))
        for name, _, _, killer in MUTANTS:
            self.assertIn(killer, cases, name)

    def test_a_mutation_is_played_only_on_an_anchor_read_once(self):
        src = "a = 1\nb = 2\n"
        self.assertEqual(apply_mutation(src, "b = 2\n", "b = 3\n"), ("a = 1\nb = 3\n", 1))
        self.assertEqual(apply_mutation(src, "c = 2\n", "c = 3\n"), (src, 0))
        self.assertEqual(apply_mutation("x\nx\n", "x\n", "y\n"), ("y\ny\n", 2))

    def test_an_exception_or_another_case_is_not_a_kill(self):
        self.assertEqual(verdict_of(1, True, ["FAIL: test_x (mod.Cls.test_x)"], []), "TUE")
        self.assertEqual(verdict_of(0, False, [], []), "SURVIVANT")
        self.assertEqual(verdict_of(1, False, [], ["ERROR: test_x (mod.Cls.setUp)"]), "EXCEPTION")
        self.assertEqual(verdict_of(1, False, ["FAIL: test_y (mod.Cls.test_y)"], []), "AUTRE")
        self.assertEqual(verdict_of(1, True, ["FAIL: test_x"], ["ERROR: test_y"]), "EXCEPTION")
        self.assertEqual(verdict_of(1, False, [], []), "AUTRE")  # sortie rouge sans fait

    def test_the_battery_kills_one_named_mutant_by_the_real_path(self):
        if os.environ.get(ENFANT):
            self.skipTest("suite jouee par la batterie : pas de recursion")
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", SELF, "--mutants", MUTANTS[0][0]],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           cwd=os.path.dirname(SELF) or None, env=dict(os.environ, **{ENFANT: "1"}))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("BATTERIE : 1 mutants joues, 1 tues", r.stdout)
        name, _, _, killer = MUTANTS[0]
        self.assertIn(name + " : TUE (exit 1)", r.stdout)
        self.assertIn("\n  FAIL: " + killer + " ", r.stdout)


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--mutants" in argv:
        sys.exit(mutants(argv[argv.index("--mutants") + 1:] or None))
    unittest.main(verbosity=2)
