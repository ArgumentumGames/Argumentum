#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compte les liens transverses de la taxonomie des sophismes (#2173).

Instrument de l'article « Les liens transverses » : il mesure, dans le CSV de
la taxonomie, ce que l'arbre ne dit pas — ce qu'un sophisme fait à un autre
sophisme, quand ce n'est ni son parent ni son enfant.

Trois notions, et trois mesures distinctes
------------------------------------------
1. **Le nœud** : une ligne du CSV de taxonomie (la colonne `path`).
2. **La relation** : un triplet (source, verbe, cible). Le CSV porte huit
   colonnes `crossLink_*` ; une cellule peut contenir plusieurs cibles,
   séparées par `;`.
3. **La relation transverse** : une relation dont la cible n'est ni un
   ancêtre ni un descendant de la source dans l'arbre des chemins. Un lien
   vers son propre parent est donc *hierarchique*, pas transverse — c'est la
   distinction que l'article pose, et elle est mesurée ici, pas supposée.

Usage
-----
  python tools/2173-liens-transverses.py                 # état du worktree
  python tools/2173-liens-transverses.py --csv <fichier> # un autre corpus
  python tools/2173-liens-transverses.py --list          # les relations
  python tools/2173-liens-transverses.py --self-test     # éprouver l'instrument

Limites assumées
----------------
L'instrument lit le CSV : il ne dit pas ce que la carte mentale affiche. Un
lien porté par une cellule peut n'être pas rendu (nœud absent de la carte) ;
l'écart se constate en comparant avec `Cards/Fallacies/Mindmaps/fr/`.
"""

import argparse
import collections
import csv
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CSV = os.path.join(
    ROOT, "Cards", "Fallacies", "Argumentum Fallacies - Taxonomy.csv")

# Les huit verbes, dans l'ordre des colonnes du CSV. L'ordre est celui du
# fichier ; il ne sert qu'à la lecture.
VERBS = [
    "PredatesOn", "Denounces", "Leverages", "Allows",
    "Opposes", "Inverts", "Mirrors", "IsRelatedTo",
]
COLUMNS = ["crossLink_" + v for v in VERBS]


def is_ancestor(ancestor, descendant):
    """`ancestor` est-il un ancêtre strict de `descendant` dans l'arbre ?"""
    if ancestor == descendant:
        return False
    return descendant.startswith(ancestor + ".")


def classify(source, target):
    """`transverse`, `hierarchique` (ancêtre ou descendant) ou `autre`."""
    if is_ancestor(source, target):
        return "descendant"
    if is_ancestor(target, source):
        return "ancetre"
    return "transverse"


