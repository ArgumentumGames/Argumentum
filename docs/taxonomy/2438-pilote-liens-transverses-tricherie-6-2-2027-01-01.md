# #2438 — pilote de requalification des liens transverses : la famille « Tricherie », sous-famille 6.2

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Lane :** po-2024 · **Date :** 2027-01-01
**Base mesurée :** `master` `d9647bfc` · **Statut :** proposition en lecture seule — **aucune cellule du CSV n’est modifiée par ce dossier**.

Ce dossier est le **huitième pilote** de #2438, et le **deuxième morceau** de la lecture de la famille « Tricherie » (racine `6`). L’ordre du pool
([#458](https://github.com/ArgumentumGames/Argumentum/issues/458), point 9 de l’ordre po-2024) demande cette famille
« coupée par sous-famille, une PR par morceau, en document seul » : la famille porte **210 liens sortants**, répartis sur
trois sous-familles, et chaque morceau a son dossier. Celui-ci lit la sous-famille **`6.2`** — **34 liens**. Le
premier morceau (`6.1`, 45 liens) est dans son propre dossier (#2856) ; `6.3` est lue en quatre tranches — `6.3.1.1`
(#2858), `6.3.1.2` (#2859), `6.3.2` (#2860), `6.3.3` (#2861). L’effet des six tables réunies est mesuré au §7.

Il applique la grille **sans la réécrire** : le sens des huit verbes est celui du premier pilote
([`2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md`](2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md), §3),
validé le 06/12, précisé par son arbitrage
([`2438-arbitrage-liens-abus-de-langage-2026-12-06.md`](2438-arbitrage-liens-abus-de-langage-2026-12-06.md), §1),
et par la décision du 27/12 sur l’épreuve d’`exploite`
([`2438-pilote-liens-transverses-insuffisance-2026-12-26.md`](2438-pilote-liens-transverses-insuffisance-2026-12-26.md), §4.5).
Les pilotes précédents, dont celui de la famille « Influence »
([`2438-pilote-liens-transverses-influence-2026-12-29.md`](2438-pilote-liens-transverses-influence-2026-12-29.md), PR #2795)
et celui de la sous-famille `6.1`
([`2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md`](2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md)),
y sont lus comme des précédents. **Aucun CSV n’est modifié** : l’application au CSV fera l’objet d’une PR unique pour
toutes les familles relues.

La sous-famille lue est **`6.2`** (« Changement de cap ») : 51 nœuds, 10 cartes, **34 liens sortants**. Le **lien entrant**
qui arrive d’une autre famille (`La pendule arrêtée`, famille « Insuffisance », `s’oppose à` `La pendule cassée
inverse`) reste hors périmètre : il sera relu avec la famille qui le porte — mais il pèse sur le lien 02 (§4, rencontre 1).
Les 9 liens **internes** à la sous-famille (source et cible toutes deux en `6.2`) sont jugés ici même, au §5.

---

## 1. Ce que ce pilote fait, et ce qu’il ne fait pas

**Il fait :**

1. il rend **34 verdicts**, un par lien sortant de la sous-famille, selon la grille validée le 06/12 (§5) ;
2. il nomme **six rencontres** : des cas où la grille validée ne tranche pas d’elle-même, ou où deux liens voisins
   appellent des verdicts opposés (§4) ;
3. il mesure ce que la couche porte **au-delà du pilote** quand la lecture des définitions révèle un défaut de couche
   (§6.3, §6.4) ;
4. il fait contrôler chaque fragment cité : un instrument vérifie que les fragments guillemetés du §5 sont des
   **sous-chaînes exactes**, après normalisation des blancs, de l’apostrophe et de la casse, de la définition ou du
   titre de la source ou de la cible de leur ligne (§2, §6.5) ;
5. il **recoupe** ses comptes avec l’instrument de grammaire déjà versionné (§2), et en expose la limite (§8).

**Il ne fait pas :**

- il ne change **aucune** cellule des CSV (ni Fallacies, ni Vertus) ;
- il ne régénère ni carte mentale, ni OWL, ni copie de production ;
- il ne redéfinit **pas** les huit verbes (§3 est un renvoi) ;
- il ne tranche pas les **doublons de nœuds** qu’il constate : fusionner deux positions est un changement de taxonomie,
  qui appartient à l’owner (§6.4) ;
- il ne juge pas le **lien entrant** d’une autre famille, ni les cinq autres tranches de la famille « Tricherie »
  (#2856, #2858 à #2861).

---

## 2. Le corpus mesuré

Un lien est une entrée d’une cellule `crossLink_*` ; une cellule peut en porter plusieurs, séparés par `;`. La cible est
le **`path`** taxonomique (par exemple `6.2.2.1`), jamais le `PK` ; les 34 cibles du pilote se résolvent toutes en
`path`, aucune n’est non résolue, aucun jeton n’est en outre le `PK` d’un autre nœud que sa cible. **Mesuré.**

Le fichier lu est le blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`, d’empreinte SHA-256
`2a4ebc6da3ccafb23130302aa47611218c39f9cf6533d8280ed316e1a788f230` : 4 192 289 octets, 1 408 nœuds, 175 cartes, 568 liens.
C’est le blob qu’ont lu les pilotes « insuffisance » (26/12) et « influence » (29/12), et le dossier de `6.1` ;
les pilotes « erreur de raisonnement » (19/12), « erreur mathématique » et « obstruction » (26/12) ont lu un blob
antérieur, dont la couche de liens transverses est identique à celle-ci. **Mesuré** : les colonnes `crossLink_*` des
six blobs que le CSV a connus depuis l’application du premier pilote (#2546, le 14/12/2026) sont identiques, lien pour
lien.

| verbe (colonne) | libellé servi sur la carte | liens de `6.2` | liens de la famille « Tricherie » |
|---|---|---:|---:|
| `crossLink_Leverages` | exploite | 21 | 123 |
| `crossLink_IsRelatedTo` | est apparenté à | 7 | 31 |
| `crossLink_Allows` | permet | 4 | 38 |
| `crossLink_Opposes` | s’oppose à | 1 | 7 |
| `crossLink_Denounces` | dénonce | 1 | 1 |
| `crossLink_Inverts` | inverse | 0 | 8 |
| `crossLink_PredatesOn` | précède | 0 | 2 |
| `crossLink_Mirrors` | reflète | 0 | 0 |
| **total** | | **34** | **210** |

Les libellés sont ceux des cartes servies ; le test visuel les épingle mot pour mot
([`MindmapWrapperCapabilitiesTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.VisualTests/MindmapWrapperCapabilitiesTests.cs),
l. 1856, dictionnaire `fr`).

**Place des extrémités, mesuré :** 8 liens joignent deux **frères** (même nœud parent dans le `path`) et 26 sont
**hors hiérarchie** l’un de l’autre ; aucun ne joint un ancêtre à son descendant, ni un nœud à lui-même ; aucun ne
joint deux frères sous un verbe de ressemblance. **Symétrie, mesuré :** 26 liens sous un verbe dirigé, 8 sous un verbe
symétrique (`est apparenté à` 7, `s’oppose à` 1). Les 34 liens portent sur **28 sources** et **29 cibles** ; 9 d’entre eux
restent dans la sous-famille, 25 sortent de la famille « Tricherie » (aucun ne va dans `6.1` ni dans `6.3`).

**Découpage interne, mesuré :** `6.2.1` (« Objections sans fin ») porte 9 liens, `6.2.2` (« Vouloir le beurre et l’argent
du beurre ») 18, `6.2.3` (« Exigence relâchée ») 7 ; les 51 nœuds de la sous-famille se répartissent en 1 + 18 + 20 + 12.

**Rejeu** (lecture seule, depuis la racine d’un checkout) :

```
python -I tools/2539-crosslink-grammar-witnesses.py --base d9647bfc \
    --query C-LIENS --query C-FAM --query C-HIE --format markdown
```

La table du §5, les comptes par verbe, par place et par sous-famille viennent d’un instrument **versionné** de la
lecture du blob, qui suit la même règle de lecture que la grammaire (`parse` : découpage sur `;`, cible résolue sur
`path`, première occurrence gagne) :

```
python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --family Tricherie --sub 6.2
```

Il rend la table des 34 liens (source, verbe, cible, place, famille) et les définitions des deux extrémités de chaque
ligne, dont les fragments que le §5 cite. Le contrôle des fragments cités est le même outil, en mode contrôle (§6.5) :

Les **quasi-doublons** et les **groupes de même titre** du §6.4 A sont mesurés par un second instrument
versionné, qui applique le critère du pilote Influence (ratio `difflib.SequenceMatcher` sur définitions
normalisées, préfiltre Jaccard de trigrammes) :

```
python -I tools/2438-p24-183-tricherie-quasi-doublons.py --base d9647bfc --family Tricherie --sub 6.2
```

Les **copies exactes** (définitions strictement identiques) du §6.4 A sont mesurées par le mode
`--census-identiques` de l’instrument du §2 :

```
python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --family Tricherie --sub 6.2 \
    --census-identiques
```


```
python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --family Tricherie --sub 6.2 \
    --check-doc docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-2-2027-01-01.md
```

---

## 3. Les huit verbes — renvoi

Le sens est celui du premier pilote (§3), repris du résolveur
([`CrossLinkResolver.cs`](../../Generation/Converters/Argumentum.AssetConverter/Mindmapper/CrossLinkResolver.cs),
l. 24–27 : les quatre derniers verbes sont symétriques). Rappel des épreuves appliquées ici, citées sans modification :

| verbe | épreuve (premier pilote, §3) |
|---|---|
| précède | « La source est attestée **avant** la cible, et la cible hérite de son schéma ou y répond. L'épreuve : nommer la date ou l'attribution qui établit l'ordre. » |
| dénonce | « L'épreuve : la source peut-elle se paraphraser « vous reprochez à votre adversaire de… » ? » |
| exploite | « Le procédé de la source **utilise la cible comme levier** : il ne fonctionne pas sans elle, alors que la cible peut exister sans lui. L'épreuve : retirer la cible et demander si la source perd son mécanisme. » |
| permet | « L'épreuve : la réciproque doit être fausse (la cible peut se produire sans la source). » |
| s’oppose à | « L'épreuve : peut-on tenir les deux à la fois ? » |
| inverse | « L'épreuve : nommer l'axe, puis montrer que chaque terme en occupe le pôle opposé. » |
| reflète | « Même schéma inférentiel sous une autre surface » ; « L'épreuve : écrire le schéma commun et montrer la substitution. » |
| est apparenté à | « Résidu honnête » ; « L'épreuve : lequel des sept autres verbes peut être énoncé **avec sa raison** ? Si un seul le peut, c'est lui qu'il faut écrire. » |

Deux règles de la grille sont utilisées sans être rappelées à chaque ligne : `reflète` et `est apparenté à` sont
**interdits entre frères** (règle #1247, tenue par le test) ; `reflète` exige une substitution qui **conserve la forme
de l’erreur** — « le particulier n’est pas substituable au générique » (arbitrage du 06/12, §1.2). L’épreuve du 27/12
s’applique à `exploite` : la phrase « la source se sert de [la cible] pour… » doit se lire dans la définition de la
source, et **la fin qu’elle nomme doit être extraite mot pour mot** de cette définition.

---

## 4. Rencontres — six points à valider par la contre-lecture

**1. Le lien 02 (`La pendule cassée inverse` → `La pendule arrêtée`, `est apparenté à`) : le corpus porte déjà l’opposé.**
La source (6.2.1.1.4) est « Vous remettez en cause toute la crédibilité d’une personne en raison d’une seule erreur. »
et la cible (1.1.2.1.3.1) est « Vous pensez qu’une chose vraie une fois le sera toujours, même si cette vérité n’est due
qu’au hasard. » — deux positions **opposées**. Le corpus le dit lui-même : la cible porte un lien `s’oppose à` vers la
source, dans l’autre sens. Un `est apparenté à` ne peut pas tenir là où `s’oppose à` tient déjà. **Ce dossier retire le
lien 02** ; une contre-lecture qui lit les deux nœuds autrement doit le dire, et le lien entrant sort du périmètre de
toute façon.

**2. Les liens 15 et 21 : la même paire, deux verbes, deux directions.** `Ménager la chèvre et le chou` (6.2.2.2) et
`Démenti qui n’en est pas un` (6.2.2.3) sont liés **dans les deux sens**, sous deux verbes différents : `permet` dans un
sens, `exploite` dans l’autre. C’est la rencontre 5 du dossier `6.1`. **Ce dossier garde le 15 et retire le 21** : le
mélange d’éléments rend possible le déni ambigu (« une lecture »), mais la définition du déni ne nomme pas le mélange
comme son levier (« une autre lecture »).

**3. Les liens 07 et 28 : la même cible, deux verbes, deux sources.** `Appel à l’ignorance` (1.1.1.1) est visée deux fois
depuis `6.2` : par `Prouver la non-existence` sous `exploite` (07) et par `Argumentum a silentio` sous `est apparenté à`
(28). Les deux sources décrivent le même sophisme — « Vous fondez votre raisonnement sur l’absence de preuves » comme
« Vous jugez une proposition vraie uniquement parce qu’elle n’a pas été prouvée fausse ». **Ce dossier garde le 07 et
retire le 28** : la première source est un **procédé** (inverser la charge de la preuve) qui **se sert** de l’ignorance
comme levier ; la seconde est la même faute, reditée. Un avis contraire les retourne tous les deux, ou aucun.

**4. Les liens 20, 22 et 24 : trois sources, une même cible, un même verbe.** `Simulacre` (5.3.2.3.2.3) est visée par
trois liens `exploite` sortants de `6.2` (`Démenti qui n’en est pas un`, `Excuses qui n’en sont pas`, `Excuses
conditionnées`). Aucune des trois définitions de source ne nomme la « version représentative idéalisée et trompeuse de
la réalité ». **Ce dossier retire les trois** : la proximité de thème — la faute, la justification, la réalité
« versionnée » — n’est pas un mécanisme, et la règle du 27/12 exige que la source nomme le levier.

**5. Le lien 30 (`Pour la forme` → `Appui de principe`, `permet`) : le lien le plus fragile du dossier.** La source est
« Vous considérez un geste symbolique comme un substitut adéquat là où une action réelle serait nécessaire. » et la
cible « Vous vous défendez contre une accusation de préjugé en invoquant le soutien d’une seule personne concernée. »
La source **dit** que l’appui d’une seule personne tient lieu de preuve : la cible est donc un **cas** de la source, et la
réciproque que l’épreuve de `permet` exige fausse — la cible peut se produire sans la source — **n’est pas** fausse. Entre
frères, `est apparenté à` est interdit (§3) : le verbe de remplacement n’existe pas. **Ce dossier retire le lien 30**, comme
le lit la contre-revue du 01/01 (web2) ; le compte passe de 12 à 11 liens gardés, et de 22 à 23 retraits.

**6. Le lien 05 (`Refus de légitimer` → `Refus du débat`, `exploite`) : la fin citée est le levier lui-même.** La source est
« Vous refusez de discuter sous prétexte que cela légitimerait les arguments de votre interlocuteur. » et la cible
« Vous esquivez le débat pour empêcher tout échange constructif fondé sur des arguments rationnels. » L’épreuve du 27/12
demande que la fin nommée par la source soit **distincte** de la cible : ici la fin citée est « refusez de discuter »,
c’est-à-dire la cible elle-même. La source n’est donc pas un moyen au service d’une fin distincte, elle est **une façon de
faire** la cible — le même écart que le lien 03 du dossier « Insuffisance » (`Tabou` → `Refus du débat`), que la décision du
27/12 a tranché en `est apparenté à`. **Ce dossier fait passer le lien 05 de `exploite` à `est apparenté à`** ; un owner qui
contesterait ce point ramène le lien à `garder`, et le compte à 11 garder, 0 changement de verbe, 23 retraits.

---

## 5. Les 34 verdicts

| # | source | verbe | cible | verdict | raison |
|---|---|---|---|---|---|
| 01 | Justification infinie (6.2.1.1.1.2) | `Leverages` | Justification infinie (7.2.2.1.2) | **retirer** | même titre, définition **quasi identique** (ratio `difflib` 0,894) : « Vous demandez sans cesse plus d’explications, tout en évitant de parvenir à une conclusion claire. » et « Vous demandez sans cesse davantage d’explications, tout en évitant d’arriver à une conclusion claire. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 02 | La pendule cassée inverse (6.2.1.1.4) | `IsRelatedTo` | La pendule arrêtée (1.1.2.1.3.1) | **retirer** | « Vous remettez en cause toute la crédibilité d’une personne en raison d’une seule erreur. » et « Vous pensez qu’une chose vraie une fois le sera toujours, même si cette vérité n’est due qu’au hasard. » : deux positions **opposées**, et le corpus porte déjà le lien inverse sous `s’oppose à`. Ni levier, ni schéma commun (rencontre 1, §4). |
| 03 | Changement de terrain (6.2.1.1.5) | `IsRelatedTo` | Changement de terrain (7.2.1.1.1.3) | **retirer** | même titre, définition **quasi identique** (ratio `difflib` 0,981) : « Vous modifiez constamment les bases de votre argumentation pour éviter d’admettre votre défaite sur un point précis et pour désorienter votre interlocuteur. » et « Vous modifiez constamment les bases de votre argumentation pour éviter d’admettre une défaite sur un point précis et pour désorienter votre interlocuteur. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 04 | Confondre une explication et une excuse (6.2.1.2) | `Leverages` | Sophisme jingle-jangle (5.3.2.2.3) | **retirer** | « Vous confondez la cause d’un acte avec sa justification afin d’esquiver la critique. » ne dit pas « Vous utilisez des termes différents pour désigner la même idée, ou le même terme pour désigner des idées différentes. » : ni la source ni la cible ne nomme le mécanisme de l’autre ; le levier exigé par l’épreuve du 27/12 manque. |
| 05 | Refus de légitimer (6.2.1.2.1) | `Leverages` | Refus du débat (7.1) | **changer le verbe** | « Vous refusez de discuter sous prétexte que cela légitimerait les arguments de votre interlocuteur. » : la fin que la source nomme — « refusez de discuter » — est la cible elle-même (« Vous esquivez le débat pour empêcher tout échange constructif fondé sur des arguments rationnels. ») ; la source n’est donc pas un moyen au service d’une fin distincte, elle est une façon de faire la cible — même écart que le lien 03 du dossier *Insuffisance* (`Tabou` → `Refus du débat`) : le verbe devient `est apparenté à` (rencontre 6, §4). |
| 06 | Piège kafkaïen (6.2.1.2.2) | `IsRelatedTo` | Empoisonnement du puits (7.2.3) | **retirer** | « Vous interprétez toute tentative de défense comme une confirmation de culpabilité. » et « Vous discréditez l’autre partie au moyen d’informations préjudiciables afin d’affaiblir sa position. » : deux mécanismes distincts — interpréter un aveu comme une culpabilité, ou produire une information préjudiciable ; ni levier, ni schéma commun, et `est apparenté à` reste un résidu sans raison. |
| 07 | Prouver la non-existence (6.2.1.4.1) | `Leverages` | Appel à l’ignorance (1.1.1.1) | **garder** | « Au lieu de prouver l’existence d’un phénomène que vous affirmez, vous exigez que votre adversaire en prouve la non-existence. » : la source se sert de « Appel à l’ignorance » pour « vous exigez que votre adversaire en prouve la non-existence » — moyen et fin distincts, la fin citée mot pour mot ; la cible existe sans elle (« Vous jugez une proposition vraie uniquement parce qu’elle n’a pas été prouvée fausse, ou fausse parce qu’elle n’a pas été prouvée vraie. »). |
| 08 | Mots compliqués (6.2.1.5) | `Denounces` | Défaut d’élucidation (5.1.1.1) | **garder** | l’épreuve de `dénonce` se lit : « Vous critiquez l’emploi de termes spécialisés pour affaiblir l’argumentation adverse, en laissant entendre qu’ils masquent un manque de substance. » est un reproche — « Vous employez des définitions trop complexes qui obscurcissent plutôt qu’elles n’éclairent vos propos. » ; la source dénonce le geste de la cible, et la cible existe sans elle. |
| 09 | Mots compliqués (6.2.1.5) | `Leverages` | Preuve par jargon prestigieux (2.1.1.5.1.2) | **garder** | « Vous employez volontairement des termes complexes ou prestigieux pour intimider votre auditoire. » : la source se sert de « Preuve par jargon prestigieux » pour « affaiblir l’argumentation adverse » — moyen et fin distincts, la fin citée mot pour mot ; la cible existe sans elle. Lecture fragile : la source nomme les termes, mais pas « pour intimider votre auditoire ». |
| 10 | Ne pas se mouiller (6.2.2.1) | `Allows` | Couverture (6.2.2.5) | **garder** | « Vous présentez un point de vue sans jamais être explicite, rendant votre position insaisissable. » rend possible « Vous adaptez votre position pour esquiver des critiques tout en prétendant maintenir le même discours. » ; la réciproque est fausse — on peut adapter sa position sans jamais être explicite. Entre frères, `permet` n’est pas interdit. |
| 11 | Ne pas se mouiller (6.2.2.1) | `Allows` | Porte de sortie (6.2.2.6) | **garder** | « Vous présentez un point de vue sans jamais être explicite, rendant votre position insaisissable. » rend possible « Vous préparez un moyen rapide de détourner ou d’abandonner un argument dès que vous êtes mis sous pression. » ; la réciproque est fausse — on peut préparer une échappatoire en étant explicite. Entre frères, `permet` n’est pas interdit. |
| 12 | Ne pas se mouiller (6.2.2.1) | `Leverages` | Expression vague (5.3.2.1) | **garder** | « Vous présentez un point de vue sans jamais être explicite, rendant votre position insaisissable. » : la source se sert de « Expression vague » pour « rendant votre position insaisissable » — moyen et fin distincts, la fin citée mot pour mot ; la cible existe sans elle (« Vous utilisez des termes si vagues qu’ils ne permettent pas de comprendre clairement ce que vous voulez dire. »). |
| 13 | Effet puits (6.2.2.1.1.1) | `Leverages` | Sophisme philosophique (5.1.3.3) | **retirer** | « Vous vous exprimez en des termes creux et pompeux de manière à ce que votre discours soit parfaitement vide, tout en donnant l’illusion d’être profond. » ne dit rien de « Vous argumentez d’une manière qui soulève des problèmes quant à l’application de la logique à la connaissance. » : le discours vide n’est pas le problème de la logique appliquée à la connaissance ; ni levier, ni schéma commun. |
| 14 | Assertion ambiguë (6.2.2.1.2) | `Leverages` | Glissement lexical polysémique (5.3.2.2) | **retirer** | « Vous employez un mot polysémique ou dont le sens a évolué, ce qui peut prêter à confusion. » n’est pas nommé par « Vous énoncez vos idées de manière suffisamment vague pour rendre difficile la compréhension de votre position réelle. » : la source est plus large que la cible, elle ne s’en sert pas comme levier. |
| 15 | Ménager la chèvre et le chou (6.2.2.2) | `Allows` | Démenti qui n’en est pas un (6.2.2.3) | **garder** | « Vous mélangez plusieurs éléments dans votre argument, ce qui permet de l’interpréter de différentes façons. » rend possible « Vous formulez un déni ambigu qui peut apparaître comme une confirmation cachée. » ; la réciproque est fausse — un déni ambigu n’exige pas le mélange. C’est cette flèche qui porte la relation, pas la flèche inverse (rencontre 2, §4). |
| 16 | Si par whisky (6.2.2.2.1) | `Leverages` | Acception arbitraire (5.1.2) | **garder** | « Vous ajustez votre définition des termes du débat selon la perception de l’interlocuteur pour toujours vous positionner favorablement. » : la source se sert de « Acception arbitraire » pour « toujours vous positionner favorablement » — moyen et fin distincts, la fin citée mot pour mot ; la cible existe sans elle (« Vous inventez une définition sur mesure pour vos termes, sans respecter leur sens commun. »). |
| 17 | La fourchette de Morton (6.2.2.2.2) | `Leverages` | Fausse alternative (2.1.1.1.3) | **retirer** | « Vous utilisez, selon votre auditoire, des arguments différents qui mènent tous à la conclusion qui vous arrange. » n’est pas « Vous présentez un choix entre deux propositions qui mènent au même résultat. » : changer d’argument selon l’auditoire n’est pas imposer un choix entre deux propositions ; ni levier, ni schéma commun. |
| 18 | Équivoque antithétique (6.2.2.2.3) | `IsRelatedTo` | Équivoque (5.3.2) | **retirer** | « Vous exploitez les différents sens d’un même mot pour rendre votre propos ambigu. » est un équivoque **lexical** ; « En jouant habilement avec le pour et le contre, vous embrouillez votre auditoire, qui ne sait plus quel est votre véritable point de vue. » est un équivoque **antithétique**. Même radical, mécanismes distincts : grain nommé : homonyme (§6.4 A). |
| 19 | Équivoque antithétique (6.2.2.2.3) | `IsRelatedTo` | Esquive de la question (7.2.1.2) | **retirer** | « Vous évitez de répondre à la question posée par votre adversaire. » n’est pas « En jouant habilement avec le pour et le contre, vous embrouillez votre auditoire, qui ne sait plus quel est votre véritable point de vue. » : embrouiller n’est pas esquiver ; ni levier, ni schéma commun. |
| 20 | Démenti qui n’en est pas un (6.2.2.3) | `Leverages` | Simulacre (5.3.2.3.2.3) | **retirer** | « Vous formulez un déni ambigu qui peut apparaître comme une confirmation cachée. » ne nomme pas « Vous basez votre argument sur une version représentative idéalisée et trompeuse de la réalité. » : la proximité de thème — le déni, l’idéalisation — n’est pas un mécanisme ; le levier exigé manque (rencontre 4, §4). |
| 21 | Démenti qui n’en est pas un (6.2.2.3) | `Leverages` | Ménager la chèvre et le chou (6.2.2.2) | **retirer** | « Vous formulez un déni ambigu qui peut apparaître comme une confirmation cachée. » ne nomme pas « Vous mélangez plusieurs éléments dans votre argument, ce qui permet de l’interpréter de différentes façons. » : le mélange n’est pas le levier du déni, et la flèche inverse (n° 15) porte déjà la relation sous `permet`. Même paire, deux verbes, une seule flèche (rencontre 2, §4). |
| 22 | Excuses qui n’en sont pas (6.2.2.4) | `Leverages` | Simulacre (5.3.2.3.2.3) | **retirer** | « Vous présentez des excuses qui, de façon détournée, peuvent rejeter la faute sur la personne qui les reçoit. » ne nomme pas « Vous basez votre argument sur une version représentative idéalisée et trompeuse de la réalité. » : rejeter la faute et idéaliser la réalité sont deux gestes distincts ; le levier exigé manque (rencontre 4, §4). |
| 23 | Des erreurs ont été commises (6.2.2.4.1) | `Leverages` | Réification (5.3.2.3.2.1) | **retirer** | « Vous admettez des erreurs en évitant soigneusement de vous en attribuer la responsabilité. » ne dit rien de « Vous faites comme si une idée ou un terme abstrait existait physiquement, ce qui fausse votre raisonnement. » : admettre une erreur sans s’en attribuer la faute n’est pas réifier ; ni levier, ni schéma commun. |
| 24 | Excuses conditionnées (6.2.2.4.2) | `Leverages` | Simulacre (5.3.2.3.2.3) | **retirer** | « Vos excuses semblent conditionnelles et transfèrent subtilement le blâme à l’autre partie. » ne nomme pas « Vous basez votre argument sur une version représentative idéalisée et trompeuse de la réalité. » ; le levier exigé manque (rencontre 4, §4). |
| 25 | Argument après contestation (6.2.2.5.1) | `Leverages` | Glissement lexical polysémique (5.3.2.2) | **retirer** | « Une fois votre argument réfuté, vous le reformulez pour éviter de perdre la face. » ne nomme pas « Vous employez un mot polysémique ou dont le sens a évolué, ce qui peut prêter à confusion. » : reformuler et glisser sur un sens sont deux gestes ; le levier exigé manque. |
| 26 | Appel à l’absence de préjugés (6.2.2.5.3) | `Leverages` | Couvrir ses arrières (6.2.2.5.2) | **retirer** | « Vous affirmez n’avoir aucun biais, mais vos propos révèlent rapidement le contraire. » ne dit pas « Vous rejetez toute responsabilité pour ne pas être tenu responsable de vos actes ou de vos paroles. » : réclamer l’absence de biais n’est pas refuser toute responsabilité ; ni levier, ni schéma commun. Entre frères, `est apparenté à` est interdit. |
| 27 | Porte de sortie (6.2.2.6) | `Leverages` | Couverture (6.2.2.5) | **retirer** | « Vous préparez un moyen rapide de détourner ou d’abandonner un argument dès que vous êtes mis sous pression. » ne nomme pas « Vous adaptez votre position pour esquiver des critiques tout en prétendant maintenir le même discours. » : le mot « esquiver » est commun, mais « tout en prétendant maintenir le même discours » ne l’est pas — le levier exigé manque. |
| 28 | Argumentum a silentio (6.2.3.1) | `IsRelatedTo` | Appel à l’ignorance (1.1.1.1) | **retirer** | « Vous fondez votre raisonnement sur l’absence de preuves, alors que cette absence n’est pas une preuve en soi. » et « Vous jugez une proposition vraie uniquement parce qu’elle n’a pas été prouvée fausse, ou fausse parce qu’elle n’a pas été prouvée vraie. » : deux formulations du même sophisme. Grain nommé : confluence (§6.4 A, rencontre 3, §4). |
| 29 | Trivialisme (6.2.3.2) | `IsRelatedTo` | Contradiction interne (4.3.2.2) | **retirer** | « Vous affirmez que tout est vrai, ce qui vide de sens la notion même de vérité. » n’est pas « Votre argumentation comporte des éléments qui se contredisent entre eux. » : vider la vérité de son sens n’est pas se contredire ; ni levier, ni schéma commun. |
| 30 | Pour la forme (6.2.3.3.1) | `Allows` | Appui de principe (6.2.3.3.4) | **retirer** | « Vous considérez un geste symbolique comme un substitut adéquat là où une action réelle serait nécessaire. » : la cible est un **cas** de la source — l’appui d’une seule personne tient lieu de preuve, comme le geste symbolique tient lieu d’action — et la réciproque que l’épreuve de `permet` exige fausse (la cible peut se produire sans la source) ne l’est pas. Entre frères, `est apparenté à` est interdit (§3) : le verbe de remplacement n’existe pas (rencontre 5, §4). |
| 31 | Poussière d’ange (6.2.3.3.2) | `Leverages` | Erreur numérique (3.3.2.3) | **retirer** | « Vous attribuez l’efficacité d’un produit à un composant actif présent en quantité infime. » ne dit rien de « Vous utilisez des chiffres inexacts ou mal interprétés dans votre argumentation. » : une quantité infime n’est pas un chiffre inexact ; ni levier, ni schéma commun. |
| 32 | Appui de principe (6.2.3.3.4) | `Leverages` | Preuve anecdotique (1.1.2.1) | **garder** | « Vous vous défendez contre une accusation de préjugé en invoquant le soutien d’une seule personne concernée. » : la source se sert de « Preuve anecdotique » pour « vous défendez contre une accusation de préjugé » — moyen et fin distincts, la fin citée mot pour mot ; « une seule personne » est « un événement isolé » ; la cible existe sans elle (« Vous basez votre argumentation sur un événement isolé, qui ne suffit pas à démontrer une règle générale. »). |
| 33 | Appui de principe (6.2.3.3.4) | `Leverages` | Appel à l’identité (6.2.3.3.3) | **retirer** | « Vous vous défendez contre une accusation de préjugé en invoquant le soutien d’une seule personne concernée. » ne nomme pas « Sans juger de son bien-fondé, vous évaluez la validité d’une proposition selon la communauté à laquelle appartient son auteur. » : invoquer l’appui de quelqu’un n’est pas juger selon la communauté de l’auteur ; ni levier, ni schéma commun. Entre frères, `est apparenté à` est interdit. |
| 34 | Tourner la page (6.2.3.4.1) | `Opposes` | Attente irréaliste (6.2.1.1.1) | **garder** | l’épreuve de `s’oppose à` se lit : « Vous acceptez une conclusion pour mettre fin à une situation pénible, sans véritable justification. » et « Vous exigez un niveau irréaliste de certitude avant d’accepter de prendre position. » ne peuvent pas être tenues ensemble — l’une accepte sans justification, l’autre refuse de prendre position. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 10 | 29,4 % | 07, 08, 09, 10, 11, 12, 15, 16, 32, 34 |
| retirer | 23 | 67,6 % | 01, 02, 03, 04, 06, 13, 14, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 33 |
| changer le verbe | 1 | 2,9 % | 05 (→ `est apparenté à`) |
| **total** | **34** | **100 %** | les trois parts arrondies font 99,9 % |

**Dérivé** de la table du §5. Par verbe d’origine : `Leverages` 21 (5 garder, 1 changer le verbe, 15 retirer) ;
`IsRelatedTo` 7 (0 garder, 7 retirer) ; `Allows` 4 (3 garder, 1 retirer) ; `Denounces` 1 (1 garder) ; `Opposes` 1 (1 garder).
Par place : entre **frères**, 8 liens — 3 gardés (10, 11, 15), 5 retirés (21, 26, 27, 30, 33) ; **hors hiérarchie**,
26 liens — 7 gardés (07, 08, 09, 12, 16, 32, 34), 1 changement de verbe (05), 18 retirés.

La part des liens conservés (11 liens sur 34, soit 32,4 %, dont un qui change de verbe) est un peu en deçà de celle du
dossier `6.1` (33,3 %, dans sa version révisée du 01/01) et de celle du sixième pilote (35,1 %), et le profil des verbes
diffère : `permet` tient **3 liens sur 4** — trois des quatre liens `permet` de la sous-famille tiennent —, là où `6.1` en
tenait 2 sur 6 ; `est apparenté à` ne tient **aucun** des 7 liens stockés sous ce verbe (le lien 05 y entre et devient le
seul `est apparenté à` gardé de la sous-famille), là où `6.1` en tenait 2 sur 6 ; `exploite` tient 5 liens sur 21 (23,8 %),
un peu **moins** que les 9 sur 31 (29,0 %) du dossier `6.1` dans sa version révisée du 01/01 (PR #2856) — non pas parce
que la grille se serait assouplie, mais parce que la sous-famille ne porte presque que des liens `exploite` dont la source
ne nomme pas le levier.

### 6.2 Les 23 retraits se répartissent en quatre causes

**Trois liens joignent deux positions d’un même sophisme** (01, 03, 28) : deux **quasi-doublons** (même titre,
définition quasi identique — ratio `difflib` 0,894 pour 01 et 0,981 pour 03 ; les deux passent le seuil intra-famille
de 0,85 du pilote Influence §6.4 C) et une **reformulation** (28 — même faute, deux formulations : « argumentum a silentio » et
« appel à l’ignorance »). Aucun n’a de date à invoquer, et le lien ne dit pas une relation entre deux sophismes : il relie
deux positions d’un même sophisme. Retirer est juste dans les deux issues possibles — si l’owner fusionne les positions,
le lien disparaît avec l’une d’elles ; s’il les garde comme deux positions assumées, aucune flèche n’a de sens entre deux
nœuds qui disent la même chose. **Grain nommé : confluence** (§6.4 A).

**Un lien est un homonyme** (18) : `Équivoque antithétique` et `Équivoque` partagent un radical, pas un mécanisme — le
premier joue le pour et le contre, le second les sens d’un même mot. **Grain nommé : homonyme** (§6.4 A).

**Un lien est contredit par le corpus lui-même** (02) : la paire porte déjà, dans l’autre sens, un lien `s’oppose à` (§4,
rencontre 1 ; §6.4 B).

**Dix-huit liens ne laissent aucun verbe s’énoncer avec leur raison** (04, 06, 13, 14, 17, 19, 20, 21, 22, 23, 24, 25,
26, 27, 29, 30, 31, 33) : quatorze `exploite` (04, 13, 14, 17, 20, 21, 22, 23, 24, 25, 26, 27, 31, 33), trois
`est apparenté à` (06, 19, 29) et un `permet` (30 — la cible est un cas de la source, la réciproque que l’épreuve exige
fausse ne l’est pas, et `est apparenté à` est interdit entre frères). Définition de la source et définition de la cible ne
disent ni le même geste, ni le même défaut, ni un levier de l’une sur l’autre ; et quand les deux nœuds sont frères (21, 26,
27, 30, 33), `reflète` et `est apparenté à` sont interdits entre frères (§3) : le verbe de remplacement n’existe pas.

**Un lien change de verbe** (05) : `Refus de légitimer` → `Refus du débat` est stocké sous `exploite`, mais la fin que la
source nomme — « refusez de discuter » — est la cible elle-même ; la source est une façon de faire la cible, et l’épreuve
du 27/12 écarte `exploite` au profit d’`est apparenté à` (§4, rencontre 6 ; précédent : le lien 03 du dossier
« Insuffisance »). Le lien reste dans la couche, sa colonne change.

**Deux nœuds de `6.2` portent une définition strictement identique à celle d’un nœud d’une autre famille, sans lien** :
`Piège kafkaïen` (6.2.1.2.2) = `Piège kafkaïen` (1.3.2.3.2.1), et `Solution parfaite` (6.2.1.1.1.1) = `Solution parfaite`
(7.2.2.2) = `Sophisme de la solution parfaite` (5.1.2.2.5) — mesuré par le mode `--census-identiques` de l’instrument du
§2, qui retient l’égalité **stricte** du texte de la définition. Aucun verdict ne dépend de ces paires — aucun lien ne
les joint — et elles sont plus franches que les quasi-doublons 01 et 03 : comme eux, elles relèvent de l’arbitrage de
fusion de l’owner (§6.4 A). **Relevé, non tranché.**

### 6.3 La couche entière porte le même poids, mesuré hors pilote

| verbe | liens de la couche | dont entre frères | part |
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

**Mesuré** sur `master` `d9647bfc`, requête `C-HIE` de la commande du §2 — les mêmes chiffres que la
table de couche des cinq pilotes fusionnés après le premier (erreur de raisonnement 19/12, erreur
mathématique 26/12, insuffisance 26/12, obstruction 26/12, influence 29/12) et de la tranche `6.1`.
Une réserve, mesurée par la contre-lecture du 01/01, et une différence de forme relevée par la
contre-lecture du 02/01 (PR #2862) : le tableau de « erreur de raisonnement » est à son §6.2 — son §6.3
est, comme celui du premier pilote (abus de langage, 05/12), celui des verbes symétriques, et n’est pas
comparé ici — et le pilote « insuffisance » porte le même décompte par famille d’origine, mais en deux
séries (les liens sortants, puis les liens entre frères) au lieu des paires ; les tranches de la
famille le portent en paires. La couche est identique
depuis `0a24a16b`. Par famille d’origine (liens entre frères / liens
sortants) : 1 : 28/64 ; 2 : 78/134 ; 3 : 29/55 ; 4 : 16/29 ; 5 : 17/30 ; **6 : 126/210** ; 7 : 20/46.

La mesure de couche dit le **poids**, pas le verdict : la famille « Tricherie » (126 liens entre frères sur 210) a été lue
sous-famille par sous-famille, en six tranches ; ce que ses tables conservent est mesuré au §7.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Deux groupes de même titre joints par un lien sortant de `6.2`, et un homonyme.** Le corpus porte des groupes de
même titre (`norm` : NFC, casse, espaces) ; deux d’entre eux sont joints par un lien sortant de la sous-famille :
`Justification infinie` (6.2.1.1.1.2 / 7.2.2.1.2) et `Changement de terrain` (6.2.1.1.5 / 7.2.1.1.1.3). Ce sont deux
**quasi-doublons** — définitions **quasi** identiques, pas identiques mot pour mot : ratio `difflib.SequenceMatcher` sur
définitions normalisées 0,894 (lien 01) et 0,981 (lien 03), au-dessus du seuil intra-famille de 0,85 retenu par le pilote
Influence (§6.4 C, « quasi-doublons »). Le lien 18 est un **homonyme** — `Équivoque
antithétique` et `Équivoque` partagent un radical sans partager de mécanisme. Les trois sont des retraits de
confluence ou d’homonymie du §6.2. **Relevé, non tranché** : la fusion de deux positions est une décision de taxonomie.
Deux nœuds de `6.2` portent en outre une définition **strictement identique** à celle d’un nœud d’une autre famille,
sans lien entre les deux : `Piège kafkaïen` (6.2.1.2.2) = `Piège kafkaïen` (1.3.2.3.2.1), et `Solution parfaite`
(6.2.1.1.1.1) = `Solution parfaite` (7.2.2.2) = `Sophisme de la solution parfaite` (5.1.2.2.5) — mesuré par
`--census-identiques` (§2), sur l’égalité stricte du texte et non sur le ratio de quasi-doublon. Aucun verdict ne dépend
de ces paires ; comme les quasi-doublons, elles relèvent de la fusion, qui est une décision de taxonomie.

**B. Deux nœuds dont le nom et la définition ne disent pas la même chose — et le corpus le sait.** `La pendule
arrêtée` (1.1.2.1.3.1) est défini par « Vous pensez qu’une chose vraie une fois le sera toujours, même si cette vérité
n’est due qu’au hasard. » — la définition du **pendule cassée**, que le corpus ne porte nulle part ; `La pendule cassée
inverse` (6.2.1.1.4) est défini par « Vous remettez en cause toute la crédibilité d’une personne en raison d’une seule
erreur. », qui est bien l’inverse. Les deux nœuds sont **opposés**, et le corpus porte le lien `s’oppose à` qui le dit,
de la cible vers la source. Le lien 02, qui affirme le contraire dans l’autre sens, tombe (§4, rencontre 1). Le décalage
entre le nom `La pendule arrêtée` et sa définition est **une observation pour l’owner**.

**C. Une cible visée par trois liens de même verbe, et une cible visée par deux verbes.** `Simulacre` (5.3.2.3.2.3)
reçoit trois liens `exploite` sortants de `6.2` (20, 22, 24) : trois sources, un même verbe, un même seuil — et aucun
des trois ne passe (§4, rencontre 4). `Appel à l’ignorance` (1.1.1.1) reçoit deux liens sortants de `6.2` sous **deux
verbes différents** : `exploite` depuis `Prouver la non-existence` (07, gardé) et `est apparenté à` depuis `Argumentum a
silentio` (28, retiré) — même cible, deux portes, une seule qui tient (§4, rencontre 3). `Couverture` (6.2.2.5) reçoit
deux liens, l’un gardé (10) et l’autre retiré (27) : la même cible, les deux côtés du seuil.

**D. Deux flèches entre les mêmes deux positions, sous deux verbes et deux directions.** Les liens 15 et 21 joignent
`Ménager la chèvre et le chou` et `Démenti qui n’en est pas un` dans les deux sens, sous `permet` et sous `exploite` —
la rencontre 5 du dossier `6.1`, rejouée ici sur une autre paire. Un seul des deux verbes tient ; le corpus peut porter
les deux flèches sans que la relation soit deux fois vraie.

**E. Aucune définition de la sous-famille n’est vide.** Les 51 nœuds de `6.2` portent tous une définition
**mesurée** ; contrairement à `6.1` (§6.4 D de ce dossier-là, où une définition n’énonce ni moyen ni fin), aucun lien de
`6.2` ne tombe pour cette raison seule. C’est une observation sur la **qualité des définitions**, pas sur les liens.

### 6.5 Le contrôle des fragments cités

Les fragments guillemetés du §5 sont des sous-chaînes exactes de la définition ou du titre de la source ou de la cible
de leur ligne, après normalisation des blancs, de l’apostrophe et de la casse. Un instrument **versionné** le vérifie : il **collecte** les problèmes et les affiche tous
(`PROBLEMES (n)`, puis un par ligne) avant de sortir en 1 — il ne s’arrête pas à la première
faute ; il sort en 0 quand il n’en trouve aucun. Le contrôle est **aveugle aux jugements** : il
ne vérifie du verdict que son **vocabulaire** (`garder`, `retirer`, `changer le verbe`,
`inverser le sens` ; la forme `changer → <verbe>` est admise et se compte comme « changer le verbe »),
jamais
le bien-fondé de la raison, et il ne lit pas les mentions de fragilité (« Lecture fragile »).

```
python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --family Tricherie --sub 6.2 \
    --check-doc docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-2-2027-01-01.md
```

Les fragments hors §5 (renvois aux huit verbes, rencontres, titre du dossier) ne sont pas dans ce périmètre : le §3
cite la grille d’un autre dossier, pas le corpus.

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5 ; aucun jeton déplacé ici. Si les 34 verdicts sont appliqués lors de la PR CSV unique
prévue par l’ordre : **23 liens disparaissent** et **un lien change de colonne** (05 : `crossLink_Leverages` →
`crossLink_IsRelatedTo`) ; **22 lignes** du CSV sont touchées (source d’au moins un verdict non `garder` — moins que
les 24 verdicts non `garder`, plusieurs sources portant deux liens modifiés ; 28 sources distinctes portent un lien
dans la sous-famille). La sous-famille `6.2` passe de **34 à 11 liens sortants** : 5 `exploite`, 1 `est apparenté à`,
3 `permet`, 1 `dénonce`, 1 `s’oppose à`. **Cette sous-famille seule appliquée**, la famille « Tricherie » passerait de
210 à 187 liens sortants, et la couche de **568 à 545** liens :
`PredatesOn` 31 → 31, `Denounces` 9 → 9, `Leverages` 314 → 298, `Allows` 60 → 59, `Opposes` 25 → 25, `Inverts` 41 → 41,
`Mirrors` 1 → 1, `IsRelatedTo` 87 → 81.

La famille « Tricherie » passe de **210 à 62 liens sortants** si les six tranches sont lues ensemble — **mesuré**, au
01/01/2027, après les contre-revues de web2 : l’instrument de plan (#2862, `tools/2438-p24-215-plan-liens.py`) rejoue
sur la couche de `d9647bfc` les six tables du §5 des six dossiers de tranche (les PR #2856 à #2861) et compte **46 garder,
147 retirer, 16 changer de verbe, 1 inverser le sens** — 164 opérations sur 168 cellules. La couche passe de **568 à 421**
liens : `Leverages` 314 → 209, `Allows` 60 → 29, `IsRelatedTo` 87 → 79, `Opposes` 25 → 23, `Inverts` 41 → 42,
`PredatesOn` 31 → 29, `Denounces` 9 → 9, `Mirrors` 1 → 1. De ces 62 liens, 26 vont à un nœud de la famille (25 entre
frères, 1 à un cousin). Si cette tranche seule est lue, la famille passe à 187 (**dérivé** : 210 − 23).

Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales et de l’OWL, et
la relecture des tests de couche (`CrossLinkArrowCountTests`, `CrossLinkSiblingRedundancyTests`,
`VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n’établit pas

- il ne juge **pas** le lien entrant depuis une autre famille (`La pendule arrêtée` → `La pendule cassée inverse`), ni les
  liens entre frères hors `6.2` qui partagent un nœud avec la sous-famille ;
- les verdicts 09, 10, 11 et 32 sont des **lectures** (le tableau du §5 porte **un** drapeau « lecture fragile », sur le
  n° 09) : la source ne dit pas le dessein, ou le lien tient par un substitut plutôt que par un mécanisme ; les rencontres
  1 à 6 en sont d’autres. Un avis contraire les retourne sans toucher le reste ;
- les verdicts 05 et 30 sont les deux points retournés par la contre-revue du 01/01 (web2) : le lien 05 change de verbe
  (`exploite` → `est apparenté à`, §4 rencontre 6) et le lien 30 est retiré (§4 rencontre 5). Un owner qui contesterait
  ces deux points ramène le compte à 12 garder, 0 changement de verbe, 22 retraits ;
- il ne tranche pas les **confluences** qu’il nomme (§6.2, §6.4 A à C) : fusionner ou distinguer des positions est
  une décision de taxonomie ;
- il ne juge rien, sur le fond, des cinq autres tranches de la famille (#2856, #2858 à #2861) : leurs comptes entrent
  dans la mesure de famille du §7, qui les suppose appliquées telles que déposées ;
- il ne vérifie pas que ses verdicts restent valables après l’application des pilotes fusionnés qui ne le sont pas
  encore (celui de « Abus de langage » l’est depuis #2546) : leurs verdicts ne sont pas encore dans `master` ;
- ses comptes de couche viennent de l’instrument de grammaire et de l’instrument de table, tous deux versionnés et
  rejouables (§2).

---

*po-2024*
