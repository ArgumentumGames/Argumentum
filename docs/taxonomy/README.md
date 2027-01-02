# docs/taxonomy — constats datés des chantiers de taxonomie

<!-- index-of-record -->

Ce dossier ne fait que grossir : chaque chantier y dépose ses rapports datés, ses
annotations CSV et ses scripts compagnons. Rien ne s'y supprime — chaque fichier
est une pièce. Ce README **est** l'index de record du dossier depuis le 23/11/2026 :
il cite les **177 fichiers** suivis, ce README compris, à travers les tranches **#498** (65), **#141**
(21), **#499** (37), **#847** (15), **#202**, **#299**, **#986** et les cinq
documents non numérotés (9), puis **#192** (8), **#497** (9), **#600** (5),
**#2438** (6) et **#2539** (1). La
marque d'index a été posée avec la **dernière** tranche, conformément à
[`docs/agents/consolidation.md`](../agents/consolidation.md) (§ *Procedure* :
« Add the marker last »). À partir de maintenant **la CI tient la complétude** :
`python -I tools/test_docs-index-contract.py` rougit un fichier ajouté au dossier
sans ligne d'index, un lien mort, ou une ligne citante sans statut.

## Où en est #498 — fermé le 17 novembre 2026

Indexé sur master `4d187340`. #498 est **clos** (ai-01, 17/11) : schéma imité (a)
complet — 1 207/1 408 nœuds décrits, 152/175 cartes — et OWL régénéré **sans IRI
changée** (PR #2295). Les tranches P3 (3.3.3, 6.2, 7.2.2, 7.2.3) sont mergées du
14 au 16/11 (#2270, #2279, #2285, #2290). La **couche générative « Layer C »**
(les ~1 259 feuilles sans signature skos ni attackType) n'a **jamais été entamée** :
le design de juillet 2026 ci-dessous est une pièce de décision, pas un plan en
attente d'exécution. La méthode de la réconciliation P1 (back-fill skos-only,
7 tranches, 0 token fabriqué, carte de nœuds ASPIC+ déterministe) reste **citée**
comme référence par [`docs/ontology/README.md`](../ontology/README.md) et les
notes de version v0.9.0 — en tant que pièce datée, ce qui est le rôle exact du
statut `historical` ici.

## La tranche #498 — 65 fichiers

Compte établi par `git ls-files docs/taxonomy | grep -c '^docs/taxonomy/498-'` → 65.

### Pilotes et phases du scale-up génératif (juin 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`498-aif-generative-pilot.md`](498-aif-generative-pilot.md) | 2026-06-16 | `historical` | Pilote génératif 18 sophismes (scheme + CQ + mécanisme) — la proposition gated qui a validé la méthode, source de tout le chantier |
| [`498-aif-scaleup-phase1.md`](498-aif-scaleup-phase1.md) | 2026-06-17 | `historical` | Phase 1 du scale-up (proposition gated, TRIPLE AIF) |
| [`498-aif-scaleup-phase2.md`](498-aif-scaleup-phase2.md) | 2026-06-19 | `historical` | Phase 2 du scale-up (proposition gated) |
| [`498-aif-scaleup-phase3.md`](498-aif-scaleup-phase3.md) | 2026-06-19 | `historical` | Phase 3 : Influence + Tricherie + Obstruction (proposition gated) |
| [`498-scaleup-phase1-annotations.csv`](498-scaleup-phase1-annotations.csv) | — | `historical` | Annotations machine de la phase 1 (compagnon du doc ci-dessus) |
| [`498-scaleup-phase2-annotations.csv`](498-scaleup-phase2-annotations.csv) | — | `historical` | Annotations machine de la phase 2 |
| [`498-scaleup-phase3-annotations.csv`](498-scaleup-phase3-annotations.csv) | — | `historical` | Annotations machine de la phase 3 |
| [`498-pilot-annotations.csv`](498-pilot-annotations.csv) | — | `historical` | Annotations machine du pilote génératif (4 champs par sophisme) |

### Cluster docs et annotations (juillet 2026)

Rapports cluster par cluster du chantier AIF (12 PR numérotées + 7 clusters d'observation). Chaque `.md` documente les familles traitées et leurs verdicts ; chaque `.csv` est la version machine lue par les scripts `tools/498-*` du même grain.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`498-aif-fallacious-comparison-cluster.md`](498-aif-fallacious-comparison-cluster.md) | 2026-07-05 | `historical` | Cluster PR-1 « Fallacious comparison » |
| [`498-aif-faulty-comparison-cluster.md`](498-aif-faulty-comparison-cluster.md) | 2026-07-05 | `historical` | Cluster PR-2 « Faulty comparison » |
| [`498-aif-association-fallacy-cluster.md`](498-aif-association-fallacy-cluster.md) | 2026-07-05 | `historical` | Cluster PR-3 « Association fallacy » |
| [`498-aif-vague-definition-cluster.md`](498-aif-vague-definition-cluster.md) | 2026-07-05 | `historical` | Cluster PR-4 « Vague definition » |
| [`498-aif-arbitrary-definition-cluster.md`](498-aif-arbitrary-definition-cluster.md) | 2026-07-06 | `historical` | Cluster PR-5 « Acception arbitraire » |
| [`498-aif-inconsistent-definition-cluster.md`](498-aif-inconsistent-definition-cluster.md) | 2026-07-05 | `historical` | Cluster PR-6 « Inconsistent definition » |
| [`498-aif-amphibologie-cluster.md`](498-aif-amphibologie-cluster.md) | 2026-07-05 | `historical` | Cluster PR-7 « Amphibologie » |
| [`498-aif-narrative-ambiguity-insinuation-cluster.md`](498-aif-narrative-ambiguity-insinuation-cluster.md) | 2026-07-05 | `historical` | Cluster PR-8 « Ambiguïté narrative / insinuation » |
| [`498-aif-narrative-ambiguity-deception-cluster.md`](498-aif-narrative-ambiguity-deception-cluster.md) | 2026-07-05 | `historical` | Cluster PR-9 « Ambiguïté narrative / tromperie » |
| [`498-aif-equivoque-polysemie-cluster.md`](498-aif-equivoque-polysemie-cluster.md) | 2026-07-06 | `historical` | Cluster PR-10 « Équivoque / polysémie » |
| [`498-aif-equivoque-residual-cluster.md`](498-aif-equivoque-residual-cluster.md) | 2026-07-06 | `historical` | Cluster PR-11 « Équivoque / mécanismes résiduels » |
| [`498-aif-equivoque-reification-cluster.md`](498-aif-equivoque-reification-cluster.md) | 2026-07-06 | `historical` | Cluster PR-12 « Équivoque / réification » |
| [`498-aif-relativisme-abusif-cluster.md`](498-aif-relativisme-abusif-cluster.md) | 2026-07-10 | `historical` | Cluster d'observation « Relativisme abusif » |
| [`498-relativisme-abusif-annotations.csv`](498-relativisme-abusif-annotations.csv) | — | `historical` | Annotations du cluster relativisme |
| [`498-aif-complication-exageree-cluster.md`](498-aif-complication-exageree-cluster.md) | 2026-07-21 | `historical` | Cluster d'observation « Complication exagérée » (jumelle de 977, traitée par #2285) |
| [`498-complication-exageree-annotations.csv`](498-complication-exageree-annotations.csv) | — | `historical` | Annotations du cluster complication |
| [`498-aif-attaque-personnelle-cluster.md`](498-aif-attaque-personnelle-cluster.md) | 2026-07-22 | `historical` | Cluster d'observation « Attaque personnelle » |
| [`498-aif-attaque-personnelle-annotations.csv`](498-aif-attaque-personnelle-annotations.csv) | — | `historical` | Annotations du cluster attaque personnelle |
| [`498-aif-effet-cigogne-cluster.md`](498-aif-effet-cigogne-cluster.md) | 2026-07-22 | `historical` | Cluster d'observation « Effet cigogne » |
| [`498-aif-effet-cigogne-annotations.csv`](498-aif-effet-cigogne-annotations.csv) | — | `historical` | Annotations du cluster effet cigogne |
| [`498-aif-empoisonner-le-puits-cluster.md`](498-aif-empoisonner-le-puits-cluster.md) | 2026-07-22 | `historical` | Cluster d'observation « Empoisonner le puits » (ratifie 1352 sans scheme ; repris par #2290) |
| [`498-aif-empoisonner-le-puits-annotations.csv`](498-aif-empoisonner-le-puits-annotations.csv) | — | `historical` | Annotations du cluster empoisonner le puits |
| [`498-aif-inconsistance-cluster.md`](498-aif-inconsistance-cluster.md) | 2026-07-22 | `historical` | Cluster d'observation « Inconsistance » |
| [`498-aif-inconsistance-annotations.csv`](498-aif-inconsistance-annotations.csv) | — | `historical` | Annotations du cluster inconsistance |
| [`498-aif-operation-inappropriee-cluster.md`](498-aif-operation-inappropriee-cluster.md) | 2026-07-22 | `historical` | Cluster d'observation « Opération inappropriée » (sépare un sous-arbre en deux, repris par #2290) |
| [`498-aif-operation-inappropriee-annotations.csv`](498-aif-operation-inappropriee-annotations.csv) | — | `historical` | Annotations du cluster opération inappropriée |
| [`498-aif-proces-inconsistance-cluster.md`](498-aif-proces-inconsistance-cluster.md) | 2026-07-22 | `historical` | Cluster d'observation « Procès en incohérence » |
| [`498-aif-proces-inconsistance-annotations.csv`](498-aif-proces-inconsistance-annotations.csv) | — | `historical` | Annotations du cluster procès en incohérence |
| [`498-aif-sophisme-accident-cluster.md`](498-aif-sophisme-accident-cluster.md) | 2026-07-22 | `historical` | Cluster d'observation « Sophisme de l'accident » |
| [`498-aif-sophisme-accident-annotations.csv`](498-aif-sophisme-accident-annotations.csv) | — | `historical` | Annotations du cluster accident |

### Réconciliation P1 — back-fill skos-only, 7 tranches (juillet 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`498-reconciliation-p1.md`](498-reconciliation-p1.md) | 2026-07-10 | `historical` | Proposition P1 : skos déjà présent → colonnes d'attaque dérivées |
| [`498-reconciliation-p1-annotations.csv`](498-reconciliation-p1-annotations.csv) | — | `historical` | Annotations machine de P1 (lues par `tools/498-p1-apply.py`) |
| [`498-reconciliation-p1b.md`](498-reconciliation-p1b.md) | 2026-07-11 | `historical` | Tranche 1b (PREC-TIE + premières familles) |
| [`498-reconciliation-p1b-annotations.csv`](498-reconciliation-p1b-annotations.csv) | — | `historical` | Annotations de la tranche 1b |
| [`498-reconciliation-p1c.md`](498-reconciliation-p1c.md) | 2026-07-11 | `historical` | Tranche 1c (suffix-only) |
| [`498-reconciliation-p1c-annotations.csv`](498-reconciliation-p1c-annotations.csv) | — | `historical` | Annotations de la tranche 1c |
| [`498-reconciliation-p1d.md`](498-reconciliation-p1d.md) | 2026-07-11 | `historical` | Tranche 1d (suffix-only, familles suivantes) |
| [`498-reconciliation-p1d-annotations.csv`](498-reconciliation-p1d-annotations.csv) | — | `historical` | Annotations de la tranche 1d |
| [`498-reconciliation-p1e.md`](498-reconciliation-p1e.md) | 2026-07-11 | `historical` | Tranche 1e (suffix-only) |
| [`498-reconciliation-p1e-annotations.csv`](498-reconciliation-p1e-annotations.csv) | — | `historical` | Annotations de la tranche 1e |
| [`498-reconciliation-p1f.md`](498-reconciliation-p1f.md) | 2026-07-11 | `historical` | Tranche 1f (suffix-only) |
| [`498-reconciliation-p1f-annotations.csv`](498-reconciliation-p1f-annotations.csv) | — | `historical` | Annotations de la tranche 1f |
| [`498-reconciliation-p1g.md`](498-reconciliation-p1g.md) | 2026-07-11 | `historical` | Tranche 1g (dernière de P1) |
| [`498-reconciliation-p1g-annotations.csv`](498-reconciliation-p1g-annotations.csv) | — | `historical` | Annotations de la tranche 1g |
| [`498-reconciliation-p1-closure.md`](498-reconciliation-p1-closure.md) | 2026-07-12 | `historical` | Clôture P1 : 93 → 145, 0 token fabriqué, audit d'ancres #770, carte de nœuds ASPIC+ déterministe (#707 §4) — **la méthodologie citée par `docs/ontology/README.md` et les notes v0.9.0** |

### Réconciliation P2 — « Abus de langage » (août 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`498-reconciliation-p2.md`](498-reconciliation-p2.md) | 2026-08-29 | `historical` | P2 : sérialisation SKOS des 46 rangées attack-only « Abus de langage » |
| [`498-reconciliation-p2-annotations.csv`](498-reconciliation-p2-annotations.csv) | — | `historical` | Annotations machine de P2 |
| [`498-reconciliation-p2-apply.py`](498-reconciliation-p2-apply.py) | — | `historical` | Script one-shot d'application P2 (le verrou de vocabulaire qu'il portait est cité par `FallacyAifVocabularyLockTests.cs` comme précédent one-shot) |
| [`498-reconciliation-p2-apply-test.py`](498-reconciliation-p2-apply-test.py) | — | `historical` | Contrôle du script P2 (fixtures) |

### P3, état de tranche et audits (août–septembre 2026, juillet)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`498-reconciliation-p3a-palier1.md`](498-reconciliation-p3a-palier1.md) | 2026-08-30 | `historical` | P3 palier 1 : les 6 têtes à ancre de famille |
| [`498-reconciliation-p3a-palier1-annotations.csv`](498-reconciliation-p3a-palier1-annotations.csv) | — | `historical` | Annotations du palier 1 |
| [`498-p3-abd-tranche-etat-2026-09-14.md`](498-p3-abd-tranche-etat-2026-09-14.md) | 2026-09-14 | `historical` | Établit : tranche « Abus de langage » **faite et appliquée** (PR #1234 : skos 70 → 116, attack-only 75 → 29) ; P3 gelé à sa date — le gel a sauté ensuite, tranches mergées 14-16/11 |
| [`498-audit-18-anchors.csv`](498-audit-18-anchors.csv) | — | `historical` | Audit des 18 ancres (verdicts + notes) — cible de `tools/498-audit-anchors.py` |
| [`498-verification-audit.md`](498-verification-audit.md) | 2026-07-05 | `historical` | Audit de vérification du chantier (code=truth, adverse) |
| [`498-coverage-status.md`](498-coverage-status.md) | 2026-07-10 | `historical` | Snapshot à deux couches (attaque 93 · skos 70 · union 145 · intersection 18) — l'état final (schéma (a), 1 207/1 408) vit sur #498 |
| [`498-layerC-pilot-design.md`](498-layerC-pilot-design.md) | 2026-07-12 | `historical` | Design gated de la passe générative Layer C (~1 259 feuilles) — **jamais exécutée**, GO/NO-GO tranché par la clôture de #498 sans elle |
| [`498-aif-closure.md`](498-aif-closure.md) | 2026-06-19 | `superseded` | Évaluation de clôture de juin — recommandait déjà de fermer ; le chantier a continué jusqu'en novembre, et l'état de clôture réel vit sur [#498](https://github.com/ArgumentumGames/Argumentum/issues/498) (clos le 17/11/2026) |

## Où en est #141 — chantier clos, module de hiérarchie toujours vivant

Indexé sur master `6b7afbb9`. #141 (« Iterate on non-card taxonomy nodes ») est
**clos** (COMPLETED). Deux choses y cohabitent et ne doivent pas être confondues :

- **Le chantier AIF de renvois croisés (juin–juillet 2026)** — recensement des
  nœuds non-carte, pilote génératif dry-run (Stage-1 gpt-5.5), tri des WARN
  `bad_map:*`, adjudication d'expert, adaptation CrossLink/DatasetUpdater. Tout
  ceci est un **instantané daté d'un chantier fermé** : rapports et sidecars CSV
  au statut `historical`. Leur régénération serait un nouvel instrument, pas une
  reproduction — ils gardent la date et le commit auxquels ils ont été mesurés.
- **Le module de hiérarchie `141-hierarchy.py`** — **code vivant** (`current`),
  repris par le grain 1b de #498 (06/11). Il est chargé (par
  `importlib.import_module("141-hierarchy")`, le nom à tiret n'étant pas
  importable par un `import` simple) par ses jumeaux `141-aif-explore.py`,
  `141-aif-fullscale.py`, `141-aif-stage1.py` et par son propre
  [`141-hierarchy-self-test.py`](141-hierarchy-self-test.py), qui tourne et
  passe (**25/25**) ; le self-test n'est **pas câblé en CI** — le relancer à la
  main. ⚠️ **Ne pas confondre** : [`tools/aif-attack-graph-export.py`](../../tools/aif-attack-graph-export.py)
  n'importe **pas** ce module — il **réimplémente** la même logique `path` en
  ligne (`to_comma`, l. 179) et ne fait que **citer** le rapport en commentaire.
  Le statut `current` du module tient donc à ce qu'il est **exécutable et
  vérifié** (self-test vert), non à un usage par un outil de `tools/`.
  Sa règle unique : la hiérarchie se lit dans la
  colonne **`path`** (pointée, un segment par niveau, 1 408 uniques, 0 orphelin) ;
  la forme coma reste la clé de **rendu** (`dot2comma`), jamais l'inverse — la
  reconstruction chiffre par chiffre depuis `decimal_path` fabriquait un parent
  inexistant (`5,123224`, rang 24).

## La tranche #141 — 21 fichiers

Compte établi par `git ls-files docs/taxonomy | grep -c '^docs/taxonomy/141-'` → 21.

### Code vivant — hiérarchie lue dans `path`

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`141-hierarchy.py`](141-hierarchy.py) | 2026-11-06 | `current` | **Module partagé** des primitives de hiérarchie (`path_parent`, `dot2comma`, `comma_parent_DEFECTUEUX` pour contrôle inverse) — chargé par `importlib` par ses jumeaux `141-aif-*.py` et son self-test ; **exécutable et vérifié** (self-test 25/25). NB : `tools/aif-attack-graph-export.py` réimplémente la logique inline, ne l'importe pas |
| [`141-hierarchy-self-test.py`](141-hierarchy-self-test.py) | 2026-11-06 | `current` | Contrôle du module ci-dessus — **25/25** (mesuré 23/11), non câblé en CI ; se lance par `python -I docs/taxonomy/141-hierarchy-self-test.py` |
| [`141-hierarchy-path-2026-11-06.md`](141-hierarchy-path-2026-11-06.md) | 2026-11-06 | `historical` | Rapport du grain 1b : la mesure qui a imposé la lecture par `path` (écart rangée 824, `depth` faux sur 2 rangées) — pièce datée, le module est la référence vivante |

### Recensement et exploration (juin 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`141-noncard-enrichment-census.md`](141-noncard-enrichment-census.md) | 2026-06-29 | `historical` | Recensement des nœuds non-carte + proposition d'enrichissement — le point de départ du chantier |
| [`141-noncard-census.py`](141-noncard-census.py) | 2026-06 | `historical` | Script compagnon du recensement (one-shot) |
| [`141-aif-explore.py`](141-aif-explore.py) | 2026-07 | `historical` | Exploration structurelle read-only des candidats AIF (résumé sur stdout, 0 écriture `Cards/`) |

### Stage-1 — pilote génératif dry-run et montée à l'échelle (juillet 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`141-aif-stage1-report.md`](141-aif-stage1-report.md) | 2026-07-01 | `historical` | Pilote Stage-1 (gpt-5.5, dry-run) — candidats de renvois croisés sur nœuds non-carte |
| [`141-aif-stage1.py`](141-aif-stage1.py) | 2026-07 | `historical` | Script du pilote dry-run — n'écrit que le sidecar `docs/taxonomy/`, 0 écriture `Cards/` |
| [`141-aif-fullscale-report.md`](141-aif-fullscale-report.md) | 2026-07-01 | `historical` | Rapport full-scale : couverture et WARN sur l'ensemble des nœuds non-carte |
| [`141-aif-fullscale.py`](141-aif-fullscale.py) | 2026-07 | `historical` | Passage du pilote (28 nœuds) à tous les non-carte (1 232) — dry-run |
| [`141-aif-candidates-sample.csv`](141-aif-candidates-sample.csv) | — | `historical` | Sidecar : échantillon de 148 candidats Stage-1 |
| [`141-aif-candidates-fullscale.csv`](141-aif-candidates-fullscale.csv) | — | `historical` | Sidecar : 6 160 candidats Stage-1 à l'échelle |

### Stage-2/3 — diff, tri des WARN, adjudication (juillet 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`141-aif-stage2-diff.py`](141-aif-stage2-diff.py) | 2026-07 | `historical` | Compare le sidecar Stage-1 full-scale aux référents (contrôle de diff) |
| [`141-aif-stage2-diff.csv`](141-aif-stage2-diff.csv) | — | `historical` | Sortie du diff Stage-2 (16 lignes) |
| [`141-aif-warn-triage.md`](141-aif-warn-triage.md) | 2026-07-01 | `historical` | Tri des WARN `bad_map:*` (dry-run, no auto-apply) |
| [`141-aif-warn-triage.py`](141-aif-warn-triage.py) | 2026-07 | `historical` | Helper de tri des 87 nœuds non-carte dont la proposition Stage-1 utilisait un schéma AIF |
| [`141-aif-warn-triage.csv`](141-aif-warn-triage.csv) | — | `historical` | Sidecar du tri (87 lignes) |
| [`141-aif-stage3-adjudication.md`](141-aif-stage3-adjudication.md) | 2026-07-01 | `historical` | Paquet d'adjudication d'expert Stage-3 (dry-run, no auto-apply) |

### CrossLink, adaptation et clôture (juillet 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`141-crosslink-datasetupdater-adaptation.md`](141-crosslink-datasetupdater-adaptation.md) | 2026-07-04 | `historical` | Proposition additive gated d'adaptation CrossLink/DatasetUpdater |
| [`141-crosslink-sample-run.md`](141-crosslink-sample-run.md) | 2026-07-04 | `historical` | Exécution d'échantillon CrossLink (sortie réelle, curatée depuis #626) |
| [`141-closure-recommendation.md`](141-closure-recommendation.md) | 2026-07-01 | `historical` | Recommandation de clôture du chantier #141 |

## Où en est #499 — parité relationnel/AIF des Virtues, chantier clos

Indexé sur master `93a218e5`. #499 (« amener la taxonomie Virtues à parité
relationnel + AIF ») est **clos** (COMPLETED). La tranche entière est un
**instantané daté d'un chantier fermé** : les 37 fichiers sont des rapports de
batch, des sidecars d'annotation et des specs gated, tous de **juin–juillet
2026**. **Rien d'exécutable dans la tranche** (25 `.md` + 12 `.csv`, aucun `.py`) ;
**aucun outil ne lit ces sidecars en entrée** — l'apply (`tools/499-virtues-*-apply.py`,
`tools/989-*`) lit le CSV `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv`
directement, et [`tools/validate_taxonomy_annotations.md`](../../tools/validate_taxonomy_annotations.md)
les cite comme **exemples mesurés**, pas comme entrées. Les deux références
externes (`docs/RELEASE-VALIDATION-v0.9.0.md` → `499-virtues-prod-write-spec.md` ;
`docs/investigations/2026-07-03-654-*.md` → `499-virtues-scaleup-phase2-raisonnement-b.md`
§86) pointent un **daté**, elles ne le rendent pas gouvernant.

