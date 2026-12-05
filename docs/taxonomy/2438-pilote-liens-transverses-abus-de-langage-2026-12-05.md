# #2438 — pilote de requalification des liens transverses : la famille « Abus de langage »

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Lane :** po-2024 · **Date :** 2026-12-05
**Base mesurée :** `master` `2b83edf2` · **Statut :** proposition en lecture seule — **aucune cellule du CSV n'est modifiée par ce dossier**.

Ce dossier est le **pilote** demandé par #2438 : une famille, tous ses liens sortants, un verdict par lien, une phrase de raison qui cite les deux définitions. L'owner valide la **grille** sur ce pilote ; les corrections du CSV viendront ensuite, une famille par PR.

La famille choisie est **« Abus de langage »** : 89 nœuds, 23 cartes, **43 liens sortants** — la plus proche de la cible « environ 40 liens » du grain (les sept autres familles en portent 210, 134, 64, 55, 46, 29 et 0). Les 60 liens **entrants** depuis d'autres familles restent hors périmètre : ils seront relus avec la famille qui les porte.

---

## 1. Ce que ce pilote fait, et ce qu'il ne fait pas

**Il fait :**

1. il fixe le **sens des huit verbes** — direction, symétrie, épreuve de lecture, un exemple et un contre-exemple réels (§3) ;
2. il rend **43 verdicts**, un par lien sortant, selon la grille de #2438 (§5) ;
3. il mesure ce que la couche porte **au-delà du pilote** quand le pilote révèle un défaut de couche (§6) ;
4. il nomme **une lacune de la grille** que le pilote a rencontrée : le sens inversé (§4).

**Il ne fait pas :**

- il ne change **aucune** cellule des CSV (ni Fallacies, ni Virtues) ;
- il ne régénère ni carte mentale, ni OWL, ni copie de production ;
- il ne tranche pas les **doublons** de nœuds qu'il constate : fusionner deux positions est un changement de taxonomie, qui appartient à l'owner (§6.2) ;
- il ne juge pas les liens **entrants** (60) ni les autres familles (538 liens sortants).

---

## 2. Le corpus mesuré

