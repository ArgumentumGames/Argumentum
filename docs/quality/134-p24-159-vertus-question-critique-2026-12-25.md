# #134 — P24-159 : l'espace ordinaire devant le point d'interrogation de la question critique (CSV des Vertus)

**Date :** 2026-12-25 · **Lane :** `myia-po-2024:Argumentum` · **Grain :** issue #134, P24-159 (pool #458)
· **Suite de :** P24-150 — [`134-p24-150-vertus-espaces-insecables-2026-12-24.md`](134-p24-150-vertus-espaces-insecables-2026-12-24.md)

Ce grain ferme le « constat hors grain » de la fiche P24-150 : la quatrième colonne de prose française
du CSV des Vertus, `AIF_criticalQuestion`, y était **laissée dehors et nommée**, en attente de son
propre grain. Elle est traitée ici, seule : le périmètre de P24-150 (les trois colonnes `*_fr`) reste
couvert par sa propre fiche, déjà fusionnée.

## Ce qui change

Dans la colonne `AIF_criticalQuestion` du CSV des Vertus, l'espace ordinaire qui **précède le `?`
final** de chaque question devient U+00A0 (espace insécable). Aucun mot ne bouge, aucun autre
caractère ne change, ni BOM ni fin de ligne.

| Fichier | Espaces converties | Cellules | `git diff --numstat` | Octets |
|---|---:|---:|---|---|
| `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv` | 222 | 222 | 222 / 222 | 931 819 → 932 041 |

Répartition mesurée par `scan` **sur `master`, avant conversion** : `AIF_criticalQuestion
cellules= 222 avant= 222 après= 0 U+00A0_deja= 0 U+00A0_mal_place= 0 ?=222` — les 222 écarts sont
tous un espace ordinaire devant un point d'interrogation, et rien d'autre n'est concerné.

