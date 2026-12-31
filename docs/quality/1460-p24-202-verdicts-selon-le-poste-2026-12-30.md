# P24-202 — trois contrôles dont le verdict dépend du poste (#1460)

Date : 2026-12-30 · grain **P24-202** du pool #458 · issue **#1460** · branche `fix/1460-p24-202-lancements-utf8`

Ce que la fiche dit : **pourquoi un même commit est vert en CI et rouge sur un poste Windows**, **ce que vaut** une mesure de siège cp1252 rejouée sur un poste UTF-8, et **les trois parties du grain** — (b) les lancements d'interpréteur et les lectures de texte, (c) l'heure sans fuseau de la porte de fusion, (a) les fins de ligne du checkout — plus le **finding** (d) sur cinq pas de la CI qui rougissent sans jamais montrer leur journal.

Chaque figure est notée : **mesuré** (rejouable par la commande donnée), **rapporté** (relevé d'une autre lane, non rejoué ici), **dérivé** (calculé à partir d'un fichier de mesure nommé). La commande qui re-mesure est en §9.

## 1. Le périmètre, et les quatre causes lues dans le code

**Rapporté** — le relevé de web2 sur son poste cp1252 (commentaire `8219732266` sur #1460, 30/12 11:42Z) : les **100** commandes Python des workflows, **94 jouées** sur `d712e60f` (un antécédent de `1991631c`), **83 vertes**, **11 rouges**, **6 non jouées par prudence** (4 outils qui écrivent en base ou appellent une API payante, 2 `large-blob-guard.py` portant `${{ github.* }}` ; les 6 ne sont pas comptées comme vertes). Ce relevé n'a pas été rejoué ici : il n'y a pas de poste cp1252 sur cette machine.

**Mesuré** — les causes, lues dans les journaux de la campagne (§3) joués sur `1991631c` en siège cp1252 émulé :

| cause | ce que le journal montre |
|---|---|
| l'enfant muet écrit dans la page du poste, le banc le lit en UTF-8 | `UnicodeDecodeError: 'utf-8' codec can't decode byte 0x97 in position 10` (octet 0x97 = le tiret cadratin en cp1252), levé dans le fil de lecture de `subprocess` |
| le banc imprime un caractère que la page ne porte pas | `UnicodeEncodeError: 'charmap' codec can't encode character '\u26d4' in position 126` — levée **par le lanceur de tests**, en imprimant la description d'un cas |
| le banc imprime un texte déjà corrompu | `UnicodeEncodeError: 'charmap' codec can't encode character '\ufffd' in position 489` — le `U+FFFD` vient de la lecture fautive ci-dessus |
| l'outil écrit un caractère que la page ne porte pas | `tools/2457-p23-69-app60-schema.py` ligne 505 : `lines.append("   ⚠ TsDynDataAttribute porte 'AttributeSetId': c'est le nommage EAV …")` — le `⚠` (U+26A0) tue le petit-fils `report` ; le banc relit `''` et note `[ROUGE] CLI report : code 0 et RESULTAT: 0 ((1, ''))` |

Les onze rouges du relevé de web2 se répartissent sur **huit bancs**, trois rejoués avec une option de plus (`2457-p23-69-app60-schema`, `test_2457-p23-85-schema-mutations`, `test_2457-p24-78-proposition-pr`, `test_2572-p24-111-typo-portal`, `test_1460-structure-charpente-pilot`, `test_458-derive-run-registry`, `test_2634-w279-repointe-menu-owl`, `test_2586-page-descriptions`).

Deux mesures du même relevé que ce grain **ne couvre pas**, parce qu'elles ne changent aucun verdict : **13 commandes vertes** écrivent une sortie qui n'est pas de l'UTF-8 (le couplage est latent — elles ne rougiraient que si quelqu'un relisait leur sortie en UTF-8), et **196 des 345 fichiers Python** balayés par web2 (`tools/`, `docs/`, `scripts/`) portent au moins un caractère absent de cp1252. La garde (§2) vise les **lancements d'enfant** et les **lectures**, pas ce qu'un banc imprime lui-même : un `print()` d'un caractère absent de la page dans la sortie du banc est une exposition, pas un verdict de poste.

