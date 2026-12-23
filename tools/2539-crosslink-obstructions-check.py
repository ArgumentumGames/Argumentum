#!/usr/bin/env python3
"""Un changement de CSV ajoute-t-il une obstruction entre liens transverses ? (#2539, livrable 2)

    python tools/2539-crosslink-obstructions-check.py                  # l'arbre de travail
    python tools/2539-crosslink-obstructions-check.py --base <rev>     # un blob
    python tools/2539-crosslink-obstructions-check.py --list           # les violations connues, lisibles
    python tools/2539-crosslink-obstructions-check.py --write-reference

Les obstructions sont celles de `docs/taxonomy/2539-grammaire-liens-transverses-2026-12-15.md`, mesurées
par `tools/2539-crosslink-grammar-witnesses.py`, que ce contrôle charge et ne recopie pas. Les violations
déjà présentes sont dans `tools/2539-obstructions-connues.json` : elles ne sont pas jugées ici, les PR
famille par famille de #2438 les corrigent. Le contrôle rougit quand le CSV s'écarte de cette liste.

Une violation est désignée par les `pk` de ses nœuds, jamais par leur chemin : déplacer un nœud dans
l'arbre ne crée pas d'écart, sauf si le déplacement fait naître une obstruction (deux liés qui
deviennent frères, par exemple).

`--write-reference` ne fait que RETIRER de la liste ce qui n'existe plus. Admettre une violation nouvelle
est une décision : sa ligne s'ajoute à la main, et la revue la lit dans le diff. Une liste absente est une
erreur (code 2) : la recréer admettrait tout. `--create-reference` le fait, sur demande explicite, si la
liste n'existe pas, et le dit.

Hors mesure : `O-ANC-T`, que le document mesure sans l'interdire, et les verbes inter-jeux (`Opposes`
des Vertus). Une colonne `crossLink_` d'un verbe que la grammaire ne connaît pas arrête le contrôle
(code 2). Lecture seule du CSV, bibliothèque standard, hors ligne.

Codes : 0 conforme · 1 violation nouvelle · 2 instrument aveugle · 3 violation disparue, liste à réduire.
"""
import argparse
import csv
import importlib.util
import io
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(HERE, "2539-obstructions-connues.json")
NOT_AN_OBSTRUCTION = "O-ANC-T"

_spec = importlib.util.spec_from_file_location(
    "witnesses", os.path.join(HERE, "2539-crosslink-grammar-witnesses.py"))
W = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(W)


class Blind(Exception):
    """L'instrument n'a pas pu mesurer : aucun verdict sur le CSV."""


def unknown_verbs(data):
    """Colonnes de lien dont la grammaire ne connaît pas le verbe : elle les laisserait passer sans rien dire."""
    header = next(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")), [])
    return [c for c in header if c.lower().startswith("crosslink_") and c[len("crossLink_"):] not in W.NAMES]


def pk_of(data):
    """path -> pk. Un pk vide ou répété ne désigne plus un nœud."""
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))
    name = next((c for c in (rows[0] if rows else ()) if c.lower() == "pk"), None)
    pks = [row[name] for row in rows] if name else []
    if not pks or not all(pks) or len(set(pks)) != len(pks):
        raise Blind("colonne pk absente, vide ou répétée")
    return {row["path"]: row[name] for row in rows}


def violations(lay, res, pk):
    """Obstruction -> liste de (clé en pk, phrase lisible)."""
    def order(pks):
        return sorted(pks, key=lambda x: (0, int(x), "") if x.isdigit() else (1, 0, x))

    def link(it):
        return "%s %s>%s" % (it["verb"], pk[it["src"]], pk[it["tgt"]]), W.link_text(lay, it)

    def token(entry):
        verb, src, tok, line = entry
        return ("%s %s>%s" % (verb, pk[src], pk.get(tok, "chemin " + tok)),
                "`%s` (%s) —%s→ `%s`, ligne %d" % (lay.nodes[src]["title"], src, W.LABEL[verb], tok, line))

    def pair(it):
        return ("%s %s" % ("<>".join(order(pk[x] for x in it["pair"])), "+".join(sorted(it["verbes"]))),
                W.pair_text(lay, it))

    def same_way(it):
        return ("%s>%s %s" % (pk[it["src"]], pk[it["tgt"]], "+".join(sorted(it["verbes"]))),
                W.pair_text(lay, it))

    def cycle(nodes, verb="union"):
        pks = [pk[x] for x in nodes]
        at = pks.index(order(pks)[0])
        return ("%s %s" % (verb, ">".join(pks[at:] + pks[:at])),
                " → ".join("`%s` (%s)" % (lay.nodes[x]["title"], x) for x in nodes + nodes[:1]))

    both_ways = {}
    for verb in sorted(W.DIRECTED):
        for it in res["S-R"][verb]:
            key = "%s %s" % (verb, "<>".join(order((pk[it["src"]], pk[it["tgt"]]))))
            both_ways.setdefault(key, "%s, et retour" % W.link_text(lay, it))

    def titles(kind):
        return [link(it) for verb in W.NAMES for it in res["N-V"][verb][kind]]

    return {
        "O-SOI": [token(x) for x in res["C-SOI"]],
        "O-NR": [token(x) for x in res["C-NR"]],
        "O-DUP": [token(x) for x in res["C-DUP"]],
        "O-CYCLE-V": [cycle(c, verb) for verb in sorted(W.DIRECTED) for c in res["Y-V"][verb]],
        "O-CYCLE-U": [cycle(c) for c in res["Y-D"]],
        "O-ALT": list(both_ways.items()),
        "O-DIV": [pair(it) for it in res["S-D"]],
        "O-RES": [pair(it) for it in res["P-RES"]],
        "O-MIX": [pair(it) for it in res["P-MIX"]],
        "O-SD": [same_way(it) for it in res["P-SD"]],
        "O-FRE": [link(it) for it in res["P-FRE"]],
        "O-ANC": [link(it) for it in res["P-ANC"]],
        "O-NOM-C": titles("copie"),
        "O-NOM-H": titles("homonyme"),
        "O-NOM-I": titles("indéterminé"),
    }


