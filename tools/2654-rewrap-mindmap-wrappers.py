#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ré-enveloppe les pages HTML des cartes mentales depuis les gabarits — sans FreeMind.

    python tools/2654-rewrap-mindmap-wrappers.py            # contrôle : rien n'est écrit
    python tools/2654-rewrap-mindmap-wrappers.py --write    # réécrit les pages qui dérivent
    python tools/2654-rewrap-mindmap-wrappers.py --root <dossier Mindmaps>

POURQUOI CET OUTIL. Les 34 pages `Cards/Fallacies/Mindmaps/<lang>/*.html` sont le gabarit
(`included.html` ou `external.html`) dans lequel le pipeline a posé la langue, le sens de
lecture, le titre et le SVG : c'est `MindMapHtmlWrapper.FormatWrapper` (C#) qui les écrit,
et aucune page ne se raconte quand le gabarit a changé (#2654, mesure du 21/12) :

  - le passage Mindmapper complet les SAUTE en silence tant que `OverwriteExistingHtmlMaps`
    n'est pas forcé, et il lui faut FreeMind pour redériver les SVG ;
  - `--regen-virtue-mindmap-html` réécrit les 16 pages Virtues à l'identique, mais ne
    connaît que les Virtues ;
  - `--regen-fallacy-mindmap-nodes` réécrit les 18 pages Fallacies, mais en ré-injectant
    avant cela les attributs des nœuds depuis le CSV : sur l'arbre du 21/12 il touchait
    9 `.content.svg` (21 lignes en `fr`, des URLs de `link`).

Un correctif de gabarit n'a donc aucune voie « gabarit → pages » qui laisse les SVG et le
CSV tranquilles. C'est celle-ci : pour chaque page, le gabarit courant + le `.content.svg`
déjà committé + le titre et la langue que la page porte déjà.

CE QU'IL FAIT. Rien d'autre que sept remplacements et un retrait de déclaration XML — le
jumeau exact de `FormatWrapper`, dans le même ordre :

  - le SVG est lu comme texte (l'éventuel BOM est retiré, comme `File.ReadAllText`) ;
  - sa déclaration `<?xml … ?>` est retirée, et ce qui suit est raboté à gauche ;
  - `[LANGUAGE]`, `[DIRECTION]` (`rtl` pour `ar` et `fa`), `[LOCALE]`, `[TITLE]`,
    `[DESCRIPTION]`, `[SVGPATH]`, `[SVGCONTENT]` sont remplacés, dans cet ordre, sur la
    chaîne entière ;
  - le résultat est écrit en UTF-8 AVEC BOM (l'encodage de `Encoding.UTF8`).

Cinq faits sont lus sur l'arbre ou la page existante, jamais recopiés dans cet outil (ce
sont des données déclarées côté C#, #457 T4b et #2652 : les recopier serait une seconde
source) :

  - la langue : le nom du dossier `<lang>/` ;
  - le titre : l'élément `<title>` de la page ;
  - le SVG : l'attribut `data` de l'`<object>` de la page `<nom>_ext.html` ;
  - la description de partage (#2652, `og:description`) : la balise `<meta
    property="og:description">` de la page — lue seulement si le gabarit porte
    `[DESCRIPTION]` ;
  - la locale de partage (#2652, `og:locale`) : la balise `<meta property="og:locale">`
    de la page — lue seulement si le gabarit porte `[LOCALE]`.

La première pose de ces deux balises ne vient donc pas de cet outil (la page ne les porte
pas encore) : elle vient du rédacteur C# ou d'un geste daté, et l'outil vérifie ensuite
qu'elles sont reportées à l'identique.

INVARIANT DU ZÉRO. Sur un arbre sain, `--check` rend 0 : chaque page committée est ÉGALE,
octet pour octet, à ce que le gabarit committé et le SVG committé produisent. Un gabarit
modifié sans ré-enveloppe rend 1 (chaque page qui le porte dérive) ; un SVG modifié sans
ré-enveloppe rend 1 sur la page qui l'inclut. Le contrôle voit donc le un qu'il annonce.

CE QU'IL NE VOIT PAS, par construction : un titre, une langue, un `data`, une description
ou une locale changés DANS une page (il les reporte, il ne les juge pas — ils sont déclarés
côté C#, et c'est le passage qui les écrit qui les corrige), et un SVG modifié que seule la
page `_ext` référencerait sans page qui l'inclue. Les garde-fous C# des pages committées
(`MindmapWrapper*`) restent les juges de ces faits-là.

CODES DE SORTIE : `0` rien à faire (en contrôle : aucune dérive ; en `--write` : chaque
page qui dérive a été réécrite), `1` au moins une page dérive (contrôle), `2` outil aveugle
— gabarit, page `_ext` sœur, SVG, `<title>` manquant, ou balise de partage manquant sur une
page dont le gabarit porte le jeton : rien n'est écrit dans ce cas.

Preuve de la jumeau (21/12, master `88e93963`) : sur l'arbre committé, gabarits inchangés,
`--check` rend `wrappers=34 identical=34 drifted=0` — l'outil reproduit la production
octet pour octet sur chacune des 34 pages.
"""

import argparse
import pathlib
import re
import sys

RIGHT_TO_LEFT = {"ar", "fa"}
TOKENS = ("[LANGUAGE]", "[DIRECTION]", "[LOCALE]", "[TITLE]", "[DESCRIPTION]",
          "[SVGPATH]", "[SVGCONTENT]")
OBJECT_DATA = re.compile(r'<object[^>]*\bdata="([^"]+)"')
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
# #2652 (P24-153): the share facts a page already carries. Read only when the template
# asks for them (the tokens), so a template without them needs no extra fact.
SHARE_DESCRIPTION = re.compile(r'<meta property="og:description" content="([^"]*)">')
SHARE_LOCALE = re.compile(r'<meta property="og:locale" content="([^"]*)">')


class Blind(Exception):
    """The tool cannot read a fact it needs: nothing may be written after this."""


def strip_xml_declaration(svg):
    """The C# helper's step: drop `<?xml … ?>`, then trim what follows on the left."""
    start = svg.find("<?xml")
    if start < 0:
        return svg
    end = svg.find("?>", start)
    if end < 0:
        return svg
    # Same cut as the C# helper: the declaration alone is removed from the whole string.
    return (svg[:start] + svg[end + 2:]).lstrip()


def format_wrapper(template, svg_relative_path, svg_content, language, title,
                   description="", locale=""):
    """Twin of MindMapHtmlWrapper.FormatWrapper: same seven replacements, same order."""
    if svg_content is not None:
        svg_content = strip_xml_declaration(svg_content)
    values = (
        language or "",
        "rtl" if language and language.lower() in RIGHT_TO_LEFT else "ltr",
        locale or "",
        title or "",
        description or "",
        svg_relative_path or "",
        svg_content or "",
    )
    for token, value in zip(TOKENS, values):
        template = template.replace(token, value)
    return template


def read_text(path):
    """Bytes, then text: no newline translation, a leading BOM dropped (File.ReadAllText)."""
    return path.read_bytes().decode("utf-8-sig")


def derive(root):
    """Yield (wrapper_path, expected_bytes, current_bytes) for every committed wrapper."""
    templates = {
        False: read_text(root / "included.html"),
        True: read_text(root / "external.html"),
    }
    for lang_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        wrappers = sorted(lang_dir.glob("*.html"))
        if not wrappers:
            continue
        for wrapper in wrappers:
            external = wrapper.name.endswith("_ext.html")
            base = wrapper.name[: -len("_ext.html")] if external else wrapper.name[: -len(".html")]
            ext_page = lang_dir / (base + "_ext.html")
            if not ext_page.exists():
                raise Blind(f"no `_ext` page beside {wrapper}: {ext_page.name}")
            match = OBJECT_DATA.search(read_text(ext_page))
            if not match:
                raise Blind(f"no <object data=...> in {ext_page}")
            svg_relative = match.group(1)
            svg_path = lang_dir / svg_relative
            if not svg_path.exists():
                raise Blind(f"missing SVG {svg_path}")
            current = wrapper.read_bytes()
            text = current.decode("utf-8-sig")
            title = TITLE.search(text)
            if not title:
                raise Blind(f"no <title> in {wrapper}")
            template = templates[external]
            description = locale = ""
            # #2652 (P24-153): the share facts are read from the page that carries them,
            # and only when the template asks for them.
            if "[DESCRIPTION]" in template:
                found = SHARE_DESCRIPTION.search(text)
                if not found:
                    raise Blind(f"no <meta property=\"og:description\"> in {wrapper} "
                                f"— the template carries [DESCRIPTION]")
                description = found.group(1)
            if "[LOCALE]" in template:
                found = SHARE_LOCALE.search(text)
                if not found:
                    raise Blind(f"no <meta property=\"og:locale\"> in {wrapper} "
                                f"— the template carries [LOCALE]")
                locale = found.group(1)
            expected = format_wrapper(
                template, svg_relative, read_text(svg_path),
                lang_dir.name, title.group(1), description, locale).encode("utf-8-sig")
            yield wrapper, expected, current


def display(path, root):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true",
                        help="rewrite the wrappers that drift (default: check only)")
    parser.add_argument("--root", type=pathlib.Path,
                        default=pathlib.Path(__file__).resolve().parents[1]
                        / "Cards" / "Fallacies" / "Mindmaps",
                        help="the Mindmaps directory (default: the repository's)")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    for name in ("included.html", "external.html"):
        if not (root / name).exists():
            print(f"BLIND: no template {root / name}", file=sys.stderr)
            return 2

    checked = identical = drifted = rewritten = 0
    try:
        for wrapper, expected, current in derive(root):
            checked += 1
            if expected == current:
                identical += 1
                continue
            drifted += 1
            if args.write:
                wrapper.write_bytes(expected)
                rewritten += 1
                print(f"REWRITTEN {display(wrapper, root)}")
            else:
                print(f"DRIFT    {display(wrapper, root)}")
    except Blind as exc:
        print(f"BLIND: {exc} — nothing more was read or written", file=sys.stderr)
        return 2

    summary = f"wrappers={checked} identical={identical} drifted={drifted}"
    print(f"{summary} rewritten={rewritten}" if args.write else summary)
    return 0 if args.write else (1 if drifted else 0)


if __name__ == "__main__":
    sys.exit(main())
