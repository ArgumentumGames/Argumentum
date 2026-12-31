# P24-199 (#654) — Le contrat des jetons latins des mnémoniques, repinné sur le corpus d'après la conversion

> **Révisé une troisième fois le 30/12/2026 — Q-REMARQUES : recommandation (b) remise au mainteneur le 29/12 à 23:13:00Z, réponse du mainteneur pas encore revenue.** Les cellules que le § 6 disait « nommées, pas décidées » sont **préparées, pas décidées** (PR #2808, en brouillon) : les deux translittérations du pk 115 portent le jeton latin `Darapti` (russe, persan) ; le faux nom `Ferison` est retiré de la `remark_es` du pk 126, et son équivalent cyrillique de sa `remark_ru` — la cellule que le § 6 disait invisible ; **les sept autres sont laissées** par la recommandation. Dans cette PR, quatre cellules du corpus des Vertus changent, son export 2sxc est régénéré par l'exporteur (4 éléments `<Example>`), le banc gagne une section 6c qui lit tous les pks sur les 8 langues (35 → 40 cas) et le plancher du job passe de 35 à 40. **Les comptes de cette fiche décrivent le corpus d'avant** et ne sont pas réécrits ; ceux d'après sont dans la fiche du grain : `654-q-remarques-mnemoniques-2026-12-30.md`. Ici, seuls ce bloc et deux renvois (§ 3.4, § 6) changent.
>
> **Révisé le 29/12/2026, après la contre-lecture de web2 (commentaire `8196380921`).** Le **périmètre** des contrôles est dit là où la règle est écrite (§ 3.4, § 6) : hors de 19 pks × 4 langues, rien n'est lu. Les cellules du corpus que ce périmètre laisse dehors sont comptées (§ 3.4), et celles qui contredisent la règle sont nommées sans être tranchées (§ 6) ; le **gain** a son contrôle inverse et l'**échange à taille constante** sa limite mesurée (§ 4) ; un homoglyphe de la première rangée du tableau du § 4 est corrigé (une lettre arabe avait pris la place d'une lettre cyrillique). Du texte seulement : ni le banc, ni le job, ni le corpus ne changent. **Révisé une seconde fois le 29/12/2026, après la relecture de web2 (commentaire `8198224014`).** Une figure était fausse : **huit** cellules de remarque hors du périmètre contredisent la règle, et non trois — les deux anomalies de miroir des pks 107 et 109 ont leurs sœurs en anglais, en portugais et en espagnol (§ 3.4, § 6). La liste remise au mainteneur est complète : **dix cellules sur quatre pks contredisent la règle**, plus une, dans le périmètre, qui porte le même faux nom en translittération et qu'aucun contrôle ne voit. Seul du texte change : un commentaire du banc, un commentaire de la garde de verdicts, cette fiche et sa rangée d'index ; ni le comportement du banc, ni le job, ni le corpus. `master` ayant bougé (`5d6c0cc7`, dix PR fusionnées), il est fusionné dans la branche — sans conflit, jamais rebasée — et les organes sont rejoués sur cet arbre (§ 3.3, § 5).

## En bref

`tools/test_mnemonics_to_latin.py` est **rouge depuis cinq semaines** sur `master`, et personne ne le voyait : le test n'est joué par **aucun workflow**, et la garde d'inventaire de #2769 (P24-178) l'exemptait en nommant sa rougeur comme raison (« ROUGE sur l'arbre du 2026-12-28 : 29 cas, 1 échec »).

La rougeur n'était pas un défaut de l'outil : c'était un **contrat périmé**. Le test pinnait le plan de conversion *avant* que la conversion ne soit appliquée au corpus. La conversion a été appliquée par **#2328** (`30f33429`, 21/11/2026) — 66 cellules (52 titres + 14 remarques) — et le test n'a jamais été repinné après. Le plan, depuis, est légitimement vide.

Ce grain fait quatre choses, et rien d'autre : **repinner** le contrat sur l'état d'après conversion, **publier** le banc en CI, **retirer** l'exemption devenue fausse, et **trancher puis épingler ce qu'une cellule de remarque doit porter** (§ 3.4). **Aucun CSV n'est modifié.**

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

Le banc passe de **29 cas (1 échec)** à **31 cas, tous verts** — puis à **35 cas** avec les quatre contrôles du champ « remark » (§ 3.4).

### 3.2 Le banc est publié en CI

Un job `mnemonics-to-latin` est posé dans `.github/workflows/python-tools-tests.yml` par l'outil `tools/458-p24-97-insert.py ci-job` (seau `a3`), avec la recette de la maison : verdict lu par motif (`^OK( \(skipped=[0-9]+\))?$`), jamais par la dernière ligne ; **plancher de 35 cas** ; **plafond de 0 sauts** ; lecture des sautes protégée par `|| true` (le même garde que les quatre bancs de #2779).

Après la fusion de `master` dans la branche (#2779 est fusionné), le job **voisine** celui de W2-109 : les deux sont du seau `a0-a3` et se posent devant son ancre, W2-109 (`a0`) puis celui-ci (`a3`), chacun avec son commentaire, sa commande et son plancher (3 et 35). *Mesuré* sur l'arbre fusionné : `check` de l'outil est VERT, et la lecture YAML (PyYAML) trouve les deux jobs.

### 3.3 L'exemption devenue fausse est retirée

Dès le job posé, la garde de #2769 **rougit** en nommant la cible — c'est sa règle 1.c :

```
[ROUGE] inventaire : exemption(s) perimee(s) : desormais joue(s) par un workflow -- la retirer :
tools/test_mnemonics_to_latin.py (python-tools-tests.yml)
```

L'exemption est donc retirée dans **la même PR** : l'inventaire passe de « 72 `test_*.py` suivis : 61 joues, 11 exemptes » à « **72 suivis : 62 joues, 10 exemptes** », et la garde redevient verte.

*Sur l'arbre fusionné* (`master` `128fa0a0`, qui joue depuis les quatre bancs de la boutique — #2779 — et la branche qui publie celui-ci), la même commande mesure « 72 `test_*.py` suivis : **66 joues, 6 exemptes** » : les 61 de `0a24a16b`, plus quatre, plus un.

*Sur le second arbre fusionné* (`master` `5d6c0cc7` — dix PR fusionnées le 29/12 au soir, dont #2778 et #2767 — plus la branche, fusionnée sans conflit et jamais rebasée), la même commande mesure « 74 `test_*.py` suivis : **67 joues, 7 exemptes** » — deux bancs suivis de plus depuis `128fa0a0`, l'un joué, l'autre exempt — et la garde y joue **38 contrôles, 38 OK** (trois de plus, posés sur `master` entre-temps) ; 86 bancs appelés par 9 workflows.

### 3.4 Le champ « remark » : ce qu'une remarque doit porter (tranché le 29/12)

> **Amendement du 30/12.** Les cellules que cette section nomme hors du périmètre sont corrigées dans la PR #2808 (en brouillon : recommandation (b), réponse du mainteneur attendue) : lire `654-q-remarques-mnemoniques-2026-12-30.md`. Le texte daté du 29/12 qui suit n'est pas réécrit.

**La question à trancher d'abord.** web2, en contre-revue du 29/12 (remarque R-c), a refusé d'épingler les 18 cellules de remarque « pour une raison de fond : 58 des 76 remarques ne portent pas le jeton. Épingler "toute remarque porte son jeton latin" serait faux sur le corpus d'aujourd'hui ; épingler "18 le portent" figerait un fait que personne n'a décidé. Le grain à part doit d'abord trancher ce qu'une remarque **doit** porter. » La question est de corpus : elle appartient à la lane po-2024, et elle est tranchée ici.

**La règle (R1).** La source canonique d'une remarque est `remark_fr` — c'est déjà ce que fait l'outil : dans `build_conversion_plan`, le jeton du champ « remark » est lu dans `remark_fr`, si bien qu'une remarque dont la source FR ne nomme aucun jeton est **hors du périmètre** de la conversion. D'où la règle :

> Une remarque nomme le jeton latin **si et seulement si** sa source FR le nomme ; et, quand elle le nomme, elle le nomme **en latin** (option B de #654 : « jetons latins conservés »).

**Ce que la règle donne, mesuré sur le corpus du 29/12** — **dans le périmètre des contrôles : les 19 pks mnémoniques × les 4 langues du banc** (76 cellules de remarque) :

| Ensemble | Combien | Ce que c'est |
|---|---:|---|
| cellules issues de `remark_fr` (pks 116/117/118/119 × 4 langues) | **16** | doivent porter le jeton latin de leur pk — **dérivé** de `remark_fr`, pas un nombre écrit |
| anomalies de miroir (`remark_ru` pk=107 et pk=109) | **2** | portent un jeton alors que leur `remark_fr` n'en nomme pas : la remarque RU reprend le titre (« Силлогизм Celarent — … ») |
| les autres | **58** | ne nomment aucun jeton : c'est ce que la règle attend d'elles (leur `remark_fr` n'en nomme pas) |

**Les 2 anomalies sont nommées, pas décidées.** Ce qu'elles doivent porter n'est pas tranché : trancher supposerait de **changer le contenu d'une carte**, qui est hors de portée d'un worker sans décision de mainteneur. Elles sont donc épinglées comme **détecteurs de changement** : si elles perdent leur jeton, ou si elles le portent translittéré, un humain est averti. Le pin ne dit pas que le jeton y est à sa place.

**Les quatre contrôles ajoutés** (`TestRemarkCells`, dans `tools/test_mnemonics_to_latin.py`) :

| Test | Ce qu'il épingle | Sens |
|---|---|---|
| `test_the_cells_from_the_fr_source_carry_their_latin_mnemonic` | les **16** cellules issues de `remark_fr` portent leur jeton | perte d'un jeton |
| `test_the_two_named_mirror_anomalies_still_carry_their_latin_mnemonic` | les **2** anomalies sont dans l'état mesuré | perte, translittération, ou changement décidé |
| `test_no_other_remark_cell_carries_a_latin_mnemonic` | **aucune autre** cellule de remarque **du périmètre** ne porte de jeton latin | apparition d'un jeton latin **dans le périmètre** ; à l'extérieur, rien n'est lu (ci-dessous) |
| `test_the_pinning_detects_the_loss_of_a_token` | **contrôle inverse** : la perte est vue (18 cellules × 2 modes de mutation) | un pin qui ne sait pas rougir |

Le troisième contrôle ferme la boucle du premier : l'ensemble est **dérivé** de `remark_fr`, donc si `remark_fr` change, l'ensemble change — et le troisième contrôle voit que la cellule porte encore un jeton qu'aucun pin ne couvre. Rien ne reste dans l'ombre **dans ce périmètre**. Il n'est pas le corpus entier : ce qu'il laisse dehors est mesuré ci-dessous.

**Le périmètre, et ce qu'il laisse dehors (précisé le 29/12, après la contre-lecture de web2).** La règle R1 est écrite pour toute remarque ; les quatre contrôles ne lisent que **19 pks × 4 langues** : les pks mnémoniques (`MNEMONIC_PKS`, les rangées « Syllogisme <M> ») et les langues du banc (`ru`, `ar`, `zh`, `fa`). Les trois fonctions helpers passent tout autre pk, et ne parcourent que ces quatre langues. *Mesuré sur le corpus entier* (223 rangées, 8 colonnes `remark_*`, commande du § 5) : **46** cellules de remarque portent un jeton latin. Le banc en lit **18** — les 16 dérivées et les 2 anomalies ci-dessus — et n'en lit pas **28** : **22** parce que leur langue est hors du banc (les 16 cellules `fr`, `en`, `es` et `pt` des pks 116 à 119, et 6 cellules des pks 107, 109 et 126), **6** parce que leur pk est hors des 19 (le pk 115). **Huit cellules hors du périmètre contredisent la règle** (*mesuré*, commande du § 5) : **six** de ces 28 — les `remark_pt` et `remark_es` du pk 107, les `remark_en`, `remark_pt` et `remark_es` du pk 109, la `remark_es` du pk 126, qui nomment un jeton que leur source FR ne nomme pas — et **deux** qui ne portent aucun jeton latin, donc ne comptent pas dans les 28 : `remark_ru` et `remark_fa` du pk 115, qui portent une translittération là où leur source FR nomme `Darapti`. Nommées au § 6, non tranchées.

**Deux limites mesurées** (§ 4, mutations rejouées sur le CSV, corpus restauré à l'octet près) :

- **une remarque hors du périmètre n'est vue par aucun contrôle** : le pk 115 qui perd son jeton en `ar`, ou dont la translittération russe devient `Darapti`, et le pk 110 qui gagne `Celarent` en `ru` — **0 rouge** chacun ;
- **l'ensemble dérivé est épinglé par sa taille (16), non par ses membres** : si le pk 116 sort de `remark_fr` (sa source FR et ses 4 cellules perdent `Darapti`) pendant que le pk 106 y entre (sa source FR et ses 4 cellules gagnent `Barbara`, le jeton de son titre), l'ensemble reste à 16, rien ne manque ni ne dépasse, et le banc entier reste vert — **0 rouge**.

## 4. Les contrôles inverses

Un contrat qui ne sait pas rougir ne prouve rien. Le CSV a été muté **deux fois**, chaque fois annulé par **copie** (jamais `git checkout --`), l'octet du fichier comparé après restauration.

| Mutation | Ce qu'elle casse | Code de sortie | Test qui rougit |
|---|---|---|---|
| le jeton latin retiré d'une cellule RU (`Силлогизм Camestres` → `Силлогизм Каместрес`) | la conversion n'est plus complète | **1** | `test_all_76_target_cells_carry_the_latin_mnemonic` |
| une translittération réapparue dans une cellule FA (`قیاس Camestres` → `قیاس کامسترس`) | il y a de nouveau quelque chose à convertir | **1** | `test_plan_is_empty_after_the_option_b_conversion` |
| **A** — le jeton d'une cellule de remarque **dérivée** est supprimé (`remark_zh` pk=116 : `Darapti 属于第三格` → `属于第三格`) | la remarque ne porte plus le jeton de sa source FR | **1** | **4** : `test_remark_plan_is_empty_too`, `test_the_cells_from_the_fr_source_carry_their_latin_mnemonic`, `test_no_other_remark_cell_carries_a_latin_mnemonic`, `test_the_pinning_detects_the_loss_of_a_token` |
| **B** — le jeton d'une **anomalie de miroir** est supprimé (`remark_ru` pk=107 : `Силлогизм Celarent — пример…` → `Силлогизм — пример…`) | la cellule ne porte plus son jeton | **1** | **3** : `test_the_two_named_mirror_anomalies_still_carry_their_latin_mnemonic`, `test_no_other_remark_cell_carries_a_latin_mnemonic`, `test_the_pinning_detects_the_loss_of_a_token` |
| **C** — le jeton d'une cellule de remarque dérivée est **translittéré** (`remark_ru` pk=116 : `Darapti относится…` → `Дарапти относится…`) | la conversion n'est plus complète | **1** | **4** : `test_remark_plan_is_empty_too` + les trois nouveaux |
| **D** — **gain** : un jeton **apparaît** sur une cellule non épinglée du périmètre (`remark_fa` pk=106 : `Celarent` et une espace, ajoutés en tête de la cellule — le jeton d'un autre pk) | un jeton que personne n'a décidé | **1** | `test_no_other_remark_cell_carries_a_latin_mnemonic` |
| **E** — **échange à taille constante** : le pk 116 sort de `remark_fr` (source FR et 4 cellules perdent `Darapti`) pendant que le pk 106 y entre (source FR et 4 cellules gagnent `Barbara`, le jeton de son titre) | l'ensemble dérivé change de membres sans changer de taille | **0** | aucun — **limite mesurée** (§ 3.4) |

**Gain et échange (rejoués le 29/12, sur la remarque de web2).** Le jeu de l'auteur ne contenait que des pertes et une translittération : A, B, C et les deux premières rangées. **D** est le contrôle inverse du gain : **1 rouge**, le contrôle d'exhaustivité. **E** mesure la seconde limite : le premier contrôle épingle la **taille** de l'ensemble dérivé (16), pas ses membres — l'échange passe, **0 rouge**.

**Hors du périmètre, rien ne rougit (mesuré).** Trois mutations d'un pk hors des 19 — `remark_ar` pk=115 perd `Darapti` ; `remark_ru` pk=115 passe de sa translittération à `Darapti` ; `remark_ru` pk=110 gagne `Celarent` — laissent le banc à **35 cas, `OK`, code 0** : les pks 110 et 115 sont des rangées de figure, qu'aucun helper ne lit (§ 3.4). Le témoin joué dans les mêmes conditions : **A**, rejouée, fait bien **4 rouges**, les quatre de sa rangée.

Les cinq gestes D, E et ces trois ont été rejoués sur le CSV du corpus, chacun par remplacement d'octets d'**un seul champ d'un seul enregistrement** (dix pour E), annulé par **copie** ; le sha256 du fichier a été retrouvé identique après chacun, et `git status` sur le CSV est vide à la fin.

**Ce que la mutation B prouve.** Avant ce grain, **aucun** des contrôles existants ne rougissait sur une remarque qui perd son jeton : le plan des remarques ne regarde pas le pk 107, dont `remark_fr` ne nomme aucun jeton, et le contrôle des 76 cellules ne regarde que les titres. C'est le trou que web2 a mesuré en contre-revue (« une remarque qui perd son jeton latin ne fait rougir aucun banc »). Après ce grain, B fait rougir **3** contrôles, dont les trois nouveaux.

Avant les mutations, le contrat intact passe (code 0). Après restauration, le sha256 du CSV est **identique à celui du départ** (`1795301f008d2753275c0f00146097d39ac8713e3caa04f69d3fda6922f0e15d`) et `git status` sur le CSV est vide.

## 5. Ce qui est mesuré, et comment le re-mesurer

| Mesure | Valeur | Commande |
|---|---|---|
| Test avant correction | 29 cas, **1 échec** | `python -X utf8 -I tools/test_mnemonics_to_latin.py` |
| Test après repin | **35 cas, `OK`, code 0** (31 avant le tranche du § 3.4) | `python -X utf8 -I tools/test_mnemonics_to_latin.py` |
| Plan et cellules cibles | plan 0 / 0 ambigu, **76 / 76** jetons latins | script de mesure (voir § 1) |
| Cellules de remarque | **16** dérivées de `remark_fr`, **2** anomalies de miroir nommées, **58** sans jeton, **0** autre cellule porteuse — **dans le périmètre**. Sur le corpus entier : **46** cellules porteuses, **18** lues par le banc, **28** non lues. Contredisent la règle R1 : **8** hors du périmètre (6 de ces 28, 2 sans jeton latin) et **2** dans le périmètre (les anomalies de miroir) — **10** sur 4 pks | commande ci-dessous |
| Contrôles inverses | **10 mutations jouées : 6 rouges** (les deux premières rangées du § 4, A, B, C et le gain D), **4 sans aucun rouge** (l'échange E et les trois mutations des pks 110 et 115, hors du périmètre) ; corpus restauré à l'octet près (sha256 identique) | voir § 4 |
| Garde d'inventaire (#2769), exemption encore là | **ROUGE** — 35 contrôles, 32 OK, **3 rouges**, exemption nommée | `python -X utf8 -I tools/test_458-p24-178-verdicts.py` |
| Garde d'inventaire (#2769), exemption retirée | **VERT** — 35 contrôles, 35 OK, 0 rouge ; sur la branche avant fusion : 72 `test_*.py` suivis : 62 joues, 10 exemptes ; sur l'arbre fusionné (`master` `128fa0a0` + branche) : 72 suivis : **66 joues, 6 exemptes** ; sur le second arbre fusionné (`master` `5d6c0cc7` + branche) : **38 contrôles, 38 OK, 0 rouge**, 74 suivis : **67 joues, 7 exemptes** | `python -X utf8 -I tools/test_458-p24-178-verdicts.py` |
| Jobs du workflow après insertion | 60 (59 sur `master` + 1) avant la fusion ; **64** sur l'arbre fusionné (63 sur `master` `128fa0a0` + 1) ; **67** sur le second arbre fusionné (66 sur `master` `5d6c0cc7` + 1), clés uniques, les deux jobs du seau `a0-a3` présents | lecture YAML (PyYAML) |
| `check` de l'outil d'insertion | VERT (code 0) | `python -I tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml` |
| Salle de test de l'outil d'insertion | 32 tests, `OK` ; **40 tests, `OK`** sur le second arbre fusionné (l'outil a changé sur `master` entre-temps) | `python -X utf8 -I tools/test_458-p24-97-insert.py` |

**Re-mesurer les cellules de remarque sur le corpus entier** (depuis la racine du dépôt ; lecture seule) :

```bash
python -X utf8 -I - <<'EOF'
import csv, sys
sys.path.insert(0, "tools")
import mnemonics_to_latin as M
rows = list(csv.DictReader(open("Cards/Fallacies/Argumentum Virtues - Taxonomy.csv", encoding="utf-8-sig", newline="")))
cells = {(int(r["pk"]), c[len("remark_"):]) for r in rows for c in r if c.startswith("remark_") and M.has_latin_mnemonic(r[c])}
inside = {(pk, lang) for pk in M.MNEMONIC_PKS for lang in M.LANGS}
print("rangees :", len(rows), "| porteuses :", len(cells), "| lues par le banc :", len(cells & inside), "| non lues :", len(cells - inside))
r115 = [r for r in rows if r["pk"] == "115"][0]
print("pk 115, jeton latin :", {c[len("remark_"):]: M.has_latin_mnemonic(r115[c]) for c in r115 if c.startswith("remark_")})
print("porteuses non lues :", sorted(cells - inside))
tok = lambda s: {m.group(1) for m in M._MNEMONIC_RE.finditer(s or "")}
bad = [(int(r["pk"]), c[len("remark_"):]) for r in rows for c in r
       if c.startswith("remark_") and (tok(r[c]) or tok(r["remark_fr"])) and tok(r[c]) != tok(r["remark_fr"])]
print("contredisent R1, hors perimetre :", sorted(b for b in bad if b not in inside))
print("contredisent R1, dans le perimetre :", sorted(b for b in bad if b in inside))
EOF
```

Attendu, mesuré le 29/12 : `rangees : 223 | porteuses : 46 | lues par le banc : 18 | non lues : 28` ; puis, pour le pk 115, le jeton latin **présent** en `fr`, `en`, `pt`, `ar`, `es` et `zh`, **absent** en `ru` et en `fa` (§ 6). Puis les **28 porteuses non lues, listées** — la commande ne les montrait pas, et c'est là qu'une première version de la fiche a compté trois cellules contredisant la règle au lieu de huit — : 16 des pks 116 à 119 (`fr`, `en`, `es`, `pt`), 6 du pk 115 (`fr`, `en`, `pt`, `es`, `ar`, `zh`), 2 du pk 107 (`es`, `pt`), 3 du pk 109 (`en`, `es`, `pt`), 1 du pk 126 (`es`). Puis les cellules qui contredisent la règle R1 (une remarque nomme un jeton latin si et seulement si sa source FR le nomme) : hors du périmètre, **8** — `(107, 'es')`, `(107, 'pt')`, `(109, 'en')`, `(109, 'es')`, `(109, 'pt')`, `(115, 'fa')`, `(115, 'ru')`, `(126, 'es')` ; dans le périmètre, **2** — `(107, 'ru')`, `(109, 'ru')`.

## 6. Ce qui n'est pas vérifié ici

> **Amendement du 30/12.** Les dix cellules contredisant la règle et la cellule au faux nom cyrillique, ci-dessous « nommées, pas décidées », sont **préparées, pas décidées** : trois sont corrigées, le faux nom cyrillique aussi, sept sont laissées par la recommandation (b), dans la PR #2808, en brouillon — réponse du mainteneur attendue ; la section 6c du banc lit désormais tout le corpus sur les 8 langues. Détail et mesures : `654-q-remarques-mnemoniques-2026-12-30.md`. Le texte daté du 29/12 qui suit n'est pas réécrit.

- **Les cellules de remarque sont épinglées dans un périmètre, pas sur tout le corpus** (§ 3.4 :
  les 19 pks mnémoniques × les 4 langues du banc) : les 16 cellules issues de
  `remark_fr` dans les deux sens, les 2 anomalies de miroir en détecteur de changement, et
  l'exhaustivité (aucune autre cellule **du périmètre** ne porte de jeton). *Restent hors de portée, et c'est
  dit* : (a) **ce que les 2 anomalies doivent porter** n'est pas tranché — le dire supposerait de
  changer le contenu d'une carte, qui est hors de portée d'un worker ; (b) une remarque qui
  nommerait un jeton **translittéré** hors des cellules épinglées ne serait pas vue : l'outil
  n'a pas de table de translittération et le champ « remark » est de la prose (le chemin
  « remark » de l'outil est ambigu par construction) ; ce qui est vu, c'est l'apparition d'un
  jeton **latin** dans le périmètre ; (c) **rien n'est lu hors du périmètre** — ni un pk hors des
  19, ni une langue hors des quatre : *mesuré*, **28 cellules porteuses** ne le sont pas (§ 3.4),
  et **huit cellules hors du périmètre contredisent la règle** — six de ces 28, deux qui ne
  portent aucun jeton latin. **Aucune décision n'est prise ici** : corriger serait changer le
  contenu d'une carte. Le **pk 115** (`Syllogisme de 3e figure`, rangée de figure) a une
  `remark_fr` qui nomme `Darapti` ; `remark_en`, `remark_pt`, `remark_es`, `remark_ar` et
  `remark_zh` le portent en latin, mais **`remark_ru` et `remark_fa` portent une translittération**
  (cyrillique, perso-arabe) : deux cellules. La `remark_es` du **pk 126** (jeton de son titre :
  `Fresison`) nomme **`Ferison`**, le jeton d'un autre pk, alors que sa source FR n'en nomme
  aucun : une cellule. Et **cinq cellules font, hors du périmètre, ce que font les deux anomalies
  de miroir** : les `remark_pt` et `remark_es` du **pk 107** nomment `Celarent`, les `remark_en`,
  `remark_pt` et `remark_es` du **pk 109** nomment `Ferio`, alors que leurs sources FR n'en
  nomment aucun. Avec ces deux anomalies, **dix cellules sur quatre pks** contredisent la règle.
  Ces cellules sont **nommées, pas décidées** : à porter à la décision du mainteneur, pas à
  trancher dans cette PR. **Une cellule du périmètre porte le même faux nom, et aucun contrôle
  ne la voit** : la `remark_ru` du pk 126 — dans le périmètre, parmi les 58 sans jeton — s'ouvre
  sur la translittération cyrillique de `Ferison`. Elle ne contredit pas la règle telle qu'elle
  est écrite (sa source FR ne nomme rien, elle ne porte aucun jeton latin) ; le nom est faux,
  et c'est la limite (b) ; (d) l'ensemble dérivé est épinglé par sa **taille** (16), non par
  ses membres :
  un échange à taille constante n'est pas vu (§ 4, mutation E).
- **Le contenu des 14 cellules de remarque converties par #2328** n'est pas relu : seul le plan
  (vide) et la présence du jeton sont épinglés, pas le texte des remarques.
- **Aucun CSV n'est modifié par cette PR** : le corpus est lu, pas réécrit. Les mutations du § 4 ont été annulées par copie et l'octet du fichier a été comparé.
- **Le runner GitHub** : le job est posé par l'outil et sa recette est relue ; le run de la CI sur la tête de la branche est le contrôle qui reste à lire.
- **Le site servi** n'est pas en cause : ce grain ne pose rien sur le site et ne touche à aucun fichier servi.

## 7. Le lien

- Issue de l'outil : #654 (conversion des jetons latins) ; PR de la conversion : #2328 (`30f33429`).
- Grain P24-199 de #458 ; garde d'inventaire : #2769 (P24-178), fiche `docs/quality/458-p24-178-verdits-bancs-2026-12-28.md`.
- Outil d'insertion : `tools/458-p24-97-insert.py` (P24-97, #458).

*po-2024*