## La tranche #499 — 37 fichiers

Compte établi par `git ls-files docs/taxonomy | grep -c '^docs/taxonomy/499-'` → 37.
Découpage mesuré : `…499-*.md` → 25, `…499-*.csv` → 12.

### Pilote, plan, spec et clôture (juin 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`499-virtues-parity-pilot.md`](499-virtues-parity-pilot.md) | 2026-06-16 | `historical` | Pilote de parité relationnel/AIF des Virtues (proposition gated) — la graine du chantier |
| [`499-virtues-scaleup-phase1.md`](499-virtues-scaleup-phase1.md) | 2026-06-17 | `historical` | Scale-up phase 1 : les 18 sous-familles de profondeur 2 (proposition gated) |
| [`499-virtues-parity-closure.md`](499-virtues-parity-closure.md) | 2026-06-23 | `historical` | Évaluation de clôture de la parité (couverture + validation) |
| [`499-virtues-prod-write-spec.md`](499-virtues-prod-write-spec.md) | 2026-06-23 | `historical` | Spec d'écriture prod (brouillon, non-prod, gated sur le contenu owner) — **ground-truth 223 rangées × 66 colonnes** cité par `RELEASE-VALIDATION-v0.9.0` |
| [`499-virtues-backfill-mechanical-plan.md`](499-virtues-backfill-mechanical-plan.md) | 2026-07-07 | `historical` | Plan mécanique de back-fill 222 rangées (Option A, HOLD prod) |

