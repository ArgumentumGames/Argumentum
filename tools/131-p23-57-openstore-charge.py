#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P23-57 (#131 / #1188) — la charge de maintenance d'OpenStore, rejouable.

    python tools/131-p23-57-openstore-charge.py --self-test
    python tools/131-p23-57-openstore-charge.py
    python tools/131-p23-57-openstore-charge.py --json mesure.json

POURQUOI. Le grain P23-57 publie des chiffres qui pesent un arbitrage (garder
OpenStore, monter en 4.2.4, passer a Stripe) : 726 fichiers, 202 875 lignes,
12 scripts de schema, 76 fichiers sur l'API utilisateurs de DNN. Un chiffre qui
n'est pas rejouable n'est pas une preuve. Cette sonde le rejoue en une commande.

CE QU'ELLE FAIT. Lecture seule sur l'arbre, trois mesures :
    1. census      par paquet de la famille NBright : fichiers et lignes par nature.
    2. parite      le manifeste `.dnn` declare-t-il exactement les scripts SQL
                   presents ? (declare sans fichier = la reconstruction a un trou ;
                   fichier non declare = un script que l'import n'executera pas)
    3. api         combien de fichiers touchent les API DNN listees — c'est la
                   surface qui decidera du cout d'une montee.

CE QU'ELLE NE FAIT PAS. Aucune ecriture, aucun import de paquet, aucun script SQL
execute, aucune connexion a une base ou a un site. Elle ne rend aucun verdict.

