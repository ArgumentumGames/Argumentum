#!/usr/bin/env python3
"""pin-arabic-fonts.py -- keep the Arabic-script web fonts of the CardPen templates
pinned inside the template itself (base64 data URIs), instead of letting every
card capture download them from fonts.googleapis.com at harvest time.

Why (P23-95, Vertues `ar`)
---------------------------
The capture pipeline (dom-to-image-more) resolves the web fonts of the page it
renders by re-fetching the stylesheet and every font file over the network, then
embedding the bytes as data URIs.  The Arabic typography of a card therefore
depends on a third party's answer at harvest time.

On 10/12/2026 that dependency bit: in the P23-71 bundle, 123 of the 131 Virtues
`ar` faces differ from the published `v2.1.0-review` in the title band (ai-01's
band instrument, #134 c.7648331263), with a template and a capture library that
had not changed since the published render.  Which bytes the capture embedded
that day is not recorded (the harvest keeps raster images only): the precise
mechanism is NOT established.

What is established (12/12): with the two families pinned, a Debug render
reproduces the published `ar` faces -- 131/131 identical in the title and
illustration bands, 130/131 at the bottom, the one difference being a CSV
correction (PK 208, #2099) -- and the same template WITHOUT the pinned block,
given foreign bytes in the 'Vazirmatn' slot, reproduces the defective geometry.

Pinning removes the dependency: the faces travel with the template, so the
capture never asks a third party for the bytes that decide the Arabic
typography.

Usage
-----
    python tools/pin-arabic-fonts.py --check    # verify the template matches the binaries (exit 1 on drift)
    python tools/pin-arabic-fonts.py --write    # rewrite the template from the binaries

Both modes verify the licences the manifest announces BEFORE touching anything: the
file must exist under that EXACT name (a name that only resolves on a case-insensitive
file system is a latent defect -- green on a Windows workstation, broken on the Linux
CI), and it must carry the announced content.

Files
-----
    Generation/CardPen/fonts/manifest.json         provenance (Google CSS, sha256, licences)
    Generation/CardPen/fonts/**/*.woff2            the pinned font files
    Cards/Fallacies/Argumentum_Virtues_Face_fr.json the template carrying the data URIs
"""
import argparse
import base64
import hashlib
import io
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(REPO, "Generation", "CardPen", "fonts")
MANIFEST = os.path.join(FONT_DIR, "manifest.json")
TEMPLATES = [
    os.path.join(REPO, "Cards", "Fallacies", "Argumentum_Virtues_Face_fr.json"),
]
BEGIN = "/* P23-95 pinned Arabic faces: begin */"
END = "/* P23-95 pinned Arabic faces: end */"


def verify_licences(manifest):
    """The licences the manifest announces must exist under that EXACT name, and carry
    the announced content.

    `os.path.isfile` is not enough: on a case-insensitive file system it resolves a name
    whose case differs from the committed one, so the defect stays invisible on a Windows
    workstation and breaks on the Linux CI.  The directory listing gives the real names, so
    the comparison is on the case too.

    The content is compared on the LF-normalised bytes: the committed blobs are LF, and a
    Windows checkout may hold CRLF -- the sha256 of a working-tree file is a property of
    the machine that checked it out (AGENTS.md, "Measuring")."""
    entries = set(os.listdir(FONT_DIR))
    for key, licence in sorted(manifest.get("licences", {}).items()):
        name = licence["file"]
        if name not in entries:
            raise SystemExit(
                f"REFUSED: licence {key} '{name}' does not exist under that exact name in "
                f"{os.path.relpath(FONT_DIR, REPO)}")
        with io.open(os.path.join(FONT_DIR, name), "rb") as f:
            data = f.read()
        digest = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
        if digest != licence["sha256"]:
            raise SystemExit(
                f"REFUSED: licence {key} '{name}' sha256 {digest} != manifest {licence['sha256']}")


def build_block(manifest):
    """One @font-face per (family, subset); the weight range 400 700 covers both
    weights Google serves from the very same variable file."""
    by_key = {}
    for rule in manifest["rules"]:
        key = (rule["family"], rule["subset"])
        by_key.setdefault(key, rule)
    lines = [BEGIN]
    lines.append("   /* Faces epinglees (P23-95) : Vazirmatn + Noto Naskh Arabic, octets du")
    lines.append("      depot (Generation/CardPen/fonts), servis en data-URI.  La capture ne")
    lines.append("      telecharge donc plus aucune police arabe : plus de dependance a la")
    lines.append("      reponse de fonts.googleapis.com.  Le 10/12, la recolte des faces")
    lines.append("      Vertus ar (gabarit et bibliotheque de capture inchanges depuis le")
    lines.append("      rendu publie) avait deplace le bandeau de titre de 123 faces sur 131 ;")
    lines.append("      le mecanisme precis de cette recolte n'est pas etabli.")
    lines.append("      Regenerer : python tools/pin-arabic-fonts.py --write")
    lines.append("      Verifier  : python tools/pin-arabic-fonts.py --check */")
    for (family, subset), rule in by_key.items():
        path = os.path.join(FONT_DIR, rule["file"])
        with io.open(path, "rb") as f:
            data = f.read()
        digest = hashlib.sha256(data).hexdigest()
        if digest != rule["sha256"]:
            raise SystemExit(f"REFUSED: {rule['file']} sha256 {digest} != manifest {rule['sha256']}")
        b64 = base64.b64encode(data).decode("ascii")
        lines.append("   @font-face {")
        lines.append(f"     font-family: '{family}';")
        lines.append("     font-style: normal;")
        lines.append("     font-weight: 400 700;")
        lines.append("     font-display: swap;")
        lines.append(f"     src: url(data:font/woff2;base64,{b64}) format('woff2');")
        if rule["unicode_range"]:
            lines.append(f"     unicode-range: {rule['unicode_range']};")
        lines.append("   }")
    lines.append(END)
    return "\n".join(lines)


