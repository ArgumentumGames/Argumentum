#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-80 (#2642) -- banc de l'outil de pose `tools/2642-w280-pose.py` : chaque garde doit pouvoir rougir.

Le selftest de l'outil exerce chaque garde avec une mauvaise valeur. Un banc qui ne montre que cela
ne prouve pas qu'une garde RETIREE serait vu : ici, chaque ligne de garde est retiree a tour de role
(mutant) et le selftest doit alors echouer. Un mutant qui survit est une garde que rien ne teste.

Hors ligne, aucun site : le selftest tourne sur sa fixture sous .tmp (faux depot git, arbre servi
synthetique). Les mutants s'executent en memoire ; le fichier de l'outil n'est jamais modifie.

  python -I tools/test_2642-w280-pose.py            sain + un mutant a la fois
  python -I tools/test_2642-w280-pose.py --sain     le selftest seul, sur le fichier tel qu'il est
"""
import contextlib
import io
import pathlib
import sys

ICI = pathlib.Path(__file__).resolve()
RACINE = ICI.parent
OUTIL = RACINE / "2642-w280-pose.py"
BANC = ICI.parent.parent / ".tmp" / "w280-pose-banc"

# (nom, aiguille, remplacement) -- l'aiguille doit se trouver EXACTEMENT une fois
MUTATIONS = (
    ("pose : --go", 'if not args.go:\n        ecarts.append("--go absent")\n    if args.lane != LANE:\n'
                    '        ecarts.append("--lane %r : seule la lane %r pose"',
     'if False:\n        ecarts.append("--go absent")\n    if args.lane != LANE:\n'
     '        ecarts.append("--lane %r : seule la lane %r pose"'),
    ("pose : lane", 'if args.lane != LANE:\n        ecarts.append("--lane %r : seule la lane %r pose"',
                    'if False:\n        ecarts.append("--lane %r : seule la lane %r pose"'),
    ("pose : siege", 'if siege != args.lane:\n        ecarts.append("siege %r : la pose se fait depuis %r"',
                     'if False:\n        ecarts.append("siege %r : la pose se fait depuis %r"'),
    ("pose : fenetre", "if not dans_fenetre(heure):", "if False:"),
    ("pose : autorisation", 'ecarts += garde_autorisation(doc, blob, plan["tete"], [f["chemin"] for f in plan["fichiers"]])',
                            "ecarts += []"),
    ("autorisation : lane", 'if doc.get("lane") != LANE:', "if False:"),
    ("autorisation : feu_vert", 'if not _RE_FEU_VERT.match(doc.get("feu_vert") or ""):', "if False:"),
    ("autorisation : par", 'if doc.get("par") != "ai-01":', "if False:"),
    ("autorisation : blob de l'outil", 'if doc.get("blob") != blob:', "if False:"),
    ("autorisation : commit nomme", 'if doc.get("tete") != tete:', "if False:"),
    ("autorisation : fichiers nommes", 'if doc.get("fichiers") != chemins:', "if False:"),
    ("pose : web.config absent", "if not args.config:", "if False:"),
    ("pose : taille du web.config", "if args.webconfig_size is None or lue != args.webconfig_size:", "if False:"),
    ("journal : deja present", 'if p.exists():\n        ecarts.append("journal deja present',
     'if False:\n        ecarts.append("journal deja present'),
    ("journal : en depot", 'if any((a / ".git").exists() for a in p.resolve().parents):', "if False:"),
    ("journal : arbre servi", "if p.resolve() == r or r in p.resolve().parents:", "if False:"),
    ("retour : --go", 'if not args.go:\n        ecarts.append("--go absent")\n    if args.lane != LANE:\n'
                       '        ecarts.append("--lane %r : seule la lane %r revient en arriere"',
     'if False:\n        ecarts.append("--go absent")\n    if args.lane != LANE:\n'
     '        ecarts.append("--lane %r : seule la lane %r revient en arriere"'),
    ("retour : lane", 'if args.lane != LANE:\n        ecarts.append("--lane %r : seule la lane %r revient en arriere"',
     'if False:\n        ecarts.append("--lane %r : seule la lane %r revient en arriere"'),
    ("retour : siege", 'if siege != args.lane:\n        ecarts.append("siege %r : le retour se fait depuis %r"',
     'if False:\n        ecarts.append("siege %r : le retour se fait depuis %r"'),
    ("retour : motif", 'if not (args.motif or "").strip():', "if False:"),
    ("retour : journal", "if not args.journal or not (pathlib.Path(args.journal) / JOURNAL).is_file():",
     "if False:"),
    ("pose : etat d'avant exige", 'if v != "avant":\n        imprime_plan(plan)',
     'if False:\n        imprime_plan(plan)'),
    ("pose : rien a poser", 'if not entrees:\n        raise SystemExit("RIEN A POSER',
     'if False:\n        raise SystemExit("RIEN A POSER'),
    ("pose : ajouts d'abord", 'entrees.sort(key=lambda e: (e["statut"] != "ajoute", e["chemin"]))',
     'entrees.sort(key=lambda e: e["chemin"])'),
    ("pose : seulement ajouter ou modifier", 'if statut not in ("A", "M"):', "if False:"),
    ("pose : nom de fichier", 'c.rstrip(" .") == c', "True"),
    ("pose : fins de ligne", '.replace("\\n", fins)', ""),
    ("pose : droits compares", 'if attendu is not None and e["dacl"] != attendu:', "if False:"),
    ("retour : sauvegarde integre", 'if empreinte_octets(bruts) != e["sha256_avant"]:', "if False:"),
)


def charger(source):
    """Charge le texte de l'outil en memoire ; `SOURCE` dit a l'outil quel texte il est."""
    ns = {"__name__": "w280_outil_charge", "__file__": str(OUTIL)}
    exec(compile(source, str(OUTIL), "exec"), ns)
    ns["SOURCE"] = source
    return ns


def jouer(source):
    """(total, ok) du selftest ; None s'il leve -- un mutant qui fait planter le selftest est tue."""
    ns = charger(source)
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            return ns["selftest"](str(BANC))
        except (SystemExit, Exception) as e:
            print("    leve : %s %s" % (type(e).__name__, str(e)[:140]))
            return None


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    source = OUTIL.read_text(encoding="utf-8")
    rouge = 0
    sain = jouer(source)
    print("[1] Outil sain : selftest complet")
    if sain is None or sain[0] == 0 or sain[0] != sain[1]:
        print("  ROUGE  le selftest du fichier tel qu'il est n'est pas vert (%r)" % (sain,))
        return 1
    print("  VERTE  %d/%d" % (sain[1], sain[0]))
    if "--sain" in argv:
        return 0
    print("[2] Mutants de l'outil (%d) : retirer une garde doit faire rougir le selftest" % len(MUTATIONS))
    for nom, aiguille, remplacement in MUTATIONS:
        if nom == "pose : droits compares" and sys.platform != "win32":
            print("  NON APPLICABLE  %s (droits lus par PowerShell, sous Windows seulement)" % nom)
            continue
        fois = source.count(aiguille)
        if fois != 1:
            print("  ROUGE  %s : aiguille trouvee %d fois, 1 attendue" % (nom, fois))
            rouge += 1
            continue
        resultat = jouer(source.replace(aiguille, remplacement))
        if resultat is None or resultat[0] != resultat[1]:
            print("  VERTE  %s : tue%s" % (nom, "" if resultat is None else " (%d/%d)" % (resultat[1], resultat[0])))
        else:
            print("  ROUGE  %s : SURVIT -- cette garde n'est vue par aucun test" % nom)
            rouge += 1
    print("BANC %s" % ("VERT" if not rouge else "ROUGE (%d)" % rouge))
    return 0 if not rouge else 1


if __name__ == "__main__":
    sys.exit(main())
