# #134 — P24-150 : en français, l'espace devant les signes doubles devient insécable (les deux CSV de Règles)

**Date :** 2026-12-24 · **Lane :** `myia-po-2024:Argumentum` · **Grain :** issue #134, P24-150 (pool #458)
· **Méthode :** celle de #2702 (P24-149) — « l'espace change, aucun mot ne bouge, et le contrôle le prouve »

## Ce que change

Dans la colonne française (`Text`) des deux CSV de Règles, l'espace ordinaire qui **précède un signe
double** (`?`, `!`, `:`, `;`, `»`) et celle qui **suit un guillemet ouvrant** (`«`) devient U+00A0
(espace insécable). Rien d'autre ne bouge : ni mot, ni ponctuation, ni BOM, ni fin de ligne.

| Fichier | Espaces converties | Cellules | Répartition | `git diff --numstat` | Octets |
|---|---:|---:|---|---|---|
| `Cards/Rules/Argumentum Rules - Cards.csv` | 15 | 10 | 8 avant `:`, 5 avant `;`, 1 avant `»`, 1 après `«` | 14 / 14 | 159 545 → 159 560 |
| `Cards/Rules/Argumentum Rules - Cards Print and Play.csv` | 8 | 4 | 4 avant `:`, 4 avant `;` | 8 / 8 | 58 689 → 58 697 |

Les 15 espaces du deck tiennent sur 14 lignes de `git diff` : les deux espaces de `Rules_14` tombent sur
une même ligne physique, la 1750, d'une cellule qui en couvre quinze (1736 à 1850). Fins de ligne
inchangées : CRLF 16 / LF nus 2 099 (deck), CRLF 7 / LF nus 563 (Print & Play).

**Le relevé de l'ordre, re-mesuré.** L'ordre P24-150 annonçait « Règles 14 (relevé d'ai-01 du 23/12,
à re-mesurer) ». Re-mesuré : 14 est le nombre d'espaces **devant un signe double** dans le seul deck ;
la 15ᵉ suit un `«`, et le jumeau Print & Play (8) n'était pas compté. Aucune U+00A0 ne se trouve hors
de la colonne `Text` dans les deux fichiers (mesuré). Les sept autres colonnes de langue sont hors du
périmètre de l'ordre, qui vise le français.

## Pourquoi les deux CSV dans une même demande

L'ordre demande « une PR par CSV ». Les deux CSV de Règles sont déviés ensemble, pour une raison de
code : `RulesTextParity`
(`Generation/Converters/Argumentum.AssetConverter.Tests/PdfAssembly/RulesTextParity.cs:72`) compare
**ordinalement** (`StringComparison.Ordinal`) le `Text` du deck et celui du Print & Play, sur les
6 paires `Rules_0N` ↔ `RulesPP_0N` (N = 1..6) et les 8 colonnes `TextColumns` (l. 27-28). Corriger un
seul des deux rendrait cette garde rouge — et le job `build` de la CI (Debug et Release) l'exécute par
`dotnet test` (`build.yml`, l. 72). Mesure : 6 paires de clés communes, 8 colonnes de langue, 0 écart ;
témoin — contre le Print & Play de `0b3d28b5` (non corrigé), le même instrument rend 4 écarts.

## La preuve : l'espace change, aucun mot ne bouge

`tools/134-p24-150-espaces-insecables.py` (nouveau, bibliothèque standard seule, hors ligne) a quatre
commandes : `scan` (relevé), `apply` (conversion), `check` (contrôle permanent), `prove` (preuve).

`prove` aligne deux versions d'un même fichier, caractère par caractère, et exige que **la seule**
différence soit U+0020 → U+00A0, que chaque substitution tombe dans une cellule de données de la
colonne visée, devant un signe double ou après un guillemet ouvrant, et que le BOM n'ait pas changé.
Tout le reste est couvert par l'alignement : une ligne de plus, un caractère déplacé, une insécable
dans l'en-tête, un BOM disparu sont chacun refusés — le banc a un contrôle et un mutant par cas.