def measure(data, interdeck):
    """Octets d'un CSV -> (violations, énoncés). Lève `Blind` si la mesure ne tient pas."""
    unknown = unknown_verbs(data)
    if unknown:
        raise Blind("verbe inconnu de la grammaire : %s" % ", ".join(unknown))
    lay = W.parse(data, interdeck)
    if lay.anomalies:
        raise Blind("chemins répétés ou non standard : %s" % " ; ".join(lay.anomalies[:3]))
    if not lay.links:
        raise Blind("aucun lien lu")
    res = W.measure(lay)
    found = violations(lay, res, pk_of(data))
    summary = {row["id"]: row for row in res["O-BILAN"] if row["id"] != NOT_AN_OBSTRUCTION}
    if set(summary) != set(found):
        raise Blind("obstructions du document et du contrôle différentes : %s"
                    % ", ".join(sorted(set(summary) ^ set(found))))
    for name, row in summary.items():
        if len(found[name]) != row["violants"]:
            raise Blind("%s : %d violation(s) nommée(s), %d comptée(s) par la grammaire"
                        % (name, len(found[name]), row["violants"]))
    return found, {name: row["énoncé"] for name, row in summary.items()}


def load_reference(path, measured):
    with io.open(path, encoding="utf-8") as handle:
        known = json.load(handle)
    if not isinstance(known, dict) or set(known) != set(measured):
        raise Blind("la liste connue ne porte pas les deux jeux")
    for layer, found in measured.items():
        if not isinstance(known[layer], dict) or set(known[layer]) != set(found):
            raise Blind("la liste connue du jeu %s ne porte pas toutes les obstructions" % layer)
        for name, keys in known[layer].items():
            if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
                raise Blind("liste connue illisible : %s %s" % (layer, name))
    return known


def write_reference(path, known):
    text = json.dumps({layer: {name: sorted(keys) for name, keys in names.items()}
                       for layer, names in known.items()}, ensure_ascii=False, indent=1)
    with io.open(path + ".tmp", "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text + "\n")
    os.replace(path + ".tmp", path)


def compare(measured, known):
    """(nouvelles, disparues) : listes de (jeu, obstruction, clé, phrase)."""
    new, gone = [], []
    for layer, found in measured.items():
        for name, items in found.items():
            left = Counter(known[layer][name])
            for key, text in items:
                if left[key]:
                    left[key] -= 1
                else:
                    new.append((layer, name, key, text))
            gone += [(layer, name, key, "") for key in left.elements()]
    return new, gone


def run(args, out):
    measured, statements = {}, {}
    for layer in W.LAYERS:
        where = argparse.Namespace(csv=None, layer=layer, base=args.base)
        data, _ = W.read_bytes(where)
        measured[layer], statements = measure(data, W.interdeck_of(where))
    if args.create_reference:
        if os.path.exists(args.reference):
            raise Blind("la liste existe déjà : --create-reference admettrait tout ce qu'elle ne porte pas")
        write_reference(args.reference, {layer: {name: [k for k, _ in items] for name, items in found.items()}
                                         for layer, found in measured.items()})
        out("liste créée : toutes les violations mesurées y sont admises, à relire ligne par ligne")
    known = load_reference(args.reference, measured)
    new, gone = compare(measured, known)
    if args.write_reference and gone:
        for layer, name, key, _ in gone:
            known[layer][name].remove(key)
        write_reference(args.reference, known)
        out("%d violation(s) disparue(s) retirée(s) de la liste" % len(gone))
        gone = []
    if args.list:
        for layer, found in measured.items():
            for name, items in found.items():
                for key, text in items:
                    out("%s %s [%s] %s" % (layer, name, key, text))
    for layer, name, key, text in new:
        out("NOUVELLE  %s %s — %s" % (layer, name, statements[name]))
        out("          %s   [%s]" % (text, key))
    for layer, name, key, _ in gone:
        out("DISPARUE  %s %s [%s]" % (layer, name, key))
    out("%d violation(s) mesurée(s), %d nouvelle(s), %d disparue(s)" % (
        sum(len(items) for found in measured.values() for items in found.values()), len(new), len(gone)))
    if new:
        out("Corriger le lien, ou ajouter sa clé à la main dans %s et le dire dans la PR."
            % os.path.basename(args.reference))
        return 1
    if gone:
        out("Réduire la liste dans la même PR : python tools/%s --write-reference" % os.path.basename(__file__))
        return 3
    return 0


def main(argv=None, out=print):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--base", help="révision git au lieu de l'arbre de travail")
    parser.add_argument("--reference", default=REFERENCE)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--write-reference", action="store_true", help="retirer de la liste ce qui a disparu")
    parser.add_argument("--create-reference", action="store_true", help="écrire la première liste, si elle est absente")
    args = parser.parse_args(argv)
    try:
        return run(args, out)
    except (Blind, SystemExit, OSError, ValueError, KeyError, csv.Error) as error:
        out("AVEUGLE : %s : %s" % (type(error).__name__, error))
        return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