### Scale-up phase 2 — un rapport par batch (juin 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`499-virtues-scaleup-phase2.md`](499-virtues-scaleup-phase2.md) | 2026-06-18 | `historical` | Batch 1 : Langage exact, feuilles de profondeur 3-4 |
| [`499-virtues-scaleup-phase2-rigmath.md`](499-virtues-scaleup-phase2-rigmath.md) | 2026-06-18 | `historical` | Batch 2 : Rigueur mathématique, profondeur 3… |
| [`499-virtues-scaleup-phase2-honnetete.md`](499-virtues-scaleup-phase2-honnetete.md) | 2026-06-18 | `historical` | Batch 3 : Honnêteté intellectuelle, profondeur 3… |
| [`499-virtues-scaleup-phase2-presentation.md`](499-virtues-scaleup-phase2-presentation.md) | 2026-06-18 | `historical` | Batch 4 : Présentation intègre, profondeur 3-4 |
| [`499-virtues-scaleup-phase2-argument.md`](499-virtues-scaleup-phase2-argument.md) | 2026-06-18 | `historical` | Batch 5 : Argument pertinent, profondeur 3…6 |
| [`499-virtues-scaleup-phase2-echange-a.md`](499-virtues-scaleup-phase2-echange-a.md) | 2026-06-18 | `historical` | Batch 6a : Échange enrichissant, profondeur 3… |
| [`499-virtues-scaleup-phase2-echange-b.md`](499-virtues-scaleup-phase2-echange-b.md) | 2026-06-19 | `historical` | Batch 6b : Échange enrichissant, profondeur 3… |
| [`499-virtues-scaleup-phase2-raisonnement-a.md`](499-virtues-scaleup-phase2-raisonnement-a.md) | 2026-06-19 | `historical` | Batch 7a : Raisonnement valide, profondeur 3…6 |
| [`499-virtues-scaleup-phase2-raisonnement-b.md`](499-virtues-scaleup-phase2-raisonnement-b.md) | 2026-06-19 | `historical` | Batch 7b : Raisonnement valide, profondeur 6…7 — **§86 : définition des mnémoniques syllogistiques** (Barbara, Celarent…), citée par `docs/investigations/2026-07-03-654-*.md` |
| [`499-virtues-scaleup-phase2-raisonnement-c.md`](499-virtues-scaleup-phase2-raisonnement-c.md) | 2026-06-19 | `historical` | Batch 7c : Raisonnement valide, profondeur 4…5 |

