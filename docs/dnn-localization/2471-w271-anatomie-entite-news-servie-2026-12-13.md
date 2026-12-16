# Anatomie d'une entité `News` servie — app 52, article 6 (W2-71)

**Grain :** W2-71 (#2471), lecture seule. **Relevé de référence :** 2026-12-13T22:18:08Z, sur la base servie.
**Instrument :** `tools/2471-w271-news-anatomy.py` (ce dépôt), mode `releve`.
**Destinataire :** P23-97 — dessiner la création de l'entité `News` de l'article 8 en reproduisant cette forme.
**Complément du 2026-12-14 :** essai à blanc de l'outil P23-97 sur cette même base (§10).

Ce document est **une mesure**, pas une documentation de 2sxc : chaque chiffre vient du relevé cité, et la
commande qui le reproduit est en §9. Les titres d'article sont recopiés (contenu public) ; les contenus longs
(`Teaser` > 240 caractères, `Content`) sont donnés par **longueur et empreinte sha256[:16]**, jamais recopiés —
le relevé JSON complet vit **hors du dépôt**, et se régénère en une commande.

## 1. Les lignes qui font exister l'article 6

Une entité `News` servie = **une ligne** dans `TsDynDataEntity`, **aucune** dans `TsDynDataHistory` :

| Colonne | Valeur relevée |
| --- | --- |
| `EntityId` | 12025 |
| `EntityGuid` | `8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF` |
| `AppId` / `ContentTypeId` | 52 / 325 (`News`) |
| `TargetTypeId` | 1 (`Default`) |
| `Version` | 1 |
| `IsPublished` | `True` |
| `PublishedEntityId` | **vide** — pas de couple brouillon/publié : la ligne publiée est elle-même |
| `TransCreatedId` / `TransModifiedId` | 865 / 866 (deux transactions distinctes, même horodatage) |
| `Owner` | forme `dnn:userid=<n>` (identité d'utilisateur DNN, un chiffre) |
| `Json` | **NULL** — pas d'enveloppe `Attributes`/`Content` sur une entité `News` |
| `KeyNumber`, `KeyGuid`, `KeyString`, `ContentType`, `TransDeletedId` | vides |

**Colonnes NOT NULL sans défaut** mesurées dans le schéma (l'insertion ne peut pas les omettre) :
`TsDynDataEntity` : `ContentTypeId`, `TargetTypeId`, `TransCreatedId`, `TransModifiedId`, `Version`, `AppId` ;
`TsDynDataValue` : `EntityId`, `AttributeId`, `Value` ; `TsDynDataValueDimension` : `ValueId`, `DimensionId`,
`ReadOnly` ; `TsDynDataRelationship` : `AttributeId`, `ParentEntityId`, `SortOrder` ; `TsDynDataTransaction` :
`TransactionId`, `Timestamp`, `User`.

**Journal :** deux lignes `TsDynDataTransaction` (865, 866), horodatées 2026-11-18T00:47:55, dont le `User` est
une **marque d'outil** de forme `web2-portage-####` — pas un compte. L'`Owner` de l'entité, lui, est de forme
`dnn:userid=<n>` : les deux champs ne portent donc pas la même chose sur cette base (l'outil P23-72 avait
mesuré l'égalité `Owner` = `User` de la transaction créatrice sur d'autres entités — ici, non : lire les deux
valeurs exactes par l'instrument si P23-97 doit les reproduire, elles ne sont pas recopiées). **Aucune ligne
`TsDynDataHistory`** pour cet
`EntityId` : l'entité a été écrite directement dans les tables, pas par l'interface 2sxc (*dérivé* de l'absence
d'historique et de la marque d'outil au journal — non prouvé comme comportement de l'interface).

**Contexte du type dans l'app :** 16 lignes `News` dans l'app 52, **toutes `IsPublished=True`**, pour
**15 GUID distincts** (un GUID y porte deux lignes) — dont celle de l'article 6. **Précision du 2026-12-14
(§10) :** de ces 16 lignes, **12 sont vivantes** (32 valeurs chacune) et **4 sont supprimées logiquement**
(`TransDeletedId` renseigné, 0 valeur : `EntityId` 9383, 9411, 9412, 10079). Le GUID doublé porte une ligne
supprimée (10079) et une vivante (10080). `IsPublished` reste à `True` sur une ligne supprimée : il ne
distingue pas une actualité vivante d'une supprimée.

## 2. Le type `News` (content type 325)

`Name` = `News`, `Scope` = `Default`, `StaticName` = `4f6039dc-1b72-4e41-8fed-5ff6c97e62fb`, `AppId` = 52,
`IsGlobal` = `False`. Il déclare **17 attributs** ; l'article 6 en remplit **12** :

| StaticName | Type | Rempli |
| --- | --- | --- |
| `Title` | String (titre du type) | oui |
| `Date` | DateTime | oui |
| `Categories` | Entity — **par relation**, pas par valeur | oui |
| `Image` | Hyperlink | oui |
| `CropAnchor` | String | oui |
| `Lightbox` | Boolean | oui |
| `Teaser` | String | oui |
| `ShowTeaserInDetail` | Boolean | oui |
| `Content` | String (HTML) | oui |
| `ShowFrom` | DateTime | oui |
| `ShowTo` | DateTime | oui |
| `UrlKey` | String | oui |
| `GroupImage`, `GroupText`, `GroupControl`, `Advanced` | Empty | non (types de regroupement d'interface) |
| `InnerContent` | Entity | non |

Deux pièges pour qui reproduit : `Categories` est un attribut **Entity** rempli par une ligne de
`TsDynDataRelationship` (aucune valeur) ; les quatre attributs `Empty` ne portent jamais de valeur.

## 3. Les 32 valeurs

**11 valeurs sans dimension** — c'est là que vit le français, pas dans une dimension `fr-FR` :

| Champ | Valeur |
| --- | --- |
| `Title` | La dette d’irréversibilité du discours : une prédiction posée sur le corpus d’Argumentum (88 c.) |
| `UrlKey` | `la-dette-d-irreversibilite-du-discours-une-prediction-posee-sur-le-corpus-d-argumentum` (86 c.) |
| `Date` | 2026-11-08T00:00:00 |
| `ShowFrom` | 2026-11-08T00:00:00 |
| `ShowTo` | 2226-11-08T00:00:00 |
| `Image` | URL absolue `https://…` (138 c.) |
| `CropAnchor` | `middlecenter` |
| `Lightbox` | `True` |
| `ShowTeaserInDetail` | `True` |
| `Teaser` | 396 c., sha256[:16] `613a0c1bf1ef365c` |
| `Content` | 6 350 c. de HTML, sha256[:16] `3a3f09527edde666` |

**21 valeurs dimensionnées** — `Title`, `Teaser`, `Content` dans les **7 autres langues**, chaque valeur portant
une ligne `TsDynDataValueDimension` (une langue par valeur, `ReadOnly=False`) :

| Langue | `Title` (c.) | `Teaser` (c.) | `Content` (c., sha256[:16]) |
|---|---:|---:|---|
| en | 83 | 381 | 6 192 — `3944cc3c937fdb74` |
| ru | 76 | 363 | 6 042 — `ad67c801f91f2751` |
| pt | 92 | 397 | 6 179 — `143111de7288e0ce` |
| es | 97 | 416 | 6 441 — `e6263f78bfe7ea0b` |
| ar | 56 | 259 | 5 274 — `a40aaf9ea4e0c09b` |
| fa | 66 | 334 | 5 748 — `c8c62073f72b81fb` |
| zh | 31 | 113 | 3 242 — `850caf0091d21d1a` |

Les titres des 7 langues sont recopiés au relevé JSON (mêmes empreintes que ci-dessus) ; le `Teaser` zh (113 c.)
tient sous le seuil de recopie et y figure verbatim. **24 valeurs de texte pour 8 langues** = 3 champs × 8
(1 sans dimension + 7 dimensionnées).

## 4. Les langues

| Dimension | `ExternalKey` | Langue du portail |
| --- | --- | --- |
| 30 | `fr-FR` | fr-FR |
| 31 | `en-US` | en-US (repli : fr-FR) |
| 32 | `ru-RU` | ru-RU (repli : en-US) |
| 33 | `pt-BR` | pt-BR (repli : en-US) |
| 34 | `es-ES` | es-ES (repli : en-US) |
| 35 | `ar-SA` | ar-SA (repli : en-US) |
| 36 | `fa-IR` | fa-IR (repli : en-US) |
| 37 | `zh-CN` | zh-CN (repli : en-US) |

Le portail déclare 8 langues. La base porte 13 dimensions réparties sur 3 zones ; celle de l'app 52 (zone 3) en
compte **9** : la racine de culture (5), `fr-FR` (30) **inutilisée par cette entité**, et les 7 langues
ci-dessus. **Le français de l'entité n'est pas sur la dimension 30 : il est sans dimension** — c'est le défaut
de la zone que les autres langues surchargent. Reproduire le français « comme les autres » (dimension 30)
produirait une entité qui s'affiche, mais dont la forme ne serait pas celle observée.

## 5. État publié

Une seule ligne, `IsPublished=True`, `TargetTypeId=1` (`Default`), `Version=1`, pas de jumeau brouillon
(`PublishedEntityId` vide), pas de ligne d'historique. La catégorie de l'article est une **relation** :
`AttributeId` 1740 (`Categories`) → entité **11896**, type `Category`, GUID
`B30860BD-A12B-4CD4-8C59-E755C3C2F5A3`, publiée, `Name` = « Évolution » (8 langues, `UrlKey` `evolution`).
Aucune relation entrante.

## 6. Liens page et module

Deux modules portent l'app 52 (réglage `TsDynDataApp` = GUID d'app `FEE52B41…D12C`, celui de `TsDynDataApp.Name`) :

| Module | Définition | Onglet | Page | URL localisée |
| --- | --- | --- | --- | --- |
| 588 | 140 « App » (`2sxc-app`, DesktopModule 94) | 148 | « Actus » (`//Actus`, publiée) | `/actus` — fr-FR, HTTP 200 |
| 590 | 140 « App » | 138 | « Argumentum » (`//Argumentum`, accueil) | — |

Les deux modules sont dans `ContentPane` (ordre 1 et 11), `Visibility=0` (affiché), sans `CultureCode`
propre. Les vues de l'app comptent 6 entités `ViewConfiguration` ; celle de la liste « Dernières nouvelles » est
`438836CC-C11A-4B56-B81C-9919E8BD44F1` (`Title` en 8 langues, `ItemsInPage=10`, `ShowPagination=True`).

**Réglage `TsDynDataContentGroup` :** les deux modules en portent un (GUID `be083cac…`, `f0e52c8f…`), mais
**aucune ligne de `TsDynDataEntity` ne porte ces GUID** (ni `EntityGuid`, ni `KeyGuid`), et **aucune table
`%ContentGroup%`** n'existe dans les tables lues. Le regroupement de contenu de module n'est donc pas
matérialisé dans ce que la base montre ; il n'est pas nécessaire à la création d'une entité.

## 7. Ce que P23-97 doit écrire pour l'article 8

1. **Une transaction** (`TsDynDataTransaction` : horodatage + marque d'outil en `User`), puis **une ligne**
   `TsDynDataEntity` (`ContentTypeId=325`, `TargetTypeId=1`, `Version=1`, `AppId=52`, `EntityGuid` neuf,
   `IsPublished=1`, `TransCreatedId`=`TransModifiedId`=la transaction, `Owner` de forme `dnn:userid=<n>`,
   `Json` NULL).
2. **11 valeurs** (`TsDynDataValue`) : `Title` fr + 8 scalaires + `Teaser` fr + `Content` fr.
3. **21 valeurs dimensionnées** : 3 champs × 7 langues, chacune suivie d'une ligne
   `TsDynDataValueDimension` (`ReadOnly=0`).
4. **Une relation** `Categories` (`AttributeId=1740`, `ParentEntityId`=nouvelle entité, `ChildEntityId`,
   `SortOrder=0`).
5. **Rien d'autre** : ni `Json`, ni historique, ni groupe de contenu.

**Écart mesuré entre le registre et la base :** le registre (`docs/dnn-localization/eav-content.csv`) porte
**6 champs / 27 cellules** pour cet GUID (`Title`, `Image`, `CropAnchor`, `Teaser`, `Content`, `UrlKey`) ; la
base en porte **32 valeurs**. Les **5 champs manquants au registre** sont `Date`, `Lightbox`,
`ShowTeaserInDetail`, `ShowFrom`, `ShowTo`, et la **relation `Categories` n'y figure pas non plus** (c'est un
entrefilet, pas une cellule). Une création pilotée par le seul registre produirait une entité complète en
langues mais **sans dates ni visibilité dans le temps** — à compléter côté P24-120 ou à décider.

**Le contenu, et pas seulement les champs (mesuré le 2026-12-14 ; précision du 14/12 au soir, §11) :** les 16
cellules `Teaser` et `Content` du registre ont toutes changé au merge de P24-100 (#2571, `c18dd522`, 11/12) et
n'ont pas bougé depuis. Comparées à ce que sert la base : **15 cellules sur 16 diffèrent par la longueur**
(`Teaser` en garde la même, 381 c.) et **9 sur 9 par l'empreinte** — les 8 `Content` et `Teaser` fr, seules
cellules pour lesquelles ce relevé porte un sha256[:16] (celui du registre ≠ celui du relevé). La 16ᵉ,
`Teaser` en, a la même longueur (381 c.) et pas d'empreinte côté base : qu'elle diffère **s'en déduit** — sa
cellule a changé à `c18dd522`, et la base sert le texte d'avant sur les 9 cellules empreintées — elle ne se
lit pas directement mais **par inférence**. Pour ces 16 cellules, le registre et la base servent donc deux
textes différents : un `plan` piloté par le registre écrira autre chose que ce que ce relevé mesure dans la
base.

## 8. Ce que ce relevé ne prouve pas

- **Le rendu** : que l'article s'affiche sur `/actus` (c'est l'affaire d'un relevé HTTP, pas de la base).
- **La sémantique 2sxc** des lignes : qu'un `TargetTypeId=1` signifie « publié sans brouillon » au-delà de ce
  que la ligne montre.
- **Le stockage des groupes de contenu** : absence mesurée dans les tables lues, pas preuve qu'il n'existe
  nulle part.
- **Le comportement de l'interface** : qu'une création par l'UI écrive les mêmes lignes (l'historique absent
  et la marque d'outil suggèrent l'inverse, sans le prouver).

## 9. Reproduire

```bash
python -X utf8 -I tools/2471-w271-news-anatomy.py --selftest    # 112/112, hors ligne (§11)
python -X utf8 -I tools/2471-w271-news-anatomy.py releve \
  --config <web.config servi> --out <répertoire hors dépôt et hors arbre servi>
# témoins du selftest : copies mutées, hors ligne (§11)
python -X utf8 -I tools/2471-w273-temoins.py --outil tools/2471-w271-news-anatomy.py \
  [--avant <git show bfe71be2:tools/2471-w271-news-anatomy.py>]   # TEMOINS: 20/20 conformes
```

Lecture seule par construction : tout SQL passe par la garde `select_seul` (un `SELECT` par lot, refus avant
la base — **33 cas de lots d'auto-test, 28 refus et 5 acceptations** depuis le 14/12, §11 : commentaires,
`OPENQUERY`/`OPENROWSET`, `NEXT VALUE FOR` et `GO` seul sur sa ligne refusés en plus), et le lecteur ouvre une
transaction `READ UNCOMMITTED` **toujours annulée** (`finally`), jamais commitée. L'auto-test exerce aussi
`run_query` (faux processus), le script du lecteur joué **tel quel dans PowerShell sur une connexion factice**
(l'annulation est vue dans le journal de la connexion, pas seulement lue dans le texte) et `releve` entier
sur des réponses factices (28 lots). Depuis le 14/12 les témoins par mutation sont **versionnés**
(`tools/2471-w273-temoins.py`, 20 copies, 20 conformes) : le banc de 28 mutations du 13/12, non versionné,
n'est plus la seule mesure des rouges.
La porte `--out` refuse un chemin réseau, l'arbre servi et le dépôt — le relevé ne s'écrit jamais là où il
pourrait être publié par accident.

## 10. Essai à blanc de l'outil P23-97 sur cette base (2026-12-14)

**Grain :** l'item 2 du §10 de `2471-p23-97-creation-news-article-8-2026-12-13.md` (PR #2602) — « web2 : essai à
blanc `inventaire` (puis `plan`) sur la base servie, avec le `web.config` de celle-ci ». **Mesures :**
2026-12-14T00:29:59Z → 00:50:18Z, sur la base servie, avec son `web.config` (76 373 o, sha256[:16]
`0fdc38098c36e958`, mtime `2026-12-10T00:09:18Z`, inchangés d'un bout à l'autre). **Outil essayé :** blob
`92ca5d7d17099a033d3352791a169aca5f044e8c` (tête `46f465bc` de la PR #2602 ; octets contrôlés par
`git hash-object` sur une copie, la PR n'étant pas fusionnée). Aucune écriture, aucun geste sur le site.

**Tête de #2602 depuis :** `80876710` (04:56Z), puis `8a7e481f` (mesuré le 14/12 18:32Z) — la mesure du §10.1
porte sur le blob `92ca5d7d`, et le §10.3 (26/26 de l'auto-test de l'outil sous trois mutations) est daté de
ce même blob : **à relire après la fusion de #2602**, à ne pas tenir pour l'état actuel de l'outil P23-97.
**Relecture du 2026-12-16 :** faite sur le blob fusionné `8c4aaea1` (§12).

### 10.1 Ce que l'outil rend

| Commande | Sortie | Code |
| --- | --- | ---: |
| `inventaire` | 16 lignes `News` / 15 GUID ; 6 catégories | 0 |
| `plan --guid <GUID neuf>` | `REGISTRE INCOMPLET` : les six cellules absentes sont nommées (`Title`, `Teaser`, `Content`, `Image`, `CropAnchor`, `UrlKey`) | 1 |
| `plan --guid <GUID de l'article 6>` | `GUID DEJA PRESENT` | 1 |

Les deux refus sont ceux que le doc §8 de P23-97 annonce. Le refus `REGISTRE INCOMPLET` n'arrive qu'après les
lectures de l'état des lieux et de la catégorie : un lot en échec aurait rendu `LECTURE ECHOUEE` à la place.

**Recoupement avec un second instrument.** L'inventaire de l'outil et l'instrument W2-71 rendent le **même
ensemble d'identités** pour les 16 lignes `News`, et les **mêmes triplets** (`EntityId`, `UrlKey`, nombre de
news) pour les 6 catégories. L'état que le mode `plan` lit sans erreur est, mesuré par l'instrument W2-71 : type
325 en zone 3 ; 17 attributs, dont les **12** que le plan écrit ou relie sont tous présents (`Title` 1738, `Date`
1739, `Categories` 1740, `Image` 1742, `CropAnchor` 1743, `Lightbox` 1744, `Teaser` 1746, `ShowTeaserInDetail`
1747, `Content` 1748, `ShowFrom` 1751, `ShowTo` 1752, `UrlKey` 1754) ; dimensions 30 `fr-FR` à 37 `zh-CN` (§4) ;
catégorie `evolution` = 11896, 7 news (§5).

**L'inventaire compte aussi les lignes supprimées.** Des 16 lignes `News`, **12 sont vivantes** (32 valeurs
chacune) et **4 supprimées logiquement** (`TransDeletedId` 511, 510, 509, 551 ; 0 valeur) ; des 6 catégories,
**5 vivantes** et **1 supprimée** (9503, `TransDeletedId` 523 ; 0 valeur). Un décompte lu comme « nombre
d'actualités » doit retirer ces lignes.

### 10.2 Rien n'a bougé — témoin indépendant

Six instantanés (T0 à T5) pris par l'instrument W2-71 (`select_seul` + `run_query`, §9) avant et après chaque
commande, **tous identiques** : pour 6 tables, le nombre de lignes, l'identité max et l'empreinte du
multiensemble des `BINARY_CHECKSUM(*)` ; pour le quartier `News` de l'app 52 (16 lignes d'entité, 384 valeurs,
252 dimensions, 16 relations, toutes colonnes hachées) ; l'état de 10.1 ; la fiche du `web.config`.

| Table | Lignes | Identité max |
| --- | ---: | ---: |
| `TsDynDataEntity` | 11 587 | 12 041 |
| `TsDynDataValue` | 16 297 | 30 400 |
| `TsDynDataValueDimension` | 7 030 | 30 399 |
| `TsDynDataRelationship` | 2 403 | 12 026 |
| `TsDynDataTransaction` | 872 | 879 |
| `TsDynDataHistory` | 12 299 | 36 847 |

Ils diffèrent de la préproduction de po-2023 (`[11550, 16257, 6987, 2403, 866]`, doc §5 de P23-97) : deux bases,
deux comptes — un compteur copié de l'une ne vaut pas pour l'autre. Chaque ligne se re-mesure par un `SELECT`
seul : `SELECT <identité> AS id, BINARY_CHECKSUM(*) AS ck FROM <table>`, l'identité étant `EntityId`, `ValueId`,
`ValueId`, `ParentEntityId`, `TransactionId`, `HistoryId`.

Ce que le témoin a été exercé à voir : un instantané falsifié d'une ligne est déclaré `ECART` (code 1), et la
somme de contrôle SQL rend deux valeurs différentes pour `'x'` et `'y'` (`SELECT` de constantes). Ce qu'il n'a
pas été exercé à voir : une ligne **modifiée** sur cette base — aucune écriture n'y est autorisée ; la détection
d'une modification repose sur `BINARY_CHECKSUM`, elle n'a pas été répétée ici.

### 10.3 Garde structurelle de l'outil (hors ligne, sur le texte source)

Sur ce blob : le lecteur ne contient aucun `Commit(`, annule dans `finally`, ouvre en `ReadUncommitted` ;
`run_select` appelle `verifie_select_seuls` avant de lancer le lecteur ; les modes `inventaire` et `plan`
rendent la main sans appeler `run_ecriture`, et aucun appel de leur fermeture transitive n'y atteint. **7
mutations posées, 7 vues** (Commit à la place de Rollback, garde retirée, `run_ecriture` injectée dans `plan`
puis dans l'état des lieux, `DELETE` retiré des mots refusés, `plan` qui tombe dans `repetition`, un lot non
`SELECT` accepté). **L'auto-test de l'outil lui reste à 26/26 sous trois de ces mutations** (Commit, garde
retirée, chute dans `repetition`) : hors ligne par construction, il ne couvre pas le contrat « lecture seule ».
C'est une remarque de revue passée sur la PR #2602 — aucun défaut constaté de ce chef sur ce blob.
**Re-mesuré le 2026-12-16 sur le blob fusionné `8c4aaea1` : §12.**

### 10.4 Non fait

`plan --remplissage`, `repetition` et `retour-arriere` sur la base servie : non assignés, et le doc §8 de P23-97
réserve `--remplissage` à la répétition. Le plan complet (11 + 21 valeurs sur les identités de cette base) reste
à produire quand P24-120 fournit le GUID de l'article 8 et sa ligne de registre.

## 11. Incrément du 2026-12-14 — garde durcie, auto-test étendu, témoins versionnés (W2-73)

Suite de la contre-revue po-2024 du 14/12 (06:19Z puis 10:58Z) : points D, E, F, la ligne du §10 et la
précision du §7 sur la 16ᵉ cellule (`Teaser` en, « par inférence »). **Tout est hors ligne** (aucune base,
aucun réseau) ; aucune mesure de la base n'est refaite ici.

**D — la garde `select_seul` refuse aussi ce qu'un `SELECT` seul peut cacher :** commentaire (`--`, `/*`,
`*/`), appel à un serveur lié (`OPENQUERY`, `OPENROWSET`, `OPENDATASOURCE`, `OPENEXECUTE`), lecture d'une
séquence (`NEXT VALUE FOR`), `GO` seul sur sa ligne — cherchés hors littéraux, les commentaires refusés
**avant** cette lecture (une apostrophe dans un commentaire désoriente la lecture des littéraux : c'est là
qu'un `DELETE` se cachait). Un mot ou un appel dans une chaîne SQL reste accepté (`N'UPDATE'`,
`N'OPENQUERY(…)`).

**E — l'auto-test couvre les trous mesurés par po-2024 :**

- **33 lots : 28 refus, 5 acceptations** — dont les **9 lots sans `SELECT` ni mot d'écriture** que la seule
  clause d'entrée refuse (`PRINT`, `WAITFOR DELAY`, `SET IDENTITY_INSERT`, `DBCC CHECKIDENT`, `KILL`,
  `CHECKPOINT`, `SHUTDOWN`, `SET TRANSACTION ISOLATION LEVEL`, `DECLARE @t TABLE`) et les **6 lots piégés**
  que la garde du 13/12 acceptait (2 commentaires, `OPENQUERY`, `OPENROWSET`, `NEXT VALUE FOR`, `GO`) ;
- **`run_query`** exercée (faux processus : lignes vides ignorées, `NULL` distinct), puis le script du lecteur
  joué **tel quel dans PowerShell** sur une connexion factice — 7 cas : ordre connexion → transaction
  `ReadUncommitted` → commande, lot lié à la transaction (timeout 600), annulation après lecture, connexion
  fermée, `NULL` vs chaîne vide, puis l'échec (annulation et fermeture quand même, arrêt qui le dit et non
  liste vide, mot de passe masqué dans le message) ;
- **`releve` entier sur réponses factices** (28 lots) : entité/type/valeurs/langues, `CONVERT` du GUID dans un
  seul lot, deux `LEFT JOIN`, tri `SortOrder` seulement quand le census le porte, `Owner`/`User` par leur
  forme, date ISO, relation et cible, module retenu par l'app et le groupe, tables DNN par le préfixe lu dans
  `sys.tables`, dossier servi mesuré fichier par fichier, les 15 sections du rapport, section refusée rendue
  `{"ERREUR": …}` et non `[]`, zéro entité → arrêt `AUCUNE ENTITE` et non dossier vide.

**F :** imports `csv` et `io` retirés (0 occurrence).

**Mesures (14/12, hors ligne).** `--selftest` : **112/112, rc 0** (73/73 sur la tête de master `bfe71be2`).
Témoins versionnés `tools/2471-w273-temoins.py` : **20 copies, 20 conformes, rc 0** (chaque copie sous
`<dossier>/NN/tools/`, avec `458-eav-content-export.py`). Trois mutations montrent ce que l'outil d'avant ne
voyait pas — sur lui, 73/73 et 0 ECHEC ; sur l'outil éprouvé : clause d'entrée retirée **17**, annulation
morte `if ($false) { $tx.Rollback() }` **3** (son épinglage texte restait vert), échec de lecture rendu liste
vide **1**. Autres mutants de l'outil éprouvé : refus des commentaires retiré 3, serveur lié 3, séquence 2,
`GO` 2, section rendue vide 1, `AUCUNE ENTITE` retiré 1, `CONVERT` retiré 1, `LEFT JOIN` → `JOIN` 1, tri
retiré 1, `COMMIT` au lieu d'annulation 3, masque retiré 2, `User`/`Owner` en clair 2.

**Ce que ces mesures ne prouvent pas.** La base servie (aucun relevé rejoué ici), le rendu, l'effet d'une
écriture. La connexion factice n'est pas SQL Server : elle vérifie l'ordre des appels et les effets du script
du lecteur, pas la sémantique de `BeginTransaction` côté serveur. Les autres survivantes « détails » listées
par po-2024 (entrée `zh-CN`, `resolve()`, délai du lecteur, mode et seuil par défaut, table vide) n'ont pas
été re-mutées ici ; les deux écarts de sa fabrication (coupe de profondeur d'`arbore`, racine du dépôt tuée
par `FileNotFoundError`) ne sont pas traités davantage.

## 12. Relecture du §10.3 sur #2602 fusionnée (2026-12-16, web2)

La note du §10 demandait de relire le §10.3 après la fusion de #2602 (squash `362a819d`, 15/12 04:25:40Z).
Sur `master` (`f0af005c`), l'outil est le blob **`8c4aaea1`** — `git rev-parse
f0af005c:tools/2471-p23-97-news-creation.py` — et non plus `92ca5d7d` : **+128 / −13 lignes** (`git diff
--stat 46f465bc f0af005c -- tools/2471-p23-97-news-creation.py`). L'écart vient de la revue web2 du 14/12
(commit `80876710`) : UrlKey et GUID vérifiés avant tout SQL, comptage des lignes vivantes par
`TransDeletedId`, auto-test étendu de 26 à 41 contrôles, dont trois contrôles structurels sur le texte
source de l'outil.

**Tout hors ligne** (aucune base, aucun réseau, aucun geste sur le site) ; la copie éprouvée est le blob
extrait par `git cat-file blob 8c4aaea1…` (empreinte de blob recomposée contrôlée égale). Re-mesures du
2026-12-16 :

- **auto-test de l'outil** sur le blob fusionné : `python -I tools/2471-p23-97-news-creation.py --selftest`
  → **41/41, rc 0**.
- **garde structurelle** : les faits du §10.3 tiennent sur le blob fusionné — `PS_LECTEUR` sans `Commit`,
  annulant dans `finally`, ouvrant en `ReadUncommitted` ; `run_select` appelle `verifie_select_seuls` en
  première instruction ; `inventaire` et `plan` n'atteignent `run_ecriture` ni directement ni par
  fermeture transitive (préfixe de `main` et corps des branches parcourus) ; la garde refuse `DELETE`,
  lot mixte, `UPDATE`, le mot `DELETE` dans un `WITH`, et un lot non `SELECT` (`WAITFOR DELAY`), et
  accepte deux `SELECT`.
- **7 mutations posées sur ce blob, 7 vues** : Commit à la place de Rollback, garde retirée de
  `run_select`, `run_ecriture` injectée dans la branche `plan` puis dans `etat_des_lieux`, `DELETE` retiré
  des mots refusés (vu par `WITH c AS (DELETE FROM TsDynDataValue) SELECT 1`), `plan` qui tombe dans
  `repetition` (branche sans `return`), lot non `SELECT` accepté (vu par `WAITFOR DELAY '00:00:01'`).
- **auto-test de l'outil sous chacune des 7 mutations** : **3 sur 7 le font échouer** — 40/41, rc 1 pour
  Commit (`PS_LECTEUR : ROLLBACK, jamais COMMIT`), garde retirée (`run_select : garde en premier`), chute
  dans `repetition` (`plan : branche termine par return`). C'est l'écart que le §10.3 relevait (26/26 sous
  ces trois mutations sur l'ancien blob) : il est comblé sur le blob fusionné par les trois contrôles
  structurels ajoutés à l'auto-test. **4 restent invisibles à l'auto-test** (41/41, rc 0) : injection de
  `run_ecriture` dans `plan` ou dans `etat_des_lieux`, `DELETE` retiré des mots refusés, lot non `SELECT`
  accepté.

**Ce que cette relecture ne prouve pas.** Un comportement de la base servie : aucune requête n'a été
jouée ici. Les mutations sont posées à la main sur une copie hors dépôt, sans banc versionné (celui du
13/12 ne l'était pas non plus) ; un mutant que les contrôles ci-dessus ne voient pas n'est pas exclu.
