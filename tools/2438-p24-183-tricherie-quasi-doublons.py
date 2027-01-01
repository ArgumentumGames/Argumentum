#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Quasi-doublons et homonymes parmi les noeuds joints par un lien transversal sortant.

Lecture seule : aucune ecriture, aucune modification du CSV. La lecture du CSV, la regle de
decoupage d'une cellule `crossLink_*` et la normalisation des textes sont celles de
`tools/2438-p24-183-tricherie-liens.py`, charge par son chemin (son nom ne peut pas etre importe).

    python -I tools/2438-p24-183-tricherie-quasi-doublons.py --base d9647bfc --family Tricherie --sub 6.2
    python -I tools/2438-p24-183-tricherie-quasi-doublons.py --base d9647bfc --family Tricherie --format json

Le critere est celui du pilote Influence (section 6.4 C) : sur les definitions normalisees
(NFC, casse pliee, apostrophes unifiees, blancs reduits), ratio `difflib.SequenceMatcher`
et prefiltre Jaccard de trigrammes. Deux seuils : 0,80 pour toutes les paires, 0,85 pour les
paires dont les deux noeuds sont dans la meme famille.

Sortie Markdown : les paires liees par un lien transversal, avec le ratio, le Jaccard et le
verdict (copie exacte / quasi-doublon / distinct), puis les groupes de meme titre.
"""

from __future__ import print_function

import argparse
import collections
import difflib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIENS = os.path.join(HERE, "2438-p24-183-tricherie-liens.py")


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LIENS_MOD = load_module(LIENS, "liens2438")
GRAM = LIENS_MOD.GRAM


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


def ratio(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def verdict_pair(da, db, meme_famille, seuil, seuil_famille, seuil_jaccard):
    """Verdict d'une paire de definitions normalisees."""
    if da == db:
        return "copie exacte", 1.0, 1.0
    r = ratio(da, db)
    j = jaccard(da, db)
    if j < seuil_jaccard:
        return "distinct", r, j
    seuil_applique = seuil_famille if meme_famille else seuil
    if r >= seuil_applique:
        return "quasi-doublon", r, j
    return "distinct", r, j


def collect_pairs(rows, lay, seuil, seuil_famille, seuil_jaccard):
    pairs = []
    for i, r in enumerate(rows, 1):
        da = LIENS_MOD.norm(r["src_desc"])
        db = LIENS_MOD.norm(r["tgt_desc"])
        meme_famille = r["src_fam"] == r["tgt_fam"]
        verdict, rat, jac = verdict_pair(da, db, meme_famille, seuil, seuil_famille, seuil_jaccard)
        pairs.append({
            "n": i,
            "src": r["src"], "src_title": r["src_title"], "src_fam": r["src_fam"],
            "tgt": r["tgt"], "tgt_title": r["tgt_title"], "tgt_fam": r["tgt_fam"],
            "verb": r["verb"],
            "meme_titre": LIENS_MOD.norm(r["src_title"]) == LIENS_MOD.norm(r["tgt_title"]),
            "ratio": round(rat, 3),
            "jaccard": round(jac, 3),
            "verdict": verdict,
        })
    return pairs


def groupes_de_titre(rows):
    """Groupes de meme titre parmi les noeuds touches par les liens demandes."""
    titres = collections.defaultdict(set)
    for r in rows:
        titres[LIENS_MOD.norm(r["src_title"])].add((r["src"], r["src_fam"], r["src_sub"]))
        titres[LIENS_MOD.norm(r["tgt_title"])].add((r["tgt"], r["tgt_fam"], r["tgt_sub"]))
    groupes = []
    for titre, membres in titres.items():
        if len(membres) < 2:
            continue
        membres = sorted(membres, key=lambda m: [int(x) for x in m[0].split(".")])
        groupes.append({"titre": titre, "membres": list(membres)})
    groupes.sort(key=lambda g: g["titre"])
    return groupes


def markdown(rows, pairs, groupes, meta, family, sub):
    out = []
    out.append("# Quasi-doublons et homonymes — %s%s" % (family, (" / " + sub) if sub else ""))
    out.append("")
    out.append("Source : `%s` · blob `%s`" % (meta["source"], meta["blob"]))
    out.append("")
    out.append("**%d liens** · **%d paires**" % (len(rows), len(pairs)))
    out.append("")
    out.append("| # | source | verbe | cible | même titre | ratio | Jaccard | verdict |")
    out.append("|---|---|---|---|---|---:|---:|---|")
    for p in pairs:
        out.append("| %02d | %s (%s) | `%s` | %s (%s) | %s | %s | %s | **%s** |" % (
            p["n"], p["src_title"], p["src"], p["verb"], p["tgt_title"], p["tgt"],
            "oui" if p["meme_titre"] else "non",
            ("%.3f" % p["ratio"]).replace(".", ","), ("%.3f" % p["jaccard"]).replace(".", ","),
            p["verdict"]))
    out.append("")
    out.append("## Groupes de même titre")
    out.append("")
    if not groupes:
        out.append("Aucun groupe de même titre parmi les nœuds touchés.")
    for g in groupes:
        out.append("- **%s** : %s" % (g["titre"], ", ".join("%s (%s)" % (m[0], m[1]) for m in g["membres"])))
    out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default="", help="révision git à lire (défaut : l'arbre de travail)")
    ap.add_argument("--csv", default="", help="chemin du CSV (défaut : la couche des sophismes)")
    ap.add_argument("--family", default="", help="famille d'origine des sources")
    ap.add_argument("--sub", default="", help="sous-famille des sources (préfixe de path, ex. 6.2)")
    ap.add_argument("--seuil", type=float, default=0.80, help="seuil de ratio hors famille (défaut : 0.80)")
    ap.add_argument("--seuil-famille", type=float, default=0.85,
                    help="seuil de ratio à l'intérieur de la famille (défaut : 0.85)")
    ap.add_argument("--seuil-jaccard", type=float, default=0.55,
                    help="préfiltre Jaccard de trigrammes (défaut : 0.55)")
    ap.add_argument("--format", default="markdown", choices=["markdown", "json"])
    args = ap.parse_args(argv)

    path = args.csv or GRAM.LAYERS["fallacies"]
    data, meta = LIENS_MOD.read_bytes(args.base, path)
    meta["chemin"] = path
    lay = GRAM.parse(data, GRAM.interdeck_of(argparse.Namespace(csv=path, layer="fallacies")))
    rows = LIENS_MOD.collect(lay, args.family or None, args.sub or None)
    pairs = collect_pairs(rows, lay, args.seuil, args.seuil_famille, args.seuil_jaccard)
    groupes = groupes_de_titre(rows)
    if args.format == "json":
        print(json.dumps({"meta": meta, "paires": pairs, "groupes_de_titre": groupes},
                         ensure_ascii=False, indent=2))
    else:
        print(markdown(rows, pairs, groupes, meta, args.family or "(toutes)", args.sub or ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
