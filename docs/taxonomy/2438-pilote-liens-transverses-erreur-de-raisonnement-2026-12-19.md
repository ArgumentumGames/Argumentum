# #2438 — pilote de requalification des liens transverses : la famille « Erreur de raisonnement »

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Lane :** po-2024 · **Date :** 2026-12-19 · **Révision :** 2026-12-21 (§9)
**Base mesurée :** `master` `c3b5ab2a` · **Statut :** proposition en lecture seule — **aucune cellule du CSV n'est modifiée par ce dossier**.

Ce dossier est le **second pilote** de #2438, demandé à la lane par l'ordre du pool
([#458](https://github.com/ArgumentumGames/Argumentum/issues/458), point 11 de l'ordre po-2024) :
« le pilote de la famille suivante — document seul, même méthode que celui d'“Abus de langage” ».
Il **n'ouvre aucune PR CSV**. Il applique la grille **sans la réécrire** : le sens des huit verbes
est celui du premier pilote
([`2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md`](2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md), §3),
validé le 06/12 et précisé par sa contre-lecture (§9) et son arbitrage (§10).

La famille lue est **« Erreur de raisonnement »** (racine `4`) : 102 nœuds, 24 cartes,
**29 liens sortants**. C'est la plus petite famille qui porte encore des liens : les six autres
en portent 210, 134, 64, 55, 46 et 30, la racine 0 (**mesuré** sur `c3b5ab2a`, par famille
d'origine). Les **30 liens entrants** depuis d'autres familles restent hors périmètre : ils
seront relus avec la famille qui les porte.

---

## 1. Ce que ce pilote fait, et ce qu'il ne fait pas

**Il fait :**

1. il rend **29 verdicts**, un par lien sortant, selon la grille validée le 06/12 (§5) ;
2. il nomme **quatre rencontres** : des cas où la grille validée ne tranche pas d'elle-même, ou
   où elle est tranchée par le code plutôt que par son sens (§4) ;
3. il mesure ce que la couche porte **au-delà du pilote** quand le pilote révèle un défaut de
   couche (§6.2) ;
4. il relève, **sans les trancher**, ce que la lecture des définitions impose de constater : un
   sous-arbre dupliqué entre deux familles, trois nœuds d'une même branche qui disent la même
   inférence (§6.4).

**Il ne fait pas :**

- il ne change **aucune** cellule des CSV (ni Fallacies, ni Virtues) ;
- il ne régénère ni carte mentale, ni OWL, ni copie de production ;
- il ne redéfinit **pas** les huit verbes (§3 est un renvoi) ;
- il ne tranche pas les **doublons** de nœuds qu'il constate : fusionner deux positions est un
  changement de taxonomie, qui appartient à l'owner (§6.4) ;
- il ne juge pas les liens **entrants** (30) ni les cinq autres familles non pilotées
  (509 liens sortants).

---

## 2. Le corpus mesuré

Un lien est une entrée d'une cellule `crossLink_*` ; une cellule peut en porter plusieurs,
séparés par `;`. La cible est le **`path`** taxonomique (par exemple `4.2.2.2.4`), jamais le
`PK` — les 29 cibles du pilote se résolvent toutes en `path`, aucune n'est non résolue (sur la
couche entière : 0 jeton non résolu sur 568), et aucun jeton n'est en outre le `PK` d'un
**autre** nœud que sa cible (contrôle d'ambiguïté : 0 cas). **Mesuré.**

Le fichier lu est le blob `e632a90580f33d193da57f350b88a8456683c142`, d'empreinte SHA-256
`6cb16798376ad925f5b0a139970a557bb4465d2c38141d69737e3a4a63a348b8` : 1 408 lignes, 1 408 nœuds,
175 cartes, 568 liens. **Mesuré** (commande de rejeu en fin de section).

| verbe (colonne) | libellé affiché sur la carte | liens dans la famille |
|---|---|---:|
| `crossLink_Leverages` | exploite | 12 |
| `crossLink_IsRelatedTo` | est apparenté à | 8 |
| `crossLink_Inverts` | inverse | 4 |
| `crossLink_Opposes` | s'oppose à | 3 |
| `crossLink_Allows` | permet | 2 |
| `crossLink_Mirrors` | reflète | 0 |
| `crossLink_PredatesOn` | précède | 0 |
| `crossLink_Denounces` | dénonce | 0 |
| **total** | | **29** |

Les libellés sont ceux des cartes servies ; le test visuel les épingle mot pour mot
([`MindmapWrapperCapabilitiesTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.VisualTests/MindmapWrapperCapabilitiesTests.cs),
dictionnaire `verbs` français, ligne 1855). **Mesuré.**

**Où les 29 liens tombent** (**mesuré**) :

- **hiérarchie** — 16 joignent deux **frères** (même nœud parent), 13 sortent de la hiérarchie ;
  aucun ne joint un ancêtre à son descendant, aucun ne boucle sur lui-même ;
- **symétrie** — 14 sont sous un verbe **dirigé** (`exploite` 12, `permet` 2) ; 15 sous un verbe
  **symétrique** (`est apparenté à` 8, `inverse` 4, `s'oppose à` 3), dont 4 ont leur **retour
  stocké au même verbe** (deux paires : §6.3).

Rejouer les comptes : `git show c3b5ab2a:"Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv" | sha256sum`
(doit rendre l'empreinte ci-dessus), puis lire avec `csv.DictReader` (`utf-8-sig`, `newline=''`),
compter les entrées non vides après découpage sur `;`, résoudre chaque cible sur la colonne
`path`, et garder les liens dont la source commence par `4.`.

**Deux colonnes voisines ne portent aucune annotation exploitable** — à ne pas prendre pour un
verdict antérieur :

- `type lien transverse` : **0 valeur sur 102** nœuds de la famille ; l'instrument peut dire
  « 1 » ailleurs — 3 valeurs sur 1 408 dans le corpus (`1.1.3`, `2.2.3.1.4`, `6.2.3.4.1`, toutes
  « Opposé ») — il dit « 0 » ici ;
- `+liens transverses` : 8 cellules non vides sur 102 (52 sur 1 408), mêlant des `path` et de la
  prose libre : `4.1.1` (quatre `path`, dont `2.1.1.2` deux fois), `4.1.2.6` (`3.2.2.3`),
  `4.2.3.5` (`5.3.1.1.2`), `4.3.1` (`3.1.1.1.1.2`), `4.3.1.1.4` (`1.3.2`), `4.3.1.2`
  (« Faux équilibre »), `4.3.3` et `4.3.3.1.1.1` (les mêmes trois `path`). Sept de ces quatorze jetons d'allure
  `path` ne sont le `path` d'aucun nœud du corpus — `5.3.1.1.2`, `1.1.3.2.1`, `4.3.3.5.1`,
  `5.3.2.4.1` — : la colonne porte des références périmées (**mesuré** ; sur la couche entière,
  8 des 55 jetons d'allure `path` de cette colonne). La cellule de
  `4.1.2.6` répète la cible `3.2.2.3` que le verdict 04 propose de descendre ;
- les deux colonnes sont mappées dans
  [`Fallacy.cs`](../../Generation/Converters/Argumentum.AssetConverter/Entities/Fallacy.cs)
  (propriétés `PlusLienstransverses`, `TypeLienTransverse`, lignes 173–174 ; deux lignes `Map`,
  314–315) et **lues par aucun autre code** (`git grep` des deux noms : 4 occurrences, toutes
  dans ce fichier). **Mesuré.**

---

## 3. Le sens des huit verbes — renvoi

Les huit définitions, leur direction, leur symétrie et leurs exemples réels sont ceux du §3 du
premier pilote, validés le 06/12 : ce dossier ne les réécrit pas. Trois traits décident des
verdicts qui suivent, et les deux premiers sont **mesurés dans le code** :

- **symétrie** — `Opposes`, `Inverts`, `Mirrors`, `IsRelatedTo` sont déclarés symétriques
  ([`CrossLinkResolver.cs`](../../Generation/Converters/Argumentum.AssetConverter/Mindmapper/CrossLinkResolver.cs),
  lignes 24–27) ; `PredatesOn`, `Denounces`, `Leverages`, `Allows` ne le sont pas. Un verdict
  sur un verbe symétrique porte sur la **paire**, pas sur la seule cellule qui le porte.
- **interdit entre frères, pour deux verbes et pas un seul** —
  [`CrossLinkSiblingRedundancyTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.Tests/MindmapGeneration/CrossLinkSiblingRedundancyTests.cs)
  déclare `ResemblanceVerbs = { "Mirrors", "IsRelatedTo" }` (ligne 48) et exige **zéro lien entre
  frères** sous ces deux verbes (`ResemblanceVerbs_CarryNoSiblingLinks`, lignes 55–67,
  « ZERO tolerance »). Le premier pilote n'écrivait l'interdit que pour `est apparenté à`
  (§3.8) : le code l'étend à **`reflète`** — la grammaire #2539 le mesure (`P-FRE` = 0, §6.9).
  Les verbes de direction et de polarité sont hors de
  ce contrôle (`PartitionGuard_FlagsResemblanceOnly_NotDirectionOrPolarity`, lignes 69–70).
- **descendre la cible** — la grille offre ce verdict sans le définir. Ce pilote l'emploie au
  sens : *remplacer la cible par un de ses descendants qui porte le mécanisme que la source
  vise* (deux cas, 04 et 08).

---

## 4. La grille validée, et ce qu'elle rencontre ici

La grille de l'issue offre six verdicts — garder ; changer le verbe ; remonter la cible ;
descendre la cible ; remonter ou descendre la source ; retirer — et le septième validé le 06/12,
**inverser le sens**. Sur 29 liens, ce pilote emploie quatre d'entre eux : **garder** (11),
**changer le verbe** (3), **descendre la cible** (2), **retirer** (13). Trois verdicts restent
inutilisés — remonter la cible, remonter ou descendre la source, inverser le sens — et trois
verbes ne sont le verbe d'origine d'aucun lien de la famille (`précède`, `dénonce`, `reflète`).

**Quatre rencontres**, à valider avec les verdicts :

1. **Une cible large, et le verbe qui la lie (04, 08).** La cible stockée est un ancêtre large du
   nœud qui porte le mécanisme de la source ; descendre la cible est le même geste sur les deux
   liens. Le verbe, lui, se décide séparément, par l'épreuve de `reflète` : sur le n° 08, la
   descendante dit la même inférence que la source — le verbe devient `reflète` ; sur le n° 04,
   la descendante ajoute un sens que sa sœur contredit — le verbe reste `est apparenté à`
   (§9.2).
   Le 19/12, les deux liens portaient « descendre la cible, changer → reflète » ; la
   contre-lecture a fait tomber le second `reflète`.
2. **Deux verbes, une même épreuve (12).** L'épreuve de `reflète` est une substitution ; sur deux
   énoncés quantifiés, la substitution qui établirait `reflète` est *P* → non-*P*, c'est-à-dire
   l'axe même de `inverse`. Ici le code tranche : les deux nœuds sont frères, `reflète` y est
   interdit (§3), et le sens suit — mêmes mots, pôle opposé. La question reste ouverte pour un
   couple de ce type **hors hiérarchie**, où les deux verbes passeraient.
3. **Aucun verbe pour deux frères qui disent la même inférence (14).** Les deux définitions sont
   logiquement identiques (§6.4 C) : pas d'axe, donc pas d'`inverse` ; une identité n'est pas
   une substitution ; et les deux verbes de ressemblance sont interdits entre frères. Il ne reste
   que **retirer** — le lien est juste à enlever, le doublon qu'il révèle appartient à l'owner.
4. **Deux `permet` entre frères (09, 26).** L'épreuve de `permet` échoue sur les définitions
   (la réciproque n'est pas fausse) ; un lecteur pourrait défendre un sens faible — *laisse la
   place à*. Ce pilote retient **retirer** et signale les deux.

---

## 5. Les 29 verdicts

Chaque ligne cite les deux définitions par leurs fragments décisifs (entre « », tels qu'ils
figurent dans `desc_fr`) ; les titres reproduisent `text_fr`, apostrophes typographiques
comprises. « Frères » = même nœud parent dans le `path`. Quand le verdict propose
une autre cible, la colonne « cible » montre la cible **stockée** et la raison nomme la nouvelle.

| # | source (`path`) | verbe | cible (`path`) | verdict | raison |
|---|---|---|---|---|---|
| 01 | Pétition de principe analogique (4.1.1.4) | `Leverages` | Argument circulaire (4.1.1.1) | **garder** | frères, verbe dirigé ; l'analogie « suppose déjà la conclusion que vous cherchez à démontrer » : c'est le cercle même, où « chaque argument repose sur l’acceptation préalable de la conclusion » ; la cible existe sans l'analogie, l'inverse non. |
| 02 | Soutien infondé (4.1.1.5) | `IsRelatedTo` | Argument sorti de nulle part (1.1.3.5) | **garder** | expliquer « un phénomène dont l’existence n’est pas prouvée » et défendre « une proposition sans fondement » par « des arguments inventés de toutes pièces » relèvent d'un même défaut, la thèse qui devance sa preuve ; aucun verbe plus précis ne s'énonce avec une raison. |
| 03 | Sophisme de Spider-Man (4.1.2.2.1) | `IsRelatedTo` | Preuve anecdotique (1.1.2.1) | **garder** | les deux étendent la valeur d'une part à un tout, mais la source va de la partie au tout — « un élément d’une histoire est vrai, toute l’histoire l’est aussi » — et la cible du cas à la règle — « un événement isolé, qui ne suffit pas à démontrer une règle générale » ; deux schémas, `reflète` échoue, la parenté est le résidu exact. |
| 04 | Sophisme du joueur (4.1.2.6) | `IsRelatedTo` | Sophisme de la ruine du joueur (3.2.2.3) | **descendre la cible vers `3.2.2.3.2`, garder `est apparenté à`** | la cible stockée parle du « risque de perte totale à long terme », que la source ne dit pas ; la descendante directe `3.2.2.3.2` **Erreur du parieur** porte le mécanisme de la source — « une suite d’événements sans tenir compte de leur indépendance aléatoire » — en un sens seulement : « des écarts statistiques vont forcément se compenser lors de futurs événements aléatoires ». `reflète` échoue : la source est le genre, qui ne dit pas le sens que la cible ajoute — la sœur de celle-ci, `3.2.2.3.1` **Main chaude**, satisfait la source au même titre et dit le contraire ; les deux ne sont pas substituables (§9.2). Rencontre 1 (§4). Révisé le 2026-12-21. |
| 05 | Effet Pangloss (4.1.2.7) | `Leverages` | Affirmation du conséquent (4.1.2.1) | **garder** | frères, verbe dirigé ; expliquer « un événement fortuit comme s’il avait une cause significative », c'est faire ce que dit la cible : « déduisez une cause à partir de son effet, sans tenir compte des autres causes possibles ». La cible est le levier ; elle existe sans l'effet Pangloss. |
| 06 | Transposition impropre (4.2.1.1) | `Leverages` | L’un n’empêche pas l’autre (4.2.1.3) | **retirer** | frères ; nier « la conséquence d’une déduction logique » en niant « une condition suffisante » ne repose pas sur le fait de « traitez à tort deux propositions comme incompatibles » : deux erreurs de la logique propositionnelle, aucun levier de l'autre ; et les verbes de ressemblance sont interdits entre frères. |
| 07 | Déni de conjonction (4.2.1.3.2) | `Inverts` | Affirmation d’une disjonction (4.2.1.3.1) | **garder** | axe unique, ce que les deux propositions peuvent être ensemble : la cible nie qu'elles soient vraies ensemble (« deux options sont mutuellement exclusives alors qu’elles pourraient coexister »), la source oublie qu'elles peuvent être fausses ensemble (« en oubliant que les deux peuvent l’être ») ; pôles opposés, deux moitiés du parent `4.2.1.3` ; remplacer chaque proposition par sa négation échange l'une et l'autre (§9.1). |
| 08 | Preuve par l’exemple (4.2.2.1.1) | `IsRelatedTo` | Argument bâclé (1.1) | **descendre la cible, changer → reflète** | la cible stockée dit moins que la source — « à partir d’impressions ou d’anecdotes, sans preuve solide » — ; sa descendante `1.1.2.1` **Preuve anecdotique** dit la même inférence : « s’appuie sur un exemple ou quelques cas particuliers pour conclure à une règle générale » contre « un événement isolé, qui ne suffit pas à démontrer une règle générale ». Rencontre 1 (§4). |
| 09 | Suppression du quantificateur (4.2.2.1.3) | `Allows` | Sophisme existentiel (4.2.2.1.4) | **retirer** | frères ; « omettez de préciser le quantificateur concerné » n'ouvre pas la possibilité de supposer « qu’il existe des éléments dans l’ensemble » : la réciproque n'est pas fausse — l'existence peut être présupposée, quantificateur explicite ou non — et la source ne dit rien de l'existence ; verbes de ressemblance interdits entre frères. Rencontre 4 (§4). |
| 10 | Suppression du quantificateur (4.2.2.1.3) | `IsRelatedTo` | Glissement du quantificateur (5.3.1.2.1) | **garder** | deux défauts du quantificateur, de mécanismes distincts — « omettez de préciser le quantificateur concerné » contre « modifiez le sens d’une phrase en déplaçant les quantificateurs » ; ni levier, ni permission, ni schéma commun : la parenté est le résidu exact. |
| 11 | Contraposition illicite (4.2.2.2.2) | `Leverages` | Conversion illicite (4.2.2.2.1) | **garder** | frères, verbe dirigé ; la contraposition est « inverse la relation entre le sujet et le prédicat, puis y ajoute une négation » : son premier temps est le geste même de la cible ; la conversion existe sans la négation, l'inverse non. |
| 12 | Contraire illicite (4.2.2.2.3) | `Opposes` | Sous-contraire illicite (4.2.2.2.4) | **changer → inverse** | même axe, la polarité de l'énoncé quantifié, et même mouvement du particulier à l'universel : « puisqu’il est faux que tous les éléments ont une propriété, alors aucun ne l’a » (négatif → négatif) contre « puisque quelques éléments ont une propriété » puis « tous l’ont » (affirmatif → affirmatif) ; remplacer la propriété par sa négation rend l'une l'autre. Des pôles sur un axe unique appellent `inverse`, pas `s'oppose à` (contre-exemple validé, §3.5 du premier pilote). Rencontre 2 (§4). |
| 13 | Sous-contraire illicite (4.2.2.2.4) | `Opposes` | Contraste injustifié (4.2.2.2.7) | **changer → inverse** | même prémisse (« quelques éléments ont une propriété »), conclusions contradictoires : la source conclut « tous l’ont », la cible « il existe nécessairement des ’autres’ qui ne le sont pas ». Axe : ce que l'on tire de ‘certains’ — tout, ou le reste. Paire avec 15. |
| 14 | Superalternation illicite (4.2.2.2.6) | `Inverts` | Subalternation illicite (4.2.2.2.5) | **retirer** | frères ; les deux définitions disent **la même inférence** : « il est faux que tous ont une propriété » est « certains éléments n’ont pas une propriété », et « il est faux que quelques-uns l’ont » est « aucun ne l’a » (§6.4 C). Pas d'axe, donc pas d'`inverse` ; une identité n'est pas une substitution ; `reflète` et `est apparenté à` sont interdits entre frères : aucun verbe ne reste. Rencontre 3 (§4). |
| 15 | Contraste injustifié (4.2.2.2.7) | `Opposes` | Sous-contraire illicite (4.2.2.2.4) | **changer → inverse** | réciproque de 13, même paire : de « quelques éléments ont une propriété », la source conclut « il existe nécessairement des ’autres’ qui ne le sont pas », la cible « tous l’ont ». |
| 16 | Rationalisation (4.3.1.1.2) | `Leverages` | Donner de mauvaises raisons (4.3.1.1.4) | **retirer** | frères ; « des justifications peu sincères pour rendre une affirmation acceptable » ne repose pas sur « des arguments qui prouvent en réalité un point différent » : le défaut de la source est la sincérité, celui de la cible la pertinence ; l'épreuve de `exploite` échoue et les verbes de ressemblance sont interdits entre frères. |
| 17 | Hypothèse farfelue (4.3.1.1.2.1) | `Leverages` | Hypothèse farfelue (1.1.3.3.1) | **retirer** | même titre et définition identique mot pour mot à deux positions — « des explications invraisemblables sans avoir écarté les hypothèses plus probables » ; un sophisme n'exploite pas sa propre copie. Grain nommé : confluence (§6.4 A). |
| 18 | Familiarité étonnante (4.3.1.1.2.1.1) | `IsRelatedTo` | Familiarité inexpliquée (1.1.3.3.1.1) | **garder** | même famille de mécanisme, une information avancée alors que son accès est exclu — mais par deux critères dont aucun ne remplace l'autre : la source l'exclut en général (« des informations qui semblent impossibles à obtenir »), la cible par les dires du locuteur (« d’après vos propres déclarations, vous n’êtes pas censé détenir ») ; `reflète` échoue, la substitution ne conserve pas la forme de l'erreur (§9.2). Hors hiérarchie l'un de l'autre : `est apparenté à` passe le contrôle du code. Révisé le 2026-12-21. |
| 19 | Donner de mauvaises raisons (4.3.1.1.4) | `IsRelatedTo` | Argument des mauvaises raisons (1.3.2) | **retirer** | la ressemblance est dans le nom seul : la source défend une thèse par des arguments « qui prouvent en réalité un point différent », la cible rejette une position sur le soupçon que « le raisonnement ou les intentions de son auteur sont douteux » ; ni levier, ni permission, ni mécanisme commun. |
| 20 | Analyse défaillante (4.3.1.1.4.1) | `Leverages` | Analyse défaillante (1.3.2.1.1) | **retirer** | même titre et définition identique mot pour mot à deux positions — « un phénomène n’existe pas simplement parce que l’explication théorique proposée est incorrecte ou insuffisante » ; copie. Grain nommé : confluence (§6.4 B). |
| 21 | Acte de foi (4.3.1.3) | `Leverages` | Acte de foi (1.1.1.3) | **retirer** | même titre, définition à un mot près : « accepter une affirmation sans raison ni explication logique » contre « accepter une affirmation sans fournir de raison ni d’explication logique » ; un sophisme n'exploite pas sa paraphrase. Grain nommé : confluence (§6.4 A). |
| 22 | Substitut de preuve (4.3.1.4) | `Leverages` | Acte de foi (4.3.1.3) | **garder** | frères, verbe dirigé ; prétendre « fournir une preuve, sans jamais la présenter concrètement », c'est in fine demander d'« accepter une affirmation sans raison ni explication logique » : l'acte de foi est le levier du substitut, et il existe sans lui. |
| 23 | Substitut de preuve (4.3.1.4) | `IsRelatedTo` | Substitut de preuve (1.1.1.1.6.3) | **retirer** | même titre, même mécanisme à une tournure près : « fournir une preuve, sans jamais la présenter concrètement » contre « apporter une preuve, sans en fournir réellement » ; une paraphrase, pas un parenté. Grain nommé : confluence (§6.4 A). |
| 24 | Gish gallop (4.3.1.4.1) | `Leverages` | Gish gallop (2.3.2.3.2.2.1) | **retirer** | même titre, définition à deux mots près : « un flot rapide et continu d’arguments et d’affirmations » contre « un flot rapide et continu d’arguments et de réclamations » ; homonyme presque mot pour mot, pas un levier. Grain nommé : confluence (§6.4 A). |
| 25 | Gish gallop (4.3.1.4.1) | `Leverages` | Gish gallop (7.2.1.2.3) | **retirer** | même titre et définition identique mot pour mot à deux positions — « ce qui rend difficile une réfutation complète et réfléchie » ; copie. Grain nommé : confluence (§6.4 A). |
| 26 | Sophisme du faisceau d’indices (4.3.1.5) | `Allows` | Prémisses non pertinentes (4.3.1.1) | **retirer** | frères ; accumuler « plusieurs arguments faibles en espérant qu’ils forment ensemble un argument solide » n'ouvre pas la possibilité de s'appuyer sur des prémisses « qui ne soutiennent pas réellement votre conclusion » : un argument faible soutient sa conclusion, faiblement. L'épreuve de `permet` échoue ; verbes de ressemblance interdits entre frères. Rencontre 4 (§4). |
| 27 | Lecture mentale (4.3.1.6) | `Leverages` | Substitut de preuve (4.3.1.4) | **retirer** | frères ; la source — « supposez savoir ce que pensent les autres en vous fondant sur leur comportement ou leurs signaux non verbaux » — déduit de signes, elle n'annonce pas une preuve : elle ne repose pas sur « prétendez fournir une preuve, sans jamais la présenter concrètement ». L'épreuve de `exploite` échoue ; verbes de ressemblance interdits entre frères. |
| 28 | Conclusion affirmative à partir d’une prémisse négative (4.3.3.2.1) | `Inverts` | Conclusion négative à partir de prémisses affirmatives (4.3.3.2.2) | **garder** | axe unique, la polarité des prémisses et de la conclusion : « une conclusion affirmative si l’une de vos prémisses est négative » contre « conclure négativement si vos deux prémisses sont affirmatives » ; pôles opposés. |
| 29 | Conclusion négative à partir de prémisses affirmatives (4.3.3.2.2) | `Inverts` | Conclusion affirmative à partir d’une prémisse négative (4.3.3.2.1) | **garder** | réciproque de 28, même paire. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 11 | 38 % | 01, 02, 03, 05, 07, 10, 11, 18, 22, 28, 29 |
| retirer | 13 | 45 % | 06, 09, 14, 16, 17, 19, 20, 21, 23, 24, 25, 26, 27 |
| changer le verbe | 3 | 10 % | 12, 13, 15 (→ `inverse`) |
| descendre la cible | 2 | 7 % | 04 (le verbe ne change pas), 08 (verbe → `reflète`) |
| **total** | **29** | **100 %** | |

Par verbe d'origine (**dérivé** de la table du §5) : `Leverages` 12 (4 garder, 8 retirer) ;
`IsRelatedTo` 8 (4 garder, 2 retirer, 2 descendre la cible) ; `Inverts` 4
(3 garder, 1 retirer) ; `Allows` 2 (2 retirer) ; `Opposes` 3 (3 → `inverse`).

Trois écarts avec le premier pilote (ses comptes, §6.1, avant arbitrage) : **aucun `permet` ne
tient** (0 sur 2 ; il en tenait 4 sur 4) ; **aucun `s'oppose à` ne tient** (0 sur 3 ; sa famille
n'en portait aucun) — les trois sont des jumeaux polaires, qui demandent `inverse` ; **un tiers
des `exploite` tient** (4 sur 12 ; il en tenait 14 sur 27).

### 6.2 Les treize retraits se répartissent en trois causes

**Six liens joignent deux nœuds du même titre** (17, 20, 21, 23, 24, 25) : trois **copies**
(définition identique mot pour mot : 17, 20, 25) et trois **homonymes** presque mot pour mot
(21, 23, 24). Le lien ne dit pas une relation entre deux sophismes : il relie deux positions
d'un même sophisme. Retirer est juste dans les deux issues possibles — si l'owner fusionne les
positions, le lien disparaît avec l'une d'elles ; s'il les garde comme deux positions assumées,
aucune flèche n'a de sens entre deux nœuds de même titre.

**Six liens joignent des frères dont l'épreuve du verbe échoue** (06, 09, 14, 16, 26, 27) :
cinq sous un verbe dirigé (`exploite` 06, 16, 27 ; `permet` 09, 26) et un sous `inverse` (14).
Ce n'est pas la règle #1247 qui les condamne — elle ne vise que les verbes de ressemblance —
mais l'épreuve du verbe : la définition de la source ne dit pas qu'elle repose sur la cible, en
ouvre la possibilité, ou en occupe le pôle opposé. Et le verbe de remplacement n'existe pas :
`reflète` et `est apparenté à` sont interdits entre frères (§3).

**Un lien unit deux nœuds que seul le nom rapproche** (19) : ‘mauvaises raisons’ d'un côté dit
un argument qui prouve autre chose, de l'autre un soupçon sur l'auteur.

**La couche entière porte le même poids, mesuré hors pilote** — part des liens qui joignent deux
**frères**, par verbe :

| verbe | liens | entre frères | part |
|---|---:|---:|---:|
| `Inverts` | 41 | 41 | 100 % |
| `Opposes` | 25 | 22 | 88,0 % |
| `Allows` | 60 | 50 | 83,3 % |
| `Leverages` | 314 | 197 | 62,7 % |
| `PredatesOn` | 31 | 4 | 12,9 % |
| `Denounces` | 9 | 0 | 0 % |
| `Mirrors` | 1 | 0 | 0 % |
| `IsRelatedTo` | 87 | 0 | 0 % |
| **total** | **568** | **314** | **55,3 %** |

**Mesuré** sur `master` `c3b5ab2a`, même commande que §2 ; les comptes par verbe sont ceux du §4
de la grammaire des liens
([`2539-grammaire-liens-transverses-2026-12-15.md`](2539-grammaire-liens-transverses-2026-12-15.md),
propriété `C-HIE`). Par famille d'origine (liens entre frères / liens sortants) : 1 : 28/64 ;
2 : 78/134 ; 3 : 29/55 ; 4 : 16/29 ; 5 : 17/30 ; 6 : 126/210 ; 7 : 20/46.

**Ce que cette mesure dit et ne dit pas :** plus de la moitié des liens de la couche joignent
deux frères, tous sous un verbe que le code ne contrôle pas — les verbes de ressemblance n'en
portent aucun, c'est le test. Un lien entre frères n'est pas un défaut en soi : sur les 16 de
cette famille, 7 tiennent (01, 05, 07, 11, 22, 28, 29) et 9 ne passent pas l'épreuve de leur
verbe (6 retraits, 3 changements). La mesure de couche dit le **poids**, pas le verdict : les
autres familles se liront lien par lien.

### 6.3 Les verbes symétriques : la paire, pas la cellule

Quatre des 29 liens ont leur **retour au même verbe** dans le CSV : 13↔15 (`s'oppose à`) et
28↔29 (`inverse`) — deux paires complètes. Les 11 autres liens symétriques n'ont qu'un côté :
c'est conforme au résolveur, qui ne dessine qu'une flèche, et à l'émetteur OWL, qui écrit les
deux sens à partir d'un seul côté. Sur la couche entière : 154 liens symétriques, 34 avec retour
stocké au même verbe (**mesuré**).

**Conséquences pour l'exécution** :

- le verdict 13 et le verdict 15 changent le verbe **chacun sur sa cellule** : deux cellules,
  une seule paire ;
- le verdict 12 et le nouveau verbe de 08 n'ont qu'une cellule à toucher ; la descente de 04
  aussi — le verbe ne change pas, une cible remplace l'autre dans la même cellule ;
- aucune des deux nouvelles cibles (`3.2.2.3.2`, `1.1.2.1`) ne déclare de lien vers la famille
  4 (**mesuré**) : les nouvelles paires n'ont pas de second côté à harmoniser ;
- des 30 liens entrants, trois joignent deux nœuds de même titre — `2.1.1.2` → `4.1.1`,
  `7.2.1.1.2.2` → `4.1.2.5`, `6.3.1.2.2.2.1` → `4.3.1` — : ils attendent la lecture des
  familles 2, 7 et 6.

### 6.4 Quatre constats hors verdict — relevés, non tranchés

**A. Vingt-six nœuds de la famille portent un titre partagé.** **24 groupes** de même titre
touchent la famille, sur 85 dans le corpus (177 nœuds) (**mesuré** sur `text_fr`, titres
comparés après normalisation NFC et espaces). Cinq groupes sont joints par un lien de la famille
— ce sont les six retraits du §6.2 —, trois ne sont joints que par une autre famille
(Pétition de principe, Sophisme de la double faute, Conclusion hâtive), et **seize ne sont joints
par aucun lien**. Deux groupes sont internes à la famille : « Affirmation du conséquent »
(`4.1.2.1`, carte ; `4.2.1.2.1`) et « Négation de l’antécédent » (`4.1.3.1.1.1` ; `4.2.1.1.1`,
carte) — deux définitions distinctes chacun. Sur la couche entière, 60 liens sur 568 (10,6 %)
joignent deux nœuds de même titre : 22 copies et 38 homonymes — la mesure reproduit au chiffre
près la grammaire #2539 (`O-NOM-C` et `O-NOM-H`, §6.6–6.7).

**Grain nommé (hors de cette PR, décision de l'owner) :** confluence des nœuds homonymes, déjà
nommée par le premier pilote (§6.2) et par la grammaire #2539 (§6.6–6.7). Fusionner est un
changement de taxonomie : interdit sans décision (§7 d'`AGENTS.md`).

**B. Un sous-arbre est dupliqué sur trois niveaux entre les familles 4 et 1.** Aucun de ces
nœuds n'est une carte (**mesuré**) :

| famille 4 | famille 1 | définitions |
|---|---|---|
| `4.3.1.1.2` Rationalisation | `1.1.3.3` Rationalisation | identiques |
| `4.3.1.1.2.1` Hypothèse farfelue | `1.1.3.3.1` Hypothèse farfelue | identiques |
| `4.3.1.1.2.1.1` Familiarité étonnante | `1.1.3.3.1.1` Familiarité inexpliquée | différentes (deux critères, §9.2) |

Même forme, un niveau plus bas, pour `4.3.1.1.4.1` **Analyse défaillante**, copie de
`1.3.2.1.1` — mais sous deux têtes aux définitions différentes (`4.3.1.1.4` *Donner de mauvaises
raisons*, `1.3.2` *Argument des mauvaises raisons* : le retrait 19). Les retraits 17 et 20 sont le
**symptôme** ; la duplication est la **cause**. Au troisième niveau, les deux feuilles portent des
définitions différentes : le lien 18 entre elles tient, en `est apparenté à` (§9.2). Retirer les
liens est juste dans tous les cas ; dire laquelle des deux positions doit rester n'appartient pas
à ce dossier.

**C. Trois des cinq nœuds de la branche `4.2.2.2` disent la même inférence.** La branche
*Inférence immédiate erronée* porte sept enfants ; aucun n'est une carte (**mesuré**), et les
cinq derniers seuls (`4.2.2.2.3` à `.7`) sont lus ici. Leurs définitions transcrites en logique d'un prédicat sur un
domaine fini (3 éléments, 8 modèles ; stable de 2 à 5 éléments) donnent (**dérivé** : les
formules sont une transcription des `desc_fr`, l'identité de leurs ensembles de modèles est
calculée) :

- `4.2.2.2.3`, `4.2.2.2.5` et `4.2.2.2.6` ont **même prémisse et même conclusion** : « il est
  faux que tous ont *P* » et « certains n'ont pas *P* » dénotent le même ensemble de modèles,
  de même « aucun ne l'a » et « il est faux que quelques-uns l'ont » ;
- `4.2.2.2.4` et `4.2.2.2.7` ont **même prémisse** (« quelques éléments ont *P* ») et deux
  conclusions contradictoires (« tous l'ont » / « d'autres ne le sont pas ») ;
- remplacer *P* par non-*P* échange `4.2.2.2.3` et `4.2.2.2.4`.

Les noms ne se lisent pas dans les définitions : *Subalternation illicite* (`.5`) et
*Superalternation illicite* (`.6`) énoncent l'inférence de *Contraire illicite* (`.3`). C'est un
constat de taxonomie, pour l'owner ; ce dossier ne propose ni nom ni définition.

**D. Deux libellés à relire par le chantier de la traduction** (**mesuré**, colonnes `text_*`) :
`4.1.2.6` *Sophisme du joueur* et `3.2.2.3.2` *Erreur du parieur* portent le même titre anglais,
“Gambler's fallacy” — le même titre encore en `es`, en `ar` et en `zh`, soit **quatre colonnes
sur huit** ; `fr`, `ru`, `pt` et `fa` les distinguent — ; le titre commun nomme la descendante
que retient le verdict 04 ; il n'établit pas l'équivalence des deux définitions (§9.2) ;
`4.3.1.5` *Sophisme du faisceau d’indices* porte “Beam search”.

---

## 7. Ce qui bouge avec la couche, et dans quel ordre

1. **L'owner arbitre** : les 29 verdicts, et les quatre rencontres du §4 — en particulier la
   première (une cible large : descendre, et à quelle condition changer le verbe) et la
   quatrième (les deux `permet`), qui sont des lectures, non des certitudes.
2. **Une famille par PR** corrige le CSV, cellule par cellule, BOM et CRLF intacts ;
   `git diff --numstat` montre le nombre de lignes changées, rien de plus (`AGENTS.md` §4). Cette
   famille demande **17 lignes touchées** (**dérivé** de la table du §5 : 12 lignes de retrait,
   3 de changement de verbe, 2 de descente de cible). Per #458, cette PR CSV **n'ouvre pas**
   pendant que P23-105 tourne (une seule PR ouverte par CSV de dataset).
3. **Si les 29 verdicts étaient appliqués tels quels** (**dérivé**) : la couche passerait de 568
   à **555** liens — `Leverages` 314 → 306, `Allows` 60 → 58, `IsRelatedTo` 87 → 84,
   `Opposes` 25 → 22, `Inverts` 41 → 43, `Mirrors` 1 → 2.
4. **Les second référents suivent le CSV**, jamais l'inverse :
   - `CrossLinkArrowCountTests` : les cartes livrées et leurs wrappers doivent porter
     **exactement** le compte du corpus — la PR CSV rougit jusqu'à la régénération (FreeMind,
     po-2023 ; `OverwriteExistingHtmlMaps = true`, sinon les wrappers ne bougent pas) ;
   - `VirtuesOwnNetworkTests` et `CrossLinkSiblingRedundancyTests` : contrôles de plancher et de
     partition, attendus verts — le second n'admet aucun `reflète` ni `est apparenté à` entre
     frères, ce que les verdicts respectent ;
   - `docs/ontology/argumentum.owl` : à régénérer par `--generate-owl` sur la couche finale ;
   - la production sert ses propres copies : recopie par web2 à la fin.
5. **La contre-lecture** de po-2023 relit la **source**, pas ce dossier. Faite le 20/12 (§9) :
   trois réserves — deux verdicts révisés, un maintenu.

---

## 8. Ce que ce pilote n'établit pas

- **Il n'établit pas la grille** : il l'hérite du premier pilote. Les quatre rencontres du §4
  disent où la grille validée rencontre des cas qu'elle ne tranche pas d'elle-même.
- **29 liens sur 568** : cinq familles restent à lire (509 liens sortants) ; les **30 liens
  entrants** de celle-ci sont portés par elles (27) ou par la famille du premier pilote (3), et
  seront relus par leur autre extrémité.
- **La lecture est française** (`text_fr`, `desc_fr`) : les huit colonnes de langue ne sont pas
  relues, hors le constat D sur `text_*`, les huit colonnes `desc_*` du n° 07 (§9.1) et les seize
  colonnes `text_*` et `desc_*` de la source du n° 04 (§9.2).
- **La table de vérité du §6.4 C est une lecture outillée, pas une mesure de la couche** :
  calculée est l'identité des formules transcrites ; que la transcription dise la définition est
  un jugement.
- **Aucun rendu n'est vérifié** : ce dossier ne dit pas ce que la carte dessine, seulement ce
  que la couche affirme.
- **Le jugement sémantique est celui d'une lane** : il est fait pour être contredit par la
  contre-lecture, lien par lien. Celle du 20/12 en a fait tomber deux sur 29 (§9).

---

## 9. Réponse de l'auteur à la contre-lecture de po-2023 (2026-12-21)

**Contre-lecture.** Dans un
[commentaire du 20/12](https://github.com/ArgumentumGames/Argumentum/pull/2646#issuecomment-7878094203),
po-2023 relève trois **réserves éditoriales sur les justifications** — les n° 07, 04 et 18 — sur
la tête `63a28611`, sans demande de modifier le CSV, et suspend son verdict global à l'examen de
ces points. Cette section est cet examen. Il est fait **par l'auteur du pilote**, contre la
source : les définitions du CSV (le blob du §2, inchangé sur `master` `7b8a623e`, **mesuré**),
la grille du premier pilote et son arbitrage du 06/12. Il reste une proposition : l'owner arbitre.
Une [revue structurale du 21/12](https://github.com/ArgumentumGames/Argumentum/pull/2646#pullrequestreview-6445664112)
relève ensuite, au n° 04, le même écart titre/définition qu'au n° 07, et demande pour le n° 08 la
contre-épreuve de sœur écrite pour le n° 04 : les deux compléments sont en place au §9.2, sous
**Complément du 21/12**.

**Résultat : deux verdicts changent, un est maintenu.**

| n° | verdict du 19/12 | verdict révisé | ce qui a changé |
|---|---|---|---|
| 07 | garder (`inverse`) | **garder** (`inverse`) | la raison est réécrite ; la réserve porte sur la rédaction d'une définition, non sur le lien |
| 04 | descendre la cible, changer → `reflète` | **descendre la cible vers `3.2.2.3.2`, garder `est apparenté à`** | la descente tient ; `reflète` tombe (le genre ne dit pas le sens que l'espèce ajoute) |
| 18 | changer → `reflète` | **garder** (`est apparenté à`) | `reflète` tombe (deux critères qui ne se remplacent pas) |

Les comptes du §4, du §6.1 et du §7, la première rencontre du §4, le §6.3 et les constats B et
D du §6.4 sont recalculés sur ces trois verdicts : **11 garder, 13 retirer, 3 changements de
verbe, 2 descentes de cible** ; **17 lignes touchées** au lieu de 18 ; la couche cède toujours
13 liens. La table du §5 porte le verdict révisé. Les citations de la contre-lecture sont
verbatim.

### 9.1 N° 07 — le lien tient ; la définition de la source appelle une reformulation

**La réserve.** « en logique classique, une seule partie fausse suffit bien à rendre une
conjonction fausse » ; « La définition devrait être clarifiée avant de considérer la polarité
comme établie ; je ne conclus pas que le lien est faux ».

**La réserve est exacte sur la première proposition de la définition.** « comme s’il suffisait
qu’une seule de ses parties soit fausse » : le complément de « suffisait » manque — suffisait
*pour quoi* ? Lue ainsi, la phrase dit le vrai, puisqu'une conjonction est fausse dès qu'un de
ses termes l'est. La polarité du n° 07 ne repose pas sur cette proposition, mais sur trois
textes qui ne se lisent pas de deux façons :

- la **seconde proposition** de la définition : « en oubliant que les deux peuvent l’être » ;
- la **définition anglaise** du même nœud : “you forget to consider that both can be false” ;
- le **parent** `4.2.1.3` *L’un n’empêche pas l’autre*, dont les deux moitiés sont les deux
  enfants : « Vous traitez à tort deux propositions comme incompatibles » pour la cible,
  « vous oubliez qu’elles peuvent être fausses ensemble » pour la source.

**Le défaut, écrit sous ces trois textes.** L'erreur nie une conjonction comme si un seul de ses
termes était faux — donc comme si l'autre était vrai : de *non (P et Q)* et de *non P*, elle
tire *Q*, et oublie que *P* et *Q* peuvent être fausses ensemble.

**L'axe et l'épreuve de `inverse`** — « nommer l'axe, puis montrer que chaque terme en occupe le
pôle opposé » (§3.6 du premier pilote). L'axe est ce que les deux propositions peuvent être
*ensemble*. La cible occupe un pôle : elle nie qu'elles soient vraies ensemble — « deux options
sont mutuellement exclusives alors qu’elles pourraient coexister » —, c'est lire *P ou Q* comme
exclusif. La source occupe l'autre : elle oublie qu'elles peuvent être fausses ensemble, c'est
lire *non P ou non Q* comme exclusif. Remplacer chaque proposition par sa négation échange l'une
et l'autre — *non (P et Q)* est *non P ou non Q* — : c'est l'épreuve déjà écrite pour le n° 12,
« remplacer la propriété par sa négation rend l'une l'autre ».

**Ce qui reste à l'owner, hors de ce dossier.** La première proposition de la définition
mérite une reformulation (par exemple : *comme si un seul de ses termes devait être faux*).
**Mesuré** sur les huit colonnes `desc_*` de `4.2.1.3.2` : six portent les deux propositions
(`fr`, `ru`, `pt`, `es`, `ar`, `zh`) ; `desc_en` — “To negate 2 assertions linked by “AND,” you
forget to consider that both can be false.” — et `desc_fa` n'énoncent que la seconde. Modifier
une définition est un changement de contenu : il n'appartient pas à ce pilote, et aucune cellule
n'est touchée ici. La lecture des six colonnes autres que `fr` et `en` est celle de la lane.

### 9.2 N° 04 et n° 18 — deux `reflète` que leur épreuve fait tomber

`reflète` demande « Même schéma inférentiel sous une autre surface » et a pour épreuve
« écrire le schéma commun et montrer la substitution » (§3.7 du premier pilote). Les deux
verdicts du 19/12 écrivaient la conclusion sans l'épreuve. L'arbitrage du 06/12 a déjà refusé
`reflète` à un couple dont la substitution « **ne conserve pas** la forme de l'erreur » :
« le particulier n'est pas substituable au générique »
([`2438-arbitrage-liens-abus-de-langage-2026-12-06.md`](2438-arbitrage-liens-abus-de-langage-2026-12-06.md),
§1.2). Ici, l'épreuve fait tomber les deux `reflète`. C'est elle qui décide, non l'étiquette :
plus bas, le n° 08 montre une source plus large que sa descendante où la substitution tient.

**N° 04 — la descendante ajoute un sens que la source ne porte pas.** La réserve : « Cette
dernière paraît un cas particulier, pas nécessairement interchangeable. » Elle est juste. La
source dit « une suite d’événements sans tenir compte de leur indépendance aléatoire » : tout
raisonnement qui lit une suite d'événements indépendants comme si les résultats s'enchaînaient,
sans dire de quelle façon. La descendante `3.2.2.3.2` n'en retient qu'un sens, la compensation
— « des écarts statistiques vont forcément se compenser lors de futurs événements aléatoires ».
Contre-épreuve : la sœur de la descendante, `3.2.2.3.1` **Main chaude** — « Vous croyez que vos
succès récents augmenteront vos chances de réussir à nouveau » — satisfait la définition de la
source au même titre, et dit le contraire de la cible : l'une attend que l'écart se comble,
l'autre que la série continue. La source est le genre de sa cible, et le genre ne dit pas ce
que dit l'espèce : substituer l'une à l'autre efface ce par quoi la cible n'est pas sa sœur.

- **Ce qui tient : la descente.** La cible stockée parle d'autre chose — « sans tenir compte du
  risque de perte totale à long terme » — ; la descendante porte le mécanisme que la source
  vise (§3). Le titre anglais commun, “Gambler's fallacy”, nomme la descendante : il appuie la
  descente, il ne prouve pas l'équivalence des définitions — la contre-lecture a raison sur ce
  point.
- **Verdict révisé : descendre la cible vers `3.2.2.3.2`, garder `est apparenté à`** — le
  résidu honnête (§3.8) : même famille de mécanisme, la cible une espèce de la source.
- **Complément du 21/12 — ce qui reste à l'owner, comme pour le n° 07 : l'écart
  titre/définition de la source.** `4.1.2.6` porte un titre d'espèce sur une définition de
  genre. **Mesuré** sur ses seize colonnes `text_*` et `desc_*` : les huit titres nomment le
  joueur (`Sophisme du joueur`, “Gambler's fallacy”, `Falácia do jogador`… ; lecture de la lane
  pour les six colonnes autres que `fr` et `en`), les huit définitions disent le genre, aucune ne
  dit la compensation — `desc_fr` : « une suite d’événements sans tenir compte de leur
  indépendance aléatoire » ; `desc_en` : “Imagining a sequence of events without taking their
  random independence into account.” Le titre est déjà celui de la descendante dans quatre
  colonnes sur huit — `en`, `es`, `ar`, `zh` (§6.4 D). Si la définition était resserrée sur ce
  que son titre nomme, la compensation, source et descendante diraient le même schéma : le
  verdict serait à refaire, et `reflète` redeviendrait candidat. Telles qu'elles sont, les
  définitions décident : le verdict révisé tient.

**Pourquoi le n° 08 garde `reflète` — la même question se pose.** Lui aussi a une source plus
large que sa descendante : « s’appuie sur un exemple ou quelques cas particuliers pour conclure
à une règle générale » contre « un événement isolé, qui ne suffit pas à démontrer une règle
générale ». Le schéma commun s'écrit : *d'un nombre insuffisant de cas, conclure à la règle
générale*. Substituer « un événement isolé » à « un exemple ou quelques cas particuliers » ne
change ni la forme de la prémisse ni celle de la conclusion : seul varie le nombre de cas. Sur
le n° 04, ce n'est pas un nombre qui varie : la descendante ajoute un sens que la source ne
porte pas, et que sa sœur contredit. La différence entre 04 et 08 tient donc à l'écriture du
schéma, qui est un jugement. La contre-lecture n'a pas réservé le n° 08 ; le point est remis à
son examen, avec la première rencontre du §4.

**Complément du 21/12 — la contre-épreuve de sœur, celle du n° 04, rejouée.** `1.1.2.1` a deux
sœurs, enfants comme elle de `1.1.2` *Justification triviale* : `1.1.2.2` **Pratique courante**
— « Vous considérez qu’un comportement est justifié parce qu’il est communément adopté » — et
`1.1.2.3` **Sophisme du psychologue** — « Vous confondez votre perspective individuelle avec une
objectivité universelle ». Lues en `desc_fr`, aucune des deux ne satisfait la définition de la
source : ni l'une ni l'autre ne conclut d'un exemple ou de quelques cas particuliers à une règle
générale. Leur parent les nomme pourtant d'un même énoncé — « à une habitude, à une impression
ou à un exemple » — : la source ne retient que l'exemple. La contre-épreuve ne renverse donc
pas le n° 08, là où elle renversait le n° 04 : ce qui varie ici est le nombre de cas, non le
sens.

**N° 18 — deux critères, dont aucun ne remplace l'autre.** La source : « des informations qui
semblent impossibles à obtenir » — l'accès est exclu en général. La cible : « des informations
que, d’après vos propres déclarations, vous n’êtes pas censé détenir » — l'accès est exclu par
les dires mêmes du locuteur. Contre-épreuve dans les deux sens : qui rapporte un fait qu'aucune
de ses déclarations n'exclut d'avoir appris, mais que personne ne semble avoir pu obtenir, est
nommé par la source et non par la cible ; qui parle en détail d'un lieu où il dit n'avoir jamais
mis les pieds est nommé par la cible et non par la source. La substitution ne conserve pas la
forme de l'erreur.

- **Verdict révisé : garder `est apparenté à`.** Le mécanisme commun est précis — une
  information avancée alors que son accès est exclu — ; aucun des sept autres verbes ne
  s'énonce avec sa raison.
- **Conséquence pour le §6.4 B :** le lien 18 n'est plus le symptôme d'une copie. Au troisième
  niveau du sous-arbre dupliqué, les deux feuilles portent des définitions différentes, et le
  lien entre elles tient.

**Non examiné ici.** La contre-lecture signale, sans les avoir vérifiés, des « nuances sur 26 et
28–29 » : elles ne sont pas lues dans cette révision et restent à l'arbitrage de l'owner. Elle
ne rejoue ni le contrôleur, ni les autres langues, ni les rendus, ni l'OWL ; cette révision non
plus, hors les huit colonnes `desc_*` du n° 07 et les seize colonnes `text_*` et `desc_*` de la
source du n° 04 ; les deux sœurs du n° 08 ne sont lues qu'en `desc_fr`.

---

*po-2024 — proposition, lecture seule ; aucune cellule modifiée.*
