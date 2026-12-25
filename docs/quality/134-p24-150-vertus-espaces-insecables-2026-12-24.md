# #134 — P24-150 : en français, l'espace devant les signes doubles devient insécable (le CSV des Vertus)

**Date :** 2026-12-24 · **Lane :** `myia-po-2024:Argumentum` · **Grain :** issue #134, P24-150 (pool #458)
· **Méthode :** celle de #2702 (P24-149) et de #2717 (Règles) — « l'espace change, aucun mot ne bouge, et le contrôle le prouve »

Cette demande prolonge #2717 (Règles) au CSV des Vertus. Elle a suivi la correction de #2717 par une
**fusion** (`c8c32645`, après `6bff3b46`), jamais par un rebasage suivi d'un push forcé, pour réutiliser
l'outil et le banc génériques qui y sont livrés et éviter un conflit sur le fichier de l'outil ; depuis,
`master` a été **fusionné dans la branche** (commit de fusion `a92681de`, 25/12 05:24Z), lui aussi sans
rebasage ni poussée forcée : **la base de cette demande est `master`**, et les checks `pull_request`
tournent enfin sur elle. Le job y porte l'identifiant `p24-150-espaces-insecables` (celui que #2717 avait
d'abord, `134-…`, n'est pas accepté par GitHub Actions). Ici changent le CSV des Vertus, son export 2sxc,
le banc (cas réel des Vertus, puis durcissement multi-colonnes) et le pas de contrôle du job CI.

## Ce que change

Dans les trois colonnes `*_fr` de prose du CSV des Vertus (`title_fr`, `description_fr`, `remark_fr`),
l'espace ordinaire qui **précède un signe double** (`?`, `!`, `:`, `;`, `»`) et celle qui **suit un
guillemet ouvrant** (`«`) devient U+00A0 (espace insécable). Rien d'autre ne bouge : ni mot, ni
ponctuation, ni BOM, ni fin de ligne.

| Fichier | Espaces converties | Cellules | `git diff --numstat` | Octets |
|---|---:|---:|---|---|
| `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv` | 299 | 133 | 115 / 115 | 931 520 → 931 819 |

Répartition mesurée (`scan`) : `title_fr` 8 (8 devant `:`), `description_fr` 12 (10 devant `:`, 2
devant `;`), `remark_fr` 279 (95 devant `:`, 72 devant `;`, 56 devant `»`, 56 après `«`). Les quatre
autres colonnes `*_fr` (`family_fr`, `subfamily_fr`, `subsubfamily_fr`, `link_fr`) sont à zéro : les
noms de famille ne portent pas de signe double précédé d'une espace. 0 U+00A0 présente avant la
conversion, 0 U+202F, 0 U+2009 (mesuré).

Les 299 espaces tiennent sur 115 lignes physiques de `git diff` pour 133 cellules : le fichier porte
des cellules multi-lignes (CRLF 224, LF nus 0, CR nus 0 ; 224 lignes physiques, 223 rangées de
données + en-tête), et plusieurs cellules converties tombent parfois sur une même ligne physique.

**Le relevé de l'ordre, re-mesuré.** L'ordre P24-150 annonçait « Vertus 243 (relevé d'ai-01 du 23/12,
à re-mesurer) ». Re-mesuré : **299** espaces à convertir. L'écart tient à la portée du relevé : 243
comptait les espaces **devant un signe double** seules ; les 56 espaces **après un guillemet ouvrant**
(`«`) de `remark_fr` s'y ajoutent (8 + 12 + 223 = 243 devant, + 56 après = 299). Aucune U+00A0 ne se
trouve hors des trois colonnes visées (mesuré). Les sept autres colonnes de langue sont hors du
périmètre de l'ordre, qui vise le français.

