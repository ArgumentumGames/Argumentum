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


def instrument(src, ou=None):
    """Le fichier, execute dans son propre module (le mutant n'est jamais ecrit sur
    le disque). `ou` permet de faire croire a l'outil qu'il est seul dans un
    dossier : la garde de P23-69 devient introuvable, ce qui doit etre un refus
    nomme et non un traceback."""
    m = types.ModuleType("compte_cles_2581")
    m.__file__ = ou or OUTIL
    exec(compile(src, m.__file__, "exec"), m.__dict__)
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
# --- mutants de la revue structurelle du 23/12 (0 P1 / 3 P2 / 3 P3) -------
mutant("attendu-type-inconnu-ignore", "    if inconnus:", "    if False:")
mutant("seuil-collision-inclusif", "if len(v) > langs}", "if len(v) >= langs}")
mutant("sortorder-non-requise",
       "'TsDynDataAttribute': ('AttributeId', 'StaticName', 'Type', 'SortOrder',\n"
       "                                          'ContentTypeId', 'TransDeletedId')},",
       "'TsDynDataAttribute': ('AttributeId', 'StaticName', 'Type',\n"
       "                                          'ContentTypeId', 'TransDeletedId')},")
mutant("porte-colonnes-muette", "                missing.append('%s.%s' % (table, c))", "                pass")
mutant("ligne-non-objet-toleree", "        if not isinstance(obj, dict):", "        if False:")
mutant("non-utf8-tolere", "    except UnicodeDecodeError as exc:", "    except LookupError as exc:")
mutant("garde-absente-silencieuse", "    if not chemin.is_file():", "    if False:")
mutant("homonymes-ignores", "    if len(vivants) > 1:", "    if False:")
mutant("schema-non-filtre", "  AND TABLE_SCHEMA IN (SCHEMA_NAME(), 'dbo')\\n", "")
mutant("note-casse-absente", "    out.append(NOTE_CASSE)", "    pass")
mutant("utf-16-sans-bom-tolere", "    if '\\x00' in texte:", "    if False:")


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

    # l'outil SEUL dans son dossier : la garde de P23-69 est introuvable. Cela
    # doit etre un refus nomme (code 2), jamais un traceback qui sortirait 1 —
    # le code d'un controle rouge, alors qu'aucun controle n'a tourne.
    seul = instrument(SRC, os.path.join(ICI, 'dossier-sans-garde', os.path.basename(OUTIL)))
    rc, out, err = cli(seul, ['--self-test'])
    check('outil sans la garde P23-69 : refus nomme (code 2), pas un traceback',
          rc == 2 and 'REFUS' in err and 'Traceback' not in err, (rc, err[:160]))
    rc, out, err = cli(seul, ['sql', '--only', 'columns'])
    check('outil sans la garde P23-69 : sql --only columns refuse en nommant la garde',
          rc == 2 and 'REFUS' in err and 'P23-69' in err, (rc, err[:160]))

    # un --attendu dont le nom de type est inconnu : refuse, pas ignore en silence
    refuse, msg = False, ''
    try:
        sain.valider_attendus({'Falacy': 99})
    except sain.Refusal as exc:
        refuse, msg = True, str(exc)
    check('--attendu sur un type inconnu : refus nomme (le type est nomme)',
          refuse and 'Falacy' in msg and 'Fallacy' in msg, msg[:160])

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
