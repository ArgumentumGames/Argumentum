#!/usr/bin/env python3
"""#2774, A01-15 : refaire par nature d'exemple les mesures du 25/12 du detecteur de CoursIA.

usage : python tools/2774-a01-15-recalcul.py [<taxonomy_examples_report.json> <argumentum_fallacies_taxonomy.csv>]

Sans argument : controle la liste arbitree contre les deux lectures du depot, rien d'autre.
Avec les deux fichiers de jsboige/CoursIA (main) : controle, puis recalcule.
Bibliotheque standard seule, aucun appel reseau. Sortie 0 : tous les controles tiennent ; 1 : au moins un rouge.
"""
import collections
import csv
import io
import json
import pathlib
import re
import sys
import unicodedata

RACINE = pathlib.Path(__file__).resolve().parent.parent
CORPUS = RACINE / "docs" / "corpus"
NATURES = ("argument", "manoeuvre", "forme", "constat")
REGLES = {"R": "argument", "A": "manoeuvre", "F": "forme", "G": "constat", "T": "constat", "E": "constat"}
ORIGINES = {"accord": 232, "arbitrage": 68, "relecture": 206, "lecture-1": 894}
rouges = []


def lire(chemin):
    return list(csv.DictReader(io.StringIO(pathlib.Path(chemin).read_bytes().decode("utf-8-sig"), newline="")))


def controle(ok, texte):
    print(("OK    " if ok else "ROUGE ") + texte)
    if not ok:
        rouges.append(texte)


def lettres(s):
    """Les mots seuls : ni accents, ni casse, ni apostrophes, guillemets ou espaces."""
    s = "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.replace("œ", "oe")).strip()


def taux(D, test):
    return "%.2f" % (sum(map(test, D)) / len(D)) if D else "  – "


T = lire(RACINE / "Cards" / "Fallacies" / "Argumentum Fallacies - Taxonomy.csv")
L1 = {r["PK"]: r for r in lire(CORPUS / "2774-nature-des-exemples.csv")}
L2 = {r["PK"]: r for r in lire(CORPUS / "2774-p23-114-seconde-lecture.csv")}
brut = lire(CORPUS / "2774-a01-15-arbitrage.csv")
ARB = {r["PK"]: r for r in brut}
texte = {r["PK"]: r["example_fr"].strip() for r in T}

# --- la liste arbitree decoule-t-elle des deux lectures ? -------------------------------------
controle(len(brut) == len(ARB) == 1400 and set(ARB) == set(L1), "1400 lignes, une par exemple de la premiere lecture")
controle(all(r["nature"] in NATURES and r["doute"] in ("oui", "non") for r in brut), "natures et doutes connus")
controle(collections.Counter(r["origine"] for r in brut) == ORIGINES, "origines : " + ", ".join("%s=%d" % x for x in ORIGINES.items()))


def attendue(pk):
    a, b = L1[pk], L2.get(pk)
    if b:
        return "accord" if a["nature"] == b["nature"] else "arbitrage"
    return "relecture" if a["doute"] == "oui" else "lecture-1"


controle(all(r["origine"] == attendue(r["PK"]) for r in brut), "l'origine de chaque ligne est celle que donnent les deux lectures")
controle(all(r["nature"] == L1[r["PK"]]["nature"] for r in brut if r["origine"] in ("accord", "lecture-1")),
         "accord et lecture-1 : la nature de la premiere lecture, inchangee")
controle(all((REGLES.get(r["regle"]) == r["nature"]) if r["origine"] in ("arbitrage", "relecture") else r["regle"] == "" for r in brut),
         "arbitrage et relecture : une regle, qui donne la nature ecrite")
hesites = {texte[r["PK"]] for r in brut if r["origine"] != "lecture-1" and r["doute"] == "oui"}
controle(all((r["doute"] == "oui") == ("oui" in (L1[r["PK"]]["doute"], L2.get(r["PK"], {}).get("doute"))) for r in brut if r["origine"] == "accord"),
         "accord : en doute si l'un des deux lecteurs hesitait")
controle(all((r["doute"] == "oui") == (texte[r["PK"]] in hesites) for r in brut if r["origine"] == "lecture-1"),
         "lecture-1 : sans doute, sauf si le meme texte, relu ailleurs, est en doute")
for titre, L in (("liste arbitree", ARB), ("premiere lecture", L1)):
    controle(list(L) == sorted(L, key=int), titre + " : PK croissants")
    g = collections.defaultdict(set)
    for pk, r in L.items():
        g[texte[pk]].add((r["nature"], r["doute"]))
        g[lettres(texte[pk]), "mots"].add(r["nature"])
    controle(all(len(v) == 1 for c, v in g.items() if type(c) is str), titre + " : un meme texte a la meme nature et le meme doute dans chacun de ses noeuds")
    controle(all(len(v) == 1 for c, v in g.items() if type(c) is tuple), titre + " : les memes mots, a la ponctuation pres, ont la meme nature")