**Le mécanisme, en une phrase.** Un enfant lancé par `[sys.executable, "-I", …]` est coupé de son environnement : `-I` implique `-E`, qui ignore `PYTHONIOENCODING` et `PYTHONUTF8`. L'enfant écrit donc dans la page de codes ANSI du poste — cp1252 sur un poste Windows français, **UTF-8 en CI (`ubuntu-latest`) et sur un poste à ACP 65001** — pendant que le banc le relit en UTF-8. Un enfant lancé sans `-X utf8` fait de même, avec ou sans `-I`. **Le défaut est invisible en CI : il n'apparaît que là où la page n'est pas UTF-8.**

## 2. Ce que la garde mesure sur `master`

`tools/test_1460-lancements-enfants-utf8.py` (nouveau dans ce grain) analyse **tout fichier Python suivi par git** et épingle sept règles : le mécanisme (vu sur tout siège), `-X utf8` sur chaque lancement, `encoding` sur chaque lecture en mode texte d'un enfant, aucun `-I` hors analyseur, la régression vue des deux côtés, les témoins déclarés, et la docstring de chaque cas dans la page du poste. Vingt cas au total.

**Mesuré** sur `1991631c` et sur la branche, par l'analyseur de la garde elle-même (instrument de travail `p24-202-census-garde.py`) :

