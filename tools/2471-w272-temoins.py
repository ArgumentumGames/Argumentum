#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-72 (#2471) -- temoins du selftest du lanceur de pose (tools/2471-w255-pose.py).

Un selftest vert ne dit pas ce qu'il verrait sans le correctif qu'il couvre. Ce script le dit :
il ecrit des COPIES du lanceur dans un dossier jetable, applique a chacune les transformations
nommees ci-dessous (retirer un correctif, ou muter une ligne), y joue `selftest` et compare ce
que la copie a vu a ce qu'elle doit voir.

  sans-garde     retire la garde de classe : une porte bloquante que la passe n'a pas emise ne
                 vaut plus un NON CONFORME
  sans-emission  retire en plus l'emission NON MESURE de la porte sauvegardes en apres : le
                 selftest du 14/12 avec le lanceur du 13/12
  m1             en check, le lanceur appelle l'outil une fois de plus, AVEC --apply
  m2             en check, le lanceur n'appelle plus l'outil du tout
  sonde          le filtre de la contre-revue po-2024 du 13/12 (any(...) sur argv) a la place de
                 l'assertion vide du 13/12 -- ne s'applique qu'au lanceur d'avant

Deux lois. Une transformation qui ne s'applique pas EXACTEMENT une fois, ou qui ne change rien,
est une erreur (exit 2) : le temoin ne dit plus rien, il ne dit pas « tout va bien ». Une copie
qui voit autre chose que prevu rend exit 1 : un mutant qui ne rougit plus est une perte.

Aucune base, aucun reseau, aucun depot servi : chaque copie recoit un seul argument, selftest.

usage : 2471-w272-temoins.py --lanceur <2471-w255-pose.py a eprouver>
                                   [--avant <celui de master>] [--sortie <dossier des copies, conserve>]
"""
import argparse
import difflib
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

NOM = "2471-w255-pose.py"
LIGNE_BLANC = '    porte("blanc", porte_blanc(ctx, lancer, "POSEE" if mode == "apres" else "AVANT"))\n'
M1 = ('    if mode == "check":\n'
      '        lancer(args_outil(ctx) + ["--apply", "--backup-dir", str(ctx.dossier)], cwd=ctx.dossier)\n')
M2 = ('    if mode != "check":\n'
      '        porte("blanc", porte_blanc(ctx, lancer, "POSEE" if mode == "apres" else "AVANT"))\n')
ASSERTION_VIDE = ('               and not [x for x in appels if pathlib.Path(x[0]).name == pathlib.Path(OUTIL).name])\n')
ASSERTION_SONDE = ('               and not [x for x in appels if any(pathlib.Path(a).name == pathlib.Path(OUTIL).name'
                   ' for a in x)])\n')
GARDE = (
    '    def non_mesurees():\n'
    '        """Portes bloquantes du mode que la passe n\'a pas emises : faibles() ne voit que les portes emises."""\n'
    '        emises = {p["porte"] for p in J["portes"]}\n'
    '        return [nom for nom in BLOQUANTES[mode] if nom not in emises]\n'
    '\n')
VERDICT_LECTURE = (
    '    # En apply, garde_apres, blanc_apres et sauvegardes ne sont emises qu\'apres l\'ecriture.\n'
    '    manquantes = non_mesurees() if mode != "apply" else []\n'
    '    if faibles() or manquantes:\n'
    '        motif = ", ".join(faibles() + manquantes)\n')
VERDICT_LECTURE_AVANT = (
    '    if faibles():\n'
    '        motif = ", ".join(faibles())\n')
VERDICT_APRES = (
    '    if faibles() or non_mesurees():\n'
    '        return fin(3, "POSE COMMITEE, CONTROLE APRES NON CONFORME (%s) -- ne rien rejouer : lire le journal"\n'
    '                     % ", ".join(faibles() + non_mesurees()), "apply")\n')
VERDICT_APRES_AVANT = (
    '    if faibles():\n'
    '        return fin(3, "POSE COMMITEE, CONTROLE APRES NON CONFORME (%s) -- ne rien rejouer : lire le journal"\n'
    '                     % ", ".join(faibles()), "apply")\n')
APRES = (
    '    if mode == "apres":\n'
    '        if ctx.backup_dir is None:\n'
    '            porte("sauvegardes", ("NON MESURE", "--backup-dir absent : les valeurs d\'avant n\'ont pas ete regardees"))\n'
    '        else:\n'
    '            J["sauvegardes"] = inventaire(ctx.backup_dir)\n'
    '            porte("sauvegardes", porte_sauvegardes(ctx.backup_dir))\n')
APRES_AVANT = (
    '    if mode == "apres" and ctx.backup_dir is not None:\n'
    '        J["sauvegardes"] = inventaire(ctx.backup_dir)\n'
    '        porte("sauvegardes", porte_sauvegardes(ctx.backup_dir))\n')

