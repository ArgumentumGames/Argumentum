# P24-200 (#654) — l'écriture de `mnemonics_to_latin.py --apply` n'est plus qu'une réécriture du corpus

> **Objet du grain.** La file de #458 porte, depuis le 29/12, la ligne « **P24-200** : ton grain réservé derrière #2793 ». L'objet est celui que po-2024 a lui-même écrit dans le corps de [#2793](https://github.com/ArgumentumGames/Argumentum/pull/2793) (et repris dans celui de [#2808](https://github.com/ArgumentumGames/Argumentum/pull/2808)) :
>
> > « `tools/mnemonics_to_latin.py --apply` n'est pas exact au bit près sur le corpus d'aujourd'hui : l'outil re-sérialise le fichier entier, et le témoin de round-trip échoue (932 035 octets au lieu de 932 041). **Signalé, non corrigé : c'est un autre grain, qui touche l'outil et pas ce corpus.** »
>
> **Il touche l'outil, et pas le corpus.** Aucun CSV n'est modifié par cette PR.

## Le défaut, mesuré

`apply_plan` re-sérialisait le **fichier entier** avec `csv.writer` (`QUOTE_MINIMAL`, `CRLF`) au lieu d'éditer les seules cellules visées. Deux conséquences, mesurées le 01/01/2027 :

| Cas | Commande | Avant | Après |
|---|---|---|---|
| Plan **vide** (le corpus est converti : plus rien à convertir) | copie hors dépôt du CSV des Vertus, puis `--apply` | **932 041 → 932 035 octets**, sha256 `1795301f…` → `23cb971f…`, **exit 0**, message « Applied 0 replacement(s) to `<copie>` » | **0 octet changé**, sha256 identique, exit 0, message « Applied 0 replacement(s) … — file unchanged (not written) » |
| Plan **non vide** | CSV synthétique dont les champs vides sont écrits `""` (guillemets superflus, cas réel du corpus) | les `""` des cellules **non visées** perdent leurs guillemets, la cellule visée les perd aussi : **le diff porte des octets qu'aucune cellule n'a demandés** | **seuls les octets de la cellule visée** changent |

La première ligne est un **défaut silencieux** : un outil qui réécrit le corpus pour zéro conversion, sans erreur, sans code de sortie non nul. La règle du dépôt sur les CSV de données est l'édition chirurgicale, Preservation des octets ([`AGENTS.md`](../../AGENTS.md) § 4) ; un outil qui réécrit le fichier entier n'est pas cette édition.

La seconde ligne montre le même défaut quand l'outil a quelque chose à faire : la ré-sérialisation normalise le quoting de toutes les cellules du fichier, pas seulement de celle visée.

## Le correctif

L'écriture devient **chirurgicale et exacte au bit** :

- le fichier est découpé en **enregistrements** (coupe respectueuse des guillemets) et chaque champ est **localisé à l'octet** dans son enregistrement ;
- seule la plage d'octets de la **cellule visée** est remplacée ; tous les autres octets — quoting, délimiteurs, fins de ligne, BOM — sont recopiés tels quels ;
- la valeur remplacée garde le **style de guillemets** de la cellule d'origine.

La coupe d'enregistrements et le scan de champs sont écrits dans l'outil (`split_records`, `scan_fields`, `serialize_field`) ; ils sont vérifiés contre `csv.reader` sur **tout** le fichier à chaque écriture.

### Les refus, nommés

Toutes les gardes sont dans `apply_plan`, et **aucune n'écrit un octet** : chacune se déclenche avant l'ouverture du fichier en écriture. Un refus est une exception `WriteRefused` (une `ValueError`) ; `main()` la traduit en `REFUSED: <cause>` sur **stderr** et en **code de sortie 2** — pas de traceback.

| Refus | Déclencheur | Message (sortie 2) |
|---|---|---|
| garde 1 (a) — **le nombre d'enregistrements** | le scanneur et `csv.reader` ne comptent pas les mêmes enregistrements | `records/scanner disagree with csv.reader (2 vs 3)` |
| garde 1 (b) — **les cellules** | le scanneur ne décode pas un enregistrement comme `csv.reader` | `scanner disagrees with csv.reader on a record` |
| garde 2 — **la rejouabilité** | la sérialisation de la cellule ne se rejoue pas exactement (`serialize_field(valeur, guillemets) == octets trouvés`) | `cell serialisation is not reproducible` |
| **pk doublé** | deux enregistrements portent le même pk : la cible est ambiguë | `pk 112 is carried by 2 records (numbers 2, 3, header = 1)` |
| **entrée non localisable** | la colonne visée est absente de l'en-tête, ou l'enregistrement est plus court que l'en-tête | `plan entry (pk 112, title_pt) names a column absent from the header` |

