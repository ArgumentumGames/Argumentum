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

CE QUI EST ÉPINGLÉ (16 vérifications, 10 mutants)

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
  9. Mutants « outil aveugle » : page `_ext` sœur, SVG ou gabarit absent, ou balise de
     partage absente d'une page dont le gabarit porte le jeton → code 2, et RIEN n'est
     écrit, même avec `--write`. Le dernier se joue sur un gabarit à UN seul jeton de
     partage (12).
 10. Second arbre synthétique, « partage » (#2652) : les gabarits portent `[LOCALE]` et
     `[DESCRIPTION]` ; l'outil lit les deux valeurs SUR chaque page et la reproduit à
     l'identique (4 pages, 4 identiques) ; `--write` n'en réécrit aucune.
 11. Mutant « gabarit de partage modifié, ré-enveloppe oubliée » : 2 pages dérivent (les
     2 qui l'incluent), les `_ext` non ; `--write` les réécrit en portant la locale et la
     description lues sur la page — octets attendus écrits à la main (11a) — sans toucher
     aux pages `_ext`, aux SVG ni au gabarit `external` (11b).
 12. Troisième arbre synthétique, « un seul jeton » : le gabarit `included.html` porte
     `[DESCRIPTION]` et PAS `[LOCALE]` — sa ligne de locale est un littéral. Arbre sain :
     4 pages, 4 identiques (l'outil demande la description, rien de plus). Puis l'aveugle
     qui départage deux gardes échangées dans le jumeau : la page a perdu sa balise de
     description mais garde sa balise de locale → code 2, et RIEN n'est écrit. Ce cas
     manquait à la première poussée de #2652 : tous les gabarits du banc portaient les
     deux jetons, où l'échange ne change rien de visible (mutant M12 de la contre-revue,
     rejoué par `tools/2652-p24-153-mutants-jumeau.py`).
 13. Plancher du banc : les 16 vérifications et les 10 mutants annoncés ont tous été joués.

Les vérifications 1a, 1b portent sur l'arbre committé ; les quatorze autres et les dix
mutants, sur trois arbres synthétiques (gabarits sans balise de partage : 2 à 8 et les
trois premiers aveugles ; gabarits qui en portent deux : 10 à 11 et les deux suivants ;
gabarit à un seul jeton : 12 et le dernier).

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
# Le second arbre, « partage » (#2652) : mêmes pages, gabarits qui portent les deux jetons
# de partage après la ligne de titre. La description `fr` porte le littéral `[TITLE]` :
# posé APRÈS le titre, il doit survivre tel quel (ordre des remplacements).
TITLE_LINE = "<head><title>[TITLE]</title>"
SHARE_METAS = CRLF.join([
    '<meta property="og:locale" content="[LOCALE]">',
    '<meta property="og:description" content="[DESCRIPTION]">',
]) + CRLF
INCLUDED_SHARE = INCLUDED.replace(TITLE_LINE + "</head>", TITLE_LINE + CRLF + SHARE_METAS + "</head>")
EXTERNAL_SHARE = EXTERNAL.replace(TITLE_LINE + "</head>", TITLE_LINE + CRLF + SHARE_METAS + "</head>")
SHARE_PAGES = (
    # (langue, base, SVG, titre, locale, description) — locale et description différentes
    # de celles de production : l'outil les lit sur la page, il ne les déduit d'aucune table.
    ("fr", "Fallacies_fr", "Fallacies_fr.content.svg", "Argument fallacieux \u2014 Argumentum",
     "fr_CA", "Repérer un sophisme [TITLE] : à, œ."),
    ("ar", "Argumentation_Virtues_ar", "Argumentum_Virtues_MindMap_ar.content.svg",
     "\u0627\u0644\u0641\u0636\u064a\u0644\u0629 \u2014 Argumentum", "ar_AE", "وصف المشاركة"),
)
# Le troisième arbre, « un seul jeton » : le gabarit `included.html` porte `[DESCRIPTION]`
# et PAS `[LOCALE]` — sa ligne de locale est un littéral, pas un jeton. C'est l'arbre qui
# départage deux gardes échangées dans le jumeau : sur un gabarit aux deux jetons, l'échange
# ne change rien de visible (contre-revue web2 de #2652).
ONE_TOKEN_METAS = ('<meta property="og:locale" content="xx_XX">\r\n'
                   '<meta property="og:description" content="[DESCRIPTION]">\r\n')
INCLUDED_ONE_TOKEN = INCLUDED.replace(TITLE_LINE + "</head>", TITLE_LINE + CRLF + ONE_TOKEN_METAS + "</head>")
EXPECTED_CHECKS, EXPECTED_MUTANTS = 16, 10


def expected_page(lang, svg_name, title, external, template=None, locale="", description=""):
    """The page the pipeline would write, built here by hand — never through the tool."""
    template = template or (EXTERNAL if external else INCLUDED)
    token, value = ("[SVGPATH]", svg_name) if external else ("[SVGCONTENT]", SVG[SVG.index("<!DOCTYPE"):])
    # Same order as the C# formatter: language, direction, locale, title, description, SVG.
    html = (template.replace("[LANGUAGE]", lang)
            .replace("[DIRECTION]", "rtl" if lang in ("ar", "fa") else "ltr")
            .replace("[LOCALE]", locale)
            .replace("[TITLE]", title)
            .replace("[DESCRIPTION]", description)
            .replace(token, value))
    return BOM + html.encode("utf-8")


def build_tree(root, templates=(INCLUDED, EXTERNAL), specs=PAGES):
    """A healthy synthetic tree built from `templates` for `specs`; returns the pages' paths."""
    (root / "included.html").write_bytes(templates[0].encode("utf-8"))
    (root / "external.html").write_bytes(templates[1].encode("utf-8"))
    pages = []
    for spec in specs:
        lang, base, svg_name, title = spec[:4]
        locale, description = spec[4:6] if len(spec) > 4 else ("", "")
        folder = root / lang
        folder.mkdir()
        (folder / svg_name).write_bytes(BOM + SVG.encode("utf-8"))
        for external in (False, True):
            page = folder / (base + ("_ext" if external else "") + ".html")
            page.write_bytes(expected_page(lang, svg_name, title, external,
                                           templates[int(external)], locale, description))
            pages.append(page)
    return pages


def meta_line(kind, value):
    """The bytes of the one share meta line `kind` of a hand-built page, CRLF included."""
    return (f'<meta property="{kind}" content="{value}">\r\n').encode("utf-8")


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
        blind(bench, tool, root, pages, restore, "page _ext soeur absente", external.unlink)
        blind(bench, tool, root, pages, restore, "SVG absent", svg.unlink)
        blind(bench, tool, root, pages, restore, "gabarit absent",
              lambda: (root / "external.html").unlink())


def blind(bench, tool, root, pages, restore, name, break_):
    """Mutant « outil aveugle » : code 2, un message BLIND, et RIEN d'écrit, même avec --write."""
    restore()
    break_()
    guards = {p: digest(p) for p in pages if p.exists()}
    rc, out, err = run(tool, "--root", str(root), "--write")
    bench.mutant(name,
                 rc == 2 and err.startswith("BLIND:") and not out.strip()
                 and all(digest(p) == g for p, g in guards.items()),
                 f"rc={rc} sortie={out.strip()!r} stderr={err.strip()[:120]}")


def share_tree(bench, tool):
    """10–11 and the two share blind mutants, on templates that carry the #2652 tokens."""
    ar = SHARE_PAGES[1]
    fr = SHARE_PAGES[0]
    with tempfile.TemporaryDirectory(prefix="rewrap-2654-share-") as tmp:
        root = pathlib.Path(tmp)
        pages = build_tree(root, (INCLUDED_SHARE, EXTERNAL_SHARE), SHARE_PAGES)
        included, external = pages[0], pages[1]
        templates = (INCLUDED_SHARE, EXTERNAL_SHARE)

        def restore():
            for spec in SHARE_PAGES:
                shutil.rmtree(root / spec[0], ignore_errors=True)
            pages[:] = build_tree(root, templates, SHARE_PAGES)  # gabarits réécrits aussi

        # 10. A healthy share tree: the tool reads locale and description on each page.
        rc, out, err = run(tool, "--root", tmp)
        bench.check("10a arbre de partage sain : 4 pages, 4 identiques, code 0",
                    rc == 0 and out.strip() == "wrappers=4 identical=4 drifted=0" and not err,
                    f"rc={rc} sortie={out.strip()!r} stderr={err.strip()[:120]}")
        rc, out, _ = run(tool, "--root", tmp, "--write")
        bench.check("10b arbre de partage sain : --write ne reecrit rien",
                    rc == 0 and out.strip().endswith("rewritten=0"), f"rc={rc} sortie={out.strip()!r}")

        # 11. Mutant: the share template changed, the pages were not re-wrapped.
        changed = INCLUDED_SHARE.replace("<head>", "<head>\r\n<style>x</style>")
        (root / "included.html").write_bytes(changed.encode("utf-8"))
        source = [root / "included.html", root / "external.html"] + [
            root / spec[0] / spec[2] for spec in SHARE_PAGES]
        before = {p: digest(p) for p in pages + source}
        rc, out, _ = run(tool, "--root", tmp)
        lines = [line for line in out.splitlines() if line.startswith("DRIFT")]
        bench.mutant("gabarit de partage modifie sans re-enveloppe",
                     rc == 1 and "wrappers=4 identical=2 drifted=2" in out
                     and sorted(lines) == sorted([
                         f"DRIFT    {rel(included, root)}",
                         f"DRIFT    {rel(pages[2], root)}"]),
                     f"rc={rc} sortie={out.strip()!r}")
        rc, out, _ = run(tool, "--root", tmp, "--write")
        bench.check("11a --write reecrit les 2 pages en portant locale et description lues sur la page",
                    rc == 0 and out.strip().endswith("rewritten=2")
                    and included.read_bytes() == expected_page(
                        fr[0], fr[2], fr[3], False, changed, fr[4], fr[5]),
                    f"rc={rc} sortie={out.strip()!r}")
        untouched = [external, pages[3]] + source
        bench.check("11b --write ne touche ni les pages _ext, ni les SVG, ni les gabarits",
                    all(digest(p) == before[p] for p in untouched),
                    ", ".join(rel(p, root) for p in untouched if digest(p) != before[p]))

        # 9 (suite). The tool is blind to a share fact its template asks for: one inlining
        # page without its description, one `_ext` page without its locale. The page is read
        # at the time of the break (after the restore), never from an earlier snapshot.
        blind(bench, tool, root, pages, restore,
              "balise de description absente (gabarit portant [DESCRIPTION])",
              lambda: pages[2].write_bytes(
                  pages[2].read_bytes().replace(meta_line("og:description", ar[5]), b"", 1)))
        blind(bench, tool, root, pages, restore, "balise de locale absente (gabarit portant [LOCALE])",
              lambda: external.write_bytes(
                  external.read_bytes().replace(meta_line("og:locale", fr[4]), b"", 1)))


def one_token_tree(bench, tool):
    """12 and the blind mutant that tells two swapped guards apart: ONE share token only."""
    fr = SHARE_PAGES[0]
    templates = (INCLUDED_ONE_TOKEN, EXTERNAL)
    with tempfile.TemporaryDirectory(prefix="rewrap-2654-one-token-") as tmp:
        root = pathlib.Path(tmp)
        pages = build_tree(root, templates, SHARE_PAGES)
        included = pages[0]

        def restore():
            for spec in SHARE_PAGES:
                shutil.rmtree(root / spec[0], ignore_errors=True)
            pages[:] = build_tree(root, templates, SHARE_PAGES)  # gabarits réécrits aussi

        # 12. A healthy one-token tree: the tool asks for the description, and nothing more.
        # Two swapped guards read the locale line instead, write an empty description and
        # report a drift that is not one.
        rc, out, err = run(tool, "--root", tmp)
        bench.check("12a arbre a un seul jeton sain : 4 pages, 4 identiques, code 0",
                    rc == 0 and out.strip() == "wrappers=4 identical=4 drifted=0" and not err,
                    f"rc={rc} sortie={out.strip()!r} stderr={err.strip()[:120]}")

        # 9 (fin). The page lost its description and KEEPS its locale line. The template
        # asks for the description: the tool is blind — code 2, and nothing written. With
        # the two guards swapped, the locale line answers the description's guard: the
        # page is rewritten with an empty description (code 0, rewritten=1).
        blind(bench, tool, root, pages, restore,
              "balise de description absente (gabarit portant [DESCRIPTION] seul, "
              "page gardant sa balise de locale)",
              lambda: included.write_bytes(
                  included.read_bytes().replace(meta_line("og:description", fr[5]), b"", 1)))


def main():
    if not TOOL.exists() or not TREE.exists():
        print(f"FAIL instrument absent : {TOOL} / {TREE}")
        return 1
    bench = Bench()
    tool = load_tool()
    read = committed_tree(bench, tool)
    for part in (synthetic_tree, share_tree, one_token_tree):
        try:
            part(bench, tool)
        except Exception as exc:  # un plantage est un échec nommé, pas une trace qui arrête le banc
            bench.check(f"{part.__name__} : le banc s'est terminé sans incident", False,
                        f"{type(exc).__name__}: {exc}")
    print(f"arbre committé : {read} pages lues sous {TREE}")
    # 13. Floor: every announced verification and mutant was played — a silently skipped
    # one would otherwise leave a green bench. The floor counts itself: `bench.total` is
    # read before `check` records it.
    bench.check(f"plancher du banc : {EXPECTED_CHECKS} verifications et {EXPECTED_MUTANTS} mutants joues",
                bench.total + 1 == EXPECTED_CHECKS and bench.mutants == EXPECTED_MUTANTS,
                f"joues : {bench.total + 1} verifications, {bench.mutants} mutants")
    print(f"BANC: {bench.ok}/{bench.total} verifications OK | mutants tues {bench.killed}/{bench.mutants}")
    return 0 if bench.ok == bench.total and bench.killed == bench.mutants else 1


if __name__ == "__main__":
    sys.exit(main())
