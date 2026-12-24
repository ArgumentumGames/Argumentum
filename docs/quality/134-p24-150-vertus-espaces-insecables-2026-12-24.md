# #134 — P24-150 : en français, l'espace devant les signes doubles devient insécable (le CSV des Vertus)

**Date :** 2026-12-24 · **Lane :** `myia-po-2024:Argumentum` · **Grain :** issue #134, P24-150 (pool #458)
· **Méthode :** celle de #2702 (P24-149) et de #2717 (Règles) — « l'espace change, aucun mot ne bouge, et le contrôle le prouve »

Cette demande prolonge #2717 (Règles) au CSV des Vertus. Elle est basée sur la branche de #2717
(`fix/134-p24-150-regles-espaces-insecables`, tête `095608f3`) pour réutiliser l'outil et le banc
génériques qui y sont livrés, et pour éviter un conflit sur le fichier de l'outil : seuls le CSV des
Vertus, son export 2sxc, le cas réel du banc et le pas de contrôle du job CI changent ici.

## Ce que change

Dans les trois colonnes françaises du CSV des Vertus (`title_fr`, `description_fr`, `remark_fr`),
l'espace ordinaire qui **précède un signe double** (`?`, `!`, `:`, `;`, `»`) et celle qui **suit un
guillemet ouvrant** (`«`) devient U+00A0 (espace insécable). Rien d'autre ne bouge : ni mot, ni
ponctuation, ni BOM, ni fin de ligne.

| Fichier | Espaces converties | Cellules | `git diff --numstat` | Octets |
|---|---:|---:|---|---|
| `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv` | 299 | 133 | 115 / 115 | 931 520 → 931 819 |

Répartition mesurée (`scan`) : `title_fr` 8 (8 devant `:`), `description_fr` 12 (10 devant `:`, 2
devant `;`), `remark_fr` 279 (95 devant `:`, 72 devant `;`, 56 devant `»`, 56 après `«`). Les trois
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

## Le banc généralisé

`BANC: PASS (81 controles, 0 rouges, 36 mutants joues, 0 survivants)` — 5 contrôles de plus que les 76
de #2717 : le cas réel des Vertus ajoute un `check` CONFORME, un `prove` par la forme `ref:chemin`, un
`prove` par le témoin sans U+00A0 (exactement 299 substitutions), un `check` qui nomme les espaces
ordinaires sur la copie sans U+00A0, un `check` qui nomme une U+00A0 mal placée sur la copie où toutes
les espaces sont insécables. Les 36 mutants de #2717 sont rejoués à l'identique, tous tués. Le job CI
épinglant le bilan garde ses **planchers** (au moins 76 contrôles, au moins 36 mutants, exactement 0
rouge et 0 survivant) : 81 ≥ 76, le plancher reste valide sans retouche.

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
attributs, jamais le `<text>`. #2636 ajoute cette re-dérivation pour les **Sophismes** seulement (tête
`5fb6d9de`, non fusionnée) ; les Vertus attendent leur grain (P23-105). Ici, la substitution chirurgicale
suffit parce que la correction ne change **ni la longueur ni la largeur** des 8 titres : elle ne re-dérive
rien, elle aligne un caractère. Une future correction qui changerait la longueur d'un titre demanderait le
grain de re-dérivation.

## Mesures (reproductibles)

Mesurées le 24/12/2026 depuis la racine du dépôt (Windows, Python 3.13.16, .NET 9), base `095608f3`
(tête de #2717, elle-même sur `origin/master` `0b3d28b5`). `0b3d28b5` est un ancêtre de `master` : la
preuve par le blob d'origine se rejoue telle quelle.

| Mesure | Valeur | Nature | Commande |
|---|---|---|---|
| substitutions | 299 dans 133 cellules, code 0 | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py prove --before "0b3d28b5:Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --after "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column title_fr --column description_fr --column remark_fr` |
| conformité (contrôle permanent) | `CONFORME`, code 0 | mesuré | `python -X utf8 -I tools/134-p24-150-espaces-insecables.py check --file "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" --column title_fr --column description_fr --column remark_fr` |
| lignes de `git diff` | 115 / 115 ; chaque ligne remplacée ne diffère que par U+0020 → U+00A0 | mesuré | `git diff --numstat -- "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"` |
| banc généralisé | `BANC: PASS (81 controles, 0 rouges, 36 mutants joues, 0 survivants)` | mesuré | `python -X utf8 -I tools/test_134-p24-150-espaces-insecables.py` |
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

## Ce qui n'a pas été vérifié

- **Le rendu.** Aucune régénération de cartes ni de PDF lancée (poste d'agent) : l'effet de l'insécable
  sur les cartes et les PDF des Vertus en français n'a pas été contrôlé visuellement. Ont été régénérés,
  parce que deux checks requis rougissaient sans eux : l'export 2sxc, l'ontologie OWL et la carte mentale
  FR (cette dernière par substitution chirurgicale, géométrie intacte). Une régénération de cartes/PDF `fr`
  reste à prévoir, comme pour #2702 et #2717.
- **Les autres configurations.** Seule la suite xUnit Debug est rejouée ici ; la CI exécute aussi Release,
  la garde de taille des blobs et `behaviour` (cartes mentales) — ce dernier ne lit pas le CSV des Vertus
  converti ici (les cartes mentales des Vertus ne sont pas régénérées par ce grain).
- **Le job sous Linux.** Les pas sont simulés sous Windows avec leurs codes de sortie réels ; le premier
  passage du `check` Vertus sur le runner est celui de cette demande (le banc, lui, tourne déjà sous
  Linux pour #2717).
- **Les sept autres langues.** Hors périmètre de l'ordre (français) : ni relevé, ni correction.
- **Les Sophismes.** Non traités ici : après #2636 (ordre d'ai-01).

## Liens

- Ordre et méthode : #134 (P24-150), #2702 (P24-149), #2717 (Règles, base de cette demande).
- Outil (inchangé) et banc (étendu) : [`tools/134-p24-150-espaces-insecables.py`](../../tools/134-p24-150-espaces-insecables.py),
  [`tools/test_134-p24-150-espaces-insecables.py`](../../tools/test_134-p24-150-espaces-insecables.py).
- Fiche du grain Règles (base) : [`134-p24-150-espaces-insecables-2026-12-24.md`](134-p24-150-espaces-insecables-2026-12-24.md).
