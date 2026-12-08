#!/usr/bin/env python3
"""P23-81 (#2472) -- back-to-top anchor of the 2shineBS5 skin: resource key, dry-run patch, check.

Measured 2026-12-04 on ``master`` ``cadde6b2`` (the reference copy of the skin tracked here):

* ``controls/theme-body.ascx:124`` and ``Landingpage.ascx:99`` carry the anchor
  ``<a id="to-shine-to-top" href="#" title="Nach oben" rel="nofollow">`` -- the German label is
  **hard-coded** and the skin reads no resource for it.
* The skin ships the key ``ToTop.Text`` (``2shine.resx`` = "Back to top", ``2shine.de-DE.resx`` =
  "Nach oben"); the seven other site cultures carry no such key.
* Served pages: one anchor per page, title "Nach oben" in the eight languages measured
  (fr, en, ru, pt, es, ar, fa, zh) -- the defect does not depend on the language.

Correction proposed: the anchor reads ``LocalizeString("ToTop.Text")`` -- the mechanism the skin
already uses at eight call sites of the same file (measured on ``cadde6b2``: lines 12, 50, 63, 92,
157, 158) -- and the seven non-English site cultures get the key.

The tool acts only on the path it is given. The production gesture (copying the files into the
served skin tree) belongs to web2; this repository deploys nothing.

Line endings: the patch writes the inserted block with the line ending it finds -- LF or CRLF --
and leaves a BOM in place, so it can target the served tree (CRLF, measured by web2 on
2026-12-05). A file whose line endings are mixed is refused rather than rewritten.

Modes (the path is a positional value: it PRECEDES the flag that qualifies it)
  --simulate DIR           print the label each portal culture resolves to (writes nothing)
  --patch SRC --out DST    copy the files into DST and patch the COPIES (dry-run)
  --patch DIR --in-place   patch DIR itself
  --check DIR              exit 0 iff every post-condition holds on DIR
  --self-test              build fixtures, exercise every mode and every refusal

Exit codes: 0 ok, 1 a check failed, 2 a precondition or usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

SKIN_ASCX = ("controls/theme-body.ascx", "Landingpage.ascx")
RESX_DIR = "App_LocalResources"

OLD_ANCHOR = b'<a id="to-shine-to-top" href="#" title="Nach oben" rel="nofollow">'
NEW_ANCHOR = b'<a id="to-shine-to-top" href="#" title="<%= LocalizeString("ToTop.Text") %>" rel="nofollow">'

# The seven non-English site cultures get the key; en-US keeps the invariant English
# ("Back to top"), exactly like "SkipLink.MainContent", which the same files carry for the
# seven cultures and leave to the invariant file.
LABELS = {
    "fr-FR": "Retour en haut de page",
    "ru-RU": "Наверх",
    "pt-BR": "Voltar ao topo",
    "es-ES": "Volver arriba",
    "zh-CN": "返回顶部",
    "ar-SA": "العودة إلى الأعلى",
    "fa-IR": "بازگشت به بالا",
}
PORTAL_CULTURES = ("fr-FR", "en-US", "ru-RU", "pt-BR", "es-ES", "zh-CN", "ar-SA", "fa-IR")

COMMENT = (
    "  <!-- #2472 P23-81: title of the back-to-top anchor (controls/theme-body.ascx,\n"
    "       Landingpage.ascx) — the skin served its German label hard-coded, in every\n"
    "       language (measured 2026-12-04). -->\n"
)


class Precondition(Exception):
    """The tree is not in the state the patch expects; nothing is written."""


def resx_path(root: pathlib.Path, culture: str) -> pathlib.Path:
    name = "2shine.resx" if culture == "" else f"2shine.{culture}.resx"
    return root / RESX_DIR / name


def read_values(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    node = ET.fromstring(raw.decode("utf-8-sig"))
    return {e.get("name"): (e.findtext("value") or "") for e in node.findall("data")}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def line_ending(data: bytes, rel: str) -> bytes:
    """The file's own line ending: CRLF if it carries any, LF otherwise. Mixed is refused --
    the inserted block would then have to pick a convention the file does not hold."""
    crlf = data.count(b"\r\n")
    bare_lf = data.count(b"\n") - crlf
    if crlf and bare_lf:
        raise Precondition(f"{rel}: mixed line endings ({bare_lf} LF, {crlf} CRLF) -- nothing written")
    return b"\r\n" if crlf else b"\n"


def patch_ascx(data: bytes, rel: str) -> bytes:
    if data.count(OLD_ANCHOR) == 0:
        raise Precondition(f"{rel}: no hard-coded German anchor found -- already patched? nothing written")
    if data.count(OLD_ANCHOR) > 1:
        raise Precondition(f"{rel}: {data.count(OLD_ANCHOR)} occurrences of the anchor -- ambiguous; nothing written")
    if b"LocalizeString" not in data:
        raise Precondition(f"{rel}: no LocalizeString() in the file -- nothing written")
    # A single line is replaced in place: no line ending is introduced, so a BOM or CRLF file is
    # patched as it stands (the served tree is CRLF; measured by web2 on 2026-12-05).
    return data.replace(OLD_ANCHOR, NEW_ANCHOR)


def patch_resx(data: bytes, culture: str, rel: str) -> bytes:
    if data.count(b"</root>") != 1:
        raise Precondition(f"{rel}: {data.count(b'</root>')} </root> -- unexpected shape; nothing written")
    if b"ToTop.Text" in data:
        raise Precondition(f"{rel}: ToTop.Text already present -- nothing written")
    return data.replace(b"</root>", resx_block(culture, line_ending(data, rel)) + b"</root>")


def resx_block(culture: str, eol: bytes = b"\n") -> bytes:
    """The exact bytes inserted before ``</root>``: a comment and one ``ToTop.Text`` entry,
    written with the line ending of the file that receives them."""
    block = (
        COMMENT
        + '  <data name="ToTop.Text" xml:space="preserve">\n'
        + f"    <value>{escape(LABELS[culture])}</value>\n"
        + "  </data>\n"
    )
    return block.encode("utf-8").replace(b"\n", eol)


def touched_files(root: pathlib.Path) -> list:
    files = [root / rel for rel in SKIN_ASCX]
    files += [resx_path(root, c) for c in ("", "de-DE", "en-US")]
    files += [resx_path(root, c) for c in LABELS]
    return files


def copy_tree_files(src: pathlib.Path, dst: pathlib.Path) -> None:
    for rel in [p.relative_to(src) for p in touched_files(src)]:
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / rel, target)


def patch_tree(root: pathlib.Path) -> list:
    """Patch the tree in place; returns the per-file report. Raises Precondition, writes nothing."""
    planned = []
    for rel in SKIN_ASCX:
        path = root / rel
        planned.append((path, patch_ascx(path.read_bytes(), rel)))
    for culture in LABELS:
        path = resx_path(root, culture)
        rel = f"{RESX_DIR}/{path.name}"
        planned.append((path, patch_resx(path.read_bytes(), culture, rel)))
    report = []
    for path, new in planned:
        old = path.read_bytes()
        path.write_bytes(new)
        report.append((path, len(old), len(new), sha(old)[:12], sha(new)[:12]))
    return report


def check_tree(root: pathlib.Path) -> list:
    """Return the list of failed post-conditions (empty = the tree holds the correction)."""
    failures = []
    for rel in SKIN_ASCX:
        path = root / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        data = path.read_bytes()
        if OLD_ANCHOR in data:
            failures.append(f"{rel}: the German label is still hard-coded")
        if data.count(NEW_ANCHOR) != 1:
            failures.append(f"{rel}: {data.count(NEW_ANCHOR)} occurrences of the localised anchor")
        if b"protected string LocalizeString(string key)" not in data:
            failures.append(f"{rel}: LocalizeString(string key) not found -- the call would not compile")
    for culture, expected in LABELS.items():
        path = resx_path(root, culture)
        if not path.exists():
            failures.append(f"{path.name}: missing")
            continue
        try:
            values = read_values(path)
        except ET.ParseError as exc:
            failures.append(f"{path.name}: not well-formed XML ({exc})")
            continue
        if values.get("ToTop.Text") != expected:
            failures.append(f"{path.name}: ToTop.Text = {values.get('ToTop.Text')!r}, expected {expected!r}")
    invariant = resx_path(root, "")
    if not invariant.exists():
        failures.append("2shine.resx: missing")
    else:
        try:
            values = read_values(invariant)
        except ET.ParseError as exc:
            failures.append(f"2shine.resx: not well-formed XML ({exc})")
        else:
            if not values.get("ToTop.Text"):
                failures.append("2shine.resx: no ToTop.Text -- the fallback would be empty")
    return failures


def resolve(root: pathlib.Path, culture: str) -> tuple:
    """What ``LocalizeString("ToTop.Text")`` yields for a culture: the culture file's value when
    it carries the key, else the invariant file's -- the chain of theme-body.ascx (CultureString,
    then Localization.GetString on the resource path). An emulation, not a DNN render."""
    path = resx_path(root, culture)
    if path.exists():
        try:
            value = read_values(path).get("ToTop.Text", "")
        except ET.ParseError:
            return ("<xml ill-formed>", path.name)
        if value:
            return (value, path.name)
    invariant = resx_path(root, "")
    if invariant.exists():
        try:
            return (read_values(invariant).get("ToTop.Text", "<absent>"), "2shine.resx (invariant)")
        except ET.ParseError:
            return ("<xml ill-formed>", "2shine.resx (invariant)")
    return ("<absent>", "<no invariant file>")


def simulate(root: pathlib.Path) -> dict:
    """Print and return, per portal culture, what the anchor's title resolves to."""
    table = {culture: resolve(root, culture) for culture in PORTAL_CULTURES}
    print("culture | title served today | title after the patch (file read)")
    for culture, (value, source) in table.items():
        print(f"{culture:8} | Nach oben (en dur) | {value}   [{source}]")
    return table