**Ce que la colonne n'est pas.** `AIF_criticalQuestion` ne porte pas le suffixe `_fr` : c'est bien
de la prose française (elle alimente l'ontologie en `fr`), mais elle n'est pas rendue dans les
cartes. Mesuré : aucun gabarit de carte (`Cards/**/*.json`) ni aucun fichier de CardPen ne nomme la
colonne, et le texte d'une question critique du pk 71 n'apparaît dans les fichiers suivis que dans
le CSV des Vertus, l'OWL des Vertus (canonique et deux instantanés), deux CSV d'annotations
(#499, #510) et un test C# qui utilise une **fixture en ligne**, pas le CSV réel. Aucune carte ni
aucun PDF n'est donc à re-dériver.

## Les artefacts dérivés

1. **L'ontologie des Vertus** est régénérée par l'exporteur lui-même (`dotnet run -- --generate-owl`,
   mode `OwlGenerator`) : la sortie `Target/fr/Ontology/argumentum_virtues.owl` est copiée telle
   quelle sur `docs/ontology/argumentum_virtues.owl`. Delta contre l'artefact versionné : **222
   lignes** changées, une par `Literal xml:lang="fr"` de question critique, toutes espace →
   insécable. Taille 1 087 466 → 1 087 688 octets (+222 : une insécable vaut un octet de plus
   qu'une espace en UTF-8), sha256 `ce31fce2…` → `657e0356…`. L'OWL des **Sophismes** est
   régénéré dans la même passe et reste **inchangé** (`cmp`, code 0) : son CSV n'est pas touché ici.
   La page `docs/ontology/index.html` est re-dérivée (`tools/133-ontology-index-page.py`, taille +
   sha256) — 2 lignes changent, `--check` rend 0, page de 7 364 octets.

   **Le delta, mesuré par un oracle dérivé du CSV.** `tools/133-owl-regen-delta.py` (P24-37) rejoue
   la projection des deux côtés et compare les deux générations : calibration **0 écart** sur
   l'ancienne face comme sur la nouvelle, 2 901 clés OWL projetées depuis le CSV, **222 clés
   changées, toutes `comment[fr]`, pour 222 entrées CSV changées**, 0 clé hors oracle, 0 IRI
   perdue (`224 → 224` classes déclarées), 0 changement OWL sans cause CSV, 0 CSV changé sans
   effet OWL — `VERDICT : coherent`. Autrement dit : l'ontologie régénérée diffère de l'artefact
   versionné exactement là où le CSV diffère, et nulle part ailleurs. L'instrument ne tourne pas
   en CI : c'est une **mesure** de cette demande, pas une garde permanente.
2. **L'export 2sxc des Vertus** est **inchangé** : la colonne n'y est pas. Mesuré deux fois — 0
   occurrence de la question critique du pk 71 dans
   `Data/Dnn2sxc/2sxcContentExport_Argumentum_Virtues_0.0.1.xml`, et la garde de #2730
   (`Regeneration_Matches_The_Committed_Export_Byte_For_Byte`, une théorie sur les quatre
   taxonomies câblées) **verte** avec le CSV converti : l'artefact versionné est égal, à l'octet
   près, à une régénération depuis le CSV corrigé.
3. **Les dérivés AIF** (`docs/ontology/aif-export/*.csv`) : 0 U+00A0 et aucune question critique
   → rien à re-dériver, `git status` vide sur le dossier.
4. **Les cartes mentales FR des Vertus** : la question critique n'y est pas (0 occurrence du texte
   du pk 71 dans les SVG committés) → inchangées.
5. **Les instantanés** `docs/ontology/v1.0.0/` et `v2.0.0/` : **figés** — épinglés par oid par
   `tools/test_133-owl-snapshot-pin.py` → **non touchés** ; ils portent encore l'espace ordinaire,
   c'est leur nature (les octets publiés au moment de la version).
6. **Les CSV d'annotations #499 / #510** : colonnes `justification` en prose libre, saisies à la
   main → hors périmètre (leur contenu ne bouge pas).

## Le banc et le job

Le banc `tools/test_134-p24-150-espaces-insecables.py` est étendu : la boucle « CSV réels du
checkout » prend désormais **quatre** colonnes pour les Vertus (`title_fr`, `description_fr`,
`remark_fr`, `AIF_criticalQuestion`). Un contrôle de batterie s'ajoute — le **témoin par colonne**
`AIF_criticalQuestion`, 222 écarts — et les contrôles existants lisent désormais la quatrième
colonne : le témoin sans U+00A0 attend 521 substitutions (299 avant), et le nombre exact d'écarts
nommés sur la copie sans U+00A0 est 521 (299 avant), recompté hors de l'outil par colonne.

Le pas de contrôle permanent du job `p24-150-espaces-insecables` nomme désormais la colonne :
`check --file "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column title_fr --column
description_fr --column remark_fr --column AIF_criticalQuestion`. Le plancher de contrôles du pas
de bilan passe de 96 à **102** : le témoin par colonne ne peut plus être retiré sans rougir.

**Le témoin inverse (ce qui rougit sans la correction).**

| Ce qui est rejoué | Résultat |
|---|---|
| Le banc **étendu**, joué sur l'arbre de `master` (worktree détaché `4e4477f8`, CSV non converti) | `BANC: FAIL (102 controles, 1 rouges, 39 mutants joues, 0 survivants)` — le rouge est `check sur le CSV reel (Vertus) : code 0, CONFORME`, qui nomme `ECART 1 / AIF_criticalQuestion / position 97 : espace ordinaire devant le signe ?` |
| Le banc **non étendu**, joué sur cette branche (CSV converti) | `BANC: FAIL (101 controles, 2 rouges, 39 mutants joues, 0 survivants)` — les deux rouges sont les `prove` des Vertus (les colonnes demandées ne couvraient pas `AIF_criticalQuestion`) : le banc **attend** la colonne |
| Le banc **étendu**, joué sur cette branche | `BANC: PASS (102 controles, 0 rouges, 39 mutants joues, 0 survivants)` |
| La commande `check` du job (4 colonnes), sur le CSV **non converti** | code **1**, `222 ecart(s)`, tous en `AIF_criticalQuestion` (l'affichage est plafonné à 200 lignes : le compte juste vient du total, et le banc le recompte par colonne) |

**Le pas de bilan rejoué avec les drapeaux du runner** (`bash --noprofile --norc -eo pipefail`,
bash de Git 5.2.37) : `102 controles, 0 rouges, 39 mutants joues, 0 survivants` → **0** ; 101
contrôles → **1** ; un rouge → **1** ; 38 mutants joués → **1** ; un survivant → **1** ; pas de
ligne de bilan → **1**. Le pas de contrôle permanent, rejoué avec `bash -e` depuis la racine : les
trois `check` rendent `CONFORME`, **rc 0**.

## Mesures (reproductibles)

Mesurées le 25/12/2026 depuis la racine du dépôt (Windows, Python 3.13.16, .NET 9). Sauf le relevé
« avant conversion » et le témoin inverse, pris sur `master` (`4e4477f8`), toutes les mesures sont
prises sur cette branche (CSV converti, ontologie régénérée).

| Mesure | Valeur | Nature | Commande |
|---|---|---|---|
| relevé avant conversion | 222 cellules, 222 espaces ordinaires devant `?`, 0 U+00A0, 0 mal placée | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py scan --file "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column AIF_criticalQuestion` |
| substitutions | 222 dans 222 cellules, code 0, aucun autre caractère modifié | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py prove --before "4e4477f8:Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --after "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column AIF_criticalQuestion` |
| conformité (contrôle permanent) | `CONFORME`, code 0 | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py check --file "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column title_fr --column description_fr --column remark_fr --column AIF_criticalQuestion` |
| lignes de `git diff` | 222 / 222 | mesuré | `git diff --numstat -- "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"` |
| banc étendu | `BANC: PASS (102 controles, 0 rouges, 39 mutants joues, 0 survivants)`, 83 s | mesuré | `python -X utf8 -I tools/test_134-p24-150-espaces-insecables.py` |
| banc étendu sur l'arbre de `master` | `BANC: FAIL (102 controles, 1 rouges, 39 mutants joues, 0 survivants)` | mesuré | worktree détaché `4e4477f8`, banc étendu recopié, banc joué dans ce worktree |
| export 2sxc des Vertus | inchangé (0 occurrence de la question critique ; garde #2730 verte) | mesuré | `dotnet test … --filter "FullyQualifiedName~Dnn2sxcCommonExportContractTests"` (44 tests, 0 échec) |
| ontologie des Vertus | 222 lignes changées ; 1 087 466 → 1 087 688 octets ; sha256 `ce31fce2…` → `657e0356…` | mesuré | `dotnet run --project … -- --generate-owl`, puis `diff` contre l'artefact versionné |
| ontologie des Sophismes | inchangée (`cmp` code 0) | mesuré | `cmp` entre la sortie de la passe et l'artefact versionné |
| delta OWL, oracle dérivé du CSV | `VERDICT: coherent` — 222 clés `comment[fr]` changées pour 222 entrées CSV changées ; 0 IRI perdue ; 0 clé hors oracle ; 0 sans cause ; 0 sans effet | mesuré | `git show 4e4477f8:docs/ontology/argumentum_virtues.owl > ancien.owl` puis `python -X utf8 -I tools/133-owl-regen-delta.py --old ancien.owl --new docs/ontology/argumentum_virtues.owl --csv-old 4e4477f8 --csv-new HEAD` |
| page d'index des ontologies | re-dérivée, `--check` code 0, 7 364 octets | mesuré | `python -X utf8 -I tools/133-ontology-index-page.py --check` |
| contrat d'octets des CSV | `OK` | mesuré | `python -I tools/test_dataset-byte-contract.py` |
| contrat d'index des fiches | `OK` | mesuré | `python -I tools/test_docs-index-contract.py` |
| suite #1460 | `OK` | mesuré | `python -I tools/test_1460-structure-charpente-pilot.py` |
| round-trip i18n | `ROUND-TRIP DoD PASS` | mesuré | `python -I tools/dnn_i18n/test_roundtrip.py` |
| garde #458 | `OK` | mesuré | `python -I tools/test_458-eav-export-guards.py` |
| suite xUnit Debug, entière, **sur l'arbre final** (master fusionné) | 0 échec, 5 128 réussites, 6 ignorées, 5 134 tests (3 min 22 s) | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj` |
| hors grain : Sophismes | `AIF_criticalQuestion` : 26 cellules, 26 espaces ordinaires devant `?`, 0 U+00A0 | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py scan --file "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv" --column AIF_criticalQuestion` |

## Ce qui n'a pas été vérifié

- **Le rendu.** Aucune régénération de cartes ni de PDF : la question critique n'est pas rendue dans
  les cartes (aucun gabarit ne nomme la colonne) et le grain ne touche aucun `text_*`/`title_*`.
  La suite xUnit entière est rejouée quand même.
- **Les autres configurations.** Seule la suite xUnit Debug est rejouée ici ; la CI exécute aussi
  Release, la garde de taille des blobs et `behaviour`.
- **Les sept autres langues.** Hors périmètre de l'ordre (français) : ni relevé, ni correction.
- **Les Sophismes.** Non traités ici : leur `AIF_criticalQuestion` porte 26 espaces ordinaires
  devant `?` (mesuré ci-dessus) et attend son propre grain, avec l'ordre « une PR par CSV » de
  P24-150.
- **La publication.** L'ontologie régénérée ici n'est pas publiée : la Pages republie au merge
  (#133), et le smoke de #133 (`tools/133-pages-owl-smoke.sh`) reste à rejouer après le merge pour
  vérifier que le corps servi suit l'empreinte du blob committé.

## Liens

- Ordre et méthode : #134 (P24-150 et P24-159), #2702 (P24-149), #2717 (Règles), #2718 (P24-150,
  fiche des Vertus).
- Outil (inchangé) et banc (étendu) : [`tools/134-p24-150-espaces-insecables.py`](../../tools/134-p24-150-espaces-insecables.py),
  [`tools/test_134-p24-150-espaces-insecables.py`](../../tools/test_134-p24-150-espaces-insecables.py).
- Fiche précédente (le constat que ce grain ferme) : [`134-p24-150-vertus-espaces-insecables-2026-12-24.md`](134-p24-150-vertus-espaces-insecables-2026-12-24.md).
