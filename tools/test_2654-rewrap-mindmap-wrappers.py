#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc de `tools/2654-rewrap-mindmap-wrappers.py` — std-lib, hors ligne.

    python -I tools/test_2654-rewrap-mindmap-wrappers.py

POURQUOI CE FICHIER EXISTE. Le grain P24-135 (#2654) corrige les deux gabarits des cartes
mentales et doit ré-envelopper les 34 pages depuis eux, sans FreeMind et sans ré-injecter
le CSV dans les SVG. L'outil fait ce geste ; ce banc l'épingle de deux côtés :

  - L'ARBRE COMMITTÉ est l'oracle de production : les 34 pages ont été écrites par
    `MindMapHtmlWrapper.FormatWrapper` (C#). Si l'outil les reproduit octet pour octet,
    son jumeau vaut le sien — et si un gabarit ou un SVG change sans ré-enveloppe, la
    vérification 1 rougit sur chaque PR (le piège « `OverwriteExistingHtmlMaps` » : le
    pipeline saute en silence chaque page existante).
  - UN ARBRE SYNTHÉTIQUE, dont les pages attendues sont écrites À LA MAIN ici (jamais
    par l'outil), éprouve chaque règle : c'est le producteur confronté à un vérificateur
    qui ne vient pas de lui.

CE QUI EST ÉPINGLÉ (10 vérifications, 6 mutants)

  1. Arbre committé : aucune dérive ; plancher anti-effondrement de 34 pages lues
     (8 langues × 2 cartes × 2 variantes + la variante `cards` du `fr`).
  2. Arbre sain : 4 pages, 4 identiques ; `--write` n'en réécrit aucune.
  3. Octets : BOM en tête, déclaration `<?xml … ?>` du SVG retirée, CRLF conservé.
  4. Sens de lecture : `dir="rtl"` en `ar`, `dir="ltr"` en `fr`.
  5. Mutant « gabarit modifié, ré-enveloppe oubliée » : 2 pages dérivent (les 2 qui
     l'incluent), les `_ext` non ; `--write` les réécrit depuis le nouveau gabarit (5a),
     sans toucher aux pages `_ext`, aux SVG ni aux gabarits (5b).
  6. Seconde dérivation : octets identiques (0 page réécrite).
  7. Mutant « SVG modifié, ré-enveloppe oubliée » : 1 seule page dérive, celle qui
     l'inclut.
  8. Mutant « page altérée » : la page altérée dérive, elle seule.
  9. Mutants « outil aveugle » : page `_ext` sœur, SVG ou gabarit absent → code 2, et
     RIEN n'est écrit, même avec `--write`.

Les vérifications 1a, 1b portent sur l'arbre committé ; les huit autres et les six
mutants, sur l'arbre synthétique.

CODE DE SORTIE : `0` tout tient, `1` au moins une vérification échoue ou un mutant survit.
"""

import contextlib
import hashlib
import importlib.util
import io
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "2654-rewrap-mindmap-wrappers.py"
TREE = HERE.parent / "Cards" / "Fallacies" / "Mindmaps"
BOM = b"\xef\xbb\xbf"
ANTI_COLLAPSE_FLOOR = 34

# ---- un arbre synthétique, dont les pages attendues sont écrites à la main --------------

CRLF = "\r\n"
INCLUDED = CRLF.join([
    '<html lang="[LANGUAGE]" dir="[DIRECTION]">',
    "<head><title>[TITLE]</title></head>",
    '<body><div id="mindmap">[SVGCONTENT]</div></body>',
    "</html>", ""])
EXTERNAL = CRLF.join([
    '<html lang="[LANGUAGE]" dir="[DIRECTION]">',
    "<head><title>[TITLE]</title></head>",
    '<body><object id="svgObject" data="[SVGPATH]" type="image/svg+xml"></object></body>',
    "</html>", ""])
SVG = CRLF.join([
    '<?xml version="1.0" encoding="utf-8"?>',
    '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.0//EN" "about:blank">',
    '<svg xmlns="http://www.w3.org/2000/svg"><text>Un élément</text></svg>', ""])
PAGES = (
    # (langue, base, SVG, titre)
    ("fr", "Fallacies_fr", "Fallacies_fr.content.svg", "Argument fallacieux \u2014 Argumentum"),
    ("ar", "Argumentation_Virtues_ar", "Argumentum_Virtues_MindMap_ar.content.svg",
     "\u0627\u0644\u0641\u0636\u064a\u0644\u0629 \u2014 Argumentum"),
)


def expected_page(lang, svg_name, title, external):
    """The page the pipeline would write, built here by hand — never through the tool."""
    template = EXTERNAL if external else INCLUDED
    token, value = ("[SVGPATH]", svg_name) if external else ("[SVGCONTENT]", SVG[SVG.index("<!DOCTYPE"):])
    html = (template.replace("[LANGUAGE]", lang)
            .replace("[DIRECTION]", "rtl" if lang in ("ar", "fa") else "ltr")
            .replace("[TITLE]", title)
            .replace(token, value))
    return BOM + html.encode("utf-8")


def build_tree(root):
    """A healthy synthetic tree; returns the pages' paths."""
    (root / "included.html").write_bytes(INCLUDED.encode("utf-8"))
    (root / "external.html").write_bytes(EXTERNAL.encode("utf-8"))
    pages = []
    for lang, base, svg_name, title in PAGES:
        folder = root / lang
        folder.mkdir()
        (folder / svg_name).write_bytes(BOM + SVG.encode("utf-8"))
        for external in (False, True):
            page = folder / (base + ("_ext" if external else "") + ".html")
            page.write_bytes(expected_page(lang, svg_name, title, external))
            pages.append(page)
    return pages


def load_tool():
    spec = importlib.util.spec_from_file_location("rewrap_2654", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(tool, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = tool.main(list(args))
    return rc, out.getvalue(), err.getvalue()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path, root):
    return path.relative_to(root).as_posix()


class Bench:
    def __init__(self):
        self.ok = self.total = 0
        self.killed = self.mutants = 0

    def check(self, name, holds, detail=""):
        self.total += 1
        if holds:
            self.ok += 1
            print(f"OK {name}")
        else:
            print(f"FAIL {name} : {detail}")
        return holds

    def mutant(self, name, seen, detail=""):
        self.mutants += 1
        if seen:
            self.killed += 1
            print(f"OK mutant {name} : vu")
        else:
            print(f"FAIL mutant {name} : SURVIT — {detail}")


def committed_tree(bench, tool):
    rc, out, err = run(tool, "--root", str(TREE))
    summary = [line for line in out.splitlines() if line.startswith("wrappers=")]
    read = drifted = None
    if summary:
        fields = dict(part.split("=") for part in summary[-1].split())
        read, drifted = int(fields["wrappers"]), int(fields["drifted"])
    bench.check("1a arbre committe : aucune derive (code 0, derivee = 0)",
                rc == 0 and drifted == 0 and not err,
                f"rc={rc} derivees={drifted} stderr={err.strip()[:200]}")
    bench.check(f"1b plancher anti-effondrement : au moins {ANTI_COLLAPSE_FLOOR} pages lues",
                read is not None and read >= ANTI_COLLAPSE_FLOOR, f"lues={read} sortie={out.strip()[-200:]}")
    return read


def synthetic_tree(bench, tool):
    with tempfile.TemporaryDirectory(prefix="rewrap-2654-") as tmp:
        root = pathlib.Path(tmp)
        pages = build_tree(root)
        included, external = pages[0], pages[1]
        fr, ar = PAGES[0], PAGES[1]
        source = [root / "included.html", root / "external.html",
                  root / fr[0] / fr[2], root / ar[0] / ar[2]]

        def restore():
            for lang in {page[0] for page in PAGES}:
                shutil.rmtree(root / lang, ignore_errors=True)
            for path in source:
                if path.exists():
                    path.unlink()
            pages[:] = build_tree(root)

        # 2. A healthy tree.
        rc, out, err = run(tool, "--root", tmp)
        bench.check("2a arbre sain : 4 pages, 4 identiques, code 0",
                    rc == 0 and out.strip() == "wrappers=4 identical=4 drifted=0" and not err,
                    f"rc={rc} sortie={out.strip()!r} stderr={err.strip()[:120]}")
        rc, out, _ = run(tool, "--root", tmp, "--write")
        bench.check("2b arbre sain : --write ne reecrit rien",
                    rc == 0 and out.strip().endswith("rewritten=0"), f"rc={rc} sortie={out.strip()!r}")

        # 3. The bytes of an inlining page, read on the hand-built expectation.
        raw = included.read_bytes()
        text = raw[len(BOM):].decode("utf-8")
        bench.check("3a octets : BOM en tete, declaration XML retiree, DOCTYPE garde",
                    raw.startswith(BOM) and text.startswith('<html lang="fr" dir="ltr">')
                    and "<?xml" not in text and "<!DOCTYPE svg" in text,
                    f"tete={raw[:40]!r}")
        bench.check("3b octets : CRLF conserve (aucune ligne LF seule)",
                    text.count("\r\n") == text.count("\n"), f"crlf={text.count(chr(13) + chr(10))} lf={text.count(chr(10))}")

        # 4. Writing direction.
        ar_text = (root / ar[0] / (ar[1] + ".html")).read_bytes().decode("utf-8-sig")
        bench.check("4 sens de lecture : ar en rtl, fr en ltr",
                    '<html lang="ar" dir="rtl">' in ar_text and '<html lang="fr" dir="ltr">' in text,
                    f"ar tete={ar_text[:40]!r}")

        # 5. Mutant: the template changed, the pages were not re-wrapped.
        (root / "included.html").write_bytes(INCLUDED.replace("<head>", "<head>\r\n<style>x</style>").encode("utf-8"))
        before = {p: digest(p) for p in pages + source[2:]}
        rc, out, _ = run(tool, "--root", tmp)
        lines = [line for line in out.splitlines() if line.startswith("DRIFT")]
        bench.mutant("gabarit modifie sans re-enveloppe",
                     rc == 1 and "wrappers=4 identical=2 drifted=2" in out
                     and sorted(lines) == sorted([
                         f"DRIFT    {rel(included, root)}",
                         f"DRIFT    {rel(root / ar[0] / (ar[1] + '.html'), root)}"]),
                     f"rc={rc} sortie={out.strip()!r}")
        rc, out, _ = run(tool, "--root", tmp, "--write")
        new_expectation = BOM + INCLUDED.replace("<head>", "<head>\r\n<style>x</style>").replace(
            "[LANGUAGE]", "fr").replace("[DIRECTION]", "ltr").replace(
            "[TITLE]", fr[3]).replace("[SVGCONTENT]", SVG[SVG.index("<!DOCTYPE"):]).encode("utf-8")
        bench.check("5a --write reecrit les 2 pages depuis le nouveau gabarit",
                    rc == 0 and out.strip().endswith("rewritten=2") and included.read_bytes() == new_expectation,
                    f"rc={rc} sortie={out.strip()!r}")
        untouched = [external, pages[3]] + source[2:]
        bench.check("5b --write ne touche ni les pages _ext, ni les SVG, ni les gabarits",
                    all(digest(p) == before[p] for p in untouched),
                    ", ".join(rel(p, root) for p in untouched if digest(p) != before[p]))

        # 6. A second derivation leaves the tree byte-identical.
        hashes = [digest(p) for p in pages]
        rc, out, _ = run(tool, "--root", tmp, "--write")
        bench.check("6 seconde derivation : octets identiques, 0 page reecrite",
                    rc == 0 and out.strip().endswith("rewritten=0") and [digest(p) for p in pages] == hashes,
                    f"rc={rc} sortie={out.strip()!r}")

        # 7. Mutant: the SVG changed, the page that inlines it was not re-wrapped.
        restore()
        svg = root / fr[0] / fr[2]
        svg.write_bytes(BOM + SVG.replace("Un élément", "Un autre").encode("utf-8"))
        rc, out, _ = run(tool, "--root", tmp)
        bench.mutant("SVG modifie sans re-enveloppe",
                     rc == 1 and "wrappers=4 identical=3 drifted=1" in out
                     and [l for l in out.splitlines() if l.startswith("DRIFT")] == [f"DRIFT    {rel(included, root)}"],
                     f"rc={rc} sortie={out.strip()!r}")

        # 8. Mutant: a page was altered on a byte the template decides.
        restore()
        included.write_bytes(included.read_bytes().replace(b'id="mindmap"', b'id="mindmaps"'))
        rc, out, _ = run(tool, "--root", tmp)
        bench.mutant("page alteree",
                     rc == 1 and "wrappers=4 identical=3 drifted=1" in out
                     and [l for l in out.splitlines() if l.startswith("DRIFT")] == [f"DRIFT    {rel(included, root)}"],
                     f"rc={rc} sortie={out.strip()!r}")

        # 9. Mutants: the tool is blind — it must say so and write nothing, even with --write.
        def blind(name, break_):
            restore()
            break_()
            guards = {p: digest(p) for p in pages if p.exists()}
            rc, out, err = run(tool, "--root", tmp, "--write")
            bench.mutant(name,
                         rc == 2 and err.startswith("BLIND:") and not out.strip()
                         and all(digest(p) == g for p, g in guards.items()),
                         f"rc={rc} sortie={out.strip()!r} stderr={err.strip()[:120]}")

        blind("page _ext soeur absente", external.unlink)
        blind("SVG absent", svg.unlink)
        blind("gabarit absent", lambda: (root / "external.html").unlink())


def main():
    if not TOOL.exists() or not TREE.exists():
        print(f"FAIL instrument absent : {TOOL} / {TREE}")
        return 1
    bench = Bench()
    tool = load_tool()
    read = committed_tree(bench, tool)
    synthetic_tree(bench, tool)
    print(f"arbre committé : {read} pages lues sous {TREE}")
    print(f"BANC: {bench.ok}/{bench.total} verifications OK | mutants tues {bench.killed}/{bench.mutants}")
    return 0 if bench.ok == bench.total and bench.killed == bench.mutants else 1


if __name__ == "__main__":
    sys.exit(main())