### Clusters AIF des Virtues (juillet 2026)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`499-aif-raisonnement-causalite-cluster.md`](499-aif-raisonnement-causalite-cluster.md) | 2026-07-07 | `historical` | Cluster PR-1 : Raisonnement valide / Causalités bien établies |
| [`499-aif-honnetete-fidelite-aux-faits-cluster.md`](499-aif-honnetete-fidelite-aux-faits-cluster.md) | 2026-07-07 | `historical` | Cluster PR-2 : Honnêteté intellectuelle / Fidélité aux faits |
| [`499-aif-echange-respect-de-la-personne-cluster.md`](499-aif-echange-respect-de-la-personne-cluster.md) | 2026-07-07 | `historical` | Cluster PR-3 : Échange enrichissant / Respect de la personne |
| [`499-aif-langage-definitions-claires-cluster.md`](499-aif-langage-definitions-claires-cluster.md) | 2026-07-07 | `historical` | Cluster PR-4 : Langage exact / Définitions claires |
| [`499-aif-rigmath-generalisations-justifiees-cluster.md`](499-aif-rigmath-generalisations-justifiees-cluster.md) | 2026-07-07 | `historical` | Cluster PR-5 : Rigueur mathématique / Généralisations justifiées |
| [`499-aif-presentation-equilibre-emotionnel-cluster.md`](499-aif-presentation-equilibre-emotionnel-cluster.md) | 2026-07-07 | `historical` | Cluster PR-6 : Présentation intègre / Équilibre émotionnel |
| [`499-aif-argument-fonde-cluster.md`](499-aif-argument-fonde-cluster.md) | 2026-07-07 | `historical` | Cluster PR-7 : Argument pertinent / Argument fondé |
| [`499-aif-premisses-fiables-cluster.md`](499-aif-premisses-fiables-cluster.md) | 2026-07-07 | `historical` | Cluster PR-8 : Argument pertinent / Prémisses fiables |
| [`499-aif-presentation-humour-cluster.md`](499-aif-presentation-humour-cluster.md) | 2026-07-07 | `historical` | Cluster PR-9 : Présentation intègre / Rhétorique et humour |
| [`499-aif-interpretation-juste-cluster.md`](499-aif-interpretation-juste-cluster.md) | 2026-07-08 | `historical` | Cluster PR-10 : Interprétation juste (famille 1.3) |

### Sidecars d'annotation machine (12 CSV)

| Fichier | Lignes | Statut | Ce que c'est |
|---|---:|---|---|
| [`499-pilot-annotations.csv`](499-pilot-annotations.csv) | 10 | `historical` | Annotations du pilote (10 rangées) |
| [`499-scaleup-phase1-annotations.csv`](499-scaleup-phase1-annotations.csv) | 18 | `historical` | Annotations de la phase 1 (18 rangées, #510) |
| [`499-scaleup-phase2-annotations.csv`](499-scaleup-phase2-annotations.csv) | 14 | `historical` | Annotations du batch 1 |
| [`499-scaleup-phase2-rigmath-annotations.csv`](499-scaleup-phase2-rigmath-annotations.csv) | 16 | `historical` | Annotations du batch 2 |
| [`499-scaleup-phase2-honnetete-annotations.csv`](499-scaleup-phase2-honnetete-annotations.csv) | 23 | `historical` | Annotations du batch 3 |
| [`499-scaleup-phase2-presentation-annotations.csv`](499-scaleup-phase2-presentation-annotations.csv) | 21 | `historical` | Annotations du batch 4 |
| [`499-scaleup-phase2-argument-annotations.csv`](499-scaleup-phase2-argument-annotations.csv) | 29 | `historical` | Annotations du batch 5 |
| [`499-scaleup-phase2-echange-a-annotations.csv`](499-scaleup-phase2-echange-a-annotations.csv) | 18 | `historical` | Annotations du batch 6a |
| [`499-scaleup-phase2-echange-b-annotations.csv`](499-scaleup-phase2-echange-b-annotations.csv) | 22 | `historical` | Annotations du batch 6b |
| [`499-scaleup-phase2-raisonnement-a-annotations.csv`](499-scaleup-phase2-raisonnement-a-annotations.csv) | 22 | `historical` | Annotations du batch 7a |
| [`499-scaleup-phase2-raisonnement-b-annotations.csv`](499-scaleup-phase2-raisonnement-b-annotations.csv) | 23 | `historical` | Annotations du batch 7b |
| [`499-scaleup-phase2-raisonnement-c-annotations.csv`](499-scaleup-phase2-raisonnement-c-annotations.csv) | 6 | `historical` | Annotations du batch 7c |

## La tranche #847 — 15 fichiers

Compte établi par `git ls-files docs/taxonomy | grep -c '^docs/taxonomy/847-'` → 15.

#847 (« AIF two-layer structural homogeneity audit ») est **clos** (COMPLETED le
7 septembre 2026). La tranche est la **chaîne complète d'un audit contradictoire** :
une mesure des couches (a)+(b), **deux** instruments de couche (c) — chacun conçu
pour *disculper* la structure plutôt que pour la condamner —, une synthèse-verdict
d'ai-01, une liste de réparation, puis **une re-passe de release** qui refait la
mesure sur Fallacies et la tente pour la première fois sur Virtues. **6 `.md`,
8 `.csv`, 1 `.py`.** Toutes les pièces portent « MEASURE, not verdict » en tête
**sauf** la synthèse, qui est le verdict et le dit.

Aucune ligne n'est `current`, et la raison est **mesurée**, pas de principe : la
tranche est close, et le seul fichier exécutable ne sert qu'à réécrire ses propres
sidecars. `git grep -n "847-virtues-two-layer" -- ':!docs/taxonomy'` rend **0
hit**, et il n'existe aucun `tools/847-*` : rien dans `tools/` ni en CI ne
l'appelle. Il reste rejouable — il lit les deux CSV de prod et écrit les deux
sidecars datés du 28/08 —, ce qui ne fait pas de lui un organe : c'est le
**compagnon d'une passe datée**. Il n'a **pas** été rejoué pour écrire cet index
(c'est un générateur : le relancer réécrirait des fichiers commités, geste hors
du périmètre d'un index).

### Mesure des couches (a) et (b) — juillet 2026

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`847-acompte-homogeneity.md`](847-acompte-homogeneity.md) | 2026-07-22 | `historical` | Acompte des couches (a)+(b) sur les **145 feuilles entièrement modélisées** — `87 undercut / 53 undermine / 5 rebut` ; en-tête « MEASURE ONLY, not a verdict », 0 écriture CSV prod |
| [`847-acompte.csv`](847-acompte.csv) | 2026-07-22 | `historical` | Sidecar de l'acompte — **41** rangées (nœuds mesurés, 145 feuilles en prod) |
| [`847-acompte-projected.csv`](847-acompte-projected.csv) | 2026-07-22 | `historical` | Variante **illustrative** : les 145 feuilles de prod **plus 8 propositions** de feuilles du cluster Layer-C **qui ne sont pas dans le CSV de prod** — **50** rangées ; à ne pas lire comme un état |