def write(path: pathlib.Path, text: str) -> None:
    """UTF-8, no BOM, LF -- the convention of the repository's own copy of the skin. The patch
    itself preserves whatever convention the file it receives carries (see ``line_ending``)."""
    path.write_bytes(text.encode("utf-8"))


def build_fixture(root: pathlib.Path) -> None:
    (root / "controls").mkdir(parents=True, exist_ok=True)
    (root / RESX_DIR).mkdir(parents=True, exist_ok=True)
    ascx = (
        "<%@ Control language=\"C#\" %>\n"
        "  <a id=\"to-shine-to-top\" href=\"#\" title=\"Nach oben\" rel=\"nofollow\">\n"
        "    <svg></svg>\n"
        "  </a>\n"
        "  protected string LocalizeString(string key)\n"
        "  {\n"
        "    return key;\n"
        "  }\n"
    )
    for rel in SKIN_ASCX:
        write(root / rel, ascx)

    def resx(pairs):
        body = '<?xml version="1.0" encoding="utf-8"?>\n<root>\n'
        for name, value in pairs:
            body += f'  <data name="{name}" xml:space="preserve">\n    <value>{value}</value>\n  </data>\n'
        return body + "</root>"

    write(root / RESX_DIR / "2shine.resx",
          resx([("Imprint.Text", "Imprint"), ("ToTop.Text", "Back to top")]))
    write(root / RESX_DIR / "2shine.de-DE.resx", resx([("ToTop.Text", "Nach oben")]))
    for culture in PORTAL_CULTURES:
        write(resx_path(root, culture), resx([("Imprint.Text", "Imprint")]))


