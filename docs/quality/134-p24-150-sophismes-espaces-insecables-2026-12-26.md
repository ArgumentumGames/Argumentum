# P24-150 — Les espaces insécables devant les signes doubles, CSV des Sophismes

Grain P24-150 de la commande #134, suite des grains Règles ([#2717](134-p24-150-espaces-insecables-2026-12-24.md)) et Vertus ([#2718](134-p24-150-vertus-espaces-insecables-2026-12-24.md)). Base de mesure : `6493571b` (`origin/master` au 26/12), poste `myia-po-2024`, Windows, Python 3.13.16, .NET 9.

## Ce que change

Le CSV des Sophismes (`Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv`) reçoit la même correction que les deux CSV précédents : l'espace ordinaire (U+0020) qui précède un signe double (`:`, `;`, `?`, `!`, `»`) ou qui suit un guillemet ouvrant (`«`) devient une espace insécable (U+00A0). Aucun mot ne bouge, aucune ligne ne change d'ordre, aucun autre caractère n'est touché.

Le périmètre est celui des **neuf colonnes de prose française** du fichier. Six ne portent pas le suffixe `_fr`, et l'une porte une espace dans son nom (`exemple politique`) — un détail qui a sa suite dans le banc (voir « Le banc »).

| colonne | cellules lues | cellules changées | substitutions |
|---|---:|---:|---:|
| `nom_vulgarisé` | 39 | 1 | 1 |
| `text_fr` | 1 408 | 5 | 9 |
| `desc_fr` | 1 408 | 15 | 44 |
| `example_fr` | 1 401 | 439 | 598 |
| `Remarques` | 236 | 36 | 45 |
| `latin1` | 69 | 1 | 1 |
| `exemple politique` | 39 | 21 | 25 |
| `proverbe` | 128 | 8 | 13 |
| `AIF_criticalQuestion` | 26 | 26 | 26 |
| **total** | | **552** | **762** |

Les 97 autres colonnes du fichier (106 colonnes au total) sont **inchangées** : mesure par cellule, 0 différence hors des neuf colonnes.

L'inventaire du fichier converti ne trouve plus, dans ces neuf colonnes, aucune espace ordinaire devant un signe double ni après un guillemet ouvrant, et aucune U+00A0 mal placée (`mal=0`). Restent hors périmètre, mesurés par le même balayage : `example_pt` (3 espaces devant un signe, 3 après un guillemet), `example_ar` (1 et 1) et `AIF_imitatedScheme` (1) — langues autres et colonne technique, hors de l'ordre (français).

## La preuve

