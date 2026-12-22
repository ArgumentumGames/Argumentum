#!/usr/bin/env python3
"""Les cartes mentales committées servent-elles les adresses du CSV ? (#2455, P23-105)

Une cellule `link_*` réparée ou vidée dans un CSV ne change rien aux cartes : l'ancienne
adresse reste cliquable tant que les SVG et leurs enveloppes HTML ne sont pas ré-injectés
(`--regen-fallacy-mindmap-nodes`, `--regen-virtue-mindmap-nodes`, sans FreeMind).

Lecture seule, bibliothèque standard, indépendant du code C#. Pour chacune des 17 cartes :
  1. chaque nœud du `.content.svg` porte l'adresse de la cascade (langue, puis en, puis fr) ;
  2. son libellé finit par le badge de cette cascade (« (en) », « (fr) », ou rien) ;
  3. le `.links.svg` donne, nœud par nœud, la même adresse et le même libellé ;
  4. l'enveloppe HTML incorpore le `.content.svg` tel quel.

Sortie : 0 aucun écart, 1 écart, 2 instrument aveugle (carte absente ou sans nœud).
"""
import csv
import io
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAPS = ROOT / "Cards" / "Fallacies" / "Mindmaps"
SVG = "{http://www.w3.org/2000/svg}"
HREF = "{http://www.w3.org/1999/xlink}href"
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
CORPORA = {
    "Sophismes": "Argumentum Fallacies - Taxonomy.csv",
    "Vertus": "Argumentum Virtues - Taxonomy.csv",
}


def load(name):
    """Lignes du CSV indexées par PK."""
    text = (ROOT / "Cards" / "Fallacies" / CORPORA[name]).read_text(encoding="utf-8-sig", newline="")
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    key = next(c for c in rows[0] if c.lower() == "pk")
    return {row[key]: row for row in rows}


def cascade(row, lang):
    """(adresse, badge) servis pour une ligne dans une langue."""
    for source in dict.fromkeys((lang, "en", "fr")):
        if row["link_" + source]:
            return row["link_" + source], "" if source == lang else f" ({source})"
    return "", ""


def maps():
    for lang in LANGS:
        yield "Sophismes", lang, f"Fallacies_{lang}", f"Fallacies_{lang}.html"
        yield "Vertus", lang, f"Argumentum_Virtues_MindMap_{lang}", f"Argumentation_Virtues_{lang}.html"
    yield "Sophismes", "fr", "Argumentum_Fallacies_MindMap_cards_fr", "Fallacies_cards_fr.html"


def svg_of(path):
    """Le `<svg>…</svg>` du fichier, sans la déclaration (fausse avant #804)."""
    text = path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    return text[text.index("<svg"):text.rindex("</svg>") + 6]


def label(group):
    return "".join(t.text or "" for t in group.findall(SVG + "text"))


def drift(corpus, lang, content, links, rows):
    """Écarts d'une carte : liste de (pk, nature, servi, attendu)."""
    found = []
    nodes = [g for g in ET.fromstring(content).iter(SVG + "g") if g.get("class") == "node"]
    anchors = list(ET.fromstring(links).iter(SVG + "a"))
    if len(nodes) != len(rows) or len(anchors) != len(nodes):
        found.append(("-", "nombre de nœuds", f"{len(nodes)} content, {len(anchors)} links", len(rows)))
    for node in nodes:
        pk = node.get("pk")
        address, badge = cascade(rows[pk], lang)
        if node.get("link") != address:
            found.append((pk, "adresse", node.get("link"), address))
        served = re.search(r" ?\((en|fr)\)$", label(node))
        if (served.group(0).strip() if served else "") != badge.strip():
            found.append((pk, "badge", label(node), badge or "aucun"))
    for node, anchor in zip(nodes, anchors):
        if (anchor.get(HREF), label(anchor.find(SVG + "g"))) != (node.get("link"), label(node)):
            found.append((node.get("pk"), "links.svg", anchor.get(HREF), node.get("link")))
    return found


def main():
    corpora = {name: load(name) for name in CORPORA}
    total = seen = 0
    for corpus, lang, stem, wrapper in maps():
        folder = MAPS / lang
        try:
            content = svg_of(folder / f"{stem}.content.svg")
            links = svg_of(folder / f"{stem}.links.svg")
            page = (folder / wrapper).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
        except (OSError, ValueError) as error:
            print(f"AVEUGLE {stem} : {error}")
            return 2
        found = drift(corpus, lang, content, links, corpora[corpus])
        if content not in page:
            found.append(("-", "enveloppe", wrapper, "le content.svg tel quel"))
        seen += content.count('class="node"')
        total += len(found)
        print(f"{'ECART' if found else 'ok   '} {corpus:9} {lang} {stem} : {len(found)}")
        for pk, kind, served, expected in found:
            print(f"      pk {pk} {kind} : {served!r} au lieu de {expected!r}")
    if not seen:
        print("AVEUGLE : aucun nœud lu")
        return 2
    print(f"{seen} nœuds lus, {total} écart(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
