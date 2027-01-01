#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tranche de liens transverses sortants : un prefiXE de `path` de profondeur libre.

L'instrument de base (`tools/2438-p24-183-tricherie-liens.py`) ne sait filtrer que sur
les deux premiers composants du `path` (la sous-famille, `6.2`). Les tranches plus fines
(`6.3.1.1`, `6.3.1.2`, ...) demandent un prefixe de profondeur libre : cet outil le prend
en charge, sans rien changer a la lecture du CSV ni a la grammaire — il charge l'instrument
de base par son chemin et lui reprend ses fonctions.

    python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc --family Tricherie --prefix 6.3.1.1
    python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc --family Tricherie --prefix 6.3.2 --format json

Sortie : la meme table Markdown que l'instrument de base (source, verbe, cible, place,
famille) et les definitions des deux extremites de chaque ligne.
"""

from __future__ import print_function

import argparse
import difflib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "2438-p24-183-tricherie-liens.py")


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LIENS = load_module(BASE, "liens2438")
GRAM = LIENS.GRAM


def filtrer(rows, prefix):
    """Les lignes dont la SOURCE est sous le prefixe demande (comparaison par composants)."""
    if not prefix:
        return rows
    want = prefix.split(".")
    return [r for r in rows if r["src"].split(".")[:len(want)] == want]


def trigrams(text):
    text = " " + text + " "
    return set(text[i:i + 3] for i in range(max(0, len(text) - 2)))


def jaccard(a, b):
    ta, tb = trigrams(a), trigrams(b)
    if not ta and not tb:
        return 1.0
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / float(len(ta | tb))


def quasi_doublons(tranche):
    """La similitude des definitions normalisees, paire par paire (critere du pilote Influence)."""
    out = []
    out.append("| # | source | cible | même titre | ratio | Jaccard |")
    out.append("|---|---|---|---|---:|---:|")
    for i, r in enumerate(tranche, 1):
        da = LIENS.norm(r["src_desc"])
        db = LIENS.norm(r["tgt_desc"])
        ratio = difflib.SequenceMatcher(None, da, db).ratio()
        jac = jaccard(da, db)
        meme = LIENS.norm(r["src_title"]) == LIENS.norm(r["tgt_title"])
        out.append("| %02d | %s (%s) | %s (%s) | %s | %.3f | %.3f |" % (
            i, r["src_title"], r["src"], r["tgt_title"], r["tgt"],
            "oui" if meme else "non", ratio, jac))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default="", help="révision git à lire (défaut : l'arbre de travail)")
    ap.add_argument("--csv", default="", help="chemin du CSV (défaut : la couche des sophismes)")
    ap.add_argument("--family", default="", help="famille d'origine des sources")
    ap.add_argument("--prefix", default="", help="préfixe de `path` des sources (ex. 6.3.1.1)")
    ap.add_argument("--quasi-doublons", action="store_true",
                    help="mesure, pour chaque paire de la tranche, le ratio de similitude des "
                         "définitions normalisées et le Jaccard de trigrammes (critère du pilote "
                         "Influence §6.4 C)")
    ap.add_argument("--format", default="markdown", choices=["markdown", "json"])
    ap.add_argument("--check-doc", default="",
                    help="confronte le tableau des verdicts d'un dossier à la tranche, et les "
                         "fragments cités aux définitions ; sort en 1 si quelque chose ne va pas")
    args = ap.parse_args(argv)

    path = args.csv or GRAM.LAYERS["fallacies"]
    data, meta = LIENS.read_bytes(args.base, path)
    meta["chemin"] = path
    lay = GRAM.parse(data, GRAM.interdeck_of(argparse.Namespace(csv=path, layer="fallacies")))
    rows = LIENS.collect(lay, args.family or None, None)
    tranche = filtrer(rows, args.prefix)
    if args.check_doc:
        doc_rows = LIENS.parse_table(args.check_doc)
        problems = LIENS.check_doc(doc_rows, tranche)
        summary = LIENS.doc_summary(doc_rows, tranche)
        print("dossier   : %s" % args.check_doc)
        print("base      : %s" % meta["source"])
        print("prefixe   : %s" % (args.prefix or "(toutes)"))
        print("lignes    : %d (la tranche en porte %d)" % (len(doc_rows), len(tranche)))
        print("verdicts  : %s" % json.dumps(summary["verdicts"], ensure_ascii=False, sort_keys=True))
        print("par verbe : %s" % json.dumps(summary["par_verbe"], ensure_ascii=False, sort_keys=True))
        print("par place : %s" % json.dumps(summary["par_place"], ensure_ascii=False, sort_keys=True))
        print("lignes du CSV touchees par un verdict non `garder` : %d" % summary["lignes_touchees"])
        print("sources distinctes porteuses d'un lien : %d" % summary["sources_distinctes"])
        if problems:
            print("PROBLEMES (%d) :" % len(problems))
            for p in problems:
                print("  - %s" % p)
            return 1
        print("OK : %d lignes de verdicts conformes a la tranche, fragments tous retrouves." % len(doc_rows))
        return 0
    if args.quasi_doublons:
        print(quasi_doublons(tranche))
        return 0
    if args.format == "json":
        print(json.dumps({"meta": meta, "prefixe": args.prefix, "liens": tranche},
                         ensure_ascii=False, indent=2))
    else:
        print(LIENS.markdown(tranche, meta, args.family or "(toutes)", args.prefix))
    return 0


if __name__ == "__main__":
    sys.exit(main())