print("\nliste arbitree :", ", ".join("%s=%d" % (n, sum(r["nature"] == n for r in brut)) for n in NATURES))
for titre, L in (("lecture 1", L1), ("lecture 2", L2)):
    k = [pk for pk in L2 if L[pk]["nature"] == ARB[pk]["nature"]]
    b = [pk for pk in L2 if (L[pk]["nature"] == "argument") == (ARB[pk]["nature"] == "argument")]
    print("%s suivie sur l'echantillon : %d / 300 ; argument ou non : %d / 300" % (titre, len(k), len(b)))


def kappa(paires):
    n = len(paires)
    po = sum(a == b for a, b in paires) / n
    ca, cb = (collections.Counter(p[i] for p in paires) for i in (0, 1))
    pe = sum(ca[x] * cb[x] for x in ca) / n / n
    return po, (po - pe) / (1 - pe)


for titre, f in (("quatre natures", lambda x: x), ("argument ou non", lambda x: x == "argument")):
    print("accord des deux lecteurs, %-15s : %.3f, kappa %.2f" % ((titre,) + kappa([(f(L1[p]["nature"]), f(L2[p]["nature"])) for p in L2])))
for d in ("oui", "non"):
    k = [p for p in L2 if L1[p]["doute"] == d]
    e = sum((L1[p]["nature"] == "argument") != (ARB[p]["nature"] == "argument") for p in k)
    print("lecture 1, doute %s : %d exemples de l'echantillon, argument ou non corrige sur %d (%.3f)" % (d, len(k), e, e / len(k)))