| grandeur | `1991631c` | la branche |
|---|---:|---:|
| fichiers Python suivis | 355 | 358 |
| lancements de l'interpréteur écrits en liste | 74 | 78 |
| — portant `-I` (dont corrects) | 54 (17) | 56 (55) |
| — sans `-I` (dont corrects) | 20 (0) | 22 (20) |
| lectures en mode texte sans `encoding` | 11 | 0 |
| littéraux `-I` hors analyseur | 0 | 4 (les deux du banc, les deux de l'émulateur) |
| docstrings de fonctions `test*` | 265, dans 18 fichiers | 282, dans 19 fichiers |
| docstrings hors cp1252 | 2 | 0 |
| lancements sans `-X utf8` (les « muets ») | **57, dans 29 fichiers** | 3, tous déclarés |

Le compte des fichiers est pris sur **tout le dépôt** (fichiers `.py` suivis) : 285 dans `tools/`, 60 dans `docs/`, 5 dans `Validation/`, 2 dans `scripts/`, 3 à la racine, 1 dans `Generation/`. Web2 compte **345** fichiers sur `tools/`, `docs/` et `scripts/` — à `d712e60f`, un antécédent de `1991631c` : le même ordre de grandeur, un périmètre plus étroit.

Sur `master`, la garde est **rouge sur 8 cas sur 20** (`Ran 20 tests in 8.677s`, `FAILED (failures=8)`) et nomme, en une fois, tout le travail : **57 lancements muets dans 29 fichiers** (dont 12 dans `test_2457-p24-78-proposition-pr.py`, 5 dans `test_2572-p24-111-typo-portal.py`, 4 dans `test_2580-types-proposition-vote.py`), **11 lectures sans `encoding` dans 7 fichiers** (dont 4 dans `test_458-p24-97-insert.py`), **2 docstrings hors cp1252**, et un plancher de lancements corrects non atteint (**18 vus, 54 demandés**). Sur la branche : `Ran 20 tests in 9.177s`, `OK`.

Les deux docstrings hors cp1252 sont celles du banc de la charpente : `test_06_divergent_state_is_declared_unreachable` (⛔ U+26D4, docstring ligne 115) et `test_07_grounding_on_real_repo` (⚠️ U+26A0 + U+FE0F, docstring ligne 141). **La garde nomme la ligne du `def`** (114 et 138) — c'est la ligne de la fonction, pas celle du texte.

Le rouge nomme **tous** les fichiers en faute, pas le premier : un contrôle qui s'arrête au premier ne dit pas combien il en reste à corriger, et chaque tour de correction découvre le suivant.

## 3. La campagne : un jeu de commandes, quatre sièges

L'instrument est dans le dépôt : `tools/1460-p24-202-campagne-siege-cp1252.py` joue **25 commandes** (les bancs de la CI que le grain touche, plus leurs auto-tests) dans un arbre donné, nativement ou à travers l'émulateur de siège cp1252 ; il écrit un résumé par commande (`rc`, cas lus, verdict, rouges, job de la CI, enfants forcés en cp1252) et sort en 0 si aucune commande n'est rouge.

| arbre | siège | commandes rouges | enfants forcés en cp1252 |
|---|---|---:|---:|
| `1991631c` | cp1252 **émulé** | **10 sur 25** | **392** |
| `1991631c` | natif (UTF-8) | 0 sur 25 | 0 |
| la branche | cp1252 **émulé** | **0 sur 25** | **0** |
| la branche | natif (UTF-8) | 0 sur 25 | 0 |

*Mesuré*, les deux dernières colonnes lues dans les résumés produits par l'instrument lui-même ; les totaux sont **dérivés** (somme de la colonne, sur le même périmètre). Sur la branche, la campagne voit **3 549** enfants isolés portant déjà `-X utf8` et **0** enfant forcé en cp1252 ; sur `master`, les commandes rouges meurent tôt (les camps de mutants avortent), si bien que le même total n'y est pas comparable.

Les dix rouges sur `master` émulé, avec la cause lue dans leur journal :

| commande | rc | enfants forcés | cause |
|---|---:|---:|---|
| `test_458-derive-run-registry.py` | 1 | 14 | `test_3` échoue sur 3 sous-cas et `test_5` échoue ; le lanceur meurt en imprimant le premier rapport (`UnicodeEncodeError … '\ufffd' in position 489`) |
| `test_2572-p24-111-typo-portal.py` | 1 | 20 | `FAILED (errors=10)` |
| `… --mutants` | 1 | 20 | idem |
| `test_2457-p24-78-proposition-pr.py` | 1 | 71 | `FAILED (failures=1, errors=15)` |
| `… --mutants` | 1 | 67 | idem |
| `test_2457-p23-85-schema-mutations.py` | 2 | 9 | `REFUS: l'outil sain ne passe pas son banc (exit 1, bilan (45, 1))` |
| `… --self-test` | 1 | 9 | idem |
| `2457-p23-69-app60-schema.py --self-test` | 1 | 8 | `[ROUGE] CLI report : code 0 et RESULTAT: 0 ((1, ''))` — le `⚠` de la ligne 505 tue le petit-fils |
| `test_1460-structure-charpente-pilot.py` | 1 | 5 | 4 échecs + 1 erreur (lecture d'enfant en UTF-8), puis `UnicodeEncodeError … '\u26d4' in position 126` ; sur le poste réel de web2 : `FAILED (failures=5, errors=3)` (rapporté) |
| `test_2634-w279-repointe-menu-owl.py` | 1 | 0 | le banc voit lui-même l'erreur : `journal_incomplet -- exception UnicodeDecodeError('utf-8', …, 948, 949, 'invalid start byte')` |

Le onzième rouge du relevé de web2 (`test_2586-page-descriptions.py`) n'est pas dans cette campagne : sa cause n'est pas la page de codes mais le checkout (§6).

**Ce que l'émulation vaut, et ce qu'elle ne vaut pas.** L'émulateur (`tools/1460-p24-202-emule-siege-cp1252.py`) rejoue un poste cp1252 sur un poste UTF-8 : il rejoue les enfants muets avec `PYTHONIOENCODING=cp1252` et `PYTHONUTF8=0`, isole les variables `PYTHON*` des enfants `-I` (il remplace `-I` par `-P -s`), force en cp1252 les `open` sans encodage du banc, et force en cp1252 les lectures en mode texte sans `encoding`. Sur la branche, **plus un seul enfant n'est forcé** : les enfants de la campagne sont vus « isolés portant déjà `-X utf8` ».

L'émulation **ne** rejoue pas `locale.getencoding()`, ni `sys.flags.isolated`, ni un `subprocess.Popen` appelé directement, ni `os.popen`, ni la sortie sur console d'un vrai terminal. Un verdict sous émulation est **un témoignage du mécanisme**, jamais la mesure d'un vrai poste cp1252 : celle-ci se prend sur place, sur le poste de web2.

La différence se lit sur le banc de la charpente : sous émulation, le lanceur de tests s'arrête à l'impression de la description d'un cas (4 échecs + 1 erreur) ; sur le poste réel de web2, il va jusqu'au bout (`FAILED (failures=5, errors=3)`), et sa contre-preuve `PYTHONUTF8=1` donne `OK (8 tests)` (rapporté). L'émulation montre **le mécanisme** ; elle ne reproduit pas le décompte d'un poste réel.

## 4. La garde, sur la branche, et les auto-tests des outils touchés

Sur la branche : `Ran 20 tests in 9.177s`, `OK`, exit 0. Le banc de l'inventaire de #458 passe aussi : `BANC : 38 controles joues, 38 OK, 0 rouges`, et sa campagne de mutations donne `CAMPAGNE : 44 mutations jouees, 44 vues, 0 non vues` — chaque mutant nommé par le contrôle qui le tue.

Les auto-tests des outils que le grain touche sont **identiques avant et après** (même instrument, même passe) :

| auto-test | `master` | la branche |
|---|---|---|
| `2457-p23-69-app60-schema.py --self-test` | rc 0 — `AUTOTEST: PASS (45 controles, 0 rouges)` | rc 0 — identique |
| `2471-w255-pose.py selftest` | rc 0 — `SELFTEST: 79/79 OK` | rc 0 — identique |
| `2472-w285-pose.py selftest` | **rc 1** — `REFUS: registre officiel = 69fd0cda1741e0a6/1239795 octets, epingle eb0800b4a1db0a1f/…` | **rc 1** — identique |
| `986-virtues-cadrage-mutants.py --needles` | rc 0 — `AIGUILLES — 102 mutants, 102 trouvées une fois, 0 hors de 1` | rc 0 — identique |
| `py_compile` des fichiers touchés | 19 compilés, 0 échec | 19 compilés, 0 échec |

Le rouge de `2472-w285-pose.py selftest` est **antérieur au grain** : son registre épinglé est périmé. Il n'est ni causé ni corrigé ici ; il est signalé pour qu'on ne l'attribue pas à ce travail.

## 5. Partie (c) — l'heure sans fuseau de la porte de fusion

`scripts/gates/pr_merge_gate.py` refuse une valeur `--read-at` sans fuseau et propose la commande qui produit une valeur acceptée. Cette commande collait un `Z` à l'heure **lue par le poste** : sur une machine à UTC+1, elle annonçait un instant une heure plus tôt que celui refusé — et le merger, qui la recopiait, relisait un instant qui n'était pas le sien.

Le self-test **épinglait le défaut** : il attendait `--read-at 2026-01-01T20:00:00Z` pour une valeur naïve de `20:00:00`. Le témoin est réécrit par un chemin indépendant (`time.mktime` puis `datetime.fromtimestamp`), donc il vaut sur tout poste et en toute saison.

**Mesuré** le 30/12 sur ce poste (UTC+0100), un seul instrument (`p24-202c-mesure.py`, instrument de travail) qui joue `python scripts/gates/pr_merge_gate.py --self-test` dans un worktree, la variable `TZ` fixant le fuseau du poste enfant :

| porte jouée | fuseau | `auto-test` | exit |
|---|---|---|---:|
| `1991631c` (avant ; le témoin épingle le défaut) | +01:00 | `427/427` | 0 |
| `1991631c` (avant ; le témoin épingle le défaut) | UTC | `427/427` | 0 |
| **fonction d'avant + témoin corrigé** (le contrôle qui rougit sans la correction) | +01:00 | `426/427` — `ECHEC --read-at sans fuseau : … (--read-at 2026-01-01T19:00:00Z)` | **1** |
| **fonction d'avant + témoin corrigé** | UTC | `427/427` | 0 |
| fonction corrigée | +01:00 | `427/427` | 0 |
| fonction corrigée | UTC | `427/427` | 0 |
| après restauration du fichier d'origine | +01:00 | `427/427` | 0 |

La troisième ligne explique la survie du défaut : **à UTC, l'ancien code et le nouveau sont indiscernables**. Les jobs de la CI jouent la porte sur `ubuntu-latest`, dont l'heure est UTC ; ils ne peuvent pas voir ce défaut.

## 6. Partie (a) — les fins de ligne du checkout

`tools/test_2586-page-descriptions.py` jugeait le registre **tel qu'il est sur le disque**. Sur un poste où git réécrit les fins de ligne (`core.autocrlf=true`, le défaut de Git pour Windows), le fichier porte des CRLF là où le blob committé porte des LF : la règle 1 (`[bytes] CR : enregistrements LF seulement`) rougissait — le dépôt étant sain.

La correction juge le **blob** (`git show HEAD:docs/dnn-localization/page-descriptions.csv`) ; le registre EAV est lu dans son blob lui aussi. `--registry X` continue de juger le fichier X tel quel : une copie en CRLF y reste rouge (mutant **M2 CRLF** de l'auto-test), car on juge alors la copie, pas le dépôt.

**Mesuré** le 30/12, un seul instrument pour les deux colonnes — le checkout est réécrit en CRLF **par git lui-même** (le fichier est retiré, puis `git -c core.autocrlf=true checkout-index -f -- docs/dnn-localization/page-descriptions.csv` : 7 872 octets, CR présent), puis le banc est joué, puis le fichier et le banc sont restaurés **par copie** (jamais `git checkout --`) :

| banc joué | `contrat` | `auto-test` |
|---|---|---|
| `master` (avant) | exit 1 — `FAIL [bytes] CR : enregistrements LF seulement`, `contrat : ROUGE (1 défaut(s))` | exit 1 — `FAIL témoin sain : ['[bytes] CR : enregistrements LF seulement']`, `auto-test : ROUGE (1)` |
| la branche | exit 0 — `contrat : VERT (5 routes x 8 langues, 40 cellules)` | exit 0 — `auto-test : VERT (23 mutants + témoin sain + témoin du blob)` |

L'auto-test gagne un **témoin du blob** : un dépôt jetable où le registre est committé en LF, puis où le fichier du checkout est réécrit en CRLF. Deux mutants joués, tous deux rouges :

| mutant | `contrat` | `auto-test` |
|---|---|---|
| la lecture du blob est neutralisée | exit 0 — avertissement : `docs/dnn-localization/page-descriptions.csv n'a pas pu être lu dans HEAD (blob neutralise (mutant)) : le fichier du dépôt est jugé à la place` | exit 1 — `FAIL témoin du blob : … n'a pas pu être lu dans HEAD (blob neutralise (mutant)) …` |
| le repli silencieux sur le fichier du checkout | exit 0 — `contrat : VERT (5 routes x 8 langues, 40 cellules)` | exit 1 — `FAIL témoin du blob : le registre rendu diffère des octets committés (7872 octets lus, 7866 attendus)` |

Le second est le plus important : **sur un checkout LF, le contrat resterait vert** — c'est le témoin qui rougit.

## 7. Partie (d) — cinq pas de CI rougissent sans montrer leur journal

Cinq pas de `.github/workflows/python-tools-tests.yml` (sur `1991631c`) envoient la sortie du banc dans un `.log`, puis lisent `rc=$?` **sur la ligne suivante**, puis affichent le journal. Sous le shell du runner (`bash --noprofile --norc -eo pipefail`), un banc qui échoue **arrête le pas avant l'affichage** : le job est rouge et sa page ne montre aucune ligne du banc.

| ligne | job de la CI | commande redirigée |
|---:|---|---|
| 834 | `p24-111-typo-portal` | `python -I tools/test_2572-p24-111-typo-portal.py --mutants > mutants.log 2>&1` |
| 1243 | `p24-194-guillemets-garde` | `python -I -X utf8 tools/test_2471-p24-194-guillemets-articles.py --self-test > garde.log 2>&1` |
| 1291 | `p2580-types-proposition-vote` | `python -I tools/test_2580-types-proposition-vote.py --mutants > mutants.log 2>&1` |
| 1416 | `p24-188-noms-jeux-garde` | `python -I tools/test_2471-p24-188-noms-jeux.py --self-test > garde.log 2>&1` |
| 2572 | `p23-70-fallacy-detail-contract` | `python -I tools/test_2457-p23-70-fallacy-detail.py --self-test > selftest.log 2>&1` |

Les 21 autres lignes de commande du fichier **capturent** le code (`&& rc=0 || rc=$?`, ou `rc=0` puis `|| rc=$?`) : la forme existe déjà dans le dépôt (lignes 802, 857, 885, 959, 1049, 1073, 1111, 1201, 1332, 1384, 1481, 1520, 1545, 1624, 1703, 1776, 1816, 1855, 1899, 1950), et le fichier porte déjà le commentaire qui énonce la règle (lignes 932–933 et 1620). Les cinq pas ci-dessus sont ceux qui l'ont manquée.

**Rejeu local** du corps d'étape, sous le shell du runner (`bash --noprofile --norc -eo pipefail`), avec un banc de substitution qui écrit deux lignes puis sort en 1 :

| forme | code du pas | lignes du journal affichées |
|---|---:|---|
| actuelle (redirection, puis `rc=$?`, puis `cat`) | 1 | **aucune** |
| corrigée (`rc=0`, `… > log 2>&1 || rc=$?`, `cat log`, `test $rc -eq 0`) | 1 | **les deux** |

Le journal est bien écrit sur le disque du runner (2 lignes dans les deux cas) : il n'est simplement pas montré.

**La correction n'est pas dans ce grain** : `.github/workflows/**` est le geste d'ai-01. Le finding lui a été remis par le canal de coordination le 30/12. Le pas `p24-194-guillemets-garde` est celui de #2778, fusionné le 29/12 (`697aeec7`) : il n'a jamais affiché son journal.

## 8. Ce qui n'est pas vérifié

- **Aucun poste cp1252 réel n'a été visité.** La campagne rejoue un siège cp1252 par l'émulateur ; la mesure qui manque est celle du poste de web2, qui a vu les 11 rouges.
- **Les bornes de l'émulateur** (§3) : `locale.getencoding()`, `sys.flags.isolated`, `subprocess.Popen` appelé directement, `os.popen`, la sortie sur console.
- **Les 6 commandes que web2 n'a pas jouées** ne sont pas comptées comme vertes et n'ont pas été rejouées ici.
- **Trois outils corrigés n'ont pas été joués avec leurs entrées réelles** : `tools/133-owl-release-note.py`, `tools/2181-reinject-mutations.py` (81 mutations) et les deux scripts de `Validation/`. Leur changement est limité au lancement (`-X utf8`) et à l'`encoding` déclaré.
- **Le rouge préexistant de `2472-w285-pose.py selftest`** reste rouge (§4) : registre épinglé périmé, hors du grain.
- **La sortie console d'un banc** n'est pas rejouée par l'émulateur : sur une console cp1252, un défaut qui imprime une cellule non latine lèverait `UnicodeEncodeError` au lieu d'imprimer sa ligne — le verdict reste rouge, la trace remplace le message.
- **La docstring de module** du banc de la charpente porte encore `⑦` (U+2466) à sa ligne 3. Elle n'est pas imprimée par le lanceur de tests, mais une trace d'exception qui afficherait cette ligne échouerait sur une console cp1252 : la garde vise les docstrings de cas, pas celle du module.
- **La campagne n'est pas jouée par la CI** : elle est un instrument de mesure, à lancer à la main sur un poste cp1252.
- **Les 13 commandes vertes dont la sortie n'est pas de l'UTF-8**, et les 196 fichiers exposés de §1, ne sont pas traités par ce grain : la garde vise les lancements d'enfant et les lectures en mode texte, pas la sortie console du banc lui-même. Un jour, une de ces sorties relue en UTF-8 peut rougir comme les onze.
- **Le périmètre des 100 commandes de web2** est pris aux workflows de `d712e60f` ; les changements de workflow postérieurs à cette révision ne sont pas dans ce périmètre.

## 9. Reproduire

Depuis la racine du dépôt, dans l'arbre du grain :

```bash
# la garde (rouge sur master, verte sur la branche)
python -I -X utf8 tools/test_1460-lancements-enfants-utf8.py

# la campagne, sur un siege cp1252 emule, puis nativement
python -I -X utf8 tools/1460-p24-202-campagne-siege-cp1252.py --travail . --sortie <dossier> --prefixe p24-202 --emulateur tools/1460-p24-202-emule-siege-cp1252.py
python -I -X utf8 tools/1460-p24-202-campagne-siege-cp1252.py --travail . --sortie <dossier> --prefixe p24-202-natif

# la porte (partie c)
python scripts/gates/pr_merge_gate.py --self-test

# le registre des descriptions (partie a) : le témoin du blob joue le checkout CRLF dans un depot jetable
python -I tools/test_2586-page-descriptions.py
python -I tools/test_2586-page-descriptions.py --self-test
```

Le « avant » de la partie (a) se rejoue en installant la version d'avant du banc (`master`) dans l'arbre : sur un checkout réécrit en CRLF, `contrat` est rouge sur `[bytes] CR`.

## 10. Testé et rejeté

- **Lancer l'émulateur avec `-I`** : `-I` fait ignorer `PYTHONPATH` aux enfants — le `sitecustomize.py` qui les instrumente ne serait plus trouvé, et l'émulation serait vide. Avec `-X utf8`, c'est le banc lui-même qui passerait en UTF-8 : il n'y aurait plus de siège cp1252 à montrer. L'émulateur se lance donc **nu**, et c'est la campagne qui le lance.
- **Compter les enfants forcés sur la sortie d'erreur seulement** : un banc qui capture sa sortie avale la ligne d'épilogue. Le compte est donc écrit aussi dans le fichier nommé par `P24_202_EMUL_EPILOGUE`, que la campagne lit.
- **Matérialiser le checkout CRLF par `git checkout HEAD -- <fichier>`** : git ne réécrit pas un fichier déjà à jour. Il faut le retirer, puis `git -c core.autocrlf=true checkout-index -f -- <fichier>`.
- **Un rouge qui ne nomme que le premier fichier en faute** : la garde nomme désormais tous les fichiers d'un coup (29 fichiers pour les lancements muets), sinon chaque tour de correction découvre le suivant.
- **Un témoin posé sur un code non corrigé** : le témoin corrigé de la partie (c), posé sur la fonction d'origine, donne `426/427` et nomme `--read-at 2026-01-01T19:00:00Z`. C'est le contrôle qui prouve que la correction de la fonction est nécessaire — un témoin qui passerait sur le code d'origine ne prouverait rien.

## 11. Les PR du grain

| partie | PR | ce qu'elle touche |
|---|---|---|
| (b) lancements et lectures | la branche de cette fiche | 30 fichiers (`-X utf8`, `encoding`), 3 fichiers nouveaux (émulateur, campagne, garde), le banc de #458, cette fiche et l'index du dossier |
| (c) heure sans fuseau | #2816 | `scripts/gates/pr_merge_gate.py` (une fonction et son témoin) |
| (a) fins de ligne | #2817 | `tools/test_2586-page-descriptions.py` |

Les parties (b) et (c) touchent **deux régions distinctes** du même fichier de la porte (lignes 461 et 764) ; les parties (a) et (b) ne se touchent pas.