CONDITION D'EXECUTION. L'arbre du depot (defaut : `DNNPlatform/DesktopModules/
NBright` depuis la racine du depot). `--self-test` est hors arbre : il construit
un paquet SYNTHETIQUE dans un dossier temporaire et eprouve les trois mesures,
avec temoin et mutant.
"""
import argparse
import io
import json
import os
import re
import sys
import tempfile
from collections import Counter

EXT = {".ascx": "ascx", ".cshtml": "cshtml", ".cs": "cs", ".vb": "vb", ".js": "js",
       ".css": "css", ".resx": "resx", ".sqldataprovider": "sql", ".xml": "xml",
       ".dnn": "manifeste", ".dll": "dll"}
MARQUEURS = ("DataProvider.Instance", "DotNetNuke.Common.Utilities",
             "DotNetNuke.Entities.Users", "ModuleContext", "Globals.NavigateURL",
             "ModuleController.Instance", "System.Web.UI")
CODE = (".cshtml", ".ascx", ".cs")
SCRIPT = re.compile(r"^\d\d\.\d\d\.\d\d\.SqlDataProvider$", re.I)


def _walk(root, suffixes):
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git")]
        for f in files:
            if f.lower().endswith(tuple(suffixes)):
                out.append(os.path.join(base, f))
    return out


def _lines(path):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0


def census(root):
    """Par dossier de premier niveau : fichiers et lignes, par extension."""
    out = {}
    for pkg in sorted(os.listdir(root)):
        d = os.path.join(root, pkg)
        if not os.path.isdir(d):
            continue
        par_ext = Counter()
        fpar_ext = Counter()
        for p in _walk(d, list(EXT)):
            k = EXT[os.path.splitext(p)[1].lower()]
            par_ext[k] += _lines(p)
            fpar_ext[k] += 1
        out[pkg] = {"fichiers": sum(fpar_ext.values()), "lignes": sum(par_ext.values()),
                    "par_nature": {k: {"fichiers": fpar_ext[k], "lignes": par_ext[k]}
                                   for k in par_ext}}
    return out


def parite(pkgdir):
    """Le manifeste declare-t-il exactement les scripts presents ?"""
    manifests = [x for x in os.listdir(pkgdir) if x.lower().endswith(".dnn")]
    presentes = sorted(".".join(x.split(".")[:3]) for x in os.listdir(pkgdir) if SCRIPT.match(x))
    if not manifests:
        return {"manifeste": None, "declarees": [], "presentes": presentes,
                "declarees_sans_fichier": [], "fichiers_non_declares": presentes,
                "version_module": None}
    s = io.open(os.path.join(pkgdir, manifests[0]), encoding="utf-8", errors="replace").read()
    declarees = []
    for bloc in re.findall(r'<component\b[^>]*type="Script"[^>]*>(.*?)</component>',
                           s, re.I | re.S):
        declarees += re.findall(r"<version>\s*([0-9.]+)\s*</version>", bloc)
    declarees = sorted(set(declarees))
    vm = re.findall(r'<moduleDefinitions>.*?version="([0-9.]+)"', s, re.S)
    if not vm:  # certains manifestes ne portent pas de <moduleDefinitions> :
        vm = re.findall(r'<package\b[^>]*type="Module"[^>]*version="([0-9.]+)"', s, re.I)
    return {"manifeste": manifests[0], "declarees": declarees, "presentes": presentes,
            "declarees_sans_fichier": [v for v in declarees if v not in presentes],
            "fichiers_non_declares": [v for v in presentes if v not in declarees],
            "version_module": (vm[0] if vm else None)}


def api(root):
    """Fichiers de code portant chaque API DNN."""
    fichiers = _walk(root, CODE)
    out = {}
    textes = [(p, io.open(p, encoding="utf-8", errors="replace").read()) for p in fichiers]
    for m in MARQUEURS:
        out[m] = sum(1 for _, s in textes if m in s)
    return out


def mesure(root):
    return {"census": census(root),
            "parite": {p: parite(os.path.join(root, p)) for p in sorted(os.listdir(root))
                       if os.path.isdir(os.path.join(root, p))},
            "api": api(root)}


def affiche(r):
    print("== census (fichiers / lignes)")
    tf = tl = 0
    for pkg, d in r["census"].items():
        tf += d["fichiers"]
        tl += d["lignes"]
        print("   %-16s %4d f / %7d l" % (pkg, d["fichiers"], d["lignes"]))
        for k in sorted(d["par_nature"], key=lambda x: -d["par_nature"][x]["lignes"]):
            v = d["par_nature"][k]
            print("        %-10s %4d f / %7d l" % (k, v["fichiers"], v["lignes"]))
    print("   TOTAL            %4d f / %7d l" % (tf, tl))
    print()
    print("== parite manifeste <-> scripts SQL")
    for pkg, d in r["parite"].items():
        print("   %-16s manifeste=%-16s module=%-8s declares=%d presents=%d"
              % (pkg, d["manifeste"], d["version_module"], len(d["declarees"]), len(d["presentes"])))
        print("        declares sans fichier : %s" % (d["declarees_sans_fichier"] or "aucun"))
        print("        fichiers non declares : %s" % (d["fichiers_non_declares"] or "aucun"))
    print()
    print("== API DNN (fichiers portant l'API)")
    for k, v in r["api"].items():
        print("   %-34s %d" % (k, v))


def self_test():
    """Hors arbre : paquet synthetique, temoin et mutant."""
    tmp = tempfile.mkdtemp(prefix="p2357-")
    pkg = os.path.join(tmp, "PkgA")
    os.makedirs(pkg)
    manifeste = ("<dotnetnuke><desktopModule><moduleDefinitions>"
                 '<module version="9.9.9"/></moduleDefinitions>'
                 '<component type="Script"><scripts>'
                 "<script type=\"Install\"><version>01.00.00</version></script>"
                 "<script type=\"Install\"><version>01.00.01</version></script>"
                 "</scripts></component></desktopModule></dotnetnuke>")
    with io.open(os.path.join(pkg, "PkgA.dnn"), "w", encoding="utf-8", newline="\n") as f:
        f.write(manifeste)
    for v in ("01.00.00", "01.00.01"):
        with io.open(os.path.join(pkg, v + ".SqlDataProvider"), "w", encoding="utf-8",
                     newline="\n") as f:
            f.write("-- un script\nSELECT 1;\n")
    with io.open(os.path.join(pkg, "Orphelin.ascx"), "w", encoding="utf-8", newline="\n") as f:
        f.write("<%@ Control Language=\"C#\" %>\n<%-- DotNetNuke.Entities.Users --%>\n")

    r = parite(pkg)
    assert r["declarees"] == ["01.00.00", "01.00.01"], r["declarees"]
    assert r["declarees_sans_fichier"] == [], "aucun declare ne doit manquer"
    assert r["fichiers_non_declares"] == [], "aucun fichier ne doit etre orphelin"
    assert r["version_module"] == "9.9.9", r["version_module"]

    a = api(pkg)
    assert a["DotNetNuke.Entities.Users"] == 1, "le marqueur doit etre vu"
    assert a["DataProvider.Instance"] == 0, "un marqueur absent doit rendre 0"

    c = census(tmp)["PkgA"]
    assert c["fichiers"] == 4, c["fichiers"]
    assert c["par_nature"]["sql"]["fichiers"] == 2, c["par_nature"]

    # mutants : un script retire du disque => la parite doit le voir ;
    #           le marqueur retire du fichier => l'instrument doit rendre 0
    os.remove(os.path.join(pkg, "01.00.01.SqlDataProvider"))
    r2 = parite(pkg)
    assert r2["declarees_sans_fichier"] == ["01.00.01"], r2["declarees_sans_fichier"]
    with io.open(os.path.join(pkg, "Orphelin.ascx"), "w", encoding="utf-8", newline="\n") as f:
        f.write("<%@ Control Language=\"C#\" %>\n")
    assert api(pkg)["DotNetNuke.Entities.Users"] == 0, "le mutant doit etre vu"

    print("self-test : 10 assertions, toutes vertes (%s)" % tmp)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="P23-57 — charge de maintenance d'OpenStore.")
    ap.add_argument("--root", default="", help="racine de la famille NBright")
    ap.add_argument("--json", dest="json_path", default="", help="sortie JSON")
    ap.add_argument("--self-test", action="store_true", help="hors arbre")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    root = args.root
    if not root:
        ici = os.path.dirname(os.path.abspath(__file__))
        root = os.path.join(os.path.dirname(ici), "DNNPlatform", "DesktopModules", "NBright")
    if not os.path.isdir(root):
        print("racine introuvable : %s" % root)
        return 2
    r = mesure(root)
    affiche(r)
    if args.json_path:
        with io.open(args.json_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        print("ecrit : %s" % args.json_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
