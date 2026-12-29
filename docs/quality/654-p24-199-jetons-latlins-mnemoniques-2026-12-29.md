# P24-199 (#654) — Le contrat des jetons latins des mnémoniques, repinné sur le corpus d'après la conversion

## En bref

`tools/test_mnemonics_to_latin.py` est **rouge depuis cinq semaines** sur `master`, et personne ne le voyait : le test n'est joué par **aucun workflow**, et la garde d'inventaire de #2769 (P24-178) l'exemptait en nommant sa rougeur comme raison (« ROUGE sur l'arbre du 2026-12-28 : 29 cas, 1 échec »).

La rougeur n'était pas un défaut de l'outil : c'était un **contrat périmé**. Le test pinnait le plan de conversion *avant* que la conversion ne soit appliquée au corpus. La conversion a été appliquée par **#2328** (`30f33429`, 21/11/2026) — 66 cellules (52 titres + 14 remarques) — et le test n'a jamais été repinné après. Le plan, depuis, est légitimement vide.

Ce grain fait trois choses, et rien d'autre : **repinner** le contrat sur l'état d'après conversion, **publier** le banc en CI, et **retirer** l'exemption devenue fausse. **Aucun CSV n'est modifié.**

## 1. Ce qui se passe

Le contrat épinglait un plan de 52 cellules (RU 14 / AR 16 / ZH 6 / FA 16) et 0 cellule ambiguë. Il est rouge :

```
FAIL: test_plan_is_52_cells_0_ambiguous
AssertionError: 0 != 52 : plan size drifted: 0 (was 52)
```

Un plan vide n'est pas une absence de travail : c'est le **travail fait**. Le 21/11, #2328 a appliqué au corpus des Vertus la conversion « option B » de #654 (jetons latins conservés) : 66 cellules, 52 titres et 14 remarques.

**Mesuré sur le corpus du 29/12** (mesure rejouable, script `c209-mesure-plan.py`) :

| Mesure | Valeur |
|---|---|
| Lignes du corpus des Vertus | 223 |
| Cellules cibles (19 pks mnémoniques × 4 langues) | **76** |
| Cellules portant déjà le jeton latin | **76 / 76** |
| Plan (titres) | **0** |
| Plan (remarques, portée opt-in) | **0** |
| Cellules ambiguës | **0** |
| pks mnémoniques sans jeton lisible en `title_fr` | **0** |

Le plan est vide **et** les 76 cellules portent leur jeton : les deux faits sont vrais, et ils disent deux choses différentes (voir § 3).

## 2. Pourquoi la rougeur est restée muette

Le test n'est joué par aucun workflow : `git grep -l test_mnemonics_to_latin .github/workflows/` ne rend **aucune ligne**. La garde d'inventaire de #2769 le nommait en `EXEMPTIONS` avec, pour seule raison, sa propre rougeur. C'est la règle 1.c de cette garde qui décide de l'état : *une exemption est vraie tant qu'aucun workflow ne le joue* — et le test, exempté, ne jouait nulle part. La rougeur ne pouvait donc pas remonter : elle était la raison de l'exemption, et l'exemption la protégeait.

C'est le P24-178 qui l'a nommée, dans sa fiche : « Le banc `tools/test_mnemonics_to_latin.py` est **rouge** et le reste : il n'est joué par aucun workflow, donc personne ne le voit. C'est un grain à part (le publier, ou le corriger) ». Ce grain est celui-là.

## 3. Ce qui change

### 3.1 Le contrat est repinné sur l'état d'après conversion

Le test qui pinnait « 52 cellules à convertir » est remplacé par trois contrôles :

| Test | Ce qu'il épingle | Sens de la dérive qu'il prend |
|---|---|---|
| `test_plan_is_empty_after_the_option_b_conversion` | plan des titres **vide**, 0 ambiguë, 0 par langue | une translittération **réapparue** |
| `test_remark_plan_is_empty_too` | plan des remarques (opt-in) **vide**, 0 ambiguë | idem, sur la portée opt-in |
| `test_all_76_target_cells_carry_the_latin_mnemonic` | les **76** cellules cibles portent le jeton latin de leur homologue FR | la conversion **incomplète** |

Les deux sens sont épinglés **à dessein** : « le plan est vide » seul serait aussi satisfait par un corpus qui aurait **perdu** ses mnémoniques. Le troisième test est celui qui l'empêche.

`test_all_19_mnemonic_pks_present_in_corpus` est conservé tel quel (les 19 pks sont dans le corpus, avec leur mnémonique FR lisible).

Le banc passe de **29 cas (1 échec)** à **31 cas, tous verts**.

### 3.2 Le banc est publié en CI

Un job `mnemonics-to-latin` est posé dans `.github/workflows/python-tools-tests.yml` par l'outil `tools/458-p24-97-insert.py ci-job` (seau `a3`), avec la recette de la maison : verdict lu par motif (`^OK( \(skipped=[0-9]+\))?$`), jamais par la dernière ligne ; **plancher de 31 cas** ; **plafond de 0 sauts** ; lecture des sautes protégée par `|| true` (le même garde que les quatre bancs de #2779).

