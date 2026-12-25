#!/usr/bin/env python3
"""Temoins du banc de P24-155 : le banc de tools/test_2581-p24-147-compte-cles-base.py
vu par ses propres inverses. HORS CI (deux minutes) : la CI joue le banc, ceci
joue ce que le banc ne peut pas se jouer a lui-meme sans recursion.

1. CHAQUE CLAUSE DU CONTRAT, SEULE, voit-elle son mutant ?
   Le contrat d'un mutant est reduit a une seule de ses clauses, la garde de
   forme est neutralisee (elle exige sinon un controle d'autotest ET une issue de
   production), et le banc est rejoue ENTIER. Attendu : le mutant est VU — ligne
   « [OK]   mutant X : VU par ses controles nommes ». Une clause qui ne verrait
   pas son mutant seule serait une clause morte du contrat.
2. LA GARDE DE FORME, MUTEE : une mutation du banc par controle de forme.
   Attendu, pour chacune : le banc mute n'est PAS vert ; et CHAQUE controle
   « forme du contrat » est rougi par AU MOINS UNE mutation — sinon ce controle
   n'a pas d'inverse.

Tout se joue en memoire, sur des modules charges puis modifies : rien n'est ecrit.

    python -X utf8 -I tools/2581-p24-155-temoins-contrat-banc.py

Codes de sortie : 0 (conforme), 1 (un ecart, nomme).
"""
import contextlib
import io
import os
import sys
import time
import types

ICI = os.path.dirname(os.path.abspath(__file__))
BANC = os.path.join(ICI, "test_2581-p24-147-compte-cles-base.py")

with open(BANC, encoding="utf-8") as fh:
    SRC = fh.read()

PREFORME = 'forme du contrat : '


def charge(src=SRC):
    """Le banc, execute dans son propre module (jamais ecrit sur le disque)."""
    m = types.ModuleType("banc_2581")
    m.__file__ = BANC
    exec(compile(src, BANC, "exec"), m.__dict__)
    return m


def jouer(m, **kwargs):
    """Une partie entiere du banc : code de sortie, lignes, plantage nomme.

    `temoins=False` pour la partie 1 : les controles de forme y seraient FAUX
    (garde neutralisee) et le contrat fautif du controle « CODE 2 » serait joue
    comme un mutant. La garde de forme, elle, est mesuree partie 2, mutee."""
    out = io.StringIO()
    crash = ''
    try:
        with contextlib.redirect_stdout(out):
            rc = m.main(**kwargs)
    except BaseException as exc:
        rc, crash = None, '%s: %s' % (type(exc).__name__, exc)
    lignes = out.getvalue().splitlines()
    return {'rc': rc, 'crash': crash, 'lignes': lignes,
            'bilan': [l for l in lignes if l.startswith('BANC:')],
            'rouges': [l for l in lignes if l.startswith('[ROUGE]')]}


def sans_garde(m):
    """La garde de forme neutralisee : la question posee est celle du MUTANT VU.

    Le bloc de temoins de forme du banc (TEMOINS_FORME) est retire aussi : sans
    la garde, ces 13 contrats fautifs ne sont plus interceptes et partent en
    mutant-run — 13 [ROUGE] « mutant … » + la vacuite, qui n'ont rien a voir avec
    la clause mesuree. Ce bloc est mesure a part, partie 2 (garde mutee)."""
    m.valider_contrat = lambda contrat=None, grain=None: []
    m.TEMOINS_FORME = ()
    return m


# Une mutation du BANC par controle de forme : (nom, aiguille, remplacement,
# controles « forme du contrat » qui doivent rougir).
# Le premier est a part : une garde qui refuse TOUT fait sortir `main` en code 2,
# nommee, AVANT tout mutant joue et avant l'impression des controles — il n'y a
# donc pas de controle rouge a attendre, c'est le code 2 qui est mesure.
MUTATIONS = (
    ('garde-qui-refuse-tout',
     "    problemes = []\n    if set(grain) != set(contrat):",
     "    problemes = ['la garde refuse tout']\n    if set(grain) != set(contrat):",
     ()),
    ('liste-vide-toleree',
     "        if not isinstance(clauses, tuple) or not clauses:", "        if False:",
     ('une liste de clauses VIDE',)),
    ('clause-sans-virgule-toleree',
     "        if any(not isinstance(c, tuple) for c in clauses):", "        if False:",
     ('une clause sans virgule',)),
    ('controle-autotest-facultatif',
     "        if not any(c[0] == 'auto' for c in clauses):", "        if False:",
     ('un mutant sans controle d autotest',)),
    ('issue-de-production-facultative',
     "        if not any(c[0] == 'cli' for c in clauses):", "        if False:",
     ('un mutant sans issue du chemin de production',)),
    ('contrat-et-grain-non-compares', "    if set(grain) != set(contrat):", "    if False:",
     ('un contrat sans son mutant', 'un mutant sans contrat')),
    ('mutant-inconnu-tolere', "    if not set(grain) <= set(MUT):", "    if False:",
     ('un mutant du grain inconnu du banc',)),
    ('dossier-inconnu-tolere', " or c[1] not in ATTENTE", "",
     ('une issue sur un dossier que le banc n ecrit pas',)),
    ('issue-inconnue-toleree', "c[2] not in NATURES.values()", "False",
     ('une issue qui n est pas une nature de sortie de l outil',)),
    ('libelle-vide-tolere', "not isinstance(c[1], str) or not c[1]):", "False):",
     ('un controle d autotest au libelle vide',)),
    ('controle-sans-libelle-tolere', "if c[0] == 'auto' and (len(c) != 2 or ",
     "if c[0] == 'auto' and (", ('un controle d autotest sans libelle',)),
    ('clause-cli-incomplete-toleree', "elif c[0] == 'cli' and (len(c) != 3 or ",
     "elif c[0] == 'cli' and (", ('une clause cli incomplete',)),
    ('nature-inconnue-toleree', "            elif c[0] not in ('auto', 'cli'):",
     "            elif False:", ('une clause de nature inconnue',)),
    ('contrat-fautif-poursuit', "    if problemes:\n        for p in problemes:",
     "    if False:\n        for p in problemes:",
     ('un contrat fautif fait sortir le banc en CODE 2',)),
)