# (nom, source, transformations dans l'ordre, nombre d'ECHEC attendu, un extrait du nom de chaque cas attendu)
TEMOINS = (
    ("lanceur d'avant", "avant", (), 0, ()),
    ("lanceur d'avant + sonde po-2024", "avant", ("sonde",), 1, ("check seul",)),
    ("lanceur d'avant + m1 : check ecrit", "avant", ("m1",), 0, ()),
    ("lanceur d'avant + m2 : check n'appelle plus l'outil", "avant", ("m2",), 0, ()),
    ("lanceur eprouve", "lanceur", (), 0, ()),
    ("lanceur eprouve sans garde de classe", "lanceur", ("sans-garde",), 2,
     ("lecture seule : une porte bloquante", "apply : une porte bloquante")),
    ("lanceur eprouve sans correctif R2 (selftest seul)", "lanceur", ("sans-garde", "sans-emission"), 3,
     ("apres sans --backup-dir", "lecture seule : une porte bloquante", "apply : une porte bloquante")),
    ("lanceur eprouve + m1 : check ecrit", "lanceur", ("m1",), 1, ("check seul",)),
    ("lanceur eprouve + m2 : check n'appelle plus l'outil", "lanceur", ("m2",), 1, ("check seul",)),
)
TRANSFORMATIONS = {
    "sans-garde": ((GARDE, ""), (VERDICT_LECTURE, VERDICT_LECTURE_AVANT), (VERDICT_APRES, VERDICT_APRES_AVANT)),
    "sans-emission": ((APRES, APRES_AVANT),),
    "m1": ((LIGNE_BLANC, LIGNE_BLANC + M1),),
    "m2": ((LIGNE_BLANC, M2),),
    "sonde": ((ASSERTION_VIDE, ASSERTION_SONDE),),
}


def transformer(texte, noms):
    """Applique chaque remplacement ; il doit tomber exactement une fois et changer le texte."""
    for nom in noms:
        for ancien, nouveau in TRANSFORMATIONS[nom]:
            fois = texte.count(ancien)
            if fois != 1:
                raise ValueError("la transformation %s ne s'applique pas exactement une fois (%d fois) : "
                                 "le lanceur a change, le temoin ne dit plus rien" % (nom, fois))
            texte = texte.replace(ancien, nouveau)
    return texte


def jouer(copie):
    p = subprocess.run([sys.executable, "-X", "utf8", "-I", str(copie), "selftest"],
                       capture_output=True, timeout=900)
    sortie = (p.stdout + p.stderr).decode("utf-8", "replace")
    echecs = [l[len("  ECHEC "):].strip() for l in sortie.splitlines() if l.startswith("  ECHEC ")]
    m = re.search(r"^SELFTEST: (\d+)/(\d+) OK\s*$", sortie, re.M)
    return p.returncode, ("%s/%s" % m.groups() if m else "sans ligne SELFTEST"), echecs, "Traceback" in sortie


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(
        description="W2-72 (#2471) : temoins du selftest du lanceur de pose. Aucune base, aucun reseau.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lanceur", required=True, help="le 2471-w255-pose.py a eprouver")
    ap.add_argument("--avant", help="le meme fichier avant les correctifs (git show <ref>:tools/2471-w255-pose.py)")
    ap.add_argument("--sortie", help="dossier des copies ; absent : un dossier jetable, supprime a la fin")
    a = ap.parse_args(argv)
    sources = {}
    for cle, chemin in (("lanceur", a.lanceur), ("avant", a.avant)):
        if chemin:
            try:
                sources[cle] = pathlib.Path(chemin).read_bytes().decode("utf-8").replace("\r\n", "\n")
            except (OSError, UnicodeDecodeError) as e:
                print("ERREUR : %s illisible (%s)" % (chemin, type(e).__name__))
                return 2
    dossier = pathlib.Path(a.sortie) if a.sortie else pathlib.Path(tempfile.mkdtemp(prefix="w272-temoins-"))
    dossier.mkdir(parents=True, exist_ok=True)
    vus, conformes, erreur = 0, 0, False
    try:
        for n, (nom, source, transformations, attendu, extraits) in enumerate(TEMOINS, 1):
            if source not in sources:
                continue
            vus += 1
            try:
                texte = transformer(sources[source], transformations)
            except ValueError as e:
                print("ERREUR : %s -- %s" % (nom, e))
                erreur = True
                continue
            original = sources[source].splitlines()
            changes = sum(1 for l in difflib.unified_diff(original, texte.splitlines(), lineterm="", n=0)
                          if l[:1] in "+-" and l[:3] not in ("+++", "---"))
            if transformations and not changes:
                print("ERREUR : %s -- la transformation ne change aucune ligne" % nom)
                erreur = True
                continue
            copie = dossier / ("%02d" % n) / NOM
            copie.parent.mkdir(parents=True, exist_ok=True)
            copie.write_bytes(texte.encode("utf-8"))
            code, compte, echecs, plante = jouer(copie)
            attendus = list(extraits)
            # Un ECHEC vu = un extrait attendu, un seul a un seul ; aucun ECHEC hors sujet.
            sans_pair = [x for x in echecs if not any(e in x for e in attendus)]
            for x in echecs:
                for e in list(attendus):
                    if e in x:
                        attendus.remove(e)
                        break
            bon = (not plante and code == (0 if attendu == 0 else 1) and compte != "sans ligne SELFTEST"
                   and len(echecs) == attendu and not attendus and not sans_pair)
            conformes += int(bon)
            print("%s %02d %s : %s, SELFTEST %s, %d ECHEC pour %d attendu(s), %d ligne(s) changee(s)" % (
                "  OK    " if bon else "  ECHEC ", n, nom, "plante" if plante else "exit %d" % code,
                compte, len(echecs), attendu, changes))
            for x in echecs:
                print("           ECHEC vu : " + x)
            for e in attendus + sans_pair:
                print("           %s : %s" % ("ECHEC attendu, non vu" if e in attendus else "ECHEC hors sujet", e))
    finally:
        if not a.sortie:
            shutil.rmtree(dossier, ignore_errors=True)
    print("TEMOINS: %d/%d conformes" % (conformes, vus))
    return 2 if erreur else (0 if conformes == vus and vus else 1)


if __name__ == "__main__":
    sys.exit(main())
