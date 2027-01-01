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


def sous_prefixe(path, prefix):
    """Le `path` est-il dans le sous-arbre du prefixe ? (comparaison par composants)."""
    want = prefix.split(".")
    return path.split(".")[:len(want)] == want


def copie_tri(path):
    """Tri d'un `path` par composants numeriques."""
    try:
        return [int(x) for x in path.split(".")]
    except ValueError:
        return [path]


def copies(lay, prefix):
    """Les noeuds du perimetre dont la definition est identique a celle d'un autre noeud.

    Le jumeau peut etre dans le perimetre ou hors de lui : le mode liste tous les jumeaux.
    Le perimetre est le sous-arbre du prefixe : tous ses noeuds, sources de liens ou non.
    L'egalite des definitions est celle de la regle de lecture (§6.5) : NFC, casse pliee,
    apostrophes unifiees, blancs reduits. La colonne `lien` dit si la couche unit les deux noeuds,
    et par quel verbe ; `aucun` veut dire que la couche ne porte aucun lien entre eux.
    """
    groupes = {}
    for path, node in lay.nodes.items():
        groupes.setdefault(LIENS.norm(node["desc"]), []).append(path)
    liens = {}
    for verb, src, tgt in lay.links:
        liens.setdefault(frozenset((src, tgt)), set()).add(verb)
    out = ["| noeud du perimetre | titre | jumeau | titre | meme titre | lien |",
           "|---|---|---|---|---|---|"]
    noeuds = paires = 0
    for path in sorted(lay.nodes, key=copie_tri):
        if not sous_prefixe(path, prefix):
            continue
        jumeaux = [p for p in groupes[LIENS.norm(lay.nodes[path]["desc"])] if p != path]
        if not jumeaux:
            continue
        noeuds += 1
        for autre in sorted(jumeaux, key=copie_tri):
            paires += 1
            verbes = liens.get(frozenset((path, autre)), set())
            out.append("| `%s` | %s | `%s` | %s | %s | %s |" % (
                path, lay.nodes[path]["title"], autre, lay.nodes[autre]["title"],
                "oui" if LIENS.norm(lay.nodes[path]["title"]) == LIENS.norm(lay.nodes[autre]["title"]) else "non",
                ", ".join(sorted(verbes)) if verbes else "aucun"))
    out.append("")
    out.append("Noeuds copies du perimetre : %d ; paires : %d." % (noeuds, paires))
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
    ap.add_argument("--copies", action="store_true",
                    help="liste les noeuds du perimetre dont la definition est identique a "
                         "celle d'un autre noeud (jumeau du perimetre ou hors perimetre), "
                         "et dit si la couche unit les deux")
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
    if args.copies:
        print(copies(lay, args.prefix))
        return 0
    if args.format == "json":
        print(json.dumps({"meta": meta, "prefixe": args.prefix, "liens": tranche},
                         ensure_ascii=False, indent=2))
    else:
        print(LIENS.markdown(tranche, meta, args.family or "(toutes)", args.prefix))
    return 0


if __name__ == "__main__":
    sys.exit(main())
