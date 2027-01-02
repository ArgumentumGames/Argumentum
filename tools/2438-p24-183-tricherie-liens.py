#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Table des liens transverses sortants d'une famille (ou d'une sous-famille).

Lecture seule : aucune écriture, aucune modification du CSV. La règle de lecture est celle
de l'instrument de grammaire (`tools/2539-crosslink-grammar-witnesses.py`), chargé par son
chemin : découpage d'une cellule `crossLink_*` sur `;`, cible résolue sur la colonne `path`,
première occurrence d'un `path` gagne, jeton inconnu compté à part.

    python -I tools/2438-p24-183-tricherie-liens.py --base origin/master --family Tricherie
    python -I tools/2438-p24-183-tricherie-liens.py --base origin/master --family Tricherie --sub 6.1
    python -I tools/2438-p24-183-tricherie-liens.py --base origin/master --family Tricherie --format json
    python -I tools/2438-p24-183-tricherie-liens.py --base origin/master --census-identiques --sub 6.1

Sortie Markdown : la table des liens (source, verbe, cible, place, même famille), les
définitions des deux extrémités (les fragments que le dossier cite sont des sous-chaînes de
ces textes) et les comptes (par verbe, par place, par sous-famille).

Mode `--census-identiques` : les nœuds dont la **définition** est identique à celle d'un
autre nœud de la couche, avec la mention du fait qu'un lien les joint ou non. La table des
liens ne voit que les nœuds que les liens touchent ; ce recensement parcourt la couche
entière. C'est lui qui permet de nommer les doublons qu'aucun lien ne relie.
"""

from __future__ import print_function

import argparse
import collections
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
GRAMMAR = os.path.join(HERE, "2539-crosslink-grammar-witnesses.py")


def load_grammar():
    """Charge l'instrument de grammaire par son chemin (son nom ne peut pas être importé)."""
    spec = importlib.util.spec_from_file_location("gram2539", GRAMMAR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GRAM = load_grammar()


def read_bytes(base, path):
    if base:
        shown = subprocess.run(["git", "show", "%s:%s" % (base, path)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
        if shown.returncode != 0:
            raise SystemExit("git show %s:%s : %s" % (base, path, shown.stderr.decode("utf-8", "replace").strip()))
        oid = subprocess.run(["git", "rev-parse", "%s:%s" % (base, path)], stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE)
        return shown.stdout, {
            "source": "git show %s:%s" % (base, path),
            "blob": oid.stdout.decode().strip() if oid.returncode == 0 else "",
        }
    with open(path, "rb") as fh:
        return fh.read(), {"source": "arbre de travail", "blob": ""}


def sub_of(path):
    return ".".join(path.split(".")[:2])


def collect(lay, family=None, sub=None):
    """Liens sortants dont la SOURCE est dans la famille (et la sous-famille) demandée."""
    rows = []
    for verb, src, tgt in lay.links:
        node = lay.nodes[src]
        if family and node["fam"] != family:
            continue
        if sub and sub_of(src) != sub:
            continue
        rows.append({
            "verb": verb,
            "src": src,
            "src_title": node["title"],
            "src_desc": node["desc"],
            "src_fam": node["fam"],
            "src_sub": sub_of(src),
            "tgt": tgt,
            "tgt_title": lay.nodes[tgt]["title"],
            "tgt_desc": lay.nodes[tgt]["desc"],
            "tgt_fam": lay.nodes[tgt]["fam"],
            "tgt_sub": sub_of(tgt),
            "place": GRAM.hierarchy(src, tgt),
            "interne": node["fam"] == lay.nodes[tgt]["fam"],
        })
    rows.sort(key=lambda r: ([int(x) for x in r["src"].split(".")], r["verb"], r["tgt"]))
    return rows


def counters(rows):
    return {
        "liens": len(rows),
        "sources": len(set(r["src"] for r in rows)),
        "cibles": len(set(r["tgt"] for r in rows)),
        "par_verbe": dict(collections.Counter(r["verb"] for r in rows)),
        "par_place": dict(collections.Counter(r["place"] for r in rows)),
        "par_sous_famille": dict(collections.Counter(r["src_sub"] for r in rows)),
        "internes": sum(1 for r in rows if r["interne"]),
        "entrants_depuis_une_autre_famille": None,
    }


def norm(text):
    """NFC, casse pliée, apostrophes unifiées, blancs réduits — la règle du sixième pilote."""
    text = unicodedata.normalize("NFC", text or "")
    text = text.replace("’", "'").replace("‘", "'")
    return " ".join(text.casefold().split())


def parse_table(doc_path):
    """Les lignes du tableau des verdicts : (n°, source, verbe, cible, verdict, raison)."""
    rows = []
    with open(doc_path, encoding="utf-8") as fh:
        for line in fh:
            if not line.startswith("| "):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
            if len(cells) != 6 or not cells[0].isdigit():
                continue
            rows.append(cells)
    return rows


def check_doc(rows, links):
    """Confronte le tableau des verdicts du dossier à la couche, et les fragments aux définitions."""
    problems = []
    if len(rows) != len(links):
        problems.append("le dossier porte %d lignes de verdicts, la couche en porte %d" % (len(rows), len(links)))
    for i, (cells, link) in enumerate(zip(rows, links), 1):
        num, src_cell, verb_cell, tgt_cell, verdict_cell, reason = cells
        want_src = "%s (%s)" % (link["src_title"], link["src"])
        want_tgt = "%s (%s)" % (link["tgt_title"], link["tgt"])
        if num != "%02d" % i:
            problems.append("ligne %d : numéro %s, attendu %02d" % (i, num, i))
        if src_cell != want_src:
            problems.append("ligne %d : source %r, attendu %r" % (i, src_cell, want_src))
        if tgt_cell != want_tgt:
            problems.append("ligne %d : cible %r, attendu %r" % (i, tgt_cell, want_tgt))
        if verb_cell.strip("`") != link["verb"]:
            problems.append("ligne %d : verbe %r, attendu %r" % (i, verb_cell, link["verb"]))
        verdict_cell = verdict_cell.strip("*").strip()
        if verdict_key(verdict_cell) is None:
            problems.append("ligne %d : verdict %r, hors vocabulaire" % (i, verdict_cell))
        for frag in re.findall("«(.+?)»", reason):
            f = norm(frag)
            haystack = [norm(link["src_title"]), norm(link["src_desc"]),
                        norm(link["tgt_title"]), norm(link["tgt_desc"])]
            if not any(f in h for h in haystack):
                problems.append("ligne %d : fragment introuvable — %r" % (i, frag))
    return problems


def verdict_key(verdict):
    """La cle de compte d'un verdict : garder, retirer, changer le verbe, inverser le sens.

    Le vocabulaire des dossiers est `garder`, `retirer`, `changer le verbe` et `inverser le
    sens` ; la forme `changer → <verbe>` (suivie d'un nouveau verbe) est admise depuis le
    sixième pilote
    et se compte comme `changer le verbe`. `inverser le sens` est le septième verdict de
    l'arbitrage du 06/12 : la flèche s'écrit dans l'autre sens, et le lien n'est pas retiré.
    """
    verdict = (verdict or "").strip().strip("*").strip()
    if verdict in ("garder", "retirer", "changer le verbe", "inverser le sens"):
        return verdict
    if re.match(r"^changer\s*(→|->)\s*\S", verdict):
        return "changer le verbe"
    return None


def doc_summary(rows, links):
    """Comptes dérivés du tableau du dossier : verdicts, verbes, places, lignes touchées."""
    par_verdict = collections.Counter()
    par_verbe = collections.Counter()
    par_place = collections.Counter()
    par_verdict_place = collections.Counter()
    par_verdict_verbe = collections.Counter()
    touchees = set()
    for cells, link in zip(rows, links):
        cle = verdict_key(cells[4]) or cells[4].strip("*").strip()
        par_verdict[cle] += 1
        par_verbe[link["verb"]] += 1
        par_place[link["place"]] += 1
        par_verdict_place[(cle, link["place"])] += 1
        par_verdict_verbe[(cle, link["verb"])] += 1
        if cle != "garder":
            touchees.add(link["src"])
    return {
        "verdicts": dict(par_verdict),
        "par_verbe": dict(par_verbe),
        "par_place": dict(par_place),
        "verdicts_par_place": {"%s / %s" % k: v for k, v in sorted(par_verdict_place.items())},
        "verdicts_par_verbe": {"%s / %s" % k: v for k, v in sorted(par_verdict_verbe.items())},
        "lignes_touchees": len(touchees),
        "sources_distinctes": len(set(l["src"] for l in links)),
    }



def key_desc(texte):
    """Clé d'égalité des définitions : NFC, et rien d'autre (égalité stricte du texte)."""
    return unicodedata.normalize("NFC", texte or "")


def census_identiques(lay, sub=None):
    """Les nœuds dont la définition est identique à celle d'un autre nœud de la couche.

    Retourne (paires, resume). Chaque paire est (path_a, path_b, lie) : `lie` dit si un
    lien transversal joint les deux nœuds, dans un sens ou dans l'autre. `sub` ne garde que
    les paires dont un membre est dans la sous-famille demandée ; le résumé porte toujours
    sur la couche entière.
    """
    groupes = collections.defaultdict(list)
    for path, node in lay.nodes.items():
        cle = key_desc(node["desc"])
        if cle:
            groupes[cle].append(path)

    lies = set()
    for verb, src, tgt in lay.links:
        lies.add((src, tgt))
        lies.add((tgt, src))

    paires = []
    for cle, membres in groupes.items():
        if len(membres) < 2:
            continue
        membres = sorted(membres, key=lambda p: [int(x) for x in p.split(".")])
        for i in range(len(membres)):
            for j in range(i + 1, len(membres)):
                a, b = membres[i], membres[j]
                paires.append((a, b, (a, b) in lies))
    paires.sort(key=lambda t: ([int(x) for x in t[0].split(".")], [int(x) for x in t[1].split(".")]))

    multi = [v for v in groupes.values() if len(v) > 1]
    groupes_norm = collections.defaultdict(list)
    for path, node in lay.nodes.items():
        cle = norm(node["desc"])
        if cle:
            groupes_norm[cle].append(path)
    multi_norm = [v for v in groupes_norm.values() if len(v) > 1]
    resume = {
        "groupes": len(multi),
        "noeuds": sum(len(v) for v in multi),
        "noeuds_racine_6": sum(1 for v in multi for p in v if p.startswith("6.")),
        "groupes_norm": len(multi_norm),
        "noeuds_norm": sum(len(v) for v in multi_norm),
        "noeuds_racine_6_norm": sum(1 for v in multi_norm for p in v if p.startswith("6.")),
    }
    if sub:
        paires = [p for p in paires if p[0].startswith(sub + ".") or p[1].startswith(sub + ".")]
    return paires, resume


def markdown_census(paires, resume, nodes, sub=None):
    out = []
    out.append("# Définitions identiques — %s" % (("sous-famille " + sub) if sub else "couche entière"))
    out.append("")
    out.append("Paires dont un membre appartient à %s :" % (("la sous-famille " + sub) if sub else "la couche"))
    out.append("")
    out.append("| noeud A | titre A | noeud B | titre B | meme titre | lien |")
    out.append("|---|---|---|---|---|---|")
    for a, b, lie in paires:
        na, nb = nodes[a], nodes[b]
        out.append("| `%s` | %s | `%s` | %s | %s | %s |" % (
            a, na["title"], b, nb["title"],
            "oui" if norm(na["title"]) == norm(nb["title"]) else "non",
            "oui" if lie else "non"))
    out.append("")
    out.append("Ordre de grandeur, couche entière : **%d groupes** de deux nœuds ou plus, "
               "**%d nœuds** concernés, dont **%d** en racine `6` — égalité stricte du texte "
               "de la définition. Par la règle de lecture du §6.5 (blancs, apostrophe, casse) : "
               "**%d groupes**, **%d nœuds**, dont **%d** en racine `6`." % (
                   resume["groupes"], resume["noeuds"], resume["noeuds_racine_6"],
                   resume["groupes_norm"], resume["noeuds_norm"], resume["noeuds_racine_6_norm"]))
    return "\n".join(out)


def markdown(rows, meta, family, sub):
    out = []
    out.append("# Liens transverses sortants — %s%s" % (family, (" / " + sub) if sub else ""))
    out.append("")
    out.append("Source : `%s` · blob `%s`" % (meta["source"], meta["blob"]))
    out.append("")
    c = counters(rows)
    out.append("**%d liens** · %d sources · %d cibles · %d liens internes à la famille" % (
        c["liens"], c["sources"], c["cibles"], c["internes"]))
    out.append("")
    out.append("| # | source | verbe | cible | place | interne |")
    out.append("|---|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        out.append("| %02d | %s (%s) | `%s` | %s (%s) | %s | %s |" % (
            i, r["src_title"], r["src"], r["verb"], r["tgt_title"], r["tgt"], r["place"],
            "oui" if r["interne"] else "non"))
    out.append("")
    out.append("## Définitions")
    out.append("")
    for i, r in enumerate(rows, 1):
        out.append("**%02d — %s (%s)** `%s` → **%s (%s)**" % (
            i, r["src_title"], r["src"], r["verb"], r["tgt_title"], r["tgt"]))
        out.append("")
        out.append("- source : %s" % (r["src_desc"] or "(vide)"))
        out.append("- cible : %s" % (r["tgt_desc"] or "(vide)"))
        out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default="", help="révision git à lire (défaut : l'arbre de travail)")
    ap.add_argument("--csv", default="", help="chemin du CSV (défaut : la couche des sophismes)")
    ap.add_argument("--family", default="", help="famille d'origine des sources")
    ap.add_argument("--sub", default="", help="sous-famille des sources (préfixe de path, ex. 6.1)")
    ap.add_argument("--format", default="markdown", choices=["markdown", "json"])
    ap.add_argument("--check-doc", default="",
                    help="confronte le tableau des verdicts d'un dossier à la couche, et les "
                         "fragments cités aux définitions ; sort en 1 si quelque chose ne va pas")
    ap.add_argument("--census-identiques", action="store_true",
                    help="recense les nœuds dont la définition est identique à celle d'un "
                         "autre nœud, et dit si un lien les joint")
    args = ap.parse_args(argv)

    global GRAM
    path = args.csv or GRAM.LAYERS["fallacies"]
    data, meta = read_bytes(args.base, path)
    meta["chemin"] = path
    lay = GRAM.parse(data, GRAM.interdeck_of(argparse.Namespace(csv=path, layer="fallacies")))
    rows = collect(lay, args.family or None, args.sub or None)
    if args.census_identiques:
        paires, resume = census_identiques(lay, args.sub or None)
        print("base     : %s" % meta["source"])
        print("famille  : %s" % (args.family or "(toutes)"))
        print("sous-fam : %s" % (args.sub or "(toutes)"))
        print("")
        print(markdown_census(paires, resume, lay.nodes, args.sub or None))
        return 0
    if args.check_doc:
        doc_rows = parse_table(args.check_doc)
        problems = check_doc(doc_rows, rows)
        summary = doc_summary(doc_rows, rows)
        print("dossier   : %s" % args.check_doc)
        print("base      : %s" % meta["source"])
        print("lignes    : %d (la couche en porte %d)" % (len(doc_rows), len(rows)))
        print("verdicts  : %s" % json.dumps(summary["verdicts"], ensure_ascii=False, sort_keys=True))
        print("par verbe : %s" % json.dumps(summary["par_verbe"], ensure_ascii=False, sort_keys=True))
        print("par place : %s" % json.dumps(summary["par_place"], ensure_ascii=False, sort_keys=True))
        print("verdicts par place : %s" % json.dumps(summary["verdicts_par_place"], ensure_ascii=False, sort_keys=True))
        print("verdicts par verbe : %s" % json.dumps(summary["verdicts_par_verbe"], ensure_ascii=False, sort_keys=True))
        print("lignes du CSV touchees par un verdict non `garder` : %d" % summary["lignes_touchees"])
        print("sources distinctes porteuses d'un lien : %d" % summary["sources_distinctes"])
        if problems:
            print("PROBLEMES (%d) :" % len(problems))
            for p in problems:
                print("  - %s" % p)
            return 1
        print("OK : %d lignes de verdicts conformes a la couche, fragments tous retrouves." % len(doc_rows))
        return 0
    if args.format == "json":
        print(json.dumps({"meta": meta, "compteurs": counters(rows), "liens": rows},
                         ensure_ascii=False, indent=2))
    else:
        print(markdown(rows, meta, args.family or "(toutes)", args.sub or ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