**Lecture de référence.** L'outil tient la position de chaque cellule par son propre automate
RFC 4180 ; avant toute mesure, il relit chaque cellule avec le module `csv` de la bibliothèque standard
et **refuse** (code 2) si sa lecture diffère. Un fichier qu'il ne relit pas exactement n'est ni mesuré
ni écrit.

## Le contrôle permanent

`check` doit être vert sur un CSV corrigé. Il nomme trois familles d'écarts : une espace ordinaire
devant un signe double, une espace ordinaire après un guillemet ouvrant, une U+00A0 qui n'est ni l'un
ni l'autre — c'est cette troisième famille qui distingue une correction typographique d'une édition du
texte.

Il tient dans deux places :

- le job CI `p24-150-espaces-insecables` (slot `36` de `python-tools-tests.yml`) : le banc, son
  bilan épinglé (planchers, pas de comptes : au moins 96 contrôles, au moins 39 mutants joués,
  exactement 0 rouge, exactement 0 survivant), puis `check` sur les deux CSV ;
  *planchers relevés depuis : le banc partagé a été étendu aux CSV des Vertus (#2718) puis durci
  (fixtures à plusieurs colonnes, compte exact par CSV réel, témoin par colonne) — voir la fiche
  [`134-p24-150-vertus-espaces-insecables-2026-12-24.md`](134-p24-150-vertus-espaces-insecables-2026-12-24.md) ;*
- le banc `tools/test_134-p24-150-espaces-insecables.py`, qui joue sur les CSV réels du checkout :
  `check` rend `CONFORME` ; un témoin **sans historique git** aligne le fichier réel avec sa copie où
  toute U+00A0 est ramenée à U+0020 et exige exactement le nombre d'insécables du fichier (15 pour le
  deck, 8 pour le Print & Play) ; la copie sans insécable et une copie où toutes les espaces sont
  insécables sont chacune refusées par `check` (code 1, écart nommé) ;
- la forme `ref:chemin` (`prove --before "HEAD:<chemin>"`) est lue par `git show` : en CI, `HEAD` est
  le commit testé, elle y aligne donc deux fichiers identiques — c'est le témoin ci-dessus, pas elle,
  qui porte la non-vacuité.

## Le banc, et ce que sa strictesse a trouvé

36 mutants, chacun joué sur une copie **en mémoire** de l'outil, avec la même batterie que l'outil
sain. Deux règles que la construction a imposées :

1. **Un rouge ne tue un mutant que si le même contrôle est vert sur l'outil sain.** Premier état
   complet, sans cette règle : `BANC: FAIL (75 contrôles, 2 rouges, 37 mutants, 0 survivant)` — un
   « 0 survivant » **faux** : deux contrôles étaient rouges sur l'outil sain, et deux mutants étaient
   crédités tués par ces rouges-là. Règle appliquée : 2 survivants, tous deux des constats sur l'outil :
   - `conversion-ecrit-une-espace` : mutant **équivalent** — `cellule_a_convertir` calculait un texte
     converti que `apply` n'utilisait pas. Code mort retiré, positions désormais rendues par
     `marques_a_convertir` ;
   - `automate-virgule-finale-ignoree` : la branche « le texte s'arrête sur une virgule » n'était
     atteinte par aucune fixture (la fixture se terminait par CRLF). Fixture ajoutée.
2. **Une fixture de `prove` substitue une espace, elle n'en insère pas.** Une insécable insérée ajoute
   un caractère : l'alignement l'arrête avant la couche visée, et le contrôle est rouge sans avoir
   éprouvé ce qu'il nomme.

Un troisième mutant (`apply-tri-croissant`) avait été retiré avant le premier passage, pour la même
raison que le premier : le tri des positions était sans effet (une substitution remplace un caractère
par un caractère, aucune position ne bouge).

Ces états intermédiaires (bancs 2 et 3, et le retrait du troisième mutant) sont des mesures de session :
ils ne sont pas rejouables, l'outil corrigé ne les produit plus. L'état final, lui, l'est (tableau
ci-dessous).

