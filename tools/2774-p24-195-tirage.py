#!/usr/bin/env python3
"""#2774 P24-195 — tir des 50 cartes a texte sain, et controle du fichier livre.

Tire 50 cartes (colonne `carte` non vide) dont l'exemple francais est classe `argument`
par la liste arbitree (`docs/corpus/2774-a01-15-arbitrage.csv`), en proportion de la
taille des familles, avec la graine 42. Meme methode que le tirage P23-114
(`tools/2774-p23-114-sample.py`) : quotas au plus fort reste, `random.Random(42)`,
familles par ordre alphabetique, `sample` sur les PK croissants.

Usage :
  python tools/2774-p24-195-tirage.py
      imprime les 50 PK avec l'exemple d'origine (fr, en) — la matiere du controle
      a l'aveugle P23-115 ; n'ecrit rien.
  python tools/2774-p24-195-tirage.py --verifie docs/corpus/2774-textes-sains.csv
      controle le fichier livre : en-tete, 50 lignes, PK = le tirage, textes non vides et
      differents de l'exemple d'origine, longueur entre 0,6 et 1,8 fois celle de l'exemple
      d'origine (dans sa langue). Sortie 0 si tout tient, 1 sinon.
"""
import collections
import csv
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / 'Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv'
ARBITRAGE = ROOT / 'docs/corpus/2774-a01-15-arbitrage.csv'
N = 50
SEED = 42
BORNE = (0.6, 1.8)


def lire(chemin):
    with chemin.open(encoding='utf-8-sig', newline='') as flux:
        return list(csv.DictReader(flux))


def tirage():
    """Les 50 cartes tirees, triees par PK croissant."""
    noeuds = lire(TAXONOMY)
    arbitrage = {r['PK']: r['nature'] for r in lire(ARBITRAGE)}
    groups = collections.defaultdict(list)
    for row in noeuds:
        # une carte : `carte` non vide ; son exemple est l'exemple francais de la rangee
        if row['carte'].strip() and arbitrage.get(row['PK']) == 'argument':
            groups[row['Family']].append(row)
    assert sum(map(len, groups.values())) == 124, dict((k, len(v)) for k, v in groups.items())
    total = sum(map(len, groups.values()))
    quotas = {name: N * len(group) // total for name, group in groups.items()}
    restes = sorted(groups, key=lambda n: (-(N * len(groups[n]) % total), n))
    for name in restes[:N - sum(quotas.values())]:
        quotas[name] += 1
    rng = random.Random(SEED)
    chosen = []
    for name in sorted(groups):
        chosen.extend(rng.sample(sorted(groups[name], key=lambda r: int(r['PK'])), quotas[name]))
    assert len(chosen) == N and len({r['PK'] for r in chosen}) == N
    return sorted(chosen, key=lambda r: int(r['PK']))


def verifie(chemin):
    """Controle le fichier livre contre le tirage et contre les exemples d'origine."""
    chosen = tirage()
    attendus = [r['PK'] for r in chosen]
    with pathlib.Path(chemin).open(encoding='utf-8', newline='') as flux:
        lignes = list(csv.DictReader(flux))
        colonnes = list(lignes[0].keys()) if lignes else []
    ecarts = []
    if colonnes != ['PK', 'texte_fr', 'texte_en']:
        ecarts.append('en-tete %r au lieu de PK,texte_fr,texte_en' % (colonnes,))
    if len(lignes) != N:
        ecarts.append('%d lignes au lieu de %d' % (len(lignes), N))
    pk = [r.get('PK', '') for r in lignes]
    if len(set(pk)) != len(pk):
        ecarts.append('PK en double')
    if sorted(pk, key=lambda p: int(p) if p.isdigit() else -1) != attendus:
        ecarts.append('les PK ne sont pas ceux du tirage (manquants %s, en trop %s)' % (
            sorted(set(attendus) - set(pk)), sorted(set(pk) - set(attendus))))
    par_pk = {r['PK']: r for r in chosen}
    for ligne in lignes:
        source = par_pk.get(ligne.get('PK', ''))
        if source is None:
            continue
        for langue, colonne in (('fr', 'texte_fr'), ('en', 'texte_en')):
            texte = (ligne.get(colonne) or '')
            if not texte.strip():
                ecarts.append('%s %s vide' % (ligne['PK'], colonne))
                continue
            if texte != texte.strip():
                ecarts.append('%s %s : espace au bord' % (ligne['PK'], colonne))
            original = source['example_' + langue]
            if texte.strip() == original.strip():
                ecarts.append('%s %s : identique a l\'exemple d\'origine' % (ligne['PK'], colonne))
            ratio = len(texte) / len(original)
            if not BORNE[0] <= ratio <= BORNE[1]:
                ecarts.append('%s %s : longueur %d pour %d car. d\'origine (%.2f)' % (
                    ligne['PK'], colonne, len(texte), len(original), ratio))
    if ecarts:
        print('ECHEC : %d ecart(s)' % len(ecarts))
        for e in ecarts:
            print('  ' + e)
        return 1
    print('OK : %d lignes, PK du tirage, deux textes par ligne, longueur entre %.1f et %.1f fois '
          'l\'exemple d\'origine' % (len(lignes), BORNE[0], BORNE[1]))
    return 0


def main(argv):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    if len(argv) == 1:
        for r in tirage():
            print('%s\t%s\t%s\t%s' % (r['PK'], r['Family'], r['example_fr'].replace('\n', '\\n'),
                                       r['example_en'].replace('\n', '\\n')))
        return 0
    if len(argv) == 3 and argv[1] == '--verifie':
        return verifie(argv[2])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
