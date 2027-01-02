# #2438 — pilote de requalification des liens transverses : la famille « Tricherie », sous-famille 6.1

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Lane :** po-2024 · **Date :** 2027-01-01
**Base mesurée :** `master` `d9647bfc` · **Statut :** proposition en lecture seule — **aucune cellule du CSV n’est modifiée par ce dossier**.

Ce dossier est le **septième pilote** de #2438, et le **premier morceau** de la lecture de la famille « Tricherie » (racine `6`). L’ordre du pool
([#458](https://github.com/ArgumentumGames/Argumentum/issues/458), point 9 de l’ordre po-2024) demande cette famille
« coupée par sous-famille, une PR par morceau, en document seul » : la famille porte **210 liens sortants**, répartis sur
trois sous-familles, et chaque morceau a son dossier. Celui-ci lit la sous-famille **`6.1`** — **45 liens**. Les cinq
autres tranches sont déposées : `6.2` (#2857), `6.3.1.1` (#2858), `6.3.1.2` (#2859), `6.3.2` (#2860) et `6.3.3`
(#2861) ; l’effet des six tables réunies est mesuré au §7.

Il applique la grille **sans la réécrire** : le sens des huit verbes est celui du premier pilote
([`2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md`](2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md), §3),
validé le 06/12, précisé par son arbitrage
([`2438-arbitrage-liens-abus-de-langage-2026-12-06.md`](2438-arbitrage-liens-abus-de-langage-2026-12-06.md), §1),
et par la décision du 27/12 sur l’épreuve d’`exploite`
([`2438-pilote-liens-transverses-insuffisance-2026-12-26.md`](2438-pilote-liens-transverses-insuffisance-2026-12-26.md), §4.5).
Les cinq pilotes précédents, dont celui de la famille « Influence »
([`2438-pilote-liens-transverses-influence-2026-12-29.md`](2438-pilote-liens-transverses-influence-2026-12-29.md), PR #2795),
y sont lus comme des précédents. **Aucun CSV n’est modifié** : l’application au CSV fera l’objet d’une PR unique pour
toutes les familles relues.

La sous-famille lue est **`6.1`** : 85 nœuds, 8 cartes, **45 liens sortants**. Les **6 liens entrants** qui arrivent d’une
autre famille (depuis `Propagande grise`, `Propagande noire`, `Effet gaslighting`, `Interrogatoire clandestin`,
`Prêcher le faux pour savoir le vrai`, `Référence à une autorité douteuse`) restent hors périmètre. Ils ont tous les six
un verdict dans le pilote fusionné de la famille de leur source — **mesuré** sur les six tables : trois `garder`
(`Propagande grise`, `Propagande noire`, `Interrogatoire clandestin`), un `retirer` (`Effet gaslighting`), deux
`changer` (`Prêcher le faux pour savoir le vrai`, vers `exploite` ; `Référence à une autorité douteuse`, vers `est
apparenté à`). Le premier de ces deux changements est déjà dans la couche, appliqué avec les 43 verdicts de « Abus de
langage » (#2546) ; les cinq autres verdicts ne le sont pas. Appliqués, ils laisseraient **5 liens entrants** sur la
sous-famille (**dérivé**). Les 27 liens **internes** à la sous-famille (source et cible toutes deux en `6.1`) sont
jugés ici même, au §5.

---

## 1. Ce que ce pilote fait, et ce qu’il ne fait pas

**Il fait :**

1. il rend **45 verdicts**, un par lien sortant de la sous-famille, selon la grille validée le 06/12 (§5) ;
2. il nomme **cinq rencontres** : des cas où la grille validée ne tranche pas d’elle-même, ou où deux liens voisins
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
- il ne juge pas les **6 liens entrants** d’une autre famille (leur verdict est porté par les pilotes fusionnés : en tête
  du dossier), ni les cinq autres tranches de « Tricherie » (#2857 à #2861).

---

## 2. Le corpus mesuré

Un lien est une entrée d’une cellule `crossLink_*` ; une cellule peut en porter plusieurs, séparés par `;`. La cible est
le **`path`** taxonomique (par exemple `6.1.1.1.1.1`), jamais le `PK` ; les 45 cibles du pilote se résolvent toutes en
`path`, aucune n’est non résolue, aucun jeton n’est en outre le `PK` d’un autre nœud que sa cible. **Mesuré.**

Le fichier lu est le blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`, d’empreinte SHA-256
`2a4ebc6da3ccafb23130302aa47611218c39f9cf6533d8280ed316e1a788f230` : 4 192 289 octets, 1 408 nœuds, 175 cartes, 568 liens.
C’est le blob qu’a lu le sixième pilote ; la couche n’a pas bougé depuis. **Mesuré.**

| verbe (colonne) | libellé servi sur la carte | liens de `6.1` | liens de la famille « Tricherie » |
|---|---|---:|---:|
| `crossLink_Leverages` | exploite | 31 | 123 |
| `crossLink_Allows` | permet | 6 | 38 |
| `crossLink_IsRelatedTo` | est apparenté à | 6 | 31 |
| `crossLink_Inverts` | inverse | 1 | 8 |
| `crossLink_PredatesOn` | précède | 1 | 2 |
| `crossLink_Opposes` | s’oppose à | 0 | 7 |
| `crossLink_Denounces` | dénonce | 0 | 1 |
| `crossLink_Mirrors` | reflète | 0 | 0 |
| **total** | | **45** | **210** |

Les libellés sont ceux des cartes servies ; le test visuel les épingle mot pour mot
([`MindmapWrapperCapabilitiesTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.VisualTests/MindmapWrapperCapabilitiesTests.cs),
l. 1856, dictionnaire `fr`).

**Place des extrémités, mesuré :** 27 liens joignent deux **frères** (même nœud parent dans le `path`) et 18 sont
**hors hiérarchie** l’un de l’autre ; aucun ne joint un ancêtre à son descendant, ni un nœud à lui-même ; aucun ne
joint deux frères sous un verbe de ressemblance. **Symétrie, mesuré :** 38 liens sous un verbe dirigé, 7 sous un verbe
symétrique (`est apparenté à` 6, `inverse` 1). Les 45 liens portent sur **41 sources** et **37 cibles** ; 27 d’entre eux
restent dans la sous-famille, 18 sortent de la famille « Tricherie » (aucun ne va dans `6.2` ni dans `6.3`).

**Rejeu** (lecture seule, depuis la racine d’un checkout) :

```
python -I tools/2539-crosslink-grammar-witnesses.py --base d9647bfc \
    --query C-LIENS --query C-FAM --query C-HIE --format markdown
```

La table du §5, les comptes par verbe, par place et par sous-famille viennent d’un instrument **versionné** de la
lecture du blob, qui suit la même règle de lecture que la grammaire (`parse` : découpage sur `;`, cible résolue sur
`path`, première occurrence gagne) :

```
python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --family Tricherie --sub 6.1
```

Il rend la table des 45 liens (source, verbe, cible, place, famille) et les définitions des deux extrémités de chaque
ligne, dont les fragments que le §5 cite. Le contrôle des fragments cités est le même outil, en mode contrôle (§6.5) :

```
python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --family Tricherie --sub 6.1 \
    --check-doc docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md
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

## 4. Rencontres — cinq points à valider par la contre-lecture

**1. Le lien 08 (`Prémisse fausse` → `Faux effet`, `permet`) : deux lectures.** La source « Vous partez d’une base
erronée pour construire votre raisonnement » et la cible « Vous affirmez à tort que certaines conséquences découlent
directement de vos prémisses ». La première lecture : la base fausse rend possible l’affirmation d’une conséquence
non justifiée ; le corpus place d’ailleurs les deux nœuds l’un après l’autre sous `6.1.1.1` (n° 4 puis n° 5). La seconde
lecture : le « faux effet » naît d’une inférence fautive, non d’une prémisse fausse — une inférence peut être invalide
sur des prémisses vraies. **Ce dossier garde le lien** (rencontre 1, ligne 08 du §5) ; un avis contraire le retire sans
toucher le reste.

**La contre-revue du 01/01 (web2) est cet avis contraire** : la définition de la source ne nommerait ni conséquence ni
inférence, et le « à tort » de la cible porterait sur le lien entre prémisses et conséquences, non sur la vérité des
prémisses ; web2 retirerait le lien. **Le dossier le garde**, pour la raison nommée dans la ligne 08 : l’épreuve du
verbe `permet` — la source ouvre la possibilité de la cible, et la réciproque doit être fausse — est passée des deux
côtés (un faux effet s’énonce sur des prémisses vraies), et le « à tort » de la cible est précisément ce qu’une base
erronée produit. La lecture contraire est écrite ici pour que l’arbitrage reste ouvert : si l’owner la retient, le
compte passe de **14 garder à 13**, et la sous-famille `6.1` de 15 à 14 liens sortants.

**2. Les liens 05 et 10 : la même cible, deux sources qui ne se ressemblent pas.** `Information obsolète` (05) et
`Faux souvenir` (10) visent tous deux `Prémisse fausse`. La source du n° 10 nomme la caractéristique de la cible —
« de prétendus souvenirs qui sont en réalité erronés » — et le lien tient ; celle du n° 05 ne la nomme pas — « des
données dépassées » n’est pas « une base erronée » : une donnée dépassée n’est pas nécessairement fausse — et le lien
tombe. **La décision repose sur une différence de définition, pas sur une préférence** : une contre-lecture qui juge
« dépassées » comme une base erronée relève le n° 05 et le ferait passer de 14 à 15 liens gardés.

**3. Le lien 21 (`Stratégie de la tension` → `Appel au doute et à la crainte`) : la cible est la copie de la mère de la
source.** La source (`6.1.1.2.2.2.1.1`) est un enfant de `6.1.1.2.2.2.1` — `Appel au doute et à la crainte` — dont la
définition est identique mot pour mot à celle de la cible visée (`2.2.2.4.1`, famille « Influence »). Le lien traverse
donc la famille pour rejoindre la copie de sa propre mère. **Ce dossier garde le lien** (le lien est vrai : la stratégie
de la tension est une façon de semer le doute et la crainte, et sa fin — « justifier des mesures extrêmes » — lui est
propre) ; le choix de la copie plutôt que de la mère est une observation pour l’owner (§6.4 C).

**4. Les liens 42 et 44 : la relation de cas, dans les deux sens.** `Biais de confirmation` (42) et
`Omission d’une preuve clé` sont frères ; le premier est le plus large, le second un cas de lui — la cible se décrit en
décrivant la source, ce que l’épreuve du 27/12 exige pour `exploite` (§3, et le §4.5 du
[pilote « Insuffisance »](2438-pilote-liens-transverses-insuffisance-2026-12-26.md)) : la source n’en fait pas son
levier, et `est apparenté à` est interdit entre frères : le lien tombe. `Biais de publication` (44) vise
`Pensée sélective`, qui est **le générique** : la source y est un cas — elle est une façon de faire la cible, non un moyen
distinct pour une autre fin — et elle n’énonce aucune fin propre, que l’épreuve du 27/12 exige. **Le lien tombe donc
aussi**, pour le motif miroir : le verbe honnête serait `est apparenté à`, interdit entre frères. Les deux liens
tombent, pour deux motifs symétriques : 42 parce que la cible est un cas de la source, 44 parce que la source est un cas
de la cible.

**5. Les paires 12/17 et 18/23 : la même relation, deux verbes différents.** `Désinformation` → `Rumeur` (12, `exploite`)
et `Rumeur` → `Désinformation` (17, `permet`) portent la même relation en sens inverse, sous deux verbes différents ;
`Campagne de dénigrement` → `Potin` (18, `exploite`) et `Potin` → `Campagne de dénigrement` (23, `permet`) de même. La
grammaire n’a pas de règle qui l’interdise — la rencontre 1 du sixième pilote ne vise que le **même** verbe dirigé
dans les deux sens — mais l’application demandera de choisir, pour chaque paire, la flèche qui porte la relation.

---

## 5. Les 45 verdicts

Les fragments cités (entre guillemets) sont des sous-chaînes de la définition (`desc_fr`) ou du titre (`text_fr`) de la
source ou de la cible de leur ligne, à l’espace, à l’apostrophe et à la casse près ; un instrument en contrôle chacun
(§6.5). Les numéros sont ceux de la lecture de la couche, par `path` croissant de la source. « Frères » = même nœud
parent dans le `path`. Quand le verdict propose un autre verbe, la colonne du verbe montre le verbe **stocké** et le
verdict nomme le nouveau — **un seul lien change de verbe ici** (le n° 28, `exploite` → `est apparenté à`, par la
décision du 27/12 appliquée en §4).

| # | source (`path`) | verbe | cible (`path`) | verdict | raison |
|---|---|---|---|---|---|
| 01 | Minimisation (6.1.1.1.1.1) | `Inverts` | Exagération (6.1.1.1.1.2) | **garder** | l’axe est le traitement de l’emphase : « Vous atténuez intentionnellement certains éléments de vérité » d’un côté, « Vous accentuez certains aspects de manière démesurée » de l’autre ; chaque terme occupe un pôle. Le corpus nomme les deux dans un même nœud (6.1.1.1.1.3). |
| 02 | Homme de paille (6.1.1.1.1.2.1) | `IsRelatedTo` | Homme de paille (1.3.3.2.1) | **retirer** | même titre, définition identique mot pour mot — « Vous caricaturez l’argument de l’autre pour pouvoir le réfuter plus facilement » : le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 03 | Amplification et minimisation (6.1.1.1.1.3) | `Leverages` | Minimisation (6.1.1.1.1.1) | **retirer** | la source est le générique qui contient la cible — « Vous exagérez l’importance des problèmes ou minimisez celle de vos réussites » : le genre n’exploite pas sa propre branche, et la fin propre de la source n’est pas nommée ; `est apparenté à` est interdit entre frères (règle #1247). |
| 04 | Amplification et minimisation (6.1.1.1.1.3) | `Leverages` | Exagération (6.1.1.1.1.2) | **retirer** | même raison que le n° 03 : « Vous exagérez l’importance des problèmes » est le moyen même de la cible (« Vous accentuez certains aspects de manière démesurée »), non un levier d’une fin qui lui serait propre ; entre frères, `est apparenté à` est interdit. |
| 05 | Information obsolète (6.1.1.1.2) | `Leverages` | Prémisse fausse (6.1.1.1.4) | **retirer** | la source ne nomme pas la caractéristique de la cible : « Vous vous appuyez sur des données dépassées » n’est pas « Vous partez d’une base erronée » — une donnée dépassée n’est pas une base erronée — et le mécanisme de la source (« pour étayer vos arguments ») ne perd rien si l’on retire la cible ; `est apparenté à` est interdit entre frères. Contraste avec le n° 10 (rencontre 2, §4). |
| 06 | Fraude pieuse (6.1.1.1.3) | `Leverages` | Déformation (6.1.1.1.1) | **retirer** | le moyen de la source est la fin de la cible : « la tromperie » est « induire en erreur » ; la source n’a pas de fin distincte, et `est apparenté à` est interdit entre frères. |
| 07 | Ne pas en dire trop (6.1.1.1.3.3.1) | `Allows` | Mensonge par omission (6.1.1.1.3.3.2) | **retirer** | `permet` : « Votre argument vise à révéler le moins possible de vérité » n’ouvre pas la possibilité de « Votre argument omet des faits nécessaires à sa validité » : le volume de la vérité révélée et l’omission d’une preuve décisive sont deux actes distincts — la seconde est jugée dans la sous-famille 6.1.3.1.2 (nos 41 à 43) ; la source pose de plus sa limite, « sans pour autant être un mensonge ». |
| 08 | Prémisse fausse (6.1.1.1.4) | `Allows` | Faux effet (6.1.1.1.5) | **garder** | `permet` : « Vous partez d’une base erronée pour construire votre raisonnement » ouvre la possibilité de « Vous affirmez à tort que certaines conséquences découlent directement de vos prémisses » ; la réciproque est fausse (un faux effet s’énonce sur des prémisses vraies). Lecture fragile : l’autre lecture — le faux effet naîtrait d’une inférence fautive, non d’une prémisse fausse — retirerait ce lien (rencontre 1, §4). |
| 09 | Limitation des dommages (6.1.1.1.6) | `Leverages` | Déformation (6.1.1.1.1) | **garder** | « Vous admettez certaines vérités tout en en niant d’autres » est une présentation inexacte, « afin de limiter les dommages causés à votre argument » : la source se sert de « Déformation » pour limiter les dommages ; la fin est propre à la source, distincte de « afin d’induire en erreur », et la cible se décrit sans elle. |
| 10 | Faux souvenir (6.1.1.1.7) | `Leverages` | Prémisse fausse (6.1.1.1.4) | **garder** | « Vous fondez votre argument sur de prétendus souvenirs qui sont en réalité erronés » : la source nomme la caractéristique de la cible (« une base erronée ») et la fin lui est propre — fonder son argument ; « construire votre raisonnement » est la fin de la cible. Lecture fragile : les deux fins se ressemblent (rencontre 2, §4). |
| 11 | Confabulation (6.1.1.1.7.1) | `Leverages` | Histoire ad hoc (1.1.3.5.1) | **retirer** | les objets diffèrent : « Vous inventez des éléments au fil de votre argumentation » n’est pas « Vous inventez un récit spéculatif pour expliquer un phénomène, sans possibilité de vérification » : ni levier, ni schéma commun. |
| 12 | Désinformation (6.1.1.2.1) | `Leverages` | Rumeur (6.1.1.2.2) | **retirer** | les deux nœuds nomment deux actes disjoints : « Vous diffusez sciemment une information incorrecte » (produire) n’est pas « Vous appuyez votre argument sur une information non vérifiée » (s’appuyer) ; la source n’ouvre pas la possibilité de la cible. |
| 13 | Chambre d’écho (6.1.1.2.1.2) | `Allows` | Fake news (6.1.1.2.1.1) | **retirer** | `permet` : « des opinions qui circulent sans être remises en question » n’ouvre pas la possibilité de « de fausses informations sciemment présentées comme des actualités » : l’objet de la source (des opinions) n’est pas celui de la cible (des informations fausses). |
| 14 | Astroturfing (6.1.1.2.1.3) | `IsRelatedTo` | Conditionnement social (2.3.2.4) | **retirer** | « Vous créez l’illusion d’un mouvement populaire » ne dit rien de « Vous influencez un groupe en vous appuyant sur ses normes, ses rôles ou ses attentes sociales » : aucun des sept autres verbes ne s’énonce avec sa raison, et le résidu honnête ne peut pas porter un lien dont aucune caractéristique ne se trouve dans l’autre extrémité. |
| 15 | Canard (6.1.1.2.1.4) | `IsRelatedTo` | Argument par ouï-dire (1.1.2.1.1) | **garder** | la source est un cas de la cible : « une histoire non vérifiée » est « des propos rapportés et donc invérifiables » ; le particulier n’est pas substituable au générique, et aucun autre verbe ne s’énonce avec sa raison : `est apparenté à` est le résidu exact. |
| 16 | Stratégie du chat mort (6.1.1.2.1.5) | `IsRelatedTo` | Stratégie du chat mort (7.2.1.1.1.2.1) | **retirer** | même titre, définition identique mot pour mot — « Vous détournez intentionnellement l’attention des problèmes importants en créant un scandale ou une controverse choquante » : le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 17 | Rumeur (6.1.1.2.2) | `Allows` | Désinformation (6.1.1.2.1) | **retirer** | `permet` : « Vous appuyez votre argument sur une information non vérifiée qui circule de personne en personne » n’ouvre pas la possibilité de « Vous diffusez sciemment une information incorrecte » : ce sont deux actes disjoints, l’un de consommation, l’autre de production. |
| 18 | Campagne de dénigrement (6.1.1.2.2.1) | `Leverages` | Potin (6.1.1.2.2.3) | **garder** | « Vous diffusez de fausses accusations, des ragots et des calomnies » : la source se sert de « Potin » pour « nuire à la réputation d’une personne ou d’un groupe » ; la fin est propre à la source, et la cible se décrit sans elle. |
| 19 | Campagne de murmures (6.1.1.2.2.1.1) | `Leverages` | Potin (2.3.2.3.3.4) | **garder** | « Vous répandez des rumeurs nuisibles ou des insinuations à propos d’une cible » : la source se sert de « Potin » — « Vous partagez des histoires informelles ou des rumeurs sur la vie personnelle d’autres personnes » — et la fin lui est propre (« tout en évitant d’être identifié »). La cible est la copie de `Potin` (6.1.1.2.2.3), de définition identique (§6.4 B). |
| 20 | Appel au doute et à la crainte (6.1.1.2.2.2.1) | `Leverages` | Appel au doute et à la crainte (2.2.2.4.1) | **retirer** | même titre, définition identique mot pour mot — « Vous diffusez des informations négatives, souvent vagues, pour semer la peur et la méfiance, et rallier le public à votre cause » : le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 21 | Stratégie de la tension (6.1.1.2.2.2.1.1) | `Leverages` | Appel au doute et à la crainte (2.2.2.4.1) | **garder** | la source est un cas de la cible : « Vous créez un climat de tension » est « Vous diffusez des informations négatives, souvent vagues, pour semer la peur et la méfiance » ; la fin lui est propre — « pour justifier des mesures extrêmes » —, distincte de « rallier le public à votre cause ». La cible est la copie de la propre mère de la source (rencontre 3, §4 ; §6.4 C). |
| 22 | Appel à la panique morale (6.1.1.2.2.2.2) | `IsRelatedTo` | Appel à la panique morale (2.2.2.4.2) | **retirer** | même titre, définitions identiques à une virgule près — la seule différence est la virgule avant « afin » (ratio 0,996 ; identiques mot pour mot une fois la ponctuation retirée) — « Vous suscitez l’indignation en présentant certaines actions comme immorales » : le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 23 | Potin (6.1.1.2.2.3) | `Allows` | Campagne de dénigrement (6.1.1.2.2.1) | **retirer** | `permet` : « Vous partagez des histoires informelles ou des rumeurs sur la vie personnelle d’autres personnes » n’ouvre pas la possibilité de « Vous diffusez de fausses accusations, des ragots et des calomnies pour nuire à la réputation » : le partage et la diffusion calomnieuse sont deux actes distincts, et l’effet (nuire) est celui de la cible. |
| 24 | Légende urbaine (6.1.1.2.3.1) | `IsRelatedTo` | Argument par ouï-dire (1.1.2.1.1) | **garder** | même structure que le n° 15 : « une histoire dont l’origine est douteuse » est « des propos rapportés et donc invérifiables » ; le particulier n’est pas substituable au générique : `est apparenté à` est le résidu exact. |
| 25 | Légende urbaine (6.1.1.2.3.1) | `PredatesOn` | Creepypasta (6.1.1.2.3.2) | **retirer** | `précède` : aucune date ni attribution n’établit l’ordre entre la légende urbaine et la creepypasta ; les deux nœuds sont frères, et leurs définitions ne diffèrent que par « destinée à faire peur ». |
| 26 | Creepypasta (6.1.1.2.3.2) | `Leverages` | Appel à la terreur (2.2.2.4) | **garder** | « une histoire d’origine douteuse destinée à faire peur » : la source se sert de « Appel à la terreur » — « Vous provoquez la peur chez votre auditoire » — pour faire peur ; la fin de la source n’est pas celle de la cible (« pour le persuader, en délaissant les arguments raisonnables »), et la cible se décrit sans elle. |
| 27 | Tapis volant (6.1.1.2.3.3) | `Leverages` | Appel au mépris (2.2.2.1) | **retirer** | « Vous appuyez votre argument sur un récit stéréotypé hostile envers une religion ou une culture » n’est pas « Vous présentez un élément de sorte qu’il paraisse condamnable, indigne d’attention ou indigne d’estime » : le récit stéréotypé n’est pas l’élément présenté comme condamnable ; ni levier, ni schéma commun. |
| 28 | Mème (6.1.1.2.4) | `Leverages` | Humour (2.1.2) | **changer → est apparenté à** | « sans tenir compte de leur véracité » est « sans vous appuyer sur des faits » : la source est un cas de la cible — un argument bâti sur des « éléments culturels populaires » est un argument d’humour — et le particulier n’est pas substituable au générique ; la source est une façon de faire la cible, non un moyen distinct pour une autre fin : l’épreuve du 27/12 écarte `exploite`, `est apparenté à` est le résidu exact. |
| 29 | Foutaise (6.1.1.3.3) | `Leverages` | Vendre des vessies pour des lanternes (6.1.1.3.4) | **garder** | « Vous tenez des propos manifestement mensongers » est « sans aucun fondement » : la source se sert de « Vendre des vessies pour des lanternes » pour « obtenir l’adhésion de votre auditoire » ; la fin est propre à la source, et la cible se décrit sans elle. |
| 30 | Étouffer l’affaire (6.1.1.3.7) | `Leverages` | Négation de la contre-preuve (7.1.3.5) | **retirer** | « Vous dissimulez progressivement des faits ou des raisons » n’est pas « vous la rejetez entièrement sans justification » : cacher et refuser de répondre sont deux gestes distincts ; l’effet commun (le fait n’est pas examiné) est celui de la cible. |
| 31 | Parjure (6.1.1.3.8) | `Leverages` | Falsification (6.1.1.3.6) | **retirer** | « Votre argument viole un serment que vous avez fait face à une autorité » ne dit pas « Vous modifiez, au cours de la discussion, les raisons ou les faits » : ni levier, ni schéma commun ; entre frères, `est apparenté à` est interdit. |
| 32 | Mythomanie (6.1.1.3.9) | `Leverages` | Fabrication (6.1.1.3.5) | **retirer** | « une compulsion au mensonge » ne dit pas « Vous inventez, au fil de la discussion, des raisons pour soutenir votre conclusion » ; la source n’énonce ni moyen ni fin, et `est apparenté à` est interdit entre frères. |
| 33 | Accroche (6.1.2.1.1) | `Leverages` | Appel au slogan (2.1.1.4.1) | **garder** | « une formule courte et marquante » est « une formule concise et accrocheuse » : la source se sert de « Appel au slogan » pour « retient l’attention » ; la fin est propre à la source, distincte de « Afin de convaincre votre auditoire », et la cible se décrit sans elle. |
| 34 | Accroche (6.1.2.1.1) | `Leverages` | Élément de langage (5.1.2.3.2.1) | **retirer** | « une formule courte et marquante » n’est pas « des formules toutes faites, chargées idéologiquement » : la source fabrique sa formule, la cible en recycle une toute faite ; ni levier, ni schéma commun. |
| 35 | Pseudohistoire (6.1.2.1.4) | `Leverages` | Extraction de citations (6.1.2.1.2) | **retirer** | « Vous présentez des versions biaisées d’événements historiques » n’est pas « Vous choisissez des citations hors contexte » : la source réécrit l’histoire, la cible isole une citation ; seule la fin se ressemble, et une fin commune n’est pas un levier. Entre frères, `est apparenté à` est interdit. |
| 36 | Citogenèse (6.1.2.2.1) | `Allows` | Effet Woozle (6.1.2.2.2) | **garder** | `permet` : « Vous diffusez des citations qui semblent fiables uniquement parce qu’elles sont répétées » crée les conditions de « Vous croyez en l’existence ou en la véracité d’une thèse parce qu’elle est répétée dans les médias ou la littérature » ; la réciproque est fausse (croyance par répétition n’impose pas votre propre diffusion). |
| 37 | Demande d’exemption (6.1.3.1.1.1.1) | `Leverages` | Appel à la pitié (2.2.1.4) | **garder** | « Votre argument met en avant votre pathos » est « Vous faites appel à la compassion de votre auditoire » : la source se sert de « Appel à la pitié » pour « demande une considération spéciale » ; la fin est propre à la source, distincte de « gagner son soutien sans argumenter sur le fond », et la cible se décrit sans elle. |
| 38 | Bouc émissaire (6.1.3.1.1.3.2) | `Leverages` | Bouc émissaire (2.3.2.4.1.2) | **retirer** | même titre, définitions différentes — « Votre argument rejette la responsabilité sur un individu ou un groupe » / « Cibler un individu ou un groupe pour le blâmer pour des problèmes dont il n’est pas responsable » : le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A, homonyme). |
| 39 | Bouc émissaire (6.1.3.1.1.3.2) | `Leverages` | Ignorer la contre-preuve (6.1.3.1.1.3.1) | **retirer** | « Votre argument rejette la responsabilité sur un individu ou un groupe » ne dit pas « Votre argument ignore les preuves qui l’invalident » : blâmer et ignorer sont deux gestes distincts ; ni levier, ni schéma commun ; entre frères, `est apparenté à` est interdit. |
| 40 | Mauvaise foi (6.1.3.1.1.4) | `Leverages` | Présentation unilatérale (6.1.3.1.1.3) | **retirer** | « Votre argument est de mauvaise foi » ne nomme aucun moyen — la définition est une disposition, non un procédé — et ne dit rien de « Vous ne présentez que les faits nécessaires à votre conclusion » ; entre frères, `est apparenté à` est interdit. |
| 41 | Argument par la lecture sélective (6.1.3.1.2.1) | `Leverages` | Omission d’une preuve clé (6.1.3.1.2.2) | **retirer** | « Vous choisissez de mettre en évidence les arguments les plus faibles de l’autre camp » ne dit pas « Vous ignorez volontairement une preuve essentielle qui remet en question votre point de vue » : l’une choisit ce qu’elle met en avant chez l’adversaire, l’autre écarte ce qui contredit sa propre position ; ni levier, ni schéma commun. Entre frères, `est apparenté à` est interdit. |
| 42 | Biais de confirmation (6.1.3.1.2.3) | `Leverages` | Omission d’une preuve clé (6.1.3.1.2.2) | **retirer** | « en excluant tout ce qui peut la contester » exclut plus large que « une preuve essentielle qui remet en question votre point de vue » : la cible est un cas de la source, non son levier ; entre frères, `est apparenté à` est interdit. Contraste avec le n° 44 (rencontre 4, §4). |
| 43 | Scotomisation (6.1.3.1.2.4) | `Leverages` | Omission d’une preuve clé (6.1.3.1.2.2) | **retirer** | « Votre argument nie des événements qui vous sont pourtant arrivés » n’est pas « Vous ignorez volontairement une preuve essentielle » : nier le passé et écarter une pièce sont deux gestes distincts ; ni levier, ni schéma commun. Entre frères, `est apparenté à` est interdit. |
| 44 | Biais de publication (6.1.3.1.3) | `Leverages` | Pensée sélective (6.1.3.1.2) | **retirer** | la source est une façon de faire la cible : « Vous favorisez la diffusion des études qui donnent des résultats positifs, en omettant celles qui échouent ou qui sont moins concluantes » est « Vous ne retenez que les faits nécessaires pour soutenir votre conclusion » ; la source n’énonce aucune fin propre, que l’épreuve du 27/12 exige, et ne nomme rien du générique. Le verbe honnête serait `est apparenté à`, interdit entre frères : le lien tombe (rencontre 4, §4). |
| 45 | Biais de financement (6.1.3.1.4) | `Leverages` | Pensée sélective (6.1.3.1.2) | **retirer** | « Vos opinions ou vos conclusions sont influencées par les sources de financement » ne dit pas « Vous ne retenez que les faits nécessaires pour soutenir votre conclusion » : le biais de financement n’est pas une pensée sélective ; ni levier, ni schéma commun. Entre frères, `est apparenté à` est interdit. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 14 | 31,1 % | 01, 08, 09, 10, 15, 18, 19, 21, 24, 26, 29, 33, 36, 37 |
| retirer | 30 | 66,7 % | 02, 03, 04, 05, 06, 07, 11, 12, 13, 14, 16, 17, 20, 22, 23, 25, 27, 30, 31, 32, 34, 35, 38, 39, 40, 41, 42, 43, 44, 45 |
| changer le verbe | 1 | 2,2 % | 28 (→ `est apparenté à`) |
| **total** | **45** | **100 %** | les trois parts arrondies font 100,0 % |

**Dérivé** de la table du §5. Par verbe d’origine : `Leverages` 31 (9 garder, 1 changer le verbe, 21 retirer) ;
`Allows` 6 (2 garder, 4 retirer) ; `IsRelatedTo` 6 (2 garder, 4 retirer) ; `Inverts` 1 (1 garder) ; `PredatesOn` 1
(0 garder, 1 retirer) ; `Opposes` 0 ; `Denounces` 0 ; `Mirrors` 0. Par place : entre **frères**, 27 liens — 7 gardés,
20 retirés ; **hors hiérarchie**, 18 liens — 7 gardés, 1 changement de verbe, 10 retirés.

La part des liens conservés (15 liens sur 45, soit 33,3 %, dont un qui change de verbe ; 31,1 % pour les seuls `garder`)
est en deçà de celle du sixième pilote — **mesuré** sur sa table : 55 sur 134, soit 41,0 %, `garder` et changements de
verbe compris ; 35,1 % pour les seuls `garder`. Le profil des verbes se rapproche sur trois d’entre eux : `exploite` en
conserve 9 sur 31 (29,0 %) — le n° 28, lui aussi stocké sous `exploite`, passe à `est apparenté à` — là où le sixième
pilote en gardait 16 sur 73 (21,9 %) et le premier 14 sur 27 (51,9 %) ; `inverse` tient son unique lien, et 12 des 14
liens du sixième pilote ; `précède` ne tient aucune fois, ici comme sur les 14 du sixième. Il s’en écarte sur `permet`
(2 sur 6 ici, 5 sur 7 là-bas) et sur `est apparenté à` (2 sur 6, 3 sur 10). **Mesuré** sur les tables des trois pilotes.
Sur les six tranches de la famille, la part conservée va de 0 % (`6.3.1.1`, 40 liens) à 66,7 % (`6.3.3`, 16 sur
24) — **dérivé** des six tables.

### 6.2 Les 30 retraits se répartissent en trois causes

**Cinq liens joignent deux positions d’un même sophisme** (02, 16, 20, 22, 38) : trois **copies** (même titre, définition
identique mot pour mot : 02, 16, 20), un **quasi-doublon** (même titre, définitions identiques à une virgule près : 22)
et un **homonyme** (même titre, définitions différentes : 38).
Aucun n’a de date à invoquer, et le lien ne dit pas une relation entre deux sophismes : il relie deux positions d’un
même sophisme. Retirer est juste dans les deux issues possibles — si l’owner fusionne les positions, le lien disparaît
avec l’une d’elles ; s’il les garde comme deux positions assumées, aucune flèche n’a de sens entre deux nœuds qui
disent la même chose. **Grain nommé : confluence** (§6.4 A).

**Vingt liens entre frères ne passent pas l’épreuve de leur verbe** (03, 04, 05, 06, 07, 12, 13, 17, 23, 25, 31,
32, 35, 39, 40, 41, 42, 43, 44, 45) : quinze `exploite` (03, 04, 05, 06, 12, 31, 32, 35, 39, 40, 41, 42, 43, 44,
45), quatre `permet` (07, 13, 17, 23) et un `précède` (25). Ce n’est pas la règle #1247 qui les condamne — elle ne vise
que les verbes de ressemblance — mais l’épreuve du verbe : la définition de la source ne dit pas qu’elle repose sur la
cible, ou n’en ouvre pas la possibilité. Et le verbe de remplacement n’existe pas : `reflète` et `est apparenté à` sont
interdits entre frères (§3).

**Cinq liens hors hiérarchie ne laissent aucun verbe s’énoncer avec sa raison** (11, 14, 27, 30, 34) : quatre sous
`exploite` (11, 27, 30, 34) et un sous `est apparenté à` (14) ; définition de la source et définition de la cible ne
disent ni le même geste, ni le même défaut, ni un levier de l’un sur l’autre.

**Un lien change de verbe** (28) : la source est une façon de faire la cible, donc le verbe honnête est
`est apparenté à` (décision du 27/12, §4.5 du [pilote « Insuffisance »](2438-pilote-liens-transverses-insuffisance-2026-12-26.md)) ;
il reste parmi les liens conservés.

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

**Mesuré** sur `master` `d9647bfc`, requête `C-HIE` de la commande du §2 — les mêmes chiffres que le §6.3 du sixième
pilote : la couche est identique depuis `0a24a16b`. Par famille d’origine (liens entre frères / liens sortants) :
1 : 28/64 ; 2 : 78/134 ; 3 : 29/55 ; 4 : 16/29 ; 5 : 17/30 ; **6 : 126/210** ; 7 : 20/46.

La mesure de couche dit le **poids**, pas le verdict : la famille « Tricherie » (126 liens entre frères sur 210) a été lue
lien par lien, en six tranches ; ce que ses tables conservent est mesuré au §7.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Cinq groupes de même titre joints par un lien sortant de `6.1`.** Le corpus porte des groupes de même titre
(`norm` : NFC, casse, espaces) ; cinq d’entre eux sont joints par un lien sortant de la sous-famille : `Homme de
paille` (6.1.1.1.1.2.1 / 1.3.3.2.1), `Stratégie du chat mort` (6.1.1.2.1.5 / 7.2.1.1.1.2.1), `Appel au doute et à la
crainte` (6.1.1.2.2.2.1 / 2.2.2.4.1), `Appel à la panique morale` (6.1.1.2.2.2.2 / 2.2.2.4.2), `Bouc émissaire`
(6.1.3.1.1.3.2 / 2.3.2.4.1.2). Trois sont des **copies** (définition identique mot pour mot : 02, 16, 20), la quatrième
un **quasi-doublon** (définitions identiques à une virgule près — la virgule avant « afin » : 22), le cinquième un
**homonyme** (définitions différentes : 38). **Mesuré** : le recensement des définitions identiques (commande du F) garde
les trois copies et écarte les deux autres. Les cinq sont les retraits de confluence du §6.2. **Relevé, non tranché** :
la fusion de deux positions est une décision de taxonomie.

**B. Une définition identique sous un même titre, dans deux familles.** `Potin` (6.1.1.2.2.3, famille « Tricherie ») et
`Potin` (2.3.2.3.3.4, famille « Influence ») portent le **même titre** et la **même définition** (« Vous partagez des
histoires informelles ou des rumeurs sur la vie personnelle d’autres personnes… »). Trois liens de la sous-famille
touchent l’une des deux positions : le lien 19 vise la copie de la famille « Influence » ; les liens 18 et 23 joignent
**les mêmes deux positions** — `Campagne de dénigrement` et la copie de « Tricherie » — dans les deux directions et sous
deux verbes différents (`exploite` et `permet`). **Deux flèches entre les mêmes deux positions, sous deux verbes et deux
directions** — une observation pour l’owner (§4, rencontre 5).

**C. Une cible qui est la copie de la propre mère de la source.** Le lien 21 part de `Stratégie de la tension`
(6.1.1.2.2.2.1.1) vers `Appel au doute et à la crainte` (2.2.2.4.1) alors que la mère de la source, `Appel au doute et
à la crainte` (6.1.1.2.2.2.1), porte la même définition que la cible. Le lien traverse la famille pour rejoindre la
copie de sa propre mère ; un lien vers `6.1.1.2.2.2.1` porterait la même relation sans traverser la frontière.

**D. Une définition n’énonce ni moyen ni fin.** `Mauvaise foi` (6.1.3.1.1.4) est définie par « Votre argument est de
mauvaise foi. » — une disposition, pas un mécanisme : son lien (n° 40) ne peut être jugé que par cette absence, et il
tombe pour cette raison. C’est le seul cas de la sous-famille ; toutes les autres définitions nomment au moins un
geste.

**E. Deux nœuds dont le nom et la définition ne disent pas la même chose.** `Rumeur` (6.1.1.2.2) est le nœud qui
**repose sur** une rumeur (« Vous appuyez votre argument sur une information non vérifiée qui circule de personne en
personne ») et non le nœud qui **est** une rumeur ; `Désinformation` (6.1.1.2.1) est un acte de production. Les deux
nœuds sont les racines de deux branches voisines, et le nom de l’un ne recouvre pas sa définition. Les liens 12 et 17
portent cette relation dans les deux sens (rencontre 5, §4) ; ils tombent tous deux, mais le décalage entre le nom et
la définition est **une observation pour l’owner**.

**F. Cinq nœuds de `6.1` portent la définition d’un autre nœud, sans qu’aucun lien ne les joigne.** Le A ne nomme que
les groupes de même titre *joints par un lien sortant* ; la couche en porte cinq autres où c’est la **définition** qui
est identique, et le lien qui manque : `Exagération` (6.1.1.1.1.2) = `Exagération` (2.1.2.2.2) ; `Lance à incendie de
mensonges` (6.1.1.2.1.6) = `Lance à incendie du mensonge` (2.3.2.3.1.1.2) — les titres diffèrent, « de mensonges » et
« du mensonge » ; `Campagne de murmures` (6.1.1.2.2.1.1) = `Campagne de murmures` (5.3.3.2.1) ; `Potin`
(6.1.1.2.2.3) = `Potin` (2.3.2.3.3.4) — voir B ; `Indiscrétion anonyme` (6.1.1.2.2.3.1) = `Indiscrétion anonyme`
(5.3.3.1.1.2). **Mesuré** par l’instrument versionné :

```
python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --census-identiques --sub 6.1
```

Il sort huit paires dont un membre est en `6.1` : les trois du A (jointes par un lien) et les cinq ci-dessus (sans
lien). **Aucun verdict du §5 ne dépend d’elles** — mais le §6.2 renvoie à l’owner une décision de fusion, et ces cinq
paires la concernent au même titre que les trois du A. **Relevé, non tranché.**

Ordre de grandeur, couche entière : **39 groupes** de deux nœuds ou plus, **79 nœuds** concernés, dont **18** en
racine `6` — le même chiffre par l’égalité stricte du texte de la définition et par la règle de lecture du §6.5
(blancs, apostrophe, casse), que l’instrument sort avec la même commande.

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
python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --family Tricherie --sub 6.1 \
    --check-doc docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md
```

Les fragments hors §5 (renvois aux huit verbes, rencontres, titre du dossier) ne sont pas dans ce périmètre : le §3
cite la grille d’un autre dossier, pas le corpus.

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5 ; aucun jeton déplacé ici. Si les 45 verdicts sont appliqués lors de la PR CSV unique
prévue par l’ordre : **30 liens disparaissent**, **un lien change de colonne** (le n° 28, `exploite` → `est apparenté
à`) ; **29 lignes** du CSV sont touchées (source d’au moins un verdict non `garder` — moins que les 31 verdicts non
`garder`, plusieurs sources portant deux liens modifiés ; 41 sources distinctes portent un lien dans la sous-famille).
La sous-famille `6.1` passe de **45 à 15 liens sortants** : 9 `exploite`, 2 `permet`, 3 `est apparenté à`, 1 `inverse`.
**Cette sous-famille seule appliquée**, la famille « Tricherie » passerait de 210 à 180 liens sortants, et la couche de
**568 à 538** liens : `PredatesOn` 31 → 30, `Denounces` 9 → 9, `Leverages` 314 → 292, `Allows` 60 → 56, `Opposes` 25 → 25,
`Inverts` 41 → 41, `Mirrors` 1 → 1, `IsRelatedTo` 87 → 84. Le n° 28 quitte la colonne `Leverages`
pour la colonne `IsRelatedTo` ; 21 liens `exploite` et 4 liens `est apparenté à` disparaissent.

La famille « Tricherie » passe de **210 à 62 liens sortants** si les six tranches sont lues ensemble — **mesuré**, au
01/01/2027, après les contre-revues de web2 : l’instrument de plan (#2862, `tools/2438-p24-215-plan-liens.py`) rejoue
sur la couche de `d9647bfc` les six tables du §5 des six dossiers de tranche (les PR #2856 à #2861) et compte **46 garder,
147 retirer, 16 changer de verbe, 1 inverser le sens** — 164 opérations sur 168 cellules. La couche passe de **568 à 421**
liens : `Leverages` 314 → 209, `Allows` 60 → 29, `IsRelatedTo` 87 → 79, `Opposes` 25 → 23, `Inverts` 41 → 42,
`PredatesOn` 31 → 29, `Denounces` 9 → 9, `Mirrors` 1 → 1. De ces 62 liens, 26 vont à un nœud de la famille (25 entre
frères, 1 à un cousin). La sous-famille `6.1` y garde ses 15 liens sortants ; aucun lien des cinq autres tranches
n’y arrive, ni avant ni après (**mesuré**) : les 7 liens restants sont **internes** à la
sous-famille (27 avant, 7 après) ; les entrants venus de l’extérieur sont les 6 du début de
ce dossier (5 une fois les autres pilotes appliqués).

Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales et de l’OWL, et
la relecture des tests de couche (`CrossLinkArrowCountTests`, `CrossLinkSiblingRedundancyTests`,
`VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n’établit pas

- il ne juge **aucun** des 6 liens entrants depuis une autre famille (leurs verdicts, portés par les pilotes fusionnés,
  sont rappelés en tête du dossier), ni les liens entre frères hors `6.1` qui partagent un nœud avec la sous-famille ;
- les verdicts 08, 10 et 21 sont des **lectures** (deux drapeaux « lecture fragile » dans la table du §5 : les nos 08 et
  10 ; le n° 21 est une lecture signalée par la rencontre 3 du §4, sans drapeau dans la table) : la définition de la
  source n’y dit pas le dessein, ou la fin de la source s’y ressemble à celle de la cible ; les rencontres 1 à 5 en sont
  d’autres. La lecture contraire du n° 08, formulée par la contre-revue du 01/01, est écrite en rencontre 1 (§4) avec
  sa conséquence (14 garder → 13) ; un avis contraire les retourne sans toucher le reste ;
- il ne tranche pas les **confluences** qu’il nomme (§6.2, §6.4 A à C et F) : fusionner ou distinguer des positions est
  une décision de taxonomie ;
- il ne juge rien, sur le fond, des cinq autres tranches de la famille (`6.2`, #2857 ; `6.3.1.1`, #2858 ; `6.3.1.2`,
  #2859 ; `6.3.2`, #2860 ; `6.3.3`, #2861) : leurs comptes entrent dans la mesure de famille du §7, qui les suppose
  appliquées telles que déposées ;
- il ne vérifie pas que ses verdicts restent valables après l’application des cinq pilotes fusionnés qui ne le sont pas
  encore (celui de « Abus de langage » l’est depuis #2546) : leurs verdicts ne sont pas encore dans `master` ;
- ses comptes de couche viennent de l’instrument de grammaire et de l’instrument de table, tous deux versionnés et
  rejouables (§2) — à la différence du sixième pilote, dont le détail par famille venait d’un instrument non versionné ;
- son instrument de table est **rejouable mais pas joué par la CI** : aucun workflow ne l’appelle ; le contrôle du §6.5
  est donc à rejouer par le lecteur, avec la commande du §2.

---

*po-2024*