La garde 1 a **deux vérifications indépendantes** : le compte des enregistrements d'un côté, la comparaison des cellules de l'autre. Chacune se déclenche seule — les deux contrôles qui les épinglent sont distincts (voir la campagne).

Deux **désaccords** restent, par construction et non par oubli : une entrée de plan dont le pk **n'est pas dans le fichier**, ou dont le jeton translittéré est absent, est un **mismatch** — elle est **sautée**, comme toujours, et ne fait pas échouer le run.

La garde 3 — **un plan vide n'ouvre pas le fichier en écriture** — n'est pas un refus : le run se termine en 0 et le fichier est intact (mtime compris, mesuré plus bas).

## Les contrôles

Le contrat `tools/test_mnemonics_to_latin.py` passe de **38 à 46 cas** : les trois contrôles d'origine de P24-200, plus **huit** ajoutés après la contre-revue de web2 (01/01/2027), qui épinglent **chaque garde par son propre contrôle**.

### Les trois contrôles d'origine (35 → 38)

| Contrôle | Ce qu'il voit |
|---|---|
| `test_apply_with_an_empty_plan_leaves_the_file_byte_identical` | un plan vide ne change **aucun** octet (fixture synthétique, champs vides écrits `""`) |
| `test_apply_changes_only_the_bytes_of_the_target_cell` | un plan non vide change **seulement** les octets de la cellule visée (les guillemets des cellules non visées restent) |
| `test_apply_on_the_real_corpus_changes_no_byte` | sur le **corpus réel** copié hors dépôt : taille et octets identiques après `--apply` |

### Les huit contrôles de la contre-revue (38 → 46)

| Contrôle | Ce qu'il voit |
|---|---|
| `test_apply_with_an_empty_plan_does_not_open_the_file_for_writing` | garde 3 : le fichier n'est pas ouvert en écriture — **son `mtime` est inchangé** (`os.utime` à une date fixe, puis comparaison de `st_mtime_ns`) |
| `test_guard_1_refuses_when_the_scanner_does_not_count_the_records_of_csv_reader` | garde 1 (a) : un guillemet nu dans une colonne **non scannée** fait diverger le compte — refus, **cause nommée**, fichier intact |
| `test_guard_1_refuses_when_a_record_does_not_decode_like_csv_reader` | garde 1 (b) : un texte après un guillemet fermant (`"a"b`) fait diverger les **cellules** — refus, cause nommée, fichier intact |
| `test_guard_2_refuses_when_the_serialisation_of_the_cell_does_not_round_trip` | garde 2 : une cellule dont la sérialisation ne se rejoue pas — refus, cause nommée, fichier intact |
| `test_apply_refuses_a_pk_carried_by_two_records` | le refus « pk doublé » : deux cas (les deux enregistrements convertibles, et le premier seul) — refus, cause nommée, fichier intact |
| `test_apply_refuses_a_plan_entry_whose_cell_cannot_be_located` | le refus « entrée non localisable » : deux cas (colonne absente de l'en-tête, enregistrement plus court que l'en-tête) — refus, cause nommée, fichier intact |
| `test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` | la forme **nommée** de bout en bout : `main()` renvoie **2**, stderr commence par `REFUSED: `, le fichier est intact ; le cas nominal renvoie 0, stderr vide |
| `test_apply_changes_only_the_bytes_of_the_target_cells_in_a_multi_line_csv` | un CSV à **cellule multiligne** (BOM, CRLF, LF nu dans une cellule guillemetée, guillemets échappés, cellule contenant une virgule, dernier enregistrement sans fin de ligne) : seuls les octets des cellules visées changent |

Le **plancher du job CI** `mnemonics-to-latin` suit le nombre de cas : **38 → 46**.

## La campagne de mutants

Rejouée le 01/01/2027 sur le banc entier, à chaque mutation : l'outil est neutralisé **par copie**, le banc est joué **en entier**, l'outil est restauré **par copie**, et son sha256 est comparé avant/après (identique à chaque fois — `a27f4e48…`, qui est aussi le sha256 du blob indexé : `git show :tools/mnemonics_to_latin.py | sha256sum`). Chaque ligne rouge nomme **le contrôle qui tue** ; aucune ligne rouge ne repose sur une erreur de compilation.