**Témoin inverse du banc** (joué en scratch, hors dépôt : il ajoute au banc, en mémoire, un mutant
**équivalent** — une instruction `_ = 0` sans conséquence). Attendu : ce mutant est nommé
`SURVIVANT`. Mesuré : `BANC: FAIL (77 contrôles, 1 rouge, 37 mutants, 1 survivant)`, `SURVIVANT :
temoin-equivalent`, code 1. Un banc qui ne voit pas un survivant ne prouve rien ; ce témoin n'est pas
dans le job CI — le job rejoue le banc livré et son bilan épinglé.

Deux clauses ne peuvent pas être tuées par un mutant simple ; le banc les nomme et en donne la raison
(ligne `GARDES DE DEFENSE`) : la comparaison du nombre de champs de la lecture de référence (la
comparaison des valeurs refuse déjà le même fichier), et la garde de cohérence de `apply`, que le banc
éprouve par un double mutant.

## L'export 2sxc des Règles suit le CSV

`Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/2sxcContentExport_Argumentum_Rules_0.0.1.xml`
est régénéré par l'exporteur lui-même (`Dnn2sxcConfig.Apply()` → `Dnn2sxcTaxonomyExporter.Export`) depuis
le CSV corrigé. Octet pour octet égal à la sortie de l'exporteur : 193 522 octets (193 880 avant),
128 entités, CRLF 3 101, U+00A0 15 (0 avant).

- contre une régénération du **même exporteur** depuis le CSV non corrigé : 10 cellules fr-FR,
  15 caractères, tous U+0020 → U+00A0, **0 autre différence** ;
- contre le fichier versionné : s'ajoutent 30 cellules traduites (ar-SA 8, es-ES 7, fa-IR 7, ru-RU 1,
  zh-CN 7).

**Constat hors grain.** Ces 30 cellules ne viennent pas de ce grain : l'export versionné était déjà en
retard sur le CSV de `master` — vérifié, les 30 cellules diffèrent exactement entre le fichier
versionné et une régénération depuis le CSV non corrigé. **Rien dans le dépôt n'aurait pu le voir**
(relevé le 24/12 : nom du fichier, préfixe `2sxcContentExport_` et dossier `Data/Dnn2sxc`, suivis dans
le code et dans `tools/`, `scripts/`, `.github/`) :

- pour les **Sophismes**, `Dnn2sxcExportContractTests.Regeneration_Matches_The_Committed_Export_Byte_For_Byte`
  exige que l'artefact committé soit égal octet pour octet à une régénération ; les **Règles** n'ont pas
  l'équivalent ;
- les sept faits de `Dnn2sxcRulesExportContractTests` régénèrent l'export dans un fichier temporaire et
  vérifient cette sortie — forme, comptes par culture, hiérarchie, déterminisme, trois témoins verbatim
  du texte — sans lire l'artefact committé ;
- de l'artefact committé des Règles, la suite ne vérifie que son existence et l'absence de littéraux de
  gabarit (`Dnn2sxcCommonExportContractTests`, faits `The_Wired_Taxonomy_Set_Matches_The_Committed_Exports_One_For_One`
  et `The_Committed_Export_Carries_No_Placeholder_Literal`).

La régénération fait donc deux choses dans cette demande : elle porte les 15 insécables et elle
resynchronise 30 cellules (`git diff --numstat` : 81 / 81). Après elle, l'artefact committé est de
nouveau égal octet pour octet à la régénération.