# --- les reponses du modele -------------------------------------------------------------------
if len(sys.argv) == 3:
    rep = json.load(open(sys.argv[1], encoding="utf-8"))
    C = lire(sys.argv[2])
    fam = {r["Family"] for r in C if r["depth"] == "1"}
    leg, vec = rep["predictions"]["legend"], rep["predictions"]["vectors"]
    RIEN = leg["n"]
    X = collections.defaultdict(dict)
    for l in ("fr", "en"):
        rows = [r for r in C if r["Family"] in fam and r["example_" + l].strip()]
        controle(len(rows) == len(vec["taxonomy_" + l]), "%s : autant de reponses que d'exemples (%d)" % (l, len(rows)))
        for r, c in zip(rows, vec["taxonomy_" + l]):
            X[r["PK"]][l] = leg[c]
            X[r["PK"]]["r"] = r
    controle(set(X) == set(ARB), "memes 1400 exemples des deux cotes")
    for l in ("fr", "en"):    # les reponses sont jointes par position : un vecteur decale changerait ces comptes
        vus = {f: (sum(d[l] != RIEN for d in D), sum(d[l] == f for d in D)) for f in fam for D in [[d for d in X.values() if d["r"]["Family"] == f]]}
        dits = {f: (v["detection_recall"]["k"], v["family_accuracy"]["k"]) for f, v in rep["taxonomy"][l]["families"].items()}
        controle(vus == dits, "%s : signales et bonnes familles, famille par famille, comme dans le rapport" % l)
    lu = {pk: X[pk]["r"]["example_fr"].strip() for pk in X}
    ecart = [pk for pk in X if lettres(lu[pk]) != lettres(texte[pk])]
    controle(not ecart, "texte francais lu par le modele = texte classe, a la typographie pres (%d differents au caractere, %d aux mots)" % (
        sum(lu[pk] != texte[pk] for pk in X), len(ecart)))
    controle(all((X[p["PK"]]["r"]["Family"], X[p["PK"]]["r"]["depth"], X[p["PK"]]["r"]["carte"].strip())
                 == (p["Family"], p["depth"], p["carte"].strip()) for p in T if p["PK"] in X), "meme famille, profondeur et carte des deux cotes")

    def ligne(titre, D):
        f = lambda l, juste: taux(D, lambda d: (d[l] == d["r"]["Family"]) if juste else d[l] != RIEN)
        print("  %-30s n=%4d  signale fr %s en %s   bonne famille fr %s en %s   rien dans les deux %s" % (
            titre, len(D), f("fr", 0), f("en", 0), f("fr", 1), f("en", 1), taux(D, lambda d: d["fr"] == d["en"] == RIEN)))

    def bloc(titre, nature, garde=lambda pk: True):
        print("\n" + titre)
        K = [pk for pk in X if garde(pk) and pk in nature]
        for n in NATURES:
            ligne(n, [X[pk] for pk in K if nature[pk] == n])
        ligne("tout sauf argument", [X[pk] for pk in K if nature[pk] != "argument"])
        ligne("ensemble", [X[pk] for pk in K])

    N = {pk: r["nature"] for pk, r in ARB.items()}
    bloc("PAR NATURE, liste arbitree", N)
    bloc("  sensibilite : sans les lignes en doute", N, lambda pk: ARB[pk]["doute"] == "non")
    bloc("  sensibilite : l'echantillon arbitre seul (300)", N, lambda pk: pk in L2)
    bloc("  sensibilite : premiere lecture seule", {pk: r["nature"] for pk, r in L1.items()})
    bloc("  sensibilite : seconde lecture seule (300)", {pk: r["nature"] for pk, r in L2.items()})
    for titre, cle in (("PROFONDEUR", lambda r: "2-4" if int(r["depth"]) < 5 else "5-6" if int(r["depth"]) < 7 else "7-10"),
                       ("CARTE", lambda r: "carte" if r["carte"].strip() else "hors carte"),
                       ("FAMILLE", lambda r: r["Family"])):
        print("\n" + titre)
        for k in sorted({cle(d["r"]) for d in X.values()}):
            for quoi in ("argument", "autres"):
                ligne("%s, %s" % (k, quoi), [d for pk, d in X.items() if cle(d["r"]) == k and (N[pk] == "argument") == (quoi == "argument")])
    print("\nCE QUE LE MODELE REPOND sur les arguments, francais : une ligne par famille de l'exemple")
    F = sorted({d["r"]["Family"] for d in X.values()})
    print("  %-20s" % "" + "".join("%13s" % f.split()[0][:12] for f in F) + "%13s%9s" % ("rien", "n"))
    for f in F + [None]:
        D = [d for pk, d in X.items() if N[pk] == "argument" and f in (None, d["r"]["Family"])]
        c = collections.Counter(d["fr"] for d in D)
        print("  %-20s" % (f or "ensemble") + "".join("%13d" % c[k] for k in F + [RIEN]) + "%9d" % len(D))
    controle(sum(c[k] for k in F + [RIEN]) == len(D), "toutes les reponses comptees")
    juste, signale = sum(d["fr"] == d["r"]["Family"] for d in D), len(D) - c[RIEN]
    hasard = sum(sum(d["r"]["Family"] == k for d in D) * c[k] for k in F) / len(D)
    print("  bonne famille : %d sur %d arguments signales (%.2f) ; attendu si les reponses etaient melangees : %.0f" % (juste, signale, juste / signale, hasard))
    memes = collections.defaultdict(set)
    for pk, d in X.items():
        memes[texte[pk]].add(d["r"]["Family"])
    large = sum(d["fr"] in memes[texte[d["r"]["PK"]]] for d in D)
    print("  en acceptant chaque famille ou le meme exemple est range : %d" % large)
    print("\nECART profondeur 2-4 / 7-10 et carte / hors carte, francais : brut, puis a nature et famille egales")

    def ecart_egal(cle, a, b, strate, garde=lambda pk: True):
        G = collections.defaultdict(lambda: collections.defaultdict(list))
        for pk, d in X.items():
            if garde(pk) and cle(d["r"]) in (a, b):
                G[strate(pk, d)][cle(d["r"])].append(d["fr"] != RIEN)
        num = den = 0
        for s in G.values():
            if s[a] and s[b]:
                w = len(s[a]) * len(s[b]) / (len(s[a]) + len(s[b]))
                num += w * (sum(s[a]) / len(s[a]) - sum(s[b]) / len(s[b]))
                den += w
        return num / den

    prof = lambda r: "haut" if int(r["depth"]) < 5 else "bas" if int(r["depth"]) > 6 else "milieu"
    carte = lambda r: "carte" if r["carte"].strip() else "hors"
    for titre, cle, a, b in (("profondeur", prof, "haut", "bas"), ("carte", carte, "carte", "hors")):
        print("  %-11s brut %+.2f ; a nature egale %+.2f ; a famille egale %+.2f ; a nature et famille egales %+.2f ; arguments seuls %+.2f, a famille egale %+.2f" % (
            titre, *(ecart_egal(cle, a, b, s) for s in (lambda p, d: 0, lambda p, d: N[p], lambda p, d: d["r"]["Family"], lambda p, d: (N[p], d["r"]["Family"]))),
            ecart_egal(cle, a, b, lambda p, d: 0, lambda p: N[p] == "argument"),
            ecart_egal(cle, a, b, lambda p, d: d["r"]["Family"], lambda p: N[p] == "argument")))
print("\nEXIT %d (%d rouge(s))" % (bool(rouges), len(rouges)))
sys.exit(bool(rouges))
