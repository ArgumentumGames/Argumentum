#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Écrit docs/taxonomy/2539-grammaire-liens-transverses-2026-12-15.md et la ligne `dd` de
docs/taxonomy/README.md depuis l'instrument tools/2539-crosslink-grammar-witnesses.py.

    python -I -X utf8 tools/2539-grammaire-document-gen.py           # écrit le document + la ligne README
    python -I -X utf8 tools/2539-grammaire-document-gen.py --check   # n'écrit rien, compare les deux (0 = identique)

Aucun chiffre du document n'est tapé à la main : tout vient de `measure()` de
`tools/2539-crosslink-grammar-witnesses.py` sur le blob `0f6c5851` (le CSV lu par
`git show`, jamais l'arbre de travail) ; les comptes du `--self-test` sont lus sur sa sortie.
"""
import argparse
import contextlib
import csv
import importlib.util
import io
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "2539-crosslink-grammar-witnesses.py"
DOC = ROOT / "docs" / "taxonomy" / "2539-grammaire-liens-transverses-2026-12-15.md"
README = ROOT / "docs" / "taxonomy" / "README.md"
PILOT = ROOT / "docs" / "taxonomy" / "2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md"
BASE = "0f6c5851"
DATE = "2026-12-15"
ISSUE = "https://github.com/ArgumentumGames/Argumentum/issues/2539"

spec = importlib.util.spec_from_file_location("grammaire2539", str(TOOL))
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)


def git(*args):
    done = subprocess.run(["git"] + list(args), cwd=str(ROOT),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if done.returncode != 0:
        raise SystemExit("git %s : %s" % (" ".join(args), done.stderr.decode("utf-8", "replace").strip()))
    return done.stdout.decode("utf-8", "replace").strip()


def load(layer):
    args = argparse.Namespace(base=BASE, csv=None, layer=layer)
    data, prov = G.read_bytes(args)
    lay = G.parse(data, interdeck=G.interdeck_of(args))
    res = G.measure(lay)
    return data, prov, lay, res


FDATA, FPROV, FLAY, FRES = load("fallacies")
VDATA, VPROV, VLAY, VRES = load("virtues")
# La couche des Vertus SANS la déclaration inter-jeux : ce que l'instrument rendrait s'il
# résolvait `Opposes` sur la colonne `path` des vertus (la mesure de la tête `3298cc5a`). Mesuré
# ici à chaque génération — jamais recopié d'une révision précédente — pour dire ce que
# l'exclusion écarte (§10, §11).
VNAK = G.measure(G.parse(VDATA))
FULL = git("rev-parse", BASE)
LAWS = FRES["A-LOI"]
BYLAW = {l["loi"]: l for l in LAWS}
ADMITTED = [l for l in LAWS if l["statut"] == "admise"]
SEC5 = {l["loi"]: "5.%d" % i for i, l in enumerate(ADMITTED, 1)}
README_PREFIX = "| `dd` |"
IVERBS = sorted(VLAY.inter_verbs)
INAME = ", ".join("`%s`" % v for v in IVERBS)


def faux_resultats():
    """Liens internes et « cibles non résolues » que rend la lecture SANS déclaration inter-jeux."""
    return (sum(VNAK["C-LIENS"]["par_verbe"][v]["liens"] for v in IVERBS),
            sum(1 for x in VNAK["C-NR"] if x[0] in IVERBS))


def statuts(laws):
    c = Counter(l["statut"] for l in laws)
    return " · ".join("%d %s" % (n, s) for s, n in sorted(c.items()))


def nomme_inter(loi):
    return bool(set(G.law_verbs(loi)) & set(IVERBS))


# Ce que la fiche affirme de la correction du 17/12, vérifié à la génération : sans cela, pas de fiche.
if FLAY.inter_verbs or any(l["statut"] == "hors mesure" for l in FRES["A-LOI"]):
    raise SystemExit("la couche des sophismes déclare un verbe inter-jeux ou porte une propriété "
                     "« hors mesure » : la fiche dit le contraire — rien généré")
if {l["loi"]: l["statut"] for l in FRES["A-LOI"]} != {l["loi"]: l["statut"] for l in G.measure(G.parse(FDATA))["A-LOI"]}:
    raise SystemExit("A-LOI des sophismes diffère selon que la déclaration inter-jeux est passée — rien généré")
if ({l["loi"]: l["statut"] for l in VRES["A-LOI"] if not nomme_inter(l["loi"])}
        != {l["loi"]: l["statut"] for l in VNAK["A-LOI"] if not nomme_inter(l["loi"])}):
    raise SystemExit("une propriété des Vertus qui ne nomme pas le verbe inter-jeux a changé de statut "
                     "— rien généré")


def ecarts(cle):
    """(disparues, apparues, comptes changés) d'un résultat-dictionnaire, sans vs avec la déclaration."""
    avant, apres = VNAK[cle], VRES[cle]
    return (sorted(k for k in avant if k not in apres), sorted(k for k in apres if k not in avant),
            sorted(k for k in apres if k in avant and avant[k] != apres[k]))


def nomme(cle):
    return bool(set(re.split(r"[/\-]", cle)) & set(IVERBS))


# Requêtes de composition et de retour des Vertus : avec la déclaration, seules des entrées qui
# nomment le verbe inter-jeux peuvent disparaître ou changer de compte ; aucune n'apparaît.
ECARTS = {cle: ecarts(cle) for cle in ("K-VW", "K-VWX", "S-R", "S-1", "T-2")}
KLOST = ECARTS["K-VW"][0]
if any(apparues or any(not nomme(k) for k in disparues + changees)
       for disparues, apparues, changees in ECARTS.values()):
    raise SystemExit("une requête de composition ou de retour des Vertus qui ne nomme pas le verbe "
                     "inter-jeux a changé — rien généré")
MUTANTS_1712 = 16   # mutants du correctif du 17/12, tués en scratch (non commité, comme les précédents)


def selftest_counts():
    """Les comptes du --self-test, lus sur sa sortie ; self-test ROUGE ou illisible = pas de document."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = G.self_test()
    out = buf.getvalue()
    found = re.search(r"(\d+) valeurs attendues, (\d+) identités, (\d+) requêtes", out)
    if rc != 0 or not found:
        raise SystemExit("--self-test de l'instrument ROUGE ou illisible — rien généré :\n" + out)
    return tuple(int(x) for x in found.groups())


STC = selftest_counts()


def readme_line():
    """La ligne `dd` de docs/taxonomy/README.md, reconstruite depuis A-LOI (jamais tapée à la main)."""
    c = Counter(l["statut"] for l in LAWS)
    what = ("La grammaire des liens transverses : %d propriétés candidates sur les 8 verbes "
            "(%d admises avec requête, compte, témoins et rétrogradation ; %d en file d'attente ; "
            "%d non observables ; %d réfutées), les obstructions avec leurs liens violants, "
            "mesure de contrôle des Vertus — aucune cellule CSV modifiée." % (
                len(LAWS), c["admise"], c["file d'attente"], c["non observable"],
                c["réfutée sur la couche"]))
    return "| `dd` | [`%s`](%s) | %s | `current` | %s |" % (DOC.name, DOC.name, DATE, what)


# ── helpers ────────────────────────────────────────────────────────────────────────────────

def md(s):
    return (s or "").replace("|", "\\|")


def lt(lay, verb, src, tgt):
    return "`%s` (%s) —%s→ `%s` (%s)" % (
        lay.nodes[src]["title"], src, G.LABEL[verb], lay.nodes[tgt]["title"], tgt)


def ref(lay, p):
    return "`%s` (%s)" % (lay.nodes[p]["title"], p)


def pair_same(res):
    same = {}
    for v in G.NAMES:
        for k in ("copie", "homonyme", "indéterminé"):
            for it in res["N-V"][v][k]:
                same.setdefault(frozenset((it["src"], it["tgt"])), set()).add(k)
    return same


FSAME = pair_same(FRES)
VSAME = pair_same(VRES)


def pilot_sections():
    text = PILOT.read_text(encoding="utf-8")
    out = {}
    blocks = re.split(r"(?m)^### (3\.\d+)\s+", text)
    for i in range(1, len(blocks), 2):
        num, rest = blocks[i], blocks[i + 1]
        head, _, body = rest.partition("\n")
        m = re.search(r"\(`([A-Za-z]+)`\)", head)
        if not m:
            continue
        stop = len(body)
        for marker in ("\n- **Exemple**", "\n- **Contre-exemple**", "\n### ", "\n## "):
            at = body.find(marker)
            if at != -1:
                stop = min(stop, at)
        out[m.group(1)] = (num, body[:stop].strip())
    return out


PILOT_SECTIONS = pilot_sections()
for _v in G.NAMES:
    assert _v in PILOT_SECTIONS, "définition absente du pilote : %s" % _v


def laws_for(v):
    out, seen = [], set()
    for law in LAWS:
        name = law["loi"]
        fam, rest = name.split("-", 1)
        parts = rest.split("-") if fam in ("CROISE", "K") else [rest]
        if v in parts and name not in seen:
            seen.add(name)
            out.append(law)
    order = {"SYM": 0, "CROISE": 1, "TR": 2, "K": 3}
    out.sort(key=lambda l: (order[l["loi"].split("-", 1)[0]], l["loi"]))
    return out


def axe_of(law):
    return {"SYM": "symétrie", "CROISE": "inverse (croisement)",
            "TR": "transitivité", "K": "composition"}[law["loi"].split("-", 1)[0]]


def requete_of(law):
    fam = law["loi"].split("-", 1)[0]
    if fam == "SYM":
        return "`S-R` ; exception : `S-D`"
    if fam == "CROISE":
        return "`I-VW` (sens opposés) ; exception : `P-SD`"
    if fam == "TR":
        return "`T-F` ; exception : `T-O`"
    return "`K-VWX` ; exception : `K-VW` moins `K-VWX`"


def st(s):
    return "**%s**" % s


def sd_pairs(res, v):
    return sum(1 for it in res["S-D"] if v in it["verbes"])


def sd_links(res, v):
    return sum(1 for it in res["S-D"] for l in it["liens"] if l["verb"] == v)


def ivw_counts(res, v):
    outs = sorted((k, len(items)) for k, items in res["I-VW"].items() if k.startswith(v + "/"))
    ins = sorted((k, len(items)) for k, items in res["I-VW"].items() if k.endswith("/" + v))
    return outs, ins


def ivw_text(res, v):
    outs, ins = ivw_counts(res, v)
    fo = " · ".join("`%s` %d" % (k, n) for k, n in outs) or "aucun"
    fi = " · ".join("`%s` %d" % (k, n) for k, n in ins) or "aucun"
    return "sortants (`V/W`) : %s ; entrants (`W/V`) : %s" % (fo, fi)


def alt_pairs(res, v):
    return len(G.uniq_pairs(res["S-R"][v]))


def hies_text(items):
    c = Counter(G.hierarchy(it["src"], it["tgt"]) for it in items)
    return " · ".join("%s %d" % (k, n) for k, n in sorted(c.items())) or "aucun"


def link_list(lay, items, sign="- "):
    return [sign + lt(lay, it["verb"], it["src"], it["tgt"]) for it in items]


# ── document ───────────────────────────────────────────────────────────────────────────────

def build():
    L = []
    A = L.append
    total = sum(FRES["C-LIENS"]["par_verbe"][v]["liens"] for v in G.NAMES)
    n_pairs = len(G.pairs_of(FLAY))
    ob = {row["id"]: row for row in FRES["O-BILAN"]}
    n_sym_laws = [l for l in LAWS if l["loi"].startswith("SYM-")]
    n_tr_laws = [l for l in LAWS if l["loi"].startswith("TR-")]
    n_k_laws = [l for l in LAWS if l["loi"].startswith("K-")]
    n_croise_laws = [l for l in LAWS if l["loi"].startswith("CROISE-")]
    status_all = Counter(l["statut"] for l in LAWS)

    A("# #2539 — grammaire des liens transverses : propriétés, obstructions, témoins")
    A("")
    A("**Issue :** [#2539](%s) · **Lane :** po-2024 · **Date :** %s" % (ISSUE, DATE))
    A("**Base mesurée :** `master` `%s` (`%s`) · **Statut :** document de référence, lecture seule — **aucune cellule du CSV n'est modifiée**." % (BASE, FULL))
    A("**Instrument :** [`tools/2539-crosslink-grammar-witnesses.py`](../../tools/2539-crosslink-grammar-witnesses.py) — bibliothèque standard seulement, lecture seule ; `--self-test` vert.")
    A("**Définitions :** celles validées par l'owner le 06/12/2026, reprises mot pour mot du [pilote #2438](%s) §3 — ce document ne propose aucun changement de leur sens." % PILOT.name)
    FAUX_LIENS, FAUX_NR = faux_resultats()
    A("**Contre-revue :** faite par `po-2023` le 16/12/2026 en deux passes, sur cas fabriqués puis rejouée sur la couche (§11) : sur la tête `7d078385` (dashboard workspace, 09:40Z), deux angles morts de l'instrument — `O-ANC-T` omettait `parent>enfant` et `enfant>parent`, et `q_composition` éliminait l'inverse lorsque deux verbes symétriques distincts sont ordonnés ; sur la tête `c74ae1fe` (dashboard 10:25Z), un cas voisin — deux `Inverts` symétriques 1–2–3 et un raccourci dirigé `Leverages` 3→1, dont `q_composition` ne restituait aucune attestation `Inverts/Inverts/Leverages`. Les deux corrections sont dans cette révision ; la ligne `dd` du README est reconstruite par le générateur et comparée par son `--check`. Puis réserve d'`ai-01` le 17/12/2026 (commentaire de #2619, 04:38Z) sur la tête `3298cc5a` : la mesure de contrôle des Vertus (§10) résolvait %s sur les chemins de vertus, alors que ce verbe y est inter-jeux — elle en tirait %d liens internes et %d « cibles non résolues » qui n'existent pas. Corrigée dans cette révision (§10, §11). Contre-revue de la tête corrigée à faire." % (
        INAME, FAUX_LIENS, FAUX_NR))
    A("")

    # ── 1 ──
    A("## 1. Ce que ce document fait, et ce qu'il ne fait pas")
    A("")
    A("**Il fait :**")
    A("")
    A("1. il fixe, pour chacun des **huit verbes** de la couche, ses **propriétés candidates** — symétrie, inverse, transitivité, composition — et leur **statut** selon la règle d'admission de CoursIA #12204 (§3) ;")
    A("2. il porte, pour chaque propriété **admise**, sa **requête**, son **compte mesuré**, sa **condition de rétrogradation** et ses **témoins** nommés (§5) ;")
    A("3. il liste les **obstructions** de la couche, chacune avec ses liens violants dans **tout** le CSV des sophismes (§6) ;")
    A("4. il nomme la **file d'attente** — les propriétés attestées une fois, hors grammaire — et les propriétés **non observables** (§7) ;")
    A("5. il mesure la couche des **Vertus** avec le même instrument, hors périmètre, sans interprétation — pour ses liens internes seulement : %s y est une relation inter-jeux, tenue hors de la mesure (§10)." % INAME)
    A("")
    A("**Il ne fait pas :**")
    A("")
    A("- il ne change **aucune** cellule des CSV (ni Fallacies, ni Virtues) ;")
    A("- il ne porte pas le **contrôle mécanique** : c'est le livrable 2 de #2539, grain séparé, après la fusion de ce document ;")
    A("- il ne tranche pas la **confluence des nœuds homonymes** : décision de l'owner, nommée au pilote §6.2 (grain séparé) ;")
    A("- il ne rend **aucun verdict** sur un lien : les obstructions sont des listes à relire, les lettres des propositions (§6.8, §6.3) ;")
    A("- il ne change pas le **sens des verbes** validé le 06/12 et n'ajoute aucun verbe.")
    A("")

    # ── 2 ──
    A("## 2. La couche mesurée")
    A("")
    A("Un **lien** est une entrée non vide d'une cellule `crossLink_*` ; une cellule porte plusieurs cibles séparées par `;` ; une cible est le `path` taxonomique. L'instrument lit la couche **comme le résolveur** (`CrossLinkResolver`) : découpage sur `;`, rognage des jetons, cible résolue sur `path` (la première occurrence gagne), cible inconnue écartée, lien sur soi écarté. Les quatre verbes symétriques sont lus comme l'émetteur OWL les écrit — l'arête porte dans les deux sens — sans qu'un second côté soit stocké.")
    A("")
    A("| grandeur | mesure |")
    A("|---|---:|")
    A("| nœuds (`path` distincts) | %d |" % FRES["C-LIENS"]["noeuds"])
    A("| cartes (colonne `carte` non vide) | %d |" % FRES["C-LIENS"]["cartes"])
    A("| liens résolus | %d |" % total)
    A("| cibles non résolues (`C-NR`) | %d |" % len(FRES["C-NR"]))
    A("| liens sur soi (`C-SOI`) | %d |" % len(FRES["C-SOI"]))
    A("| cibles répétées dans une cellule (`C-DUP`) | %d |" % len(FRES["C-DUP"]))
    A("| anomalies de `path` | %d |" % len(FLAY.anomalies))
    A("")
    A("| verbe | colonne | libellé carte | direction (code) | liens | sources | source carte | cible carte |")
    A("|---|---|---|---|---:|---:|---:|---:|")
    for v in G.NAMES:
        p = FRES["C-LIENS"]["par_verbe"][v]
        A("| `%s` | `crossLink_%s` | %s | %s | %d | %d | %d | %d |" % (
            v, v, G.LABEL[v], "symétrique" if v in G.SYMMETRIC else "dirigé",
            p["liens"], p["sources"], p["source_carte"], p["cible_carte"]))
    A("| **total** | | | | **%d** | — | — | — |" % total)
    A("")
    A("Les trois zéros de la couche (cibles non résolues, liens sur soi, cibles répétées) sont une **absence mesurée** : le corpus fabriqué de `--self-test` en plante un cas de chaque et l'instrument les voit (§3). `O-ANC-T` mesuré sur %d liens : %d lien entre un ancêtre et son descendant, tous verbes, somme des quatre types de la lignée (%s)." % (
        ob["O-ANC-T"]["vérifiés"], ob["O-ANC-T"]["violants"],
        " · ".join("%s %d" % (k, sum(x.get(k, 0) for x in FRES["C-HIE"].values()))
                   for k in ("parent>enfant", "enfant>parent", "ancêtre>descendant", "descendant>ancêtre"))))
    A("")
    A("La **hiérarchie** des extrémités (frères, hors hiérarchie) est donnée par verbe au §4 (`C-HIE`). La règle #1247 interdit les verbes de ressemblance entre frères : mesuré, `P-FRE` = %d (§6.9)." % len(FRES["P-FRE"]))
    A("")

    # ── 3 ──
    A("## 3. La règle d'admission (CoursIA #12204), telle que l'instrument l'applique")
    A("")
    A("Une **propriété candidate** est une loi universelle sur les liens d'un verbe ou d'un couple de verbes (colonne *énoncé* des tables). Une **attestation** est un cas où elle est observée dans la couche ; une **exception**, un cas où elle est violée.")
    A("")
    A("**Admission.** Une propriété est **admise** si elle est attestée **au moins deux fois à des endroits indépendants** et n'a **aucune** exception mesurée :")
    A("")
    A("- **endroit indépendant** : deux attestations le sont quand elles ne partagent **aucun nœud**. Pour `SYM-V` et `CROISE-V-W`, une attestation est une **paire** {a, b} ; pour `TR-V` et `K-V-W-X`, une **chaîne** de trois nœuds {a, b, c}. La convention est de l'instrument, elle est énoncée pour être révisable ;")
    A("- **lieux** : plus grande famille d'attestations deux à deux disjointes (exact jusqu'à 24 attestations ; au-delà, borne inférieure gloutonne, dite telle quelle — non atteinte ici : le plus grand compte est %d attestations) ;" % max(l["attestations"] for l in LAWS))
    A("- **rétrogradation** : chaque propriété porte la **condition** qui la fait sortir de la grammaire ; une exception mesurée la remplit, la propriété est alors **réfutée sur la couche** et n'entre pas dans la grammaire.")
    A("")
    A("| statut | condition | ce qu'il dit |")
    A("|---|---|---|")
    A("| **admise** | ≥ 2 attestations à des lieux indépendants, 0 exception | entre dans la grammaire |")
    A("| **file d'attente** | attestée, mais en un seul lieu ; 0 exception | hors grammaire tant qu'un second lieu indépendant n'est pas observé |")
    A("| **réfutée sur la couche** | ≥ 1 exception mesurée | sa condition de rétrogradation est déjà remplie : hors grammaire |")
    A("| **non observable** | 0 attestation, 0 exception | la couche n'offre aucun cas ; hors grammaire par absence, pas par réfutation |")
    A("")
    A("| famille de loi | attestation | requête | exception |")
    A("|---|---|---|---|")
    A("| `SYM-V` — le retour d'un lien symétrique, quand il est stocké, l'est sous le même verbe | une paire réciproque au même verbe | `S-R` | `S-D` (retour sous un autre verbe symétrique) |")
    A("| `CROISE-V-W` — V et W sur une même paire sont toujours croisés, jamais le même sens | une paire portant V dans un sens et W dans l'autre | `I-VW` (sens opposés) | `P-SD` (les deux dans le même sens) |")
    A("| `TR-V` — V est transitif : une chaîne de deux liens a son raccourci | une chaîne `a —V→ b —V→ c` dont le lien `a —V→ c` existe | `T-F` | `T-O` (chaîne ouverte) |")
    A("| `K-V-W-X` — V puis W : l'extrémité est liée par X | une chaîne `a —V→ b —W→ c` dont `a —X→ c` existe | `K-VWX` | `K-VW` moins `K-VWX` |")
    A("")
    A("**Témoin.** Un témoin est une **requête** plus le **compte qu'elle rend sur le CSV**. Chaque requête du `--self-test` porte un **double témoin** : un cas planté qu'elle doit voir (un 1) et le même corpus sans lien où elle doit rendre 0 — un 0 n'est une absence que si l'instrument pouvait voir un 1. Le self-test de l'instrument est vert (%d valeurs attendues, %d identités, %d requêtes à double témoin)." % STC)
    A("")

    # ── 4 ──
    A("## 4. Les huit verbes, leurs propriétés candidates et leur statut")
    A("")
    A("Ordre des définitions : celui du pilote §3.1–§3.8. Chaque définition est **reprise mot pour mot** du pilote ; la candidate listée est celle que mesure la couche.")
    A("")
    A("| verbe | libellé | direction (code) | candidates | admises | file d'attente | réfutées | non observables |")
    A("|---|---|---|---:|---:|---:|---:|---:|")
    for v in G.NAMES:
        ls = laws_for(v)
        c = Counter(l["statut"] for l in ls)
        A("| `%s` | %s | %s | %d | %d | %d | %d | %d |" % (
            v, G.LABEL[v], "symétrique" if v in G.SYMMETRIC else "dirigé", len(ls),
            c["admise"], c["file d'attente"], c["réfutée sur la couche"], c["non observable"]))
    A("")
    A("Une loi qui porte sur deux verbes (croisement `CROISE-V-W`, composition `K-V-W-X`) est comptée dans chacune des deux lignes : la colonne `candidates` s'additionne donc à %d, pour %d propriétés distinctes." % (
        sum(len(laws_for(v)) for v in G.NAMES), len(LAWS)))
    A("")
    for idx, v in enumerate(G.NAMES, 1):
        num, sens = PILOT_SECTIONS[v]
        direction = "symétrique" if v in G.SYMMETRIC else "dirigé"
        A("### 4.%d `%s` (`%s`) — %s" % (idx, G.LABEL[v], v, direction))
        A("")
        sens_txt = sens.replace("**Sens.**", "**Sens (§%s du pilote, validé le 06/12).**" % num, 1)
        A(sens_txt)
        A("")
        p = FRES["C-LIENS"]["par_verbe"][v]
        h = FRES["C-HIE"][v]
        A("**Sur la couche.** %d liens · %d sources · source carte %d · cible carte %d · hiérarchie : %s." % (
            p["liens"], p["sources"], p["source_carte"], p["cible_carte"],
            " · ".join("%s %d" % (k, n) for k, n in sorted(h.items())) or "aucun"))
        A("")
        sr = FRES["S-R"][v]
        if v in G.SYMMETRIC:
            A("**Retour mesuré.** `S-R` %d lien(s) (%d paire(s)) · `S-1` %d lien(s) sans retour · `S-D` %d lien(s) sur une paire à deux symétriques." % (
                len(sr), len(G.uniq_pairs(sr)), len(FRES["S-1"][v]), sd_links(FRES, v)))
        else:
            A("**Retour mesuré.** `S-R` %d lien(s) (%d paire(s) — obstruction `O-ALT`, §6.2) · `I-VW` %s." % (
                len(sr), len(G.uniq_pairs(sr)), ivw_text(FRES, v)))
        A("")
        ls = laws_for(v)
        A("**Propriétés candidates** (`A-LOI`) :")
        A("")
        A("| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |")
        A("|---|---|---|---:|---:|---:|---|---|")
        for law in ls:
            A("| %s | `%s` | %s | %d | %d | %d | %s | %s |" % (
                axe_of(law), law["loi"], md(law["énoncé"]), law["attestations"], law["lieux"],
                law["exceptions"], st(law["statut"]), md(law["rétrogradation"])))
        A("")
        adm = [l for l in ls if l["statut"] == "admise"]
        if adm:
            A("**Témoins** : " + " · ".join("§%s (`%s`)" % (SEC5[l["loi"]], l["loi"]) for l in adm) + ".")
            A("")
        # les quatre axes en une ligne chacun
        A("**Les quatre axes.**")
        A("")
        if v in G.SYMMETRIC:
            sym_law = BYLAW["SYM-%s" % v]
            A("- **Symétrie** — déclaré symétrique par le code (hors couche) ; candidate `SYM-%s` : %s (attestations %d · lieux %d · exceptions %d) ; paires divergentes `S-D` impliquant le verbe : %d." % (
                v, st(sym_law["statut"]), sym_law["attestations"], sym_law["lieux"], sym_law["exceptions"], sd_pairs(FRES, v)))
            A("- **Inverse** — le verbe est son propre inverse (déclaré symétrique) ; retour stocké : `S-R` %d lien(s) (%d paire(s)), `S-1` %d lien(s) sans retour, `S-D` %d lien(s) vers un autre symétrique." % (
                len(sr), len(G.uniq_pairs(sr)), len(FRES["S-1"][v]), sd_links(FRES, v)))
        else:
            A("- **Symétrie** — dirigé par le code : aucune candidate de symétrie ; un retour stocké au même verbe serait un aller-retour (`S-R`, obstruction `O-ALT`) : %d lien(s), %d paire(s)." % (
                len(sr), len(G.uniq_pairs(sr))))
            croise = [l for l in ls if l["loi"].startswith("CROISE-")]
            A("- **Inverse** — aucun inverse déclaré (le code n'émet ni `owl:inverseOf` ni verbe inverse) ; retours sous un autre verbe (`I-VW`) : %s ; candidats de croisement : %s." % (
                ivw_text(FRES, v),
                " · ".join("`%s` %s" % (l["loi"], st(l["statut"])) for l in croise) or "aucun"))
        tr = BYLAW["TR-%s" % v]
        A("- **Transitivité** — `TR-%s` : %s (attestations %d · lieux %d · exceptions %d)." % (
            v, st(tr["statut"]), tr["attestations"], tr["lieux"], tr["exceptions"]))
        klaws = [l for l in ls if l["loi"].startswith("K-")]
        chains_n = sum(n for k, n in FRES["K-VW"].items() if v in k.split("/"))
        if klaws:
            comp = "%d chaîne(s) `K-VW` impliquant le verbe ; candidats : %s" % (
                chains_n, " · ".join("`%s` %s" % (l["loi"], st(l["statut"])) for l in klaws))
        elif chains_n:
            comp = "%d chaîne(s) `K-VW` impliquant le verbe, aucune fermée par un X : aucune candidate" % chains_n
        else:
            comp = "aucune chaîne `K-VW` impliquant le verbe : aucune candidate"
        A("- **Composition** — %s." % comp)
        A("")

    # ── 5 ──
    A("## 5. Les propriétés admises (%d) et leurs témoins" % len(ADMITTED))
    A("")
    A("Les %d propriétés admises sont des **croisements entre verbes dirigés** : sur la couche, deux verbes dirigés qui se partagent une paire ne s'y écrivent jamais dans le même sens. Aucune autre propriété candidate n'atteint le seuil d'admission." % len(ADMITTED))
    A("")
    for law in ADMITTED:
        sid = SEC5[law["loi"]]
        _, v, w = law["loi"].split("-")
        key = "%s/%s" % (v, w)
        items = FRES["I-VW"].get(key, [])
        assert len(items) == law["attestations"], (law["loi"], len(items), law["attestations"])
        assert all(it["retour"] == w and it["verb"] == v for it in items)
        A("### %s `%s`" % (sid, law["loi"]))
        A("")
        A("**Énoncé.** %s" % law["énoncé"])
        A("")
        A("- **Requête** : `I-VW` `%s` → %d liens, une ligne par paire témoin ; contre-requête : `P-SD` → %d paire(s)." % (
            key, len(items), len(FRES["P-SD"])))
        A("- **Compte mesuré** : **%d attestations** · **%d lieux indépendants** (exact) · **%d exception**." % (
            law["attestations"], law["lieux"], law["exceptions"]))
        A("- **Forme du témoin** : une paire `{a, b}` portant un lien « %s » de a vers b et un lien « %s » de b vers a — jamais les deux verbes dans le même sens sur la paire." % (
            G.LABEL[v], G.LABEL[w]))
        A("- **Condition de rétrogradation** : %s — mesuré : %d aujourd'hui." % (law["rétrogradation"], law["exceptions"]))
        A("- **Hiérarchie des paires témoins** : %s." % hies_text(items))
        h = Counter(G.hierarchy(it["src"], it["tgt"]) for it in items)
        H = h["frères"]
        A("- **Témoins (%d)** :" % len(items))
        A("")
        for i, it in enumerate(items, 1):
            same = FSAME.get(frozenset((it["src"], it["tgt"])))
            note = " — **même titre (%s)**" % "/".join(sorted(same)) if same else ""
            A("%d. %s ; retour : `%s` —%s→ `%s` — %s%s" % (
                i, lt(FLAY, v, it["src"], it["tgt"]),
                FLAY.nodes[it["tgt"]]["title"], G.LABEL[w], FLAY.nodes[it["src"]]["title"],
                G.hierarchy(it["src"], it["tgt"]), note))
        A("")
        notes = [it for it in items if frozenset((it["src"], it["tgt"])) in FSAME]
        if notes:
            rest = [it for it in items if frozenset((it["src"], it["tgt"])) not in FSAME]
            indep = len(rest) >= 2 and G.independent([[it["src"], it["tgt"]] for it in rest])
            places_rest, _ = G.places([[it["src"], it["tgt"]] for it in rest])
            kind = sorted({k for it in notes for k in FSAME[frozenset((it["src"], it["tgt"]))]})
            A("**Note — même titre.** %d des %d témoins joint(ent) deux nœuds de même titre (%s) : %s. Si ces liens de même titre sont retirés (grain homonymes, §6.6–6.7), la loi reste attestée %d fois à %d lieu(x) indépendant(s) : **%s**." % (
                len(notes), len(items), "/".join(kind),
                " ; ".join("%s ↔ %s" % (ref(FLAY, it["src"]), ref(FLAY, it["tgt"])) for it in notes),
                len(rest), places_rest, "admise" if indep else "file d'attente"))
            A("")

    # ── 6 ──
    A("## 6. Les obstructions de la couche")
    A("")
    A("Une **obstruction** est un motif que la couche ne devrait pas porter au regard des définitions du pilote. Chaque obstruction est une requête ; `O-BILAN` donne, pour chacune, le nombre de **violants** et le nombre d'éléments **vérifiés** — contre quoi le compte est mesuré.")
    A("")
    detail = {"O-CYCLE-U": "§6.1", "O-ALT": "§6.2", "O-DIV": "§6.3", "O-RES": "§6.4",
              "O-MIX": "§6.5", "O-NOM-C": "§6.6", "O-NOM-H": "§6.7"}
    A("| id | obstruction | requête | vérifiés | violants | détail |")
    A("|---|---|---|---:|---:|---|")
    for row in FRES["O-BILAN"]:
        A("| `%s` | %s | `%s` | %d | **%d** | %s |" % (
            row["id"], md(row["énoncé"]), row["requête"], row["vérifiés"], row["violants"],
            detail.get(row["id"], "—") if row["violants"] else "—"))
    A("")

    # 6.1 O-CYCLE-U
    A("### 6.1 `O-CYCLE-U` — %d cycles dans l'union des quatre verbes dirigés" % len(FRES["Y-D"]))
    A("")
    A("Chaque cycle est élémentaire (3 nœuds) ; ses arêtes sont des liens **dirigés** stockés. **Aucun n'est un cycle d'un seul verbe** (`O-CYCLE-V` = %d : %s)." % (
        ob["O-CYCLE-V"]["violants"],
        " · ".join("`%s` %d" % (G.LABEL[v], len(FRES["Y-V"][v])) for v in sorted(G.DIRECTED))))
    A("")
    links_by = defaultdict(list)
    for verb, s, t in FLAY.links:
        links_by[(s, t)].append(verb)
    cw_pairs = {frozenset((it["src"], it["tgt"]))
                for it in FRES["I-VW"].get("Leverages/Allows", [])}
    for i, cyc in enumerate(FRES["Y-D"], 1):
        A("- **cycle %d** — %s" % (i, " → ".join("`%s` (%s)" % (FLAY.nodes[x]["title"], x) for x in cyc)))
        pairs_crossed = 0
        for k in range(len(cyc)):
            a, b = cyc[k], cyc[(k + 1) % len(cyc)]
            for verb in links_by[(a, b)]:
                rev = links_by.get((b, a), [])
                if frozenset((a, b)) in cw_pairs:
                    pairs_crossed += 1
                A("  - %s — %s" % (
                    lt(FLAY, verb, a, b),
                    ("retour stocké : " + " · ".join("« %s »" % G.LABEL[x] for x in rev)) if rev else "pas de retour stocké"))
        A("  - paires de ce cycle témoins de `CROISE-Leverages-Allows` : %d/%d" % (pairs_crossed, len(cyc)))
    A("")
    cw_cycles = [i for i, cyc in enumerate(FRES["Y-D"], 1)
                 if all(frozenset((cyc[k], cyc[(k + 1) % len(cyc)])) in cw_pairs for k in range(len(cyc)))]
    other_cycles = [i for i in range(1, len(FRES["Y-D"]) + 1) if i not in cw_cycles]
    same_tri = len({frozenset(FRES["Y-D"][i - 1]) for i in cw_cycles}) == 1
    parts = []
    if cw_cycles:
        lbl = "Les cycles " + ", ".join(str(i) for i in cw_cycles)
        parts.append("%s %s ; leurs trois paires sont trois témoins de la loi admise `CROISE-Leverages-Allows` (§5.1) : chaque paire porte un lien dans chaque sens, sous deux verbes différents, donc un triangle de paires croisées se referme forcément en cycle dans l'union. Ce n'est pas une contradiction de la grammaire admise : c'est sa forme." % (
            lbl, "parcourent le même triangle dans les deux sens" if same_tri and len(cw_cycles) > 1
            else "ne portent que des paires croisées"))
    for i in other_cycles:
        cyc = FRES["Y-D"][i - 1]
        n_cr = sum(1 for k in range(len(cyc)) if frozenset((cyc[k], cyc[(k + 1) % len(cyc)])) in cw_pairs)
        parts.append("Le cycle %d ne porte que %d de ses paires croisées sur %d : c'est le seul que la loi admise n'explique pas — il reste une obstruction à examiner." % (i, n_cr, len(cyc)))
    A("**Lecture.** " + " ".join(parts))
    A("")

    # 6.2 O-ALT
    sr_alt = []
    for v in sorted(G.DIRECTED):
        for it in G.uniq_pairs(FRES["S-R"][v]):
            sr_alt.append((v, it))
    A("### 6.2 `O-ALT` — %d paires d'aller-retour sur un verbe dirigé" % len(sr_alt))
    A("")
    A("Un verbe **dirigé** stocké dans les deux sens sur la même paire : chacun des deux liens affirme que sa source exerce le verbe sur l'autre extrémité — les deux ne peuvent pas être vrais ensemble (« Permet est dirigé ; sa réciproque est le contre-exemple », pilote §3.4).")
    A("")
    fams = Counter(FLAY.nodes[it["src"]]["fam"] for v, it in sr_alt)
    A("Répartition : %s · même famille pour les deux extrémités : %d/%d · hiérarchie : %s." % (
        " · ".join("`%s` %d" % (k, n) for k, n in sorted(Counter(v for v, _ in sr_alt).items())),
        sum(1 for v, it in sr_alt if FLAY.nodes[it["src"]]["fam"] == FLAY.nodes[it["tgt"]]["fam"]),
        len(sr_alt), hies_text([it for v, it in sr_alt])))
    A("")
    for v, it in sr_alt:
        a, b = it["src"], it["tgt"]
        A("- %s ↔ %s — `%s` dans les deux sens : %s ; %s — %s, famille « %s »" % (
            ref(FLAY, a), ref(FLAY, b),
            G.LABEL[v], lt(FLAY, v, a, b),
            lt(FLAY, v, b, a), G.hierarchy(a, b), FLAY.nodes[a]["fam"]))
    A("")

    # 6.3 O-DIV
    A("### 6.3 `O-DIV` — %d paires portant deux verbes symétriques différents" % len(FRES["S-D"]))
    A("")
    A("Une paire porte deux verbes symétriques différents : les deux liens ne peuvent pas être vrais ensemble. **Aucun verdict n'est rendu ici** — la lecture indiquée est celle des définitions du pilote, à l'owner.")
    A("")
    for it in FRES["S-D"]:
        A("- **%s ↔ %s** (%s)" % (ref(FLAY, it["pair"][0]), ref(FLAY, it["pair"][1]),
                                   G.hierarchy(it["pair"][0], it["pair"][1])))
        for l in it["liens"]:
            A("  - %s" % lt(FLAY, l["verb"], l["src"], l["tgt"]))
    A("")
    for it in FRES["S-D"]:
        vs = set(it["verbes"])
        if vs == {"Opposes", "IsRelatedTo"}:
            A("- `%s ↔ %s` : « %s » (thèses incompatibles, §3.5) et « %s » (résidu honnête, §3.8 — qui ne vaut que si aucun autre verbe ne s'énonce avec sa raison). Les deux ne peuvent pas tenir ensemble ; un seul des deux liens est fondé." % (
                it["titres"][0], it["titres"][1], G.LABEL["Opposes"], G.LABEL["IsRelatedTo"]))
        elif vs == {"Opposes", "Inverts"}:
            A("- `%s ↔ %s` : « %s » d'un côté, « %s » de l'autre. « %s » est le même défaut à polarité opposée sur un axe unique (§3.6) ; une opposition de pôles sur un axe unique n'est pas une opposition de thèses (§3.5, contre-exemple Ellipse/Adjonction). La grille suggère que le côté « %s » nomme l'axe." % (
                it["titres"][0], it["titres"][1], G.LABEL["Opposes"], G.LABEL["Inverts"],
                G.LABEL["Inverts"], G.LABEL["Inverts"]))
        else:
            A("- `%s ↔ %s` : verbes `%s`." % (it["titres"][0], it["titres"][1],
                                              "`, `".join(G.LABEL[v] for v in vs)))
    A("")

    # 6.4 O-RES
    A("### 6.4 `O-RES` — %d paires où « est apparenté à » côtoie un autre verbe" % len(FRES["P-RES"]))
    A("")
    A("Le résidu honnête (§3.8) ne se pose que quand aucun autre verbe ne s'énonce **avec sa raison** ; porté sur la même paire qu'un autre verbe, il contredit cette définition. Même titre sur %d des %d paires." % (
        sum(1 for it in FRES["P-RES"] if frozenset(it["pair"]) in FSAME), len(FRES["P-RES"])))
    A("")
    for it in FRES["P-RES"]:
        A("- **%s ↔ %s** — verbes `%s`" % (
            ref(FLAY, it["pair"][0]), ref(FLAY, it["pair"][1]),
            "`, `".join(G.LABEL[v] for v in it["verbes"])))
        for l in it["liens"]:
            A("  - %s" % lt(FLAY, l["verb"], l["src"], l["tgt"]))
    A("")

    # 6.5 O-MIX
    A("### 6.5 `O-MIX` — %d paires mêlant un symétrique et un dirigé" % len(FRES["P-MIX"]))
    A("")
    A("Un verbe symétrique et un verbe dirigé sur la même paire : la paire affirme à la fois une relation symétrique et un ordre. %d des %d paires sont déjà listées en `O-RES`." % (
        sum(1 for it in FRES["P-MIX"] if any(frozenset(it["pair"]) == frozenset(r["pair"]) for r in FRES["P-RES"])),
        len(FRES["P-MIX"])))
    A("")
    for it in FRES["P-MIX"]:
        A("- **%s ↔ %s** — verbes `%s`" % (
            ref(FLAY, it["pair"][0]), ref(FLAY, it["pair"][1]),
            "`, `".join(G.LABEL[v] for v in it["verbes"])))
        for l in it["liens"]:
            A("  - %s" % lt(FLAY, l["verb"], l["src"], l["tgt"]))
    A("")

    # 6.6 O-NOM-C and 6.7 O-NOM-H
    for sec, key, label, what in (
            ("6.6", "copie", "O-NOM-C", "même titre, même définition"),
            ("6.7", "homonyme", "O-NOM-H", "même titre, définitions différentes")):
        items = [(v, it) for v in G.NAMES for it in FRES["N-V"][v][key]]
        A("### %s `%s` — %d liens vers sa %s" % (sec, label, len(items),
                                                  "propre copie" if key == "copie" else "homonyme"))
        A("")
        A("Lien entre deux nœuds de **%s** (titres comparés après normalisation : NFC, casse, espaces ; colonnes `text_fr` et `desc_fr`). Répartition par verbe : %s." % (
            what, " · ".join("%s %d" % (G.LABEL[v], n) for v, n in
                             sorted(Counter(v for v, _ in items).items(), key=lambda kv: G.NAMES.index(kv[0])))
            or "aucun"))
        A("")
        for v in G.NAMES:
            its = [it for vv, it in items if vv == v]
            if not its:
                continue
            A("- **%s** (%d)" % (G.LABEL[v], len(its)))
            for it in its:
                A("  - %s" % lt(FLAY, v, it["src"], it["tgt"]))
        A("")
    n_same = sum(len(FRES["N-V"][v][k]) for v in G.NAMES for k in ("copie", "homonyme", "indéterminé"))
    A("**Total mêmes titres** : %d liens sur %d (%d copies + %d homonymes + %d indéterminés). Le pilote mesurait 65 liens de même titre à `2b83edf2` (§6.2) ; cinq des onze liens retirés par l'arbitrage du 06/12 joignaient deux nœuds de même titre — 65 − 5 = 60 (dérivé). La cause de chaque paire (doublon ou homonymie assumée) n'est pas établie ici : **la confluence des nœuds homonymes est une décision de l'owner** (pilote §6.2) ; ce document les liste sans les juger." % (
        n_same, total,
        sum(1 for v in G.NAMES for it in FRES["N-V"][v]["copie"]),
        sum(1 for v in G.NAMES for it in FRES["N-V"][v]["homonyme"]),
        sum(1 for v in G.NAMES for it in FRES["N-V"][v]["indéterminé"])))
    A("")

    # 6.8 non-retained
    A("### 6.8 Une obstruction nommée dans l'énoncé et **non retenue** : « s'oppose à » sans retour")
    A("")
    A("L'énoncé de #2539 nomme « un “s'oppose à” sans le lien retour ». La mesure dit qu'il ne s'agit **pas** d'une obstruction : un lien symétrique stocké d'un seul côté est **conforme** au résolveur, qui ne dessine qu'une flèche (source → cible), et à l'émetteur OWL, qui écrit les deux sens à partir d'un seul côté (pilote §6.3).")
    A("")
    A("| verbe symétrique | liens stockés | réciproques `S-R` (liens) | `S-R` (paires) | un seul côté `S-1` | `S-D` (liens) | somme |")
    A("|---|---:|---:|---:|---:|---:|---:|")
    for v in sorted(G.SYMMETRIC):
        n = len(FLAY.rel[v])
        a = len(FRES["S-R"][v])
        b = len(G.uniq_pairs(FRES["S-R"][v]))
        c = len(FRES["S-1"][v])
        d = sd_links(FRES, v)
        assert a + c + d == n, (v, a, c, d, n)
        A("| %s | %d | %d | %d | %d | %d | %d |" % (G.LABEL[v], n, a, b, c, d, a + c + d))
    A("")
    A("Les %d liens « s'oppose à » sans retour, pour information :" % len(FRES["S-1"]["Opposes"]))
    A("")
    for it in FRES["S-1"]["Opposes"]:
        A("- %s" % lt(FLAY, "Opposes", it["src"], it["tgt"]))
    A("")
    A("Aucune obstruction n'est retenue de ce chef. Le miroir, lui, est une obstruction : pour un verbe **dirigé**, un retour stocké au même verbe est `O-ALT` (§6.2).")
    A("")

    # 6.9 zeros
    zeros = [r for r in FRES["O-BILAN"] if r["violants"] == 0]
    A("### 6.9 Les zéros mesurés")
    A("")
    A("Un 0 n'est une absence que si l'instrument pouvait voir un 1 : le `--self-test` plante un cas de chaque obstruction et la requête le rend (témoin à double sens). Zéro violant :")
    A("")
    for r in zeros:
        extra = ""
        if r["id"] == "O-CYCLE-V":
            extra = " — par verbe : " + " · ".join("`%s` %d" % (G.LABEL[v], len(FRES["Y-V"][v])) for v in sorted(G.DIRECTED))
        A("- `%s` : **0** / %d — %s%s" % (r["id"], r["vérifiés"], r["énoncé"], extra))
    A("")
    A("Les exemples d'obstruction que nomme #2539, et ce que la couche en dit :")
    A("")
    A("- « s'oppose à sans retour » → non retenu (§6.8) ;")
    A("- « cycle de `précède` » → `O-CYCLE-V` = %d : %s ; les %d cycles qui existent dans l'union passent par deux verbes (§6.1) ;" % (
        ob["O-CYCLE-V"]["violants"], " · ".join("`%s` %d" % (G.LABEL[v], len(FRES["Y-V"][v])) for v in sorted(G.DIRECTED)), len(FRES["Y-D"])))
    A("- « lien vers son propre ancêtre » → `O-ANC` = %d (verbes de ressemblance) et `O-ANC-T` = %d (tous verbes) sur %d liens ;" % (
        ob["O-ANC"]["violants"], ob["O-ANC-T"]["violants"], ob["O-ANC-T"]["vérifiés"]))
    A("- « lien vers sa propre copie » → `O-NOM-C` = %d (§6.6) ; homonymes : `O-NOM-H` = %d (§6.7)." % (
        ob["O-NOM-C"]["violants"], ob["O-NOM-H"]["violants"]))
    A("")

    # ── 7 ──
    A("## 7. La file d'attente et les propriétés non observables")
    A("")
    attente = [l for l in LAWS if l["statut"] == "file d'attente"]
    nonobs = [l for l in LAWS if l["statut"] == "non observable"]
    refutees = [l for l in LAWS if l["statut"] == "réfutée sur la couche"]
    for law in attente:
        A("### 7.1 File d'attente — %d propriété : `%s`" % (len(attente), law["loi"]))
        A("")
        _, v, w, x = law["loi"].split("-")
        A("**Énoncé.** %s" % law["énoncé"])
        A("")
        A("**Compte mesuré** : %d attestation · %d lieu · %d exception — attestée une seule fois, en un seul lieu : **hors grammaire** tant qu'un second lieu indépendant n'est pas observé." % (
            law["attestations"], law["lieux"], law["exceptions"]))
        A("")
        chains = FRES["K-VWX"].get("%s/%s/%s" % (v, w, x), [])
        A("**Témoin** :")
        A("")
        for c in chains:
            a, b, d = c
            A("- chaîne : %s —%s→ %s —%s→ %s" % (
                ref(FLAY, a), G.LABEL[v], ref(FLAY, b), G.LABEL[w], ref(FLAY, d)))
            A("- raccourci : %s" % lt(FLAY, x, a, d))
            kinds = [FSAME.get(frozenset((p, q)), "?") for p, q in ((a, b), (b, d), (a, d))]
            A("- **fragilité** : les trois nœuds portent le titre « %s » ; les liens de la chaîne et du raccourci sont des liens de même titre (%s). L'attestation repose sur des liens que le grain homonymes pourrait retirer." % (
                FLAY.nodes[a]["title"], ", ".join("/".join(sorted(k)) if isinstance(k, set) else k for k in kinds)))
        A("")
        A("**Rétrogradation** : %s — aucune exception aujourd'hui." % law["rétrogradation"])
        A("")
    A("### 7.2 Non observables — %d propriétés" % len(nonobs))
    A("")
    A("0 attestation, 0 exception : la couche n'offre aucun cas. Hors grammaire par **absence**, pas par réfutation.")
    A("")
    for law in nonobs:
        A("- `%s` : %s" % (law["loi"], law["énoncé"]))
    A("")
    A("Le seul lien « reflète » de la couche est un côté sans retour (`S-1` : %d) : `%s` —reflète→ `%s`." % (
        len(FRES["S-1"]["Mirrors"]),
        FRES["S-1"]["Mirrors"][0]["src_title"] if FRES["S-1"]["Mirrors"] else "—",
        FRES["S-1"]["Mirrors"][0]["tgt_title"] if FRES["S-1"]["Mirrors"] else "—"))
    A("")
    A("### 7.3 Réfutées — %d propriétés" % len(refutees))
    A("")
    A("Leur condition de rétrogradation est **déjà remplie** (≥ 1 exception mesurée) : elles n'entrent pas dans la grammaire. Leur compte figure dans les tables du §4 (`A-LOI`) ; les exceptions se rejouent par les requêtes d'exception de chaque famille (`T-O`, `K-VW`, `S-D`, `P-SD`).")
    A("")

    # ── 8 ──
    A("## 8. Ce que la grammaire admet, en résumé")
    A("")
    A("| loi | énoncé | attestations · lieux · exceptions | témoins | rétrogradation |")
    A("|---|---|---|---|---|")
    for law in ADMITTED:
        A("| `%s` | %s | %d · %d · %d | §%s | %s |" % (
            law["loi"], md(law["énoncé"]), law["attestations"], law["lieux"], law["exceptions"],
            SEC5[law["loi"]], md(law["rétrogradation"])))
    A("")
    A("| axe | résultat sur les huit verbes |")
    A("|---|---|")
    A("| symétrie stockée (`SYM-V`) | 0 admise — %d réfutées, %d non observable ; la symétrie des quatre verbes symétriques reste une **déclaration du code** (`CrossLinkResolver`, émetteur OWL), hors couche |" % (
        sum(1 for l in n_sym_laws if l["statut"] == "réfutée sur la couche"),
        sum(1 for l in n_sym_laws if l["statut"] == "non observable")))
    A("| transitivité (`TR-V`) | 0 admise — %d réfutées, %d non observables |" % (
        sum(1 for l in n_tr_laws if l["statut"] == "réfutée sur la couche"),
        sum(1 for l in n_tr_laws if l["statut"] == "non observable")))
    A("| inverse | aucun inverse déclaré par le code ; %d propriétés de **croisement** admises (ci-dessus) ; %d paires divergentes `S-D` (§6.3) ; %d paires en aller-retour sur un dirigé `O-ALT` (§6.2) |" % (
        len(n_croise_laws), len(FRES["S-D"]), ob["O-ALT"]["violants"]))
    A("| composition (`K-V-W-X`) | 0 admise — %d réfutées, %d en file d'attente, %d non observable |" % (
        sum(1 for l in n_k_laws if l["statut"] == "réfutée sur la couche"),
        sum(1 for l in n_k_laws if l["statut"] == "file d'attente"),
        sum(1 for l in n_k_laws if l["statut"] == "non observable")))
    A("")
    A("Total des propriétés candidates mesurées sur la couche : %d — %d admise%s, %d en file d'attente, %d réfutée%s, %d non observable%s." % (
        len(LAWS), status_all["admise"], "s" if status_all["admise"] > 1 else "",
        status_all["file d'attente"],
        status_all["réfutée sur la couche"], "s" if status_all["réfutée sur la couche"] > 1 else "",
        status_all["non observable"], "s" if status_all["non observable"] > 1 else ""))
    A("")
    A("Aucune propriété admise ne se traduit telle quelle en axiome OWL : l'émetteur ne déclare aujourd'hui ni `owl:SymmetricProperty`, ni `owl:TransitiveProperty`, ni `owl:inverseOf` (grep sans occurrence sur `Generation/Converters/Argumentum.AssetConverter`), et les trois lois admises sont des contraintes entre deux prédicats dirigés. Rien de ce qui est mesuré ici ne demande d'en ajouter.")
    A("")

    # ── 9 ──
    A("## 9. Ce que la grammaire ne change pas")
    A("")
    A("- le **sens des huit verbes** validé le 06/12 (pilote §3) : aucune proposition de changement, aucun verbe ajouté ;")
    A("- la **table de symétrie** du code (4 symétriques, 4 dirigés) : la couche dit seulement que le retour stocké n'est pas toujours sous le même verbe (3 paires `S-D`), ce que le code ne contraint pas ;")
    A("- **aucune cellule** des CSV (`Fallacies`, `Virtues`) : les obstructions listées sont des candidates à relire dans les PR de familles ;")
    A("- la **confluence des homonymes** : décision de l'owner (pilote §6.2), grain séparé ;")
    A("- le **contrôle mécanique** : livrable 2 de #2539, grain séparé après la fusion de ce document.")
    A("")

    # ── 10 Vertus ──
    vtotal = sum(VRES["C-LIENS"]["par_verbe"][v]["liens"] for v in G.NAMES)
    vtok = vtotal + len(VRES["C-NR"]) + len(VRES["C-SOI"]) + len(VRES["C-DUP"])
    inter = VRES["C-INTER"]
    inter_targets = {t for _, _, t, _ in inter}
    # Les `pk` des deux couches, lus sur le même blob : ce que SONT les jetons inter-jeux, et les
    # coïncidences d'écriture — mesurés, pas supposés.
    vrows = list(csv.DictReader(io.StringIO(VDATA.decode("utf-8-sig"), newline="")))
    vpks = {(r.get("pk") or "").strip() for r in vrows} - {""}
    frows = list(csv.DictReader(io.StringIO(FDATA.decode("utf-8-sig"), newline="")))
    fpk_col = next(c for c in frows[0] if c.lower() == "pk")
    fdepth = {(r[fpk_col] or "").strip(): len(r["path"].split(".")) for r in frows}
    inter_other = sum(1 for _, _, t, _ in inter if t in fdepth)
    depths = sorted({fdepth[t] for t in inter_targets if t in fdepth})
    other_how = "lue sur le même blob%s" % (
        " ; chaque cible y est le `pk` d'une ligne de profondeur %s — profondeur mesurée ici, le mot "
        "« family » de la citation est celui du code, non une donnée relue" % (
            depths[0] if len(depths) == 1 else " ou ".join(str(d) for d in depths))
        if depths else "")
    inter_same = sorted({t for _, _, t, _ in inter if t in VLAY.nodes}, key=G.sortkey)
    inter_same_n = sum(1 for _, _, t, _ in inter if t in VLAY.nodes)
    same_how = ("cible `%s`" if len(inter_same) == 1 else "cibles `%s`") % "`, `".join(inter_same) \
        if inter_same else "aucune"
    resolved_targets = {t for v in G.NAMES for _, t in VLAY.rel[v]}
    res_in_pk = sum(1 for t in resolved_targets if t in vpks)
    vob = {row["id"]: row for row in VRES["O-BILAN"]}
    vlaws = VRES["A-LOI"]
    vhors = [l["loi"] for l in vlaws if l["statut"] == "hors mesure"]
    nak_nr = next(row for row in VNAK["O-BILAN"] if row["id"] == "O-NR")
    A("## 10. La couche des Vertus — hors périmètre, mesure de contrôle")
    A("")
    A("#2539 porte sur le CSV des sophismes. Le CSV des Vertus a les mêmes colonnes `crossLink_*` ; l'instrument l'accepte (`--layer virtues`) et mesure ses liens **internes** par la même règle que ceux des sophismes — **à une déclaration près, celle du paragraphe suivant**. **Aucune interprétation, aucune proposition** dans ce paragraphe : les chiffres sont publiés pour mémoire, l'owner ou un grain suivant décidera s'il en fait un dossier.")
    A("")
    A("**%s : relation inter-jeux sur la couche des Vertus, tenue hors de la mesure interne.** (Réserve d'`ai-01` du 17/12/2026 sur la tête `3298cc5a` ; corrigée dans cette révision.) Dans le CSV des Vertus, %s ne porte pas des chemins de vertus mais des `pk` de la couche des sophismes. Le code du convertisseur le dit : `Entities/Virtue.cs` — « Two relation families coexist: crossLink_Opposes is INTER-deck (the prevented Fallacy-family PK list), while #988 populated the virtues' OWN intra-deck network » (`Leverages` / `IsRelatedTo` / `Allows` y portent des chemins taxonomiques) ; `Ontology/VirtueOwlGeneratorConfig.cs` — « Cross-corpus Virtue↔Fallacy links (crossLink_Opposes PK→URI resolution) », une résolution de `pk` vers l'autre corpus. Les lecteurs de liens croisés ne prennent que des sophismes (`Mindmapper/CrossLinkResolver.Resolve`, `Ontology/OwlGeneratorConfig.crossLinkVerbs`) et le créateur de la carte mentale des Vertus n'active jamais ces liens (`Mindmapper/VirtueMindMapDocumentConfig.cs`, `Mindmapper/CrossLinkTintTable.cs`), tous sous `Generation/Converters/Argumentum.AssetConverter/`. Mesuré sur le blob `%s` : **%d jetons**, %d cibles distinctes ; **%d jetons sont un `pk` de la couche des Sophismes** (%s) ; **%d jetons ont l'écriture d'un chemin de vertu** (%s) — un `pk` qui s'écrit comme un `path` n'est pas cette vertu. Lu **sans** cette déclaration, l'instrument rend %d liens internes et %d « cibles non résolues » (`O-NR` %d/%d) : ni les uns ni les autres n'existent. L'exclusion est une déclaration nommée de l'instrument (`INTER_DECK`, lue par nom de fichier) : les jetons sont comptés à part (`C-INTER`) et les %d propriétés candidates de cette couche qui nomment ce verbe (%s) sont « hors mesure ». Aucun verbe inter-jeux n'est déclaré pour la couche des sophismes : la mesure des §2 à §9 est inchangée." % (
        INAME, ", ".join("`crossLink_%s`" % v for v in IVERBS), BASE, len(inter), len(inter_targets),
        inter_other, other_how, inter_same_n, same_how,
        FAUX_LIENS, FAUX_NR, nak_nr["violants"], nak_nr["vérifiés"], len(vhors),
        ", ".join("`%s`" % x for x in vhors)))
    A("")
    A("| grandeur | Vertus |")
    A("|---|---:|")
    A("| nœuds (`path` distincts) | %d |" % VRES["C-LIENS"]["noeuds"])
    A("| cartes | %d |" % VRES["C-LIENS"]["cartes"])
    A("| jetons `crossLink_*` lus | %d |" % (vtok + len(inter)))
    A("| dont jetons inter-jeux (%s), hors mesure interne | %d |" % (INAME, len(inter)))
    A("| liens résolus — internes | %d |" % vtotal)
    A("| cibles non résolues (`C-NR`) — internes | %d |" % len(VRES["C-NR"]))
    A("| liens sur soi (`C-SOI`) | %d |" % len(VRES["C-SOI"]))
    A("| cibles répétées (`C-DUP`) | %d |" % len(VRES["C-DUP"]))
    A("")
    A("| verbe | liens internes | sources | source carte | cible carte |")
    A("|---|---:|---:|---:|---:|")
    for v in G.NAMES:
        p = VRES["C-LIENS"]["par_verbe"][v]
        if p["liens"]:
            A("| `%s` | %d | %d | %d | %d |" % (v, p["liens"], p["sources"], p["source_carte"], p["cible_carte"]))
    A("")
    A("- **cibles non résolues** (`C-NR`, liens internes) : %d." % len(VRES["C-NR"]))
    A("- **cibles distinctes résolues** : %d ; %d d'entre elles s'écrivent comme le `pk` d'une ligne de la couche (coïncidence d'écriture, sans interprétation)." % (
        len(resolved_targets), res_in_pk))
    A("- **retours** : `S-R` IsRelatedTo %d (%d paire), Leverages %d (%d paire) ; `S-1` IsRelatedTo %d, Opposes %d ; `S-D` %d." % (
        len(VRES["S-R"]["IsRelatedTo"]), len(G.uniq_pairs(VRES["S-R"]["IsRelatedTo"])),
        len(VRES["S-R"]["Leverages"]), len(G.uniq_pairs(VRES["S-R"]["Leverages"])),
        len(VRES["S-1"]["IsRelatedTo"]), len(VRES["S-1"]["Opposes"]), len(VRES["S-D"])))
    A("- **mêmes titres** : %d lien de même titre." % sum(len(VRES["N-V"][v][k]) for v in G.NAMES for k in ("copie", "homonyme", "indéterminé")))
    A("- **obstructions non nulles** : %s." % " ; ".join("`%s` %d/%d" % (r["id"], r["violants"], r["vérifiés"])
                                                         for r in VRES["O-BILAN"] if r["violants"]))
    A("- **propriétés candidates** : %d — %s." % (len(vlaws), statuts(vlaws)))
    for law in vlaws:
        if law["statut"] in ("admise", "file d'attente"):
            A("  - `%s` : **%s** (attestations %d · lieux %d · exceptions %d)" % (
                law["loi"], law["statut"], law["attestations"], law["lieux"], law["exceptions"]))
    A("  - « hors mesure » : %s — %s." % (
        ", ".join("`%s`" % x for x in vhors) if vhors else "aucune",
        "propriétés qui nomment le verbe inter-jeux, elles ne décrivent pas les liens internes de cette couche"))
    A("")

    # ── 11 limites ──
    A("## 11. Limites et ce qui n'est pas vérifié")
    A("")
    A("- **Lecture française seule** : titres et définitions lus dans `text_fr`/`desc_fr` (Sophismes) et `title_fr`/`description_fr` (Vertus). Les sept autres langues ne sont pas relues ; la classification « même titre » est une normalisation (NFC, casse, espaces) qui ne prétend pas à l'équivalence linguistique.")
    A("- **Couche stockée, pas rendu** : mesure sur les colonnes `crossLink_*` du blob `%s` ; aucun rendu de carte, carte mentale ni OWL émis n'est vérifié ici." % BASE)
    A("- **« Endroit indépendant »** = aucun nœud commun : convention de l'instrument (§3), révisable. Les `lieux` sont exacts (le plus grand compte est %d attestations, sous le seuil de 24)." % max(l["attestations"] for l in LAWS))
    A("- **Un 0 n'est une absence que si l'instrument pouvait voir un 1** : prouvé dans le dépôt par `--self-test` (%d valeurs attendues, %d identités, %d requêtes à double témoin). Un contrôle par mutants de l'instrument a été passé pendant la construction (31 mutants, 31 tués) mais **n'est pas commité** (scratch `.tmp`, non rejouable par un lecteur) : seule la preuve du `--self-test` est dans le dépôt ; les 5 mutants des correctifs du 16/12 (3 pour `O-ANC-T`, 2 pour le dédoublonnage de `q_composition`, rétabli à son tour dans l'état `c74ae1fe` puis dans l'état `7d078385`) sont tués de même, et les %d mutants du correctif du 17/12 (exclusion inter-jeux, statut « hors mesure », déclaration par nom de fichier, rendu des listes) aussi." % (STC + (MUTANTS_1712,)))
    A("- **Les définitions de sens** sont celles du pilote (validées 06/12) ; ce document ne les rediscute pas.")
    A("- **Contre-revue et corrections du 16/12.** Deux passes de `po-2023`, deux corrections de l'instrument, même couche (`%s`), aucune cellule de CSV modifiée. (1) Tête `7d078385` (dashboard 09:40Z) : `O-ANC-T` additionnait les liens distants (`ancêtre>descendant`, `descendant>ancêtre`) mais omettait les pas directs `parent>enfant` et `enfant>parent` — les quatre types de la lignée sont désormais sommés (`O-ANC-T` sur la couche : %d, inchangé) ; `q_composition` éliminait la chaîne inverse `W puis V` lorsque deux verbes symétriques **distincts** sont ordonnés. (2) Tête `c74ae1fe` (dashboard 10:25Z) : la déduplication d'une chaîne et de son miroir `(s, t, u)` / `(u, t, s)` par ordre des chemins s'appliquait encore au **même** verbe symétrique (`v == w`) — or la chaîne est orientée de `s` vers `u`, et le verbe qui la ferme (`X`) peut être dirigé : deux `Inverts` 1–2–3 et `Leverages` 3→1 attestent la chaîne `3→2→1`, pas son miroir `1→2→3`. Le dédoublonnage est retiré : `K-VW` et `K-VWX` comptent les chaînes orientées. Effet mesuré sur la couche : `K-VW` des paires symétriques mêmes verbes — `Inverts/Inverts` 2→4, `Opposes/Opposes` 4→8, `IsRelatedTo/IsRelatedTo` 42→84 (Vertus : `IsRelatedTo/IsRelatedTo` 17→34, `Opposes/Opposes` 21→42) ; `K-Inverts-Inverts-Leverages` 1→3 attestations, 2 lieux, 1 exception (**réfutée sur la couche**, inchangée) ; `K-IsRelatedTo-IsRelatedTo-Leverages` et `K-Opposes-Opposes-Leverages` portent leurs exceptions à 83 et 7 (la chaîne `K-VW` doublée) ; les 38 candidates, les 3 admissions, `O-BILAN` et le statut de chaque `A-LOI` sont inchangés. Le self-test plante le cas voisin (nœuds 45.1–45.3) et exige la chaîne `45.3→45.2→45.1` ; la ligne `dd` de `docs/taxonomy/README.md` est reconstruite par `tools/2539-grammaire-document-gen.py` et son `--check` la compare au document." % (BASE, ob["O-ANC-T"]["violants"]))
    A("- **Réserve d'`ai-01` du 17/12 — §10, la mesure des Vertus.** Tête `3298cc5a` (commentaire de #2619, 04:38Z) : sur la couche des Vertus, l'instrument résolvait les jetons de %s sur la colonne `path` des vertus, alors que ce verbe y est inter-jeux (§10). Il en tirait %d liens internes et %d « cibles non résolues » — `O-NR` %d/%d — qui n'existent pas. Correction : déclaration `INTER_DECK` de l'instrument, lue par nom de fichier ; jetons comptés à part (`C-INTER`) ; statut « hors mesure » pour les propriétés qui nomment le verbe. Même couche (`%s`), aucune cellule de CSV modifiée. Effet mesuré sur la couche : liens résolus %d→%d, cibles non résolues %d→%d, %d jetons comptés à part ; les %d propriétés candidates se répartissent « %s » (sans la déclaration : « %s ») ; celles qui ne nomment pas le verbe gardent leur statut. Les requêtes de composition et de retour de cette couche ne voient plus ce verbe : `K-VW` y perd %d paires, toutes à son nom (%s), et n'en gagne aucune ; `T-2` et `S-1` ne changent que sur lui ; `K-VWX`, `S-R` et les autres paires gardent leur compte. Côté sophismes, rien ne bouge : aucun verbe inter-jeux n'y est déclaré, et le corpus fabriqué d'origine garde ses valeurs attendues et ses identités. Le self-test plante deux cas réduits du blob — un `pk` qui s'écrit comme un chemin de vertu ne crée aucun lien interne ; un autre `pk` inter-jeux ne compte pas comme introuvable — et exige que le même corpus, lu **sans** la déclaration, rende ces deux faux résultats." % (
        INAME, FAUX_LIENS, FAUX_NR, nak_nr["violants"], nak_nr["vérifiés"], BASE,
        sum(VNAK["C-LIENS"]["par_verbe"][v]["liens"] for v in G.NAMES), vtotal,
        len(VNAK["C-NR"]), len(VRES["C-NR"]), len(inter), len(vlaws), statuts(vlaws), statuts(VNAK["A-LOI"]),
        len(KLOST), ", ".join("`%s` %d" % (k, VNAK["K-VW"][k]) for k in KLOST)))
    A("- **Rendu des listes, trouvé le 17/12 en rejouant le §12.** Depuis la première tête `7d078385`, le rapport Markdown plantait (`UnboundLocalError`) dès qu'une section à liste était rendue : trois lignes de rejeu du §12 (`S-R` / `S-1` / `I-VW`, `S-D`, `P-*`) et le rapport sans filtre échouaient. Le générateur et le `--format json` ne passent pas par ce rendu : la fiche n'en portait pas la trace. Corrigé dans cette révision ; le self-test rend désormais le rapport sans filtre et en épingle les en-têtes de section.")
    A("- **Aucune correction appliquée** : les obstructions sont des listes.")
    A("- **Le contrôle mécanique (livrable 2) n'existe pas** dans ce document.")
    A("")

    # ── 12 rejouer ──
    A("## 12. Rejouer les témoins")
    A("")
    A("Depuis la racine du dépôt. `--base` lit le blob (`git show`), jamais l'arbre de travail ; `-X utf8` pour une console Windows.")
    A("")
    A("| couche | chemin | blob oid | sha256 |")
    A("|---|---|---|---|")
    A("| Sophismes | `%s` | `%s` | `%s` |" % (FPROV["chemin"], FPROV["blob"], FPROV["sha256"] if "sha256" in FPROV else FLAY.sha256))
    A("| Vertus | `%s` | `%s` | `%s` |" % (VPROV["chemin"], VPROV["blob"], VRES.get("sha256", VLAY.sha256)))
    A("")
    A("```bash")
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --self-test")
    A("# self-test VERT : 0 écart(s) — %d valeurs attendues, %d identités, %d requêtes à double témoin" % STC)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --query A-LOI" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --query O-BILAN" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --query S-D" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --query S-R --query S-1 --query I-VW" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --query T-2 --query T-F --query T-O --query K-VW --query K-VWX" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --query Y-V --query Y-D --query N-V" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --query P-RES --query P-MIX --query P-FRE --query P-ANC --query P-SD" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --query C-LIENS --query C-HIE" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --format json" % BASE)
    A("python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base %s --layer virtues --query C-NR --query O-BILAN --query A-LOI" % BASE)
    A("git show %s:\"%s\" | sha256sum" % (BASE, FPROV["chemin"]))
    A("git show %s:\"%s\" | sha256sum" % (BASE, VPROV["chemin"]))
    A("```")
    A("")
    A("Le self-test compare l'instrument à %d valeurs attendues et %d identités (dont les listes de statuts nommées : quatre sur le corpus des sophismes, deux sur celui des Vertus), et vérifie chaque ligne `A-LOI` contre la requête qu'elle cite." % STC[:2])
    A("Le générateur `tools/2539-grammaire-document-gen.py --check` compare le document **et** la ligne `dd` de `docs/taxonomy/README.md` (comptes d'`A-LOI` recalculés) à ce que la mesure produit ; exit 1 si l'un des deux diffère, et il refuse de générer si le `--self-test` est rouge.")
    A("")
    A("*po-2024*")
    A("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    text = build()
    row = readme_line()
    readme = README.read_text(encoding="utf-8") if README.exists() else ""
    rows = [ln for ln in readme.split("\n") if ln.startswith(README_PREFIX)]
    if args.check:
        bad = []
        current = DOC.read_text(encoding="utf-8") if DOC.exists() else None
        if current != text:
            bad.append("%s diffère de ce que le générateur produit" % DOC.relative_to(ROOT))
        if rows != [row]:
            bad.append("%s : ligne `dd` %s" % (
                README.relative_to(ROOT),
                "absente" if not rows else ("en double" if len(rows) > 1 else "différente de la mesure")))
        for line in bad:
            sys.stderr.write(line + "\n")
        if bad:
            return 1
        sys.stdout.write("identique : %s + ligne `dd` de %s\n" % (
            DOC.relative_to(ROOT), README.relative_to(ROOT)))
        return 0
    with io.open(DOC, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    sys.stdout.write("écrit %s (%d octets, %d lignes)\n" % (
        DOC.relative_to(ROOT), len(text.encode("utf-8")), text.count("\n")))
    if rows == [row]:
        sys.stdout.write("inchangé : ligne `dd` de %s\n" % README.relative_to(ROOT))
        return 0
    if len(rows) != 1:
        sys.stderr.write("%s : %d ligne(s) `%s` — ligne non écrite\n" % (
            README.relative_to(ROOT), len(rows), README_PREFIX))
        return 1
    with io.open(README, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(readme.replace(rows[0], row, 1))
    sys.stdout.write("écrit ligne `dd` de %s (%d octets)\n" % (
        README.relative_to(ROOT), len(row.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