Après la fusion de `master` dans la branche (#2779 est fusionné), le job **voisine** celui de W2-109 : les deux sont du seau `a0-a3` et se posent devant son ancre, W2-109 (`a0`) puis celui-ci (`a3`), chacun avec son commentaire, sa commande et son plancher (3 et 31). *Mesuré* sur l'arbre fusionné : `check` de l'outil est VERT, et la lecture YAML (PyYAML) trouve les deux jobs.

### 3.3 L'exemption devenue fausse est retirée

Dès le job posé, la garde de #2769 **rougit** en nommant la cible — c'est sa règle 1.c :

```
[ROUGE] inventaire : exemption(s) perimee(s) : desormais joue(s) par un workflow -- la retirer :
tools/test_mnemonics_to_latin.py (python-tools-tests.yml)
```

L'exemption est donc retirée dans **la même PR** : l'inventaire passe de « 72 `test_*.py` suivis : 61 joues, 11 exemptes » à « **72 suivis : 62 joues, 10 exemptes** », et la garde redevient verte.

*Sur l'arbre fusionné* (`master` `128fa0a0`, qui joue depuis les quatre bancs de la boutique — #2779 — et la branche qui publie celui-ci), la même commande mesure « 72 `test_*.py` suivis : **66 joues, 6 exemptes** » : les 61 de `0a24a16b`, plus quatre, plus un.

## 4. Les contrôles inverses

Un contrat qui ne sait pas rougir ne prouve rien. Le CSV a été muté **deux fois**, chaque fois annulé par **copie** (jamais `git checkout --`), l'octet du fichier comparé après restauration.

| Mutation | Ce qu'elle casse | Code de sortie | Test qui rougit |
|---|---|---|---|
| le jeton latin retiré d'une cellule RU (`Силлогизм Camestres` → `Силлогизм Каместрес`) | la conversion n'est plus complète | **1** | `test_all_76_target_cells_carry_the_latin_mnemonic` |
| une translittération réapparue dans une cellule FA (`قیاس Camestres` → `قیاس کامسترس`) | il y a de nouveau quelque chose à convertir | **1** | `test_plan_is_empty_after_the_option_b_conversion` |

Avant les mutations, le contrat intact passe (code 0). Après restauration, le sha256 du CSV est **identique à celui du départ** (`1795301f008d2753275c0f00146097d39ac8713e3caa04f69d3fda6922f0e15d`) et `git status` sur le CSV est vide.

## 5. Ce qui est mesuré, et comment le re-mesurer

| Mesure | Valeur | Commande |
|---|---|---|
| Test avant correction | 29 cas, **1 échec** | `python -X utf8 -I tools/test_mnemonics_to_latin.py` |
| Test après repin | **31 cas, `OK`, code 0** | `python -X utf8 -I tools/test_mnemonics_to_latin.py` |
| Plan et cellules cibles | plan 0 / 0 ambigu, **76 / 76** jetons latins | script de mesure (voir § 1) |
| Contrôles inverses | **2 mutations, 2 rouges**, corpus restauré à l'octet près | voir § 4 |
| Garde d'inventaire (#2769), exemption encore là | **ROUGE** — 35 contrôles, 32 OK, **3 rouges**, exemption nommée | `python -X utf8 -I tools/test_458-p24-178-verdicts.py` |
| Garde d'inventaire (#2769), exemption retirée | **VERT** — 35 contrôles, 35 OK, 0 rouge ; sur la branche avant fusion : 72 `test_*.py` suivis : 62 joues, 10 exemptes ; sur l'arbre fusionné (`master` `128fa0a0` + branche) : 72 suivis : **66 joues, 6 exemptes** | `python -X utf8 -I tools/test_458-p24-178-verdicts.py` |
| Jobs du workflow après insertion | 60 (59 sur `master` + 1) avant la fusion ; **64** sur l'arbre fusionné (63 sur `master` `128fa0a0` + 1), les deux jobs du seau `a0-a3` présents | lecture YAML (PyYAML) |
| `check` de l'outil d'insertion | VERT (code 0) | `python -I tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml` |
| Salle de test de l'outil d'insertion | 32 tests, `OK` | `python -X utf8 -I tools/test_458-p24-97-insert.py` |

## 6. Ce qui n'est pas vérifié ici

- **Les cellules de remarque ne sont épinglées dans aucun sens.** *Mesuré* le 29/12 sur le corpus :
  des **76** cellules de remarque (19 pks × 4 langues), **18** portent le jeton latin de leur
  homologue FR et **58** ne le portent pas (aucune n'est vide). Ce contrat n'épingle ni les unes ni
  les autres : une remarque qui perd son jeton latin ne fait rougir aucun banc. Relevé par web2 en
  contre-revue (mutation d'une remarque : aucun rouge), confirmé par cette mesure. C'est un grain à
  part, pas une urgence : il n'est pas dans les trois choses que fait ce grain.
- **Le contenu des 14 cellules de remarque converties par #2328** n'est pas relu : seul le plan
  (vide) est épinglé, pas le texte des remarques.
- **Aucun CSV n'est modifié par cette PR** : le corpus est lu, pas réécrit. Les mutations du § 4 ont été annulées par copie et l'octet du fichier a été comparé.
- **Le runner GitHub** : le job est posé par l'outil et sa recette est relue ; le run de la CI sur la tête de la branche est le contrôle qui reste à lire.
- **Le site servi** n'est pas en cause : ce grain ne pose rien sur le site et ne touche à aucun fichier servi.

## 7. Le lien

- Issue de l'outil : #654 (conversion des jetons latins) ; PR de la conversion : #2328 (`30f33429`).
- Grain P24-199 de #458 ; garde d'inventaire : #2769 (P24-178), fiche `docs/quality/458-p24-178-verdits-bancs-2026-12-28.md`.
- Outil d'insertion : `tools/458-p24-97-insert.py` (P24-97, #458).

*po-2024*
