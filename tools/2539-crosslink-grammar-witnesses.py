#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Témoins de la grammaire des liens transverses (#2539, grain P24-96) — MESURE, LECTURE SEULE.

    python -I tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851
    python -I tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --format json
    python -I tools/2539-crosslink-grammar-witnesses.py --layer virtues --format json
    python -I tools/2539-crosslink-grammar-witnesses.py --csv <chemin> --query C-LIENS --query S-R
    python -I tools/2539-crosslink-grammar-witnesses.py --self-test

POURQUOI CE FICHIER EXISTE. Le document `docs/taxonomy/2539-grammaire-liens-transverses-<date>.md`
admet une propriété d'un verbe seulement si elle est attestée au moins deux fois, à des endroits
indépendants du CSV, et si l'on sait dire quelle forme prend son témoin. Ce fichier EST cette
forme : chaque requête nommée dans le document est une fonction d'ici, et le compte imprimé dans
le document est la sortie de cette fonction sur le blob que le document nomme. Une lane qui
rejoue les témoins n'a rien à réécrire : elle relance la commande et compare.

Ce n'est PAS le contrôle mécanique (grain séparé, après la fusion du document) : rien ici ne
sort en échec sur une violation, rien n'est branché en CI, aucune cellule n'est écrite.

CE QUE L'INSTRUMENT LIT, et rien d'autre :
  - la couche des sophismes par défaut (`Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv`),
    celle des vertus avec `--layer virtues`, tout autre fichier avec `--csv` ;
  - un blob (`--base <rev>`, par `git show <rev>:<chemin>`, sans passer par l'arbre de travail)
    ou le fichier de l'arbre de travail (défaut). Le sha256 des octets lus est imprimé, ainsi que
    l'oid du blob quand `--base` est donné : un compte se rapporte à un blob, pas à une machine.

SÉMANTIQUE DE LECTURE = celle du résolveur (`CrossLinkResolver.Resolve`) et de l'émetteur OWL
(`OwlGeneratorConfig.CreateOwlDocument`, `crossLinkVerbs`), ligne pour ligne :
  découpe de la cellule sur `;`, rognage de chaque jeton, jetons vides ignorés, cible résolue sur
  la colonne `path` (première occurrence gagnante si doublon), cible non résolue et lien sur soi
  écartés du graphe — et comptés ici, puisqu'ils sont muets là-bas.

  UNE EXCEPTION, DÉCLARÉE : un verbe INTER-JEUX de la couche lue (`INTER_DECK`). Sur le CSV des
  Vertus, `crossLink_Opposes` porte des `pk` de la couche des sophismes, pas des chemins de
  vertus. Ses jetons ne sont ni des liens internes ni des cibles introuvables : ils sont comptés
  à part (`C-INTER`) et les propriétés qui nomment un tel verbe sont « hors mesure » (`A-LOI`).

LES REQUÊTES (ids cités par le document) :
  C-*   la couche        C-LIENS C-FAM C-HIE C-NR C-SOI C-DUP C-INTER (jetons inter-jeux)
  S-*   symétrie         S-R (réciproque au même verbe) S-1 (un seul côté) S-D (paire divergente)
  I-*   inverse          I-VW (retour sous un autre verbe)
  T-*   transitivité     T-2 T-F T-O (chaînes de longueur 2 : toutes, fermées, ouvertes)
  K-*   composition      K-VW (chaînes V puis W) K-VWX (dont l'extrémité est liée par X)
  Y-*   cycles           Y-V (par verbe dirigé) Y-D (union des quatre dirigés)
  N-*   titres           N-V (mêmes titres : copie ou homonyme)
  P-*   paires           P-RES (résidu contredit) P-FRE (ressemblance entre frères)
                         P-ANC (ressemblance ancêtre-descendant) P-SD (deux dirigés, même sens)
                         P-MIX (un symétrique et un dirigé sur la même paire)
  O-*   obstructions     O-BILAN (chaque obstruction : violants sur vérifiés, et sa requête)
  A-*   admission        A-LOI (statut de chaque propriété candidate : admise, file d'attente,
                         réfutée sur la couche, non observable, hors mesure si elle nomme un
                         verbe inter-jeux — la règle est dans `q_lois`)

Condition d'exécution : std-lib seule, hors ligne, aucun artefact. Lecture seule : le fichier
n'ouvre rien en écriture et ne lance `git` que pour `show` et `rev-parse`.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import unicodedata
from collections import defaultdict

VERBS = (
    ("PredatesOn", "précède", False),
    ("Denounces", "dénonce", False),
    ("Leverages", "exploite", False),
    ("Allows", "permet", False),
    ("Opposes", "s’oppose à", True),
    ("Inverts", "inverse", True),
    ("Mirrors", "reflète", True),
    ("IsRelatedTo", "est apparenté à", True),
)
NAMES = [v for v, _, _ in VERBS]
LABEL = {v: lab for v, lab, _ in VERBS}
SYMMETRIC = frozenset(v for v, _, s in VERBS if s)
DIRECTED = frozenset(v for v, _, s in VERBS if not s)
RESEMBLANCE = ("Mirrors", "IsRelatedTo")    # règle #1247 : un lien de frères y répète l'arbre
RESIDUE = "IsRelatedTo"                      # §3.8 du pilote : le résidu honnête
COLUMN = "crossLink_%s"
LAYERS = {
    "fallacies": "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv",
    "virtues": "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv",
}
# Verbes INTER-JEUX, par NOM de fichier de la couche : leurs jetons désignent l'autre jeu, ils ne
# sont jamais résolus sur la colonne `path` de la couche. Dans le CSV des Vertus, `crossLink_Opposes`
# porte des `pk` de la couche des sophismes (« crossLink_Opposes is INTER-deck » ; relation
# « cross-corpus » dont la résolution `pk` → URI de l'autre corpus est différée : ce n'est pas un
# chemin ; le réseau propre aux vertus tient dans Leverages / IsRelatedTo / Allows, en chemins
# taxonomiques : `Entities/Virtue.cs`, `Ontology/VirtueOwlGeneratorConfig.cs`). Le créateur de la
# carte mentale des Vertus n'active pas les liens croisés (`VirtueMindMapDocumentConfig.cs`,
# `CrossLinkTintTable.cs`) et le résolveur comme l'émetteur OWL des liens croisés ne prennent que
# des sophismes (`CrossLinkResolver.Resolve`, `OwlGeneratorConfig.crossLinkVerbs`). Résoudre ces
# jetons sur `path` fabrique deux faux résultats : un lien interne dès qu'un `pk` s'écrit comme un
# chemin de vertu (le `pk` 3 et la vertu « 3 »), une « cible introuvable » pour tous les autres.
# Contre-revue d'ai-01 du 17/12/2026 (#2619). La couche des sophismes n'a aucune entrée.
INTER_DECK = {
    "Argumentum Virtues - Taxonomy.csv": frozenset(("Opposes",)),
}
PATH = re.compile(r"\d+(\.\d+)*\Z")
REPO = re.search(r"^(.*)[\\/]tools[\\/][^\\/]+\Z", __file__)
REPO = (REPO.group(1) if REPO else ".") or "."


# ── la couche ──────────────────────────────────────────────────────────────────────────────

class Layer(object):
    """Une couche résolue : nœuds, liens, anomalies. Aucune écriture."""


def parse(data, interdeck=frozenset()):
    """Octets d'un CSV -> couche résolue, avec la sémantique du résolveur. `interdeck` : les
    verbes de la couche dont les jetons désignent l'AUTRE jeu (`INTER_DECK`) — comptés à part
    (`lay.inter`), jamais résolus sur `path`, jamais comptés introuvables."""
    lay = Layer()
    lay.sha256 = hashlib.sha256(data).hexdigest()
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    fields = reader.fieldnames or []
    absent = [c for c in ["path"] + [COLUMN % v for v in NAMES] if c not in fields]
    if absent:
        raise SystemExit("colonnes absentes de la couche : %s" % ", ".join(absent))
    title = next((c for c in ("text_fr", "title_fr") if c in fields), None)
    desc = next((c for c in ("desc_fr", "description_fr") if c in fields), None)
    card = next((c for c in ("carte", "card") if c in fields), None)
    fam = next((c for c in ("Famille", "family_fr") if c in fields), None)
    nodes, anomalies = {}, []
    rows = list(reader)
    for i, row in enumerate(rows):
        path = row["path"]
        if path in nodes:
            anomalies.append("ligne %d : path %r répété — la première occurrence gagne" % (i + 2, path))
            continue
        nodes[path] = {
            "title": (row.get(title) or "").strip() if title else "",
            "desc": (row.get(desc) or "").strip() if desc else "",
            "card": bool((row.get(card) or "").strip()) if card else False,
            "fam": (row.get(fam) or "").strip() if fam else path.split(".")[0],
        }
        if not PATH.match(path):
            anomalies.append("ligne %d : path %r non standard" % (i + 2, path))
    links, unresolved, selfs, dups, inter = [], [], [], [], []
    for i, row in enumerate(rows):
        src = row["path"]
        for verb in NAMES:
            raw = row[COLUMN % verb]
            if not raw or not raw.strip():
                continue
            if verb in interdeck:
                # Jeton d'une autre couche : on ne le résout PAS, même si son écriture est celle
                # d'un `path` d'ici (le `pk` 3 n'est pas la vertu « 3 »), on ne le compte pas
                # introuvable.
                inter += [(verb, src, x.strip(), i + 2) for x in raw.split(";") if x.strip()]
                continue
            seen = set()
            for token in (x.strip() for x in raw.split(";")):
                if not token:
                    continue
                if token in seen:
                    dups.append((verb, src, token, i + 2))
                    continue                       # la même cible deux fois dans une cellule
                seen.add(token)
                if token not in nodes:
                    unresolved.append((verb, src, token, i + 2))
                elif token == src:
                    selfs.append((verb, src, token, i + 2))
                else:
                    links.append((verb, src, token))
    lay.nodes, lay.links, lay.anomalies = nodes, links, anomalies
    lay.unresolved, lay.selfs, lay.dups = unresolved, selfs, dups
    lay.inter_verbs, lay.inter = frozenset(interdeck), inter
    lay.rel = {v: set((s, t) for vv, s, t in links if vv == v) for v in NAMES}
    return lay


def interdeck_of(args):
    """Verbes inter-jeux de la couche que `args` désigne — par NOM de fichier, jamais par
    supposition sur le contenu : `--layer virtues` et `--csv <chemin>/Argumentum Virtues -
    Taxonomy.csv` lisent la même déclaration ; tout autre fichier n'en a aucune."""
    name = (args.csv or LAYERS[args.layer]).replace("\\", "/").split("/")[-1]
    return INTER_DECK.get(name, frozenset())


def read_bytes(args):
    """Octets mesurés et provenance. `--base` lit le blob ; sinon l'arbre de travail.
    La provenance nomme les verbes inter-jeux déclarés : un compte se rapporte à une lecture."""
    path = args.csv or LAYERS[args.layer]
    declared = sorted(interdeck_of(args))
    if args.base:
        shown = subprocess.run(["git", "show", "%s:%s" % (args.base, path)], cwd=REPO,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if shown.returncode != 0:
            raise SystemExit("git show %s:%s : %s" % (
                args.base, path, shown.stderr.decode("utf-8", "replace").strip()))
        oid = subprocess.run(["git", "rev-parse", "%s:%s" % (args.base, path)], cwd=REPO,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return shown.stdout, {"chemin": path, "source": "git show %s:%s" % (args.base, path),
                              "blob": oid.stdout.decode().strip() if oid.returncode == 0 else "",
                              "inter_jeux": declared}
    return open(path, "rb").read(), {"chemin": path, "source": "arbre de travail", "blob": "",
                                     "inter_jeux": declared}


# ── formes élémentaires ────────────────────────────────────────────────────────────────────

def norm(text):
    return " ".join(unicodedata.normalize("NFC", text or "").casefold().split())


def segs(path):
    return tuple(int(x) for x in path.split(".")) if PATH.match(path) else ()


def sortkey(path):
    s = segs(path)
    return (0 if s else 1, s, path)


def hierarchy(src, tgt):
    """Place relative des deux extrémités dans l'arbre des `path`."""
    a, b = segs(src), segs(tgt)
    if not a or not b:
        return "chemin non standard"
    if a == b:
        return "soi"
    if b[:len(a)] == a:
        return "parent>enfant" if len(b) == len(a) + 1 else "ancêtre>descendant"
    if a[:len(b)] == b:
        return "enfant>parent" if len(a) == len(b) + 1 else "descendant>ancêtre"
    return "frères" if a[:-1] == b[:-1] else "hors hiérarchie"


def item(lay, verb, src, tgt, **extra):
    out = {"verb": verb, "src": src, "src_title": lay.nodes[src]["title"],
           "tgt": tgt, "tgt_title": lay.nodes[tgt]["title"]}
    out.update(extra)
    return out


def closure(lay, verb):
    """Adjacence du verbe TELLE QUE L'OWL L'ASSERTIT : les deux sens pour les quatre symétriques."""
    adj = defaultdict(set)
    for s, t in lay.rel[verb]:
        adj[s].add(t)
        if verb in SYMMETRIC:
            adj[t].add(s)
    return adj


def pairs_of(lay):
    """Paire non ordonnée -> liens stockés qui la joignent (tous verbes, les deux sens)."""
    out = defaultdict(list)
    for verb, s, t in lay.links:
        out[frozenset((s, t))].append((verb, s, t))
    return sorted(out.items(), key=lambda kv: sortkey(min(kv[0], key=sortkey)))


def simple_cycles(edges):
    """Cycles élémentaires du graphe orienté, chacun une fois (départ = plus petit nœud du cycle)."""
    nodes = sorted({x for e in edges for x in e}, key=sortkey)
    rank = {n: i for i, n in enumerate(nodes)}
    out = defaultdict(list)
    for s, t in edges:
        out[s].append(t)
    found = []
    for start in nodes:
        stack = [(start, [start])]
        while stack:
            node, way = stack.pop()
            for nxt in out[node]:
                if nxt == start:
                    found.append(way[:])
                elif rank[nxt] > rank[start] and nxt not in way:
                    stack.append((nxt, way + [nxt]))
    return sorted(found, key=lambda c: (len(c), [segs(x) for x in c]))


def independent(attestations):
    """Existe-t-il deux attestations sans nœud commun ? (exact)"""
    sets = [frozenset(a) for a in attestations]
    return any(sets[i].isdisjoint(sets[j])
               for i in range(len(sets)) for j in range(i + 1, len(sets)))


def places(attestations):
    """(nombre de lieux, approximé) : plus grande famille d'attestations deux à deux sans nœud
    commun. Exact jusqu'à 24 attestations ; glouton au-delà (borne inférieure, dite telle quelle)."""
    sets = [frozenset(a) for a in attestations]
    n = len(sets)
    if n > 24:
        chosen, used = [], set()
        for s in sorted(sets, key=len):
            if s.isdisjoint(used):
                chosen.append(s)
                used |= s
        return len(chosen), True
    conflict = [[j for j in range(n) if j != i and sets[i] & sets[j]] for i in range(n)]
    best = [0]

    def walk(taken, candidates):
        if len(taken) + len(candidates) <= best[0]:
            return
        if not candidates:
            best[0] = max(best[0], len(taken))
            return
        v = candidates[0]
        walk(taken + [v], [c for c in candidates[1:] if c not in conflict[v]])
        walk(taken, candidates[1:])

    walk([], list(range(n)))
    return best[0], False


def uniq_pairs(items):
    """Une paire réciproque = une attestation (deux liens)."""
    seen, out = set(), []
    for it in items:
        key = frozenset((it["src"], it["tgt"]))
        if key not in seen:
            seen.add(key)
            out.append(it)
    return out


# ── les requêtes ───────────────────────────────────────────────────────────────────────────

def q_couche(lay):
    out = {"noeuds": len(lay.nodes), "cartes": sum(1 for n in lay.nodes.values() if n["card"]),
           "par_verbe": {}}
    for v in NAMES:
        rel = sorted(lay.rel[v])
        out["par_verbe"][v] = {
            "liens": len(rel),
            "sources": len({s for s, _ in rel}),
            "source_carte": sum(1 for s, _ in rel if lay.nodes[s]["card"]),
            "cible_carte": sum(1 for _, t in rel if lay.nodes[t]["card"]),
        }
    return out


def q_familles(lay):
    out = {v: defaultdict(int) for v in NAMES}
    for v, s, _ in lay.links:
        out[v][lay.nodes[s]["fam"]] += 1
    return {v: dict(sorted(out[v].items())) for v in NAMES}


def q_hierarchie(lay):
    out = {v: defaultdict(int) for v in NAMES}
    for v, s, t in lay.links:
        out[v][hierarchy(s, t)] += 1
    return {v: dict(out[v]) for v in NAMES}


def q_symetrie(lay):
    recips, onesided, divergent = {}, {}, []
    for v in NAMES:
        recips[v] = [item(lay, v, s, t) for s, t in sorted(lay.rel[v]) if (t, s) in lay.rel[v]]
        if v in SYMMETRIC:
            onesided[v] = [
                item(lay, v, s, t) for s, t in sorted(lay.rel[v])
                if (t, s) not in lay.rel[v]
                and not any((t, s) in lay.rel[w] for w in SYMMETRIC if w != v)]
    for pair, rels in pairs_of(lay):
        sym = sorted({v for v, _, _ in rels if v in SYMMETRIC})
        if len(sym) >= 2:
            a, b = sorted(pair, key=sortkey)
            divergent.append({"pair": [a, b], "verbes": sym,
                              "titres": [lay.nodes[a]["title"], lay.nodes[b]["title"]],
                              "liens": [item(lay, v, s, t) for v, s, t in rels]})
    return {"S-R": recips, "S-1": onesided, "S-D": divergent}


def q_retours(lay):
    """Pour V != W : liens (s -> t) de V dont le retour (t -> s) est stocké sous W."""
    matrix = {}
    for v in NAMES:
        for w in NAMES:
            if w != v:
                hits = [item(lay, v, s, t, retour=w)
                        for s, t in sorted(lay.rel[v]) if (t, s) in lay.rel[w]]
                if hits:
                    matrix["%s/%s" % (v, w)] = hits
    return matrix


def q_transitivite(lay):
    out = {}
    for v in NAMES:
        adj = closure(lay, v)
        chains = []
        for s in sorted(adj, key=sortkey):
            for t in sorted(adj[s], key=sortkey):
                for u in sorted(adj[t], key=sortkey):
                    if u != s and (v not in SYMMETRIC or s < u):
                        chains.append((s, t, u))
        closed = [list(c) for c in chains if c[2] in adj[c[0]]]
        out[v] = {"chaines": len(chains), "fermees": closed, "ouvertes": len(chains) - len(closed)}
    return out


def q_composition(lay):
    adj = {v: closure(lay, v) for v in NAMES}
    chains, laws = {}, {}
    for v in NAMES:
        for w in NAMES:
            n = 0
            # La chaîne est ORIENTÉE de s vers u — même quand v == w est symétrique. La clôture
            # symétrique énumère alors (s, t, u) et son miroir (u, t, s) : deux chaînes, pas une,
            # car le verbe qui la ferme (x) peut être dirigé. « Inverts 1–2–3 » + « Leverages 3→1 »
            # est attesté par 3→2→1 et pas par son miroir 1→2→3 ; dédoublonner sur l'ordre des
            # chemins (s, t, u) > (u, t, s) perdait l'attestation sur la couche réelle (3
            # attestations orientées contre 1 restituée, contre-revue po-2023 du 16/12, #2619).
            for s in sorted(adj[v], key=sortkey):
                for t in sorted(adj[v][s], key=sortkey):
                    for u in sorted(adj[w].get(t, ()), key=sortkey):
                        if u == s:
                            continue
                        n += 1
                        for x in NAMES:
                            if u in adj[x][s]:
                                laws.setdefault((v, w, x), []).append((s, t, u))
            if n:
                chains["%s/%s" % (v, w)] = n
    return chains, {"%s/%s/%s" % k: v for k, v in sorted(laws.items())}


def q_cycles(lay):
    """Cycles d'au moins trois nœuds. Un aller-retour (deux nœuds) sur un verbe dirigé n'est pas
    compté ici : il est déjà mesuré par S-R (même verbe) et I-VW (retour sous un autre verbe)."""
    keep = lambda cycles: [c for c in cycles if len(c) >= 3]
    per = {v: keep(simple_cycles(lay.rel[v])) for v in sorted(DIRECTED)}
    union = keep(simple_cycles(set().union(*[lay.rel[v] for v in DIRECTED])))
    return per, union


def q_titres(lay):
    """Mêmes titres (lecture française : text_fr / desc_fr). Copie = même titre ET même définition
    non vide ; homonyme = même titre, définitions différentes ; indéterminé = même titre, les deux
    définitions vides (l'instrument ne peut pas départager)."""
    out = {}
    for v in NAMES:
        copies, homonyms, unknown = [], [], []
        for s, t in sorted(lay.rel[v]):
            a, b = lay.nodes[s], lay.nodes[t]
            if norm(a["title"]) and norm(a["title"]) == norm(b["title"]):
                da, db = norm(a["desc"]), norm(b["desc"])
                if not da and not db:
                    unknown.append(item(lay, v, s, t))
                elif da == db:
                    copies.append(item(lay, v, s, t))
                else:
                    homonyms.append(item(lay, v, s, t))
        out[v] = {"copie": copies, "homonyme": homonyms, "indéterminé": unknown}
    return out


def q_paires(lay):
    residue, fre, anc, samedir, mixed = [], [], [], [], []
    for pair, rels in pairs_of(lay):
        a, b = sorted(pair, key=sortkey)
        verbs = {v for v, _, _ in rels}
        titles = [lay.nodes[a]["title"], lay.nodes[b]["title"]]
        links = [item(lay, v, s, t) for v, s, t in rels]
        if RESIDUE in verbs and len(verbs) >= 2:
            residue.append({"pair": [a, b], "verbes": sorted(verbs), "titres": titles, "liens": links})
        if verbs & SYMMETRIC and verbs & DIRECTED:
            mixed.append({"pair": [a, b], "verbes": sorted(verbs), "titres": titles, "liens": links})
        for v in RESEMBLANCE:
            for vv, s, t in rels:
                if vv == v:
                    kind = hierarchy(s, t)
                    if kind == "frères":
                        fre.append(item(lay, v, s, t))
                    elif kind != "hors hiérarchie":
                        anc.append(item(lay, v, s, t, hiérarchie=kind))
        for s, t in ((a, b), (b, a)):
            same = sorted({v for v, x, y in rels if x == s and y == t and v in DIRECTED})
            if len(same) >= 2:
                samedir.append({"src": s, "tgt": t, "verbes": same,
                                "titres": [lay.nodes[s]["title"], lay.nodes[t]["title"]]})
    return {"P-RES": residue, "P-FRE": fre, "P-ANC": anc, "P-SD": samedir, "P-MIX": mixed}


def law_verbs(name):
    """Les verbes qu'une propriété candidate nomme, lus sur son id (SYM-v, TR-v, CROISE-v-w, K-v-w-x)."""
    parts = name.split("-")
    return (parts[1],) if parts[0] in ("SYM", "TR") else tuple(parts[1:])


def q_lois(lay, sym, trans, chains, laws):
    """A-LOI : le statut de chaque propriété candidate, par la règle d'admission du document.

        réfutée sur la couche  au moins une exception mesurée : la condition de rétrogradation de
                                la propriété est déjà remplie, elle n'entre pas dans la grammaire
        non observable         ni attestation ni exception : la couche n'offre aucun cas
        admise                 au moins deux attestations sans nœud commun, et zéro exception
        file d'attente         attestée une fois, ou plusieurs fois en un seul lieu, zéro exception
        hors mesure            la propriété nomme un verbe inter-jeux de la couche (`INTER_DECK`) :
                                elle ne dit rien des liens internes, rien n'est mesuré
    """
    inter = lay.inter_verbs
    out = []

    def add(name, statement, attestations, exceptions, retro):
        n, m = len(attestations), len(exceptions)
        status = ("hors mesure" if set(law_verbs(name)) & inter
                  else "réfutée sur la couche" if m else "non observable" if n == 0
                  else "admise" if n >= 2 and independent(attestations) else "file d'attente")
        count, approx = places(attestations)
        out.append({"loi": name, "statut": status, "attestations": n, "lieux": count,
                    "lieux_approx": approx, "exceptions": m, "énoncé": statement,
                    "rétrogradation": retro})

    for v in sorted(SYMMETRIC):
        add("SYM-%s" % v,
            "le retour d’un lien « %s », quand il est stocké, l’est sous « %s »" % (LABEL[v], LABEL[v]),
            [{it["src"], it["tgt"]} for it in uniq_pairs(sym["S-R"][v])],
            [set(it["pair"]) for it in sym["S-D"] if v in it["verbes"]],
            "un retour stocké sous un autre verbe symétrique (S-D)")
    directed = [v for v in NAMES if v in DIRECTED]
    croise = defaultdict(lambda: ([], []))
    for pair, rels in pairs_of(lay):
        by = defaultdict(set)
        for verb, s, t in rels:
            by[verb].add((s, t))
        for i, v in enumerate(directed):
            for w in directed[i + 1:]:
                if any((t, s) in by[w] for s, t in by[v]):
                    croise[(v, w)][0].append(set(pair))
                if any((s, t) in by[w] for s, t in by[v]):
                    croise[(v, w)][1].append(set(pair))
    for (v, w), (attested, broken) in sorted(croise.items()):
        add("CROISE-%s-%s" % (v, w),
            "« %s » et « %s » sur une même paire sont toujours croisés, jamais le même sens" % (
                LABEL[v], LABEL[w]),
            attested, broken, "les deux verbes stockés dans le même sens sur une paire (P-SD)")
    for v in NAMES:
        add("TR-%s" % v, "« %s » est transitif : une chaîne de deux liens a son raccourci" % LABEL[v],
            [set(c) for c in trans[v]["fermees"]], [None] * trans[v]["ouvertes"],
            "une chaîne de deux liens sans son raccourci (T-O)")
    for key, closed in sorted(laws.items()):
        v, w, x = key.split("/")
        add("K-%s" % key.replace("/", "-"),
            "« %s » puis « %s » : l’extrémité est liée par « %s »" % (LABEL[v], LABEL[w], LABEL[x]),
            [set(c) for c in closed], [None] * (chains["%s/%s" % (v, w)] - len(closed)),
            "une chaîne « %s » puis « %s » dont l’extrémité n’est pas liée par « %s »" % (
                LABEL[v], LABEL[w], LABEL[x]))
    return out


def q_obstructions(lay, res):
    """O-BILAN : chaque obstruction du document avec le nombre d'éléments vérifiés et le nombre de
    violants. « Vérifiés » dit contre quoi le zéro est mesuré : un 0 n'est une absence que si
    l'instrument pouvait voir un 1 (le self-test plante un cas par obstruction)."""
    links = len(lay.links)
    tokens = links + len(lay.unresolved) + len(lay.selfs) + len(lay.dups)
    pairs = len(pairs_of(lay))
    nv = res["N-V"]
    # « un lien entre un ancêtre et son descendant » : les quatre liens de la lignée, y compris
    # le pas direct parent>enfant / enfant>parent (contre-revue po-2023, #2619).
    ANCIENNETE = ("parent>enfant", "enfant>parent", "ancêtre>descendant", "descendant>ancêtre")
    anc_all = sum(x.get(k, 0) for x in res["C-HIE"].values() for k in ANCIENNETE)
    rows = [
        ("O-SOI", "un lien d’un nœud vers lui-même", "C-SOI", tokens, len(res["C-SOI"])),
        ("O-NR", "une cible qui ne résout sur aucun `path`", "C-NR", tokens, len(res["C-NR"])),
        ("O-DUP", "la même cible deux fois dans une cellule", "C-DUP", tokens, len(res["C-DUP"])),
        ("O-CYCLE-V", "un cycle d’au moins trois nœuds dans un seul verbe dirigé", "Y-V", links,
         sum(len(c) for c in res["Y-V"].values())),
        ("O-CYCLE-U", "un cycle dans l’union des quatre verbes dirigés", "Y-D", links,
         len(res["Y-D"])),
        ("O-ALT", "un verbe dirigé stocké dans les deux sens sur une même paire", "S-R", links,
         sum(len(res["S-R"][v]) // 2 for v in sorted(DIRECTED))),
        ("O-DIV", "deux verbes symétriques différents sur une même paire", "S-D", pairs,
         len(res["S-D"])),
        ("O-RES", "« est apparenté à » et un autre verbe sur une même paire", "P-RES", pairs,
         len(res["P-RES"])),
        ("O-MIX", "un verbe symétrique et un verbe dirigé sur une même paire", "P-MIX", pairs,
         len(res["P-MIX"])),
        ("O-SD", "deux verbes dirigés dans le même sens sur une même paire", "P-SD", pairs,
         len(res["P-SD"])),
        ("O-FRE", "un verbe de ressemblance entre frères (règle #1247)", "P-FRE", links,
         len(res["P-FRE"])),
        ("O-ANC", "un verbe de ressemblance entre un ancêtre et son descendant", "P-ANC", links,
         len(res["P-ANC"])),
        ("O-ANC-T", "un lien entre un ancêtre et son descendant, tous verbes (mesuré, pas une "
                    "obstruction pour les verbes dirigés)", "C-HIE", links, anc_all),
        ("O-NOM-C", "un lien vers la copie de sa source (même titre, même définition)", "N-V", links,
         sum(len(nv[v]["copie"]) for v in NAMES)),
        ("O-NOM-H", "un lien vers un homonyme (même titre, définitions différentes)", "N-V", links,
         sum(len(nv[v]["homonyme"]) for v in NAMES)),
        ("O-NOM-I", "un lien entre mêmes titres dont les deux définitions sont vides", "N-V", links,
         sum(len(nv[v]["indéterminé"]) for v in NAMES)),
    ]
    return [{"id": i, "énoncé": e, "requête": q, "vérifiés": n, "violants": m}
            for i, e, q, n, m in rows]


def measure(lay):
    sym = q_symetrie(lay)
    retours = q_retours(lay)
    trans = q_transitivite(lay)
    chains, laws = q_composition(lay)
    per_verb, union = q_cycles(lay)
    out = {"C-LIENS": q_couche(lay), "C-FAM": q_familles(lay), "C-HIE": q_hierarchie(lay),
           "C-NR": lay.unresolved, "C-SOI": lay.selfs, "C-DUP": lay.dups,
           "C-INTER": lay.inter,
           "S-R": sym["S-R"], "S-1": sym["S-1"], "S-D": sym["S-D"], "I-VW": retours,
           "T-2": {v: trans[v]["chaines"] for v in NAMES},
           "T-F": {v: trans[v]["fermees"] for v in NAMES},
           "T-O": {v: trans[v]["ouvertes"] for v in NAMES},
           "K-VW": chains, "K-VWX": laws, "Y-V": per_verb, "Y-D": union,
           "N-V": q_titres(lay)}
    out.update(q_paires(lay))
    out["O-BILAN"] = q_obstructions(lay, out)
    out["A-LOI"] = q_lois(lay, sym, trans, chains, laws)
    return out


# ── rendu Markdown ─────────────────────────────────────────────────────────────────────────

def link_text(lay, it):
    return "`%s` (%s) —%s→ `%s` (%s)" % (it["src_title"], it["src"], LABEL[it["verb"]],
                                         it["tgt_title"], it["tgt"])


def pair_text(lay, it):
    return "`%s` (%s) · `%s` (%s) : %s" % (
        it["titres"][0], it["pair"][0] if "pair" in it else it["src"],
        it["titres"][1], it["pair"][1] if "pair" in it else it["tgt"],
        ", ".join(LABEL[v] for v in it["verbes"]))


def render_markdown(lay, prov, res, queries):
    L = ["# Témoins de la grammaire des liens transverses — %s" % prov["source"], ""]
    L.append("sha256 des octets lus : `%s`%s" % (
        lay.sha256[:16], " · blob `%s`" % prov["blob"][:12] if prov["blob"] else ""))
    L.append("")
    total = sum(res["C-LIENS"]["par_verbe"][v]["liens"] for v in NAMES)

    def want(name):
        return not queries or name in queries or name.split("-")[0] in queries

    if (want("C-LIENS") or want("C-FAM") or want("C-HIE") or want("C-NR") or want("C-SOI")
            or want("C-DUP") or want("C-INTER")):
        L += ["## C — la couche", ""]
        L.append("- nœuds **%d** · cartes **%d** · liens résolus **%d** · cibles non résolues **%d** · "
                 "liens sur soi **%d** · cibles répétées **%d** · anomalies de path **%d**" % (
                     res["C-LIENS"]["noeuds"], res["C-LIENS"]["cartes"], total, len(res["C-NR"]),
                     len(res["C-SOI"]), len(res["C-DUP"]), len(lay.anomalies)))
        for v in NAMES:
            p = res["C-LIENS"]["par_verbe"][v]
            if v in lay.inter_verbs:
                L.append("- **%s** (`%s`) : **verbe inter-jeux de cette couche** — %d jeton(s) lu(s), "
                         "tenus hors de la mesure interne, 0 lien résolu, 0 cible comptée introuvable"
                         % (LABEL[v], v, sum(1 for x in res["C-INTER"] if x[0] == v)))
                continue
            L.append("- **%s** (`%s`) : %d liens · %d sources · source carte %d · cible carte %d" % (
                LABEL[v], v, p["liens"], p["sources"], p["source_carte"], p["cible_carte"]))
            if want("C-HIE"):
                L.append("  - hiérarchie des extrémités : " + (
                    " · ".join("%s %d" % (k, n) for k, n in res["C-HIE"][v].items()) or "aucun lien"))
            if want("C-FAM"):
                L.append("  - familles de la source : " + (
                    " · ".join("%s %d" % (k, n) for k, n in res["C-FAM"][v].items()) or "aucun lien"))
        for name, label in (("C-NR", "cibles non résolues"), ("C-SOI", "liens sur soi"),
                            ("C-DUP", "cibles répétées dans une cellule")):
            L.append("- %s : **%d**" % (label, len(res[name])))
            if want(name):
                L += ["  - `%s` %s → `%s` (ligne %d)" % (v, s, t, n) for v, s, t, n in res[name]]
        for v in sorted(lay.inter_verbs):
            tokens = [x for x in res["C-INTER"] if x[0] == v]
            L.append("- jetons inter-jeux `%s` (`C-INTER`), hors mesure interne : **%d** — %d cible(s) "
                     "distincte(s) ; %d ont l’écriture d’un `path` de la couche (aucun lien interne "
                     "créé) ; 0 compté introuvable" % (
                         v, len(tokens), len({t for _, _, t, _ in tokens}),
                         sum(1 for _, _, t, _ in tokens if t in lay.nodes)))
            if want("C-INTER"):
                L += ["  - `%s` → `%s` (ligne %d)" % (s, t, n) for _, s, t, n in tokens]
        L.append("")

    def dump_list(title, hits, text):
        # `extend`, jamais `L += …` : une affectation augmentée ferait de `L` une variable locale
        # de cette fonction — le rapport plantait alors en UnboundLocalError dès qu'une section à
        # liste était rendue (depuis la première tête `7d078385`, vu le 17/12/2026).
        L.append("### %s : **%d**" % (title, len(hits)))
        L.extend("- " + text(it) for it in hits)
        L.append("")

    if want("S-R"):
        L.append("## S-R — réciproque stockée au même verbe")
        L.append("")
        for v in NAMES:
            n = len(uniq_pairs(res["S-R"][v]))
            L.append("- **%s** : %d liens · %d paire(s)" % (LABEL[v], len(res["S-R"][v]), n))
        L.append("")
    if want("S-1"):
        L.append("## S-1 — un seul côté (verbes symétriques)")
        L.append("")
        for v in sorted(SYMMETRIC):
            dump_list(LABEL[v], res["S-1"][v], lambda it: link_text(lay, it))
    if want("S-D"):
        L.append("## S-D — paires portant deux verbes symétriques différents")
        L.append("")
        dump_list("S-D", res["S-D"], lambda it: pair_text(lay, it))
    if want("I-VW"):
        L.append("## I-VW — retour sous un autre verbe")
        L.append("")
        for key, hits in sorted(res["I-VW"].items(), key=lambda kv: (-len(kv[1]), kv[0])):
            dump_list(key, hits,
                      lambda it: link_text(lay, it) + " — retour : %s" % LABEL[it["retour"]])
    if want("T-2") or want("T-F") or want("T-O"):
        L.append("## T — transitivité (chaînes de longueur 2, trois nœuds distincts)")
        L.append("")
        for v in NAMES:
            L.append("- **%s** : chaînes %d · fermées %d · ouvertes %d" % (
                LABEL[v], res["T-2"][v], len(res["T-F"][v]), res["T-O"][v]))
            if want("T-F"):
                L += ["  - fermée : `%s` → `%s` → `%s`" % tuple(c) for c in res["T-F"][v]]
        L.append("")
    if want("K-VW") or want("K-VWX"):
        L.append("## K — composition")
        L.append("")
        L.append("- K-VW (chaînes V puis W) : " + " · ".join(
            "%s %d" % (k, n) for k, n in sorted(res["K-VW"].items())))
        L.append("- K-VWX (chaînes dont l’extrémité est liée par X) : " + " · ".join(
            "%s %d" % (k, len(n)) for k, n in sorted(res["K-VWX"].items())))
        L.append("")
    if want("Y-V") or want("Y-D"):
        L.append("## Y — cycles")
        L.append("")
        for v in sorted(DIRECTED):
            L.append("- **%s** : %d cycle(s)" % (LABEL[v], len(res["Y-V"][v])))
            L += ["  - " + " → ".join("`%s` (%s)" % (lay.nodes[x]["title"], x) for x in c) + " →"
                  for c in res["Y-V"][v]]
        L.append("- union des quatre dirigés : %d cycle(s)" % len(res["Y-D"]))
        L += ["  - " + " → ".join("`%s` (%s)" % (lay.nodes[x]["title"], x) for x in c) + " →"
              for c in res["Y-D"]]
        L.append("")
    if want("N-V"):
        L.append("## N-V — mêmes titres")
        L.append("")
        for v in NAMES:
            c, h, u = (res["N-V"][v][k] for k in ("copie", "homonyme", "indéterminé"))
            L.append("- **%s** : copie %d · homonyme %d · indéterminé %d" % (
                LABEL[v], len(c), len(h), len(u)))
            L += ["  - copie : " + link_text(lay, it) for it in c]
            L += ["  - homonyme : " + link_text(lay, it) for it in h]
            L += ["  - indéterminé : " + link_text(lay, it) for it in u]
        L.append("")
    for name, title in (("P-RES", "P-RES — résidu contredit : « est apparenté à » et un autre verbe "
                                  "sur la même paire"),
                        ("P-MIX", "P-MIX — un symétrique et un dirigé sur la même paire")):
        if want(name):
            L.append("## %s" % title)
            L.append("")
            dump_list(name, res[name], lambda it: pair_text(lay, it))
    if want("P-FRE") or want("P-ANC"):
        L.append("## Ressemblance (reflète, est apparenté à) dans la hiérarchie — règle #1247")
        L.append("")
        dump_list("P-FRE — entre frères", res["P-FRE"], lambda it: link_text(lay, it))
        dump_list("P-ANC — entre ancêtre et descendant", res["P-ANC"],
                  lambda it: link_text(lay, it) + " (%s)" % it["hiérarchie"])
    if want("P-SD"):
        L.append("## P-SD — deux verbes dirigés stockés dans le même sens sur une paire")
        L.append("")
        dump_list("P-SD", res["P-SD"], lambda it: pair_text(lay, it))
    if want("O-BILAN"):
        L.append("## O-BILAN — les obstructions, et contre quoi leur compte est mesuré")
        L.append("")
        L += ["- `%s` : **%d** violant(s) sur %d vérifié(s) — %s (requête %s)" % (
            row["id"], row["violants"], row["vérifiés"], row["énoncé"], row["requête"])
            for row in res["O-BILAN"]]
        L.append("")
    if want("A-LOI"):
        L.append("## A-LOI — statut des propriétés candidates")
        L.append("")
        for law in res["A-LOI"]:
            hors = sorted(set(law_verbs(law["loi"])) & lay.inter_verbs)
            L.append("- `%s` : **%s**%s — attestations %d · lieux %d%s · exceptions %d — %s — "
                     "rétrogradation : %s" % (
                         law["loi"], law["statut"],
                         " (verbe inter-jeux : %s)" % ", ".join("`%s`" % v for v in hors) if hors else "",
                         law["attestations"], law["lieux"],
                         " (borne inférieure)" if law["lieux_approx"] else "", law["exceptions"],
                         law["énoncé"], law["rétrogradation"]))
        L.append("")
    return "\n".join(L) + "\n"


# ── self-test ──────────────────────────────────────────────────────────────────────────────

# Un cas planté par requête, dans un corpus fabriqué : chaque requête doit voir LE cas planté,
# et rendre zéro sur le même corpus sans lien (un 0 n'est une absence que si l'instrument
# pouvait voir un 1).
FIXTURE = [
    ("0", "Racine", "racine"),
    ("1.1", "A1", "a"), ("1.1.1", "B1", "b"), ("1.1.2", "C1", "c"),          # inverse, réciproque
    ("1.2", "D1", "d"), ("2.1", "E1", "e"),                                   # s'oppose à, un seul côté
    ("2.2", "F1", "f"), ("3.1", "G1", "g"),                                   # paire divergente
    ("3.2", "H1", "h"), ("4.1", "I1", "i"),                                   # aller-retour sur exploite
    ("4.2", "J1", "j"), ("5.1", "K1", "k"),                                   # permet / exploite
    ("5.2", "L1", "l"), ("6.1", "M1", "m"), ("6.2", "N1", "n"),               # précède, chaîne fermée
    ("7.1", "O1", "o"), ("7.2", "P1", "p"), ("7.3", "Q1", "q"),               # précède, chaîne ouverte
    ("8.1", "R1", "r"), ("8.2", "S1", "s"), ("8.3", "T1", "t"),               # permet puis permet
    ("9.1", "U1", "u"), ("9.2", "V1", "v"), ("9.3", "W1", "w"),               # cycle de exploite
    ("10.1", "X1", "x"), ("10.2", "Y1", "y"),                                 # aller-retour sur dénonce
    ("11.1", "Idéal", "même définition"),                                  # copie : même titre après
    ("11.2", "IDÉAL", "même définition"),                                 # NFC + casse (E + accent combinant)
    ("12.1", "Homonyme b", "définition a"),                                     # homonyme : même titre après
    ("12.2", "HOMONYME  B", "définition b"),                                    # casse + espace double
    ("13.1", "AA", "aa"), ("30.1", "AB", "ab"),                               # résidu contredit
    ("14.1", "Père", "père"), ("14.1.1", "Fils1", "f1"), ("14.1.2", "Fils2", "f2"),   # frères
    ("15.1", "Aïeul", "aï"), ("15.1.1", "Parent", "pa"), ("15.1.1.1", "Enfant", "en"),   # ancêtre
    ("16.1", "BA", "ba"), ("16.2", "BB", "bb"),                               # même sens, deux dirigés
    ("17.1", "NR", "nr"),                                                     # cible non résolue
    ("18.1", "SOI", "soi"),                                                   # lien sur soi
    ("19.1", "DUP", "dup"), ("19.2", "DUP2", "dup2"),                         # cible répétée
    ("20.1", "ZA", "za"), ("20.2", "ZB", "zb"), ("20.3", "ZC", "zc"),         # 2e lieu indépendant
    ("21.1", "Y1b", "y1b"),                                                   # 2e attestation, nœud partagé
    ("22.1", "IA", "ia"), ("22.2", "IB", "ib"), ("22.3", "IC", "ic"),         # inverse, chaîne ouverte
    ("23.1", "JA", "ja"), ("23.2", "JB", "jb"), ("23.3", "JC", "jc"),         # inverse, triangle
    ("24.1", "KA", "ka"), ("24.2", "KB", "kb"), ("24.3", "KC", "kc"),         # inverse : cycle dirigé, fermé par la clôture
    ("25.1", "LA", "la"), ("25.2", "LB", "lb"), ("25.3", "LC", "lc"),         # exploite puis permet ⇒ précède
    ("27.1", "MA", "ma"), ("27.2", "MB", "mb"), ("27.3", "MC", "mc"),         # dénonce : deux chaînes fermées
    ("27.4", "MD", "md"),                                                     # qui partagent leurs nœuds
    ("28.1.1", "MA1", "ma1"), ("28.2.1", "MA2", "ma2"),                       # reflète, réciproque
    ("29.1.1", "MB1", "mb1"), ("29.2.1", "MB2", "mb2"),                       # reflète : 2e lieu disjoint
    ("32.1.1", "MC1", "mc1"),                                                 # reflète : attestation en un lieu déjà pris
    ("31.1", "NA", "na"), ("31.2", "NB", "nb"),                               # permet / précède croisés : 2e lieu
    ("33.1", "OA", "oa"), ("33.2", "OB", "ob"), ("33.3", "OC", "oc"),         # exploite / précède croisés : un seul lieu
    ("34.1", "Vide", ""), ("34.2", "Vide", ""),                               # même titre, définitions vides
    ("40.1", "PA", "pa"), ("40.1.1", "PB", "pb"),                           # parent>enfant (O-ANC-T)
    ("41.1", "QA", "qa"), ("41.1.1", "QB", "qb"),                           # enfant>parent (O-ANC-T)
    ("42.1", "XA", "xa"), ("43.1", "XB", "xb"), ("44.1", "XC", "xc"),       # deux symétriques distincts
    ("45.1", "YA", "ya"), ("45.2", "YB", "yb"), ("45.3", "YC", "yc"),       # Inverts 1–2–3 + Leverages 3→1
]
CELLS = {
    ("1.1.1", "Inverts"): "1.1.2", ("1.1.2", "Inverts"): "1.1.1",
    ("1.2", "Opposes"): "2.1",
    ("2.2", "Opposes"): "3.1", ("3.1", "IsRelatedTo"): "2.2",
    ("3.2", "Leverages"): "4.1", ("4.1", "Leverages"): "3.2",
    ("4.2", "Allows"): "5.1", ("5.1", "Leverages"): "4.2",
    ("5.2", "PredatesOn"): "6.1;6.2", ("6.1", "PredatesOn"): "6.2",
    ("7.1", "PredatesOn"): "7.2", ("7.2", "PredatesOn"): "7.3",
    ("8.1", "Allows"): "8.2;8.3", ("8.2", "Allows"): "8.3",
    ("9.1", "Leverages"): "9.2", ("9.2", "Leverages"): "9.3", ("9.3", "Leverages"): "9.1",
    ("10.1", "Denounces"): "10.2", ("10.2", "Denounces"): "10.1",
    ("11.1", "Leverages"): " 11.2 ; 11.2 ",
    ("12.1", "Denounces"): "12.2",
    ("13.1", "IsRelatedTo"): "30.1", ("30.1", "Leverages"): "13.1",
    ("14.1.1", "IsRelatedTo"): "14.1.2",
    ("15.1.1.1", "IsRelatedTo"): "15.1",
    ("16.1", "Allows"): "16.2", ("16.1", "Leverages"): "16.2",
    ("17.1", "Leverages"): "99.9",
    ("18.1", "Mirrors"): "18.1",
    ("19.1", "Inverts"): "19.2;19.2",
    ("20.1", "PredatesOn"): "20.2;20.3", ("20.2", "PredatesOn"): "20.3",
    ("21.1", "PredatesOn"): "5.2;6.1",
    ("22.1", "Inverts"): "22.2", ("22.2", "Inverts"): "22.3",
    ("23.1", "Inverts"): "23.2;23.3", ("23.2", "Inverts"): "23.3",
    ("24.1", "Inverts"): "24.2", ("24.2", "Inverts"): "24.3", ("24.3", "Inverts"): "24.1",
    ("25.1", "Leverages"): "25.2", ("25.2", "Allows"): "25.3", ("25.1", "PredatesOn"): "25.3",
    ("27.1", "Denounces"): "27.2;27.3", ("27.2", "Denounces"): "27.3;27.4",
    ("27.3", "Denounces"): "27.4",
    ("28.1.1", "Mirrors"): "28.2.1;32.1.1", ("28.2.1", "Mirrors"): "28.1.1",
    ("29.1.1", "Mirrors"): "29.2.1", ("29.2.1", "Mirrors"): "29.1.1",
    ("32.1.1", "Mirrors"): "28.1.1",
    ("25.3", "PredatesOn"): "25.2",
    ("31.1", "Allows"): "31.2", ("31.2", "PredatesOn"): "31.1",
    ("33.1", "Leverages"): "33.2;33.3", ("33.2", "PredatesOn"): "33.1",
    ("33.3", "PredatesOn"): "33.1",
    ("34.1", "Denounces"): "34.2",
    ("40.1", "Allows"): "40.1.1", ("41.1.1", "Allows"): "41.1",
    ("42.1", "Mirrors"): "43.1", ("43.1", "Inverts"): "44.1",
    # cas voisin (contre-revue po-2023 10:25Z) : 45.1 —Inverts→ 45.2 —Inverts→ 45.3, Leverages 45.3→45.1.
    # Seule la chaîne orientée 45.3→45.2→45.1 est fermée par Leverages ; son miroir 45.1→45.2→45.3 non.
    ("45.1", "Inverts"): "45.2", ("45.2", "Inverts"): "45.3", ("45.3", "Leverages"): "45.1",
}

# La couche des Vertus, dans son dialecte de colonnes. `crossLink_Opposes` y porte des `pk` de la
# couche des sophismes (relation inter-jeux, `INTER_DECK`). Cas réels du blob 0f6c5851, réduits à
# quatre nœuds (réserve d'ai-01 du 17/12, #2619) : la cible `3` est le `pk` d'une ligne de la
# couche des sophismes ET l'écriture du chemin de la vertu racine `3` (sept lignes du blob la
# portent) ; `1407` n'est qu'un `pk`. Deux liens internes véritables restent plantés à côté, dont
# une cible introuvable : l'exclusion ne doit rien enlever que les deux faux résultats.
VFIXTURE = [
    ("1", "Vertu un", "v1"), ("1.1", "Vertu un un", "v11"),
    ("2", "Vertu deux", "v2"), ("3", "Vertu trois", "v3"),
]
VCELLS = {
    ("1", "Opposes"): "3",             # pk 3 des sophismes, aussi chemin de la vertu 3 → AUCUN lien interne
    ("1.1", "Opposes"): "3;1407",      # … dont 1407, qui n'est pas un chemin → PAS une cible introuvable
    ("1.1", "Leverages"): "3",         # lien interne véritable (verbe non inter-jeux) : mesuré
    ("1.1", "IsRelatedTo"): "2;99.9",  # … et cible introuvable véritable : mesurée (O-NR voit encore un 1)
}
VINTER = INTER_DECK.get(LAYERS["virtues"].split("/")[-1], frozenset())


def fixture_bytes(cells):
    """CSV fabriqué : BOM, CRLF, colonnes du dépôt (avec rognage à éprouver sur les titres)."""
    buf = io.StringIO(newline="")
    cols = ["PK", "path", "Famille", "carte", "text_fr", "desc_fr"] + [COLUMN % v for v in NAMES]
    writer = csv.DictWriter(buf, cols, lineterminator="\r\n")
    writer.writeheader()
    for i, (path, title, desc) in enumerate(FIXTURE):
        row = {"PK": str(i), "path": path, "Famille": "F" + path.split(".")[0], "carte": "",
               "text_fr": "  %s  " % title if path == "11.1" else title, "desc_fr": desc}
        for v in NAMES:
            row[COLUMN % v] = cells.get((path, v), "")
        writer.writerow(row)
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def vfixture_bytes(cells):
    """CSV fabriqué dans le dialecte des Vertus : BOM, CRLF, `pk`, `title_fr`, `description_fr`."""
    buf = io.StringIO(newline="")
    cols = ["pk", "path", "depth", "family_fr", "title_fr", "description_fr", "card"] + [
        COLUMN % v for v in NAMES]
    writer = csv.DictWriter(buf, cols, lineterminator="\r\n")
    writer.writeheader()
    for i, (path, title, desc) in enumerate(VFIXTURE):
        row = {"pk": str(i + 1), "path": path, "depth": str(len(path.split("."))),
               "family_fr": "F" + path.split(".")[0], "title_fr": title, "description_fr": desc,
               "card": ""}
        for v in NAMES:
            row[COLUMN % v] = cells.get((path, v), "")
        writer.writerow(row)
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def expected():
    """Attendu, compté à la main sur FIXTURE (chaque ligne : requête -> valeur)."""
    refus, obs = "réfutée sur la couche", "non observable"
    loi = {   # 24 propriétés candidates : 4 SYM, 3 CROISE, 8 TR, 9 K — ni une de plus
        # (statut, attestations, lieux, exceptions)
        "SYM-Inverts": ("file d'attente", 1, 1, 0),                  # 1.1.1 ↔ 1.1.2
        "SYM-IsRelatedTo": (refus, 0, 0, 1),                          # {2.2, 3.1} : s'oppose à + apparenté
        "SYM-Mirrors": ("admise", 3, 2, 0),                           # 3 paires réciproques, 2 lieux
        "SYM-Opposes": (refus, 0, 0, 1),
        "CROISE-PredatesOn-Leverages": ("file d'attente", 2, 1, 0),  # {33.1,33.2} et {33.1,33.3} : un lieu
        "CROISE-PredatesOn-Allows": ("admise", 2, 2, 0),              # {25.2,25.3} et {31.1,31.2}
        "CROISE-Leverages-Allows": (refus, 1, 1, 1),                  # croisé {4.2,5.1} · même sens {16.1,16.2}
        "TR-PredatesOn": (refus, 3, 2, 4),       # fermées : 5.2→6.1→6.2 · 20.1→20.2→20.3 · 21.1→5.2→6.1
        "TR-Denounces": (refus, 2, 1, 2),         # 27.1→27.2→27.3 · 27.2→27.3→27.4 : un seul lieu
        "TR-Leverages": (refus, 0, 0, 3),          # le cycle 9.1→9.2→9.3→9.1 : 3 chaînes ouvertes
        "TR-Allows": ("file d'attente", 1, 1, 0),  # 8.1→8.2→8.3, et 8.1→8.3
        "TR-Opposes": (obs, 0, 0, 0),
        "TR-Inverts": (refus, 6, 2, 2),           # 3 chemins du triangle 23 · 3 du cycle 24 · 22.1→22.2→22.3 ouverte · 45 ouverte
        "TR-Mirrors": (refus, 0, 0, 1),            # 28.2.1→28.1.1→32.1.1 sans raccourci
        "TR-IsRelatedTo": (obs, 0, 0, 0),
        "K-Allows-Allows-Allows": ("file d'attente", 1, 1, 0),
        "K-Denounces-Denounces-Denounces": (refus, 2, 1, 2),
        "K-Inverts-Inverts-Inverts": (refus, 12, 2, 4),   # 12 chaînes orientées (triangle 23, cycle 24) sur 16
        "K-Inverts-Inverts-Leverages": (refus, 1, 1, 15),   # 45.3→45.2→45.1 seule ; miroir non fermé
        "K-Inverts-Leverages-Inverts": ("file d'attente", 1, 1, 0),   # 45.2→45.3→45.1, fermée par Inverts
        "K-Leverages-Allows-PredatesOn": ("file d'attente", 1, 1, 0),   # 25.1→25.2→25.3, et 25.1→25.3
        "K-Leverages-Inverts-Inverts": ("file d'attente", 1, 1, 0),   # 45.3→45.1→45.2, fermée par Inverts
        "K-PredatesOn-PredatesOn-Leverages": (refus, 1, 1, 6),          # 25.1→25.3→25.2, et 25.1→25.2
        "K-PredatesOn-PredatesOn-PredatesOn": (refus, 3, 2, 4),
    }
    bilan = {   # obstruction -> (vérifiés, violants)
        "O-SOI": (77, 1), "O-NR": (77, 1), "O-DUP": (77, 2),
        "O-CYCLE-V": (73, 1), "O-CYCLE-U": (73, 1), "O-ALT": (73, 2),
        "O-DIV": (59, 1), "O-RES": (59, 2), "O-MIX": (59, 1), "O-SD": (59, 1),
        "O-FRE": (73, 1), "O-ANC": (73, 1), "O-ANC-T": (73, 3),
        "O-NOM-C": (73, 1), "O-NOM-H": (73, 1), "O-NOM-I": (73, 1),
    }
    return {
        "noeuds": 86,
        "liens_par_verbe": {"PredatesOn": 15, "Denounces": 9, "Leverages": 13, "Allows": 9,
                            "Opposes": 2, "Inverts": 14, "Mirrors": 7, "IsRelatedTo": 4},
        "C-NR": 1, "C-SOI": 1, "C-DUP": 2, "anomalies": 0,
        "S-R": {"Inverts": 2, "Leverages": 2, "Denounces": 2, "Allows": 0, "Opposes": 0,
                "Mirrors": 6, "IsRelatedTo": 0, "PredatesOn": 0},
        "S-1": {"Opposes": 1, "Inverts": 12, "Mirrors": 1, "IsRelatedTo": 3},
        "S-D": 1, "I-VW": 14, "P-RES": 2, "P-MIX": 1, "P-FRE": 1, "P-ANC": 1, "P-SD": 1,
        "T-2": {"PredatesOn": 7, "Denounces": 4, "Leverages": 3, "Allows": 1, "Opposes": 0,
                "Inverts": 8, "Mirrors": 1, "IsRelatedTo": 0},
        "T-F": {"PredatesOn": 3, "Denounces": 2, "Leverages": 0, "Allows": 1,
                "Inverts": [["23.1", "23.2", "23.3"], ["23.1", "23.3", "23.2"],
                            ["23.2", "23.1", "23.3"], ["24.1", "24.2", "24.3"],
                            ["24.1", "24.3", "24.2"], ["24.2", "24.1", "24.3"]],
                "Mirrors": 0},
        "T-O": {"PredatesOn": 4, "Denounces": 2, "Leverages": 3, "Allows": 0, "Opposes": 0,
                "Inverts": 2, "Mirrors": 1, "IsRelatedTo": 0},
        "K-VW": {"PredatesOn/PredatesOn": 7, "PredatesOn/Leverages": 2,     # 33.2→33.1→33.3, 33.3→33.1→33.2
                 "Denounces/Denounces": 4, "Leverages/Leverages": 3,
                 "Leverages/Allows": 1, "Allows/Allows": 1, "Inverts/Inverts": 16,
                 "Mirrors/Mirrors": 2, "Mirrors/Inverts": 1, "Inverts/Mirrors": 1,
                 "Inverts/Leverages": 1, "Leverages/Inverts": 1},   # 45.2→45.3→45.1 et 45.3→45.1→45.2
        "K-VWX": {"PredatesOn/PredatesOn/PredatesOn": 3, "Allows/Allows/Allows": 1,
                  "PredatesOn/PredatesOn/Leverages": 1, "Denounces/Denounces/Denounces": 2,
                  "Inverts/Inverts/Inverts": 12, "Leverages/Allows/PredatesOn": 1,
                  "Inverts/Inverts/Leverages": 1,    # 45.3→45.2→45.1 : le miroir 45.1→45.2→45.3 ne l'est pas
                  "Inverts/Leverages/Inverts": 1, "Leverages/Inverts/Inverts": 1},
        "Y-V": {"PredatesOn": 0, "Denounces": 0, "Leverages": 1, "Allows": 0}, "Y-D": 1,
        "N-V": {"Leverages": (1, 0, 0), "Denounces": (0, 1, 1), "PredatesOn": (0, 0, 0)},
        "O-BILAN": bilan,
        "A-LOI": loi,
        "vertus": {   # VFIXTURE lu avec la déclaration inter-jeux de son fichier (`Opposes`)
            "liens": [("IsRelatedTo", "1.1", "2"), ("Leverages", "1.1", "3")],
            "C-INTER": [("Opposes", "1", "3", 2), ("Opposes", "1.1", "3", 3),
                        ("Opposes", "1.1", "1407", 3)],
            "C-NR": 1, "C-SOI": 0, "C-DUP": 0, "O-NR": (3, 1),
        },
    }


def leaves(value):
    """Feuilles non vides d'un résultat de requête : un 0 n'est une absence que si l'instrument
    pouvait rendre un 1 (témoin négatif du corpus sans lien, témoin de non-vacuité du planté)."""
    if isinstance(value, dict):
        return sum(leaves(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return sum(leaves(v) for v in value)
    return 0 if value in (0, "", None, False) else 1


SEEING = ("S-R S-1 S-D I-VW P-RES P-MIX P-FRE P-ANC P-SD T-2 T-F K-VW K-VWX Y-V Y-D N-V").split()


def self_test():
    lay = parse(fixture_bytes(CELLS))
    planted, bare, exp = measure(lay), measure(parse(fixture_bytes({}))), expected()
    # Vertus : lue avec la déclaration inter-jeux de son fichier, puis SANS — le second rend les
    # faux résultats que le premier ne doit pas rendre (le témoin pouvait voir un 1).
    vlay = parse(vfixture_bytes(VCELLS), interdeck=VINTER)
    vres = measure(vlay)
    nak = parse(vfixture_bytes(VCELLS))
    nakres = measure(nak)
    vmd = render_markdown(vlay, {"source": "corpus fabriqué Vertus", "blob": ""}, vres, []).splitlines()
    # Le rapport sans filtre se rend en entier : chaque section à liste est atteinte.
    fmd = render_markdown(lay, {"source": "corpus fabriqué", "blob": ""}, planted, []).splitlines()
    got = {
        "noeuds": planted["C-LIENS"]["noeuds"],
        "liens_par_verbe": {v: planted["C-LIENS"]["par_verbe"][v]["liens"] for v in NAMES},
        "C-NR": len(planted["C-NR"]), "C-SOI": len(planted["C-SOI"]), "C-DUP": len(planted["C-DUP"]),
        "anomalies": len(lay.anomalies),
        "S-R": {v: len(planted["S-R"][v]) for v in NAMES},
        "S-1": {v: len(planted["S-1"][v]) for v in sorted(SYMMETRIC)},
        "S-D": len(planted["S-D"]), "I-VW": sum(len(h) for h in planted["I-VW"].values()),
        "P-RES": len(planted["P-RES"]), "P-MIX": len(planted["P-MIX"]),
        "P-FRE": len(planted["P-FRE"]), "P-ANC": len(planted["P-ANC"]), "P-SD": len(planted["P-SD"]),
        "T-2": dict(planted["T-2"]),
        "T-F": {v: (planted["T-F"][v] if isinstance(exp["T-F"][v], list) else len(planted["T-F"][v]))
                for v in exp["T-F"]},
        "T-O": {v: planted["T-O"][v] for v in exp["T-O"]},
        "K-VW": dict(planted["K-VW"]),
        "K-VWX": {k: len(v) for k, v in planted["K-VWX"].items()},
        "Y-V": {v: len(planted["Y-V"][v]) for v in exp["Y-V"]}, "Y-D": len(planted["Y-D"]),
        "N-V": {v: (len(planted["N-V"][v]["copie"]), len(planted["N-V"][v]["homonyme"]),
                    len(planted["N-V"][v]["indéterminé"])) for v in exp["N-V"]},
        "O-BILAN": {row["id"]: (row["vérifiés"], row["violants"]) for row in planted["O-BILAN"]},
        "A-LOI": {law["loi"]: (law["statut"], law["attestations"], law["lieux"], law["exceptions"])
                  for law in planted["A-LOI"]},
        "vertus": {
            "liens": sorted(vlay.links), "C-INTER": [tuple(x) for x in vres["C-INTER"]],
            "C-NR": len(vres["C-NR"]), "C-SOI": len(vres["C-SOI"]), "C-DUP": len(vres["C-DUP"]),
            "O-NR": next((row["vérifiés"], row["violants"]) for row in vres["O-BILAN"]
                         if row["id"] == "O-NR"),
        },
    }
    failures = ["%s : attendu %r · mesuré %r" % (k, exp[k], got[k]) for k in exp if exp[k] != got[k]]
    # Identité, pas seulement compte : le cas vu est bien le cas planté.
    identities = (
        ("S-D", [it["pair"] for it in planted["S-D"]], [["2.2", "3.1"]]),
        ("Y-V Leverages", planted["Y-V"]["Leverages"], [["9.1", "9.2", "9.3"]]),
        ("Y-D", planted["Y-D"], [["9.1", "9.2", "9.3"]]),
        ("N-V copie", [(it["src"], it["tgt"]) for it in planted["N-V"]["Leverages"]["copie"]],
         [("11.1", "11.2")]),
        ("N-V homonyme", [(it["src"], it["tgt"]) for it in planted["N-V"]["Denounces"]["homonyme"]],
         [("12.1", "12.2")]),
        ("N-V indéterminé", [(it["src"], it["tgt"])
                             for it in planted["N-V"]["Denounces"]["indéterminé"]],
         [("34.1", "34.2")]),
        ("P-FRE", [(it["src"], it["tgt"]) for it in planted["P-FRE"]], [("14.1.1", "14.1.2")]),
        ("C-HIE parent>enfant", planted["C-HIE"]["Allows"].get("parent>enfant"), 1),
        ("C-HIE enfant>parent", planted["C-HIE"]["Allows"].get("enfant>parent"), 1),
        ("K-VW deux symétriques distincts",
         (planted["K-VW"].get("Mirrors/Inverts"), planted["K-VW"].get("Inverts/Mirrors")),
         (1, 1)),
        # Le cas voisin : la chaîne fermée par Leverages est le miroir (45.3→45.2→45.1) que le
        # dédoublonnage par ordre des chemins éliminait ; c'est elle qu'il faut restituer.
        ("K-VWX Inverts/Inverts/Leverages (miroir orienté)",
         planted["K-VWX"].get("Inverts/Inverts/Leverages"), [("45.3", "45.2", "45.1")]),
        ("K-VW Inverts/Inverts orientées",
         (planted["K-VW"].get("Inverts/Inverts"), planted["K-VW"].get("Inverts/Leverages"),
          planted["K-VW"].get("Leverages/Inverts")), (16, 1, 1)),
        ("P-ANC", [(it["src"], it["tgt"], it["hiérarchie"]) for it in planted["P-ANC"]],
         [("15.1.1.1", "15.1", "descendant>ancêtre")]),
        ("P-SD", [(it["src"], it["tgt"], it["verbes"]) for it in planted["P-SD"]],
         [("16.1", "16.2", ["Allows", "Leverages"])]),
        ("C-NR", [tuple(x[:3]) for x in planted["C-NR"]], [("Leverages", "17.1", "99.9")]),
        ("C-SOI", [tuple(x[:3]) for x in planted["C-SOI"]], [("Mirrors", "18.1", "18.1")]),
        ("C-DUP", [tuple(x[:3]) for x in planted["C-DUP"]],
         [("Leverages", "11.1", "11.2"), ("Inverts", "19.1", "19.2")]),
        ("A-LOI admise", sorted(l["loi"] for l in planted["A-LOI"] if l["statut"] == "admise"),
         ["CROISE-PredatesOn-Allows", "SYM-Mirrors"]),
        ("A-LOI file d'attente", sorted(l["loi"] for l in planted["A-LOI"]
                                        if l["statut"] == "file d'attente"),
         ["CROISE-PredatesOn-Leverages", "K-Allows-Allows-Allows", "K-Inverts-Leverages-Inverts",
          "K-Leverages-Allows-PredatesOn", "K-Leverages-Inverts-Inverts",
          "SYM-Inverts", "TR-Allows"]),
        ("A-LOI non observable", sorted(l["loi"] for l in planted["A-LOI"]
                                        if l["statut"] == "non observable"),
         ["TR-IsRelatedTo", "TR-Opposes"]),
        ("A-LOI réfutée", sorted(l["loi"] for l in planted["A-LOI"]
                                 if l["statut"] == "réfutée sur la couche"),
         ["CROISE-Leverages-Allows", "K-Denounces-Denounces-Denounces", "K-Inverts-Inverts-Inverts",
          "K-Inverts-Inverts-Leverages",
          "K-PredatesOn-PredatesOn-Leverages", "K-PredatesOn-PredatesOn-PredatesOn",
          "SYM-IsRelatedTo", "SYM-Opposes", "TR-Denounces", "TR-Inverts", "TR-Leverages",
          "TR-Mirrors", "TR-PredatesOn"]),
        # Vertus (réserve d'ai-01 du 17/12) : `Opposes` y est inter-jeux — les deux témoins.
        ("Vertus — un pk qui s’écrit comme un chemin de vertu ne crée aucun lien interne",
         [(s, t) for v, s, t in vlay.links if v == "Opposes"], []),
        ("Vertus — une cible inter-jeux ne compte pas comme introuvable",
         [tuple(x[:3]) for x in vres["C-NR"]], [("IsRelatedTo", "1.1", "99.9")]),
        ("Vertus — même corpus SANS déclaration inter-jeux (le témoin pouvait voir un 1)",
         (sum(1 for v, _, _ in nak.links if v == "Opposes"), sorted(tuple(x[:3]) for x in nakres["C-NR"])),
         (2, [("IsRelatedTo", "1.1", "99.9"), ("Opposes", "1.1", "1407")])),
        ("Vertus — propriétés « hors mesure » : celles qui nomment le verbe inter-jeux, elles seules",
         [l["loi"] for l in vres["A-LOI"] if l["statut"] == "hors mesure"],
         ["SYM-Opposes", "TR-Opposes"]),
        ("Sophismes — aucune propriété « hors mesure » (aucun verbe inter-jeux déclaré)",
         [l["loi"] for l in planted["A-LOI"] if l["statut"] == "hors mesure"], []),
        ("déclaration inter-jeux lue par nom de fichier",
         (tuple(sorted(interdeck_of(argparse.Namespace(csv=None, layer="virtues")))),
          tuple(sorted(interdeck_of(argparse.Namespace(
              csv="ailleurs/Argumentum Virtues - Taxonomy.csv", layer="fallacies")))),
          tuple(sorted(interdeck_of(argparse.Namespace(
              csv="..\\ailleurs\\Argumentum Virtues - Taxonomy.csv", layer="fallacies")))),
          tuple(sorted(interdeck_of(argparse.Namespace(csv=None, layer="fallacies"))))),
         (("Opposes",), ("Opposes",), ("Opposes",), ())),
        # … et le rapport imprimé le dit : c'est lui que lit la lane qui rejoue.
        ("Vertus — rapport : la ligne du verbe inter-jeux",
         [x for x in vmd if x.startswith("- **%s** (`Opposes`)" % LABEL["Opposes"])],
         ["- **%s** (`Opposes`) : **verbe inter-jeux de cette couche** — 3 jeton(s) lu(s), tenus hors "
          "de la mesure interne, 0 lien résolu, 0 cible comptée introuvable" % LABEL["Opposes"]]),
        ("Vertus — rapport : la ligne des jetons inter-jeux",
         [x for x in vmd if x.startswith("- jetons inter-jeux")],
         ["- jetons inter-jeux `Opposes` (`C-INTER`), hors mesure interne : **3** — 2 cible(s) "
          "distincte(s) ; 2 ont l’écriture d’un `path` de la couche (aucun lien interne créé) ; "
          "0 compté introuvable"]),
        ("Vertus — rapport : une propriété « hors mesure » nomme le verbe inter-jeux",
         [x.startswith("- `SYM-Opposes` : **hors mesure** (verbe inter-jeux : `Opposes`) — attestations 0 "
                       "· lieux 0 · exceptions 0")
          for x in vmd if x.startswith("- `SYM-Opposes` : ")], [True]),
        # Le rapport Markdown sans filtre se rend en entier, sections à liste comprises (le 17/12 :
        # il plantait en UnboundLocalError dès la première section à liste).
        ("rapport Markdown sans filtre : les sections se rendent, dans l'ordre",
         [x for x in fmd if x.startswith("## ")],
         ["## C — la couche", "## S-R — réciproque stockée au même verbe",
          "## S-1 — un seul côté (verbes symétriques)",
          "## S-D — paires portant deux verbes symétriques différents",
          "## I-VW — retour sous un autre verbe",
          "## T — transitivité (chaînes de longueur 2, trois nœuds distincts)",
          "## K — composition", "## Y — cycles", "## N-V — mêmes titres",
          "## P-RES — résidu contredit : « est apparenté à » et un autre verbe sur la même paire",
          "## P-MIX — un symétrique et un dirigé sur la même paire",
          "## Ressemblance (reflète, est apparenté à) dans la hiérarchie — règle #1247",
          "## P-SD — deux verbes dirigés stockés dans le même sens sur une paire",
          "## O-BILAN — les obstructions, et contre quoi leur compte est mesuré",
          "## A-LOI — statut des propriétés candidates"]),
    )
    failures += ["%s : attendu %r · mesuré %r" % (n, w, m) for n, m, w in identities if m != w]
    # Chaque ligne de A-LOI et de O-BILAN se recompte depuis la table de requêtes qu'elle cite.
    for law in planted["A-LOI"]:
        name = law["loi"]
        if name.startswith("SYM-"):
            v = name[4:]
            want_att = len(uniq_pairs(planted["S-R"][v]))
            want_exc = sum(1 for it in planted["S-D"] if v in it["verbes"])
            if (law["attestations"], law["exceptions"]) != (want_att, want_exc):
                failures.append("A-LOI %s : %r contredit S-R/S-D (%d, %d)" % (
                    name, (law["attestations"], law["exceptions"]), want_att, want_exc))
        elif name.startswith("TR-"):
            v = name[3:]
            want = (len(planted["T-F"][v]), planted["T-O"][v])
            if (law["attestations"], law["exceptions"]) != want:
                failures.append("A-LOI %s : %r contredit T-F/T-O %r" % (
                    name, (law["attestations"], law["exceptions"]), want))
        elif name.startswith("K-"):
            v, w, x = name[2:].split("-")
            key, vw = "%s/%s/%s" % (v, w, x), "%s/%s" % (v, w)
            want = (len(planted["K-VWX"].get(key, [])), planted["K-VW"].get(vw, 0))
            if (law["attestations"], law["attestations"] + law["exceptions"]) != want:
                failures.append("A-LOI %s : (%d, %d) contredit K-VWX/K-VW %r" % (
                    name, law["attestations"], law["attestations"] + law["exceptions"], want))
        elif name.startswith("CROISE-"):
            _, v, w = name.split("-")
            for key in ("%s/%s" % (v, w), "%s/%s" % (w, v)):
                want_att = len(uniq_pairs(planted["I-VW"].get(key, [])))
                if law["attestations"] != want_att:
                    failures.append("A-LOI %s : %d attestation(s), I-VW %s en porte %d paire(s)" % (
                        name, law["attestations"], key, want_att))
    # Chaque requête voit son cas planté ; le même corpus sans lien lui rend zéro.
    for name in SEEING:
        if not leaves(planted[name]):
            failures.append("corpus planté : %s ne voit rien" % name)
        if leaves(bare[name]):
            failures.append("corpus sans lien : %s rend %d feuille(s)" % (name, leaves(bare[name])))
    if bare["C-LIENS"]["noeuds"] != exp["noeuds"]:
        failures.append("corpus sans lien : %d nœuds lus, %d attendus" % (
            bare["C-LIENS"]["noeuds"], exp["noeuds"]))
    for row in planted["O-BILAN"]:
        if not row["violants"]:
            failures.append("corpus planté : l’obstruction %s ne voit aucun violant" % row["id"])
    for row in bare["O-BILAN"]:
        if row["violants"]:
            failures.append("corpus sans lien : l’obstruction %s compte %d violant(s)" % (
                row["id"], row["violants"]))
    bad = [law["loi"] for law in bare["A-LOI"] if law["statut"] != "non observable"]
    if bad:
        failures.append("corpus sans lien : propriété(s) non « non observable » : %s" % ", ".join(bad))
    for line in failures:
        print("ROUGE  " + line)
    print("self-test %s : %d écart(s) — %d valeurs attendues, %d identités, %d requêtes à double "
          "témoin" % ("ROUGE" if failures else "VERT", len(failures), len(exp), len(identities),
                      len(SEEING)))
    return 1 if failures else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Témoins de la grammaire des liens transverses (lecture seule).")
    parser.add_argument("--base", help="révision git : mesure le blob <rev>:<chemin>")
    parser.add_argument("--csv", help="chemin du CSV (défaut : la couche des sophismes)")
    parser.add_argument("--layer", choices=sorted(LAYERS), default="fallacies")
    parser.add_argument("--query", action="append", default=[], help="limite le rapport Markdown à ces ids")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    data, prov = read_bytes(args)
    lay = parse(data, interdeck=interdeck_of(args))
    res = measure(lay)
    if args.format == "json":
        sys.stdout.write(json.dumps({"provenance": prov, "sha256": lay.sha256, "anomalies": lay.anomalies,
                                     "résultat": res}, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    else:
        sys.stdout.write(render_markdown(lay, prov, res, args.query))
    return 0


if __name__ == "__main__":
    sys.exit(main())