**Constat hors grain : une quatrième colonne de prose française.** `AIF_criticalQuestion` ne porte pas
le suffixe `_fr`. L'ordre P24-150 (« en français, l'espace ordinaire devant les signes doubles devient
insécable », « une PR par CSV ») **ne nomme aucune colonne** : le périmètre retenu ici est celui des
trois colonnes `*_fr` de prose du CSV des Vertus, les quatre autres (`family_fr`, `subfamily_fr`,
`subsubfamily_fr`, `link_fr`) restant à zéro. `AIF_criticalQuestion` est elle aussi de la prose
française — re-mesuré le 25/12 par `scan` : **222 cellules, 222 espaces ordinaires devant `?`**, 0
U+00A0 déjà présente ; toutes les autres colonnes non `*_fr` du fichier (les autres `AIF_*`, `card`,
`KIDZ`, `path`, `update`, `locked`) sont à zéro. Elle attend son propre grain, **P24-159** (numéro donné
par ai-01 le 25/12 ; ordre P24-150, « une PR par CSV » ; le compte et la commande de rejeu sont au
tableau des mesures, et le commentaire du pas CI de contrôle permanent nomme la colonne laissée
dehors) : l'ajouter ici élargirait la demande au-delà du périmètre que ce grain mesure et prouve.

