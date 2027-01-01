#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mnemonics_to_latin.py — deterministic Virtues syllogistic-mnemonic normaliser (#654).

Decision (VERIFIED jsboige 2026-07-04, dispatch q9xpks): Option B "keep-Latin" (Scenario
S2 of docs/investigations/2026-07-03-654-mnemonics-celltable.md). The 19 classical syllogistic
mnemonics (Barbara, Celarent, ... Bamalip) are LATIN CANONICAL technical terms; the languages
that transliterated some of them to native script (RU/AR/ZH/FA) revert to the Latin form for
consistency with FR/EN/ES/PT, which already keep them Latin (20/20).

WHY A SCRIPT (not gpt-5.5, not a C# test)
  This is NOT translation. It is a deterministic script-conversion: a fixed Latin technical
  term already present in title_fr must replace its transliterated rendering in the 4 non-Latin
  languages. gpt-5.5 would be inappropriate (would hallucinate transliterations / drift). A
  Python stdlib script reads the CSV, builds a verified per-cell replacement plan, and applies
  it. The transliteration per language is NOT invented — it is detected in the current cell and
  swapped for the canonical Latin form already in title_fr for that pk.

WHAT IT DOES (Option B / S2 — keep-Latin)
  For each mnemonic pk (106-127, the 19 depth-7 CQ rows whose title_fr = "Syllogisme <M>"),
  and each of RU/AR/ZH/FA:
    - If title_<lang> already contains the Latin mnemonic  -> kept-Latin, SKIP.
    - Else (transliterated) -> extract the transliterated token by removing the language's
      structural native words (Силлогизм / قياس / 三段论 / 式 / ...), verify the residue is a
      single non-empty token with no Latin leakage, and plan the replacement
      "<translit>" -> "<M>" inside title_<lang>.

SCOPE (verified code=truth on master d90ce613, where FR title carries a mnemonic)
  52 title cells transliterated: RU 14 / AR 16 / ZH 6 / FA 16.
  description cells: 0 (descriptions carry no mnemonic). remark cells: 14 — OUT OF SCOPE per
  dispatch (title only); surfaced in the dry-run report as a follow-up flag, not converted.

USAGE
  python tools/mnemonics_to_latin.py --csv "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"
      # default: dry-run, prints the 52-cell plan + summary, writes no file.

  python tools/mnemonics_to_latin.py --csv <PATH> --report docs/investigations/<NAME>.md
      # dry-run, additionally writes a markdown report (the 52 cells before/after).

  python tools/mnemonics_to_latin.py --csv <PATH> --apply
      # WRITES the CSV in place (UTF-8 BOM preserved, line-by-line targeted replace so the
      # rest of the file — quoting, delimiters, line endings — is byte-preserved except the
      # swapped mnemonic token). GATED: do NOT run --apply on prod CSV until #654 is unblocked
      # post-tag (dispatch q9xpks). Use --dry-run until then.

  python tools/test_mnemonics_to_latin.py
      # stdlib unittest: logic contract (mnemonic extraction, translit detection per lang,
      # plan-building on synthetic CSV, apply round-trip, 52-cell grounding on the real CSV).

DEPENDENCIES: Python 3 stdlib only (csv, argparse, os, sys, re, collections).

Exit codes: 0 = plan built / applied cleanly; 1 = CSV not found;
            2 = one or more AMBIGUOUS cells detected (residue not a single clean token) — the
            plan still prints but --apply is refused until the ambiguous cells are reviewed and
            resolved in this file;
            2 also = a guard of apply_plan refused the writing (`REFUSED: <cause>` on stderr,
            nothing written — see the comment block above split_records).
"""

import argparse
import csv
import os
import re
import sys
from collections import OrderedDict

# ─────────────────────────────────────────────────────────────────────────────
# Constants — grounded in the corpus (code=truth), never from memory.
# 19 classical syllogistic mnemonics, source: docs/investigations/2026-07-03-654
# (verified against title_fr of pks 106-127 on master d90ce613).
# ─────────────────────────────────────────────────────────────────────────────

MNEMONICS = [
    "Barbara", "Celarent", "Darii", "Ferio", "Cesare", "Camestres", "Festino",
    "Baroco", "Darapti", "Felapton", "Disamis", "Datisi", "Bocardo", "Ferison",
    "Camenes", "Dimatis", "Fesapo", "Fresison", "Bamalip",
]

# The 19 pks whose title_fr = "Syllogisme <M>" (pks 110/115/122 are figure-rows, no mnemonic).
MNEMONIC_PKS = [106, 107, 108, 109, 111, 112, 113, 114, 116, 117, 118, 119,
                120, 121, 123, 124, 125, 126, 127]

# Map pk -> canonical Latin mnemonic (extracted from title_fr, verified code=truth).
# Built once from the FR column; asserted in tests.
_PK_TO_MNEMONIC = {
    106: "Barbara", 107: "Celarent", 108: "Darii", 109: "Ferio", 111: "Cesare",
    112: "Camestres", 113: "Festino", 114: "Baroco", 116: "Darapti", 117: "Felapton",
    118: "Disamis", 119: "Datisi", 120: "Bocardo", 121: "Ferison", 123: "Camenes",
    124: "Dimatis", 125: "Fesapo", 126: "Fresison", 127: "Bamalip",
}

# Languages in scope (the 4 that transliterate Latin mnemonics).
LANGS = ["ru", "ar", "zh", "fa"]

# Structural native words surrounding the mnemonic in each language.
# Learned from the kept-Latin cells (e.g. RU pk106 "Силлогизм Barbara"): remove these and the
# residue is the mnemonic token (Latin in kept cells, transliterated in the cells we convert).
# Order matters for ZH (longest first so "式三段论" strips before "三段论").
STRUCTURAL_TOKENS = {
    "ru": ["Силлогизм"],
    "ar": ["قياس", "المنطقي"],   # "قياس <M>" or "قياس <M> المنطقي"
    "zh": ["式三段论", "三段论"],  # "<M>三段论" or "<M> 式三段论"
    "fa": ["قیاس"],
}

# Regex: detect a Latin mnemonic as a standalone Latin word (case-sensitive — the canonical
# forms are capitalised). Used to (a) extract M from title_fr, (b) detect kept-Latin cells to
# skip, (c) verify the proposed title now carries M.
#
# We CANNOT use \b...\b here: under re.UNICODE (default for str), \w includes CJK/Arabic/Cyrillic
# letters, so \b does NOT fire at the Latin→CJK boundary (e.g. "Festino三段论" — no \b between the
# 'o' and '三'). We assert Latin-letter boundaries only: (?<![A-Za-z]) / (?![A-Za-z]). This still
# matches "Festino" glued to CJK/Arabic/Cyrillic script, which is exactly what we want.
_MNEMONIC_RE = re.compile(r"(?<![A-Za-z])(" + "|".join(MNEMONICS) + r")(?![A-Za-z])")

# Latin-letter range (basic) to detect Latin leakage in a supposedly-transliterated residue.
_LATIN_RE = re.compile(r"[A-Za-z]")


# ─────────────────────────────────────────────────────────────────────────────
# Core logic
# ─────────────────────────────────────────────────────────────────────────────

def extract_mnemonic_latin(title_fr):
    """Return the canonical Latin mnemonic present in title_fr, or None.

    title_fr for mnemonic pks is always "Syllogisme <M>" (verified). We match <M> against the
    19 known forms. Returns None if no mnemonic is present (e.g. a figure-row title).
    """
    if not title_fr:
        return None
    m = _MNEMONIC_RE.search(title_fr)
    return m.group(1) if m else None


def extract_translit_token(title_lang, lang):
    """Extract the transliterated mnemonic token from a non-Latin title cell.

    Strips the language's structural native words (STRUCTURAL_TOKENS[lang]) and surrounding
    whitespace from title_lang. The residue is the mnemonic token — either Latin (kept) or
    transliterated. Caller distinguishes via has_latin_mnemonic().

    Returns (residue, ambiguous_flag):
      - residue: the stripped string
      - ambiguous_flag: True if the residue is empty OR contains a space (multi-token) OR
        contains Latin letters (would mean we missed a structural word). Ambiguous cells are
        excluded from the plan and surfaced for manual review.
    """
    if not title_lang:
        return "", True  # missing cell — ambiguous (cannot convert safely)
    s = title_lang
    for tok in STRUCTURAL_TOKENS.get(lang, []):
        s = s.replace(tok, "")
    s = s.strip().strip("‏‎").strip()  # strip RTL/LTR marks + whitespace
    ambiguous = False
    if not s or " " in s:
        ambiguous = True
    if _LATIN_RE.search(s):
        # Latin letters remain -> a structural word was not stripped -> unsafe.
        ambiguous = True
    return s, ambiguous


def has_latin_mnemonic(cell):
    """True if the cell already contains a Latin mnemonic (kept-Latin -> skip)."""
    return bool(cell) and bool(_MNEMONIC_RE.search(cell))


def build_conversion_plan(rows, fields=("title",)):
    """Build the per-cell replacement plan for Option B (keep-Latin).

    rows: list of dict (DictReader rows), keyed by column name incl. 'pk', 'title_fr',
          'title_ru', ... 'title_fa'. Pass the full Virtues CSV rows.
    fields: tuple of field prefixes to scan (default title-only). Add 'remark' to also
          scan remark_<lang> (the ~14 transliterated remark cells — separate scope, opt-in).

    Returns a list of OrderedDict entries:
      {pk, lang, field, mnemonic, current, translit_token, proposed}
    for every transliterated cell (Option B reverts them to Latin). Ambiguous cells
    are returned separately via the second return value (list of {pk, lang, field, current,
    reason}) so the caller can surface them without blocking the clean plan.
    """
    plan = []
    ambiguous = []
    for r in rows:
        try:
            pk = int(r["pk"])
        except (KeyError, ValueError, TypeError):
            continue
        if pk not in MNEMONIC_PKS:
            continue
        for field in fields:
            # Canonical Latin mnemonic M is sourced from the FR counterpart of the SAME field.
            # For `title` that is title_fr (always "Syllogisme <M>"); for `remark`, remark_fr.
            M = extract_mnemonic_latin(r.get(f"{field}_fr", ""))
            if M is None:
                # FR counterpart has no mnemonic for this pk/field — nothing to convert.
                continue
            for lang in LANGS:
                cell = r.get(f"{field}_{lang}", "")
                if has_latin_mnemonic(cell):
                    continue  # kept-Latin
                if not cell.strip():
                    # blank cell — not a transliteration, out of scope (blank-fill is another lane)
                    continue
                token, is_amb = extract_translit_token(cell, lang)
                if is_amb:
                    ambiguous.append({
                        "pk": pk, "lang": lang, "field": field, "mnemonic": M,
                        "current": cell, "residue": token,
                        "reason": "empty/multi-token/Latin-leak" if token else "empty-residue",
                    })
                    continue
                proposed = cell.replace(token, M)
                # Safety: the replacement must actually change the cell and M must now be present.
                if proposed == cell or not has_latin_mnemonic(proposed):
                    ambiguous.append({
                        "pk": pk, "lang": lang, "field": field, "mnemonic": M,
                        "current": cell, "residue": token,
                        "reason": "replace-noop-or-missing-after",
                    })
                    continue
                plan.append(OrderedDict([
                    ("pk", pk), ("lang", lang), ("field", field), ("mnemonic", M),
                    ("current", cell), ("translit_token", token),
                    ("proposed", proposed),
                ]))
    return plan, ambiguous


def render_report(plan, ambiguous, csv_path):
    """Return a human-readable markdown report (string) of the dry-run plan."""
    lines = []
    lines.append(f"# #654 mnemonics → Latin (Option B / S2) — dry-run report\n")
    lines.append(f"**Source CSV:** `{csv_path}`\n")
    lines.append(f"**Decision:** keep-Latin (VERIFIED jsboige 2026-07-04, dispatch q9xpks).\n")
    total = len(plan)
    fields = sorted({e["field"] for e in plan} | {a["field"] for a in ambiguous}) or ["title"]
    by_lang = {lang: sum(1 for e in plan if e["lang"] == lang) for lang in LANGS}
    lines.append(f"**Fields scanned:** {', '.join(fields)}\n")
    lines.append(f"**Cells to convert: {total}** "
                 f"(RU {by_lang.get('ru',0)} / AR {by_lang.get('ar',0)} / ZH {by_lang.get('zh',0)} / FA {by_lang.get('fa',0)})\n")
    if ambiguous:
        lines.append(f"\n> ⚠️ AMBIGUOUS cells excluded from the plan: {len(ambiguous)} (see bottom).\n")
    lines.append("\n## Plan (before → after)\n")
    for e in plan:
        lines.append(
            f"- **pk {e['pk']} [{e['lang']}] {e['field']}** `{e['mnemonic']}`: "
            f"`{e['current']}` → `{e['proposed']}` "
            f"(token `{e['translit_token']}` → `{e['mnemonic']}`)"
        )
    if ambiguous:
        lines.append("\n## ⚠️ Ambiguous cells (excluded — manual review)\n")
        for a in ambiguous:
            lines.append(
                f"- pk {a['pk']} [{a['lang']}] {a['field']} `{a['mnemonic']}`: "
                f"`{a['current']}` (residue `{a['residue']}`, reason: {a['reason']})"
            )
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Byte-faithful writing (P24-200, #654)
#
# The writing used to re-serialise the WHOLE file with csv.writer (QUOTE_MINIMAL, CRLF).
# That is not a byte-faithful edit: on today's corpus (measured 01/01/2027) an --apply
# with an EMPTY plan rewrote 932 041 bytes into 932 035 — six bytes of quoting drift —
# and still exited 0 with "Applied 0 replacement(s)". The repository's rule on the
# dataset CSVs is surgical editing; a tool that rewrites the whole file is not that.
#
# The writing below is surgical: the file is split into records (quote-aware), the
# bytes of the targeted cell are replaced in place, and every other byte is copied
# verbatim. Three guards keep it safe:
#   1. the scanner's decoding of every record is cross-checked against csv.reader's;
#      if the two disagree, nothing is written at all;
#   2. a cell is rewritten only when its serialisation round-trips exactly
#      (serialize(value) == the bytes found in the file);
#   3. when the plan is empty, the file is not opened for writing at all.
#
# Two refusals are named as well, so that they never read as "nothing to do": a plan
# entry whose pk is carried by more than one record (the target is ambiguous), and a
# plan entry whose cell cannot be located (column absent from the header, or absent
# from a record shorter than its header). Every refusal is a WriteRefused: nothing
# has been written, and main() answers `REFUSED: <cause>` + exit 2.
#
# NOT ATOMIC (known, inherited): the file is truncated then rewritten in place; a
# write interrupted between the two leaves the file truncated, with no backup.
# ─────────────────────────────────────────────────────────────────────────────


class WriteRefused(ValueError):
    """A guard of apply_plan refused the writing; the message names the cause.

    Nothing has been written when it is raised: every guard fires before the file is
    opened for writing. main() turns it into `REFUSED: <cause>` + exit 2 -- the form
    this tool already used for its ambiguous-cells refusal. A refusal is named: never
    a traceback, never a silent "nothing to do".
    """


def split_records(text):
    """Split raw CSV text into records, quote-aware.

    Returns a list of (record_text, terminator): the record's text without its line
    ending, and the line ending exactly as found ("\\r\\n", "\\n", or "" at end of file).
    A quoted cell may contain newlines: they stay inside their record.
    """
    records = []
    start = 0
    i = 0
    n = len(text)
    in_quotes = False
    while i < n:
        ch = text[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':  # escaped quote
                    i += 2
                    continue
                in_quotes = False
            i += 1
            continue
        if ch == '"':
            in_quotes = True
            i += 1
            continue
        if ch == "\r" and i + 1 < n and text[i + 1] == "\n":
            records.append((text[start:i], "\r\n"))
            i += 2
            start = i
            continue
        if ch == "\n":
            records.append((text[start:i], "\n"))
            i += 1
            start = i
            continue
        i += 1
    if start < n:
        records.append((text[start:], ""))
    return records


def scan_fields(record):
    """Return [(start, end, value)] for each field of one record.

    start/end delimit the field's serialised bytes inside `record` (the quotes are
    part of the span); value is the decoded text (a doubled quote inside a quoted
    field decodes to one quote).
    """
    if not record:
        return []
    fields = []
    i = 0
    n = len(record)
    start = 0
    while True:
        if i < n and record[i] == '"':
            i += 1
            buf = []
            while i < n:
                ch = record[i]
                if ch == '"':
                    if i + 1 < n and record[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(ch)
                i += 1
            fields.append((start, i, "".join(buf)))
            j = record.find(",", i)
            if j == -1:
                break
            i = j + 1
            start = i
        else:
            j = record.find(",", i)
            if j == -1:
                fields.append((start, n, record[start:n]))
                break
            fields.append((start, j, record[start:j]))
            i = j + 1
            start = i
    return fields


def serialize_field(value, quoted):
    """Serialise a field value; `quoted` keeps the original quoting style when True."""
    if quoted or any(c in value for c in ',"\r\n'):
        return '"' + value.replace('"', '""') + '"'
    return value


def apply_plan(csv_path, plan):
    """Apply the plan in place, changing ONLY the bytes of the targeted cells.

    The description_*/remark_* fields of a targeted row are left untouched — they are
    out of the title-only scope of dispatch q9xpks, even when they also contain the
    transliterated mnemonic. Every byte outside a rewritten cell is copied verbatim
    (quoting, delimiters, line endings, BOM).

    Returns the number of cells modified. When the plan touches nothing, the file is
    NOT written: it stays byte-identical (P24-200).

    Raises WriteRefused (a ValueError) BEFORE anything is written when a guard fires,
    or when a plan entry cannot be applied unambiguously -- see the comment block
    above split_records. A plan entry whose pk or whose transliterated token is not in
    the file is a mismatch, not an error: it is skipped, as it always was.
    """
    import io
    with open(csv_path, "rb") as f:
        raw_bytes = f.read()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    # utf-8-sig strips the BOM when decoding (so we detected it at byte level above).
    text = raw_bytes.decode("utf-8-sig")

    records = split_records(text)
    if not records:
        return 0
    header = [value for (_s, _e, value) in scan_fields(records[0][0])]
    col_idx = {name: i for i, name in enumerate(header)}

    # Guard 1 — the scanner must decode exactly like the standard library does.
    # Two independent checks: the number of records (1a), and the cells of each record
    # of the common prefix (1b). Each can fire alone -- the bench pins them separately.
    rows_std = list(csv.reader(io.StringIO(text, newline="")))
    if len(rows_std) != len(records):
        raise WriteRefused("records/scanner disagree with csv.reader (%d vs %d) — refusing to write"
                           % (len(records), len(rows_std)))
    for row_std, (rec_text, _terminator) in zip(rows_std, records):
        if [value for (_s, _e, value) in scan_fields(rec_text)] != row_std:
            raise WriteRefused("scanner disagrees with csv.reader on a record — refusing to write")

    records_of_pk = {}  # pk -> the indexes of every record carrying it (0 = header)
    for index, (rec_text, _terminator) in enumerate(records):
        if index == 0:
            continue
        values = [value for (_s, _e, value) in scan_fields(rec_text)]
        try:
            pk = int(values[col_idx["pk"]])
        except (KeyError, IndexError, ValueError):
            continue
        records_of_pk.setdefault(pk, []).append(index)

    edits = {}
    for e in plan:
        indexes = records_of_pk.get(e["pk"])
        if not indexes:
            continue  # pk absent from the file — mismatch — skip, do not fail the run
        if len(indexes) > 1:
            # Named refusal. Without it the last record won silently, and guard 2 then
            # refused with a cause that named the serialisation, not the real one.
            raise WriteRefused("pk %s is carried by %d records (numbers %s, header = 1) — "
                               "refusing to write: the target is ambiguous"
                               % (e["pk"], len(indexes),
                                  ", ".join(str(i + 1) for i in indexes)))
        record_index = indexes[0]
        column = col_idx.get("%s_%s" % (e["field"], e["lang"]))
        if column is None:
            # Named refusal. The plan builder only emits columns it has read, so this
            # is reachable by a direct call only -- and must not read as "nothing to do".
            raise WriteRefused("plan entry (pk %s, %s_%s) names a column absent from the header "
                               "— refusing to write" % (e["pk"], e["field"], e["lang"]))
        fields = scan_fields(records[record_index][0])
        if column >= len(fields):
            raise WriteRefused("record %d carries %d cell(s): column %s_%s is absent from it "
                               "— refusing to write"
                               % (record_index + 1, len(fields), e["field"], e["lang"]))
        start, end, value = fields[column]
        token = e["translit_token"]
        if token not in value:
            continue  # already converted / mismatch — skip, do not fail the run
        edits.setdefault(record_index, []).append(
            (start, end, value, value.replace(token, e["mnemonic"], 1)))

    if not edits:
        return 0  # nothing to change — the file is not opened for writing at all

    applied = 0
    new_records = list(records)
    for record_index, items in edits.items():
        rec_text = records[record_index][0]
        for start, end, old_value, new_value in sorted(items, key=lambda it: it[0], reverse=True):
            raw_cell = rec_text[start:end]
            quoted = raw_cell.startswith('"')
            # Guard 2 — the cell's serialisation must round-trip exactly.
            if serialize_field(old_value, quoted) != raw_cell:
                raise WriteRefused("cell serialisation is not reproducible — refusing to write")
            rec_text = rec_text[:start] + serialize_field(new_value, quoted) + rec_text[end:]
            applied += 1
        new_records[record_index] = (rec_text, records[record_index][1])

    out_text = "".join(rec + terminator for rec, terminator in new_records)
    out_bytes = (b"\xef\xbb\xbf" if has_bom else b"") + out_text.encode("utf-8")

    with open(csv_path, "wb") as f:
        f.write(out_bytes)
    return applied


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

DEFAULT_CSV = os.path.join("Cards", "Fallacies", "Argumentum Virtues - Taxonomy.csv")


def main(argv=None):
    p = argparse.ArgumentParser(description="Virtues syllogistic-mnemonic normaliser (#654, Option B keep-Latin).")
    p.add_argument("--csv", default=DEFAULT_CSV, help="Path to the Virtues taxonomy CSV.")
    p.add_argument("--dry-run", action="store_true", default=True,
                   help="Default: build the plan and print it, write no file.")
    p.add_argument("--apply", action="store_true",
                   help="Write the CSV in place (line-by-line targeted replace). GATED post-tag.")
    p.add_argument("--report", default=None,
                   help="Optional path to write a markdown dry-run report.")
    p.add_argument("--fields", default="title",
                   help="Comma-separated field prefixes to scan (default 'title'). Add 'remark' "
                        "to also scan remark_<lang> (~14 transliterated cells, separate scope).")
    args = p.parse_args(argv)

    if not os.path.exists(args.csv):
        print(f"ERROR: CSV not found: {args.csv}", file=sys.stderr)
        return 1

    fields = tuple(f.strip() for f in args.fields.split(",") if f.strip())

    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    plan, ambiguous = build_conversion_plan(rows, fields=fields)

    by_field_lang = {}
    for e in plan:
        by_field_lang[(e["field"], e["lang"])] = by_field_lang.get((e["field"], e["lang"]), 0) + 1
    print(f"#654 Option B (keep-Latin) plan [{','.join(fields)}]: {len(plan)} cells")
    for field in fields:
        fld = {lang: by_field_lang.get((field, lang), 0) for lang in LANGS}
        print(f"  {field}: RU {fld['ru']} / AR {fld['ar']} / ZH {fld['zh']} / FA {fld['fa']}")
    if ambiguous:
        print(f"⚠️ {len(ambiguous)} ambiguous cell(s) excluded — see below.", file=sys.stderr)

    if args.report:
        os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(render_report(plan, ambiguous, args.csv))
        print(f"Report written: {args.report}")

    if args.apply:
        if ambiguous:
            print("REFUSED: --apply cannot run while ambiguous cells exist. Resolve them in "
                  "STRUCTURAL_TOKENS / extract_translit_token first.", file=sys.stderr)
            return 2
        try:
            n = apply_plan(args.csv, plan)
        except WriteRefused as exc:
            # A named refusal, not a traceback: nothing has been written.
            print(f"REFUSED: {exc}", file=sys.stderr)
            return 2
        if n:
            print(f"Applied {n} replacement(s) to {args.csv}")
        else:
            print(f"Applied 0 replacement(s) to {args.csv} — file unchanged (not written)")
        return 0

    # dry-run: always print the plan summary (first 60 entries) for eyeballing
    for e in plan[:60]:
        print(f"  pk {e['pk']:>3} [{e['lang']}] {e['field']:<7} {e['mnemonic']:<10} "
              f"`{e['current']}` -> `{e['proposed']}`")
    if len(plan) > 60:
        print(f"  ... ({len(plan) - 60} more)")
    for a in ambiguous:
        print(f"  AMBIGUOUS pk {a['pk']} [{a['lang']}] {a['field']}: `{a['current']}` "
              f"(residue `{a['residue']}`, {a['reason']})", file=sys.stderr)
    return 2 if ambiguous else 0


if __name__ == "__main__":
    sys.exit(main())
