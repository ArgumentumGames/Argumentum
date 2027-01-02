# #2457 — Le modèle du site collaboratif : deux niveaux, clés, langues, droits, chemin d'une proposition

**Date** : 2026-12-03 · **Grain** : P24-77 (po-2024) · **Statut** : proposition de modèle, à contre-lire par po-2023 ; la **valeur** du seuil est arbitrée par l'owner le 2026-12-04 ; **ce que le seuil déclenche** — ouvrir une PR, ou fusionner — est **tranché par l'owner le 2026-12-06** : le seuil **ouvre une PR**, qui suit les règles actuelles (`AGENTS.md` §6-§7) — « OK pour une PR », rapporté par ai-01 dans l'arbitrage en bloc (§8, §10).

**Révisée le 2027-01-01** (grain P24-205, #2813, po-2024). Le **maître des données est le site**, et plus le CSV : décision du propriétaire du 30/12 (#2457, `c.8222411536`). Une proposition est désormais une **version** (`ChangeProposal` disparaît), les trois types de fiches portent les trois champs de version (`Reason`, `State`, `Langue`), et les six définitions de types sont **au dépôt** (`Generation/Converters/Argumentum.AssetConverter/Dnn2sxc/ContentTypes/`), avec deux contrôles en CI. La fiche du grain : [`2813-p24-205-types-modele-2027-01-01.md`](2813-p24-205-types-modele-2027-01-01.md). Les passages corrigés ici sont signalés « révision du 2027-01-01 ».

**Objet** : donner un modèle lisible du site collaboratif demandé par l'owner le 02/12/2026 ([#2457](https://github.com/ArgumentumGames/Argumentum/issues/2457)) : une page par sophisme, par vertu et par scénario, des blocs rattachés, des contributions votées qui reviennent au dépôt par des PR. Ce document est un **modèle**, pas un import : il ne modifie aucun CSV, ne crée aucun type, ne pose aucune vue. Les champs des types de 2021 arrivent avec W2-35 ; les endroits qu'ils complètent sont marqués.

**Ce que ce document n'est pas** : ni un plan d'import (c'est P23-60, #136 partie 2), ni le prototype de page (P23-70), ni l'outil « proposition → PR » (P24-78). Il dit ce que le site porte, comment chaque objet s'identifie, qui peut quoi, et où le seuil d'approbation se place dans la gouvernance actuelle (`AGENTS.md` §6-§7).

---

## 1. Sources, et ce que chaque affirmation vaut

Chaque champ des tableaux qui suivent porte sa source, sous l'une de ces formes :

- **OWNER** — demande de l'owner du 02/12/2026, verbatim dans le corps de #2457.
- **#136** — schéma arrêté dans [#136](https://github.com/ArgumentumGames/Argumentum/issues/136), commentaire du 10/08/2026 (`c.5246556676`, `c.5246626610`).
- **MESURÉ** — re-mesuré pour cette note, commande donnée.
- **LU** — lu dans le code du dépôt, fichier et lignes donnés.
- **RAPPORTÉ** — rapporté par une mesure antérieure, non rejouée ici ; la référence est donnée.
- **À VENIR W2-35** — le champ d'un type de 2021 que le script P23-69 lu en production doit rendre ; ce document ne l'invente pas.
- **W2-35** — les champs des types de 2021, relevés dans l'app 60 **servie** par web2 le 31/12 (lecture seule). **RAPPORTÉ** dans cette révision : le relevé lui-même n'est pas encore au dépôt, et la fiche du grain (`2813-p24-205-types-modele-2027-01-01.md`) dit, champ par champ, ce que la lane en a retenu.

Mesures de cette note, sur `master` `23371de7` :

| Objet | Mesure | Commande |
|---|---|---|
| Sophismes | 1 408 rangées, 1 408 `PK` distincts, `PK` décimaux 0–1407 | `python -c` + `csv.DictReader` sur `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv` |
| Deck imprimé des sophismes | 175 rangées (`carte` ∈ {1,2}) | idem, colonne `carte` |
| Vertus | 223 rangées, 223 `pk` distincts, 131 cartes (`card == "1"`) | idem sur `… Virtues - Taxonomy.csv` |
| Scénarios | 167 rangées, 167 `path` distincts, aucun GUID | idem sur `Cards/Scenarii/Argumentum Scenarii - Cards.csv` |
| Export 2sxc des sophismes | 11 264 blocs, 1 408 entités × 8 langues, 0 `Link` | `python tools/136-p23-60-counts.py keys` (PR #2463) |
| App 60, types et entités | 13 types, 1 029 entités, dont 1 013 `Fallacy` ; `Scenario`, `Scenario Category`, `Comment` à 0 | RAPPORTÉ, `docs/dnn/136-gabarits-2sxc-2026-11-16.md` (préprod, lecture seule, 16/11) |
| App 60, champs d'un type | `Game Rule` : 15 attributs de schéma, `Parent` de type `Entity`, 0/52 valeurs | RAPPORTÉ, `docs/dnn-localization/457-t1-site-content-pipeline.md` §2 (export v21 du 08/10) |

Le chiffre « 176 cartes » du commentaire de #136 du 11/08/2026 est **daté** : re-mesuré le 03/12, le deck fait **175** rangées, et le contrat CI l'épingle à 175 (`CardSetExpectedCardCountContractTests.cs:101`, « post-#1288 »). Un compte publié suit sa définition, pas son souvenir.

---

## 2. Le modèle en un coup d'œil

```
Niveau 1 — une page par entité principale
  Fallacy   (clé PK)            Virtue (clé PK)          Scenario (GUID stable)
      │                             │                          │
      └──────────┬──────────────────┴──────────┬───────────────┘
                 │                             │
Niveau 2 — sous-entités rattachées par un champ de relation 2sxc
  Galerie (image) · Field report · Exemple/Actualité
  Collection thématique (M:N) · Proposition de modification
  Commentaire et vote (attachables à tous les étages)
```

**Deux niveaux, et pas davantage.** Une sous-entité ne porte pas de sous-entité : un commentaire sur un field report est un commentaire dont la cible est le field report (même type, cible différente), pas un troisième niveau. Cette règle évite l'arbre arbitraire que 2sxc ne sait pas interroger.

**Le maître des données est le site** (révision du 2027-01-01 : décision du propriétaire du 30/12, #2457 `c.8222411536`). Ce que la décision énonce : *la fiche* d'une carte est une entité de son type dont `Original` est vide ; *une version* est une entité du même type dont `Original` pointe vers la fiche (ou vers la version dont elle part), qui ne porte que les champs qu'elle change ; *la version élue* est celle que la page montre ; *cinq votes de cinq personnes* élisent la version, et l'export ouvre ensuite la PR — **il ne fusionne rien**. Un changement revient donc au dépôt **par une PR**, alimentée par l'export du site : le CSV n'est plus la source de vérité, il en est le point de retour. Ce qui n'existe que sur le site (commentaires, field reports, galeries, actualités) vit sur le site, avec un export versionné. Le modèle ci-dessous ne crée donc **aucun champ qui doublerait une colonne du CSV sans dire lequel des deux fait foi** — et il ne présume plus que le CSV fait foi.

---

## 3. Niveau 1 — les entités principales, champ par champ

### 3.1 `Fallacy`

| Champ 2sxc | Type 2sxc | Source | Ce qu'il porte, et la règle |
|---|---|---|---|
| `Pk` | String (note du 23/12 : `Number` à l'origine, voir `136-p23-60-import-plan.md` § 5.4) | MESURÉ | La clé. 1 408 valeurs décimales 0–1407, uniques. **Jamais `path`** : le `path` bouge à chaque réorganisation, et des renommages sont en cours (#136). |
| `Name` | String, `isTitle` | LU + MESURÉ | Le titre dans la langue de la dimension. Aujourd'hui dans l'app : `Name`, `Description`, `Example` renseignés sur 1 013 entités, aucune valeur ne porte de langue (RAPPORTÉ, `docs/dnn/136-explorateur-sophismes-app-data-2026-11-30.md`). |
| `Description` | String | LU + MESURÉ | idem. |
| `Example` | String | LU + MESURÉ | idem. |
| `Parent` | Entity (relation vers `Fallacy`) | MESURÉ + OWNER | La hiérarchie. Le schéma de l'app déclare déjà un `Parent` de type `Entity` (0/52 valeurs sur `Game Rule`) ; l'export actuel écrit le parent en **GUID texte**, pas en relation (`Entity.cs` ne connaît que des chaînes). Le modèle demande la relation : la page montre le parent et les enfants sans requête CSV. |
| `Family`, `Subfamily`, `SubsubFamily` | String | LU | Présents dans l'export. **Dérivables** de la chaîne de `Parent` : à terme, la page les calcule et ne les stocke pas — sinon deux sources de vérité pour la même famille. Conservés dans l'import tant que la relation n'est pas posée. |
| `Card` | Boolean | MESURÉ | Appartenance au deck imprimé : 175 rangées où `carte` ∈ {1,2} (03/12). **Jamais éditable sur le site** : il dérive du CSV. |
| `Difficulty`, `Date`, `Author`, `Original`, `Licence` | Number / DateTime / Entity | LU + W2-35 | Présents dans l'export ; dans l'app, seuls `Difficulty`, `Card`, `Date` portent des valeurs (RAPPORTÉ, inventaire de zone 3). Le type les déclare tous (W2-35, 31/12) : `Difficulty` Number, `Date` DateTime, `Author` Entity, `Original` Entity, `Licence` Entity. |
| `Link` | Hyperlink | MESURÉ | **Absent** de l'export (0 bloc sur 11 264) et du type. La page le réclame (références externes, #136) : à ajouter au type et à l'export, puis second import reconnu par GUID (plan P23-60 §5.1). |
| `Order` | Number | MESURÉ + RAPPORTÉ | Le type le déclare, le fichier ne le porte pas : 0 élément `<Order>` — et 0 occurrence de la chaîne `Order`, casse respectée — dans l'export (11 264 blocs) et dans la fixture 2021, comptés sur les deux fichiers de `Data/Dnn2sxc/`. L'import **conserve** la valeur existante, avec une portée : sur la réécriture d'une entité qui en porte déjà une ; une entité **créée** ne reçoit que les attributs du fichier, donc pas d'`Order` (RAPPORTÉ : contre-relecture de la PR, source 2sxc à la révision du plan, `EntitySaver.cs` l.129). Et `AttributeNamesNotImported = ['Order']` liste les attributs du **type** absents du fichier : ce n'est pas un refus (plan P23-60, l.157 et l.173 ; confirmé sur la source 2sxc par la contre-relecture de la PR : `XmlImportPreparations.cs` l.54–62, et `ImportListXml.cs` l.343, qui passe `preserveUntouchedAttributes` à vrai). Ne pas en dépendre pour l'ordre d'affichage : l'ordre se dérive du `path` ou de la position dans la famille. |

| `InnerContent` | Entity (`entity-content-blocks`) | W2-35 + révision du 2027-01-01 | Les blocs de contenu de la page ; ajouté par l'administration native **avec son mode de saisie** (30/12), absent de l'export — le dépôt ne l'écrit pas, et la définition le déclare en `entity-content-blocks`. |
| `Reason` | String | révision du 2027-01-01 (décision du 30/12) | La raison du changement. Portée par une **version** ; une fiche n'en porte pas. |
| `State` | String (énum : `proposed`, `elected`, `rejected`) | révision du 2027-01-01 (décision du 30/12) | L'état de la version : proposée, élue, refusée. |
| `Langue` | String (les 8 codes du dépôt : `fr`, `en`, `ru`, `pt`, `es`, `ar`, `fa`, `zh`) | révision du 2027-01-01 (décision du 30/12, commentaire `c.8222910455`) | La langue **dans laquelle la version est écrite** : l'API de données écrit toujours dans la langue principale du site, donc sans ce champ une version anglaise passerait pour une version française. Ce n'est pas une dimension : une version est écrite dans une seule langue. |

### 3.2 `Virtue`

Même forme que `Fallacy`, avec trois différences mesurées ou lues :

- **Clé `Pk`** : 223 valeurs décimales 0–222, uniques (MESURÉ).
- **Projection des libellés** : le dialecte XML n'a que `Name`/`Description`/`Example` comme champs textuels ; Title → `Name`, Description → `Description`, Remark → **`Example`** (LU, `Dnn2sxcConfig.cs`, en-tête de classe).
- **Pas de fixture 2021** : la racine est bootstrappée depuis la rangée `pk = 0` (« Valid argument ») (LU). Le deck des vertus fait **131** cartes (`card == "1"`, MESURÉ).

Champs : `Pk`, `Name`, `Description`, `Example`, `Parent` (relation), `Family`/`Subfamily`/`Subsubfamily` (dérivable), `Card` (dérivé). Les champs de 2021 du type `Virtue` dans l'app : **À VENIR W2-35** (le type `Virtue` n'apparaît pas dans l'inventaire de l'app 60 au 16/11 — à confirmer, l'import des vertus n'est pas encore posé). *Révision du 2027-01-01 :* le type `Virtue` **a été posé le 30/12** avec **cinq** champs — `Name` (titre), `Description`, `Example`, `Parent` (Entity), `Pk` — et **zéro entité** (W2-35, 31/12). *Rectificatif du 2027-01-02 (P24-219) :* l'identifiant `9464c618-6e42-4907-b089-cb6260732a85` **n'est pas** celui du type posé — le site porte `f0d259f5-a574-716b-6b27-41fc14fea848`, **seize** champs et **223** fiches (RAPPORTÉ : mesuré par ai-01 sur l'export natif de l'application servie, sauvegarde du 01/01 00:42Z, `c.8291385964`) ; le type a été créé par l'administration native, le plan W2-70 ne s'est pas servi de lui. La définition du dépôt y ajoute `Original` (Entity vers `Virtue`, une seule valeur) et les trois champs de version `Reason`, `State`, `Langue` ; le plan de pose serveur (W2-70, `tools/2581-w2-70-types-cle.py`) ne porte que les cinq champs du 30/12 : **les quatre champs de plus sont à poser par la lane du serveur** (A01-19).

### 3.3 `Scenario`

| Champ 2sxc | Type 2sxc | Source | Ce qu'il porte, et la règle |
|---|---|---|---|
| `ScenarioGuid` | String (GUID) | #136 + MESURÉ | La clé stable. Le CSV n'en a pas : la seule colonne d'identité est `path` (`1.1.1`…), **unique 167/167 mais positionnelle** — une insertion de scénario décale tous les suivants (#136 `c.5246556676`). Le GUID est frappé **une fois**, au premier import, et **écrit dans le CSV** (colonne `guid`) avant l'import, pour que la correspondance soit relue en revue et pas seulement en base. |
| `Path` | String | MESURÉ | Indice d'affichage et de recherche, **pas une clé**. |
| `Title` | String (titre) | MESURÉ (en-tête CSV) | Par langue (`titre`, `title`, `title_ru`… `title_fa`). |
| `Category`, `Subcategory` | Entity (relation vers `Scenario`) | #136 + W2-35 | Aujourd'hui deux colonnes texte par langue (`catégorie`/`sous-catégorie`, `category`…). Le type `Scenario Category` de 2021 existe (0 entité) : W2-35 dira s'il porte assez de champs pour devenir la relation ; d'ici là, le texte reste la source. *Révision du 2027-01-01 :* le type `Scenario` de 2021 déclare déjà `Category` et `Subcategory` en **Entity** (W2-35, 31/12), et son `Original` **existe déjà** (Entity, ordre 3) — l'énoncé du propriétaire selon lequel « `Scenario` n'a pas de champ `Original` : il le reçoit » ne décrit donc pas l'état mesuré de l'app ; la définition du dépôt porte `Original` dans tous les cas. Le nom `Scenario Category` **porte une espace** : le générateur de classes de 2sxc écrirait du code qui ne compile pas (mesuré le 30/12) ; le type est à nommer `ScenarioCategory`. La définition du dépôt vise **`Scenario`** : les nœuds de catégorie que l'export fabrique sont des entités `Scenario` (`Dnn2sxcConfig.cs`, en-tête `Scenarii`), et le type `Scenario Category` de 2021 porte 0 entité. |
| `SmoothTalker`, `Drawer` | String | MESURÉ (en-tête CSV) | `baratineur`/`smoothTalker`, `piocheur`/`drawer`, par langue. |
| `Context`, `Issue`, `Suggestion` | String | MESURÉ (en-tête CSV) | `contexte`/`context`, `enjeu`/`issue`, `suggestion`, par langue. |
| `Original` | Entity (relation vers `Scenario`) | révision du 2027-01-01 (décision du 30/12) | La version dont celle-ci part. **Une seule valeur** : une version a un seul original. Déjà déclaré par le type de 2021 (W2-35). |
| `Reason` | String | révision du 2027-01-01 (décision du 30/12) | La raison du changement. |
| `State` | String (énum : `proposed`, `elected`, `rejected`) | révision du 2027-01-01 (décision du 30/12) | L'état de la version. |
| `Langue` | String (les 8 codes du dépôt) | révision du 2027-01-01 (décision du 30/12) | La langue **dans laquelle la version est écrite**. |

Le type 2sxc `Scenario` de l'app 60 porte **0 entité** (RAPPORTÉ, 16/11) : rien n'existe encore à réutiliser ou à casser. Ses champs de 2021 sont **À VENIR W2-35** — *remplis* : le type déclare `Title` (titre), `Category`, `Subcategory`, `Original`, `Smooth talker` (renommé `SmoothTalker` le 30/12), `Drawer`, `Context`, `Issue`, `Suggestion` (W2-35, 31/12).

---

## 4. Niveau 2 — les sous-entités, champ par champ

Règle commune : chaque sous-entité porte **un champ de relation** vers son entité principale (type `Entity`), **jamais une copie de la clé** en texte. La relation est ce que 2sxc sait filtrer et afficher. Quand une sous-entité doit aussi rejoindre le dépôt, elle porte la clé **en plus** de la relation — c'est le seul cas où la duplication est voulue, parce que la destination n'est pas le site. *Révision du 2027-01-01 :* il y a **deux** exceptions, et non une — une **version** (qui est une entité du type de sa fiche, et ne porte donc pas de clé : c'est son `Original` qui la rattache) et un **field report**, qui porte les relations `Fallacy` et `Scenario` **et** leurs clés (`Pk`, `ScenarioGuid`) : le rapport est écrit par des joueurs, hors du site, et l'export doit pouvoir le rattacher à la rangée du CSV sans repasser par 2sxc.

### 4.1 Galerie — `GalleryImage`

| Champ | Type | Source | Note |
|---|---|---|---|
| `Fallacy` / `Virtue` | Entity (relation) | OWNER | Deux champs typés, un seul rempli. 2sxc ne connaît pas de relation polymorphe : deux champs valent mieux qu'un champ texte non vérifiable. |
| `Image` | Hyperlink / Adam | OWNER | Logos et illustrations, au service du dossier Unicode (#1472). Le fichier vit dans les actifs du site ; le dépôt n'en garde pas de copie. |
| `Caption` | String | OWNER | Par langue (dimension 2sxc). |
| `Credit`, `Licence` | String / relation vers `License` | OWNER + 2021 | Le type `License` de 2021 (2 entités) est le candidat naturel ; champs **À VENIR W2-35**. |
| `Kind` | String (énum : `logo`, `illustration`, `photo`) | proposition | Sert le tri de la galerie et le dossier Unicode ; à confirmer par l'owner. |

### 4.2 Field report — `FieldReport`

Le schéma est **arrêté** par #136 (`c.5246556676`), à une exception près : la provenance.

| Champ | Type | Source | Note |
|---|---|---|---|
| `Fallacy` | Entity (relation) | #136 (`fallacy_pk`) | Joint par la `PK`, **jamais par le `path`**. |
| `Scenario` | Entity (relation) | #136 (`scenario_path`) | Joint par le GUID stable de §3.3. |
| `Pk`, `ScenarioGuid` | String | grain P24-205 (#2813) | Les **clés**, en plus des relations : le rapport vient d'une partie jouée hors du site, et l'export doit le rattacher à la rangée du CSV. Seule duplication voulue du modèle (révision du 2027-01-01). |
| `Lang` | String (énum 8 langues) | #136 | La langue **de la partie**, pas celle de la page. Ce champ n'est donc **pas une dimension** : un field report n'a pas huit traductions, il a une langue d'origine. |
| `Argument` | String | #136 (`argument_text`) | Le texte produit pendant la partie, dans `Lang`. |
| `Provenance` | String (énum : `synthetic-llm`, `human-play-session`, `field-report-2sxc`) | #136, **champ décisif** | Sans lui, les corpus se mélangent et l'écart entre ce qu'un modèle propose et ce que des joueurs font disparaît. Jamais dérivé, jamais hérité d'un parent. |
| `Validation` | String | #136 (`Rules_05`, `Rules_12`) | Mécanique d'adjudication : vote du jury ou vote d'assemblée. |
| `JuryVerdict` | String | OWNER | Verdict du jury, demandé explicitement pour les statistiques. |
| `Narrative` | String | OWNER | Récit de la manche, demandé explicitement. |
| `PlayedOn` | DateTime | proposition | Sans date, la page de statistiques ne peut pas dater une dérive. |
| `Contributor` | Entity (relation vers `Contributor`, 2021) | proposition + 2021 | Auteur de la partie ; le type de 2021 porte **1 entité** (RAPPORTÉ). Pseudonyme si l'inscription ne le donne pas. |

**Pas de champ de portée** : `Fallacy` joint à la taxonomie dit déjà si le nœud est une carte ; un champ dérivable créerait une seconde source de vérité (#136 `c.5246626610`).

**Contamination** : à trancher quand le bloc se construit — ne pas semer l'espace public avec du synthétique, ou l'afficher explicitement marqué et l'exclure des statistiques. Le modèle ne tranche pas ; il rend la décision possible parce que `Provenance` existe dès le premier enregistrement.

### 4.3 Exemple et actualité — `UsageNote`

| Champ | Type | Source | Note |
|---|---|---|---|
| `Fallacy` / `Virtue` | Entity (relation) | OWNER | Un usage réel se rattache à une entité principale. |
| `Text` | String | OWNER | Dans `Lang`. |
| `Source`, `SourceUrl` | String, Hyperlink | OWNER | « des exemples + des actualités sur l'utilisation récente de tel ou tel fallacy » : une source datée, pas une affirmation nue. |
| `PublishedOn` | DateTime | OWNER | La date de l'usage, pas celle de la saisie. |
| `Kind` | String (énum : `example`, `news`) | proposition | Deux blocs, un seul schéma — la page les filtre. |
| `Lang` | String | proposition | Comme pour le field report : un texte d'origine, pas huit traductions. |

### 4.4 Collection thématique — `ThematicCollection` + `CollectionItem`

| Champ | Type | Source | Note |
|---|---|---|---|
| `Title`, `Description` | String (dimensionnés) | OWNER | « peut-être des collections thématiques, comme les proverbes ». |
| `LastReviewedOn` | DateTime | proposition | Une collection est éditoriale : elle se date. |
| `Items` | Entity (relation multiple) **ou** entités `CollectionItem` | proposition | Si l'ordre compte, une entité de jointure `CollectionItem { Collection, Fallacy/Virtue, Position }` est plus sûre qu'un champ `Order` : `Order` n'est **pas dans le fichier importé** (0 élément `<Order>` sur 11 264 blocs) et l'import **conserve** la valeur existante au lieu de l'écrire — sur une entité qui en porte une (§3.1, ligne `Order` ; plan P23-60). |

### 4.5 La version — un changement porté par le site

*Révision du 2027-01-01 : la section remplace celle de `ChangeProposal`, que le propriétaire a **supprimé** le 30/12 (« `ChangeProposal` disparaît, une proposition est une version »).*

| Champ | Type | Source | Note |
|---|---|---|---|
| *(aucun champ propre)* | — | décision du 30/12 | Une version est une entité **du type de sa fiche** (`Fallacy`, `Virtue` ou `Scenario`) : elle ne porte que les champs qu'elle change. |
| `Original` | Entity (relation vers le **même** type) | décision du 30/12 | Pointe vers la fiche (dont `Original` est vide) ou vers la version dont elle part. **Une seule valeur** : une version n'a qu'un seul original. |
| `Reason` | String | décision du 30/12 | La raison du changement. Absente d'une fiche. |
| `State` | String (énum : `proposed`, `elected`, `rejected`) | décision du 30/12 | L'état de la version : proposée, élue, refusée. |
| `Langue` | String (les 8 codes du dépôt) | décision du 30/12 | La langue **dans laquelle la version est écrite**. L'API de données écrit toujours dans la langue principale du site : sans ce champ, une version anglaise passerait pour une version française. |

**Ce que la version ne dit pas, et que l'export déduit.** Le jeu visé, la colonne et la valeur courante ne sont pas des champs de la version : l'export les lit dans le CSV au moment où il écrit. La **photographie de la valeur courante** (l'ancien `CurrentValue`) devient une **vérification de l'export** : l'export n'écrit une valeur que si le CSV porte encore celle de la dernière exportation ; sinon l'écart est listé comme **conflit** et **rien n'est écrit**.

**Ce qui reste du grain P24-78.** L'outil « proposition → PR » garde son rôle : il vérifie que la valeur courante est encore celle du CSV (refus nommé), ne modifie que la cellule visée, et rédige le corps de la PR. Ce qu'il ne lit plus, c'est une table de propositions : il lira les **versions élues** exportées par le site.

### 4.6 Commentaire et vote — `Comment`, `Vote`

| Champ | Type | Source | Note |
|---|---|---|---|
| `TargetKind` | String (énum : `Fallacy`, `Virtue`, `Scenario`, `FieldReport`, `ThematicCollection`…) | OWNER | 2sxc ne relie pas « n'importe quel type » : la cible est un couple (type, clé), contrôlé à l'écriture. Une relation typée par niveau serait plus stricte mais multiplierait les champs ; à trancher au prototype P23-70. |
| `TargetKey` | String | OWNER | `PK` ou GUID stable de la cible. |
| `Text` | String | OWNER | Pour un commentaire. |
| `Lang` | String | proposition | Texte d'origine, pas une dimension. |
| `Author` | String / relation `Contributor` | OWNER | Pseudonyme par défaut. |
| `CreatedAt`, `Hidden` | DateTime, Boolean | proposition | `Hidden` sert la modération : on masque, on ne supprime pas (la preuve reste). |
| `ParentComment` | Entity (relation vers `Comment`) | proposition | Fil de discussion à un seul niveau de réponse. |
| `Value` | Number | OWNER | Vote : `+1`/`-1`, ou 1–5 à trancher par l'owner ; l'échelle ne conditionne pas le seuil. **Un vote par (votant, cible)** : contrainte vérifiée à l'écriture, pas dérivée. La **valeur** du seuil est fixée à 5 votes (§8) ; ce que le seuil déclenche est **tranché le 2026-12-06** — il ouvre une PR (§10). |
| `Version` | Entity (relation, cible **non typée**) | révision du 2027-01-01 (décision du 30/12) | Le vote porte sur **une version** : « `Vote` relie une version ». La relation n'est pas typée parce qu'une version peut être de `Fallacy`, de `Virtue` ou de `Scenario` ; c'est `Original` qui dit de quel type elle est. |
| `Voter` | String | révision du 2027-01-01 (décision du 30/12) | La personne qui vote ; le pseudonymat reste la règle. |

Le type `Comment` de 2021 existe dans l'app 60 (**0 entité**) ; ses champs sont **À VENIR W2-35**. On le lit avant de le réutiliser ; s'il porte déjà `TargetKind`/`TargetKey`, le modèle ci-dessus s'y projette, sinon il le remplace. *Révision du 2027-01-01 :* W2-35 (31/12) les a lus — le type de 2021 déclare **sept** champs : `Title` (titre), `Text`, `Icon`, `Parent` (Entity), `ParentTopic` (Entity), `Date` (DateTime), `Author` (Entity). Il ne porte **ni `TargetKind` ni `TargetKey`** : le modèle ci-dessus **le remplace** donc, et la définition du dépôt (`Comment.json`, huit champs) suit le modèle. Deux points restent à la lane du serveur (A01-19) : la définition porte le **nom** du type de 2021 (`Comment`) — le format JSON mesuré dans le dépôt n'a pas de clef `StaticName`, c'est la pose SQL qui épingle l'identifiant statique (`5766e607-c202-479e-a464-7dbcffc2f7e8`, W2-70 D1) — et les cinq champs de 2021 que le modèle ne déclare pas (`Title`, `Icon`, `Parent`, `ParentTopic`, `Date`) resteront tant que personne n'a décidé de les retirer. La **fiche** de la définition est dans le dépôt ; la **pose** est ailleurs.

---

## 5. Les clés de jointure

| Objet | Clé | Pourquoi celle-là |
|---|---|---|
| `Fallacy` | `PK` (entier 0–1407, unique 1 408/1 408) | Stable, lisible, présente dans tous les exports et dans le CSV (MESURÉ). |
| `Virtue` | `PK` (entier 0–222, unique 223/223) | idem (MESURÉ). |
| `Scenario` | `ScenarioGuid` frappé au premier import, **écrit dans le CSV** | Le `path` est unique (167/167) mais positionnel : une insertion décale tout (#136). |
| Sous-entités | `EntityGuid` 2sxc (auto) + relation vers le parent | Identité propre à l'objet de site ; la relation porte le rattachement. |
| Version | `(type, Original)` | *Révision du 2027-01-01 :* une version est identifiée par son type et son original — une version a **un seul** original. |
| Vote | `(Votant, Version)` | *Révision du 2027-01-01 :* le vote porte sur une version ; unicité à l'écriture — une personne, un vote, par version. |

**Ce qui n'est pas une clé** : le nom. Mesuré dans le plan P23-60 §5.2 sur l'export : 1 316 noms français distincts pour 1 408 entités, 85 noms portés par plusieurs entités (92 entités en trop) ; `(Parent, nom)` est unique, mais l'application n'a pas encore de `Parent`. Un site qui apparierait par nom créerait des doublons silencieux.

---

## 6. Les langues

- **Huit langues** : `ar-SA`, `en-US`, `es-ES`, `fa-IR`, `fr-FR`, `pt-BR`, `ru-RU`, `zh-CN` (MESURÉ sur l'export, 1 408 entités × 8).
- **Entités principales** : une valeur par dimension 2sxc, une entité par GUID et par langue dans l'export actuel. La page sert la langue demandée → `en-US` → la valeur sans dimension ; c'est la cascade déjà mesurée sur l'explorateur (#136 P23-55).
- **Sous-entités rédigées** (field report, exemple, commentaire, version) : **un champ `Lang`, pas une dimension**. Un field report a une langue d'origine ; le traduire en huit le dénaturerait et fausserait la statistique. *Révision du 2027-01-01 :* le champ s'appelle `Langue` sur les **versions** (les trois types de fiches) et `Lang` sur les **sous-entités** ; la décision du 30/12 nomme `Langue` pour la version, l'API de données écrivant toujours dans la langue principale du site.
- **Ce qui reste à mesurer** : si l'app 60 stocke réellement des valeurs dimensionnées (aujourd'hui 0 valeur sur 1 013 entités porte de langue, RAPPORTÉ). Tant que ce n'est pas le cas, l'import en 8 langues est une projection du CSV, pas une donnée du site.

---

## 7. La matrice des droits

Quatre rôles, alignés sur les rôles DNN et les permissions par entité de 2sxc.

| Action | Anonyme | Inscrit | Éditeur | Admin |
|---|:---:|:---:|:---:|:---:|
| Lire une page, ses blocs, ses commentaires | oui | oui | oui | oui |
| Commenter | — | oui | oui | oui |
| Voter | — | oui | oui | oui |
| Proposer une modification | — | oui | oui | oui |
| Soumettre un field report | — | oui | oui | oui |
| Déposer une image de galerie | — | en quarantaine | valide | valide |
| Modifier / retirer sa propre contribution | — | tant qu'elle est ouverte | oui | oui |
| Masquer une contribution (modération) | — | — | oui | oui |
| Gérer les collections thématiques | — | — | oui | oui |
| Modifier le contenu d'une carte existante | — | — | — | **par PR seulement** |
| Ouvrir / fusionner une PR | — | — | — | **jamais depuis le site** |
| Gérer types, champs, permissions | — | — | — | oui |

Deux lignes portent la décision de gouvernance : **personne n'édite le contenu d'une carte depuis le site, admin compris** — le maître est le site, et un changement revient au dépôt **par une PR** : il y est porté par une *version* (une entité dont `Original` pointe vers la fiche), votée sur le site, et c'est l'export qui ouvre la PR (`AGENTS.md` §6-§7) ; **personne ne fusionne depuis le site** — la fusion reste GitHub, CI verte, relecture d'une autre lane, décision de l'owner pour le contenu existant — que le seuil n'ouvre qu'une PR, sans jamais fusionner, est une **proposition** des lanes, pas un arbitrage de l'owner (§8, *Où se place le seuil*, et §10). Le rôle admin du site administre le **site** (types, droits, modération), pas les données. *Révision du 2027-01-01 : le maître n'est plus le CSV (décision du propriétaire du 30/12) ; la phrase « le maître est le CSV » a été retirée de ce paragraphe et du §2.*

---

## 8. Le chemin d'une proposition jusqu'à la PR

Les six étapes ci-dessous sont le chemin que **les lanes proposent** ; deux choses y sont arbitrées par l'owner : la **valeur** du seuil (5 votes, le 2026-12-04, étape 2) et **ce qu'il déclenche** — l'étape 3, donc une PR —, tranché le 2026-12-06 (*Où se place le seuil*, ci-dessous, et §10).

1. **Soumission** — un inscrit écrit une **version** : une entité du type de sa fiche, qui ne porte que les champs qu'il change, plus `Reason` et `Langue`. *Révision du 2027-01-01 : il n'y a plus de `ChangeProposal` — la proposition est une version (décision du 30/12).*
2. **Vote** — les votes s'accumulent ; l'état de la version passe à `elected` à **5 votes** (arbitrage owner du 2026-12-04, un seul vote par personne ; §8, *Le seuil, décidé*) ; la version élue est celle que la page montre.
3. **Export** — un export versionné des **versions élues** rejoint le dépôt (ce qui n'existe que sur le site vit sur le site, mais s'exporte : décision 2 de #2457).
4. **Outil** (P24-78) — pour chaque version élue : vérifie que la valeur courante est **encore** celle du CSV (sinon refus nommé), modifie **la seule cellule** (BOM et fins de ligne conservés), regroupe par jeu de données, rédige le corps de la PR.
5. **PR** — les quatre contrôles CI requis, une contre-relecture par une lane autre que l'auteur, la décision de l'owner pour le contenu d'une carte existante (`AGENTS.md` §7) ; fusion par ai-01.
6. **Retour au site** — l'export **ne fusionne rien** : la PR est ouverte, et c'est la fusion, faite par la coordination, qui referme le cycle.

**Où se place le seuil — décidé par l'owner le 2026-12-06.** Les lanes proposaient que le seuil **ouvre la PR et ne la fusionne pas** ; l'owner a retenu cette portée (« OK pour une PR », rapporté par ai-01) : il filtre le bruit et donne un mandat communautaire ; il ne remplace ni la CI, ni la relecture, ni la décision de l'owner.

**Ce n'est pas ce que l'owner a écrit.** Dans #2457, le 02/12, l'owner propose de « faire vivre les contributions sur le site, avec un système de votes et de commentaires à tous les étages, et les modifications qui passent un seuil d'approbation sont mergées ».

L'exemple commenté ici vient d'ailleurs : c'est **ai-01** qui l'a écrit, dans les points ouverts du même corps, comme piste pour cette note et non comme arbitrage — « Par exemple : le seuil ouvre la PR ; un contenu ajouté (exemple, field report) se fusionne seul ; une carte existante passe par l'owner ». L'arbitrage du 04/12 (*Le seuil, décidé*, ci-dessous) portait sur la **valeur** du seuil ; la question de ce qu'il déclenche était au registre de po-2024 (`Q-po2024-2026-12-04-1`). **Elle a sa réponse depuis le 2026-12-06** — « OK pour une PR » — : ce paragraphe décrit donc désormais la règle retenue, et rien n'est construit qui fusionne seul.

L'exemple d'ai-01 se lit ainsi :

- **Contenu ajouté, propre au site** (commentaire, exemple, field report, galerie) : publié sur le site après validation éditeur ; **aucune PR**, le CSV n'est pas concerné. La modération est la barrière.
- **Contenu d'une carte existante** (titre, description, exemple d'une carte du CSV) : **version** → 5 votes → l'export ouvre la PR → CI + contre-relecture + décision de l'owner. Le seuil raccourcit la file ; il ne décide pas. *Révision du 2027-01-01 : l'énoncé du 02/12 disait « proposition » ; la proposition est une version (décision du 30/12).*
- **Typographie** (accents, guillemets, espaces) : corrigée sans demander, dans toutes les langues (`AGENTS.md` §7) — mais toujours par PR : **la PR est le chemin de retour vers le dépôt**, et le dépôt n'est plus le maître (révision du 2027-01-01 ; la phrase « puisque le CSV est le maître » a été retirée).

**Le seuil, décidé.** L'owner a arbitré le 2026-12-04 : le choix **(a)**, un seuil fixe — **5 votes, un seul vote par personne sur une proposition** (désormais sur une **version**, révision du 2027-01-01), la valeur que la lane recommandait dans (a) — « pour commencer », selon ses mots. Le registre po-2024 a porté la question (`Q-po2024-2026-12-03-1`). Cet arbitrage fixait la **valeur** du seuil. **Ce qu'il déclenche est tranché depuis le 2026-12-06** : il **ouvre une PR**, que la CI, la contre-relecture d'une autre lane et la décision de l'owner pour le contenu existant traitent ensuite (§10). Rien n'est figé : la valeur se révise sans migration, et une portée par type ne se rouvre que si l'usage la demande (§10).

Le grain P24-78 applique exactement ce chemin, hors ligne, sans écriture GitHub.

---

## 9. La place des types de 2021

L'app 60 porte 13 types (RAPPORTÉ, 16/11). Ceux de 2021 sont le **premier dessin** du modèle ; on lit leurs champs avant d'inventer (W2-35), et l'on reprend ce qui convient.

| Type 2021 | Entités (16/11) | Place dans ce modèle | Ce qui manque |
|---|---:|---|---|
| `License` | 2 | Licences des images et des exemples (galerie, `UsageNote`) | champs : relevés par W2-35 le 31/12, **hors du grain P24-205** (non repris ici) |
| `ImageMetadata` | 1 | Métadonnées d'image de la galerie, si elles ne tiennent pas dans `GalleryImage` | champs : relevés par W2-35 le 31/12, **hors du grain P24-205** (non repris ici) |
| `Album` | 2 | Galerie : conteneur d'images ; une vue existe sur disque (`_Album List.cshtml`), posée nulle part | champs et vue servie : W2-35 + un besoin de compilation à blanc (apps Razor12, #2398) |
| `Comment` | 0 | Commentaires (§4.6) | champs : **relevés** (W2-35, 31/12 : `Title` titre, `Text`, `Icon`, `Parent`, `ParentTopic`, `Date`, `Author`) ; le modèle du §4.6 **les remplace** (décision du 30/12) |
| `Contributor` | 1 | Auteur d'un field report, d'un exemple, d'un commentaire | champs : relevés par W2-35 le 31/12, **hors du grain P24-205** (non repris ici) |
| `Scenario` | 0 | Le niveau 1 des scénarios (§3.3) | champs : **relevés** (W2-35, 31/12 : `Title` titre, `Category`, `Subcategory`, `Original`, `Smooth talker`, `Drawer`, `Context`, `Issue`, `Suggestion`) |
| `Scenario Category` | 0 | La catégorie/sous-catégorie des scénarios, si W2-35 montre qu'elle porte assez de champs pour devenir une relation | champs : relevés par W2-35 le 31/12, **hors du grain P24-205** (non repris ici) ; le nom **porte une espace** : à nommer `ScenarioCategory` |
| `Fallacy` | 1 013 | Le niveau 1 des sophismes, déjà peuplé | 0 valeur de langue, 0 `Link`, `Parent` non relation (MESURÉ/RAPPORTÉ) ; champs : **relevés** (W2-35, 31/12) |
| `Game Rule` | 5 | Hors modèle collaboratif : la page `/Règles` | — |

Deux constats mesurés à garder en tête : **un seul type est affiché** (`Game Rule`, 5/5, sur `/Règles`) et **les types de 2021 ne portent presque rien** (0 entité pour `Comment`, `Scenario`, `Scenario Category`). Les réutiliser n'est donc pas un risque de casser du contenu : c'est un risque de casser une **vue** — 22 des 26 apps sont écrites pour l'ancienne API Razor12, et deux vues de ce type ont déjà cassé en production (#2398). Toute réutilisation d'une vue de 2021 passe par une compilation à blanc (`docs/dnn/136-compilation-vue-hors-ligne.ps1`) avant d'être posée.

---

## 10. Ce que la note ne mesure pas, et ce qu'elle laisse ouvert

- **Les champs des types de 2021** : pas dans le dépôt. W2-35 (lecture seule en production, après la fusion de P23-69) les rend ; cette note marque chaque endroit qu'ils complètent. Le script P23-69 et sa sortie sont la seule source admise pour ces champs. *Révision du 2027-01-01 :* W2-35 a rendu le relevé des champs de l'app 60 servie le 31/12 ; **les champs que le grain P24-205 concernait** sont reportés ici (§3.1, §3.2, §3.3, §4.6, §9) et **les six définitions de types sont au dépôt** ; les champs des autres types de 2021 restent hors du grain et ne sont pas reportés ici.
- **La valeur du seuil d'approbation** : **fixée** à 5 votes, un seul par personne (arbitrage owner du 2026-12-04, §8) ; sur la valeur, ne reste ouverte qu'une éventuelle portée **par type**, rouverte seulement si l'usage la demande.
- **Ce que déclenche le seuil** — ouvrir une PR, ou fusionner : **décidé le 2026-12-06 — le seuil ouvre une PR** (« OK pour une PR », rapporté par ai-01 dans l'arbitrage en bloc ; registre po-2024 `Q-po2024-2026-12-04-1`, provenance à un saut). Ses mots du 02/12 dans #2457 disent « sont mergées » : la fusion suit les règles actuelles (`AGENTS.md` §6-§7), et **aucune ligne d'exception n'y est écrite**. Rien n'est construit qui fusionne seul.
- **Le dessin exact des relations** : deux champs typés (galerie) contre un couple (type, clé) (commentaires) est une proposition ; le prototype P23-70 et un essai sur l'app 60 trancheront ce que 2sxc 22 accepte et ce qu'il sait interroger.
- **La contamination** : afficher ou non le texte synthétique, et l'exclure des statistiques — à trancher quand le bloc field report se construit (#136).
- **Les données personnelles et l'anti-spam** : avant d'ouvrir les contributions au public. Hors de cette note.
- **Le dossier Unicode** (#1472) : son contenu et son calendrier dimensionnent la galerie ; non mesurés ici.

---

*po-2024 — rien n'a été exécuté sur le site ; aucun CSV n'est modifié ; aucune connexion base.*
