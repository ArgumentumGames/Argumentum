#!/usr/bin/env python3
"""#2616 — les adresses `rdfs:seeAlso` des deux ontologies suivies sont-elles celles des CSV ?

    python tools/2616-owl-seealso-vs-csv.py                       # docs/ontology contre Cards/
    python tools/2616-owl-seealso-vs-csv.py --onto <dossier>      # une sortie de --generate-owl
    python tools/2616-owl-seealso-vs-csv.py --before <dossier>    # + ce qui change hors adresses

Le générateur écrit un `rdfs:seeAlso` par cellule `link_fr` ou `link_en` non vide. L'attendu est lu
dans les CSV, jamais dans la sortie contrôlée : une cellule corrigée sans régénération se voit ici.
`--before` compare aussi les déclarations et les autres annotations avec une génération précédente :
une correction d'adresses ne doit rien déplacer d'autre.

Codes : 0 conforme · 1 écart · 2 instrument (fichier ou colonne illisible, ou aucune adresse lue).
"""
import argparse
import csv
import io
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter

SEE_ALSO = "http://www.w3.org/2000/01/rdf-schema#seeAlso"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
PAIRS = (("argumentum.owl", "Argumentum Fallacies - Taxonomy.csv"),
         ("argumentum_virtues.owl", "Argumentum Virtues - Taxonomy.csv"))


def read_owl(path):
    """Les adresses (langue, texte), les autres annotations et les déclarations du fichier."""
    see, other, declared = Counter(), Counter(), set()
    for node in ET.parse(path).getroot():
        kind = node.tag.rsplit("}", 1)[-1]
        parts = [(k.tag.rsplit("}", 1)[-1], k.get("IRI") or k.text, k.get(XML_LANG)) for k in node]
        if kind == "Declaration":
            declared.update(parts)
        elif kind == "AnnotationAssertion":
            literals = [(lang, text or "") for name, text, lang in parts if name == "Literal"]
            if parts[0][1] == SEE_ALSO and literals:
                see[literals[0]] += 1
            else:  # y compris les liens d'une ontologie vers l'autre, qui sont des IRI
                other[tuple(parts)] += 1
    return see, other, declared


def read_csv(path):
    with io.open(path, encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return Counter((lang, row["link_" + lang]) for row in rows for lang in ("fr", "en")
                   if row["link_" + lang].strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    parser.add_argument("--onto", default=os.path.join(root, "docs", "ontology"))
    parser.add_argument("--csv", default=os.path.join(root, "Cards", "Fallacies"))
    parser.add_argument("--before", help="dossier d'une génération précédente")
    args = parser.parse_args()
    status = 0
    for owl, source in PAIRS:
        try:
            see, other, declared = read_owl(os.path.join(args.onto, owl))
            want = read_csv(os.path.join(args.csv, source))
            before = read_owl(os.path.join(args.before, owl)) if args.before else None
        except (OSError, KeyError, ET.ParseError) as error:
            print(f"INSTRUMENT {owl} : {type(error).__name__} {error}")
            return 2
        if not see or not want:
            print(f"INSTRUMENT {owl} : {sum(see.values())} adresse(s) lue(s), {sum(want.values())} attendue(s)")
            return 2
        missing, extra = want - see, see - want
        blank = [text for _, text in see.elements() if any(c.isspace() for c in text)]
        print(f"{owl} : {sum(see.values())} adresses, {sum(want.values())} cellules CSV, "
              f"{sum(missing.values())} manquante(s), {sum(extra.values())} en trop, {len(blank)} avec un blanc")
        for label, bag in (("MANQUE ", missing), ("EN TROP", extra)):
            for lang, text in sorted(bag.elements()):
                print(f"  {label} {lang} {text!r}")
        if missing or extra or blank:
            status = 1
        if before:
            same = declared == before[2] and other == before[1]
            print(f"  hors adresses : {len(declared)} déclarations et {sum(other.values())} annotations, "
                  + ("identiques" if same else "DIFFÉRENTES"))
            if not same:
                status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