- `prove` de l'outil sur la base et l'arbre corrigé, les neuf colonnes citées : **762 substitutions**, **aucun autre caractère ne diffère** ; BOM inchangé ; fins de ligne : **1 409 CRLF, 110 LF nus, 0 CR nus** ; 1 409 lignes. La même commande sans le filtre de colonnes rend le même compte.
- Vérificateur indépendant (lecteur `csv` de la bibliothèque standard, cellule par cellule, hors de l'outil) : **552 cellules différentes, 762 substitutions, 0 anomalie, 0 cellule hors périmètre**, en-tête identique (106 colonnes).
- `git diff --numstat` sur le CSV : **509 / 509** lignes (le nombre de lignes remplacées, pas le nombre de lignes du fichier).
- Blob : `4f68bb6e30feee4c9211075cb1531cf2a24f0e05` → `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`.

## Ce qui rougit sans la correction

Sur l'arbre « CSV seul » (le CSV corrigé, les quatre artefacts dérivés intacts), la suite xUnit rend **8 tests rouges sur 5 153** :

| garde | ce qu'elle lit |
|---|---|
| `FallaciesGlossRegisterGateTests` (3 faits) | les cellules `example_fr` épinglées en littéral par la garde des gloses (pk 33, 658, 834, 1092, 598) |
| `MindmapCardLabelSubstringContractTests` (2 faits) | l'étiquette `fr` d'un nœud de la carte mentale doit être la cellule CSV de sa rangée ; 5 cellules `text_fr` changent (pk 306, 1009, 1042, 1187, 1239) |
| `OwlIriRegistryCorrespondenceTests` (1 fait) | le `prefLabel` fr de l'OWL des Sophismes ; premier contrevenant nommé : pk 306 |
| `Dnn2sxcExportContractTests`, `Dnn2sxcCommonExportContractTests` (2 faits) | l'export 2sxc committé, comparé à ce que l'exporteur produirait du CSV ; les champs de prose y portent encore l'espace ordinaire |

Les huit sont rouges **parce que** le CSV a changé, et non par une dérive antérieure : chacune des quatre gardes citées lit une valeur dérivée du CSV (un littéral épinglé, une étiquette de nœud, un `prefLabel`, l'export committé octet pour octet), et la suite entière redevient verte quand les quatre artefacts dérivés sont régénérés (mesuré sur l'arbre régénéré : 0 échec, 5 147 réussites, 6 ignorées, 5 153 tests). La suite n'a pas été rejouée sur la base `6493571b` seule : ce texte ne dit donc rien de sa couleur.

## Les quatre artefacts dérivés

### 1. La garde des gloses

`FallaciesGlossRegisterGate.cs` épingle, en littéral, le texte de `example_fr` pour onze cartes et pour le pk 598. Cinq littéraux `fr` portent une espace ordinaire devant `:` ou `?` : ils sont réécrits avec l'échappement `\u00a0` (un caractère invisible ne s'écrit jamais en littéral dans du C#).

| pk | substitutions | attendu |
|---|---:|---|
| 33 | 1 | « … votre raisonnement est insignifiant : ce détail … » |
| 658 | 3 | « … comment le savez-vous ? … cette vérification ? … l'avez-vous vérifiée ? … » |
| 834 | 1 | « … piloter une machine : si une pièce ralentit … » |
| 1092 | 1 | « … neuf indicateurs sur dix : moins d'accidents … » |
| 598 | 1 | « … chez les nouveaux employés ? La nouvelle génération … » |

Chacun des cinq est **prouvé par script** : l'ancien littéral vaut exactement la cellule du CSV de base, le nouveau vaut exactement la cellule du CSV converti, et les deux ne diffèrent que par les substitutions.

Le diff du fichier est de **5 lignes** (lignes 49, 101, 127, 166, 194) et **7 substitutions**, toutes dans des littéraux `fr`. Inventaire mesuré du fichier : **104 littéraux épinglés, 13 par langue** (fr, en, ru, pt, es, ar, fa, zh) ; **5 modifiés, 99 inchangés** — les autres littéraux `fr` et les sept autres langues ne bougent pas.

### 2. L'ontologie OWL des Sophismes

Régénérée par le point d'entrée du pipeline (`--generate-owl`), puis posée sur `docs/ontology/argumentum.owl`. Taille 6 010 303 → **6 010 980 octets** ; `docs/ontology/index.html` re-dérivé (`tools/133-ontology-index-page.py`, `--check` exit 0) : la page porte la nouvelle taille et la nouvelle empreinte (sha256 `53fcae78…cf1f`).

Vérification par un oracle XML indépendant (parseur d'arbre, pas une comparaison d'octets) :

- **structure identique** : 76 335 éléments, 10 648 littéraux, mêmes attributs, même ordre, mêmes textes hors littéral ;
- **485 littéraux changés, 677 substitutions**, tous en `fr`, tous par substitution d'espace ordinaire en U+00A0 ;
- **attribution mesurée** : `text_fr` 5, `desc_fr` 15, `example_fr` 439, `AIF_criticalQuestion` 26 — la somme fait les 485 littéraux changés ; chacun se lit dans une cellule du CSV converti (l'ancien littéral vaut la cellule de base, le nouveau la cellule convertie). Les cinq autres colonnes converties n'entrent pas dans l'OWL ;
- **anomalies : 0**.

Le pin des instantanés passe (4 tests, `OK`) : `docs/ontology/v1.0.0/` et `v2.0.0/` sont des instantanés figés, ils ne suivent pas.

### 3. La carte mentale française

Régénérée par `--regen-fallacy-mindmap-nodes` (sans FreeMind : l'outil réinjecte les attributs des nœuds depuis le CSV et réécrit les titres périmés, cf. #2636). **Six fichiers modifiés, tous en `fr`** ; les sept autres langues sont inchangées :

| fichier | lignes | substitutions |
|---|---:|---:|
| `Argumentum_Fallacies_MindMap_cards_fr.content.svg` | 455 | 651 |
| `Fallacies_cards_fr.html` | 455 | 651 |
| `Fallacies_fr.content.svg` | 455 | 651 |
| `Fallacies_fr.html` | 455 | 651 |
| `Argumentum_Fallacies_MindMap_cards_fr.links.svg` | 5 | 9 |
| `Fallacies_fr.links.svg` | 5 | 9 |

Les 651 sont les 9 substitutions de `text_fr` (dans les titres `<text>`) et les 642 de `desc_fr` + `example_fr` (dans les attributs `description` et `example` : l'espace insécable y est écrite `&#160;` dans le HTML que porte l'attribut, donc `&amp;#160;` dans les octets du fichier).

Le delta a été **classé ligne par ligne** : 455 lignes changent dans chaque fichier — 450 lignes d'attribut et 5 lignes de titre — et chaque différence est une substitution d'espace ordinaire par l'espace insécable, rien d'autre. Sur chacune des 455 lignes, les attributs autres que `description` et `example` sont **identiques** à ceux de la base : **aucun écart de géométrie** (`transform`, `clipPath`, `x2=`, `y2=`, `viewBox`, `<path>`, `<rect>`, `<line>`).

Comparaison attribut par attribut avec le CSV, sur les 1 408 nœuds `class="node"` : **1 408 / 1 408** `description` et `example` égaux après régénération, dans les deux cartes ; avant régénération, 15 `description` et 439 `example` différaient — exactement les cellules converties, aucun autre retard.

Les wrappers `_ext.html`, qui référencent le SVG par `data=` sans l'inliner, ne sont pas touchés ; le contrôle de fraîcheur des wrappers rend `wrappers=34 identical=34 drifted=0` (exit 0).

Le sous-ensemble de rendu que la CI rejoue pour ce job — `dotnet test …VisualTests.csproj --filter "FullyQualifiedName~MindmapWrapper"` (Chromium, wrappers et `.content.svg` rendus) — a été **rejoué localement sur l'arbre régénéré** : **144 tests, 144 réussis, 0 échec, 18 min 23 s**, exit 0. Le rendu des six fichiers `fr` modifiés par ce grain est donc vu par un navigateur, pas seulement par une comparaison d'octets.

### 4. L'export 2sxc des Sophismes

Régénéré par l'exporteur lui-même (harnais de test temporaire, retiré avant commit — cf. « Ce qui n'a pas été vérifié »). Taille 6 214 504 → **6 215 155 octets**.

Vérification par un oracle XML indépendant :

- **11 264 entités**, clés identiques (Guid, langue, pk, ordre) ;
- **459 champs de prose changés, 651 substitutions**, tous par substitution d'espace ordinaire en U+00A0 ;
- **attribution mesurée** : `Name` 5 ← `text_fr`, `Description` 15 ← `desc_fr`, `Example` 439 ← `example_fr` ; les six autres colonnes converties ne sont pas exportées ;
- **anomalies : 0**.

## Les témoins d'idempotence

Avant de régénérer quoi que ce soit, deux témoins ont établi que les outils ne produisent pas, sur ce poste, d'écart qui n'est pas le nôtre :

- `--generate-owl` sur le **CSV de base** reproduit **à l'octet** les deux ontologies committées (Sophismes 6 010 303 o, Vertus 1 087 688 o) : l'OWL committé était donc déjà à jour, et le retard qu'il accuse après conversion est **exactement** l'effet de ce grain (0 pré-existant) ;
- `--regen-fallacy-mindmap-nodes` sur le **CSV de base** laisse l'arbre **byte-identique à HEAD** (empreinte de l'index des cartes identique avant et après) : la carte mentale committée était elle aussi à jour.

Pour l'export 2sxc, le même raisonnement vaut par le delta : 459 champs changés pour 651 substitutions, et ces 459 champs sont exactement les champs des cellules converties — aucun autre écart, donc aucun retard préexistant.

## Le banc

`tools/test_134-p24-150-espaces-insecables.py` est étendu aux Sophismes : le CSV réel et ses neuf colonnes entrent dans la batterie (six contrôles par CSV réel, plus un contrôle par colonne).

Le premier passage a rendu **un rouge** : le témoin « une U+00A0 entre deux mots est nommée mal placée » remplaçait **toutes** les espaces du fichier, en-tête compris. Sur les Sophismes, une colonne s'appelle `exemple politique` : son nom disparaissait de la copie, et l'outil répondait `code 2 — colonne absente de l'en-tête`, ce qui mesurait un refus et non une détection. Le témoin conserve désormais l'en-tête octet pour octet.

Le témoin corrigé a été vérifié des deux côtés :

- **outil sain** : le contrôle passe sur les quatre CSV réels (le témoin muté d'en-tête rend `code 2` sur les Sophismes — c'est bien lui qui était fautif) ;
- **inversion** : sous chacun des trois mutants qui cessent de nommer une U+00A0 mal placée (`check-sans-ecart-nbsp`, `nbsp-mal-place-tout-conforme`, `nbsp-mal-place-vide`), le contrôle rend rouge sur les quatre CSV réels — **12 témoins rouges sur 12**.

Bilan du banc, périmètre plein : **117 contrôles, 0 rouge, 39 mutants joués, 0 survivant**, en **372 s** (mesuré : le banc lancé seul sur le poste, chronométré par `perf_counter`, de 06:33:53Z à 06:40:05Z). Les 15 contrôles ajoutés par rapport à `master` (102) sont les six du CSV des Sophismes et les neuf contrôles par colonne.

**Le témoin inverse du périmètre** : le même contrôle permanent, sur le **CSV de base** (non converti), rend `code 1` et nomme **762 écarts** ; sur le CSV converti, il rend `code 0` (`CONFORME`). Le contrôle voit donc ce qu'il annonce.

**L'angle mort que ce grain ferme** : sur `master`, ni le banc ni le job de la CI ne nommaient les Sophismes (mesuré : 0 occurrence de « Sophismes » dans `tools/test_134-p24-150-espaces-insecables.py` à `6493571b`, 0 occurrence de `Argumentum Fallacies - Taxonomy.csv` dans le job `p24-150-espaces-insecables`). Le CSV des Sophismes était donc hors du contrôle permanent, et les deux CSV de Vertus ne l'étaient qu'en partie.

## Le job de la CI

Le job `p24-150-espaces-insecables` (`.github/workflows/python-tools-tests.yml`) est étendu :

- le **contrôle permanent** gagne la ligne des Sophismes, avec les neuf colonnes ;
- le **plancher** du bilan passe de 102 à **117** contrôles (le plancher suit le banc ; les quinze contrôles des Sophismes ne peuvent pas être retirés sans rougir) ;
- le `timeout-minutes` passe de 5 à **15** (le banc lit maintenant un CSV de 4,2 Mo : le temps de lecture est multiplié par le nombre de colonnes citées) — le banc seul y mesure **372 s** sur le poste, soit une marge de 2,4 sur le plafond de 900 s ; **la durée de ce banc étendu sur le runner n'est pas mesurée** ;
- les commentaires du job nomment les trois fiches et le compte mesuré.

Contrôle du workflow : `tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml` → `VERT` (exit 0). Rejeu local de la ligne de contrôle permanent ajoutée : `CONFORME` (exit 0).

## Ce qui reste en retard après ce grain

Un balayage de rappel indépendant (`git grep` sur l'arbre `6493571b`, 26 morceaux de cellules pris dans les neuf colonnes) liste **58 fichiers** qui portent encore la forme non corrigée. Ils ne se valent pas :

| catégorie | porteurs | état |
|---|---|---|
| **archives et référence imprimée** (lecture seule) | `Cards/Fallacies/Archive/**`, `Cards/Memo/Archive/2022/**`, `Generation/CardPen/examples/**` | figés par convention ; ne suivent pas, et ne doivent pas suivre |
| **instantanés figés** | `docs/ontology/v1.0.0/argumentum.owl`, `docs/ontology/v2.0.0/argumentum.owl` | versionnés par l'OWL ; le pin les vérifie (4 tests, `OK`) |
| **relevés datés** | `docs/corpus/458-*.md` | documentation d'une mesure passée ; la corriger fausserait le relevé |
| **jeux de cartes et du Mémo récoltés** | `Cards/Fallacies/Argumentum_Fallacies_Face{,_2,_3,_Web}_fr.json`, `Cards/Memo/Argumentum_Memo_{Back,Face}_fr.json` | **en retard** : 25 cellules encore à l'ancienne forme par fichier (mesure : cellule entière lisible dans le fichier ; `example_fr` 15, `Remarques` 2, `exemple politique` 7, `proverbe` 1). Ces fichiers sont produits par une régénération des cartes, qui demande le poste de maintenance (CardPen local, Chromium) : hors de portée d'un poste d'agent. Même limite que les grains Règles et Vertus. |
| **page de site** | `docs/site/ontologie_fr.html` | **en retard** : 16 cellules (`text_fr` 2, `desc_fr` 14). C'est la source de la page posée en préprod (#1786) ; la toucher agirait sur le contenu du site, qui n'est pas de mon ressort. **À re-poser par le propriétaire du site après fusion.** |
| **copies historiques du CSV** | `Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/Argumentum Fallacies - Taxonomy.csv`, `…/Data/Mindmap/Argumentum Fallacies - Taxonomy.csv` | dans chacune, 42 des 548 anciennes cellules converties (celles de 20 caractères et plus) se lisent telles quelles. Ce sont des copies déplacées avec les outils (dernier commit `6ff47bf6`, « Relocated Generation Tools »). **La copie `Data/Mindmap` est un autre fichier, plus ancien** : 1 023 lignes contre 1 408, en-tête différent (`latin1` y devient `latin`, `Lxen145` et `link_en` sont inversées, des colonnes `ru` sont décalées) ; ce n'est pas la source des cartes mentales committées. Elle est nommée par la valeur par défaut de `FallacyDocumentConfigBase.DataSet` (`..\..\..\Data\Mindmap\Argumentum Fallacies - Taxonomy.csv`), mais les **trois configurations qui en dérivent** (deux de carte mentale, une d'OWL) **surchargent toutes `DataSet` par `KnownDataSets.FallaciesTaxonomy`** (mesuré : 486 fichiers `.cs` parcourus sous `Generation/`, 3 instanciations, 3 surcharges, 0 instanciation directe de la classe de base) : le chemin par défaut n'est donc pas celui que lit le pipeline. La copie `Data/Dnn2sxc` n'est citée par aucun code. Hors périmètre de ce grain : signalé comme constat au propriétaire des outils de génération, sans modification. |

Reste aussi hors de portée de ce poste, et nommé ici : **`Fallacies_fr.svg`** (le SVG au trait, export FreeMind — FreeMind est absent de ce poste, cf. le relevé de l'équipe) et les vignettes (PNG en base64). Le PDF et les cartes `fr` n'ont pas été régénérés.

## Mesures (reproductibles)

Toutes mesurées le 26/12/2026 depuis la racine du dépôt, sur le poste `myia-po-2024` (Windows, Python 3.13.16, .NET 9), base `6493571b`.

| Mesure | Valeur | Nature | Commande |
|---|---|---|---|
| substitutions | 762 dans 552 cellules, code 0 | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py prove --before "6493571b:Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv" --after "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv" --column text_fr --column desc_fr --column example_fr --column nom_vulgarisé --column Remarques --column latin1 --column "exemple politique" --column proverbe --column AIF_criticalQuestion` |
| conformité (contrôle permanent) | `CONFORME`, code 0 | mesuré | la même commande avec `check` au lieu de `prove` |
| contrôle permanent sur la base | `code 1`, 762 écarts nommés | mesuré | `check --file <copie de la base>` |
| lignes de `git diff` | 509 / 509 | mesuré | `git diff --numstat -- "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"` |
| comptage indépendant | 552 cellules, 762 substitutions, 0 anomalie, 0 hors périmètre | mesuré | lecteur `csv` de la bibliothèque standard, hors de l'outil |
| inventaire après conversion | `mal=0` dans les neuf colonnes ; `example_pt` 3+3, `example_ar` 1+1, `AIF_imitatedScheme` 1 hors périmètre | mesuré | `scan` de l'outil sur le fichier converti |
| banc généralisé | `BANC: PASS (117 controles, 0 rouges, 39 mutants joues, 0 survivants)` | mesuré | `python -X utf8 -I tools/test_134-p24-150-espaces-insecables.py` |
| durée du banc, lancé seul | 372 s (de 06:33:53Z à 06:40:05Z) | mesuré | banc chronométré par `perf_counter`, poste au repos |
| inversion du témoin corrigé | 12 témoins rouges sur 12 (3 mutants × 4 CSV réels) | mesuré | banc rejoué sous `check-sans-ecart-nbsp`, `nbsp-mal-place-tout-conforme`, `nbsp-mal-place-vide` |
| suite xUnit Debug, entière | 0 échec, 5 147 réussites, 6 ignorées, 5 153 tests (2 min 42 s) | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj` |
| les huit rouges sans correction | 8 rouges sur 5 153 | mesuré | même suite sur l'arbre « CSV seul » (avant régénération) |
| OWL, structure | 76 335 éléments et 10 648 littéraux identiques ; 485 littéraux changés, 677 substitutions, 0 anomalie | mesuré | oracle XML : `structure identique`, `Literals changes : 485`, `substitutions : 677`, `ANOMALIES : 0` |
| OWL, attribution | `text_fr` 5, `desc_fr` 15, `example_fr` 439, `AIF_criticalQuestion` 26 | mesuré | même oracle, colonne attribuée par égalité de valeur |
| OWL, Witness d'idempotence | `cmp` exit 0 sur les deux ontologies régénérées depuis le CSV de base | mesuré | `--generate-owl` sur le CSV de base, puis `cmp` avec les fichiers committés |
| carte mentale FR | 6 fichiers, 651 + 651 + 651 + 651 + 9 + 9 substitutions, 0 anomalie ; 1 408/1 408 attributs `description` et `example` égaux au CSV | mesuré | `--regen-fallacy-mindmap-nodes`, puis comparaison attribut par attribut avec le CSV |
| carte mentale, witness d'idempotence | arbre byte-identique à HEAD après régénération depuis le CSV de base | mesuré | `--regen-fallacy-mindmap-nodes` sur le CSV de base, puis empreinte de l'index |
| fraîcheur des wrappers | `wrappers=34 identical=34 drifted=0`, exit 0 | mesuré | `python -X utf8 -I tools/2654-rewrap-mindmap-wrappers.py` |
| rendu des wrappers et des `.content.svg` (Chromium) | 144 tests, 144 réussis, 0 échec, 18 min 23 s, exit 0 | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.VisualTests/Argumentum.AssetConverter.VisualTests.csproj -c Debug --filter "FullyQualifiedName~MindmapWrapper"` |
| export 2sxc | 11 264 entités, 459 champs changés, 651 substitutions, 0 anomalie | mesuré | oracle XML (Guid, langue, pk, champs de prose) |
| contrat d'octets des CSV | 26 tests, `OK` | mesuré | `python -X utf8 -I tools/test_dataset-byte-contract.py` |
| contrat d'index des fiches | 10 tests, `OK` | mesuré | `python -X utf8 -I tools/test_docs-index-contract.py` |
| suite #1460 | 8 tests, `OK` | mesuré | `python -X utf8 -I tools/test_1460-structure-charpente-pilot.py` |
| round-trip i18n | `ROUND-TRIP DoD PASS` | mesuré | `python -X utf8 -I tools/dnn_i18n/test_roundtrip.py` |
| garde #458 | 23 tests, `OK` | mesuré | `python -X utf8 -I tools/test_458-eav-export-guards.py` |
| pin des instantanés OWL | 4 tests, `OK` | mesuré | `python -X utf8 -I tools/test_133-owl-snapshot-pin.py` |
| page d'index OWL | `identique : 7364 octets`, exit 0 | mesuré | `python -X utf8 -I tools/133-ontology-index-page.py --check` |
| contrat du job | `check : VERT`, exit 0 | mesuré | `python -X utf8 -I tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml` |

## Ce qui n'a pas été vérifié

- **Le rendu.** Aucune régénération de cartes ni de PDF `fr` : l'effet de l'insécable sur les cartes et les PDF des Sophismes n'a pas été contrôlé visuellement. Ont été régénérés, parce que des checks requis rougissaient sans eux : l'export 2sxc, l'ontologie OWL, la carte mentale FR et la garde des gloses. La régénération des cartes/PDF `fr` reste à prévoir, comme pour #2702, #2717 et #2718.
- **Les jeux de cartes et du Mémo** (`Cards/Fallacies/Argumentum_Fallacies_Face*.json`, `Cards/Memo/*.json`) : ils sont en retard (25 cellules par fichier, mesuré) et le restent : leur production demande le poste de maintenance. Constat mesuré sur les deux autres artefacts : l'export 2sxc n'exporte que `text_fr`, `desc_fr` et `example_fr`, l'OWL n'écrit que `text_fr`, `desc_fr`, `example_fr` et `AIF_criticalQuestion` ; les cinq autres colonnes converties (`nom_vulgarisé`, `Remarques`, `latin1`, `exemple politique`, `proverbe`, soit 67 cellules) n'y ont donc aucun effet, et leur porteur est le jeu de cartes.
- **La page `docs/site/ontologie_fr.html`** : en retard (16 cellules), non touchée (contenu de site).
- **Les suites de la CI.** La suite xUnit Debug entière est rejouée ici, et le sous-ensemble de rendu `behaviour` l'est aussi (144 tests, 144 réussis, exit 0). Restent non mesurés : `build (Release)` et la garde de taille des blobs. La durée du job étendu n'est pas mesurée sur le runner (le plancher de 117 contrôles est posé sur le compte mesuré, pas sur une durée).
- **Le `Fallacies_fr.svg`** (export FreeMind, trait) et les vignettes : non redessinés, FreeMind est absent de ce poste.
- **Les sept autres langues** : hors périmètre de l'ordre (français) ; ni relevées ni corrigées.
- **La carte mentale servie.** La pose W2-87 (nuit du 25 au 26/12, `LOT OK`) a figé la carte mentale française servie sur le commit `16368c52`. Après la fusion de ce grain, **la carte mentale servie sera en retard sur le dépôt** : une pose de rattrapage est à demander au propriétaire du site. Le contrôle est sur la cible versionnée, pas sur la cible servie.
- **La publication de l'OWL** (#133) et le smoke test associé : hors grain.
- **La resynchronisation GSheet** : pas faite (hors grain).
- **L'outil `tools/133-owl-regen-delta.py`** : il vise l'OWL des **Vertus** (`CSV_REL` = le CSV des Vertus) ; il ne s'applique pas à l'OWL des Sophismes. L'oracle utilisé ici est un parseur d'arbre écrit pour ce grain, avec une attribution mesurée colonne par colonne.

## Liens

- Ordre et méthode : #134 (P24-150), #2702 (P24-149), #2717 (Règles), #2718 (Vertus).
- Outil (inchangé) et banc (étendu) : [`tools/134-p24-150-espaces-insecables.py`](../../tools/134-p24-150-espaces-insecables.py), [`tools/test_134-p24-150-espaces-insecables.py`](../../tools/test_134-p24-150-espaces-insecables.py).
- Fiches précédentes : [`134-p24-150-espaces-insecables-2026-12-24.md`](134-p24-150-espaces-insecables-2026-12-24.md) (Règles), [`134-p24-150-vertus-espaces-insecables-2026-12-24.md`](134-p24-150-vertus-espaces-insecables-2026-12-24.md) (Vertus).
- Ce grain est le troisième de la série : #2724 (ordre d'ai-01, point 12).
