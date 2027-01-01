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
     BOM + CRLF, and is idempotent (apply twice == apply once). Since P24-200 the writing is
     byte-faithful: an empty plan writes nothing at all, and a non-empty plan changes the
     bytes of the targeted cell only — the quotes of the untouched cells are not rewritten.
     Since the counter-review of #2855 (01/01/2027) every guard of the writing is pinned by
     its own control (red under its own mutant), each refusal is named (`REFUSED: …`, exit 2),
     and a CSV whose cells carry line ends, commas and doubled quotes is replayed.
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

Exit code: 0 = all pass. The grounding test is skipped if the real CSV is absent (e.g. running
in a checkout without Cards/).
"""

import contextlib
import io
import os
import sys
import csv
import shutil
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

    # ── P24-200: the writing is byte-faithful ────────────────────────────────
    #
    # The tool used to re-serialise the WHOLE file with csv.writer (QUOTE_MINIMAL).
    # On a CSV whose empty fields are quoted (""), that rewrite drops the quotes of
    # the cells it was not asked to touch: the diff of the corpus then carries bytes
    # that no cell asked for. Measured on the real corpus (01/01/2027): an --apply
    # with an EMPTY plan turned 932 041 bytes into 932 035, and exited 0.
    #
    # The two controls below pin the writing: an empty plan touches nothing, and a
    # non-empty plan changes the bytes of the targeted cell only.

    RAW_HEADER = (b"pk,title_fr,title_ru,title_ar,title_zh,title_fa,remark_ru,description_ru\r\n")

    def _write_raw(self, path, body):
        with open(path, "wb") as f:
            f.write(b"\xef\xbb\xbf" + self.RAW_HEADER + body)

    def test_apply_with_an_empty_plan_leaves_the_file_byte_identical(self):
        body = '112,Syllogisme Camestres,"Силлогизм Camestres","","","","z",""\r\n'.encode("utf-8")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_raw(p, body)
            with open(p, "rb") as f:
                before = f.read()
            plan, ambig = M.build_conversion_plan(self._read_csv(p))
            self.assertEqual(ambig, [])
            self.assertEqual(len(plan), 0, "this fixture must have nothing left to convert")
            n = M.apply_plan(p, plan)
            with open(p, "rb") as f:
                after = f.read()
            self.assertEqual(n, 0)
            self.assertEqual(after, before,
                             "an apply that converts nothing must not rewrite a single byte")

    def test_apply_changes_only_the_bytes_of_the_target_cell(self):
        body = '112,Syllogisme Camestres,"Силлогизм Каместрес","","","","z",""\r\n'.encode("utf-8")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_raw(p, body)
            with open(p, "rb") as f:
                before = f.read()
            plan, ambig = M.build_conversion_plan(self._read_csv(p))
            self.assertEqual(ambig, [])
            self.assertEqual(len(plan), 1)
            n = M.apply_plan(p, plan)
            with open(p, "rb") as f:
                after = f.read()
            self.assertEqual(n, 1)
            expected = before.replace('"Силлогизм Каместрес"'.encode("utf-8"),
                                      '"Силлогизм Camestres"'.encode("utf-8"))
            self.assertEqual(after, expected,
                             "only the targeted cell's bytes may change (quotes of the "
                             "untouched empty fields included)")

    # ── P24-200, after the counter-review of #2855: every guard is pinned ──────
    #
    # The three controls above look at the RESULT of the nominal cases. They prove the
    # tool of before was wrong; they say nothing about a tool that has LOST a guard:
    # neutralised one by one (counter-review of #2855, 01/01/2027), the three guards
    # left this bench green three times. Guard 3 is invisible to the bytes -- the file
    # is identical with it or without -- so no byte equality will ever see it go.
    #
    # One control per guard, red under its own mutant and green under the others.
    # Guard 1 holds two checks that each fire alone, so it has two controls.

    CONVERTED = '112,Syllogisme Camestres,"Силлогизм Camestres","","","","z",""\r\n'
    TO_CONVERT = '112,Syllogisme Camestres,"Силлогизм Каместрес","","","","z",""\r\n'
    # A stray quote in a cell nobody scans: the scanner reads a quoted section that
    # csv.reader does not see, and swallows the line end that follows.
    STRAY_QUOTE = ('112,Syllogisme Camestres,"Силлогизм Каместрес","","","","z",dit "Camestres\r\n'
                   '113,Syllogisme Festino,"Силлогизм Фестино","","","","z",""\r\n')
    # Text after the closing quote of a quoted cell: same number of records, different
    # cells.
    TEXT_AFTER_QUOTE = '112,Syllogisme Camestres,"Силлогизм Каместрес","","","","z","a"b\r\n'
    # A targeted cell that is not quoted and carries two bare quotes.
    BARE_QUOTES = '112,Syllogisme Camestres,Силлогизм "Каместрес","","","","z",""\r\n'
    # Two records of the same pk.
    TWICE_112 = ('112,Syllogisme Camestres,"Силлогизм Каместрес","","","","z",""\r\n'
                 '112,Syllogisme Camestres,"Силлогизм Каместрес","","","","z",""\r\n')
    # The same pk twice, the second record already converted.
    TWICE_112_ONE_LEFT = ('112,Syllogisme Camestres,"Силлогизм Каместрес","","","","z",""\r\n'
                           '112,Syllogisme Camestres,"Силлогизм Camestres","","","","z",""\r\n')
    # A modification date far in the past (2001-09-09T01:46:40Z): a file written
    # today cannot carry it.
    FIXED_MTIME_NS = 1_000_000_000_000_000_000

    def _refuses(self, p, plan, cause):
        """apply_plan must refuse BEFORE writing: the cause is named, the file is intact."""
        with open(p, "rb") as f:
            before = f.read()
        with self.assertRaises(ValueError) as cm:
            M.apply_plan(p, plan)
        self.assertIn(cause, str(cm.exception))
        with open(p, "rb") as f:
            self.assertEqual(f.read(), before, "a refusal wrote bytes")

    def test_apply_with_an_empty_plan_does_not_open_the_file_for_writing(self):
        """Guard 3, on what a rewrite changes and byte equality cannot see.

        Measured at `7bfc1712`: with the guard removed the file is opened, truncated
        and rewritten with the very same bytes, and the two controls above stay green.
        Here the modification date is pinned to a fixed past instant before the call:
        a rewrite today moves it.
        """
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_raw(p, self.CONVERTED.encode("utf-8"))
            os.utime(p, ns=(self.FIXED_MTIME_NS, self.FIXED_MTIME_NS))
            plan, ambig = M.build_conversion_plan(self._read_csv(p))
            self.assertEqual((ambig, plan), ([], []))
            n = M.apply_plan(p, plan)
            self.assertEqual(n, 0)
            self.assertEqual(os.stat(p).st_mtime_ns, self.FIXED_MTIME_NS,
                             "the file was written although the plan was empty")

    def test_guard_1_refuses_when_the_scanner_does_not_count_the_records_of_csv_reader(self):
        """Guard 1, check (a): the number of records.

        A stray quote in a cell nobody scans (`description_ru`) opens a quoted section
        for the scanner, which then swallows the line end: it reads 2 records where
        csv.reader reads 3 rows. The two lists have the header in common, and it agrees
        -- only the count tells the two apart.
        """
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_raw(p, self.STRAY_QUOTE.encode("utf-8"))
            plan, ambig = M.build_conversion_plan(self._read_csv(p))
            self.assertEqual((ambig, len(plan)), ([], 2))
            self._refuses(p, plan, "records/scanner disagree with csv.reader (2 vs 3)")

    def test_guard_1_refuses_when_a_record_does_not_decode_like_csv_reader(self):
        """Guard 1, check (b): the cells of each record.

        Text after the closing quote of a quoted cell (`"a"b`, in `description_ru`):
        csv.reader reads `ab` (it appends what follows the quote), the scanner reads
        `a` (the cell ends at its closing quote). Same number of records, so check (a)
        sees nothing; the cells of the record tell the two apart.
        """
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_raw(p, self.TEXT_AFTER_QUOTE.encode("utf-8"))
            plan, ambig = M.build_conversion_plan(self._read_csv(p))
            self.assertEqual((ambig, len(plan)), ([], 1))
            self._refuses(p, plan, "scanner disagrees with csv.reader on a record")

    def test_guard_2_refuses_when_the_serialisation_of_the_cell_does_not_round_trip(self):
        """Guard 2: the targeted cell must serialise back to its own bytes.

        The targeted cell here is unquoted and carries two bare quotes, inside a UTF-8
        Cyrillic text. The scanner and csv.reader agree on it -- guard 1 is silent, both
        read the same value -- but serialising that value needs quoting and doubled
        quotes, and does not give the bytes found in the file. The tool does not
        understand that cell's quoting: it refuses instead of re-quoting it its own way.
        """
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_raw(p, self.BARE_QUOTES.encode("utf-8"))
            plan, ambig = M.build_conversion_plan(self._read_csv(p))
            self.assertEqual((ambig, len(plan)), ([], 1))
            self._refuses(p, plan, "cell serialisation is not reproducible")

    def test_apply_refuses_a_pk_carried_by_two_records(self):
        """A named refusal: the target is ambiguous.

        Two records of the same pk. At `7bfc1712` the last one won silently, and the
        refusal came from guard 2, naming the serialisation -- a cause that was not
        the real one. The refusal is now its own, and it names the pk and its records.
        It fires whether or not the second record had a cell to convert: at `7bfc1712`
        the plan that targeted the first record only was skipped in silence (0
        replacement, "file unchanged"), and the corpus kept its transliteration.
        """
        cases = [
            ("both records convertible", self.TWICE_112, 2),
            ("only the first record convertible", self.TWICE_112_ONE_LEFT, 1),
        ]
        for label, body, entries in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as d:
                    p = os.path.join(d, "virtues.csv")
                    self._write_raw(p, body.encode("utf-8"))
                    plan, ambig = M.build_conversion_plan(self._read_csv(p))
                    self.assertEqual((ambig, len(plan)), ([], entries))
                    self._refuses(p, plan,
                                  "pk 112 is carried by 2 records (numbers 2, 3, header = 1)")

    def test_apply_refuses_a_plan_entry_whose_cell_cannot_be_located(self):
        """A named refusal: a plan entry that cannot be applied never reads as "nothing to do".

        Reachable by a direct call only -- the plan builder emits columns it has read.
        Measured at `7bfc1712`: both returned 0 in silence; the tool of before crashed
        on both (`KeyError`, `IndexError`).
        """
        entry = {"pk": 112, "field": "title", "lang": "ru",
                 "translit_token": "Каместрес", "mnemonic": "Camestres"}
        cases = [
            ("column absent from the header", self.TO_CONVERT, dict(entry, lang="pt"),
             "plan entry (pk 112, title_pt) names a column absent from the header"),
            ("record shorter than its header", "112,Syllogisme Camestres\r\n", entry,
             "record 2 carries 2 cell(s): column title_ru is absent from it"),
        ]
        for label, body, plan_entry, cause in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as d:
                    p = os.path.join(d, "virtues.csv")
                    self._write_raw(p, body.encode("utf-8"))
                    self._refuses(p, [plan_entry], cause)

    def test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires(self):
        """The refusals reach the command line as a named message, not as a traceback.

        The guards raise, and main() used not to catch: traceback, exit 1. A refusal
        is named -- the form this tool already used for its ambiguous cells
        (`REFUSED: …` on stderr, exit 2). The nominal path keeps its code 0.
        """
        refusals = [
            ("guard 1 (a) -- the number of records", self.STRAY_QUOTE),
            ("guard 1 (b) -- the cells of a record", self.TEXT_AFTER_QUOTE),
            ("guard 2 -- the serialisation of the cell", self.BARE_QUOTES),
            ("a target carried by two records", self.TWICE_112),
        ]
        for label, body in refusals:
            with self.subTest(refusal=label):
                with tempfile.TemporaryDirectory() as d:
                    p = os.path.join(d, "virtues.csv")
                    self._write_raw(p, body.encode("utf-8"))
                    with open(p, "rb") as f:
                        before = f.read()
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        rc = M.main(["--csv", p, "--apply"])
                    self.assertEqual(rc, 2, err.getvalue())
                    self.assertTrue(err.getvalue().startswith("REFUSED: "), err.getvalue())
                    with open(p, "rb") as f:
                        self.assertEqual(f.read(), before, "a refusal wrote bytes")
        # the nominal path keeps exit 0 and says what it did
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_raw(p, self.TO_CONVERT.encode("utf-8"))
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = M.main(["--csv", p, "--apply"])
            self.assertEqual((rc, err.getvalue()), (0, ""))
            self.assertIn("Applied 1 replacement(s) to ", out.getvalue())

    def test_apply_changes_only_the_bytes_of_the_target_cells_in_a_multi_line_csv(self):
        """The cell shapes the Virtues CSV does not carry today, in one file.

        A quoted cell with a bare LF inside, placed BEFORE the targeted cell (the
        offsets of the target are counted across it), a quoted cell with CRLF and a
        comma inside, doubled quotes, empty cells written `""`, no line ending after
        the last record. Two cells are converted (ar, fa); everything else is copied
        byte for byte.
        """
        body = ('112,Syllogisme Camestres,,"قياس كامستريس","\n","قیاس کامسترس",'
                '"dit ""Camestres"" ici","ligne une\nligne deux"\r\n'
                '113,Syllogisme Festino,Силлогизм Festino,قياس Festino,Festino三段论,قیاس Festino,'
                '"première, ligne\r\ndeuxième ligne",""')
        ar_old, ar_new = "قياس كامستريس", "قياس Camestres"
        fa_old, fa_new = "قیاس کامسترس", "قیاس Camestres"
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            self._write_raw(p, body.encode("utf-8"))
            with open(p, "rb") as f:
                before = f.read()
            plan, ambig = M.build_conversion_plan(self._read_csv(p))
            self.assertEqual(ambig, [])
            self.assertEqual([(e["pk"], e["lang"]) for e in plan], [(112, "ar"), (112, "fa")])
            n = M.apply_plan(p, plan)
            with open(p, "rb") as f:
                after = f.read()
            self.assertEqual(n, 2)
            self.assertEqual(before.count(ar_old.encode("utf-8")), 1)
            self.assertEqual(before.count(fa_old.encode("utf-8")), 1)
            expected = before.replace(ar_old.encode("utf-8"), ar_new.encode("utf-8"))
            expected = expected.replace(fa_old.encode("utf-8"), fa_new.encode("utf-8"))
            self.assertEqual(after, expected,
                             "only the bytes of the two targeted cells may change")
            self.assertFalse(after.endswith(b"\r\n"), "the last record must keep its shape")
            self.assertEqual(after.count(b"\n"), before.count(b"\n"),
                             "the line ends inside the cells must be left alone")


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

    def test_apply_on_the_real_corpus_changes_no_byte(self):
        """P24-200: on today's corpus, --apply with an empty plan rewrote the file.

        Measured 01/01/2027 with the previous writing (csv.writer, QUOTE_MINIMAL):
        932 041 bytes in, 932 035 bytes out, exit 0, "Applied 0 replacement(s)" —
        six bytes of quoting drift for zero conversion. The corpus is read, never
        rewritten, when there is nothing to convert.
        """
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "virtues.csv")
            shutil.copyfile(REAL_CSV, p)
            with open(p, "rb") as f:
                before = f.read()
            plan, ambig = M.build_conversion_plan(self._rows())
            self.assertEqual(ambig, [])
            n = M.apply_plan(p, plan)
            with open(p, "rb") as f:
                after = f.read()
            self.assertEqual(n, 0)
            self.assertEqual(len(after), len(before),
                             f"the corpus changed size: {len(before)} -> {len(after)}")
            self.assertEqual(after, before,
                             "the corpus was rewritten although there was nothing to convert")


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