Sur l'arbre final, la campagne a été jouée **deux fois** : les deux sorties, comparées ligne à ligne par `diff`, sont **identiques**. Les passes antérieures — même code, avant une correction de docstring — avaient rendu les mêmes verdicts.

Le tableau ci-dessous est **construit par script à partir de la sortie** de la campagne : les noms des contrôles rouges sont ceux de la sortie, mot pour mot ; les libellés de la première colonne et les verdicts sont traduits en français (`FAILED (failures=1)` → `(1 échec(s))`). Le script de campagne et sa sortie sont jetables, non commités ; chaque neutralisation est décrite dans la première colonne, donc rejouable à la main — neutraliser, jouer le banc entier, restaurer par copie.

| Ce qui est neutralisé | Banc | Contrôles rouges — tels que la sortie les nomme |
|---|---|---|
| rien — l'outil de la branche | vert — `Ran 46 tests`, `OK` | — |
| témoin : un point ajouté dans une docstring | vert — `Ran 46 tests`, `OK` | — |
| garde 1, vérification (a) — le nombre d'enregistrements : `if False:` | rouge — `Ran 46 tests`, `(1 échec(s))` | `test_guard_1_refuses_when_the_scanner_does_not_count_the_records_of_csv_reader` |
| garde 1, vérification (b) — les cellules des enregistrements : `if False:` | rouge — `Ran 46 tests`, `(2 échec(s))` | `test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (b) -- the cells of a record)<br>`test_guard_1_refuses_when_a_record_does_not_decode_like_csv_reader` |
| garde 1, les deux vérifications — le mutant de la contre-revue | rouge — `Ran 46 tests`, `(4 échec(s))` | `test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (a) -- the number of records)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (b) -- the cells of a record)<br>`test_guard_1_refuses_when_a_record_does_not_decode_like_csv_reader`<br>`test_guard_1_refuses_when_the_scanner_does_not_count_the_records_of_csv_reader` |
| garde 2 — rejeu de la sérialisation de la cellule : `if False:` | rouge — `Ran 46 tests`, `(2 échec(s))` | `test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 2 -- the serialisation of the cell)<br>`test_guard_2_refuses_when_the_serialisation_of_the_cell_does_not_round_trip` |
| garde 3 — `if not edits:` devient `if False:` | rouge — `Ran 46 tests`, `(1 échec(s))` | `test_apply_with_an_empty_plan_does_not_open_the_file_for_writing` |
| refus du pk doublé retiré — le premier enregistrement gagne | rouge — `Ran 46 tests`, `(2 échec(s))` | `test_apply_refuses_a_pk_carried_by_two_records` (sous-cas both records convertible)<br>`test_apply_refuses_a_pk_carried_by_two_records` (sous-cas only the first record convertible) |
| comportement de `7bfc1712` restauré — le dernier enregistrement gagne | rouge — `Ran 46 tests`, `(2 échec(s))` | `test_apply_refuses_a_pk_carried_by_two_records` (sous-cas both records convertible)<br>`test_apply_refuses_a_pk_carried_by_two_records` (sous-cas only the first record convertible) |
| refus « colonne absente de l'en-tête » remplacé par `continue` | rouge — `Ran 46 tests`, `(1 échec(s))` | `test_apply_refuses_a_plan_entry_whose_cell_cannot_be_located` (sous-cas column absent from the header) |
| refus « enregistrement plus court que l'en-tête » remplacé par `continue` | rouge — `Ran 46 tests`, `(1 échec(s))` | `test_apply_refuses_a_plan_entry_whose_cell_cannot_be_located` (sous-cas record shorter than its header) |
| `main()` ne rattrape plus `WriteRefused` | rouge — `Ran 46 tests`, `(4 erreur(s))` | `test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (a) -- the number of records)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (b) -- the cells of a record)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 2 -- the serialisation of the cell)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas a target carried by two records) |
| `split_records` coupe un LF nu même entre guillemets | rouge — `Ran 46 tests`, `(1 échec(s), 1 erreur(s))` | `test_apply_changes_only_the_bytes_of_the_target_cells_in_a_multi_line_csv`<br>`test_guard_1_refuses_when_the_scanner_does_not_count_the_records_of_csv_reader` |
| **l'outil de `7bfc1712`** posé à la place (tel que revue) | rouge — `Ran 46 tests`, `(4 échec(s), 4 erreur(s))` | `test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (a) -- the number of records)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (b) -- the cells of a record)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 2 -- the serialisation of the cell)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas a target carried by two records)<br>`test_apply_refuses_a_pk_carried_by_two_records` (sous-cas both records convertible)<br>`test_apply_refuses_a_pk_carried_by_two_records` (sous-cas only the first record convertible)<br>`test_apply_refuses_a_plan_entry_whose_cell_cannot_be_located` (sous-cas column absent from the header)<br>`test_apply_refuses_a_plan_entry_whose_cell_cannot_be_located` (sous-cas record shorter than its header) |
| **l'outil d'`origin/master`** posé à la place (avant P24-200) | rouge — `Ran 46 tests`, `(14 échec(s), 2 erreur(s))` | `test_apply_refuses_a_plan_entry_whose_cell_cannot_be_located` (sous-cas column absent from the header)<br>`test_apply_refuses_a_plan_entry_whose_cell_cannot_be_located` (sous-cas record shorter than its header)<br>`test_apply_changes_only_the_bytes_of_the_target_cell`<br>`test_apply_changes_only_the_bytes_of_the_target_cells_in_a_multi_line_csv`<br>`test_apply_refuses_a_pk_carried_by_two_records` (sous-cas both records convertible)<br>`test_apply_refuses_a_pk_carried_by_two_records` (sous-cas only the first record convertible)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (a) -- the number of records)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 1 (b) -- the cells of a record)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas guard 2 -- the serialisation of the cell)<br>`test_apply_refuses_by_name_and_exit_code_2_when_a_guard_fires` (sous-cas a target carried by two records)<br>`test_apply_with_an_empty_plan_does_not_open_the_file_for_writing`<br>`test_apply_with_an_empty_plan_leaves_the_file_byte_identical`<br>`test_guard_1_refuses_when_a_record_does_not_decode_like_csv_reader`<br>`test_guard_1_refuses_when_the_scanner_does_not_count_the_records_of_csv_reader`<br>`test_guard_2_refuses_when_the_serialisation_of_the_cell_does_not_round_trip`<br>`test_apply_on_the_real_corpus_changes_no_byte` |