### Couche (c) — les deux moitiés de l'instrument de disculpe — juillet 2026

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`847-layerc-reference-reachability.md`](847-layerc-reference-reachability.md) | 2026-07-23 | `historical` | Couche (c) §2.2 — accessibilité des références : la moitié qui devait séparer un **défaut de groupement** (axe A, à arbitrer) d'un **artefact de tradition** (axe C, la faute de personne) |
| [`847-layerc-reference-reachability.csv`](847-layerc-reference-reachability.csv) | 2026-07-23 | `historical` | Sidecar de la couche (c) §2.2 — **90** rangées |
| [`847-layerc-reference-reachability-refs.csv`](847-layerc-reference-reachability-refs.csv) | 2026-07-23 | `historical` | Le détail **par référence** — **2 580** rangées, compartimentées en `{wikipedia-stable, archive-repointed, dictionary-known, alive, dead, unknown, unparseable}` (liste blanche déterministe + sonde HEAD en lecture seule pour la longue traîne) |
| [`847-layerc-label-distortion.md`](847-layerc-label-distortion.md) | 2026-07-23 | `historical` | Couche (c) §2.1 — la **contrainte d'étiquetage** des 39 nœuds internes ; deux proxys sémantiques testés et **non discriminants** (`dispersion_fr` saturée 0,94-1,00, `n_en_groupings = 1` partout) ⇒ `stretched`/`narrowed` restent non mesurés |
| [`847-layerc-label-distortion.csv`](847-layerc-label-distortion.csv) | 2026-07-23 | `historical` | Sidecar de la couche (c) §2.1 — **41** rangées, `label_fit ∈ {borrowed, unflagged}` (`unflagged` = aucun drapeau mécanique, **pas** une validation de portée) |

### Verdict et backlog de réparation — juillet 2026

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`847-synthesis-verdict.md`](847-synthesis-verdict.md) | 2026-07-25 | `historical` | La **synthèse-verdict d'ai-01** : « l'arbre survit à l'audit, aucune restructuration proposée ». Sur les **39** nœuds de groupement : 4 cohérents · 1 **pont** (*Ad hominem*, à annoter, à ne pas aplatir) · **28** résistances de matière · **6** candidats axe A dont **2 seulement** passent une porte de confiance. Constat dominant : **65,5 %** des 145 feuilles n'ont aucun jeton de schéma AIF natif |
| [`847-reference-repair-worklist.md`](847-reference-repair-worklist.md) | 2026-07-26 | `historical` | La moitié **actionnable** du §5 — re-sonde en **GET**, qui réfute la réserve de la synthèse : la sonde HEAD sur-comptait (rationalwiki.org rend 503 en HEAD, 200 en GET) |
| [`847-reference-repair-worklist.csv`](847-reference-repair-worklist.csv) | 2026-07-26 | `historical` | Le backlog machine — **134** rangées, la borne haute des références mortes (5,2 %) |

### Re-passe de release — 28 août 2026 (Fallacies + première passe Virtues)

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`847-virtues-two-layer.md`](847-virtues-two-layer.md) | 2026-08-28 | `historical` | Re-passe déclenchée par la release du 25/08 : contrôle de dérive Fallacies — **0 dérive**, 145 feuilles et `87/53/5` **identiques** aux chiffres de juillet, tables et nominations du verdict valides telles quelles — plus la **première** passe sur Virtues (222 feuilles `206/13/3`, entropie normalisée 0,267, homogénéité 0,928 ; **la couche (b) ne se transpose pas** aux Virtues, les tags y sont dégénérés dans les deux lectures) |
| [`847-virtues-two-layer.py`](847-virtues-two-layer.py) | 2026-08-28 | `historical` | Le script compagnon de la re-passe — lit les deux CSV de prod, réimprime les mêmes normalisations que juillet et réécrit ses deux sidecars (une ligne de commentaire en tête, puis l'en-tête) |
| [`847-fallacies-rerun.csv`](847-fallacies-rerun.csv) | 2026-08-28 | `historical` | Sortie machine du script — Fallacies, **91** rangées |
| [`847-virtues-pass.csv`](847-virtues-pass.csv) | 2026-08-28 | `historical` | Sortie machine du script — Virtues, **91** rangées |

La méthode que ces six pièces appliquent — 3 axes A/B/C, table de décision §4,
règle de séparation mesure / verdict — vit dans `aif-structural-audit-method.md`,
indexé plus bas avec les fichiers non numérotés ; le chantier porteur est #498.

### Non établi

- **Les 134 références mortes ont-elles été réparées ?** L'index ne le dit pas et
  ne l'établit pas. Aucune pièce du dossier ne porte de lot de réparation
  postérieur au 26/07, mais une réparation a pu se faire sous un autre nom :
  l'instrument employé (`git grep` sur « 134 dead », « dead references ») ne
  mesure que l'absence de ce **motif**, pas l'absence du travail.
- Le contenu des sidecars au-delà de leur compte de rangées : la tranche est
  indexée, pas ré-auditée. Un chantier clos ne se re-mesure pas pour l'indexer.
- Le marqueur `<!-- index-of-record -->` n'était pas encore posé à cette tranche
  (il l'est avec la dernière) : la complétude ci-dessus est celle de sa PR.

## Les tranches d'un fichier (#202, #299, #986) et les cinq documents non numérotés — 9 fichiers

Compte établi par
`git ls-files docs/taxonomy | grep -E '^docs/taxonomy/(202|299|986)-|^docs/taxonomy/(aif-structural-audit-method|family-gap-inventory|i18n-hierarchy-apply-spec|subsubfamily-gap-inventory|taxonomy-coherence-scan)\.md$' | wc -l`
→ 9.

Ce lot rassemble deux familles que rien ne rapprochait jusqu'ici : **quatre tranches
d'un seul fichier** (#202, #299, #986), et **cinq documents non numérotés** qui
n'appartiennent à aucun chantier — le dossier de méthode de l'audit #847, deux
inventaires de qualité de données et leur spec d'application consolidée, et une
passe de cohérence terminologique de la sign-off de release.

### Le gap des 48 rangées est fermé — et c'est mesurable

Les trois documents `family-gap-inventory` / `subsubfamily-gap-inventory` /
`i18n-hierarchy-apply-spec` décrivent **le même défaut** : 48 rangées du CSV
Fallacies dont une colonne de groupement anglaise était vide (propagation i18n
manquante). Un lecteur de l'index doit pouvoir savoir s'il est encore ouvert.
Mesure du 23/11 sur le blob `origin/master` (`Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv`,
**1 408** rangées ; profondeur = nombre de segments de `path`) :

| Colonne EN | Rangées vides | Profondeur des rangées vides |
|---|---:|---|
| `Family` | **0** | — |
| `Subfamily` | **8** | **8** à profondeur 1 |
| `Subsubfamily` | **29** | **8** à profondeur 1 + **21** à profondeur 2 |

Le CSV porte par ailleurs exactement **8** nœuds de profondeur 1 et **21** de
profondeur 2. Un nœud de profondeur 1 n'a pas de `Subfamily` ; un nœud de
profondeur ≤ 2 n'a pas de `Subsubfamily` : les populations **coïncident
exactement** avec les cellules vides. Il ne reste donc **aucune cellule vide qui
soit un défaut** — le gap des 48 rangées a été **appliqué**, et les trois
documents sont des pièces datées, pas un travail en attente.

> Ce que cette mesure n'établit pas : elle ne dit pas *quand* ni par quelle PR les
> 144 cellules ont été remplies. Elle établit l'état, pas l'historique.

### Les quatre tranches d'un fichier

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`202-bulk-en-scoping.md`](202-bulk-en-scoping.md) | 2026-07-01 | `historical` | Recensement **read-only** du « bulk EN » de #202 (master `18b4d023`) — conclusion : c'est un **dispatch périmé**. Les items de la phase 2 sont faits ou ne sont pas des trous de traduction (`Simple_name_en` 61/1408 remplis contre 40 sources FR : la source est vide, pas la traduction ; Scenarii 167/167 ; Virtues 8 langues ; Rules PT corrigé). #202 est **CLOSED/COMPLETED** |
| [`299-llm-quality-delta-investigation.md`](299-llm-quality-delta-investigation.md) | 2026-07-23 | `historical` | Investigation **read-only** du **delta** entre le banc #299 (clos le 17/05) et l'état de juillet (pivot gpt-5.5, chemin `/v1/responses` de #852 câblé mais dormant) — **0 run live** (`DatasetUpdater.Enabled=false` sur les 48 configs, gel T&A). Entrée de la décision d'activation post-T&A. #299 est **CLOSED/COMPLETED** |
| [`986-c1-note-cadrage-pre-draft-3-postures.md`](986-c1-note-cadrage-pre-draft-3-postures.md) | 2026-09-21 | `superseded` | **Pré-draft** du principe générateur du deck Vertus : la mesure (les titres des 131 cartes, le miroir qui atteint 33 % du deck Sophismes sans orphelin) puis **trois postures** — dispositions (A), standards (B), deux couches déclarées (C) — et un test d'inclusion applicable aux trois. Aucune posture n'y est retenue : remplacé le 2026-12-03 par la [note de cadrage](986-cadrage-paquet-vertus-2026-12-02.md), qui retient le principe des dispositions pour le paquet. Se lit comme la mesure d'origine et l'inventaire des postures |
| [`986-cadrage-paquet-vertus-2026-12-02.md`](986-cadrage-paquet-vertus-2026-12-02.md) | 2026-12-03 | `current` | **Note de cadrage #986** : le paquet Vertus décrit la personne qui argumente — principe, critère d'entrée (trois conditions), bilan par famille, table des 131 cartes (`card == "1"` sur 223 nœuds, recomptés sur `master` `5f3c61d6`) avec classe, sort et motif, sort des 5 négations, devenir des 37 Repères, option « Raisonnement jalonné » (93 cartes / 36 Repères), séquencement (aucune cellule du CSV avant le tag `v2.0.0`). Établie d'après la proposition c.7340933357, dont la validation par l'owner est **rapportée** par le coordinateur (c.7341510607). Recomptable par `python -I tools/986-virtues-cadrage-recount.py` |

### Le dossier de méthode de l'audit AIF

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`aif-structural-audit-method.md`](aif-structural-audit-method.md) | 2026-07-22 | `historical` | Le **document de méthode et de gouvernance** de l'audit #847 : conversation de conception jsboige × ai-01, les **trois axes d'arbitraire** (A groupement, B matière, C tradition), la table de décision §4 et le **principe de gouvernance §5** (mesure ≠ verdict, tout changement structurel gaté par la ratification). Committé « exprès pour que le raisonnement survive à la condensation ». Il est cité par les six pièces de la [tranche #847](#la-tranche-847--15-fichiers) ; `git grep` hors `docs/taxonomy` → **0** référence, et #847 est clos |

### Les inventaires de qualité de données et leur spec

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`family-gap-inventory.md`](family-gap-inventory.md) | 2026-07-06 | `historical` | Inventaire du gap #712 : **48 rangées** à colonne `Family` (EN) vide, méthode code=truth, **0 écriture** au CSV de prod (gel `Cards/`) — proposition prête pour une application post-tag |
| [`subsubfamily-gap-inventory.md`](subsubfamily-gap-inventory.md) | 2026-07-06 | `historical` | Le **même défaut, une troisième colonne** (#716) : `Subsubfamily` vide sur « les exactement mêmes 48 rangées » — trouvé en appliquant la méthode #712 à tout le CSV |
| [`i18n-hierarchy-apply-spec.md`](i18n-hierarchy-apply-spec.md) | 2026-07-06 | `historical` | La **spec d'application unifiée** qui consolide les deux inventaires en un seul geste gaté, byte-targeted, sur les 48 rangées × 3 colonnes EN — c'est elle qui porte le mode opératoire, les deux inventaires portant le constat |

### La passe de cohérence terminologique

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`taxonomy-coherence-scan.md`](taxonomy-coherence-scan.md) | 2026-07-04 | `historical` | Passe de cohérence terminologique **cross-langue** (master `d5913862`, dispatch `lofjtd`, secondaire) : **read-only, 0 constat**, sign-off de release — 0 écriture CSV, 0 appel gpt-5.5. Citée par `docs/RELEASE-VERIFICATION-INDEX-v0.9.0.md` et le dossier de release |

