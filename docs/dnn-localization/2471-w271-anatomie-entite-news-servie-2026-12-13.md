# Anatomie d'une entité `News` servie — app 52, article 6 (W2-71)

**Grain :** W2-71 (#2471), lecture seule. **Relevé de référence :** 2026-12-13T22:18:08Z, sur la base servie.
**Instrument :** `tools/2471-w271-news-anatomy.py` (ce dépôt), mode `releve`.
**Destinataire :** P23-97 — dessiner la création de l'entité `News` de l'article 8 en reproduisant cette forme.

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
**15 GUID distincts** (un GUID y porte deux lignes) — dont celle de l'article 6.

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
| `Title` | La dette d'irréversibilité du discours : une prédiction posée sur le corpus d'Argumentum (88 c.) |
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
python -X utf8 -I tools/2471-w271-news-anatomy.py --selftest    # 73/73, hors ligne
python -X utf8 -I tools/2471-w271-news-anatomy.py releve \
  --config <web.config servi> --out <répertoire hors dépôt et hors arbre servi>
```

Lecture seule par construction : tout SQL passe par la garde `select_seul` (un `SELECT` par lot, refus avant
la base — 14 cas d'auto-test), et le lecteur ouvre une transaction `READ UNCOMMITTED` **toujours annulée**
(`finally`), jamais commitée. Le contrôle par mutation (28 mutations sur copies, 28 rouges attendus) couvre
garde, lecteur, réduction, porte de sortie et résolution de tables. La porte `--out` refuse un chemin réseau,
l'arbre servi et le dépôt — le relevé ne s'écrit jamais là où il pourrait être publié par accident.