Trois lectures de ce tableau :

- **La garde 3 n'était épinglée par aucun des trois contrôles d'origine** : le mutant « `if not edits:` → `if False:` » ne fait rougir que le **nouveau** contrôle `test_apply_with_an_empty_plan_does_not_open_the_file_for_writing`. Les octets étaient déjà préservés ; c'est l'**ouverture** du fichier qui ne l'était pas.
- **Le mutant de la contre-revue** (les deux vérifications de la garde 1 à la fois) fait rougir **quatre** contrôles, dont les deux sous-cas de la forme nommée.
- **L'outil de `7bfc1712`** (la tête revue) fait rougir **trois méthodes** (la méthode CLI compte pour quatre sous-cas) : les cinq contrôles de garde et de multiligne restent verts, parce qu'ils épinglent ce que la tête fait déjà.

### Contrôle inverse, rejoué le 01/01/2027

| Outil posé à la place (par copie) | Verdict | Ce qui rougit |
|---|---|---|
| `origin/master` (avant P24-200) | `FAILED (failures=14, errors=2)` | les **11** contrôles de P24-200 (3 d'origine + 8 nouveaux) ; les 35 autres verts |
| `7bfc1712` (la tête revue) | `FAILED (failures=4, errors=4)` | 3 méthodes : la forme nommée (4 sous-cas), le pk doublé, l'entrée non localisable |
| l'outil de la branche | `Ran 46 tests`, `OK`, exit 0 | — |

L'outil est restauré **par copie** après chaque pose, sha256 identique au départ à chaque fois (`a27f4e48…`).

## La garde 3 sur une copie du corpus réel

Rejouée le 01/01/2027 sur une **copie** du CSV des Vertus hors dépôt (`os.utime` à la date fixe `10^18` ns, puis `--apply` d'un plan vide) :

| Cas | Sortie | Taille | `mtime` tenu | Message |
|---|---|---|---|---|
| garde 3 en place | exit 0 | 932 041 o → 932 041 o | **oui** | `Applied 0 replacement(s) … — file unchanged (not written)` |
| garde 3 retirée | exit 0 | 932 041 o → 932 041 o | **non** | `Applied 0 replacement(s) … — file unchanged (not written)` |

Les octets sont les mêmes dans les deux cas : ce que la garde protège, c'est **que le fichier ne soit pas ouvert en écriture** — le message, lui, ne distingue pas les deux cas.

```bash
cp "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" "$TMP/copie.csv"   # hors dépôt
python -c "import os; os.utime(os.environ['TMP'] + '/copie.csv', ns=(10**18, 10**18))"
python -I -X utf8 tools/mnemonics_to_latin.py --csv "$TMP/copie.csv" --apply
python -c "import os; print(os.stat(os.environ['TMP'] + '/copie.csv').st_mtime_ns)"
```

Le `mtime` rendu vaut `1000000000000000000` quand la garde est en place, et l'heure de l'exécution quand elle est retirée.

## Le corpus, mesuré

| Fait | Figure | Nature |
|---|---|---|
| taille | 932 041 octets | mesuré |
| sha256 | `1795301f008d2753…` | mesuré |
| enregistrements lus par `csv.reader` | **224 = 1 en-tête + 223 lignes de données** | mesuré |
| pks distincts | 223 | mesuré |
| cellules contenant un saut de ligne intégré | **0** | mesuré |
| colonnes | 82 | mesuré |

Commande (depuis la racine du dépôt, lecture seule) :

```bash
python -I -X utf8 -c "
import csv, io
t = open('Cards/Fallacies/Argumentum Virtues - Taxonomy.csv', encoding='utf-8-sig', newline='').read()
rows = list(csv.reader(io.StringIO(t, newline='')))
pk = rows[0].index('pk')
print(len(rows), len(rows) - 1, len({r[pk] for r in rows[1:]}),
      sum(1 for r in rows for c in r if '\n' in c or '\r' in c), len(rows[0]))
"
```

Sortie mesurée : `224 223 223 0 82` — 224 enregistrements (1 en-tête + 223 lignes de données), 223 pks distincts, 0 cellule contenant CR ou LF, 82 colonnes.

## Ce qui n'est pas vérifié ici

- **Aucun CSV n'est modifié** : le corpus est lu et copié, jamais réécrit ; la régression est rejouée sur une copie hors dépôt.
- **L'écriture n'est pas atomique** : le fichier est écrit en place (`open(csv_path, "wb")`). Une coupure au milieu de l'écriture laisserait un fichier tronqué. C'est une **limite connue, héritée** de la version précédente (elle réécrivait le fichier entier) ; la corriger (fichier temporaire + remplacement) sort du grain et demande une décision du mainteneur. Elle est signalée, pas cachée.
- **Le cas « cellule à ligne(s) intégrée » est rejoué sur une fixture synthétique**, pas sur le corpus réel : le CSV des Vertus n'en contient **aucune** (mesuré : 0 sur 224 enregistrements). La fixture couvre BOM, CRLF, LF nu dans une cellule guillemetée, guillemets échappés, cellule contenant une virgule et dernier enregistrement sans fin de ligne.
- **Le gain de l'outil n'est pas rejoué sur les 66 cellules de #2328** : la conversion elle-même n'est pas modifiée ; ce qui change, c'est la façon dont le fichier est écrit.
- **Le constructeur de plan lève `AttributeError`** sur une rangée **plus courte que son en-tête** : la colonne manquante vaut `None`, et `build_conversion_plan` appelle `cell.strip()` dessus (`'NoneType' object has no attribute 'strip'`). Défaut **préexistant**, mesuré à l'identique sur `origin/master` et sur `7bfc1712`, hors du grain de l'écriture. Signalé, non corrigé.
- **Les deux désaccords** (pk absent du fichier, jeton translittéré absent de la cellule) restent des **sauts**, pas des refus : c'est le comportement d'origine, conservé — et un plan dont chaque entrée est sautée n'ouvre pas le fichier (garde 3).
- **Le runner GitHub** : le job est joué par la CI de la PR ; le verdict du run reste à lire sur la tête.
- **Le contenu des cartes** n'est pas touché : ni le CSV, ni l'export 2sxc, ni les rendus.
- Le **brouillon [#2808](https://github.com/ArgumentumGames/Argumentum/pull/2808)** (Q-REMARQUES) attend la réponse du mainteneur ; il touche le même fichier de test (35 → 40 cas) et le même plancher de CI : l'ordre de fusion appartient à ai-01. **Après les deux fusions, le plancher est à re-dériver : 46 + 5 = 51 (dérivé)**, par la lane qui fusionne la seconde.

## Le lien

- Issue de l'outil : #654 ; PR de la conversion du corpus : #2328 (`30f33429`) ; grain qui a repinné le contrat : P24-199 ([#2793](https://github.com/ArgumentumGames/Argumentum/pull/2793)), fiche `docs/quality/654-p24-199-jetons-latlins-mnemoniques-2026-12-29.md`.
- PR du grain : #2855 ; grain P24-200 de #458 ; garde d'inventaire : #2769 (P24-178).

*po-2024*