### Non établi

- **Quand** les cellules du gap des 48 rangées ont été remplies, et par quelle PR :
  la mesure ci-dessus établit l'état, pas l'historique.
- L'application du cadrage #986 : un principe et un sort par carte sont retenus dans
  la tranche ci-dessus, mais **aucune cellule du CSV n'a changé** — la colonne ne
  bouge qu'après le tag `v2.0.0`, et les retouches des cartes relues sont soumises à
  l'owner une par une.

## La dernière tranche — #192 (8), #497 (9) et #600 (5) : 22 fichiers

Compte établi par `git ls-files docs/taxonomy | grep -cE '^docs/taxonomy/(192|497|600)-'` → 22.

Trois chantiers, **tous clos** : #192 et #600 forment la **piste `link_*`** (mesurer
la couverture → résoudre les URL candidates → harnais d'application), #497 est la
**couche relationnelle transverse** entre grappes. Aucune de leurs pièces n'est
`current` : les trois issues sont CLOSED/MERGED, et aucun de leurs scripts n'est
appelé par la CI ni importé par un outil (`git grep -F` de chaque **nom de fichier**
hors `docs/taxonomy`, quatre lignes distinctes en quatre fichiers : seul
`192-link-coverage-langlinks-probe.py` est **cité par un outil** — la docstring de
`tools/link-langlinks-resolve.py` et sa notice `tools/link-langlinks-resolve.md` ;
cet outil étend sa mesure en résolution — vérifié sur la **forme** : il n'importe que
la std-lib ; trois autres pièces n'y sont citées que par des documents —
`192-native-ratification-checklist.md` et `192-terminology-glossary-register.md`
dans `docs/release-dossier/458-grain9-sweep-references-2026-09-15.md`,
`497-pilot-crosslinks.csv` dans `tools/validate_taxonomy_annotations.md` ; les tiges
sans extension ne reparaissent dehors que dans des documents et dans des noms de
branche du relevé `docs/quality/415-refs-pre-phase2-2026-09-21.txt`).

### #192 — couverture de traduction et terminologie (juin 2026)

Issue **CLOSED/COMPLETED** (28/06).

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`192-coverage-report.py`](192-coverage-report.py) | 2026-06-28 | `historical` | Rapport de couverture **READ-ONLY** : par dataset, par champ traduisible, par langue — remplis/total et vides ; couvre aussi `link_*`. Aucune écriture CSV |
| [`192-link-coverage-research.md`](192-link-coverage-research.md) | 2026-06-25 | `historical` | La piste de recherche du gap `link_*` (master `bef3bc6c`, gel de release) — recherche seule, 0 écriture sous `Cards/` |
| [`192-link-coverage-langlinks-probe.py`](192-link-coverage-langlinks-probe.py) | 2026-06-27 | `historical` | La **sonde** : taux de remplissage réel du gap `link_*` via l'API `langlinks` de MediaWiki — elle convertit le plafond **théorique** de #600 en mesure. C'est la pièce que `tools/link-langlinks-resolve.py` cite comme la mesure qu'il étend |
| [`192-native-ratification-checklist.md`](192-native-ratification-checklist.md) | 2026-06-28 | `historical` | Checklist **turnkey** du résidu natif de #607 — ratifiable en ~10 min par un locuteur natif, **post-release** ; 0 écriture sous `Cards/` |
| [`192-terminology-audit.py`](192-terminology-audit.py) | 2026-06-28 | `historical` | Le **détecteur** : pour chaque (dataset, champ de groupement, langue), la source FR → le compteur des traductions vues ; toute étiquette à plus d'une traduction est imprimée |
| [`192-terminology-apply.py`](192-terminology-apply.py) | 2026-06-28 | `historical` | L'**applicateur** correspondant — **dry-run par défaut**, `--apply` gaté |
| [`192-terminology-apply-dryrun.txt`](192-terminology-apply-dryrun.txt) | 2026-06-28 | `historical` | La **sortie** du dry-run (71 lignes) : 6 groupes multi-variantes sur Virtues, **0 cellule à changer**, 6 en attente de jugement |
| [`192-terminology-glossary-register.md`](192-terminology-glossary-register.md) | 2026-06-25 | `historical` | **Proposition** de glossaire et de registre, en attente de ratification (jsboige / natif) — c'est la pièce qui pré-instruisait la porte de #192 |

### #497 — la couche relationnelle transverse (juin–juillet 2026)

Issue **CLOSED/COMPLETED** (05/09), fermée sur ce constat : couche peuplée à
**844/1 408** (59,9 %), **rendue nulle part** (0 flèche sur 41 SVG, OWL non publié)
— état lu dans l'issue, pas re-mesuré ici.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`497-crosslinks-pilot.md`](497-crosslinks-pilot.md) | 2026-06-17 | `historical` | Le **pilote** de liens transverses avec TYPE documenté et réciprocité — proposition GATED ; auteur de la pièce : lane po-2023 |
| [`497-pilot-crosslinks.csv`](497-pilot-crosslinks.csv) | 2026-06-17 | `historical` | Le sidecar du pilote — **24** rangées (`crossLink_Mirrors`, `IsRelatedTo`… avec justification rédigée) |
| [`497-grappe-inventory.csv`](497-grappe-inventory.csv) | 2026-06-18 | `historical` | Inventaire par grappe — **21** rangées : taille du sous-arbre, profondeur min/max, liens transverses déjà présents |
| [`497-grappe-substrate.md`](497-grappe-substrate.md) | 2026-06-18 | `historical` | Le **substrat de comparaison grappe-à-grappe** — proposition GATED, chantier multi-sessions ; aucune écriture au CSV de prod |
| [`497-grappe-substrate.py`](497-grappe-substrate.py) | 2026-06-18 | `historical` | Le **générateur** du substrat (lane ai-01) : inventaire par grappe, remontée empirique des grappes répondeuses, passe d'affinité lexicale — gate-safe, n'écrit que sous `docs/taxonomy/` |
| [`497-responding-grappes.csv`](497-responding-grappes.csv) | 2026-06-18 | `historical` | La remontée empirique — **107** rangées (poids, grappe source → cible, exemples de liens de feuilles) |
| [`497-grappe-substrate-refresh.md`](497-grappe-substrate-refresh.md) | 2026-07-22 | `historical` | Le **re-run** du générateur contre le CSV courant (master `b442c658`), pour actualiser le substrat |
| [`497-inter-family-bridges.md`](497-inter-family-bridges.md) | 2026-07-22 | `historical` | Les **ponts inter-familles** : **84** paires de feuilles quasi-dupliquées entre familles, **toutes non liées** — le ROI après la saturation intra-grappe de #834 |
| [`497-inter-family-bridges-annotations.csv`](497-inter-family-bridges-annotations.csv) | 2026-07-22 | `historical` | Le sidecar des 84 paires — **84** rangées : Jaccard, termes distinctifs partagés, relation proposée, verdict sémantique |