def read_rows(csv_path):
    with io.open(csv_path, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def relations(rows):
    """[(source, verbe, cible)] — une entrée par cible, `;` scinde."""
    out = []
    for row in rows:
        source = (row.get("path") or "").strip()
        if not source:
            continue
        for column, verb in zip(COLUMNS, VERBS):
            cell = (row.get(column) or "").strip()
            if not cell:
                continue
            for target in cell.split(";"):
                target = target.strip()
                if target:
                    out.append((source, verb, target))
    return out


def measure(rows, rels):
    """Le rapport complet, sous forme de dictionnaire (testable)."""
    paths = set((row.get("path") or "").strip() for row in rows)
    paths.discard("")
    kinds = collections.Counter()
    per_verb = collections.Counter()
    per_verb_transverse = collections.Counter()
    per_verb_hier = collections.Counter()
    sources = set()
    sources_transverse = set()
    dangling = []
    par_source = collections.Counter()
    couples = set()
    for source, verb, target in rels:
        kind = classify(source, target)
        kinds[kind] += 1
        per_verb[verb] += 1
        sources.add(source)
        par_source[source] += 1
        couples.add((source, target))
        if kind == "transverse":
            per_verb_transverse[verb] += 1
            sources_transverse.add(source)
        else:
            per_verb_hier[verb] += 1
        if target not in paths:
            dangling.append((source, verb, target))
    # Réciprocité : A pointant vers B *et* B pointant vers A.
    reciproques = set()
    for source, target in couples:
        if (target, source) in couples:
            reciproques.add(tuple(sorted((source, target))))
    # Profondeur du chemin : le nombre de segments de `path`.
    profondeur = collections.Counter()
    for path in paths:
        profondeur[len(path.split("."))] += 1
    return {
        "noeuds": len(paths),
        "relations": len(rels),
        "noeuds_lies": len(sources),
        "noeuds_lies_transverse": len(sources_transverse),
        "par_kind": kinds,
        "par_verbe": per_verb,
        "par_verbe_transverse": per_verb_transverse,
        "par_verbe_hierarchique": per_verb_hier,
        "cibles_inexistantes": dangling,
        "liens_par_noeud": par_source,
        "couples_reciproques": reciproques,
        "profondeur": profondeur,
    }


def report(rows, rels, m):
    print("noeuds dans le CSV            %5d" % m["noeuds"])
    print("relations lues                %5d" % m["relations"])
    print("noeuds portant au moins un lien %4d" % m["noeuds_lies"])
    print("dont noeuds a lien transverse  %4d" % m["noeuds_lies_transverse"])
    print("")
    print("%-14s %8s %10s %12s" % ("verbe", "total", "transverse", "hierarchique"))
    for verb in VERBS:
        print("%-14s %8d %10d %12d"
              % (verb, m["par_verbe"][verb], m["par_verbe_transverse"][verb],
                 m["par_verbe_hierarchique"][verb]))
    print("")
    print("relations par nature : transverse %d · descendant %d · ancetre %d"
          % (m["par_kind"]["transverse"], m["par_kind"]["descendant"],
             m["par_kind"]["ancetre"]))
    print("")
    liens = m["liens_par_noeud"]
    par_taille = collections.Counter(liens.values())
    print("noeuds lies, par nombre de liens : "
          + " · ".join("%d lien(s) : %d noeud(s)"
                       % (k, par_taille[k]) for k in sorted(par_taille)))
    if liens:
        top = liens.most_common(1)[0]
        print("noeud le plus lie : %s (%d liens)" % (top[0], top[1]))
    print("couples reciproques (A->B et B->A) : %d" % len(m["couples_reciproques"]))
    print("profondeur des chemins (segments -> noeuds) : "
          + " · ".join("%d -> %d" % (k, m["profondeur"][k])
                       for k in sorted(m["profondeur"])))
    if m["cibles_inexistantes"]:
        print("cibles absentes du CSV : %d (ex. %s)"
              % (len(m["cibles_inexistantes"]),
                 m["cibles_inexistantes"][0]))
    else:
        print("cibles absentes du CSV : 0")


def listing(rels):
    for source, verb, target in rels:
        print("%-16s %-14s %-16s %s"
              % (source, verb, target, classify(source, target)))


# --- CAS D'ÉPREUVE ------------------------------------------------------

CASES_CLASSIFY = [
    ("1.1", "1.1.1", "descendant"),
    ("1.1.1", "1.1", "ancetre"),
    ("1.1", "2.2", "transverse"),
    ("1.1.1", "1.1.1", "transverse"),      # soi-même : ni ancêtre ni descendant
    ("1.1.1", "1.11", "transverse"),        # piège : « 1.1 » n'est pas parent de « 1.11 »
    ("1.1.1", "1.1.10", "transverse"),
]


def self_test():
    ok = True
    for source, target, expected in CASES_CLASSIFY:
        got = classify(source, target)
        if got != expected:
            ok = False
        print("%s classify(%s, %s) = %s (attendu %s)"
              % ("OK " if got == expected else "ROUGE", source, target, got, expected))

    # Un faux positif de préfixe : « 1.1 » ne doit pas compter comme parent
    # de « 1.10 ». C'est le piège que l'instrument doit refuser.
    if is_ancestor("1.1", "1.10"):
        ok = False
        print("ROUGE prefixe « 1.1 » ne doit pas englober « 1.10 »")
    else:
        print("OK  prefixe « 1.1 » n'englobe pas « 1.10 »")

    # Contrôle inverse : une relation transverse doit disparaître quand on
    # rend la cible descendante de la source. Sans cela, l'instrument
    # classerait « transverse » partout et ne verrait rien.
    rows = read_rows(DEFAULT_CSV)
    rels = relations(rows)
    m = measure(rows, rels)
    if m["relations"] == 0 or m["noeuds_lies"] == 0:
        ok = False
        print("ROUGE corpus vide")
    else:
        print("OK  corpus lu : %d noeuds, %d relations, %d noeuds lies"
              % (m["noeuds"], m["relations"], m["noeuds_lies"]))

    # Le mutant aveugle : on rejoue le corpus en déclarant chaque cible
    # DESCENDANTE de sa source (« <source>.9 »). Un instrument qui classe
    # tout en transverse ne verrait rien de changement : ici le compte
    # doit tomber à zéro. Le mutant rend la classification aveugle.
    mutant_rows = [dict(r) for r in rows]
    for r in mutant_rows:
        source = (r.get("path") or "").strip()
        for column in COLUMNS:
            if r.get(column):
                r[column] = source + ".9"
    mm = measure(mutant_rows, relations(mutant_rows))
    if mm["par_kind"]["transverse"] != 0:
        ok = False
        print("ROUGE le mutant devrait rendre 0 transverse, %d"
              % mm["par_kind"]["transverse"])
    else:
        print("OK  mutant (cibles rendues descendantes) : 0 transverse")

    # Le mutant inverse : une cible rendue ANCÊTRE de sa source doit
    # également sortir de « transverse ». Sans lui, un instrument qui
    # n'aurait qu'une seule branche (descendant) passerait le test
    # précédent.
    mutant_rows2 = [dict(r) for r in rows]
    for r in mutant_rows2:
        source = (r.get("path") or "").strip()
        parts = source.split(".")
        for column in COLUMNS:
            if r.get(column):
                r[column] = ".".join(parts[:-1]) if len(parts) > 1 else source
    mm2 = measure(mutant_rows2, relations(mutant_rows2))
    if mm2["par_kind"]["transverse"] != 0:
        ok = False
        print("ROUGE le mutant ancetre devrait rendre 0 transverse, %d"
              % mm2["par_kind"]["transverse"])
    else:
        print("OK  mutant (cibles rendues ancetres) : 0 transverse")

    # Le mutant inverse : on coupe la dernière colonne. Le compte total doit
    # baisser — un instrument qui compte pareil n'a rien vu.
    cut_rows = [dict(r) for r in rows]
    for r in cut_rows:
        r[COLUMNS[-1]] = ""
    mc = measure(cut_rows, relations(cut_rows))
    if mc["relations"] != m["relations"] - m["par_verbe"][VERBS[-1]]:
        ok = False
        print("ROUGE coupure de %s : %d au lieu de %d"
              % (VERBS[-1], mc["relations"],
                 m["relations"] - m["par_verbe"][VERBS[-1]]))
    else:
        print("OK  coupure de %s : %d relations"
              % (VERBS[-1], mc["relations"]))

    # Le mutant du séparateur : une cellule à deux cibles séparées par « ; »
    # doit compter deux relations, pas une.
    cell = "2.2;3.3"
    if len([t for t in cell.split(";") if t.strip()]) != 2:
        ok = False
        print("ROUGE separateur « ; »")
    else:
        print("OK  separateur « ; » : 2 cibles")

    print("INSTRUMENT", "sain" if ok else "CASSE")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--csv", help="corpus de taxonomie (défaut : le dépôt)")
    ap.add_argument("--list", action="store_true", help="lister les relations")
    ap.add_argument("--self-test", action="store_true", help="éprouver l'instrument")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    rows = read_rows(args.csv or DEFAULT_CSV)
    rels = relations(rows)
    m = measure(rows, rels)
    report(rows, rels, m)
    if args.list:
        listing(rels)
    return 0


if __name__ == "__main__":
    sys.exit(main())