**Fait par P24-159** — fiche [`134-p24-159-vertus-question-critique-2026-12-25.md`](134-p24-159-vertus-question-critique-2026-12-25.md)
(222 substitutions ; l'ontologie des Vertus régénérée ; l'export 2sxc inchangé, gardé par #2730) :
le pas de contrôle permanent du job nomme désormais la colonne.

## La preuve : l'espace change, aucun mot ne bouge

L'outil `tools/134-p24-150-espaces-insecables.py` est celui de #2717, **inchangé** : il est générique
(les colonnes sont un paramètre). Seul le banc `tools/test_134-p24-150-espaces-insecables.py` est
étendu : la boucle « CSV réels du checkout » prend désormais la liste des colonnes françaises de chaque
fichier (`Text` pour les deux CSV de Règles ; `title_fr`, `description_fr`, `remark_fr` pour les
Vertus), et un troisième cas réel joue sur le CSV des Vertus, en lecture seule.

`prove` aligne le CSV corrigé avec le blob d'origine, caractère par caractère : **299 substitutions
U+0020 → U+00A0 dans 133 cellules, aucun autre caractère ne diffère**, BOM inchangé, fins de ligne
inchangées. Le banc porte un témoin portable sans historique git : en CI, `HEAD:` aligne deux fichiers
identiques (0 substitution), la non-vacuité vient du témoin qui aligne le fichier réel avec sa copie où
toute U+00A0 est ramenée à U+0020 et exige exactement 299 substitutions.

## Le banc généralisé, puis durci

`BANC: PASS (101 controles, 0 rouges, 39 mutants joues, 0 survivants)` (mesuré le 25/12, 58 s sous
Windows), en deux temps.

**Généralisé aux Vertus (+5 contrôles).** Le cas réel des Vertus ajoute un `check` CONFORME, un `prove`
par la forme `ref:chemin`, un `prove` par le témoin sans U+00A0 (exactement 299 substitutions), un
`check` qui nomme les espaces ordinaires sur la copie sans U+00A0, un `check` qui nomme une U+00A0 mal
placée sur la copie où toutes les espaces sont insécables.

**Durci après la relecture de #2718 (+17 contrôles de batterie, +3 mutants).** Le banc ne portait
aucune fixture à plusieurs colonnes : trois mutants « ignore la dernière colonne dès que la requête en
porte deux ou plus » (`scan`, `apply`, `check`) y survivaient. Mesuré contre le banc d'avant
(`c8c32645`) : **3 survivants, 0 contrôle rouge**. Désormais :

- deux fixtures à deux colonnes, le défaut dans la **première** (F1) ou la **dernière** (F2) : `check`
  nomme 1 puis 4 écarts, tous rattachés à leur colonne, l'ordre des colonnes ne change pas le compte,
  la première colonne de F2 seule est conforme ; `apply` convertit 1 puis 4 espaces et le fichier relu
  est conforme ; `scan` rend une ligne par colonne, total 4 ;
- le **nombre exact** d'écarts sur la copie sans U+00A0 de chaque CSV réel, recompté **hors de l'outil**
  par le lecteur `csv` de la bibliothèque standard : 15 (deck), 8 (P&P), 299 (Vertus) ;
- un **témoin par colonne**, mesuré à part pour que la limite d'affichage de 200 lignes ne tronque
  aucun compte : `Text` 15 (deck), `Text` 8 (P&P), `title_fr` 8, `description_fr` 12, `remark_fr` 279.

Chacun des trois mutants rougit par deux contrôles nommés, tous verts chez l'outil sain : `apply` rend
`TOTAL : 0 espace(s) converti(s)` et `RIEN A ECRIRE` sur F2 ; `check` rend `CONFORME` sur F2 et
annonce 20 écarts sur la copie des Vertus au lieu de 299 (`remark_fr` n'est plus lu : mesuré) ; `scan`
rend une seule ligne et `TOTAL a convertir : 0`. Les planchers du job CI sont relevés en conséquence
(au moins 96 contrôles, au moins 39 mutants joués, exactement 0 rouge et 0 survivant).

## Le job rejoué avec l'invocation du runner

Les trois blocs `run:` du job `p24-150-espaces-insecables` sont rejoués depuis la racine du dépôt avec
les drapeaux que GitHub Actions utilise sur Linux (documentation GitHub, section `shell`) : `bash -e {0}`
par défaut, `bash --noprofile --norc -eo pipefail {0}` pour le pas `shell: bash`. Les trois pas rendent
**0**. Le pas du bilan est ensuite mis en défaut sept fois, sur un journal synthétique : 95 contrôles →
**1**, 96 → 0, 38 mutants joués → **1**, 39 → 0, un rouge → **1**, un survivant → **1**, pas de ligne de
bilan → **1**.

*Le drapeau compte.* Sans `-e`, un `test` qui échoue n'arrête pas le pas : le code de sortie rendu est
celui de la dernière commande, et un plancher ne mord plus — un rejeu qui ne reproduit pas les
drapeaux du runner ne mesure pas le runner.

## Le seul rouge du run : une rangée d'index écrite à la main

Le run `51706168287` compte un job rouge, et ce n'est pas le banc : `Sorted insertion contract
(#458 P24-97)` rendait `index : slot f7 faux pour 134-p24-150-vertus-espaces-insecables-2026-12-24.md
(attendu 37)`. La rangée de cette fiche dans `docs/quality/README.md` avait été écrite à la main, avec
pour slot le successeur de celui de la fiche des Règles ; or le slot est les deux premiers chiffres
hexadécimaux du SHA-256 du nom du fichier — `37` ici — et le rang de la rangée en découle. La rangée est
retirée puis reposée par l'outil officiel (`python -I tools/458-p24-97-insert.py index-row …`), qui
calcule l'un et l'autre ; son texte est inchangé, et `git diff --numstat` rend 1 / 1.

**Leçon.** Une rangée d'index ne s'écrit jamais à la main : l'outil la pose, et
`python -X utf8 -I tools/test_458-p24-97-insert.py` (le job CI, 12 tests) se rejoue avant toute poussée
qui touche un index. Sur une demande empilée, aucun événement `pull_request` ne le fait à la place de
l'auteur : le défaut est resté invisible jusqu'au run `workflow_dispatch`.

## L'export 2sxc des Vertus suit le CSV

`Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/2sxcContentExport_Argumentum_Virtues_0.0.1.xml`
est régénéré par l'exporteur lui-même (`Dnn2sxcConfig.Apply()` → `Dnn2sxcTaxonomyExporter.Export`,
config Virtus seule) depuis le CSV corrigé : 1 162 776 octets (1 162 477 avant, +299 = les 299
insécables, 2 octets chacune en UTF-8), 299 U+00A0 (0 avant), 223 rangées × 8 cultures × 3 champs =
5 352 cellules.

Comparaison cellule par cellule (Guid + langue + champ) :

- contre une régénération du **même exporteur** depuis le CSV **non corrigé** : **133 cellules, toutes
  fr-FR, toutes espace → insécable, 0 autre différence** — exactement l'effet du grain ;
- contre le fichier **versionné** : 0 différence avec une régénération depuis le CSV non corrigé.

**Pas de resynchronisation hors grain.** Contrairement aux Règles (#2717, où 30 cellules traduites
étaient en retard), l'artefact committé des Vertus était déjà égal octet pour octet à une régénération
depuis le CSV de la base : la régénération ne porte **que** les 299 insécables, rien d'autre. Le trou de
garde noté sur les Règles (aucun fait ne compare l'artefact committé des Vertus à une régénération, les
six faits de `Dnn2sxcVirtuesExportContractTests` régénèrent en temporaire) reste entier : il est un
constat, pas un objet de cette demande ; ici la régénération n'a rien resynchronisé, le trou n'a rien
masqué.

## Aucune épingle sha256 ne porte le français

Les gardes C# des Vertus qui épinglent des cellules par sha256 visent les colonnes **non françaises** :
`VirtuesFaithfulnessG10GuardTests` (28 épingles, colonnes en/ru/pt/es/ar/fa), `VirtuesG19GuardTests`
(6 épingles, `description_ru/pt`, `remark_ru/pt/es/ar`), `VirtuesFinalPeriodsG11GuardTests` (épingles
`description_<lang>`, anglais exclu). Aucune ne lit une cellule `*_fr` : la conversion du français ne
déplace aucune épingle. Vérifié par la suite xUnit entière (tableau ci-dessous).

## Deux artefacts dérivés suivent le CSV

Contrairement aux Règles, les Vertus ont une ontologie OWL et une carte mentale committées, qui portent
les étiquettes françaises. La conversion les fait rougir dans les deux jobs de `build` (requis) :
`OwlIriRegistryCorrespondenceTests.Virtues_EachPinnedFragmentCarriesItsRowLabels` (le `prefLabel` fr est
comparé strictement à `title_fr`) et `MindmapCardLabelSubstringContractTests.VirtueMap_…fr` (l'étiquette
d'un nœud doit être la cellule `title_fr`, égalité ordinale). Sur la base `0b3d28b5`, les deux passent ;
c'est bien ce grain qui les fait rougir (mesuré : 9/9 avant, 2 échecs sans régénération, 9/9 après).

1. **L'ontologie des Vertus** est régénérée par l'exporteur lui-même : `dotnet run -- --generate-owl`
   (mode `OwlGenerator`), la sortie `Target/fr/Ontology/argumentum_virtues.owl` copiée telle quelle sur
   `docs/ontology/argumentum_virtues.owl`. Delta contre l'artefact versionné : **20 lignes** (10 paires),
   toutes espace → insécable devant `:` ou `;` dans un `Literal xml:lang="fr"` (8 `prefLabel` de titre +
   12 de description ; les `remark_fr` n'entrent pas dans l'OWL). Taille 1 087 446 → 1 087 466 octets.
   L'OWL des **Sophismes** est régénéré dans la même passe et reste **inchangé** (son CSV n'est pas touché
   ici — mesuré par `diff -q`). La page `docs/ontology/index.html` est re-dérivée
   (`tools/133-ontology-index-page.py`, taille + sha256) ; `--check` exit 0 ; snapshot pin 4/4.
2. **La carte mentale FR des Vertus** est corrigée chirurgicalement, **sans FreeMind** : les 8 seuls
   titres porteurs d'une insécable (pk 96 à 103, « Inférence : … ») sont réécrits dans
   `Argumentum_Virtues_MindMap_fr.content.svg`, son jumeau `.links.svg` et le wrapper inliné
   `Argumentation_Virtues_fr.html` — substitution espace → insécable sur le seul contenu des `<text>`,
   8 occurrences par fichier (24 / 24 au `git diff`). U+00A0 a la même avance de glyphe que U+0020 dans la
   police de la carte : la **géométrie est intacte** (mesuré : aucune ligne `clipPath`, `transform`,
   `<line>` ou `x2=` ne change dans le diff). Le wrapper `_ext` n'inline pas le SVG (il le référence par
   `data=…content.svg`, 0 titre en inline) : il suit sans retouche. Gardes rejouées : contrat d'étiquettes
   9/9, fraîcheur des wrappers 17/17.

**Constat hors grain (re-dérivation des titres).** La réécriture du texte d'un titre périmé sans FreeMind
n'existe pas sur `master` : `VirtueMindMapDocumentConfig.UpdateSvgMatch` (l. 706) ne pose que les
attributs, jamais le `<text>`. #2636 ajoute cette re-dérivation pour les **Sophismes** seulement (fusionnée
le 25/12, `5bf9a6b1`) ; les Vertus attendent leur grain (P23-105). Ici, la substitution chirurgicale
suffit parce que la correction ne change **ni la longueur ni la largeur** des 8 titres : elle ne re-dérive
rien, elle aligne un caractère. Une future correction qui changerait la longueur d'un titre demanderait le
grain de re-dérivation.

## Mesures (reproductibles)

Mesurées le 24/12/2026 depuis la racine du dépôt (Windows, Python 3.13.16, .NET 9), base `095608f3`
(tête de #2717, elle-même sur `origin/master` `0b3d28b5`), sauf les lignes datées du 25/12 (base
`c8c32645`, la fusion de la branche corrigée de #2717, puis `a92681de`, la fusion de `master` dans la
branche). `0b3d28b5` est un ancêtre de `master` : la preuve par le blob d'origine se rejoue telle quelle.

| Mesure | Valeur | Nature | Commande |
|---|---|---|---|
| substitutions | 299 dans 133 cellules, code 0 | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py prove --before "0b3d28b5:Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --after "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column title_fr --column description_fr --column remark_fr` |
| conformité (contrôle permanent) | `CONFORME`, code 0 | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py check --file "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column title_fr --column description_fr --column remark_fr` |
| lignes de `git diff` | 115 / 115 ; chaque ligne remplacée ne diffère que par U+0020 → U+00A0 | mesuré | `git diff --numstat -- "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"` |
| hors grain, `AIF_criticalQuestion` | 222 cellules, 222 espaces ordinaires devant `?`, 0 U+00A0 ; toutes les autres colonnes non `*_fr` du fichier sont à zéro | mesuré (25/12) | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py scan --file "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column AIF_criticalQuestion --column AIF_skosDirectRef --column AIF_skosExceptionRef --column AIF_skosOther --column AIF_skosMappingType --column AIF_attackType --column AIF_attackedNode --column card --column KIDZ --column path --column update --column locked` |
| banc généralisé et durci | `BANC: PASS (101 controles, 0 rouges, 39 mutants joues, 0 survivants)`, 58 s | mesuré (25/12) | `python -X utf8 -I tools/test_134-p24-150-espaces-insecables.py` ; la ligne de chaque mutant porte le libellé du contrôle qui le tue |
| témoin inverse du durcissement | les 3 mutants « dernière colonne ignorée » survivent au banc de `c8c32645` (0 contrôle rouge chez le mutant) | mesuré (25/12) | le banc de `c8c32645` est lu par `git show c8c32645:tools/test_134-p24-150-espaces-insecables.py` et exécuté comme module avec le chemin du vrai banc ; les trois mutants du banc nouveau sont joués contre sa batterie (44 contrôles, 0 rouge chez le sain) |
| compte du mutant `check` sur la copie des Vertus | 20 écarts annoncés (outil sain : 299) | mesuré (25/12) | `check --file <copie sans U+00A0> --column title_fr --column description_fr --column remark_fr`, sur la copie en mémoire de l'outil muté |
| export 2sxc, effet du grain | 133 cellules fr-FR, toutes espace → insécable, 0 autre différence | mesuré | comparaison cellule par cellule (Guid+langue+champ) entre deux régénérations de l'exporteur, CSV corrigé contre CSV non corrigé |
| export 2sxc, retard préexistant | 0 cellule : l'artefact versionné était égal à une régénération depuis le CSV non corrigé | mesuré | même instrument, artefact versionné contre régénération depuis le CSV non corrigé |
| contrat d'octets des CSV | 26 tests, `OK` | mesuré | `python -I tools/test_dataset-byte-contract.py` |
| contrat d'index des fiches | 10 tests, `OK` | mesuré | `python -I tools/test_docs-index-contract.py` |
| suite #1460 | 8 tests, `OK` | mesuré | `python -I tools/test_1460-structure-charpente-pilot.py` |
| round-trip i18n | `ROUND-TRIP DoD PASS` | mesuré | `python -I tools/dnn_i18n/test_roundtrip.py` |
| garde #458 | 23 tests, `OK` | mesuré | `python -I tools/test_458-eav-export-guards.py` |
| nouveau pas CI (check Vertus) | `CONFORME`, code 0 | mesuré | le `run:` ajouté au pas « controle permanent » du job, rejoué sur le poste |
| suite xUnit Debug, entière | 0 échec, 5 108 réussites, 6 ignorées, 5 114 tests (2 min 45 s) | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj` |
| les deux contrats qui rougissaient | 9/9 avant (base), 2 échecs sans régénération, 9/9 après (OWL + carte mentale) | mesuré | `dotnet test … --filter "FullyQualifiedName~VirtueMap_Label_Is_The_Csv_Cell\|FullyQualifiedName~Virtues_EachPinnedFragmentCarriesItsRowLabels"` |
| fraîcheur des wrappers | 17/17 | mesuré | `dotnet test … --filter "FullyQualifiedName~MindmapWrapperFreshness"` |

La suite xUnit Debug entière est rejouée avec le CSV corrigé et les trois artefacts dérivés régénérés
(export 2sxc, OWL, carte mentale FR) : 0 échec. Le harnais de régénération de l'export (un fait xUnit
temporaire, `ZzRegenVirtuesExport`) est retiré avant commit ; l'OWL et la carte mentale sont régénérés
par les points d'entrée du pipeline (`--generate-owl`) et par substitution chirurgicale, sans harnais.

## Les checks `pull_request` de la tête fusionnée (mesurés le 25/12)

`master` est fusionné dans la branche (commit de fusion `a92681de`, 25/12 05:24Z) : la base de la demande
est `master`, et l'événement `pull_request` déclenche les workflows — ce qu'aucune tête empilée n'avait
jamais obtenu. Sur `a92681de`, lu le 25/12 entre 05:59Z et 06:05Z :

| Workflow | Run | Verdict |
|---|---|---|
| Build | [51731510465](https://github.com/ArgumentumGames/Argumentum/actions/runs/51731510465) | success — `build (Debug)` 6 min 6 s, `build (Release)` 6 min 58 s |
| Large blob guard | [51731510694](https://github.com/ArgumentumGames/Argumentum/actions/runs/51731510694) | success, 52 s |
| Mindmap wrapper behaviour | [51731510630](https://github.com/ArgumentumGames/Argumentum/actions/runs/51731510630) | success, 10 min 27 s |
| Python tools - offline tests | [51731511488](https://github.com/ArgumentumGames/Argumentum/actions/runs/51731511488) | success — 53 jobs, 53 verts |

`gh pr checks 2718` y compte **58 contextes, 58 pass**. Le job de ce grain y est vert en 52 s
([job 159921406808](https://github.com/ArgumentumGames/Argumentum/actions/runs/51731511488/job/159921406808)) ;
`Sorted insertion contract` l'est aussi en 24 s (job 159921407031) — le seul rouge de la tête `f59fcff1` est
levé. Ce job avait été mesuré une première fois sur le runner par `workflow_dispatch` (run
[51706168287](https://github.com/ArgumentumGames/Argumentum/actions/runs/51706168287/job/159838983331),
tête `f59fcff1`, 25/12) : **vert**, 47 s — banc 32 s, `BANC: PASS (101 controles, 0 rouges, 39 mutants
joues, 0 survivants)` ; pas de bilan vert aux planchers (96 contrôles, 39 mutants, 0 rouge, 0 survivant) ;
contrôle permanent des trois fichiers `CONFORME`. La simulation sous Windows (section « Le job rejoué avec
l'invocation du runner ») est confirmée par le runner. La tête d'avant (`095608f3`) n'avait fait tourner
aucun job de ce workflow : un identifiant de job invalide rend le workflow inanalysable.

*Avant la fusion* (lu le 25/12 à 02:30Z) : sur `f59fcff1`, la tête portait 51 contextes — 50 jobs du
workflow `Python tools - offline tests` (49 verts, le seul rouge étant la rangée d'index corrigée
ci-dessus) et la revue GitGuardian ; le run relancé sur `1464e1ba`
([51711544598](https://github.com/ArgumentumGames/Argumentum/actions/runs/51711544598), 02:44:16 →
02:48:20Z) rendait 50 jobs verts sur 50. Ces verdicts `workflow_dispatch` ne sont plus la référence.

## Ce qui n'a pas été vérifié

- **Le rendu.** Aucune régénération de cartes ni de PDF lancée (poste d'agent) : l'effet de l'insécable
  sur les cartes et les PDF des Vertus en français n'a pas été contrôlé visuellement. Ont été régénérés,
  parce que deux checks requis rougissaient sans eux : l'export 2sxc, l'ontologie OWL et la carte mentale
  FR (cette dernière par substitution chirurgicale, géométrie intacte). Une régénération de cartes/PDF `fr`
  reste à prévoir, comme pour #2702 et #2717.
- **Les autres configurations.** Seule la suite xUnit Debug est rejouée ici ; la CI exécute aussi Release,
  la garde de taille des blobs et `behaviour` (cartes mentales) — ce dernier ne lit pas le CSV des Vertus
  converti ici (les cartes mentales des Vertus ne sont pas régénérées par ce grain).
- **La suite xUnit entière et les autres suites Python sur la tête fusionnée.** Mesurées **avant** la
  fusion de `master` (tableau « Mesures »). Sur l'arbre fusionné, rejoués à la main : les deux bancs, `check`,
  les deux contrats d'index (12 et 10 tests) et les trois blocs du job. Le reste n'y est couvert que par la
  CI (section précédente).
- **Les sept autres langues.** Hors périmètre de l'ordre (français) : ni relevé, ni correction.
- **Les Sophismes.** Non traités ici : grain séparé, après #2636 (fusionnée le 25/12, ordre d'ai-01).

## Liens

- Ordre et méthode : #134 (P24-150), #2702 (P24-149), #2717 (Règles, dont cette demande est la suite).
- Outil (inchangé) et banc (étendu) : [`tools/134-p24-150-espaces-insecables.py`](../../tools/134-p24-150-espaces-insecables.py),
  [`tools/test_134-p24-150-espaces-insecables.py`](../../tools/test_134-p24-150-espaces-insecables.py).
- Fiche du grain Règles, dont celle-ci est la suite : [`134-p24-150-espaces-insecables-2026-12-24.md`](134-p24-150-espaces-insecables-2026-12-24.md).