### #600 — résolution des `link_*` et harnais d'application (juillet 2026)

Issue **MERGED** (27/06).

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`600-link-resolve-report.md`](600-link-resolve-report.md) | 2026-07-01 | `historical` | **Snapshot** de la résolution des URL candidates : matérialise le plafond ~57 % résolvable mesuré par la sonde de #192 |
| [`600-link-resolve-fallacies.csv`](600-link-resolve-fallacies.csv) | 2026-07-01 | `historical` | Les URL résolues pour Fallacies — **2 754** rangées (`dataset, key, link_lang, resolved_url`) |
| [`600-link-resolve-virtues.csv`](600-link-resolve-virtues.csv) | 2026-07-01 | `historical` | Les URL résolues pour Virtues — **180** rangées |
| [`600-link-apply-report.md`](600-link-apply-report.md) | 2026-07-01 | `historical` | L'audit **DRY-RUN** du harnais d'application — `0 write under Cards/` (gel pré-tag) |
| [`600-link-apply.py`](600-link-apply.py) | 2026-07-01 | `historical` | Le **harnais** — dry-run par défaut, `#595` drift-free ; applique le sidecar #618 (**2 934** URL `link_<lang>` candidates) à Fallacies et Virtues |

### #2438 — la requalification des liens transverses (décembre 2026)

Issue **OPEN** : le pilote était une proposition ; l'owner a **validé la grille**
des huit verbes le 06/12, et la contre-lecture de po-2023 (§9 du pilote)
a posé **trois désaccords**, tranchés le 06/12 dans la pièce d'arbitrage ci-dessous —
qui **modifie la couche** (18 liens, 17 enregistrements). Un **second pilote** (19/12)
applique la grille validée, sans la réécrire, à la famille « Erreur de raisonnement » :
29 verdicts, lecture seule — indexé plus bas par son slot. Sa contre-lecture (po-2023,
20/12) a posé **trois réserves** ; la réponse de l'auteur (21/12, §9 du second pilote)
**révise deux verdicts** (n° 04 et 18) et maintient le troisième (n° 07).