PINNED_FAMILIES = ["Vazirmatn", "Noto Naskh Arabic"]


def strip_pinned_families(ext_css):
    """Remove the pinned families from the google stylesheet URL: a remote sheet that
    still declares them would compete with the pinned faces (and would keep the
    capture downloading bytes it must not depend on)."""
    if not ext_css or "fonts.googleapis.com" not in ext_css:
        return ext_css
    head, _, query = ext_css.partition("?")
    kept = []
    for param in query.split("&"):
        if not param:
            continue
        name = param.split(":", 1)[0].replace("+", " ").lower()
        if name.startswith("family="):
            family = name[len("family="):]
            if family in [f.lower() for f in PINNED_FAMILIES]:
                continue
        kept.append(param)
    if not kept:
        return ""
    return head + "?" + "&".join(kept)


def template_css(path):
    """The decoded `css` key of a template (the CSS lives inside a JSON string)."""
    raw = read_raw(path)
    obj = json.loads(raw.decode("utf-8-sig"))
    return raw, obj, obj.get("css", "")


def read_raw(path):
    """Raw bytes of a text file: the BOM and the line endings are preserved as they are."""
    with io.open(path, "rb") as f:
        return f.read()


def decode(raw):
    return raw.decode("utf-8-sig")


def current_block(css):
    if BEGIN not in css or END not in css:
        return None
    start = css.index(BEGIN)
    end = css.index(END) + len(END)
    return css[start:end]


def replace_json_string(raw, key, new_value):
    """Replace the value of a JSON string key, keeping the rest of the file byte identical."""
    marker = '"%s": "' % key
    idx = raw.find(marker)
    if idx < 0:
        raise SystemExit(f"REFUSED: no {key} key found")
    start = idx + len(marker)
    i = start
    while True:
        i = raw.index('"', i)
        if raw[i - 1] != "\\":
            break
        i += 1
    old_raw = raw[start:i]
    new_raw = json.dumps(new_value, ensure_ascii=False)[1:-1]
    return raw[:start] + new_raw + raw[i:], old_raw, len(new_raw)


def write_template(path, block):
    """Surgical replacement: the template is JSON, its `css` and `extCSS` values are
    strings; the rest of the file must stay byte identical (BOM and line endings included)."""
    raw_bytes = read_raw(path)
    bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    raw = raw_bytes.decode("utf-8-sig")

    obj = json.loads(raw)
    css = obj.get("css", "")
    existing = current_block(css)
    if existing is None:
        # first insertion: the pinned faces are declared last, so they win over the
        # google sheet linked in the same document (CSS Fonts: last matching face wins)
        sep = "" if css.endswith("\n") else "\n"
        new_css = css + sep + block + "\n"
    elif existing == block:
        new_css = css
    else:
        new_css = css[:css.index(BEGIN)] + block + css[css.index(END) + len(END):]

    new_ext = strip_pinned_families(obj.get("extCSS", ""))
    if new_css == css and new_ext == obj.get("extCSS", ""):
        return None

    out, _, _ = replace_json_string(raw, "css", new_css)
    out, _, _ = replace_json_string(out, "extCSS", new_ext)
    payload = out.encode("utf-8")
    if bom:
        payload = b"\xef\xbb\xbf" + payload
    with io.open(path, "wb") as f:
        f.write(payload)
    return len(css), len(new_css), obj.get("extCSS", ""), new_ext


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify the templates match the binaries")
    ap.add_argument("--write", action="store_true", help="rewrite the templates from the binaries")
    args = ap.parse_args()
    if args.check == args.write:
        ap.error("choose exactly one of --check / --write")

    manifest = json.load(io.open(MANIFEST, encoding="utf-8"))
    verify_licences(manifest)
    block = build_block(manifest)
    status = 0
    for path in TEMPLATES:
        raw, obj, css = template_css(path)
        found = current_block(css)
        ext = obj.get("extCSS", "")
        ext_expected = strip_pinned_families(ext)
        if args.write:
            written = write_template(path, block)
            if written is None:
                print(f"up to date: {os.path.relpath(path, REPO)}")
            else:
                print(f"rewritten: {os.path.relpath(path, REPO)} "
                      f"(css key {written[0]} -> {written[1]} chars; extCSS '{written[2]}' -> '{written[3]}')")
        else:
            if found is None:
                print(f"DRIFT: {os.path.relpath(path, REPO)} carries no pinned block")
                status = 1
            elif found != block:
                print(f"DRIFT: {os.path.relpath(path, REPO)} pinned block differs from the binaries")
                status = 1
            elif ext != ext_expected:
                print(f"DRIFT: {os.path.relpath(path, REPO)} still asks the remote sheet for a pinned family")
                status = 1
            else:
                print(f"ok: {os.path.relpath(path, REPO)} pinned block matches the binaries")
    return status


if __name__ == "__main__":
    sys.exit(main())
