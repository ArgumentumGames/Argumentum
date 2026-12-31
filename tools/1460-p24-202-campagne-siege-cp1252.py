#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Campagne de siège : les commandes Python de la CI, jouées sur un poste cp1252 (#1460, P24-202).

    python -I -X utf8 tools/1460-p24-202-campagne-siege-cp1252.py --travail <dossier> --sortie <dossier> [--emulateur <chemin>]

CE QUE LA CAMPAGNE JOUE. Les vingt-cinq commandes que la mesure de web2 (30/12, sur #1460) nomme :
les bancs qui lancent un enfant — avec `-I` ou sans —, le banc dont le wrapper de mutation perdait
l'encodage, et le banc des fins de ligne. Chacune est jouée DANS UN WORKTREE, avec la forme que la
CI lui donne (`python <commande>`), et son code de sortie est lu.

DEUX SIÈGES. Sans `--emulateur`, la commande est jouée telle quelle : c'est le siège réel de ce poste.
Avec `--emulateur`, la commande est jouée par `tools/1460-p24-202-emule-siege-cp1252.py`, qui fait
vivre à l'enfant la page de codes d'un poste Windows français (cp1252) : les enfants muets y écrivent
en cp1252, les lectures sans encodage y lisent en cp1252. Sous émulation, le banc doit être lancé
SANS `-X utf8` — sinon il serait lui-même en mode UTF-8, et le siège cp1252 n'existerait plus. C'est
la forme que la CI donne à ces commandes sur un poste où le mode UTF-8 n'est pas actif.

FIDÉLITÉ. L'émulation est un indice, jamais la mesure d'un vrai poste cp1252 : elle ne voit pas
`locale.getencoding()`, ni `subprocess.Popen` appelé directement, ni `os.popen`, ni une sortie sur
console. La mesure qui tranche reste celle de web2, sur son poste. Ce que la campagne ajoute : le
même banc, joué avant et après la correction, dans le même siège, avec le même instrument.

SORTIE. Un résumé (`<sortie>/<préfixe>-resume.txt`) : par commande, le code de sortie, le nombre de
cas lus, le verdict, le nombre de rouges, le job de la CI, et le nombre d'enfants forcés en cp1252.
Un journal par commande (`<sortie>/<préfixe>-<nom>.log`). Code de sortie : 0 si toutes les commandes
sont vertes, 1 sinon.

Std-lib seule, hors ligne, aucun artefact. `git` n'est pas requis : la campagne ne lit que les
fichiers du worktree joué.
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

# (nom, commande, job de la CI) -- la commande est celle du job, sans l'option `-I` quand le job
# ne la met pas : c'est la forme que le poste joue. « hors CI » : le banc n'est appelé par aucun
# workflow ; il entre dans la campagne parce qu'il lance un enfant.
COMMANDES = (
    ("01-derive", ["tools/test_458-derive-run-registry.py"], "eav-derive-run-registry"),
    ("02-typo-portal", ["tools/test_2572-p24-111-typo-portal.py"], "p24-111-typo-portal"),
    ("02-typo-portal-mutants", ["tools/test_2572-p24-111-typo-portal.py", "--mutants"], "p24-111-typo-portal"),
    ("03-proposition-pr", ["tools/test_2457-p24-78-proposition-pr.py"], "p24-78-proposition-pr"),
    ("03-proposition-pr-mutants", ["tools/test_2457-p24-78-proposition-pr.py", "--mutants"], "p24-78-proposition-pr"),
    ("04-p23-85", ["tools/test_2457-p23-85-schema-mutations.py"], "p23-69-app60-schema"),
    ("04-p23-85-selftest", ["tools/test_2457-p23-85-schema-mutations.py", "--self-test"], "p23-69-app60-schema"),
    ("04-p23-69-selftest", ["tools/2457-p23-69-app60-schema.py", "--self-test"], "p23-69-app60-schema"),
    ("05-p23-70", ["tools/test_2457-p23-70-fallacy-detail.py"], "p23-70-fallacy-detail-contract"),
    ("06-p2580", ["tools/test_2580-types-proposition-vote.py"], "p2580-types-proposition-vote"),
    ("07-p2585", ["tools/test_2585-theme-example-text-guard.py"], "theme-example-text-guard"),
    ("08-p23-84", ["tools/test_2607-p23-84-releve-csp.py"], "p23-84-releve-csp"),
    ("09-cascade", ["tools/test_458-cascade-drift-roundtrip.py"], "eav-derive-run-registry"),
    ("10-p24-97", ["tools/test_458-p24-97-insert.py"], "p24-97-sorted-insertion"),
    ("11-p986", ["tools/test_986-virtues-cadrage-recount.py"], "hors CI"),
    ("20-charpente", ["tools/test_1460-structure-charpente-pilot.py"], "tree-guard-contract"),
    ("21-roundtrip", ["tools/dnn_i18n/test_roundtrip.py"], "dnn-i18n-offline"),
    ("22-136-exit", ["tools/test_136-contract-exit.py"], "fallacy-explorer-contract"),
    ("23-136-explorer", ["tools/test_136-fallacy-explorer-contract.py"], "fallacy-explorer-contract"),
    ("24-136-counts", ["tools/test_136-p23-60-counts.py"], "p23-60-import-counts"),
    ("25-2173-pagination", ["tools/test_2173-pagination-finie.py"], "p23-74-pagination-finie"),
    ("26-2173-titre", ["tools/test_2173-titre-page-articles.py"], "page-title-articles-contract"),
    ("27-doc-move", ["tools/test_doc-move-preservation.py"], "agent-docs-contracts"),
    ("30-w279-repointe", ["tools/test_2634-w279-repointe-menu-owl.py"], "w279-menu-owl-bench"),
    ("40-2586-descriptions", ["tools/test_2586-page-descriptions.py"], "page-descriptions-contract"),
)


def resume_de(texte):
    """(nombre de cas lus, verdict, nombre de rouges) lus dans la sortie d'une commande."""
    ran = re.findall(r"^Ran (\d+) tests? in ([\d.]+)s", texte, re.M)
    verdict = re.findall(r"^(OK(?: \([^)]*\))?|FAILED \([^)]*\))\s*$", texte, re.M)
    rouges = len(re.findall(r"^(?:ERROR|FAIL): ", texte, re.M))
    return (" ".join(ran[-1]) if ran else "-", verdict[-1] if verdict else "-", rouges)


def main(argv):
    p = argparse.ArgumentParser(description="campagne de siège cp1252 (P24-202)")
    p.add_argument("--travail", required=True, help="worktree dans lequel les commandes sont jouées")
    p.add_argument("--sortie", default=None, help="dossier des journaux et du résumé")
    p.add_argument("--prefixe", default="campagne", help="préfixe des noms de fichiers")
    p.add_argument("--emulateur", default=None, help="émulateur de siège cp1252 (chemin)")
    p.add_argument("--delai-max", type=int, default=1800, help="borne d'une commande, en secondes")
    args = p.parse_args(argv[1:])

    travail = pathlib.Path(args.travail).resolve()
    if not travail.is_dir():
        print("dossier de travail absent : %s" % travail, file=sys.stderr)
        return 2
    sortie = pathlib.Path(args.sortie).resolve() if args.sortie else pathlib.Path(
        tempfile.mkdtemp(prefix="p24-202-campagne-"))
    sortie.mkdir(parents=True, exist_ok=True)
    emulateur = pathlib.Path(args.emulateur).resolve() if args.emulateur else None
    if emulateur is not None and not emulateur.is_file():
        print("émulateur absent : %s" % emulateur, file=sys.stderr)
        return 2

    lignes = []
    rouges = 0
    for nom, commande, job in COMMANDES:
        argv_enfant = [sys.executable] + ([str(emulateur)] if emulateur else []) + list(commande)
        journal = sortie / ("%s-%s.log" % (args.prefixe, nom))
        epilogue = sortie / ("%s-%s.epilogue" % (args.prefixe, nom))
        env = dict(os.environ)
        env["P24_202_EMUL_EPILOGUE"] = str(epilogue)
        debut = time.time()
        with open(journal, "wb") as f:
            try:
                rc = subprocess.run(argv_enfant, cwd=str(travail), stdout=f,
                                    stderr=subprocess.STDOUT, timeout=args.delai_max,
                                    env=env).returncode
            except subprocess.TimeoutExpired:
                rc = "TIMEOUT"
        texte = journal.read_bytes().decode("utf-8", errors="replace")
        ran, verdict, nb_rouges = resume_de(texte)
        compte = "-"
        if epilogue.exists():
            lignes_epilogue = [l for l in epilogue.read_text(encoding="utf-8", errors="replace").splitlines() if l]
            if lignes_epilogue:
                # La ligne entiere : les deux compteurs, jamais l'un sans l'autre. Une coupe fixe
                # masquait le second des que le premier comptait deux chiffres.
                compte = lignes_epilogue[-1].replace("EMULATION : ", "")
        if rc != 0:
            rouges += 1
        ligne = ("%-25s rc=%-8s ran=%-14s verdict=%-22s rouges=%-2d job=%-28s | %-74s %6.1fs"
                 % (nom, rc, ran, verdict, nb_rouges, job, compte, time.time() - debut))
        print(ligne, flush=True)
        lignes.append(ligne)
    (sortie / ("%s-resume.txt" % args.prefixe)).write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("résumé : %s" % (sortie / ("%s-resume.txt" % args.prefixe)))
    print("commandes rouges : %d sur %d" % (rouges, len(COMMANDES)))
    return 0 if rouges == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