def self_test() -> int:
    failures = []

    def expect(condition, message):
        if not condition:
            failures.append(message)

    with tempfile.TemporaryDirectory(prefix="p2381-") as tmp:
        base = pathlib.Path(tmp)
        src = base / "skin"
        build_fixture(src)

        # 1. the control that fails without the correction
        expect(bool(check_tree(src)), "check: the unpatched fixture must fail")

        # 2. dry-run on copies: the source stays untouched
        before = {p: sha(p.read_bytes()) for p in touched_files(src)}
        out = base / "out"
        out.mkdir()
        copy_tree_files(src, out)
        report = patch_tree(out)
        expect(len(report) == 9, f"patch: 9 files expected, {len(report)}")
        after = {p: sha(p.read_bytes()) for p in touched_files(src)}
        expect(before == after, "patch: the source tree must not change in dry-run mode")
        expect(not check_tree(out), f"check: the patched copy must hold, got {check_tree(out)}")

        # 3. in-place patch, one line changed per ascx, one block per resx
        inplace = base / "inplace"
        shutil.copytree(src, inplace)
        patch_tree(inplace)
        for rel in SKIN_ASCX:
            a = (src / rel).read_text(encoding="utf-8").splitlines()
            b = (inplace / rel).read_text(encoding="utf-8").splitlines()
            diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
            expect(len(a) == len(b) and len(diff) == 1, f"{rel}: exactly one line must differ")
        for culture in LABELS:
            a = (resx_path(src, culture)).read_bytes()
            b = (resx_path(inplace, culture)).read_bytes()
            expect(b.count(b"ToTop.Text") == 1, f"{culture}: one ToTop.Text expected")
            expect(a[: -len(b"</root>")] + resx_block(culture) + b"</root>" == b,
                   f"{culture}: only the block may be inserted before </root>")
            expect(b.endswith(b"</root>"), f"{culture}: the file must keep its ending")

        # 4. simulation: each culture resolves to its label, en-US to the invariant English
        table = simulate(inplace)
        for culture, label in LABELS.items():
            expect(table[culture] == (label, f"2shine.{culture}.resx"), f"simulation {culture}: {table[culture]!r}")
        expect(table["en-US"] == ("Back to top", "2shine.resx (invariant)"), f"simulation en-US: {table['en-US']!r}")
        today = simulate(src)
        expect(all(value == "Back to top" for value, _ in today.values()),
               "simulation before the patch: every culture falls back to the invariant English")

        # 5. the patch refuses an already patched tree, and writes nothing
        digest = {p: sha(p.read_bytes()) for p in touched_files(inplace)}
        try:
            patch_tree(inplace)
            failures.append("patch: a patched tree must be refused")
        except Precondition:
            pass
        expect(digest == {p: sha(p.read_bytes()) for p in touched_files(inplace)}, "refusal: bytes must not change")

        # 6. line endings: the served tree is CRLF -- the patch keeps its convention and its BOM,
        # then `--check` holds and no bare LF is introduced
        expect(line_ending(b"a\nb\n", "x") == b"\n", "line_ending: an LF file stays LF")
        expect(line_ending(b"a\r\nb\r\n", "x") == b"\r\n", "line_ending: a CRLF file stays CRLF")
        try:
            line_ending(b"a\nb\r\n", "x")
            failures.append("line_ending: mixed endings must be refused")
        except Precondition:
            pass
        expect(b"\n" not in resx_block("fr-FR", b"\r\n").replace(b"\r\n", b""),
               "resx_block: a CRLF block must hold no bare LF")
        crlf_src = base / "crlf-src"
        shutil.copytree(src, crlf_src)
        for p in touched_files(crlf_src):
            p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        bommed = (crlf_src / SKIN_ASCX[0], resx_path(crlf_src, "zh-CN"))
        for p in bommed:
            p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes())
        crlf_out = base / "crlf-out"
        crlf_out.mkdir()
        copy_tree_files(crlf_src, crlf_out)
        patch_tree(crlf_out)
        expect(not check_tree(crlf_out), f"CRLF: the patched copy must hold, got {check_tree(crlf_out)}")
        for p in touched_files(crlf_out):
            rel = p.relative_to(crlf_out).as_posix()
            data = p.read_bytes()
            expect(data.count(b"\n") == data.count(b"\r\n"), f"CRLF {rel}: every LF must keep its CR")
            if p.relative_to(crlf_out) in (pathlib.Path(SKIN_ASCX[0]), pathlib.Path(RESX_DIR) / "2shine.zh-CN.resx"):
                expect(data[:3] == b"\xef\xbb\xbf", f"CRLF {rel}: the BOM must be preserved")
                expect(data.count(b"\xef\xbb\xbf") == 1, f"CRLF {rel}: exactly one BOM")

        # 7. mutants: mixed line endings, two anchors, missing method
        mixed = base / "mixed"
        shutil.copytree(crlf_src, mixed)
        path = resx_path(mixed, "fr-FR")
        path.write_bytes(path.read_bytes().replace(b"  </data>\r\n", b"  </data>\n", 1))
        digest = {q: sha(q.read_bytes()) for q in touched_files(mixed)}
        try:
            patch_tree(mixed)
            failures.append("mutant mixed line endings: must be refused")
        except Precondition:
            pass
        expect(digest == {q: sha(q.read_bytes()) for q in touched_files(mixed)}, "mixed refusal: bytes must not change")
        two = base / "two"
        shutil.copytree(src, two)
        p = two / SKIN_ASCX[0]
        p.write_bytes(p.read_bytes().replace(b"</svg>", b"</svg>\n") + OLD_ANCHOR)
        try:
            patch_tree(two)
            failures.append("mutant two anchors: must be refused")
        except Precondition:
            pass
        nomethod = base / "nomethod"
        shutil.copytree(src, nomethod)
        p = nomethod / SKIN_ASCX[0]
        p.write_bytes(p.read_bytes().replace(b"protected string LocalizeString(string key)", b"protected string Localize(string key)"))
        try:
            patch_tree(nomethod)
            failures.append("mutant without LocalizeString: must be refused")
        except Precondition:
            pass

    if failures:
        for f in failures:
            print("FAIL:", f)
        return 1
    print("self-test: OK")
    return 0


