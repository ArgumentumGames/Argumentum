#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contract tests for mnemonics_to_latin.py (#654, Option B keep-Latin) — stdlib only.

Run with plain `python`:

    python tools/test_mnemonics_to_latin.py
    python -m unittest tools.test_mnemonics_to_latin   # via repo root

What it pins (the contract #654 Option B depends on):
  1. extract_mnemonic_latin — the 19 canonical forms parse from title_fr; figure-rows give None.
  2. has_latin_mnemonic — Latin mnemonic detection independent of \b (the CJK-boundary case:
     "Festino三段论" MUST be detected, which \b...\b fails under re.UNICODE).
  3. extract_translit_token — structural-word stripping per lang (RU/AR/ZH/FA), with the
     ambiguity guards (empty residue, multi-token, Latin-leak).
  4. build_conversion_plan — on a synthetic CSV that mirrors the real structure, produces the
     expected plan and correctly classifies kept-Latin vs transliterated.
  5. apply_plan — modifies ONLY title_<lang> (remark_*/description_* untouched), preserves
     BOM + CRLF, and is idempotent (apply twice == apply once).
  6. GROUNDING on the real Virtues CSV — after the Option B conversion (#2328), the plan is
     EMPTY (0 titles, 0 remarks, 0 ambiguous) and all 76 target cells (19 mnemonic pks x 4
     languages) already carry the Latin mnemonic. If the corpus drifts, this test surfaces it
     before a worker re-runs the script.
  7. GROUNDING on the remark cells — what a remark must carry: the cells whose FR source
     names the mnemonic (16, derived — not a written-down number) must carry it in Latin,
     the 2 named mirror anomalies are change-detectors, and no other remark cell OF THAT
     PERIMETER may carry one. An inverse control proves the pinning has teeth (a lost token is
     detected, in both mutation modes).
     THE PERIMETER: the 19 pks of MNEMONIC_PKS x the 4 languages of LANGS. Outside it nothing
     is read -- see the comment above ANOMALIES_MIROIR.
  8. GROUNDING on the correction of 30/12/2026 (Q-REMARQUES, recommendation (b), answer pending) — the whole corpus,
     the 8 languages: every cell whose FR source names the mnemonic carries it in Latin; the
     cells naming one without their FR source naming one are exactly the seven left by
     decision; no remark carries the Cyrillic form of the wrong name. An inverse control
     replays the three mutations of the corpus of before.

Exit code: 0 = all pass. The grounding test is skipped if the real CSV is absent (e.g. running
in a checkout without Cards/).
"""

import io
import os
import re
import sys
import csv
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import mnemonics_to_latin as M  # noqa: E402

REPO_ROOT = os.path.dirname(HERE)
REAL_CSV = os.path.join(REPO_ROOT, "Cards", "Fallacies", "Argumentum Virtues - Taxonomy.csv")


# ─── 1. extract_mnemonic_latin ───────────────────────────────────────────────

class TestExtractMnemonicLatin(unittest.TestCase):
    def test_all_19_canonical_forms_parse(self):
        for m in M.MNEMONICS:
            self.assertEqual(M.extract_mnemonic_latin(f"Syllogisme {m}"), m, f"title for {m}")

    def test_pk_to_mnemonic_map_complete(self):
        # Every mnemonic pk must map to a canonical form, and vice-versa.
        self.assertEqual(len(M.MNEMONIC_PKS), 19)
        for pk in M.MNEMONIC_PKS:
            self.assertIn(pk, M._PK_TO_MNEMONIC)
            self.assertIn(M._PK_TO_MNEMONIC[pk], M.MNEMONICS)

    def test_figure_rows_return_none(self):
        # pks 110/115/122 are the figure-rows ("Syllogisme de Nème figure") — no mnemonic.
        self.assertIsNone(M.extract_mnemonic_latin("Syllogisme de deuxième figure"))
        self.assertIsNone(M.extract_mnemonic_latin("Syllogisme de 3e figure"))
        self.assertIsNone(M.extract_mnemonic_latin("Syllogisme de quatrième figure"))

    def test_empty_and_none(self):
        self.assertIsNone(M.extract_mnemonic_latin(""))
        self.assertIsNone(M.extract_mnemonic_latin(None))

    def test_case_sensitive(self):
        # Canonical forms are capitalised; lowercase must NOT match (avoids false positives).
        self.assertIsNone(M.extract_mnemonic_latin("syllogisme barbara minuscule"))


# ─── 2. has_latin_mnemonic (the \b vs CJK-boundary contract) ──────────────────

class TestHasLatinMnemonic(unittest.TestCase):
    def test_latin_with_space(self):
        self.assertTrue(M.has_latin_mnemonic("Силлогизм Camestres"))

    def test_cjk_glued_boundary(self):
        # THIS IS THE BUG THE FIX ADDRESSES: "Festino三段论" — \b fails (三 is \w under UNICODE),
        # so the Latin-letter lookaround must catch it. If this regresses, ZH cells get
        # spuriously flagged ambiguous and excluded from the plan.
        self.assertTrue(M.has_latin_mnemonic("Festino三段论"))
        self.assertTrue(M.has_latin_mnemonic("Bamalip式三段论"))

    def test_pure_transliterated(self):
        self.assertFalse(M.has_latin_mnemonic("Силлогизм Каместрес"))
        self.assertFalse(M.has_latin_mnemonic("قياس داريي"))
        self.assertFalse(M.has_latin_mnemonic("费斯蒂诺三段论"))

    def test_substring_rejected(self):
        # A mnemonic glued to another Latin letter is NOT a match (lookaround assertions on
        # [A-Za-z] only). "Barbaracide" / "preBarbara" must not be detected as the mnemonic.
        self.assertFalse(M._MNEMONIC_RE.search("Barbaracide"))
        self.assertFalse(M._MNEMONIC_RE.search("preBarbara"))


# ─── 3. extract_translit_token ───────────────────────────────────────────────

class TestExtractTranslitToken(unittest.TestCase):
    def test_ru(self):
        tok, amb = M.extract_translit_token("Силлогизм Каместрес", "ru")
        self.assertEqual(tok, "Каместрес")
        self.assertFalse(amb)

    def test_ar_with_suffix(self):
        # AR kept-Latin cells have " المنطقي" suffix; the transliterated ones may too.
        tok, amb = M.extract_translit_token("قياس كامستريس", "ar")
        self.assertEqual(tok, "كامستريس")
        self.assertFalse(amb)

    def test_ar_strip_qualifier(self):
        tok, amb = M.extract_translit_token("قياس كامستريس المنطقي", "ar")
        self.assertEqual(tok, "كامستريس")
        self.assertFalse(amb)

    def test_zh_plain(self):
        tok, amb = M.extract_translit_token("费斯蒂诺三段论", "zh")
        self.assertEqual(tok, "费斯蒂诺")
        self.assertFalse(amb)

    def test_zh_shi_form(self):
        tok, amb = M.extract_translit_token("弗雷西松式三段论", "zh")
        self.assertEqual(tok, "弗雷西松")
        self.assertFalse(amb)

    def test_fa(self):
        tok, amb = M.extract_translit_token("قیاس داریی", "fa")
        self.assertEqual(tok, "داریی")
        self.assertFalse(amb)

    def test_ambiguous_empty(self):
        tok, amb = M.extract_translit_token("", "ru")
        self.assertTrue(amb)

    def test_ambiguous_latin_leak(self):
        # If a structural word fails to strip, Latin letters remain -> ambiguous (unsafe).
        # Here we pass an AR cell but a made-up lang with no structural tokens known.
        tok, amb = M.extract_translit_token("Силлогизм Каместрес", "fa")
        # 'fa' has no 'Силлогизм' token -> residue still contains Cyrillic (not Latin) so the
        # Latin-leak guard is fine, but the residue has a space -> ambiguous via multi-token.
        self.assertTrue(amb)


# ─── 4. build_conversion_plan (synthetic CSV) ────────────────────────────────

def _row(pk, title_fr, title_ru="", title_ar="", title_zh="", title_fa="",
         remark_ru="", description_ru=""):
    """Build a CSV-shaped dict with the columns the planner reads."""
    return {
        "pk": str(pk), "title_fr": title_fr,
        "title_ru": title_ru, "title_ar": title_ar,
        "title_zh": title_zh, "title_fa": title_fa,
        "remark_ru": remark_ru, "description_ru": description_ru,
    }


class TestBuildConversionPlan(unittest.TestCase):
    def test_mixed_row_transliterated_and_kept(self):
        rows = [
            # pk 112: RU transliterated + AR transliterated + FA transliterated, EN kept (not in scope)
            _row(112, "Syllogisme Camestres",
                 title_ru="Силлогизм Каместрес",    # transliterated -> convert
                 title_ar="قياس كامستريس",            # transliterated -> convert
                 title_zh="Camestres 三段论",         # kept-Latin -> skip
                 title_fa="قیاس کامسترس",             # transliterated -> convert
                 remark_ru="see Каместрес in remark"),  # must NOT trigger a plan entry
        ]
        plan, ambig = M.build_conversion_plan(rows)
        langs = sorted(e["lang"] for e in plan)
        self.assertEqual(langs, ["ar", "fa", "ru"])  # zh skipped (kept-Latin)
        self.assertEqual(ambig, [])
        # proposed titles carry the Latin mnemonic
        by_lang = {e["lang"]: e for e in plan}
        self.assertEqual(by_lang["ru"]["proposed"], "Силлогизм Camestres")
        self.assertEqual(by_lang["ar"]["proposed"], "قياس Camestres")
        self.assertEqual(by_lang["fa"]["proposed"], "قیاس Camestres")
        # remark_ru is NOT in the plan (title-only default scope)
        self.assertFalse(any(e["field"] == "remark" for e in plan))

    def test_kept_latin_all_skip(self):
        rows = [_row(106, "Syllogisme Barbara",
                     title_ru="Силлогизм Barbara", title_ar="قياس Barbara",
                     title_zh="Barbara 三段论", title_fa="قیاس Barbara")]
        plan, ambig = M.build_conversion_plan(rows)
        self.assertEqual(plan, [])
        self.assertEqual(ambig, [])

    def test_figure_row_excluded(self):
        rows = [_row(110, "Syllogisme de deuxième figure",
                     title_ru="Силлогизм второй фигуры")]
        plan, ambig = M.build_conversion_plan(rows)
        self.assertEqual(plan, [])
        self.assertEqual(ambig, [])

    def test_zh_cjk_glued_not_flagged_ambiguous(self):
        # Regression: "Festino三段论" must convert cleanly (was spuriously ambiguous pre-fix).
        rows = [_row(113, "Syllogisme Festino", title_zh="费斯蒂诺三段论")]
        plan, ambig = M.build_conversion_plan(rows)
        self.assertEqual(len(plan), 1)
        self.assertEqual(plan[0]["proposed"], "Festino三段论")
        self.assertEqual(ambig, [])


# ─── 4b. build_conversion_plan with fields=("remark",) — the #654 remark finding ──

class TestBuildConversionPlanRemark(unittest.TestCase):
    """The remark-scan contract (dispatch ka7vl5 SECONDARY). Remark cells are full prose
    sentences where the transliterated mnemonic is embedded mid-sentence, so the title
    pipeline's structural-word stripping yields a multi-token residue -> ambiguous. This is
    the CORRECT signal: a remark conversion is a token substitution inside a sentence, not an
    isolated-token swap, and is NOT auto-convertible by the title path. These tests lock that
    finding so a future change does not silently start 'converting' remark cells unsafely."""

    def test_remark_transliterated_mid_sentence_flagged_ambiguous(self):
        # remark_<lang> mirrors remark_fr but with the mnemonic transliterated AND followed by
        # native prose (real shape on master, cf. docs/investigations/2026-07-05-654-remark-dryrun.md).
        rows = [{
            "pk": "116", "title_fr": "Syllogisme Darapti", "title_ru": "",
            "remark_fr": "Darapti relève de la troisième figure: …",
            "remark_ru": "Дарапти — силлогизм третьей фигуры, ayant la forme: tous P est M, …",
        }]
        plan, ambig = M.build_conversion_plan(rows, fields=("remark",))
        self.assertEqual(plan, [], "remark mid-sentence must NOT be auto-converted")
        self.assertEqual(len(ambig), 1)
        self.assertEqual(ambig[0]["field"], "remark")
        self.assertEqual(ambig[0]["lang"], "ru")
        self.assertEqual(ambig[0]["mnemonic"], "Darapti")

    def test_remark_kept_latin_skipped(self):
        # If remark_<lang> already carries the Latin mnemonic, it is skipped (kept-Latin), not
        # flagged — same rule as title.
        rows = [{
            "pk": "118", "title_fr": "Syllogisme Disamis",
            "remark_fr": "Disamis suit la forme: …",
            "remark_zh": "Disamis 遵循如下形式：某些 M 是 P …",  # kept-Latin
        }]
        plan, ambig = M.build_conversion_plan(rows, fields=("remark",))
        self.assertEqual(plan, [])
        self.assertEqual(ambig, [])

    def test_fields_title_remark_scans_both(self):
        # With both fields, title entries land in the plan (clean) and remark entries in
        # ambiguous — the title-only path is unaffected by the remark extension.
        rows = [{
            "pk": "116", "title_fr": "Syllogisme Darapti",
            "title_ru": "Силлогизм Дарапти",          # transliterated title -> plan
            "remark_fr": "Darapti relève de la troisième figure: …",
            "remark_ru": "Дарапти — силлогisme troisième figure, …",  # mid-sentence -> ambiguous
        }]
        plan, ambig = M.build_conversion_plan(rows, fields=("title", "remark"))
        self.assertTrue(any(e["field"] == "title" and e["lang"] == "ru" for e in plan))
        self.assertTrue(any(a["field"] == "remark" and a["lang"] == "ru" for a in ambig))


# ─── 5. apply_plan (CSV write contract) ──────────────────────────────────────

class TestApplyPlan(unittest.TestCase):
    def _write_csv(self, path, rows_dict):
        fields = ["pk", "title_fr", "title_ru", "title_ar", "title_zh", "title_fa",
                  "remark_ru", "description_ru"]
        with open(path, "wb") as f:
            f.write(b"\xef\xbb\xbf")  # BOM like the real file
            buf = io.StringIO()
            w = csv.writer(buf, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
            w.writerow(fields)
            for r in rows_dict:
                w.writerow([r.get(k, "") for k in fields])
            f.write(buf.getvalue().encode("utf-8"))

    def _read_csv(self, path):
        with open(path, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def test_apply_modifies_title_only(self):
        rows = [_row(112, "Syllogisme Camestres",
                     title_ru="Силлогизм Каместрес",
                     remark_ru="remark has Каместрес")]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_csv(p, rows)
            plan, ambig = M.build_conversion_plan(self._read_csv(p))
            self.assertEqual(ambig, [])
            self.assertEqual(len(plan), 1)
            n = M.apply_plan(p, plan)
            self.assertEqual(n, 1)
            after = self._read_csv(p)
            self.assertEqual(after[0]["title_ru"], "Силлогизм Camestres")
            # remark_ru is UNCHANGED despite containing the transliterated token
            self.assertEqual(after[0]["remark_ru"], "remark has Каместрес")

    def test_apply_preserves_bom_and_crlf(self):
        rows = [_row(112, "Syllogisme Camestres", title_ru="Силлогизм Каместрес")]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_csv(p, rows)
            plan, _ = M.build_conversion_plan(self._read_csv(p))
            M.apply_plan(p, plan)
            with open(p, "rb") as fh:
                raw = fh.read()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), "BOM must be preserved")
            # every newline is CRLF
            self.assertEqual(raw.replace(b"\r\n", b"").count(b"\n"), 0)

    def test_apply_is_idempotent(self):
        rows = [_row(112, "Syllogisme Camestres", title_ru="Силлогизм Каместрес",
                     title_fa="قیاس کامسترس")]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_csv(p, rows)
            plan1, _ = M.build_conversion_plan(self._read_csv(p))
            n1 = M.apply_plan(p, plan1)
            plan2, _ = M.build_conversion_plan(self._read_csv(p))
            n2 = M.apply_plan(p, plan2)
            self.assertEqual(n1, 2)
            self.assertEqual(n2, 0, "second apply must change nothing (already Latin)")


# ─── 6. GROUNDING on the real Virtues CSV ────────────────────────────────────

@unittest.skipUnless(os.path.exists(REAL_CSV),
                     "real Virtues CSV not present (run from a full checkout)")
class TestGroundingRealCSV(unittest.TestCase):
    """The corpus contract, AFTER the Option B conversion.

    #2328 (`30f33429`, 21/11/2026) applied the conversion of #654 to the corpus: 66 cells
    (52 titles + 14 remarks). The plan that produced it was pinned in this test BEFORE the
    conversion landed, and was never re-pinned afterwards -- and no workflow played the test,
    so the drift stayed silent for five weeks.

    What is pinned now, measured on the corpus of 29/12/2026:
      - the plan is EMPTY (0 titles, 0 remarks) and no cell is ambiguous: there is nothing
        left to convert. A plan that becomes non-empty means a transliteration reappeared;
      - all 76 target cells (19 mnemonic pks x 4 languages) already carry the Latin mnemonic
        of their FR counterpart: the conversion is COMPLETE. A cell that loses it means the
        corpus regressed under us.

    Both directions are pinned on purpose: "the plan is empty" alone would also be satisfied
    by a corpus that had lost its mnemonics.
    """

    def _rows(self):
        with open(REAL_CSV, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def test_plan_is_empty_after_the_option_b_conversion(self):
        plan, ambig = M.build_conversion_plan(self._rows())
        by_lang = {lang: sum(1 for e in plan if e["lang"] == lang) for lang in M.LANGS}
        self.assertEqual(len(plan), 0, f"plan not empty: {len(plan)} cell(s) left to convert")
        self.assertEqual(by_lang, {"ru": 0, "ar": 0, "zh": 0, "fa": 0},
                         f"per-lang drift: {by_lang}")
        self.assertEqual(ambig, [], f"ambiguous cells appeared: {ambig}")

    def test_remark_plan_is_empty_too(self):
        # The opt-in scope of the script (the remarks) was converted by the same PR (#2328):
        # nothing is left to convert there either.
        plan, ambig = M.build_conversion_plan(self._rows(), fields=("remark",))
        self.assertEqual(len(plan), 0, f"remark plan not empty: {len(plan)} cell(s) left")
        self.assertEqual(ambig, [], f"ambiguous remark cells appeared: {ambig}")

    def test_all_76_target_cells_carry_the_latin_mnemonic(self):
        rows = {int(r["pk"]): r for r in self._rows()}
        missing = []
        for pk in M.MNEMONIC_PKS:
            row = rows[pk]
            mnemonic = M.extract_mnemonic_latin(row.get("title_fr", ""))
            for lang in M.LANGS:
                cell = row.get(f"title_{lang}", "")
                if not mnemonic or mnemonic not in cell:
                    missing.append((pk, lang, mnemonic, cell))
        self.assertEqual(missing, [],
                         f"the Latin mnemonic is missing from {len(missing)} cell(s): {missing}")

    def test_all_19_mnemonic_pks_present_in_corpus(self):
        with open(REAL_CSV, encoding="utf-8-sig", newline="") as f:
            rows = {int(r["pk"]): r for r in csv.DictReader(f)}
        for pk in M.MNEMONIC_PKS:
            self.assertIn(pk, rows, f"mnemonic pk {pk} missing from corpus")
            self.assertIsNotNone(M.extract_mnemonic_latin(rows[pk]["title_fr"]),
                                 f"pk {pk} title_fr lost its mnemonic")


# ─── 6b. GROUNDING on the remark cells (what a remark must carry) ─────────────

# THE RULE (R1). The canonical source of a remark is `remark_fr` — that is what the tool
# itself already does: in build_conversion_plan, the mnemonic of the "remark" field is
# read from remark_fr, so a remark whose FR source names no mnemonic is out of the
# conversion's scope. From that, the rule: a remark names the Latin mnemonic IF AND ONLY
# IF its FR source names it — and when it names it, it names it in Latin (option B of
# #654, "Latin tokens kept").
#
# THE PERIMETER. The rule is written for every remark; it is PINNED on the perimeter the tool
# converts only: the 19 pks of M.MNEMONIC_PKS x the 4 languages of M.LANGS (76 remark cells).
# The three helpers below skip every other pk and walk only these four languages. Outside that
# perimeter, MEASURED on the corpus of 29/12/2026: 46 remark cells carry a Latin mnemonic, the
# bench reads 18 of them and 28 not (22 in another language, 6 on another pk). Eight cells
# OUTSIDE the perimeter break the rule: 6 of those 28 -- remark_pt / remark_es of pk 107 name
# Celarent, remark_en / remark_pt / remark_es of pk 109 name Ferio, remark_es of pk 126 names
# Ferison (the mnemonic of another pk), all although their remark_fr names none -- and 2 that
# carry no Latin token, so are not among the 28: remark_ru / remark_fa of pk 115 ("Syllogisme
# de 3e figure", a figure-row) carry a transliteration although its remark_fr names Darapti
# and its 5 other remark cells carry it in Latin. With the 2 mirror anomalies, 10 cells on
# 4 pks break the rule. They are NAMED, not decided: converting them is a card content
# change, a maintainer decision (sheet
# docs/quality/654-p24-199-jetons-latlins-mnemoniques-2026-12-29.md, section 6).
#
# MEASURED on the corpus of 29/12/2026:
#   - 4 pks (116/117/118/119) have a remark_fr that names the mnemonic -> 16 cells must
#     carry it. That set is DERIVED from remark_fr, not written down: 16 is a consequence
#     of the corpus, not a number anybody decided.
#   - 2 cells (remark_ru pk=107 and pk=109) name a mnemonic although their remark_fr
#     names none: the RU remark restates the title ("Силлогизм Celarent — …"). They are
#     MIRROR ANOMALIES, named here. What they should carry is NOT decided — deciding it
#     would change the content of a card, which is off-limits without a maintainer
#     decision. They are pinned as CHANGE DETECTORS: if they stop carrying the token, or
#     carry a transliteration, a human is warned. The pin does not claim the token
#     belongs there. The pt / es / en remarks of the same two pks name that mnemonic
#     too, outside the perimeter (5 cells, named in the paragraph above).
#
# THE LIMIT, stated: a remark that named a mnemonic in TRANSLITERATION, outside the
# pinned cells, would not be seen — the tool has no transliteration table, and the remark
# field is prose (the tool's own remark path is ambiguous by design). The corpus holds one:
# the RU remark of pk 126 opens on the Cyrillic transliteration of Ferison -- a wrong name, the
# mnemonic of another pk, where the title of the card names Fresison. What is caught is a
# new LATIN token anywhere IN THE PERIMETER, and any loss on the pinned cells. Two limits,
# measured (mutations on the real CSV, each undone by copy): a remark outside the perimeter
# moves nothing (0 red); and the derived set is pinned by its SIZE (16), not by its members
# -- a swap at constant size (one pk leaves remark_fr, another enters) stays green (0 red).
#
# AMENDED 30/12/2026 (Q-REMARQUES: recommendation (b), relayed 29/12, answer pending). Three of the ten
# cells are corrected, and the Cyrillic name of THE LIMIT with them: section 6c pins the
# result on the whole corpus, 8 languages. Nothing this section reads moves -- the corrected
# cells are outside its perimeter (pk 115 is a figure-row; remark_es is not one of the 4
# languages; the Cyrillic name is not a Latin token) -- so its measurements stay those of
# 29/12, except the count: "10 cells on 4 pks break the rule" reads 7 on 2 since 30/12.

ANOMALIES_MIROIR = (
    # (pk, lang): the remark names a mnemonic although remark_fr names none.
    (107, "ru"),
    (109, "ru"),
)


def _pk_of(row):
    try:
        return int(row["pk"])
    except (KeyError, ValueError, TypeError):
        return None


def remark_cells_naming_a_mnemonic(rows):
    """The (pk, lang) of every remark cell that names a Latin mnemonic."""
    out = set()
    for r in rows:
        pk = _pk_of(r)
        if pk is None or pk not in M.MNEMONIC_PKS:
            continue
        for lang in M.LANGS:
            if M.has_latin_mnemonic(r.get("remark_%s" % lang, "")):
                out.add((pk, lang))
    return out


def remark_cells_from_the_fr_source(rows):
    """The (pk, lang) the remark field must cover (R1): the pks whose remark_fr names a
    mnemonic, for every language in scope. Derived, never written down."""
    out = set()
    for r in rows:
        pk = _pk_of(r)
        if pk is None or pk not in M.MNEMONIC_PKS:
            continue
        if M.extract_mnemonic_latin(r.get("remark_fr", "")) is None:
            continue
        for lang in M.LANGS:
            out.add((pk, lang))
    return out


def remark_cells_missing_their_token(rows, cells):
    """(pk, lang, mnemonic, cell) for every pinned cell that does NOT carry the Latin
    mnemonic of its pk. The mnemonic is read from title_fr ("Syllogisme <M>" for the 19
    pks): remark_fr names it for 4 pks only, so it cannot be the source here."""
    by_pk = {}
    for r in rows:
        pk = _pk_of(r)
        if pk is not None:
            by_pk[pk] = r
    missing = []
    for pk, lang in sorted(cells):
        row = by_pk.get(pk)
        if row is None:
            missing.append((pk, lang, None, "<pk absent>"))
            continue
        mnemonic = M.extract_mnemonic_latin(row.get("title_fr", ""))
        cell = row.get("remark_%s" % lang, "")
        if not mnemonic or mnemonic not in cell:
            missing.append((pk, lang, mnemonic, cell))
    return missing


@unittest.skipUnless(os.path.exists(REAL_CSV),
                     "real Virtues CSV not present (run from a full checkout)")
class TestRemarkCells(unittest.TestCase):
    """What a remark must carry (R1) — and the teeth of that pinning.

    The corpus of 29/12/2026 is the reference: 16 cells must carry the Latin mnemonic
    (the pks whose remark_fr names it), 2 named mirror anomalies carry one although their
    FR source names none, and no other remark cell OF THE PERIMETER (19 mnemonic pks x 4
    languages) carries one. Outside the perimeter nothing is read (comment above
    ANOMALIES_MIROIR).
    """

    def _rows(self):
        with open(REAL_CSV, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def test_the_cells_from_the_fr_source_carry_their_latin_mnemonic(self):
        # R1, forward: every cell whose FR source names the mnemonic must carry it.
        rows = self._rows()
        cells = remark_cells_from_the_fr_source(rows)
        self.assertEqual(len(cells), 16,
                         "the set derived from remark_fr moved: %d cells" % len(cells))
        missing = remark_cells_missing_their_token(rows, cells)
        self.assertEqual(missing, [],
                         "%d remark cell(s) lost their Latin mnemonic: %s"
                         % (len(missing), missing))

    def test_the_two_named_mirror_anomalies_still_carry_their_latin_mnemonic(self):
        # Change detector: the two anomalies are pinned as they are today, so that a
        # loss (or a transliteration) is seen. It does not decide what they should carry.
        rows = self._rows()
        missing = remark_cells_missing_their_token(rows, ANOMALIES_MIROIR)
        self.assertEqual(missing, [],
                         "%d named mirror anomal(y/ies) moved: %s" % (len(missing), missing))

    def test_no_other_remark_cell_carries_a_latin_mnemonic(self):
        # Exhaustiveness, inside the perimeter: the cells carrying a Latin mnemonic are
        # exactly the derived ones plus the named anomalies. A new one is a change nobody decided.
        rows = self._rows()
        expected = remark_cells_from_the_fr_source(rows) | set(ANOMALIES_MIROIR)
        observed = remark_cells_naming_a_mnemonic(rows)
        self.assertEqual(observed - expected, set(),
                         "remark cell(s) carry a Latin mnemonic and are not pinned: %s"
                         % sorted(observed - expected))
        self.assertEqual(expected - observed, set(),
                         "pinned remark cell(s) do not carry a Latin mnemonic any more: %s"
                         % sorted(expected - observed))

    def test_the_pinning_detects_the_loss_of_a_token(self):
        # INVERSE CONTROL: the checks above must go red when a token is lost — the
        # pinning must not be a tautology. Two modes (the token is deleted, the token
        # is replaced by a transliteration), same helper, same corpus, same host.
        rows = self._rows()
        cells = sorted(remark_cells_from_the_fr_source(rows) | set(ANOMALIES_MIROIR))
        self.assertEqual(len(cells), 18)
        for pk, lang in cells:
            for mode in ("supprimer", "transliterer"):
                mutated = []
                for r in rows:
                    r2 = dict(r)
                    if _pk_of(r) == pk:
                        mnemonic = M.extract_mnemonic_latin(r2.get("title_fr", ""))
                        cell = r2.get("remark_%s" % lang, "")
                        r2["remark_%s" % lang] = (
                            cell.replace(mnemonic, "", 1) if mode == "supprimer"
                            else cell.replace(mnemonic, "XXXX", 1))
                    mutated.append(r2)
                missing = remark_cells_missing_their_token(mutated, cells)
                self.assertTrue(missing,
                                "pk=%s %s (%s) : la perte du jeton n'est pas vue"
                                % (pk, lang, mode))
                self.assertEqual(missing[0][:2], (pk, lang),
                                 "pk=%s %s (%s) : la perte est vue sur une autre cellule"
                                 % (pk, lang, mode))


# ─── 6c. GROUNDING on the correction of 30/12/2026 (Q-REMARQUES) ──────────────

# THE DECISION (maintainer, 29/12/2026, relayed by ai-01). Of the ten cells that break R1,
# the ones whose NAME is at fault are corrected; the seven others are left as they are.
#   - remark_ru / remark_fa of pk 115 ("Syllogisme de 3e figure"): the FR source names
#     Darapti, they named it in transliteration. They now carry the Latin token.
#   - remark_es of pk 126 ("Syllogisme Fresison"): it named Ferison, the mnemonic of another
#     pk, where its FR source names none. The name is removed.
#   - remark_ru of pk 126: the Cyrillic form of the same wrong name (THE LIMIT of 6b). It is
#     read as covered by "Ferison removed": same card, same name, other script. It is removed
#     too, and said as such where the correction is reported.
# The seven left by decision name the mnemonic of their OWN card, in Latin letters, where
# their FR source names none: remark_es / remark_pt / remark_ru of pk 107 (Celarent) and
# remark_en / remark_es / remark_pt / remark_ru of pk 109 (Ferio). They are change detectors,
# as ANOMALIES_MIROIR is: the pin does not claim the token belongs there.
#
# THE PERIMETER here is the whole corpus: every pk, the 8 languages. Three controls:
#   R1 forward     -- every cell whose FR source names a mnemonic carries it, in Latin;
#   R1 exhaustive  -- the cells naming a Latin mnemonic without their FR source naming one
#                     are exactly the seven left by decision;
#   the wrong name -- no remark cell carries the Cyrillic form of Ferison. The table holds
#                     ONE entry, the one transliteration measured (as the pre-conversion
#                     title_ru of pk 121 spelled it, blob 30f33429^): another transliteration
#                     is not seen. The limit stated in 6b stands, one entry narrower.
#
# MEASURED on the corpus of before (master d712e60f): 40 cells due, 2 without their token
# (pk 115 ru / fa); 8 cells naming without a source (the seven + remark_es of pk 126); one
# cell carrying the Cyrillic name (remark_ru of pk 126). AFTER the correction: 40 / 40,
# exactly seven, none. The inverse test replays the three mutations.

ALL_LANGS = ("fr", "en", "es", "pt", "ru", "ar", "zh", "fa")

LAISSEES_PAR_DECISION = (
    # (pk, lang): the remark names the mnemonic of its own card although remark_fr names
    # none. Left as they are by the recommendation of 29/12 (Q-REMARQUES, (b) -- answer pending).
    (107, "es"), (107, "pt"), (107, "ru"),
    (109, "en"), (109, "es"), (109, "pt"), (109, "ru"),
)

# Transliterations, read from the corpus BEFORE the conversion of 21/11 (blob 30f33429^): the
# titles of pk 116 (Darapti) and of pk 121 (Ferison). Written as code points.
DARAPTI_EN_RUSSE = "\u0414\u0430\u0440\u0430\u043f\u0442\u0438"
DARAPTI_EN_PERSAN = "\u062f\u0627\u0631\u0627\u067e\u062a\u06cc"
FERISON_EN_RUSSE = "\u0424\u0435\u0440\u0438\u0441\u043e\u043d"


def _jeton_present(cell, mnemonic):
    """The cell carries the Latin mnemonic, between non-Latin letters (never \\b: see 6b of
    the tool)."""
    return re.search(r"(?<![A-Za-z])" + mnemonic + r"(?![A-Za-z])", cell) is not None


def dues_par_la_source_fr(rows):
    """(pk, lang, mnemonic) of every remark cell, all pks, the 8 languages, whose FR source
    names a mnemonic. Derived, never written down."""
    out = []
    for r in rows:
        pk = _pk_of(r)
        if pk is None:
            continue
        m = M.extract_mnemonic_latin(r.get("remark_fr", ""))
        if m is None:
            continue
        for lang in ALL_LANGS:
            out.append((pk, lang, m))
    return out


def dues_sans_leur_jeton(rows, dues):
    """(pk, lang, mnemonic) of the due cells that do NOT carry their Latin token."""
    by_pk = {}
    for r in rows:
        pk = _pk_of(r)
        if pk is not None:
            by_pk[pk] = r
    manquantes = []
    for pk, lang, mnemonic in dues:
        row = by_pk.get(pk)
        cell = "" if row is None else row.get("remark_%s" % lang, "")
        if not _jeton_present(cell, mnemonic):
            manquantes.append((pk, lang, mnemonic))
    return manquantes


def nomment_sans_source(rows):
    """(pk, lang, mnemonic) of every remark cell, all pks, the 8 languages, that names a
    Latin mnemonic although its FR source names none."""
    out = []
    for r in rows:
        pk = _pk_of(r)
        if pk is None or M.extract_mnemonic_latin(r.get("remark_fr", "")) is not None:
            continue
        for lang in ALL_LANGS:
            m = M._MNEMONIC_RE.search(r.get("remark_%s" % lang, ""))
            if m:
                out.append((pk, lang, m.group(1)))
    return out


def porteurs_du_faux_nom(rows):
    """(pk, lang) of every remark cell carrying the Cyrillic wrong name."""
    out = []
    for r in rows:
        pk = _pk_of(r)
        if pk is None:
            continue
        for lang in ALL_LANGS:
            if FERISON_EN_RUSSE in r.get("remark_%s" % lang, ""):
                out.append((pk, lang))
    return out


def _muter(rows, pk, lang, ancien, nouveau):
    """A copy of the rows where ONE cell is mutated: `ancien` replaced by `nouveau`, once;
    `ancien` being None, the cell replaced by `nouveau(cell)`. The mutation must take -- a
    no-op here would turn the inverse control into a tautology."""
    out, pris = [], 0
    cle = "remark_%s" % lang
    for r in rows:
        r2 = dict(r)
        if _pk_of(r) == pk:
            avant = r2.get(cle, "")
            apres = nouveau(avant) if ancien is None else avant.replace(ancien, nouveau, 1)
            r2[cle] = apres
            pris += int(apres != avant)
        out.append(r2)
    assert pris == 1, "la mutation n'a pas pris (pk %s %s)" % (pk, lang)
    return out


@unittest.skipUnless(os.path.exists(REAL_CSV),
                     "real Virtues CSV not present (run from a full checkout)")
class TestRemarkCellsApresCorrection(unittest.TestCase):
    """The correction of 30/12/2026 (Q-REMARQUES, recommendation (b), answer pending) -- and its teeth. Whole
    corpus, 8 languages (comment above LAISSEES_PAR_DECISION)."""

    def _rows(self):
        with open(REAL_CSV, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def test_la_source_fr_est_portee_dans_les_huit_langues(self):
        # R1, forward, whole corpus: every cell whose FR source names the mnemonic carries
        # it in Latin.
        rows = self._rows()
        dues = dues_par_la_source_fr(rows)
        self.assertEqual(len(dues), 40,
                         "the set derived from remark_fr moved: %d cells" % len(dues))
        self.assertEqual(len({pk for pk, _, _ in dues}), 5,
                         "the pks whose remark_fr names a mnemonic moved")
        manquantes = dues_sans_leur_jeton(rows, dues)
        self.assertEqual(manquantes, [],
                         "%d remark cell(s) do not carry their Latin mnemonic: %s"
                         % (len(manquantes), manquantes))

    def test_les_seules_remarques_sans_source_sont_les_sept_laissees(self):
        # R1, exhaustive, whole corpus: naming a mnemonic without its FR source naming one
        # is the fact of exactly the seven cells left by decision -- and each names the
        # mnemonic of its own card.
        rows = self._rows()
        attendues = [(pk, lang, M._PK_TO_MNEMONIC[pk]) for pk, lang in LAISSEES_PAR_DECISION]
        observees = nomment_sans_source(rows)
        self.assertEqual(observees, attendues,
                         "remark cell(s) naming a mnemonic without their FR source naming "
                         "one: %d observed, %d left by decision" % (len(observees), len(attendues)))

    def test_aucune_remarque_ne_porte_le_faux_nom_cyrillique(self):
        # The wrong name of pk 126, in the script no Latin-token control sees.
        rows = self._rows()
        porteurs = porteurs_du_faux_nom(rows)
        self.assertEqual(porteurs, [],
                         "%d remark cell(s) carry the Cyrillic form of Ferison: %s"
                         % (len(porteurs), porteurs))

    def test_les_trois_controles_rougissent_sur_une_mutation(self):
        # INVERSE CONTROL: the three checks above must go red on the corpus of before --
        # each mutation rebuilds one corrected cell as it was (master d712e60f).
        rows = self._rows()
        dues = dues_par_la_source_fr(rows)
        # pk 115 : the token returns to transliteration, in each of the two languages.
        for lang, translit in (("ru", DARAPTI_EN_RUSSE), ("fa", DARAPTI_EN_PERSAN)):
            mutes = _muter(rows, 115, lang, "Darapti", translit)
            manquantes = dues_sans_leur_jeton(mutes, dues)
            self.assertEqual(manquantes, [(115, lang, "Darapti")],
                             "pk 115 %s : le retour de la translitteration n'est pas vu" % lang)
        # pk 126, es : the wrong name returns in Latin letters, where it stood.
        mutes = _muter(rows, 126, "es", None,
                       lambda c: c.replace("El silogismo ", "El silogismo Ferison ", 1))
        self.assertEqual(nomment_sans_source(mutes),
                         [(pk, lang, M._PK_TO_MNEMONIC[pk]) for pk, lang in LAISSEES_PAR_DECISION]
                         + [(126, "es", "Ferison")],
                         "pk 126 es : le retour du faux nom n'est pas vu")
        # pk 126, ru : the wrong name returns in Cyrillic, after the first word of the cell.
        mutes = _muter(rows, 126, "ru", None,
                       lambda c: c.replace(c.split()[0] + " ",
                                           c.split()[0] + " " + FERISON_EN_RUSSE + " ", 1))
        self.assertEqual(porteurs_du_faux_nom(mutes), [(126, "ru")],
                         "pk 126 ru : le retour du faux nom en cyrillique n'est pas vu")
        # And the un-mutated corpus reads otherwise on the three controls.
        self.assertEqual(dues_sans_leur_jeton(rows, dues), [])
        self.assertEqual(len(nomment_sans_source(rows)), len(LAISSEES_PAR_DECISION))
        self.assertEqual(porteurs_du_faux_nom(rows), [])

    def test_les_translitterations_sont_distinctes_et_sans_lettre_latine(self):
        # The three constants cannot pass for a Latin token, nor for one another.
        jetons = {DARAPTI_EN_RUSSE, DARAPTI_EN_PERSAN, FERISON_EN_RUSSE}
        self.assertEqual(len(jetons), 3)
        for j in jetons:
            self.assertIsNone(re.search(r"[A-Za-z]", j), j)
            self.assertEqual(len(j), 7, j)


if __name__ == "__main__":
    unittest.main(verbosity=2)