Un lien est une entrée d'une cellule `crossLink_*` ; une cellule peut en porter plusieurs, séparés par `;`. La cible est le **`path`** taxonomique (par exemple `5.1.2.2.4`), jamais le `PK` — les 43 cibles du pilote se résolvent toutes en `path`, aucune n'est non résolue, et aucun jeton n'est en outre le `PK` d'un **autre** nœud (contrôle d'ambiguïté : 0 cas).

| verbe (colonne) | libellé affiché sur la carte | liens dans la famille |
|---|---|---:|
| `crossLink_Leverages` | exploite | 27 |
| `crossLink_IsRelatedTo` | est apparenté à | 7 |
| `crossLink_Allows` | permet | 4 |
| `crossLink_Inverts` | inverse | 4 |
| `crossLink_Mirrors` | reflète | 1 |
| `crossLink_PredatesOn` | précède | 0 |
| `crossLink_Denounces` | dénonce | 0 |
| `crossLink_Opposes` | s'oppose à | 0 |
| **total** | | **43** |

Les libellés sont ceux des cartes servies ; le test visuel les épingle mot pour mot
([`MindmapWrapperCapabilitiesTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.VisualTests/MindmapWrapperCapabilitiesTests.cs), ligne du dictionnaire `verbs` français : `précède`, `dénonce`, `exploite`, `permet`, `s’oppose à`, `inverse`, `reflète`, `est apparenté à`). **Mesuré.**

Rejouer les comptes : `git show master:"Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"`, lire avec `csv.DictReader` (`utf-8-sig`, `newline=''`), compter les entrées non vides après découpage sur `;`, résoudre chaque cible sur la colonne `path`.

**Deux colonnes voisines ne portent aucune annotation exploitable** — à ne pas prendre pour un verdict antérieur :

- `type lien transverse` : **0 valeur sur 89** nœuds — un instrument qui aurait pu dire « 1 » dit « 0 » ;
- `+liens transverses` : 9 cellules non vides, mêlant des `path` (`2.1.3.6.5`, `7.1.3.1`…) et de la prose libre (« lien avec red-herring, hasty generalisation », « il y a la solution parfaite ailleurs. ») ;
- les deux colonnes sont mappées dans [`Fallacy.cs`](../../Generation/Converters/Argumentum.AssetConverter/Entities/Fallacy.cs) (propriétés `PlusLienstransverses`, `TypeLienTransverse`, deux lignes `Map`) et **lues par aucun autre code** (`git grep` des deux noms : 4 occurrences, toutes dans ce fichier de mapping). **Mesuré.**

---

## 3. Le sens des huit verbes

Aucune définition faisant autorité n'existe dans le dépôt : l'émetteur OWL déclare les huit prédicats **sans étiquette ni commentaire** ([`OwlGeneratorConfig.cs`](../../Generation/Converters/Argumentum.AssetConverter/Ontology/OwlGeneratorConfig.cs), `crossLinkVerbs`), la carte n'affiche que le libellé, et le seul fait normatif écrit est la **table de symétrie** du résolveur et de l'émetteur. Les définitions ci-dessous sont donc **proposées** : c'est elles que l'owner valide, et c'est à elles que les 43 verdicts se comparent.

Deux faits de code encadrent toute la grille et sont **mesurés** :

- **symétrie** — `Opposes`, `Inverts`, `Mirrors`, `IsRelatedTo` sont déclarés symétriques ; `PredatesOn`, `Denounces`, `Leverages`, `Allows` ne le sont pas ([`CrossLinkResolver.cs`](../../Generation/Converters/Argumentum.AssetConverter/Mindmapper/CrossLinkResolver.cs) et l'émetteur OWL, même table). L'OWL écrit l'arête dans les **deux** sens pour les quatre symétriques ; la carte ne dessine **qu'une flèche** (source → cible), un second trait sur la même paire ne ferait que redessiner le premier ;
- **conséquence pour le verdict** — un verdict sur un verbe symétrique porte sur la **paire**, pas sur la seule cellule qui le porte. Le CSV ne stocke d'ailleurs qu'**un** côté dans 38 cas sur 43 (5 liens ont leur retour au même verbe : voir §6.3).

### 3.1 `précède` (`PredatesOn`) — dirigé

**Sens.** La source est attestée **avant** la cible, et la cible hérite de son schéma ou y répond. L'épreuve : nommer la date ou l'attribution qui établit l'ordre. Ce que le verbe ne dit pas : une simple proximité, ni une identité de nom.

- **Exemple** (attesté) : `Dogmatisme` (6.3.3.1) —précède→ `Fondamentalisme` (6.3.3.2) — le phénomène général précède la forme historique qui en dérive.
- **Contre-exemple** (attesté, et c'est le défaut) : `Preuve anecdotique` (1.1.2.1) —précède→ `Preuve anecdotique` (6.3.1.1.2.3.4). Même nom, même définition : aucune date ne peut être nommée entre deux copies d'un même sophisme ; le lien marque un doublon, pas une précédence.

### 3.2 `dénonce` (`Denounces`) — dirigé

**Sens.** Le geste de la source **consiste à dénoncer** la cible — l'accuser d'être un défaut, souvent à tort. L'épreuve : la source peut-elle se paraphraser « vous reprochez à votre adversaire de… » ? Ce que le verbe ne dit pas : que la source *est* le procédé (elle le vise), ni une duplication.

- **Exemple** (attesté) : `Mots compliqués` (6.2.1.5) —dénonce→ `Défaut d'élucidation` (5.1.1.1) — « vous critiquez l'emploi de termes spécialisés… en laissant entendre qu'ils masquent un manque de substance » reproche précisément l'obscurcissement que décrit la cible.
- **Contre-exemple** (attesté) : `Cadrage` (2.3.1.1) —précède→ `Effet de cadrage` — la technique n'accuse pas l'effet, elle le produit ; un lien de production n'est pas une dénonciation.

### 3.3 `exploite` (`Leverages`) — dirigé

**Sens.** Le procédé de la source **utilise la cible comme levier** : il ne fonctionne pas sans elle, alors que la cible peut exister sans lui. L'épreuve : retirer la cible et demander si la source perd son mécanisme.

- **Exemple** (attesté, verdict « garder ») : `La magie des mots` (5.3.2.3.2.1.2) —exploite→ `Sophisme référentiel` (5.3.2.3.2.1.1) — l'inférence « le mot existe donc la chose existe » suppose la croyance que le mot et l'objet sont liés.
- **Contre-exemple** (attesté) : `Conjugaison émotive` (5.1.2.2.2.2) —exploite→ `Conjugaison émotive` (2.1.1.6.4). Un sophisme n'exploite pas sa propre copie mot pour mot.

### 3.4 `permet` (`Allows`) — dirigé

**Sens.** La source **ouvre la possibilité** de la cible : une fois le geste de la source fait, la cible devient disponible. L'épreuve : la réciproque doit être fausse (la cible peut se produire sans la source). Ce que le verbe ne dit pas : une simple coexistence, ni une identité.

- **Exemple** (attesté, verdict « garder ») : `Sophisme référentiel` (5.3.2.3.2.1.1) —permet→ `La magie des mots` — croire le mot indissociable de la chose rend possible l'inférence qui va du mot à l'existence.
- **Contre-exemple** : la réciproque du même lien. `La magie des mots` n'ouvre pas la possibilité du sophisme référentiel : on peut tenir le mot pour lié à l'objet sans jamais inférer l'existence. **Permet est dirigé ; sa réciproque est le contre-exemple.**

### 3.5 `s'oppose à` (`Opposes`) — symétrique

**Sens.** Les deux thèses sont **incompatibles** : soutenir l'une, c'est répondre à l'autre. L'épreuve : peut-on tenir les deux à la fois ? Si oui, ce n'est pas une opposition.

- **Exemple** (attesté, réciproque dans le CSV) : `Appel à la méthode Coué` (2.3.1.3.1.1) ↔ `Névrose d'échec` (2.3.1.3.1.2) — l'auto-suggestion positive et l'anticipation de l'échec sont deux postures inconciliables.
- **Contre-exemple** (attesté) : `Ellipse` (2.1.3.4) —s'oppose à→ `Adjonction` (2.1.3.3). Les deux vices sont opposés **en apparence** : ils occupent le même axe (trop peu / trop d'information) et demandent le verbe `inverse`. Une opposition de pôles sur un axe unique n'est pas une opposition de thèses.

### 3.6 `inverse` (`Inverts`) — symétrique

**Sens.** La source et la cible sont **le même défaut à polarité opposée sur un axe unique**. L'épreuve : nommer l'axe, puis montrer que chaque terme en occupe le pôle opposé. Ce que le verbe ne dit pas : deux défauts voisins sur des axes différents.

- **Exemple** (attesté, verdict « garder ») : `Définition trop large` (5.1.2.1.1) ↔ `Définition trop restrictive` (5.1.2.1.2) — axe « étendue de la définition », pôles opposés.
- **Contre-exemple** (attesté) : `Classification non exclusive` (5.2.1.2) —permet→ `Comparaison incohérente` (5.2.1.3) — des catégories qui se chevauchent ne sont pas le pôle opposé d'une comparaison faussée ; elles la rendent possible.

### 3.7 `reflète` (`Mirrors`) — symétrique

**Sens.** **Même schéma inférentiel sous une autre surface** : remplacer l'un par l'autre dans un raisonnement ne change pas la forme de l'erreur. L'épreuve : écrire le schéma commun et montrer la substitution. Ce que le verbe ne dit pas : une simple ressemblance de thème.

- **Exemple** (proposé par le pilote `#497`, absent de la couche aujourd'hui) : `Affirmation du conséquent` ↔ `Négation de l'antécédent` — les deux formes invalides jumelles du conditionnel.
- **Contre-exemple** (attesté, verdict « changer ») : `Faux dilemme` (5.1.2.2.4) —reflète→ `Juste milieu` (3.3.1.2.2). Les deux partagent un arrière-plan à deux positions, mais l'un restreint le menu et l'autre présélectionne le compromis : deux erreurs de décision, pas un schéma sous deux faces.

### 3.8 `est apparenté à` (`IsRelatedTo`) — symétrique

**Sens.** Résidu honnête : **même famille de mécanisme, sans relation plus précise**. L'épreuve : lequel des sept autres verbes peut être énoncé **avec sa raison** ? Si un seul le peut, c'est lui qu'il faut écrire. Deux interdits : jamais entre **frères** (le parent encode déjà la proximité — règle #1247, tenue par `CrossLinkSiblingRedundancyTests`), jamais quand les deux nœuds portent **le même nom** (c'est un doublon, pas une parenté).

- **Exemple** (attesté, verdict « garder ») : `Conditions conflictuelles` (5.1.3.1) —est apparenté à→ `Prémisses incompatibles` (4.3.2.1) — le même défaut à deux granularités (l'argument entier / ses prémisses) ; aucun verbe plus précis ne s'énonce avec une raison.
- **Contre-exemple** (attesté, verdict « changer ») : `Mots fourbes` —exploite→ `Conjugaison émotive`. Le sous-entendu et le verbe évaluatif sont deux leviers lexicaux distincts ; aucun ne repose sur l'autre, et la parenté est tout ce qui reste.

---

## 4. La grille de #2438 et sa lacune

La grille de l'issue offre six verdicts : garder ; changer le verbe ; remonter la cible ; descendre la cible ; remonter ou descendre la source ; retirer.

Le pilote en a rencontré un septième, que la grille ne couvre pas : **inverser le sens**. Le lien `Propagande grise (5.3.3.2) —exploite→ Ingénierie sociale (2.3.1.6)` dit vrai à l'envers : c'est l'ingénierie sociale qui emploie la propagande grise parmi ses « techniques et stratégies », pas l'inverse. Aucun des six verdicts ne l'exprime — changer le verbe ne change pas le porteur, et « remonter ou descendre la source » déplace le nœud, pas la flèche.

**Proposition à valider avec la grille :** un septième verdict, *inverser le sens (le porteur devient la cible)*, qui s'exécute en **deux cellules** : retirer la cible de la cellule du porteur actuel, ajouter le porteur à la cellule de la cible actuelle, avec le même verbe.

---

## 5. Les 43 verdicts

Chaque ligne cite les deux définitions par leurs fragments décisifs. « Frères » = même nœud parent dans le `path`.

| # | source (`path`) | verbe | cible (`path`) | verdict | raison |
|---|---|---|---|---|---|
| 01 | Défaut d'élucidation (5.1.1.1) | `Allows` | Indéfinissabilité (5.1.1.2) | **garder** | « des définitions trop complexes qui obscurcissent » rendent possible un concept qui « n'est pas clairement défini » ; la réciproque est fausse (un concept peut rester indéfini sans définition alambiquée). |
| 02 | Concept essentiellement contesté (5.1.1.3) | `Leverages` | Indéfinissabilité (5.1.1.2) | **garder** | le « sens intrinsèquement disputé » s'appuie sur l'absence de définition claire ; la cible existe sans le désaccord d'interprétation. |
| 03 | Définition trop large (5.1.2.1.1) | `Inverts` | Définition trop restrictive (5.1.2.1.2) | **garder** | axe unique, « étendue de la définition » ; « trop large » et « trop restrictive » en occupent les pôles opposés. |
| 04 | Définition trop restrictive (5.1.2.1.2) | `Inverts` | Définition trop large (5.1.2.1.1) | **garder** | réciproque de 03, même paire. |
| 05 | Déni du corrélatif (5.1.2.2.2) | `Inverts` | Faux dilemme (5.1.2.2.4) | **garder** | axe « nombre d'options » : « des options alternatives qui n'ont pas lieu d'être » contre « un choix limité à deux options » ; pôles opposés. |
| 06 | Conjugaison émotive (5.1.2.2.2.2) | `Leverages` | Conjugaison émotive (2.1.1.6.4) | **retirer** | nom et définition identiques mot pour mot à deux positions ; un sophisme n'exploite pas sa propre copie. Grain nommé : confluence des nœuds homonymes (§6.2). |
| 07 | Conjugaison émotive (5.1.2.2.2.2) | `Leverages` | Distinction fantôme (5.1.2.2.2.1) | **garder** | « des verbes différents pour le même comportement » s'appuie sur la prétention d'« une différence significative… inexistante ou insignifiante » : le verbe choisi est le levier. |
| 08 | Faux dilemme (5.1.2.2.4) | `Inverts` | Déni du corrélatif (5.1.2.2.2) | **garder** | réciproque de 05, même paire. |
| 09 | Faux dilemme (5.1.2.2.4) | `Mirrors` | Juste milieu (3.3.1.2.2) | **changer → est apparenté à** | « un choix limité à deux options » et « la solution réside dans le compromis » sont deux erreurs voisines de décision, pas le même schéma sous deux faces ; `reflète` exigerait une substitution formelle. Cellule réciproque `3.3.1.2.2` **hors famille** (§6.3). |
| 10 | Polarisation (5.1.2.2.4.2) | `Leverages` | Pensée dichotomique (5.1.2.2.4.3) | **garder** | exiger qu'on prenne « position pour ou contre vous » présuppose et utilise le cadre « en noir ou blanc, sans nuance ». |
| 11 | Polarisation (5.1.2.2.4.2) | `IsRelatedTo` | Fausse alternative (2.1.1.1.3) | **garder** | les deux imposent un cadre binaire par des mécanismes distincts (allégeance forcée / deux options au même résultat) ; la parenté est le résidu exact. |
| 12 | Sophisme de la solution parfaite (5.1.2.2.5) | `Leverages` | Faux dilemme (5.1.2.2.4) | **garder** | rejeter le réel au nom d'un « idéal inatteignable » se formule « parfait ou rien », c'est-à-dire « un choix limité à deux options ». |
| 13 | Définition persuasive (5.1.2.3) | `Leverages` | Définition persuasive (2.1.1.3) | **retirer** | même nom, même mécanisme (définir pour orienter le débat) à deux positions ; le lien joint deux copies. Grain nommé (§6.2). |
| 14 | Mots fourbes (5.1.2.3.1) | `Leverages` | Conjugaison émotive (2.1.1.6.4) | **changer → est apparenté à** | les premiers jouent du « sous-entendu » pour simuler la précision, la seconde du verbe évaluatif selon l'approbation : deux leviers lexicaux distincts, aucun ne repose sur l'autre. |
| 15 | Élément de langage (5.1.2.3.2.1) | `Leverages` | Appel au slogan (2.1.1.4.1) | **garder** | le discours « repose sur des formules toutes faites » : c'est le levier même de l'appel au slogan, « une formule concise et accrocheuse » employée comme argument. |
| 16 | Double langage (5.1.2.3.2.2) | `Leverages` | Élément de langage (5.1.2.3.2.1) | **garder** | déformer le sens de termes s'appuie sur des formules « chargées idéologiquement » : la formule est le matériau du double sens. |
| 17 | Double langage (5.1.2.3.2.2) | `Leverages` | Mot à la mode (5.1.2.3.2.3) | **retirer** | frères sous 5.1.2.3.2 ; le premier « masque la réalité », le second rend l'argument « attrayant » — aucun ne repose sur l'autre, et le parent encode déjà la proximité. |
| 18 | Mot à la mode (5.1.2.3.2.3) | `Leverages` | Preuve par jargon prestigieux (2.1.1.5.1.2) | **changer → est apparenté à** | la mode lexicale et le jargon d'intimidation « sans considérer leur pertinence » / « pour intimider » sont deux usages voisins du lexique, pas un levier l'un de l'autre. |
| 19 | Conditions conflictuelles (5.1.3.1) | `IsRelatedTo` | Prémisses incompatibles (4.3.2.1) | **garder** | « se contredit lui-même » et « des bases qui ne peuvent pas coexister » : le même défaut à deux granularités, sans verbe plus précis énonçable avec une raison. |
| 20 | Concept volé (5.1.3.1.1) | `IsRelatedTo` | Contradiction entre prémisse et conclusion (4.3.2.3) | **garder** | nier un concept en l'employant est une contradiction performative ; la cible est « une conclusion incompatible avec au moins une hypothèse » : deux loci, parenté. |
| 21 | Définition circulaire (5.1.3.2) | `IsRelatedTo` | Pétition de principe (4.1.1) | **changer → reflète** | même schéma circulaire « X parce que X », l'un dans le lexique (le terme dans sa propre définition), l'autre dans l'inférence (la conclusion dans ses prémisses). |
| 22 | Sophisme philosophique (5.1.3.3) | `Leverages` | Conditions conflictuelles (5.1.3.1) | **retirer** | frères sous 5.1.3 ; la source ne dit pas un levier (« soulève des problèmes quant à l'application de la logique à la connaissance »), et rien dans sa définition ne repose sur « un argument qui se contredit ». |
| 23 | Classification non exclusive (5.2.1.2) | `Allows` | Comparaison incohérente (5.2.1.3) | **garder** | des « catégories qui se chevauchent » rendent possible de « comparer des choses en ne retenant que certains aspects ». |
| 24 | Pétition de principe analogique (5.2.2.1) | `Leverages` | Fausse équivalence (5.2.2.4) | **garder** | elle suppose la conclusion « en assimilant de manière discutable deux situations » : c'est le « parallèle impropre » de la cible, employé comme prémisse. |
| 25 | Analogie étendue (5.2.2.2) | `Leverages` | Argument de la similarité fallacieuse (5.2.2.3) | **garder** | le transfert de propriété par ressemblance présuppose que « deux choses qui se ressemblent sont liées ou similaires ». |
| 26 | Fausse équivalence (5.2.2.4) | `Leverages` | Argument de la similarité fallacieuse (5.2.2.3) | **garder** | le « parallèle impropre entre deux arguments » s'appuie sur la ressemblance tenue pour un lien. |
| 27 | Glissement du quantificateur (5.3.1.2.1) | `IsRelatedTo` | Glissement du quantificateur (4.2.2.3) | **retirer** | même nom, même mécanisme (« modifiez le sens… en déplaçant les quantificateurs ») à deux positions ; copie, pas parenté. Grain nommé (§6.2). |
| 28 | Fausse précision (5.3.2.1.1) | `Leverages` | Fausse précision (3.3.1.1) | **retirer** | même nom, même mécanisme (« des données numériques qui semblent précises » sans précision justifiée) à deux positions ; copie. Grain nommé (§6.2). |
| 29 | Sophisme jingle-jangle (5.3.2.2.3) | `Leverages` | Homonymie (5.3.2.2.2) | **retirer** | frères sous 5.3.2.2 ; l'homonymie est l'une des deux moitiés du jingle-jangle (« le même terme pour désigner des idées différentes »), pas son levier. |
| 30 | Changement sémantique (5.3.2.3) | `Leverages` | Glissement lexical polysémique (5.3.2.2) | **retirer** | frères sous 5.3.2 ; « le sens a changé au fil de l'histoire » est un cas du glissement lexical de la cible, pas ce sur quoi il s'appuie. |
| 31 | Sophisme référentiel (5.3.2.3.2.1.1) | `Allows` | La magie des mots (5.3.2.3.2.1.2) | **garder** | croire le mot « lié de manière indissociable » à l'objet rend possible l'inférence « parce qu'un mot existe, ce qu'il désigne doit exister ». |
| 32 | La magie des mots (5.3.2.3.2.1.2) | `Leverages` | Sophisme référentiel (5.3.2.3.2.1.1) | **garder** | la magie des mots s'appuie sur la croyance au lien mot/objet ; c'est le second temps de la même paire que 31, avec l'autre verbe — les deux sont vrais. |
| 33 | Confondre la carte avec le territoire (5.3.2.3.2.2) | `Allows` | Simulacre (5.3.2.3.2.3) | **garder** | confondre « une représentation ou un modèle avec la réalité » rend possible de fonder l'argument sur « une version représentative idéalisée et trompeuse de la réalité ». |
| 34 | Simulacre (5.3.2.3.2.3) | `Leverages` | Confondre la carte avec le territoire (5.3.2.3.2.2) | **garder** | le simulacre présuppose que la représentation vaut pour le réel : second temps de la paire 33. |
| 35 | Propagande grise (5.3.3.2) | `Leverages` | Ingénierie sociale (politique) (2.3.1.6) | **inverser le sens** | l'ingénierie sociale « influence subtilement les comportements… au moyen de stratégies et de techniques diverses », dont la propagande grise ; c'est la cible qui emploie la source. Deux cellules (§4). |
| 36 | Propagande grise (5.3.3.2) | `IsRelatedTo` | Fausse attribution (6.1.2) | **garder** | dissimuler « l'origine réelle de vos informations » et citer « une source fausse, mal identifiée, incompétente ou inventée » falsifient tous deux la provenance, sans que l'une soit le levier de l'autre. |
| 37 | Campagne de murmures (5.3.3.2.1) | `Leverages` | Potin (2.3.2.3.3.4) | **garder** | répandre des rumeurs à propos d'une cible utilise le canal du potin, « des histoires informelles ou des rumeurs… souvent non vérifiées ». |
| 38 | Campagne de murmures (5.3.3.2.1) | `Leverages` | Campagne de murmures (6.1.1.2.2.1.1) | **retirer** | nom et définition identiques à deux positions ; copie. Grain nommé (§6.2). |
| 39 | Propagande noire (5.3.3.3) | `Leverages` | Propagande grise (5.3.3.2) | **retirer** | frères sous 5.3.3 ; noir et gris sont deux catégories de la tromperie sur l'origine, pas un levier : « vos arguments viennent de vos alliés » n'a pas besoin de « l'origine réelle dissimulée ». |
| 40 | Propagande noire (5.3.3.3) | `Leverages` | Fausse attribution (6.1.2) | **garder** | faire croire que l'argument vient de ses alliés s'appuie sur une attribution fausse de la source. |
| 41 | Interrogatoire clandestin (5.3.3.3.1) | `Leverages` | Imposture (6.1.1.3) | **garder** | mener un interrogatoire « sans révéler vos intentions ni votre identité » s'appuie sur l'imposture, « vous faire passer pour ce que vous n'êtes pas ». |
| 42 | Prêcher le faux pour savoir le vrai (5.3.3.3.2) | `Leverages` | Interrogatoire clandestin (5.3.3.3.1) | **retirer** | frères sous 5.3.3.3 ; dire le faux pour observer les réactions et interroger sous couvert sont deux techniques d'extraction distinctes, aucune ne repose sur l'autre. |
| 43 | Prêcher le faux pour savoir le vrai (5.3.3.3.2) | `IsRelatedTo` | Mensonge (6.1.1) | **changer → exploite** | « faites de fausses affirmations » est le moyen même, et le moyen s'appuie sur ce qu'est le mensonge, « affirmer quelque chose que vous savez faux » ; `exploite` dit ce que `est apparenté à` taisait. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) |
|---|---:|---:|
| garder | 26 | 60 % |
| retirer | 11 | 26 % |
| changer le verbe | 5 | 12 % |
| inverser le sens | 1 | 2 % |
| **total** | **43** | **100 %** |

Par verbe d'origine : `Leverages` 27 (14 garder, 10 retirer, 2 → apparenté, 1 inverser) ; `IsRelatedTo` 7 (4 garder, 1 retirer, 1 → reflète, 1 → exploite) ; `Allows` 4 (4 garder) ; `Inverts` 4 (4 garder) ; `Mirrors` 1 (1 → apparenté).

**Les quatre `Inverts` et les quatre `Allows` du pilote tiennent tous** : ce sont les deux verbes dont le sens résiste le mieux à la lecture.

### 6.2 Les onze retraits se répartissent en deux causes, et une seule est réparable dans la couche

**Cinq liens joignent deux nœuds du même nom** (06, 13, 27, 28, 38). Le lien ne dit pas une relation entre deux sophismes : il relie **deux copies d'un seul**. Retirer le lien est juste dans les deux issues possibles — si l'owner fusionne les positions, le lien disparaît avec l'une d'elles ; s'il les garde comme deux positions assumées d'un même sophisme, aucune flèche n'a de sens entre deux noms identiques.

**Grain nommé (hors de cette PR, décision de l'owner) :** confluence des nœuds homonymes de la couche — 33 groupes mesurés dans tout le corpus, dont 6 touchent la famille (Conjugaison émotive, Métonymie, Pétition de principe analogique, Compliment empoisonné, Indiscrétion anonyme, Campagne de murmures). Fusionner est un changement de taxonomie : interdit sans décision (§7 d'`AGENTS.md`).

**Six liens joignent des frères sans direction réelle** (17, 22, 29, 30, 39, 42). Ce n'est pas la règle #1247 qui les condamne — elle ne vise que les verbes de ressemblance — mais l'épreuve du verbe : aucune des deux définitions ne dit que la source repose sur la cible. Le parent encode déjà la proximité ; la flèche ajoute une affirmation fausse.

**La couche entière porte le même défaut, mesuré hors pilote** — part des liens dont les deux extrémités portent **le même titre** :

| verbe | liens | même titre | part |
|---|---:|---:|---:|
| `Denounces` | 9 | 7 | 77,8 % |
| `PredatesOn` | 31 | 18 | 58,1 % |
| `IsRelatedTo` | 86 | 20 | 23,3 % |
| `Leverages` | 327 | 19 | 5,8 % |
| `Allows` | 60 | 1 | 1,7 % |
| `Inverts` | 41 | 0 | 0 % |
| `Opposes` | 25 | 0 | 0 % |
| `Mirrors` | 2 | 0 | 0 % |
| **total** | **581** | **65** | **11,2 %** |

**Mesuré** sur `master` `2b83edf2`, même commande que §2. La **cause** de chaque paire homonyme n'est pas établie par cette mesure : doublon de taxonomie, ou homonymie assumée entre deux sophismes distincts. C'est l'owner qui tranche, nœud par nœud. Que `PredatesOn` et `Denounces` — les deux verbes les moins employés — soient aussi les plus homonymes est un fait, pas une explication.

### 6.3 Les verbes symétriques : la paire, pas la cellule

Cinq des 43 liens ont leur **retour au même verbe** dans le CSV : 03↔04, 05↔08 (les deux paires `Inverts`, complètes) et 09 (`Mirrors`), dont la réciproque `3.3.1.2.2 —reflète→ 5.1.2.2.4` vit **hors famille**. Les 38 autres liens symétriques n'ont qu'un côté : c'est conforme au résolveur, qui ne dessine qu'une flèche, et à l'émetteur OWL, qui écrit les deux sens à partir d'un seul côté. **Conséquence pratique :** le verdict 09 doit s'exécuter sur les deux cellules (`5.1.2.2.4` et `3.3.1.2.2`) le jour où la famille `Erreur mathématique` sera traitée, ou dans la même PR de correction — sinon la couche gardera un `reflète` d'un côté et un `est apparenté à` de l'autre.

---

## 7. Ce qui bouge avec la couche, et dans quel ordre

1. **L'owner valide la grille** (les huit définitions du §3) et la lacune du §4. C'est la seule porte de ce dossier.
2. **Une famille par PR** corrige le CSV, cellule par cellule, BOM et CRLF intacts ; `git diff --numstat` montre le nombre de lignes changées, rien de plus (`AGENTS.md` §4). La famille « Abus de langage » demande 11 retraits, 4 changements de verbe et 1 inversion en deux cellules (17 lignes touchées au plus).
3. **Les second référents suivent le CSV**, jamais l'inverse :
   - `CrossLinkArrowCountTests` : les cartes livrées et leurs wrappers doivent porter **exactement** le compte du corpus — la PR CSV rougit jusqu'à la régénération (FreeMind, po-2023 ; `OverwriteExistingHtmlMaps = true`, sinon les wrappers ne bougent pas) ;
   - `VirtuesOwnNetworkTests` et `CrossLinkSiblingRedundancyTests` : contrôles de plancher et de partition, attendus verts ;
   - `docs/ontology/argumentum.owl` : à régénérer par `--generate-owl` sur la couche finale ;
   - la production sert ses propres copies : recopie par web2 à la fin.
4. **La contre-lecture** de po-2023 relit la **source**, pas ce dossier (§6 des règles de #2438).

---

## 8. Ce que ce pilote n'établit pas

- **Le sens des huit verbes est proposé**, pas canonique : aucune définition d'autorité n'existe dans le dépôt (§3). L'owner valide la grille, ou la corrige.
- **43 liens sur 581** : neuf familles restent, plus les 60 liens entrants de celle-ci.
- **La lecture est française** (`text_fr`, `desc_fr`) : les huit colonnes de langue ne sont pas relues ; les libellés de verbe, eux, sont vérifiés dans les huit langues par le test visuel cité.
- **Aucun rendu n'est vérifié** : ce dossier ne dit pas ce que la carte dessine, seulement ce que la couche affirme.
- **Le jugement sémantique est celui d'une lane** : il est fait pour être contredit par la contre-lecture, lien par lien.

---

*po-2024 — proposition, lecture seule ; aucune cellule modifiée.*