def main(argv=None) -> int:
    # the labels are Arabic, Chinese, Cyrillic, Persian: never let a console code page decide
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="P23-81 -- back-to-top anchor of the 2shineBS5 skin")
    ap.add_argument("--simulate", metavar="DIR")
    ap.add_argument("--patch", metavar="SRC")
    ap.add_argument("--out", metavar="DST")
    ap.add_argument("--in-place", action="store_true")
    ap.add_argument("--check", metavar="DIR")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.check:
        failures = check_tree(pathlib.Path(args.check))
        for f in failures:
            print("FAIL:", f)
        print(f"check: {len(failures)} failed post-condition(s) on {args.check}")
        return 1 if failures else 0

    if args.simulate:
        simulate(pathlib.Path(args.simulate))
        return 0

    if args.patch:
        src = pathlib.Path(args.patch)
        if args.in_place and args.out:
            print("refused: --in-place and --out are exclusive", file=sys.stderr)
            return 2
        try:
            if args.in_place:
                report = patch_tree(src)
            elif args.out:
                dst = pathlib.Path(args.out)
                dst.mkdir(parents=True, exist_ok=True)
                copy_tree_files(src, dst)
                report = patch_tree(dst)
                print(f"dry-run: patched the COPIES in {dst} -- the source {src} is untouched")
            else:
                print("refused: --patch needs --out (dry-run) or --in-place", file=sys.stderr)
                return 2
        except Precondition as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 2
        print(f"{'file':58} {'before':>8} {'after':>8}  sha before -> after")
        for path, before, after, sha_b, sha_a in report:
            print(f"{str(path):58} {before:8} {after:8}  {sha_b} -> {sha_a}")
        failures = check_tree(src if args.in_place else pathlib.Path(args.out))
        for f in failures:
            print("FAIL:", f)
        return 1 if failures else 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
