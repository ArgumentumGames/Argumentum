#!/usr/bin/env python3
"""The SOURCE mutations of tools/2457-p23-69-app60-schema.py, played in CI (P23-85, #2457).

Run with no argument: the ten mutations. Run with --self-test: this harness's own
verdicts, on literals and on a healthy patient.

WHY A SOURCE MUTATION, AND NOT ONE MORE CONTROL IN THE TOOL. The tool's --self-test
already plays six DATA mutants (a rowset altered in memory). What #2519 left open is
a mutation of the TOOL itself: the column gate disabled, the filter of deleted types
removed, a relation joined on EntityId, a DML statement slipped behind a SELECT. A
bench inside the tool cannot play those against the tool -- it would have to mutate
the running code, and would mutate itself. So this harness COPIES the tool, applies
ONE textual change (each anchor must occur EXACTLY once: a mutation that no longer
applies must fail loudly, never pass for a survivor), runs the copy as a process, and
reads the copy's own bench:

  - the healthy tool must say PASS first (the control of the control); otherwise the
    harness refuses with exit 2, because a red bench would make every mutation look
    killed;
  - a mutation must make the bench FAIL, on EXACTLY the controls written by hand for
    it below. A mutant caught by a control other than the one watching its guard is
    caught by accident, and is reported as such (AILLEURS);
  - the number of controls must not change: a mutant that removes checks is not a
    killed mutant (SANS BILAN).

WHAT THIS PROVES, AND WHAT IT DOES NOT. It proves that each of the guards is
ALIVE in CI: neutralise it in the source and the bench goes red, without anyone
reading the diff (the R2 of NanoClaw on #2519: the living proof of a guard is a CI
run, not a table in a document). It does NOT prove that the T-SQL runs on SQL Server
(nothing here runs T-SQL), nor that the guards are complete: they refuse what they
list. Vocabulary: ROUGE = the bench failed, VERT = it stayed green.

Execution condition: standard library, offline, no database server, ~8 s. Each
mutated copy lives in a temporary directory removed at exit; the working tree is
never written.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

TOOL = pathlib.Path(__file__).resolve().parent / '2457-p23-69-app60-schema.py'

BENCH = re.compile(r'AUTOTEST: (PASS|FAIL) \((\d+) controles, (\d+) rouges\)')

# (label, what the mutation does, anchors, the controls that MUST be red).
# An anchor is (text, replacement) and must occur EXACTLY once in the source.
MUTANTS = (
    ('M1', 'la porte des colonnes desactivee',
     (("    if missing:\n", "    if False and missing:\n"),),
     frozenset({
         'mutant E (ContentTypeId renomme en AttributeSetId) : la porte refuse et nomme la colonne',
         'CLI colonnes renommees : code 2, refus nomme ContentTypeId et AttributeSetId',
         # P23-86: the dimensions half of the same gate. A gate that cannot refuse
         # must not look green on the two controls that exist to prove it refuses.
         "porte : la liste du dessin 2021 (CultureCode) est refusee et nomme ExternalKey",
         'CLI liste 2021 des dimensions : code 2, refus nomme ExternalKey et CultureCode',
     })),

    ('M2', 'le filtre des types supprimes retire (live = list(types))',
     (("    live = [t for t in types if not t.get('deleted_id')]\n", '    live = list(types)\n'),),
     frozenset({
         "sain : 3 types vivants de l'app 60 (999 supprime et 61 ecartes)",
         'sain : ni type ni champ supprime dans le document',
     })),

    ('M3', 'la relation jointe sur EntityId au lieu de EntityGuid (les deux dialectes)',
     (("'guid': 'CONVERT(nvarchar(64), e.EntityGuid)'", "'guid': 'CONVERT(nvarchar(64), e.EntityId)'"),
      ("'guid': 'e.EntityGuid',", "'guid': 'e.EntityId',")),
     frozenset({
         'sain : code 0',
         'sain : relation Parent -> Game Rule (id 377), 1 entite',
         'CLI report : code 0 et RESULTAT: 0',
     })),

    ('M4', "un UPDATE derriere le SELECT de dimensions (le m3 d'ai-01, #2519)",
     (('        "ORDER BY DimensionId")',
       '        "ORDER BY DimensionId; UPDATE TsDynDataValue SET Value = NULL")'),),
     frozenset({
         'temoin : les 7 textes passent la porte ET la garde des instructions, puis sont joues',
         'sain : les codes de culture sont lus dans ExternalKey (fr-FR, en-US), pas dans Name',
         "sain : la racine Culture, sans ExternalKey, est rendue sans code (ce n'est pas une langue)",
         'emission : 6 requetes (tsql) sous la garde des instructions',
         'emission : 6 requetes (sqlite) sous la garde des instructions',
         'emission : chaque texte emis repasse la garde des instructions',
         'CLI sql --columns-json : code 0, 6 blocs qui passent la garde',
     })),

    ('M5', 'le moteur de la garde aveugle (single_statement_problem rend toujours None)',
     (('    _tokens, problem = lex_statement(sql)\n    return problem\n', '    return None\n'),),
     frozenset({
         "garde : a l'emission, un DML derriere le SELECT de dimensions est refuse (le m3 d'ai-01)",
         'garde : refuse deux instructions (point-virgule) (5 cas)',
         'garde : refuse un commentaire (3 cas)',
         "garde : refuse un en-tete qui n'est pas SELECT (5 cas)",
         'garde : refuse un mot-cle reserve hors READ_KEYWORDS (7 cas)',
         'garde : refuse un caractere hors grammaire ou un litteral non ferme (5 cas)',
         'garde : refuse une requete vide (2 cas)',
         # the read of the printed text calls the same engine: blind it, and the read
         # stops naming a block whose body carries two instructions.
         "relecture de l'impression : un bloc sans terminateur et un bloc a deux instructions sont nommes",
     })),

    ('M6', "la garde debranchee a l'emission (one_select ne refuse plus)",
     (('    problem = single_statement_problem(sql)\n'
       '    if problem:\n'
       "        raise Refusal('requete «%s» refusee par la garde des instructions : %s' % (name, problem))\n"
       '    return sql\n', '    return sql\n'),),
     frozenset({
         "garde : a l'emission, un DML derriere le SELECT de dimensions est refuse (le m3 d'ai-01)",
     })),

    # The three blind angles ai-01 found on #2524 (a9, a10, a11), kept as mutants so
    # that their case stays: a greedy token class lets the `;` disappear into a
    # bracket identifier or a literal, and the read of the printed text can stop
    # naming what is wrong without any control noticing.
    ('M7', "l'identifiant entre crochets rendu gourmand (angle mort a10 de #2524)",
     (("    r'|(?P<qid>\"[^\"]*\"|\\[[^\\]]*\\])'",
       "    r'|(?P<qid>\"[^\"]*\"|\\[.*\\])'"),),
     frozenset({
         'garde : refuse deux instructions (point-virgule) (5 cas)',
     })),

    ('M8', "le litteral rendu gourmand (angle mort a11 de #2524)",
     (("    r\"|(?P<str>'(?:[^']|'')*')\"",
       "    r\"|(?P<str>'.*')\""),),
     frozenset({
         'garde : refuse deux instructions (point-virgule) (5 cas)',
     })),

    ('M9', "la relecture de l'impression ne nomme plus un bloc a deux instructions (angle mort a9 de #2524)",
     (("        if problem:\n            bad.append('%s : %s' % (name, problem))\n",
       "        if False:\n            bad.append('%s : %s' % (name, problem))\n"),),
     frozenset({
         "relecture de l'impression : un bloc sans terminateur et un bloc a deux instructions sont nommes",
     })),

    ('M10', "la relecture de l'impression ne nomme plus un bloc sans terminateur (angle mort a9 de #2524)",
     (("        if not text.endswith(';'):\n", "        if False:\n"),),
     frozenset({
         "relecture de l'impression : un bloc sans terminateur et un bloc a deux instructions sont nommes",
     })),
)


class Instrument(Exception):
    """The harness cannot play: a missing anchor, a patient that does not pass."""


def mutate(source, pairs, label):
    """`source` with every (anchor, replacement) applied, or Instrument."""
    for anchor, replacement in pairs:
        seen = source.count(anchor)
        if seen != 1:
            raise Instrument('%s : ancre presente %d fois (il en faut exactement une) : %r'
                             % (label, seen, anchor.strip()[:70]))
        source = source.replace(anchor, replacement)
    return source


def run_tool(path):
    p = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(path), '--self-test'],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def bench(out):
    """(controls, reds) of the summary the copy printed, or None when it printed no
    summary at all -- a crash, or a refusal of the command line."""
    m = BENCH.search(out)
    return (int(m.group(2)), int(m.group(3))) if m else None


def red_labels(out):
    """The labels of the red controls, as the bench printed them (its own format:
    '[ROUGE] label' then, on a failure only, '  (detail)')."""
    found = set()
    for line in out.splitlines():
        if line.startswith('[ROUGE] '):
            found.add(line[len('[ROUGE] '):].split('  (')[0])
    return found


def verdict(returncode, out, expected, controls):
    """What one run of a mutated copy says: (state, detail)."""
    summary = bench(out)
    if summary is None:
        return 'SANS BILAN', 'aucun bilan dans la sortie (exit %d)' % returncode
    count, reds = summary
    if returncode == 0:
        return 'VERT', 'le banc reste vert'
    if count != controls:
        return 'SANS BILAN', 'bilan sur %d controles au lieu de %d' % (count, controls)
    actual = red_labels(out)
    if reds != len(actual):
        return 'SANS BILAN', 'le resume compte %d rouges, la sortie en nomme %d' % (reds, len(actual))
    if actual == expected:
        return 'ROUGE', ', '.join(sorted(actual))
    missing = sorted(expected - actual)
    if missing:
        return 'AILLEURS', 'rouge sans %s' % missing
    return 'AILLEURS', 'rouge au-dela de la liste : %s' % sorted(actual - expected)


def run():
    if not TOOL.is_file():
        print('REFUS: outil introuvable : %s' % TOOL)
        return 2
    source = TOOL.read_text(encoding='utf-8')
    returncode, out, _err = run_tool(TOOL)
    summary = bench(out)
    if returncode != 0 or summary is None or summary[1]:
        print("REFUS: l'outil sain ne passe pas son banc (exit %d, bilan %s)" % (returncode, summary))
        print('\n'.join(out.splitlines()[-15:]))
        return 2
    controls = summary[0]
    survivors = []
    with tempfile.TemporaryDirectory(prefix='p2385-mut-') as tmp:
        for label, title, pairs, expected in MUTANTS:
            try:
                mutated = mutate(source, pairs, label)
            except Instrument as exc:
                print('[ANCRE] %s %s : %s' % (label, title, exc))
                survivors.append(label)
                continue
            copy = pathlib.Path(tmp) / ('%s-schema.py' % label.lower())
            copy.write_text(mutated, encoding='utf-8')
            returncode, out, _err = run_tool(copy)
            state, detail = verdict(returncode, out, expected, controls)
            print('[%s] %s %s' % (state, label, title))
            if state != 'ROUGE':
                print('        %s' % detail)
                survivors.append(label)
    print('')
    print('MUTATIONS: %s (%d mutants, %d non rouges)'
          % ('PASS' if not survivors else 'FAIL', len(MUTANTS), len(survivors)))
    return 0 if not survivors else 1


def self_test():
    checks = []

    def check(label, ok, detail=''):
        checks.append((label, bool(ok), detail))

    controls = 40
    red_out = ('[OK]   a\n[ROUGE] b\n[ROUGE] c\n\n'
               'AUTOTEST: FAIL (%d controles, 2 rouges)\n' % controls)
    cases = (
        ('un banc vert : le mutant survit',
         verdict(0, 'AUTOTEST: PASS (%d controles, 0 rouges)\n' % controls,
                 frozenset({'b'}), controls), 'VERT'),
        ('les rouges ecrits a la main : tue',
         verdict(1, red_out, frozenset({'b', 'c'}), controls), 'ROUGE'),
        ('un rouge attendu qui manque : rouge ailleurs',
         verdict(1, red_out, frozenset({'b', 'c', 'd'}), controls), 'AILLEURS'),
        ('un rouge de trop : rouge ailleurs',
         verdict(1, red_out, frozenset({'b'}), controls), 'AILLEURS'),
        ('un plantage sans bilan : sans bilan',
         verdict(1, 'Traceback (most recent call last):\nValueError: x\n',
                 frozenset({'b'}), controls), 'SANS BILAN'),
        ('un bilan sur un autre nombre de controles : sans bilan',
         verdict(1, red_out, frozenset({'b', 'c'}), controls + 1), 'SANS BILAN'),
        ('un refus de la ligne de commande : sans bilan',
         verdict(2, 'usage: ...\n', frozenset({'b'}), controls), 'SANS BILAN'),
    )
    for label, (state, _detail), wanted in cases:
        check(label, state == wanted, state)

    try:
        mutate('aucune ancre ici\n', (('ancre absente', ''),), 'M0')
        check('une ancre absente est un instrument casse, jamais un survivant', False, 'aucune exception')
    except Instrument as exc:
        check('une ancre absente est un instrument casse, jamais un survivant',
              'ancre presente 0 fois' in str(exc), str(exc))

    # Handed the HEALTHY tool, every mutant must read VERT. Without this, a harness
    # that always printed ROUGE would pass for a proof of anything.
    if not TOOL.is_file():
        check("temoin : l'outil est la", False, str(TOOL))
    else:
        returncode, out, _err = run_tool(TOOL)
        summary = bench(out)
        check("temoin : l'outil sain passe son banc",
              returncode == 0 and summary is not None and summary[1] == 0, (returncode, summary))
        if summary:
            states = [verdict(returncode, out, expected, summary[0])[0]
                      for _label, _title, _pairs, expected in MUTANTS]
            check('temoin : devant le banc sain, les %d mutants lisent VERT' % len(MUTANTS),
                  set(states) == {'VERT'}, states)

    failed = [c for c in checks if not c[1]]
    for label, ok, detail in checks:
        print('%s %s%s' % ('[OK]  ' if ok else '[ROUGE]', label,
                           ('  (' + str(detail) + ')') if detail and not ok else ''))
    print('')
    print('AUTOTEST: %s (%d controles, %d rouges)'
          % ('PASS' if not failed else 'FAIL', len(checks), len(failed)))
    return 0 if not failed else 1


if __name__ == '__main__':
    if '--self-test' in sys.argv[1:]:
        sys.exit(self_test())
    sys.exit(run())
