#!/usr/bin/env python3
"""Banc hors ligne de tools/2581-p24-147-compte-cles-base.py (#2581, P24-147).

Bibliotheque standard seule. Aucune base reelle, aucun reseau : le jeu fictif est
une base SQLite en memoire, jouee par les requetes TELLES QUE l'outil les imprime
(porte des colonnes et garde des instructions traversees).

Chaque mutant est joue sur une COPIE du fichier : un mutant qui survit accuse le
banc, pas l'outil. Un mutant n'est credite tue que si l'autotest de l'outil sain
est vert.

    python -I tools/test_2581-p24-147-compte-cles-base.py
"""
import contextlib
import io
import os
import sys
import types

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2581-p24-147-compte-cles-base.py")

with open(OUTIL, encoding="utf-8") as fh:
    SRC = fh.read()

MUT = {}


def mutant(nom, aiguille, remplacement, n=1):
    assert SRC.count(aiguille) == n, (nom, SRC.count(aiguille), aiguille)
    MUT[nom] = (aiguille, remplacement, n)


def instrument(src):
    """Le fichier, execute dans son propre module (le mutant n'est jamais ecrit sur
    le disque)."""
    m = types.ModuleType("compte_cles_2581")
    m.__file__ = OUTIL
    exec(compile(src, OUTIL, "exec"), m.__dict__)
    return m


def autotest(m):
    """Le code de sortie de l'autotest de l'outil (0 = tous les controles verts)."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            rc = m.self_test()
    except BaseException:
        return 1, out.getvalue()
    return rc, out.getvalue()


def cli(m, argv):
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.main(list(argv))
    except SystemExit as exc:
        rc = exc.code
    return rc, out.getvalue(), err.getvalue()


# ------------------------------------------------------------------------ mutants
# Une aiguille par comportement : le mutant coupe une ligne, le controle qui la
# regarde doit rougir.
mutant("absentes-comptees-zero", "    absentes = len(entities - with_key)", "    absentes = 0")
mutant("cle-vide-ignoree", "            vides.add(eid)", "            pass")
mutant("valeur-en-double-invisible", "if len(rows) > 1)", "if False)")
mutant("collision-jamais", "if len(v) > langs}", "if len(v) > 99}")
mutant("releve-partiel-ignore", "    if attendu_entites is not None and len(entities) != attendu_entites:",
       "    if False:")
mutant("distinctes-biaise", "    distinctes = len(valeurs)", "    distinctes = len(valeurs) + 1")
mutant("cle-vide-comptée-comme-une-cle",
       "        if str(val) == '':\n            continue          # une cle vide n'est pas une cle : elle est comptee a part",
       "        if False:\n            continue")
mutant("champ-declare-toujours", "    declare = field in champs", "    declare = True")
mutant("type-absent-ignore", "    if t is None:", "    if False:")
mutant("dml-derriere-le-select", "ORDER BY e.EntityId\"", "ORDER BY e.EntityId; UPDATE TsDynDataValue SET Value = NULL\"")
mutant("attendu-ignore", "    if attendu is not None and distinctes != attendu:",
       "    if False:")


def main():
    checks = []

    def check(label, ok, detail=''):
        checks.append((label, bool(ok), detail))

    sain = instrument(SRC)
    rc, out = autotest(sain)
    check("outil sain : autotest vert (%d controles)" % out.count('[OK]'), rc == 0,
          out[-400:] if rc else '')

    survivors = []
    for nom in sorted(MUT):
        aiguille, remplacement, _n = MUT[nom]
        src = SRC.replace(aiguille, remplacement)
        if src == SRC:
            survivors.append('%s : la mutation n\'a rien change' % nom)
            continue
        m = instrument(src)
        rc, out = autotest(m)
        if rc == 0:
            survivors.append('%s : SURVIVANT' % nom)
        check('mutant %s : rouge' % nom, rc != 0, out[-200:])

    # la ligne de commande elle-meme
    rc, out, err = cli(sain, ['sql', '--only', 'columns'])
    check('CLI sql --only columns : code 0, un SELECT',
          rc == 0 and out.startswith('-- columns') and 'INFORMATION_SCHEMA.COLUMNS' in out,
          (rc, err[:120]))
    rc, out, err = cli(sain, ['sql'])
    check('CLI sql sans --columns-json : code 2, refus nomme',
          rc == 2 and 'columns-json' in err, (rc, err[:120]))
    rc, out, err = cli(sain, ['report', '--dir', os.path.join(ICI, 'dossier-inexistant')])
    check('CLI report sur un dossier absent : code 2, refus nomme',
          rc == 2 and 'REFUS' in err, (rc, err[:120]))

    failed = [c for c in checks if not c[1]]
    for label, ok, detail in checks:
        print('%s %s%s' % ('[OK]  ' if ok else '[ROUGE]', label,
                           ('  (' + str(detail) + ')') if detail and not ok else ''))
    print('')
    print('BANC: %s (%d controles, %d rouges, %d mutants joues, %d survivants)'
          % ('PASS' if not failed else 'FAIL', len(checks), len(failed), len(MUT), len(survivors)))
    for s in survivors:
        print('  SURVIVANT : %s' % s)
    return 0 if not failed else 1


if __name__ == '__main__':
    sys.exit(main())