**Comblé le 25/12** (P24-161, #2724) : le fait `Dnn2sxcCommonExportContractTests.Regeneration_Matches_The_Committed_Export_Byte_For_Byte`
exige cette égalité pour chaque taxonomie câblée — Sophismes, Vertus, Scénarios, Règles. Rejoué sur
l'état d'avant cette demande (`0b3d28b5`, CSV et export des Règles) : rouge sur les seules Règles,
30 écarts lus.

## Deux gardes C# voient l'insécable

1. **`RulesEnCorrectionsGuardTests`** épingle le sha256 de cellules pleines. Une seule épingle porte
   une cellule touchée : `Rules_13` / `Text`. L'épingle est re-dérivée du CSV corrigé dans le même
   commit : `ccbe33dfadba7497…` → `76efcfc743b3ae6f…`. La dérivation a été **éprouvée dans les deux
   sens** : la même méthode (cellule dé-côtée, BOM retiré, fins de ligne brutes) reproduit l'ancienne
   épingle depuis le blob `0b3d28b5` et la nouvelle depuis l'arbre — les deux égalités sont vraies.
2. **`Rules06OwnerLotContractTests.OwnerLot_FrSource_MatchesOwnerDecision`** compare le texte français
   de `Rules_06` (la cellule la plus touchée : 5 espaces) à la phrase décidée pour le lot, espace
   ordinaire comprise. Deux témoins **rejoués**, chacun sur ce seul test, le fichier étant restauré par
   copie entre les deux :
   - la normalisation typographique désactivée : **1 non réussi sur 1**, à
     `Rules06OwnerLotContractTests.cs:175` — l'assertion `fr.Should().Contain(NewFrSeveralCards, …)`,
     dont le message montre la phrase française réelle (U+00A0 devant le point-virgule) refusée face à
     la phrase décidée (espace ordinaire) ;
   - un mot changé d'une lettre dans la phrase attendue (`NewFrSeveralCards`) : **1 non réussi sur 1**,
     même ligne — la normalisation ne masque pas un changement de mots.

   Le fichier restauré, ce test rend **1 réussi, 0 échec**. La garde épingle le **lot** — trois
   changements de règle —, pas la typographie : la comparaison est désormais aveugle à l'espace
   typographique (U+00A0, U+202F, U+2009 ramenés à U+0020) ; la phrase décidée reste écrite telle
   quelle, espace ordinaire comprise.

## Mesures (reproductibles)

Mesurées le 24/12/2026 depuis la racine du dépôt (Windows, Python 3.13.16, .NET 9), base `0b3d28b5`
(`origin/master` au moment du grain). Après la fusion, `0b3d28b5` reste un ancêtre de `master` : les
commandes se rejouent telles quelles.

| Mesure | Valeur | Nature | Commande |
|---|---|---|---|
| deck : substitutions | 15 dans 10 cellules, code 0 | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py prove --before "0b3d28b5:Cards/Rules/Argumentum Rules - Cards.csv" --after "Cards/Rules/Argumentum Rules - Cards.csv" --column Text` |
| Print & Play : substitutions | 8 dans 4 cellules, code 0 | mesuré | même commande, avec `Print and Play.csv` de part et d'autre |
| conformité (contrôle permanent) | `CONFORME`, code 0, deux fois | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py check --file <csv> --column Text` |
| lignes de `git diff` | 14 / 14 et 8 / 8 ; chaque ligne remplacée ne diffère que par U+0020 → U+00A0 | mesuré | `git diff -U0 0b3d28b5 -- "Cards/Rules/"` |
| parité deck ↔ Print & Play | 6 paires, 8 colonnes, 0 écart (témoin : 4 contre le Print & Play de `0b3d28b5`) | mesuré | instrument de session (module `csv`, comparaison colonne à colonne des clés communes) ; la garde permanente est le fait `RulesPrintAndPlay_Text_Is_ByteForByte_The_Deck_Text_Across_8_Languages` |
| banc | `BANC: PASS (76 controles, 0 rouges, 36 mutants joues, 0 survivants)` — mesure du grain Règles ; le banc partagé est depuis à 101 contrôles et 39 mutants (extension aux Vertus puis durcissement multi-colonnes, #2718) | mesuré | `python -X utf8 -I tools/test_134-p24-150-espaces-insecables.py` |
| suite xUnit Debug, entière | 0 échec, 5 108 réussites, 6 ignorées, 5 114 tests (3 min 25 s) | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj` |
| contrat d'octets des CSV | 26 tests, `OK` | mesuré | `python -I tools/test_dataset-byte-contract.py` |
| suite P24-78 | 65 tests, `OK` ; `--corpus` `VERT` | mesuré | `python -I tools/test_2457-p24-78-proposition-pr.py` |
| contrat d'index des fiches | 10 tests, `OK` | mesuré | `python -I tools/test_docs-index-contract.py` |
| garde #1502 | 9 tests, `OK` | mesuré | `python -I tools/test_1502-r-site-git-s-verdict.py` |
| insertion par slot | `check : VERT` ; contrat de l'outil `OK` | mesuré | `python -I tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml` ; `python -I tools/test_458-p24-97-insert.py` |
| job CI, trois pas rejoués | les trois blocs `run:` rendent **0**, avec les drapeaux du runner Linux (`bash -e {0}` par défaut, `bash --noprofile --norc -eo pipefail {0}` pour le pas `shell: bash`) ; le pas du bilan mis en défaut sept fois : 95 contrôles → 1, 96 → 0, 38 mutants → 1, 39 → 0, un rouge → 1, un survivant → 1, bilan absent → 1 | mesuré (25/12, planchers de la fiche des Vertus) | les blocs `run:` du job, rejoués depuis la racine du dépôt ; le pas du bilan, rejoué sur un journal synthétique |
| épingles sha256 de `Rules_13` / `Text` | ancienne `ccbe33dfadba7497…` reproduite depuis le blob `0b3d28b5` ; nouvelle `76efcfc743b3ae6f…` sur l'arbre | mesuré | lecture de la cellule (module `csv`, BOM retirée, fins de ligne brutes) puis sha256 des octets UTF-8 ; la nouvelle se rejoue par `dotnet test … --filter "FullyQualifiedName~Corrected_Cells_Match_Their_Sha_Pins"` |
| garde `Rules_06`, deux témoins | normalisation désactivée : 1 non réussi sur 1 ; un mot changé dans la phrase attendue : 1 non réussi sur 1 ; fichier restauré : 1 réussi, 0 échec | mesuré | `dotnet test … --filter "FullyQualifiedName~OwnerLot_FrSource_MatchesOwnerDecision"`, mutation du fichier de test puis restauration par copie |

## Ce qui n'a pas été vérifié

- **Le rendu.** Aucune régénération de cartes ni de PDF lancée (poste d'agent ; seul l'export 2sxc a
  été régénéré) : l'effet de l'insécable sur les cartes et les PDF de Règles en français n'a pas été
  contrôlé visuellement. Une régénération `fr` reste à prévoir, comme pour #2702.
- **Les autres configurations.** Seule la suite xUnit Debug est rejouée ici ; la CI exécute aussi
  Release, la garde de taille des blobs et `behaviour` (cartes mentales) — le dernier ne lit pas les
  CSV de Règles.
- **Le job sous Linux.** Les trois pas sont simulés sous Windows, avec leurs codes de sortie réels. Le
  premier passage sur le runner est celui de cette demande, sur sa tête corrigée `6bff3b46`
  (identifiant de job `p24-150-espaces-insecables`) : les quatre workflows tirés par la demande d'ajout
  y sont verts, « Python tools - offline tests » compris (mesuré le 25/12). La tête d'avant, `095608f3`,
  portait un identifiant que GitHub Actions refuse (`134-…` : un identifiant commence par une lettre ou
  `_`) : le workflow n'était pas analysé, et le `push` de cette branche est resté en échec sans aucun
  job.
- **Les sept autres langues.** Hors périmètre de l'ordre (français) : ni relevé, ni correction.
- **Sophismes et Vertus.** Non traités ici : Vertus dans une demande suivante, Sophismes après #2636
  (ordre d'ai-01).

## Liens

- Ordre et méthode : #134 (P24-150), #2702 (P24-149).
- Outil et banc : [`tools/134-p24-150-espaces-insecables.py`](../../tools/134-p24-150-espaces-insecables.py),
  [`tools/test_134-p24-150-espaces-insecables.py`](../../tools/test_134-p24-150-espaces-insecables.py).
- Ordre et méthode : #134 (P24-150), #2702 (P24-149).
- La garde de parité est le fait xUnit
  `PdfDeckCountContractTests.RulesPrintAndPlay_Text_Is_ByteForByte_The_Deck_Text_Across_8_Languages`,
  moteur `RulesTextParity.FindViolations` — le motif qui impose les deux CSV dans une même demande.