Une PR de famille qui ajoute, retire ou requalifie un lien se vérifie avec
`python tools/2539-crosslink-obstructions-check.py`, joué aussi en CI : il refuse une obstruction
nouvelle, et demande de réduire la liste des violations connues quand la PR en corrige une.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md`](2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md) | 2026-12-05 | `current` | Le **pilote** de la requalification : sens proposé des huit verbes (exemple et contre-exemple réels, direction et symétrie mesurées dans le code), **43** verdicts motivés sur la famille « Abus de langage », la lacune « inverser le sens » — lecture seule, aucune cellule modifiée. **§9 (contre-lecture po-2023, 06/12)** : 40 accords dont 2 réserves, **3 désaccords** (n° 16, 20, 35), corpus du §2/§6 reproduit au chiffre près |
| [`2438-arbitrage-liens-abus-de-langage-2026-12-06.md`](2438-arbitrage-liens-abus-de-langage-2026-12-06.md) | 2026-12-06 | `current` | L'**arbitrage** des 3 désaccords de la contre-lecture, par la grille validée le 06/12 : n° 16 → **retirer** (l'épreuve de `exploite` échoue ; `est apparenté à` est interdit entre frères), n° 20 **garder** / n° 21 → `reflète` (la substitution ne vaut pas pour un couple particular/générique), n° 35 → **retirer** (l'inversion n'est pas établie dans les deux sens) ; puis l'**état appliqué au CSV** : 18 liens, 17 enregistrements |

### Non établi

- **Le harnais #600 a-t-il été exécuté ?** L'index ne l'établit pas : la pièce est
  un **DRY-RUN daté** (`0 write under Cards/`), et le taux de remplissage réel des
  `link_*` n'est pas re-mesuré ici. Un `0` de write dans une pièce de juillet ne
  dit rien de l'état de novembre.
- Le **rendu** de la couche relationnelle après la clôture de #497 : l'issue le dit
  nul (« 0 flèche sur 41 SVG, OWL non publié ») ; c'est un état lu dans l'issue,
  pas une mesure refaite par cet index.

---

## Files added from 2026-12-07 on — inserted by slot

From 2026-12-07 on, a file whose name carries a date is indexed **here**, not in the tables
above: the contract `tools/test_458-p24-97-insert.py` goes red otherwise. The row is placed at
the rank of its **slot** — the first two hexadecimal digits of the SHA-256 of its file name —
so that two branches adding two files write to two different lines and merge in either order:

```
python -I tools/458-p24-97-insert.py index-row <this README> --file <name> --date <YYYY-MM-DD> --status <current|historical|superseded> --what "<one sentence>"
```

The first column carries the slot, so the order of the table can be checked by eye. **The
limit**: the rows already here are what cut the table into intervals, so an EMPTY table has a
single one — its first two additions still meet on the same line (measured: 100 % of the
pairs while the table is empty, 14 % after a dozen rows, 3 % after fifty). A conflict is then
resolved by keeping both rows and re-running `check`, which names the one to move. The rows
of the tables above stay where they are.

<!-- grain-fiches:begin -->
| Slot | File | Date | Status | What it is |
|---|---|---|---|---|
| `12` | [`2438-pilote-liens-transverses-erreur-mathematique-2026-12-26.md`](2438-pilote-liens-transverses-erreur-mathematique-2026-12-26.md) | 2026-12-26 | `current` | Le **quatrième pilote** de la requalification : **55** verdicts motivés sur la famille « Erreur mathématique », grille du premier pilote appliquée sans la réécrire — 20 garder, 27 retirer, 7 changements de verbe, 1 descente de cible ; quatre rencontres à valider, 9 liens de même titre nommés, 3 quasi-doublons relevés ; la famille passe de 55 à 28 liens sortants ; couche mesurée 568 liens dont 314 entre frères — lecture seule, aucune cellule CSV modifiée. |
| `15` | [`2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01.md`](2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01.md) | 2027-01-01 | `current` | Le **onzième pilote** de la requalification, et le **troisième morceau** de la sous-famille `6.3` de la famille « Tricherie » (racine `6`, 210 liens sortants) : **26** verdicts motivés sur la tranche `6.3.2`, grille du premier pilote appliquée sans la réécrire — 3 garder, 3 changements de verbe, 1 inversion de sens, 19 retirer ; 6 rencontres (dont les liens 24 et 25, les deux `exploite` de la même source, retirés par l'arbitrage de la coordination du 01/01/2027 sur la forme forte de l'épreuve de `exploite`, et l'épreuve qui gouverne `exploite`) ; la tranche passe de 26 à 6 liens sortants ; un même sophisme sous deux formulations et dans deux familles relevé ; une coquille de corpus relevée (colonne française seule) ; fragments cités contrôlés par `tools/2438-p24-183-tricherie-liens-tranche.py` — lecture seule, aucune cellule CSV modifiée. |
| `28` | [`2438-pilote-liens-transverses-obstruction-2026-12-26.md`](2438-pilote-liens-transverses-obstruction-2026-12-26.md) | 2026-12-26 | `current` | Le **troisième pilote** de la requalification : **46** verdicts motivés sur la famille « Obstruction » (6 garder, 36 retirer, 4 changements de verbe), la grille du premier pilote appliquée sans la réécrire — 4 rencontres à valider, 9 confluences nommées, 2 quasi-doublons relevés ; la famille passe de 46 à 10 liens sortants (3 `exploite`, 1 `permet`, 1 `reflète`, 5 `est apparenté à`) ; couche mesurée 568 liens dont 314 entre frères — lecture seule, aucune cellule CSV modifiée. |
| `39` | [`2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01.md`](2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01.md) | 2027-01-01 | `current` | Le **douzième pilote** de la requalification, et le **dernier morceau** de la sous-famille `6.3` de la famille « Tricherie » (racine `6`, 210 liens sortants) : **24** verdicts motivés sur la tranche `6.3.3`, grille du premier pilote appliquée sans la réécrire — 8 garder, 8 changements de verbe, 8 retirer ; les cinq rencontres de la première lecture et la paire 12/16 tranchées par l’épreuve, après deux contre-revues (cinq verdicts changent) ; la tranche passe de 24 à 16 liens sortants ; trois coquilles relevées dans le corpus, non corrigées ; sur les 31 liens `précède` de la couche, 18 unissent deux nœuds de même nom, et aucun n’a de date (mesuré) ; la famille « Tricherie » est lue en entier — lecture seule, aucune cellule CSV modifiée. |
| `3f` | [`2438-pilote-liens-transverses-tricherie-6-2-2027-01-01.md`](2438-pilote-liens-transverses-tricherie-6-2-2027-01-01.md) | 2027-01-01 | `current` | Le **huitième pilote** de la requalification, et le **deuxième morceau** de la famille « Tricherie » (racine `6`, 210 liens sortants, coupée par sous-famille) : **34** verdicts motivés sur la sous-famille `6.2`, grille du premier pilote appliquée sans la réécrire — 10 garder, 23 retirer, 1 changement de verbe ; 6 rencontres (dont le lien 02, contredit par un `s'oppose à` déjà présent dans le corpus, et la paire réciproque 15/21) ; la sous-famille passe de 34 à 11 liens sortants ; couche mesurée 568 liens dont 314 entre frères ; fragments cités contrôlés par `tools/2438-p24-183-tricherie-liens.py` — lecture seule, aucune cellule CSV modifiée. |
| `46` | [`2438-p24-215-plan-liens-tricherie-2027-01-01.md`](2438-p24-215-plan-liens-tricherie-2027-01-01.md) | 2027-01-01 | `current` | P24-215 : le **plan d'application** des 210 verdicts de la famille « Tricherie » — l'outil lit les six tranches, les confronte à la couche `crossLink_*` du CSV des Sophismes, et produit les 166 opérations (149 retraits, 16 changements de verbe, 1 inversion de sens) sur 169 cellules — la famille passe de 210 à 60 liens sortants ; sept contrôles, un mutant par contrôle ; lecture seule, aucune cellule CSV modifiée. |
| `64` | [`2438-pilote-liens-transverses-erreur-de-raisonnement-2026-12-19.md`](2438-pilote-liens-transverses-erreur-de-raisonnement-2026-12-19.md) | 2026-12-19 | `current` | Le **second pilote** de la requalification : **29** verdicts motivés sur la famille « Erreur de raisonnement », grille du premier pilote appliquée sans la réécrire — 11 garder, 13 retirer, 3 changements de verbe, 2 descentes de cible ; quatre rencontres à valider ; **§9 (réponse à la contre-lecture po-2023, 21/12)** : n° 04 et 18 révisés, n° 07 maintenu ; la couche porte 314 liens entre frères sur 568 — lecture seule, aucune cellule CSV modifiée. |
| `87` | [`498-p24-196-attaques-aif-valeurs-2026-12-29.md`](498-p24-196-attaques-aif-valeurs-2026-12-29.md) | 2026-12-29 | `current` | P24-196 (#498) : la couche d'attaque AIF des Vertus vaut 63 undercut / 74 undermine / 5 rebut sur 142 (et non 206 / 13 / 3 sur 222) - les accolades manquantes de OwlGeneratorConfig.cs sont posees, controle par OwlAifAttackEmissionTests |
| `9c` | [`498-p24-189-rebut-obstruction-2026-12-29.md`](498-p24-189-rebut-obstruction-2026-12-29.md) | 2026-12-29 | `current` | P24-189 (#498) : les cinq noeuds rebut sont dans la famille Obstruction (PK 1280, 1281, 1282, 1313, 1361) et non a l'appel aux consequences - PK 340 est undermine / I-node ; re-mesure sur le CSV de master 6cbbc57d le 29/12 ; le sens de lecture est ecrit (la rangee est l'attaquant, la cible est un type de noeud AIF) ; la colonne Vertus du tableau Layer 3, perimee (142 mesurees, 222 annoncees), est signalee sans etre corrigee |
| `a4` | [`2438-pilote-liens-transverses-insuffisance-2026-12-26.md`](2438-pilote-liens-transverses-insuffisance-2026-12-26.md) | 2026-12-26 | `current` | Le **cinquième pilote** de la requalification : **64** verdicts motivés sur la famille « Insuffisance », grille du premier pilote appliquée sans la réécrire — 24 garder, 31 retirer, 8 changements de verbe, 1 différé (n° 59) ; rencontres 4 et 5 tranchées le 27/12 (§4.5), trois à la contre-lecture, 23 groupes de même titre, trois quasi-doublons relevés ; la famille passe de 64 à 33 liens sortants ; couche mesurée 568 liens dont 314 entre frères — lecture seule, aucune cellule CSV modifiée. |
| `a6` | [`2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01.md`](2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01.md) | 2027-01-01 | `current` | Le **neuvième pilote** de la requalification, et le **premier morceau** de la sous-famille `6.3` de la famille « Tricherie » (racine `6`, 210 liens sortants) : **40** verdicts motivés sur la tranche `6.3.1.1`, grille du premier pilote appliquée sans la réécrire — 0 garder, 0 changement de verbe, 40 retirer ; 5 rencontres (dont le lien 14, une opposition qui n'en est pas une, et les liens 03/19/28, trois flèches à l'envers) ; la tranche passe de 40 à 0 lien sortant ; fragments cités contrôlés par `tools/2438-p24-183-tricherie-liens-tranche.py` — lecture seule, aucune cellule CSV modifiée. |
| `cf` | [`2438-pilote-liens-transverses-influence-2026-12-29.md`](2438-pilote-liens-transverses-influence-2026-12-29.md) | 2026-12-29 | `current` | Le **sixième pilote** de la requalification : **134** verdicts motivés sur la famille « Influence », grille du premier pilote appliquée sans la réécrire — 47 garder, 79 retirer, 8 changements de verbe (contre-lecture de po-2023 du 29/12 appliquée : cinq verdicts retournés ; relecture d'ai-01 du 29/12 appliquée : dix liens `exploite` retirés, deux changés de verbe, un gardé contre avis — §10 ; contre-revue d'ai-01 du 30/12 appliquée : trois liens `exploite` retirés (74, 82, 122), la phrase du 27/12 écrite sur les cinq lignes changées vers `exploite` — §11) ; 5 rencontres, 13 confluences nommées, 11 paires réciproques relevées, 27 groupes de même titre, 5 quasi-doublons entre familles ; la famille passe de 134 à 55 liens sortants ; couche mesurée 568 liens dont 314 entre frères — lecture seule, aucune cellule CSV modifiée. |
| `dd` | [`2539-grammaire-liens-transverses-2026-12-15.md`](2539-grammaire-liens-transverses-2026-12-15.md) | 2026-12-15 | `current` | La grammaire des liens transverses : 38 propriétés candidates sur les 8 verbes (3 admises avec requête, compte, témoins et rétrogradation ; 1 en file d'attente ; 4 non observables ; 30 réfutées), les obstructions avec leurs liens violants, mesure de contrôle des Vertus — aucune cellule CSV modifiée. |
| `e8` | [`2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01.md`](2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01.md) | 2027-01-01 | `current` | Le **dixième pilote** de la requalification, et le **deuxième morceau** de la sous-famille `6.3` de la famille « Tricherie » (racine `6`, 210 liens sortants) : **41** verdicts motivés sur la tranche `6.3.1.2`, grille du premier pilote appliquée sans la réécrire — 9 garder, 3 changements de verbe, 29 retirer ; 5 rencontres (dont les liens 05 et 40, les deux `garder` les plus contestables, et les 4 liens `inverse` qui tiennent sur un axe unique) ; la tranche passe de 41 à 12 liens sortants ; fragments cités contrôlés par `tools/2438-p24-183-tricherie-liens-tranche.py` — lecture seule, aucune cellule CSV modifiée. |
| `f0` | [`2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md`](2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md) | 2027-01-01 | `current` | Le **septième pilote** de la requalification, et le **premier morceau** de la famille « Tricherie » (racine `6`, 210 liens sortants, coupée par sous-famille) : **45** verdicts motivés sur la sous-famille `6.1`, grille du premier pilote appliquée sans la réécrire — 14 garder, 30 retirer, 1 changement de verbe ; contre-revue de web2 du 01/01 appliquée : deux formulations corrigées, le constat des paires de définition identique sans lien complété, le n° 44 retiré et le n° 28 passé à `est apparenté à` (décision du 27/12) ; 5 rencontres, 5 confluences nommées, 5 paires de définition identique sans lien ; la sous-famille passe de 45 à 15 liens sortants ; couche mesurée 568 liens dont 314 entre frères ; fragments cités contrôlés par `tools/2438-p24-183-tricherie-liens.py` — lecture seule, aucune cellule CSV modifiée. |
<!-- grain-fiches:end -->