def main():
    t0 = time.time()
    ecarts = []
    sain = jouer(charge())
    print('BANC NON MODIFIE : rc=%s, %s' % (sain['rc'], sain['bilan']))
    if sain['rc'] != 0:
        print('  le banc lui-meme n est pas vert : temoins non joues')
        return 1

    # ---- 1. chaque clause, SEULE, contre son mutant ----------------------------
    contrat = {k: list(v) for k, v in charge().ATTENDU_P24155.items()}
    total = sum(len(v) for v in contrat.values())
    vues = 0
    print()
    print('== 1. chaque clause du contrat, SEULE, contre son mutant (%d clauses, %d mutants) =='
          % (total, len(contrat)))
    for mutant in sorted(contrat):
        for i, clause in enumerate(contrat[mutant]):
            m = sans_garde(charge())
            m.ATTENDU_P24155[mutant] = (clause,)
            r = jouer(m, temoins=False)
            vu = any(l.startswith('[OK]   mutant %s : VU par ses controles nommes' % mutant)
                     for l in r['lignes'])
            if vu and r['rc'] == 0:
                vues += 1
            else:
                ecarts.append('%s, clause %d %r : le mutant n est pas vu par cette clause seule (%s)'
                              % (mutant, i, clause, r['bilan'] or r['crash']))
    print('   clauses qui voient leur mutant SEULES : %d / %d' % (vues, total))
    for e in ecarts:
        print('   ECART : ' + e)

    # Temoin de l'instrument : un contrat VIDE, garde neutralisee, n'est « vu »
    # par RIEN — et le banc ne le declare pas survivant. C'est la vacuite que la
    # garde de forme ferme (code 2 quand elle n'est pas neutralisee).
    mutant = sorted(contrat)[0]
    m = sans_garde(charge())
    m.ATTENDU_P24155[mutant] = ()
    r = jouer(m, temoins=False)
    aucune = any('VU par ses controles nommes (AUCUN)' in l for l in r['lignes'])
    print('   temoin : contrat VIDE, garde neutralisee -> %s ; ligne du mutant « (AUCUN) » : %s'
          % (r['bilan'], aucune))
    if not (r['rc'] == 0 and aucune):
        ecarts.append('temoin de vacuite non observe : %s (%s)' % (r['bilan'], r['crash']))

    # ---- 2. la garde de forme, mutee --------------------------------------------
    def libelles(lignes, prefixe):
        # « [OK]   forme du contrat : <libelle> » / « [ROUGE] forme du contrat :
        # <libelle>  (detail) » : le libelle s'arrete au detail, qui n'est imprime
        # que sur une ligne rouge. Le prefixe est long de 7 caracteres ([OK]   ou
        # [ROUGE]) : il est retire avant le PREFORME, jamais a sa place.
        out = []
        for l in lignes:
            if l.startswith(prefixe + PREFORME):
                out.append(l[len(prefixe + PREFORME):].split('  (', 1)[0].strip())
        return out

    controles = libelles(sain['lignes'], '[OK]   ')
    print()
    print('== 2. la garde de forme MUTEE : %s mutations, %d controles « forme du contrat » =='
          % (len(MUTATIONS), len(controles)))
    rougis = set()
    for nom, aiguille, remplacement, attendus in MUTATIONS:
        if SRC.count(aiguille) != 1:
            ecarts.append('%s : aiguille jouee %d fois (attendu 1) %r' % (nom, SRC.count(aiguille), aiguille))
            print('   %-34s AIGUILLE %d FOIS' % (nom, SRC.count(aiguille)))
            continue
        r = jouer(charge(SRC.replace(aiguille, remplacement)))
        rouges = set(libelles(r['rouges'], '[ROUGE] '))
        rougis |= rouges
        pas_vert = r['rc'] != 0 or r['crash'] != ''
        manquants = [a for a in attendus if not any(a in c for c in rouges)]
        ok = pas_vert and not manquants
        if not ok:
            ecarts.append('%s : rc=%s crash=%r manquants=%s' % (nom, r['rc'], r['crash'], manquants))
        print('   %-34s %s' % (nom, ('PLANTE : ' + r['crash'][:60]) if r['crash']
                               else 'rc %s, %d controle(s) de forme rouge(s)%s'
                               % (r['rc'], len(rouges), '' if not manquants else ' MANQUANTS %s' % manquants)))
    non_couverts = [c for c in controles if not any(c.startswith(a) for a in rougis)]
    print('   controles « forme du contrat » rougis par AU MOINS UNE mutation : %d / %d'
          % (len(controles) - len(non_couverts), len(controles)))
    for c in non_couverts:
        print('   SANS INVERSE : ' + c)
        ecarts.append('controle de forme sans inverse : %s' % c)

    print()
    print('TEMOINS DU BANC: %s (%d ecarts)' % ('PASS' if not ecarts else 'FAIL', len(ecarts)))
    print('duree : %.0f s' % (time.time() - t0))
    return 0 if not ecarts else 1


if __name__ == '__main__':
    sys.exit(main())
