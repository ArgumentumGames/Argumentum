# #2438 — pilote de requalification des liens transverses : la famille « Influence »

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Lane :** po-2024 · **Date :** 2026-12-29
**Base mesurée :** `master` `0a24a16b` · **Statut :** proposition en lecture seule — **aucune cellule du CSV n’est modifiée par ce dossier**.
**Version 2 — 29/12/2026 :** contre-lecture de po-2023 appliquée ; cinq verdicts retournés (24, 66, 84, 95, 131), un conservé après confrontation (23) ; tous les comptes des §6 et §7 recalculés sur la table révisée. Le détail, point par point, est au **§9**.
**Version 3 — 29/12/2026 :** relecture d’ai-01 appliquée ; dix liens `exploite` retirés, deux changés de verbe, un gardé contre avis ; tous les comptes des §6 et §7 recalculés. Le détail est au **§10**.
**Version 4 — 30/12/2026 :** contre-revue d’ai-01 appliquée ; trois verdicts retournés (74, 82, 122), la phrase du 27/12 écrite sur les cinq lignes changées vers `exploite` (54, 63, 69, 70, 97), deux corrections de forme ; tous les comptes des §6 et §7 recalculés. Le détail est au **§11**.

Ce dossier est le **sixième pilote** de #2438, demandé à la lane par l’ordre du pool
([#458](https://github.com/ArgumentumGames/Argumentum/issues/458), point 12 de l’ordre po-2024) :
« #2438, famille suivante : pilote en document seul, même méthode. L’application au CSV se fera en
une seule PR pour toutes les familles relues. » Il **n’ouvre aucune PR CSV**. Il applique la grille
**sans la réécrire** : le sens des huit verbes est celui du premier pilote
([`2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md`](2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md), §3),
validé le 06/12, précisé par son arbitrage
([`2438-arbitrage-liens-abus-de-langage-2026-12-06.md`](2438-arbitrage-liens-abus-de-langage-2026-12-06.md), §1),
par la réponse de l’auteur à la contre-lecture du second pilote
([`2438-pilote-liens-transverses-erreur-de-raisonnement-2026-12-19.md`](2438-pilote-liens-transverses-erreur-de-raisonnement-2026-12-19.md), §9),
et par la décision du 27/12 sur l’épreuve d’`exploite`
([`2438-pilote-liens-transverses-insuffisance-2026-12-26.md`](2438-pilote-liens-transverses-insuffisance-2026-12-26.md), §4.5).
Les troisième ([`2438-pilote-liens-transverses-obstruction-2026-12-26.md`](2438-pilote-liens-transverses-obstruction-2026-12-26.md), famille 7),
quatrième ([`2438-pilote-liens-transverses-erreur-mathematique-2026-12-26.md`](2438-pilote-liens-transverses-erreur-mathematique-2026-12-26.md), PR #2750)
et cinquième (famille 1) pilotes y sont lus comme des précédents.

La famille lue est **« Influence »** (racine `2`) : 420 nœuds, 30 cartes, **134 liens sortants**.
C’est la plus grande famille non relue avant la dernière : les deux restantes en portent 134 et
210 (**mesuré** sur `0a24a16b`, par famille d’origine). À 134 liens, elle dépasse le seuil d’une
centaine que l’ordre du cinquième pilote (point 3) posait pour couper une famille par sous-famille ;
l’ordre du 25/12 ne porte pas cette réserve et dit « famille suivante, en document seul, même
méthode » : elle est lue **en un seul morceau**, comme un seul dossier. Les **52 liens entrants
depuis une autre famille** restent hors périmètre : ils seront relus avec la famille qui les porte.
(78 liens de la famille sont internes — source et cible toutes deux en famille 2 ; ce sont ses liens
entre frères, jugés ici même au §5.)

---

## 1. Ce que ce pilote fait, et ce qu’il ne fait pas

**Il fait :**

1. il rend **134 verdicts**, un par lien sortant, selon la grille validée le 06/12 (§5) ;
2. il nomme **cinq rencontres** : des cas où la grille validée ne tranche pas d’elle-même, ou
   où deux précédents validés divergent (§4) ;
3. il mesure ce que la couche porte **au-delà du pilote** quand le pilote révèle un défaut de
   couche (§6.3, §6.4) ;
4. il relève, **sans les trancher**, ce que la lecture des définitions impose de constater :
   27 groupes de même titre touchant la famille 2, dont 13 que le pilote juge et un groupe interne
   à la famille ; 10 groupes de définition normalisée identique, dont deux paires à titres
   différents ; cinq quasi-doublons (§6.4) ;
5. il fait contrôler chaque fragment cité et chaque compte : un instrument non versionné vérifie
   que les **245 fragments** cités dans les raisons du §5 — 220 définitions et 24 titres — sont des
   sous-chaînes exactes, après normalisation des blancs, de l’apostrophe et de la casse, de la
   définition ou du titre de la source ou de la cible de leur ligne (la formule de la règle citée au
   n° 124 exceptée, qui n’est pas un fragment du corpus) ; que les fragments cités hors du §5 (ordre
   du pool, rencontres, renvoi des verbes) se retrouvent tels quels dans la base ou dans un document
   nommé ; et que les comptes
   des §6 et §7 se recalculent depuis la table du §5 rendue.

**Il ne fait pas :**

- il ne change **aucune** cellule des CSV (ni Fallacies, ni Virtues) ;
- il ne régénère ni carte mentale, ni OWL, ni copie de production ;
- il ne redéfinit **pas** les huit verbes (§3 est un renvoi) ;
- il ne tranche pas les **doublons** de nœuds qu’il constate : fusionner deux positions est un
  changement de taxonomie, qui appartient à l’owner (§6.4) ;
- il ne juge pas les liens **entrants depuis une autre famille** (52) ni la dernière famille non
  pilotée (210 liens sortants, **dérivé** : 568 − 30 − 29 − 55 − 64 − 46 − 134).

---

## 2. Le corpus mesuré

Un lien est une entrée d’une cellule `crossLink_*` ; une cellule peut en porter plusieurs,
séparés par `;`. La cible est le **`path`** taxonomique (par exemple `2.3.1.1.1.6`), jamais le
`PK` — les 134 cibles du pilote se résolvent toutes en `path`, aucune n’est non résolue (sur la
couche entière : 0 jeton non résolu sur 568), et aucun jeton n’est en outre le `PK` d’un **autre**
nœud que sa cible (contrôle d’ambiguïté : 0 cas). **Mesuré.**

Le fichier lu est le blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`, d’empreinte SHA-256
`2a4ebc6da3ccafb23130302aa47611218c39f9cf6533d8280ed316e1a788f230` : 4 192 289 octets,
1 408 nœuds, 175 cartes, 568 liens. C’est le blob qu’a lu le cinquième pilote. **Mesuré** (commande
de rejeu en fin de section).

| verbe (colonne) | libellé servi sur la carte | liens dans la famille |
|---|---|---:|
| `crossLink_Leverages` | exploite | 73 |
| `crossLink_PredatesOn` | précède | 14 |
| `crossLink_Inverts` | inverse | 14 |
| `crossLink_Opposes` | s’oppose à | 11 |
| `crossLink_IsRelatedTo` | est apparenté à | 10 |
| `crossLink_Allows` | permet | 7 |
| `crossLink_Denounces` | dénonce | 5 |
| `crossLink_Mirrors` | reflète | 0 |
| **total** | | **134** |

Les libellés sont ceux des cartes servies ; le test visuel les épingle mot pour mot
([`MindmapWrapperCapabilitiesTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.VisualTests/MindmapWrapperCapabilitiesTests.cs),
l. 1856, dictionnaire `fr`).

**Place des extrémités, mesuré :** 78 liens joignent deux **frères** (`exploite` 48, `inverse` 14,
`s’oppose à` 11, `permet` 3, `précède` 2) et 56 sont **hors hiérarchie** l’un de l’autre
(`exploite` 25, `précède` 12, `est apparenté à` 10, `dénonce` 5, `permet` 4) ; aucun ne joint un
ancêtre à son descendant, ni un nœud à lui-même ; aucun ne joint deux frères sous un verbe de
ressemblance — c’est le test
([`CrossLinkSiblingRedundancyTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.Tests/MindmapGeneration/CrossLinkSiblingRedundancyTests.cs),
l. 48 et 56). **Symétrie, mesuré :** 99 liens sous un verbe dirigé, 35 sous un verbe symétrique ;
la famille porte 11 paires réciproques — six au même verbe symétrique (48 ↔ 52, 71 ↔ 75,
72 ↔ 76, 77 ↔ 78, 80 ↔ 81, 126 ↔ 132), une à deux verbes symétriques différents (87 `s’oppose à`
↔ 88 `inverse`, la paire que compte le témoin `S-D`), deux au même verbe dirigé (09 ↔ 11,
107 ↔ 108 : deux des 10 paires `O-ALT` de la couche) et deux à deux verbes dirigés différents
(22 `précède` ↔ 23 `exploite`, 130 `précède` ↔ 131 `exploite`).

**Deux colonnes voisines, mesuré.** `type lien transverse` porte une valeur sur les 420 nœuds de la
famille — « Opposé », au nœud `2.2.3.1.4` — et 3 valeurs dans le corpus, toutes « Opposé ».
`+liens transverses` est une annotation libre, pas une couche de liens : 5 cellules non vides sur
420 (52 sur 1 408 dans le corpus) ; les cinq portent un seul jeton, tous des `path` valides
(`2.2.1.3` → `2.2.3` ; `2.2.2.3.1` → `2.2.2.2` ; `2.2.3` → `2.2.1.2.1` ; `2.2.3.1.4` → `2.2.1.4` ;
`2.3.2.3.1` → `6.3.1.2`), et aucune de ces cinq sources ne porte de lien dans la couche
(aucun recoupement). Voir §6.4 D.

**Rejeu** (lecture seule, depuis la racine d’un checkout) :

```
python tools/2539-crosslink-grammar-witnesses.py --base 0a24a16b \
    --query C-LIENS --query C-FAM --query C-HIE --query O-BILAN \
    --query S-R --query S-D --query P-MIX --query N-V --format markdown
```

Les comptes de la couche entière (§6.3), le bilan des obstructions et les listes de mêmes titres
sont rendus par cette commande ; les comptes propres à la famille 2 qu’elle porte (liens par verbe
et par famille d’origine de leur source — requêtes `C-LIENS` et `C-FAM` — ; liens de même titre
partant de la famille ou arrivant à elle — `N-V`) y sont confrontés, écart nul ; sa répartition par
place (§2) n’y figure pas et vient de l’instrument seul. Les groupes du §6.4 et la table des
134 liens viennent d’un instrument de lecture du blob qui suit la même règle de lecture que la
grammaire (`parse` : découpage sur `;`, cible résolue sur `path`, première occurrence gagne) ; il
n’est pas versionné. Chaque figure du §6.4 est dite **mesurée** sur cette base et n’a pas de
seconde source : c’est la limite que dit le §8.

---

## 3. Les huit verbes — renvoi

Le sens est celui du premier pilote (§3), repris du résolveur
([`CrossLinkResolver.cs`](../../Generation/Converters/Argumentum.AssetConverter/Mindmapper/CrossLinkResolver.cs),
l. 24–27 : les quatre derniers verbes sont symétriques). Rappel des épreuves appliquées ici, citées
sans modification :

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

Deux règles de la grille sont utilisées sans être rappelées à chaque ligne : `reflète` et
`est apparenté à` sont **interdits entre frères** (règle #1247, tenue par le test) ; `reflète`
exige une substitution qui **conserve la forme de l’erreur** — « le particulier n’est pas
substituable au générique » (arbitrage du 06/12, §1.2).

---

## 4. Rencontres — cinq points à valider par la contre-lecture

**1. Quatre paires réciproques qui touchent un verbe dirigé (09 / 11, 22 / 23, 107 / 108,
130 / 131).** Deux sont stockées au même verbe dirigé, `exploite` dans les deux sens :
09 / 11 `Appel au charabia` (2.1.1.5.2.2) — « Votre discours, embrouillé et peu intelligible,
s’appuie sur un langage prétendument savant censé intimider votre auditoire. » — ↔ `Effet puits`
(2.1.1.5.2.3) — « Vous employez des formules creuses et pompeuses qui donnent une impression de
profondeur, tout en restant vides de contenu précis. » ; et 107 / 108 `Humiliation` (2.3.2.3.1.4.2)
— « Vous utilisez la dégradation et l’humiliation pour manipuler autrui. » — ↔ `Abus verbal`
(2.3.2.3.1.4.3) — « Vous recourez à des attaques verbales pour intimider ou dominer. » L’épreuve de
`exploite` ne peut pas être vraie dans les deux sens. Le pilote garde un sens quand le levier se lit
dans le texte — 09 garde (l’effet puits est le levier du charabia), 11 tombe (l’effet puits ne
repose pas sur le charabia) — et retire les deux à 107 / 108, où ni l’une ni l’autre définition ne
dit qu’elle repose sur l’autre. Deux sont stockées sous deux verbes dirigés différents, `précède`
d’un sens et `exploite` de l’autre : 22 / 23 `Énumération` (2.1.3.2.1.1) — « Afin de marquer les
esprits, vous énumérez les différents éléments qui composent une idée d’ensemble. » — ↔
`Conglobation` (2.1.3.2.1.2) — « Afin de convaincre votre auditoire, vous énumérez plusieurs
arguments dont l’accumulation est censée prouver la conclusion exposée à la fin de votre
développement. » ; et 130 / 131 `Applaudissement` (2.3.3.4.2.5.1) — « Vous frappez vos mains l’une
contre l’autre pour exprimer l’approbation ou l’appréciation. » — ↔ `Standing ovation`
(2.3.3.4.2.5.4) — « Vous vous levez et applaudissez pour exprimer un respect ou une admiration
exceptionnels. » Là encore aucune date n’établit le `précède` (22 et 130 tombent) ; le `exploite` du
retour tient pour 23 — et non pour 131, dont la confrontation est ci-dessous. La question posée à
la contre-lecture : une paire réciproque sous un verbe dirigé admet-elle qu’un seul sens soit gardé
(09, 23) quand l’autre lien de la paire n’en porte pas la raison (11, 22, 130) ? Le pilote tient pour
oui — l’épreuve se joue sens par sens —, et retire les deux seulement quand aucun sens ne la passe
(107 / 108, 130 / 131).

**Confrontation des n° 23 et 131 à la règle du 27/12 (rencontre 3), demandée par la contre-lecture du
29/12.** L’énumération et l’applaudissement y sont des composantes de la source ; encore faut-il que
le moyen et la fin soient distincts, comme l’exige la décision du 27/12 (« `exploite` demande un
moyen et une fin distincts »). 23 : *la conglobation se sert de l’énumération pour convaincre votre auditoire* — la cible se décrit sans la source et
vise une autre fin, « afin de marquer les esprits » : l’épreuve passe, le lien reste. 131 : *la
standing ovation se sert de l’applaudissement pour exprimer un respect ou une admiration
exceptionnels* — la fin est celle de la cible même, « exprimer l’approbation ou l’appréciation », à
un degré supérieur : la source est une façon de faire la cible, le verbe que la règle prescrit
(`est apparenté à`) est interdit entre frères — **131 est retiré**, et la paire 130 / 131 tombe
entière, comme 107 / 108. Il reste deux liens gardés dans les paires réciproques sous un verbe
dirigé : 09 et 23.

**2. Deux `inverse` entre frères à l’axe mince (24, 84).** 24 : `Oxymore` (2.1.3.3.3) — « Vous
associez des mots opposés pour créer un effet de contraste ou de surprise. » — `inverse`
`Tautologie` (2.1.3.3.4) — « Vous répétez la même idée en utilisant différents mots, ce qui ne
fournit pas d’argument supplémentaire. » Axe : *le rapport des termes* — opposés / identique.
84 : `Appel à l’effet Linda` (2.3.1.5.5) — « Vous prétendez percevoir des signaux ou des
informations cachés que les autres ne détectent pas. » — `inverse` `Effet Hans le malin`
(2.3.1.5.4) — « Sans le vouloir, vous transmettez des indices qui modifient le comportement ou les
réponses de votre interlocuteur. » Axe : *l’indice et son possesseur* — celui que l’observateur
croit détenir / celui qu’il laisse échapper sans le vouloir. Lecture fragile, et fragile pour
l’auteur lui-même : pour 24 l’axe est celui des mots, non d’un procédé commun ; pour 84, c’est celui
des indices. Le dossier demandait un avis contraire pour les retirer — aucun verbe de ressemblance
n’est permis entre frères, il n’y a pas de troisième issue. La contre-lecture du 29/12 l’a donné :
associer des mots opposés et répéter une idée sous d’autres mots ne sont pas établis comme
inverses ; prétendre percevoir un indice et en émettre un sans le vouloir sont deux rôles
distincts, non deux pôles d’un même axe. **Les deux liens sont retirés** (24, 84) ; l’axe lu reste
consigné ici, et un arbitrage peut les rétablir.

**3. Dix liens entre frères où la source est une façon de faire la cible — la décision du 27/12
renvoie à `est apparenté à`, la règle #1247 l’interdit entre frères → `retirer` (18, 55, 85, 91,
93, 99, 100, 101, 118, 134).** La décision du 27/12 (cinquième pilote, §4.5) : « **`exploite`
demande un moyen et une fin distincts.** On doit pouvoir écrire « la source se sert de [la cible]
pour… », la cible se décrivant sans décrire la source, et la suite de la phrase disant autre chose
que la cible. Si la source **est une façon de faire** la cible, le verbe est `est apparenté à`. »
Appliquée aux dix liens, elle renvoie au résidu — et la règle #1247, tenue par
`CrossLinkSiblingRedundancyTests` (verbes de ressemblance `Mirrors`, `IsRelatedTo`, tolérance zéro
entre frères), interdit ce résidu entre frères. Aucun verbe ne reste : `retirer`. 18 `Parodie`
(2.1.2.2.2.2) → `Caricature` (2.1.2.2.2.1) : deux moyens de la dérision ; 85 `Ingénierie sociale
(politique)` (2.3.1.6) → `Cadrage` (2.3.1.1) : « au moyen de stratégies et de techniques diverses »
— le cadrage est une de ces techniques ; 91 `Charme superficiel` (2.3.2.1.3) → `Ingratiation`
(2.3.2.1.1) ; 93 `Prise de contrôle` (2.3.2.2) → `Conditionnement social` (2.3.2.4) : même geste —
influencer sans raison —, deux surfaces ; 99, 100, 101 `Ingénierie sociale (sécurité)` (2.3.2.2.5)
→ `Engagement` (2.3.2.2.1), `Perturbation-recadrage` (2.3.2.2.2), `Persistance` (2.3.2.2.3) : le
genre et ses techniques ; 118 `Triangulation` (2.3.2.3.5) → `Tactiques de pression` (2.3.2.3.2) ;
134 `Habillement` (2.3.3.5.2) → `Marqueur socioculturel` (2.3.3.5.1). Le n° 55 (`Équivoque
antithétique` → `Distanciation`) est signalé fragile : `garder` si l’on tient l’alternance pour le
levier même de la distanciation. La question à la contre-lecture : ces dix liens méritent-ils tous
le retrait, ou l’un d’eux garde-t-il `exploite` parce que la cible est un moyen distinct pour une
fin autre ?

**4. Sept `précède` vers un biais cognitif : cinq deviennent `exploite` (54, 63, 69, 70, 97), deux
sont retirés (66, 95).**
Tous hors hiérarchie, tous stockés `précède`, tous vers un nœud de la famille 6 : aucune date ni
attribution n’établit l’ordre. Pour cinq d’entre eux, la définition de la source nomme le procédé
qui se sert du biais comme levier — le biais existe sans le procédé ; pour les deux autres (66, 95),
le levier ne se lit pas dans les définitions (fin de cette rencontre). 54 `Cadrage` (2.3.1.1) —
« Votre formulation impose
un contexte qui oriente les conclusions. » — → `Effet de cadrage` (6.3.1.1.1.2.1) — « Vous réagissez
différemment selon la manière dont une information ou une situation est présentée. » ; 63 `Appel à
la validation subjective` (2.3.1.1.2) — « Pour faire accepter une proposition, vous faites en sorte
qu’elle prenne un sens particulier aux yeux de votre interlocuteur. » — → `Validation subjective`
(6.3.1.2.3.1.3.3) — « Vous croyez qu’une information est vraie parce qu’elle a un sens personnel
pour vous. » ; 66 `Ancrage` (2.3.1.1.4.1) — « Vous créez un lien entre un signal et une réaction
pour provoquer cette réaction chez votre public à l’avenir. » — → `Effet d’ancrage`
(6.3.1.1.1.2.1.3) — « Vous vous fiez trop fortement à la première information reçue lors de la prise
de décisions. » ; 69 `Exploiter le biais de négativité` (2.3.1.1.5) — « Vous axez votre discours sur
des considérations défavorables et pessimistes au détriment d’éventuels éléments positifs. » — →
`Biais de négativité` (6.3.1.2.1.1) — « Vous vous concentrez sur les éléments défavorables et
pessimistes, au détriment des aspects positifs possibles. » ; 70 `Jeu de contraste` (2.3.1.2.3.1) —
« Vous poussez votre adversaire vers une position en la faisant contraster avec la position
inverse. » — → `Effet de contraste` (6.3.1.1.1.2.1.1) — « Votre jugement est influencé par la
comparaison d’alternatives contrastées, altérant ainsi votre perception de la valeur ou de la
qualité réelle. » ; 95 `Leurre` (2.3.2.2.1.1.4) — « Vous séduisez votre auditoire avec une offre
prometteuse, puis la changez pour arriver à vos fins. » — → `Effet de leurre` (6.3.1.1.1.2.1.4) —
« Vous êtes influencé par une option supplémentaire qui rend une des options existantes plus
attrayante. » ; 97 `Sophisme des coûts irrécupérables` (2.3.2.2.1.1.4.1) — « Vous persuadez de la
nécessité d’investir d’avantage pour ne pas perdre ce qui a déjà été investi. » — → `Biais des
coûts irrécupérables` (6.3.1.2.3.1.1.3) — « Vous continuez une action inutile car vous avez déjà
investi du temps, de l’argent ou des efforts. » Pour cinq d’entre eux, l’épreuve du §4.5 passe : la
source se sert du biais pour autre chose que lui — imposer un contexte qui oriente les conclusions (54), faire accepter une proposition (63), axer votre discours sur des considérations défavorables et pessimistes (69), pousser votre adversaire vers une position (70), persuader de la nécessité d’investir davantage (97) —, et la cible existe sans elle : **`changer → exploite`**. Pour
66 et 95, elle échoue : l’ancrage associe un signal à une réaction sans se servir du poids de la
première information ; le leurre remplace une offre sans se servir d’une option supplémentaire —
retirer le biais, la manœuvre garde son mécanisme. Les deux paires ne partagent que le radical du
titre (*ancrage*, *leurre*) : `précède` échoue, `exploite` échoue, et `est apparenté à` ne dirait
rien de plus que la communauté du mot. Le dossier proposait d’abord ces deux changements ; la
contre-lecture du 29/12 a montré qu’ils ne découlent pas des définitions citées, et son avis est
suivi : **`retirer`** (66, 95).

**5. Les 31 `exploite` gardés, relus à la règle du 27/12 (contre-revue d’ai-01 du 29/12).**
La règle s’écrit : « on doit pouvoir écrire « la source se sert de [la cible] pour… », la cible se
décrivant sans décrire la source, et la suite de la phrase disant autre chose que la cible ». Les
31 liens gardés sous `exploite` ont été relus un par un sur les définitions du corpus : la phrase
est maintenant **écrite** dans la raison de chaque ligne du §5, et la fin qu’elle nomme est
**extraite de la définition de la source** — un instrument la soulève mot pour mot, elle n’est pas
reformulée. Dix liens **tombent** (32, 49, 59, 67, 86, 92, 94, 106, 110, 124) : soit la fin de la
source est celle de la cible, soit la source n’a pas de fin qui lui soit propre ; les dix sont
entre frères, donc `est apparenté à` est interdit et le verdict est `retirer`. Deux liens
**changent de verbe** (51, 112) : `est apparenté à`, permis puisque les deux nœuds ne sont pas
frères. Un lien est **gardé contre l’avis** de la contre-revue (34) : sa fin est distincte de celle
de la cible, comme au n° 23 — voir §10. **La contre-revue d’ai-01 du 30/12 relit ces phrases à voix haute et en retire trois** (74, 82, 122 : la peur n’est pas un levier ; la source de 82 nomme le trucage, non l’influence subconsciente ; celle de 122 ne dit pas qu’elle fait porter une faute) — 16 `exploite` restent gardés ; les cinq liens changés vers `exploite` (54, 63, 69, 70, 97) portent la phrase dans la table du §5 (§11).

---

## 5. Les 134 verdicts

Les fragments cités (entre guillemets) sont, sauf la formule de la règle citée au n° 124, des
sous-chaînes de la définition (`desc_fr`) ou du titre (`text_fr`) de la source ou de la cible de
leur ligne, à l’espace, à l’apostrophe et à la casse près (la base porte des espaces insécables,
rendues ici par des espaces simples, et des majuscules de début de phrase que la citation ne garde
pas toujours) ; les titres sont ceux que nomme la phrase « la source se sert de [la cible] pour… ».
Un instrument en contrôle chacun, après la même normalisation, comme sous-chaîne de la définition
ou du titre de la source ou de la cible de sa ligne. Les numéros sont ceux de la lecture de la couche, par `path`
croissant de la source. « Frères » = même nœud parent dans le `path`. Les noms d’axe que donne la
lecture sont en *italique*. Quand le verdict propose un autre verbe, la colonne du verbe montre le
verbe **stocké** et le verdict nomme le nouveau.

| # | source (`path`) | verbe | cible (`path`) | verdict | raison |
|---|---|---|---|---|---|
| 01 | Argument par la question (2.1.1.1) | `Leverages` | Pétition de principe (2.1.1.2) | **retirer** | « Vous posez une question piégée ou complexe pour amener votre interlocuteur à donner une réponse qui le mettra en difficulté » ne repose pas sur « un argument qui suppose déjà vrai ce que vous cherchez à prouver » : la question piégée joue sur la réponse, pas sur la présupposition de la conclusion. Ni levier, ni schéma commun. |
| 02 | Question multiple (2.1.1.1.2) | `Leverages` | Déluge argumentatif (7.1.3.2.1) | **retirer** | « Vous demandez à votre interlocuteur de répondre à plusieurs questions complexes en une seule fois » : la cible, elle, parle « extrêmement vite pour présenter un maximum d'arguments » — moyens distincts (empilement / vitesse). L'effet (l'adversaire ne peut répondre à tous les points) est celui de la cible, comme au n° 15 du pilote Obstruction : lecture fragile. |
| 03 | Pétition de principe (2.1.1.2) | `IsRelatedTo` | Pétition de principe (4.1.1) | **retirer** | même titre, définition à un mot près (« déjà vrai ce que vous cherchez à prouver » / « déjà ce que vous essayez de prouver ») : le lien unit deux positions d'un même sophisme. Grain nommé : confluence (§6.4 A). |
| 04 | Définition persuasive (2.1.1.3) | `Denounces` | Définition persuasive (5.1.2.3) | **retirer** | même titre, définitions identiques à l'ordre des mots près — « vous définissez des termes de manière biaisée pour orienter le débat en votre faveur » ; le lien `dénonce` sa propre copie. Grain nommé : confluence (§6.4 A). |
| 05 | Pensée cliché (2.1.1.4.3) | `IsRelatedTo` | Pensée clichée (1.1.1.4) | **retirer** | titres synonymes (`Pensée cliché` / `Pensée clichée`), définition identique à l'ordre des mots près — « Vous basez vos arguments sur des expressions toutes faites comme si elles constituaient une preuve solide » ; paraphrase sous un titre voisin, que le témoin des mêmes titres ne voit pas. Grain nommé : confluence (§6.4 B). |
| 06 | Jargon scientifique (2.1.1.5.1.2.4.1) | `Leverages` | Défaut d’élucidation (5.1.1.1) | **retirer** | le jargon donne « un air de sérieux à votre argumentation » ; la cible parle de « définitions trop complexes qui obscurcissent plutôt qu'elles n'éclairent vos propos » : la source est un lexique, la cible une définition. La cible est elle-même la copie de `Défaut de clarification` (7.1.3.1) (§6.4 B). Lecture fragile : l'effet d'opacité est commun. |
| 07 | Fedspeak (2.1.1.5.1.2.5.1) | `Leverages` | Expression vague (5.3.2.1) | **garder** | « pour prévenir les réactions excessives à vos déclarations » : la source se sert de « Expression vague » pour prévenir les réactions excessives à vos déclarations — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 08 | Effet d’impact (2.1.1.5.2) | `Leverages` | Mots fourbes (5.1.2.3.1) | **retirer** | « des mots dont les connotations peuvent influencer votre auditoire » n'est pas « des termes sous-entendus pour donner l'illusion d'une affirmation précise » : connoter et simuler la précision sont deux mécanismes distincts. |
| 09 | Appel au charabia (2.1.1.5.2.2) | `Leverages` | Effet puits (2.1.1.5.2.3) | **garder** | « intimider votre auditoire » : la source se sert de « Effet puits » pour intimider votre auditoire — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 10 | Appel au charabia (2.1.1.5.2.2) | `Leverages` | Défaut d’élucidation (5.1.1.1) | **retirer** | même raison que le n° 06 : un discours « embrouillé et peu intelligible » ne dit pas des « définitions trop complexes qui obscurcissent plutôt qu'elles n'éclairent vos propos » ; la cible est la copie de `Défaut de clarification` (7.1.3.1). Lecture fragile. |
| 11 | Effet puits (2.1.1.5.2.3) | `Leverages` | Appel au charabia (2.1.1.5.2.2) | **retirer** | réciproque du n° 09 : l'effet puits (« des formules creuses et pompeuses ») ne repose pas sur le charabia — « un langage prétendument savant » ; l'épreuve de `exploite` ne peut pas être vraie dans les deux sens. Rencontre 1 (§4). |
| 12 | Effet puits (2.1.1.5.2.3) | `IsRelatedTo` | Sophisme philosophique (5.1.3.3) | **retirer** | « des formules creuses et pompeuses qui donnent une impression de profondeur » et « une manière qui soulève des problèmes quant à l'application de la logique à la connaissance » ne disent ni le même geste ni le même défaut. |
| 13 | Titre sensationnel (2.1.1.5.2.4.2.1) | `Leverages` | Mots fourbes (5.1.2.3.1) | **retirer** | « des formules dramatiques et des titres accrocheurs pour attirer l'attention » n'est pas « des termes sous-entendus pour donner l'illusion d'une affirmation précise » : attirer l'attention et simuler la précision sont distincts. |
| 14 | Acception sélective (2.1.1.6.1) | `Leverages` | Glissement lexical polysémique (5.3.2.2) | **garder** | « prendra, pour une communauté ciblée, un sens différent de celui que percevra le grand public » : la source se sert de « Glissement lexical polysémique » pour prendre, pour une communauté ciblée, un sens différent de celui que percevra le grand public — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 15 | Conjugaison émotive (2.1.1.6.4) | `Denounces` | Conjugaison émotive (5.1.2.2.2.2) | **retirer** | même titre et définition identique mot pour mot — « Vous utilisez des verbes différents pour décrire le même comportement » ; le lien `dénonce` sa propre copie. Grain nommé : confluence (§6.4 A). |
| 16 | Conjugaison émotive (2.1.1.6.4) | `Leverages` | Langage moralisateur (2.1.1.6.3) | **retirer** | frères ; choisir ses verbes selon « que vous approuvez ou non la personne concernée » ne produit pas « un discours méprisant censé influer sur votre auditoire » : la source ne nomme ni le mépris ni la position visée ; `est apparenté à` est interdit entre frères. |
| 17 | Paradoxe du menteur (2.1.2.1.2.3) | `Leverages` | Contradiction interne (4.3.2.2) | **retirer** | « une proposition qui ne peut être ni tout à fait vraie ni tout à fait fausse » est une auto-référence ; la cible dit « Votre argumentation comporte des éléments qui se contredisent entre eux » : deux formes distinctes. |
| 18 | Parodie (2.1.2.2.2.2) | `Leverages` | Caricature (2.1.2.2.2.1) | **retirer** | frères ; « imitez de façon satirique un discours ou une idée sérieuse pour la tourner en dérision » et « amplifiez ou tordiez certaines caractéristiques pour moquer » : deux moyens distincts de la dérision, aucun n'est le levier de l'autre ; `est apparenté à` est interdit entre frères. Lecture fragile : même geste, deux moyens. Rencontre 3 (§4). |
| 19 | Sarcasme (2.1.2.2.3.2.1) | `Leverages` | Second degré (2.1.2.2.3.2.3) | **garder** | « pour ridiculiser ou critiquer » : la source se sert de « Second degré » pour ridiculiser ou critiquer — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 20 | Pince-sans-rire (2.1.2.2.3.2.2) | `Leverages` | Second degré (2.1.2.2.3.2.3) | **garder** | « pour critiquer ou amuser » : la source se sert de « Second degré » pour critiquer ou amuser — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 21 | Cacophonie (2.1.3.1.3) | `Leverages` | Allitération (2.1.3.1.1) | **retirer** | frères ; « une dissonance volontaire par des sons répétitifs pour susciter l'intérêt ou le rire » et « répétez un même groupe de consonnes dans des mots qui se suivent afin de rendre votre argumentation plus séduisante » partagent le moyen sonore, pas l'effet ; les verbes de ressemblance sont interdits entre frères. Lecture fragile. |
| 22 | Énumération (2.1.3.2.1.1) | `PredatesOn` | Conglobation (2.1.3.2.1.2) | **retirer** | `précède` : aucune date ni attribution n'établit l'ordre entre l'énumération et la conglobation. Les deux nœuds sont frères ; la source dit « afin de marquer les esprits », la cible « afin de convaincre votre auditoire ». Rencontre 1 (§4). |
| 23 | Conglobation (2.1.3.2.1.2) | `Leverages` | Énumération (2.1.3.2.1.1) | **garder** | « Afin de convaincre votre auditoire » : la source se sert de « Énumération » pour convaincre votre auditoire — moyen et fin distincts ; la fin est autre — « Afin de marquer les esprits », celle de la cible —, la cible se décrit sans la source et existe sans elle (§4, rencontre 1). |
| 24 | Oxymore (2.1.3.3.3) | `Inverts` | Tautologie (2.1.3.3.4) | **retirer** | l'axe lu (le rapport des termes : opposés, « des mots opposés pour créer un effet de contraste ou de surprise », / identique, « vous répétez la même idée en utilisant différents mots ») ne tient pas : associer des mots opposés et répéter une idée sous d'autres mots sont deux figures distinctes, que rien n'établit comme les deux pôles d'un même axe ; la contre-lecture du 29/12 a dit l'avis contraire que ce dossier attendait, et aucun verbe de ressemblance n'est permis entre frères. Rencontre 2 (§4) ; rétablissable par arbitrage. |
| 25 | Tautologie (2.1.3.3.4) | `IsRelatedTo` | Argument vide (1.1.1) | **garder** | la tautologie est un cas du générique que dit la cible — « des affirmations qui n'apportent rien à la construction d'un argument convaincant » ; le particulier n'est pas substituable au générique : `reflète` échoue, `est apparenté à` est le résidu exact. |
| 26 | Ellipse (2.1.3.4) | `Opposes` | Adjonction (2.1.3.3) | **garder** | l'axe est l'opération sur les mots : suppression (ellipse : « vous supprimez des mots clés produisant ainsi un effet de raccourci ») / addition (adjonction : « vous ajoutez et reliez plusieurs mots ou idées pour créer un effet de style ») ; les deux pôles. |
| 27 | Euphémisme (2.1.3.4.3) | `Leverages` | Mots fourbes (5.1.2.3.1) | **retirer** | « vous adoucissez le langage pour éviter d'offenser ou de choquer » n'est pas « des termes sous-entendus pour donner l'illusion d'une affirmation précise » : adoucir et simuler la précision sont distincts. |
| 28 | Prétérition (2.1.3.4.4) | `Leverages` | Allusion (2.1.3.4.7) | **garder** | « attirant ainsi l’attention sur lui » : la source se sert de « Allusion » pour attirer l'attention sur le sujet mentionné — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 29 | Antilogie (2.1.3.4.8) | `Leverages` | Contradiction interne (4.3.2.2) | **garder** | « pour créer un effet rhétorique » : la source se sert de « Contradiction interne » pour créer un effet rhétorique — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 30 | Antiparastase (2.1.3.5.2) | `Leverages` | Conjugaison émotive (5.1.2.2.2.2) | **retirer** | « vous transformez un défaut que l'on vous reproche en mérite » n'est pas « des verbes différents pour décrire le même comportement selon que vous approuvez ou non » : retourner un reproche et charger ses verbes sont deux gestes distincts. |
| 31 | Circonlocution (2.1.3.5.6.1) | `Leverages` | Défaut d’élucidation (5.1.1.1) | **retirer** | même raison que les n° 06 et 10 : « vous remplacez un mot simple par une longue tournure » ne dit pas des « définitions trop complexes qui obscurcissent plutôt qu'elles n'éclairent vos propos » ; la cible est la copie de `Défaut de clarification` (7.1.3.1) (§6.4 B). Lecture fragile. |
| 32 | Allégorie (2.1.3.6.3) | `Leverages` | Métaphore (2.1.3.6.1) | **retirer** | « pour évoquer une idée abstraite » et « pour exprimer une idée de manière plus imagée » disent le même geste et la même fin : la source est une façon de faire la cible ; `est apparenté à` est interdit entre frères (§3, règle #1247), aucun autre verbe ne s’énonce avec sa raison. |
| 33 | Métonymie (2.1.3.6.5) | `Denounces` | Métonymie (5.3.2.3.1) | **retirer** | même titre et définition identique mot pour mot — « Vous remplacez une idée par une autre qui lui est conceptuellement liée, sans que cela soit clairement justifié » ; le lien `dénonce` sa propre copie. Grain nommé : confluence (§6.4 A). |
| 34 | Synecdoque (2.1.3.6.5.1) | `Leverages` | Métonymie (5.3.2.3.1) | **garder** | « afin de déformer ou mettre l'accent sur un aspect de votre discours » : la source se sert de « Métonymie » pour déformer ou mettre l'accent sur un aspect de votre discours — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. Même structure que le n° 23 : l’espèce se sert du genre, pour une fin qui lui est propre. |
| 35 | Digression (2.1.3.6.7) | `IsRelatedTo` | Digression (7.2.1.1.1.1) | **retirer** | même titre et définition identique à l'ordre des mots près — « Vous déviez du sujet principal pour introduire un thème secondaire » ; le lien rapproche deux positions d'une même digression. Grain nommé : confluence (§6.4 A). |
| 36 | Parembole (2.1.3.6.7.1) | `IsRelatedTo` | Digression (7.2.1.1.1.1) | **garder** | « vous insérez un commentaire personnel qui détourne le discours de son objet principal » : c'est le geste de la cible — « déviez du sujet principal pour introduire un thème secondaire » ; la digression est le levier de la parembole et existe sans elle. |
| 37 | Appel à la conviction (2.2.1.1) | `IsRelatedTo` | Certitude supposée (1.1.2.2.1) | **retirer** | « vous présentez une affirmation comme vraie simplement parce qu'une personne y croit avec assurance » n'est pas « vous présupposez que tout le monde adhère à vos croyances » : la conviction d'un seul et l'adhésion présumée de tous sont deux défauts distincts. |
| 38 | Effet de halo (2.2.1.1.1) | `PredatesOn` | Effet de halo (6.3.2.3.1.4) | **retirer** | même titre (`Effet de halo`), deux formulations du même effet — « étendez sans fondement une première bonne impression » / « laissez une qualité positive d'une personne influencer votre jugement global sur elle » ; `précède` n'établit aucun ordre. Grain nommé : confluence (§6.4 A). |
| 39 | Appel à la pseudo-profondeur (2.2.1.2.2.2) | `Leverages` | Sophisme philosophique (5.1.3.3) | **retirer** | « des affirmations vagues qui paraissent profondes pour impressionner, sans véritable fondement » ne repose pas sur « une manière qui soulève des problèmes quant à l'application de la logique à la connaissance » : ni levier, ni schéma commun. |
| 40 | Appel au pain et aux jeux (2.2.1.2.3.2) | `Allows` | Fausse piste (7.2.1.1) | **garder** | `permet` : « vous détournez l'attention des problèmes réels en proposant des distractions et des plaisirs simples » ouvre la possibilité de la fausse piste — « détournez le débat de son sujet initial afin d'échapper aux arguments » ; la réciproque est fausse (détourner le débat n'impose pas la distraction). |
| 41 | Fast-food théologique (2.2.1.2.3.3) | `Leverages` | Appel au pain et aux jeux (2.2.1.2.3.2) | **retirer** | frères ; « vous simplifiez des concepts religieux complexes pour les rendre faciles à consommer » ne repose pas sur « des distractions et des plaisirs simples » ; les verbes de ressemblance sont interdits entre frères. |
| 42 | Discours démagogique (2.2.1.2.4) | `Leverages` | Appel aux généralités flatteuses (2.2.1.2.2) | **garder** | « obtenir son approbation » : la source se sert de « Appel aux généralités flatteuses » pour obtenir son approbation — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 43 | Discours démagogique (2.2.1.2.4) | `Leverages` | Piège émotionnel (2.2.1.2.3) | **retirer** | frères ; le discours démagogique obtient l'approbation en disant « ce qu'il veut entendre », la cible par « un élément qui suscite une forte émotion » : l'émotion n'est pas nommée par la source ; verbes de ressemblance interdits entre frères. |
| 44 | Preuve par le courroux (2.2.2.2) | `Inverts` | Fâcher l’adversaire (2.2.2.3) | **garder** | l'axe est le rôle de la colère : preuve de la validité de l'argument (source, « sous le coup de la colère en prouve la validité ») / tactique contre l'adversaire (cible, « vous énervez exprès votre adversaire ») ; chaque terme occupe un pôle. |
| 45 | Fâcher l’adversaire (2.2.2.3) | `Allows` | Appel à la colère (1.3.2.3.3.1) | **garder** | `permet` : énerver exprès l'adversaire ouvre la possibilité de l'écarter — « vous ignorez le fond d'une proposition en suggérant que la colère aveugle son auteur » ; la réciproque est fausse (invoquer la colère n'énerve pas l'adversaire). |
| 46 | Appel à l’exaspération (2.2.2.3.2) | `Leverages` | Appuyer là où ça fait mal (2.2.2.3.1) | **garder** | « afin de lui faire perdre ses moyens » : la source se sert de « Appuyer là où ça fait mal » pour lui faire perdre ses moyens — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. Lecture fragile : la source nomme l’énervement, pas la pression sur la faiblesse. |
| 47 | Argument contrariant (2.2.2.3.3) | `Leverages` | Appel à l’exaspération (2.2.2.3.2) | **retirer** | frères ; « vous contestez systématiquement les idées établies pour déstabiliser votre audience » n'est pas taquiner l'adversaire « jusqu'à l'énerver afin de lui faire perdre ses moyens » : l'auditoire n'est pas l'adversaire ; verbes de ressemblance interdits entre frères. |
| 48 | Appel à la force (2.2.3.1) | `Inverts` | Appel à l’intérêt personnel (2.2.3.3) | **garder** | l'axe est le mobile proposé à l'adversaire : la sanction (« la menace de représailles ») / l'avantage (« il pourra en tirer un avantage personnel ») ; les deux pôles. |
| 49 | Appel à la véhémence (2.2.3.1.1) | `Leverages` | Argument du bâton (2.2.3.1.2) | **retirer** | « gagner un débat » et « pour remporter un débat au lieu de défendre votre position par la raison » disent le même geste et la même fin : la source est une façon de faire la cible ; `est apparenté à` est interdit entre frères (§3, règle #1247), aucun autre verbe ne s’énonce avec sa raison. |
| 50 | Capacitisme (2.2.3.1.3) | `Leverages` | Capacitisme (1.2.3.7) | **retirer** | même titre et même défaut — « Vous discriminez ou marginalisez sur la base du handicap » / « Vous utilisez le handicap pour discriminer ou marginaliser » ; le lien unit deux positions d'un même sophisme. Grain nommé : confluence (§6.4 A). |
| 51 | Appel au ton (2.2.3.2) | `Leverages` | Évasion (7.2.1) | **changer → est apparenté à** | « plutôt que d'en examiner le fond » : la fin de la source est celle de la cible — « qui vous permet d'éviter de répondre sur le fond » ; aucun verbe ne s’énonce avec sa raison, et les deux nœuds ne sont pas frères : `est apparenté à`. |
| 52 | Appel à l’intérêt personnel (2.2.3.3) | `Inverts` | Appel à la force (2.2.3.1) | **garder** | réciproque du n° 48 : même axe (sanction / avantage), même verdict. |
| 53 | Appel à l’ignorance assumée (2.2.3.4) | `PredatesOn` | Ignorance délibérée (1.1.1.1.1) | **changer → est apparenté à** | `précède` échoue : aucune date n'établit l'ordre. La source reprend le geste de la cible — « rejetez volontairement toute information qui pourrait contredire votre position » — en y ajoutant l'incitation et « préserver le statu quo » ; la source est une variante de la cible, `reflète` échoue (aucune substitution), `est apparenté à` est le résidu. |
| 54 | Cadrage (2.3.1.1) | `PredatesOn` | Effet de cadrage (6.3.1.1.1.2.1) | **changer → exploite** | `précède` échoue : le cadrage n'est pas antérieur à l'effet. « Votre formulation impose un contexte qui oriente les conclusions » n'agit que par la cible — « réagissez différemment selon la manière dont une information ou une situation est présentée » —, qui existe sans le procédé. La phrase du 27/12 : la source se sert de « Effet de cadrage » pour imposer un contexte qui oriente les conclusions — moyen et fin distincts (§4, rencontre 4). |
| 55 | Équivoque antithétique (2.3.1.1.1.1) | `Leverages` | Distanciation (2.3.1.1.1.6) | **retirer** | frères ; « En alternant habilement le pour et le contre, vous embrouillez votre auditoire » et « présentez vos idées de façon évasive afin d'éviter de vous y engager pleinement » : l'alternance produit l'évasion, elle n'en est pas le levier ; `est apparenté à` est interdit entre frères. Lecture fragile : `garder` si l'on tient l'alternance pour le levier même de la distanciation. Rencontre 3 (§4). |
| 56 | Compliment empoisonné (2.3.1.1.1.3) | `Denounces` | Compliment empoisonné (5.3.3.1.1.1) | **retirer** | même titre, définition à une tournure près (« en réalité, insinue le contraire de ce qu'il semble exprimer ») ; le lien `dénonce` sa propre copie. Grain nommé : confluence (§6.4 A). |
| 57 | Compliment empoisonné (2.3.1.1.1.3) | `Leverages` | Distanciation (2.3.1.1.1.6) | **retirer** | « discréditez quelqu'un par un compliment qui insinue en réalité le contraire de ce qu'il semble affirmer » n'est pas « présentez vos idées de façon évasive afin d'éviter de vous y engager pleinement » : attaquer autrui n'est pas se dérober. |
| 58 | Sophisme de la motte castrale (2.3.1.1.1.4) | `Denounces` | Sophisme de la motte castrale (5.3.2.3.2.4) | **retirer** | même titre, mêmes deux positions — « vous vous appuyez sur une position modeste et consensuelle pour faire accepter une position plus ambitieuse » ; le lien `dénonce` sa copie. Grain nommé : confluence (§6.4 A). |
| 59 | Sophisme de la motte castrale (2.3.1.1.1.4) | `Leverages` | Appât et substitution (2.3.1.1.1.2) | **retirer** | « pour faire accepter une position plus ambitieuse et controversée » et « puis vous glissez subtilement vers vos idées contestables » disent le même geste et la même fin : la source est une façon de faire la cible ; `est apparenté à` est interdit entre frères (§3, règle #1247), aucun autre verbe ne s’énonce avec sa raison. |
| 60 | Questions en désordre (2.3.1.1.1.5) | `Allows` | Débit trop rapide (7.1.3.2) | **retirer** | `permet` : « vous présentez vos arguments dans un ordre confus » n'ouvre pas la possibilité de « parlez si vite que vos interlocuteurs n'ont pas le temps de comprendre » — l'ordre et la vitesse sont deux moyens distincts ; la réciproque n'est pas fausse davantage. L'effet commun (l'interlocuteur ne comprend pas) est celui de la cible. Lecture fragile. |
| 61 | Distanciation (2.3.1.1.1.6) | `Leverages` | Expression vague (5.3.2.1) | **garder** | « éviter de vous y engager pleinement » : la source se sert de « Expression vague » pour éviter de vous y engager pleinement — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 62 | Effet de vérité illusoire (2.3.1.1.1.8) | `PredatesOn` | Effet de vérité illusoire (6.3.1.1.2.1.1) | **retirer** | même titre (`Effet de vérité illusoire`), deux formulations — « Vous subissez ou vous appuyez sur le fait qu'une information fausse suffisament répétée a plus de chance d'être acceptée » / « Vous subissez ou exploitez le fait qu'une information fausse, suffisamment répétée, finit par être acceptée » ; `précède` n'établit aucun ordre entre deux positions d'un même effet. Grain nommé : confluence (§6.4 A). |
| 63 | Appel à la validation subjective (2.3.1.1.2) | `PredatesOn` | Validation subjective (6.3.1.2.3.1.3.3) | **changer → exploite** | `précède` échoue : « vous faites en sorte qu'elle prenne un sens particulier aux yeux de votre interlocuteur » n'agit que par la cible — « vous croyez qu'une information est vraie parce qu'elle a un sens personnel pour vous » —, qui existe sans le procédé (la validation subjective peut être spontanée). La phrase du 27/12 : la source se sert de « Validation subjective » pour faire accepter une proposition — moyen et fin distincts (§4, rencontre 4). |
| 64 | Lecture à chaud (2.3.1.1.2.1.1) | `Leverages` | Fausse précision (5.3.2.1.1) | **retirer** | « des observations psychologiques assez vagues pour s'appliquer à n'importe qui, tout en paraissant personnelles » n'est pas « des données numériques qui semblent précises mais dont la précision n'est pas justifiée » : l'apparence du personnel et l'apparence du chiffre sont distinctes. |
| 65 | Ruse de l’arc-en-ciel (2.3.1.1.2.2.1) | `Leverages` | Expression vague (5.3.2.1) | **retirer** | « vous affirmez paradoxalement que votre interlocuteur possède à la fois une qualité et son contraire » n'est pas « des termes si vagues qu'ils ne permettent pas de comprendre clairement » : l'antithèse n'est pas le vague. |
| 66 | Ancrage (2.3.1.1.4.1) | `PredatesOn` | Effet d’ancrage (6.3.1.1.1.2.1.3) | **retirer** | `précède` échoue (aucune date) ; `exploite` échoue aussi : l'ancrage — « vous créez un lien entre un signal et une réaction pour provoquer cette réaction » — ne se sert pas de l'effet d'ancrage — « vous vous fiez trop fortement à la première information reçue » ; retirer le poids de la première information, l'association signal-réaction garde son mécanisme. Même radical, autre notion : aucun verbe ne s'énonce avec sa raison. Rencontre 4 (§4) ; verdict retourné par la contre-lecture du 29/12. |
| 67 | Appel à la dissociation (2.3.1.1.4.4) | `Leverages` | Recadrage (2.3.1.1.4.3) | **retirer** | « pour envisager différemment ses propres idées » et « en la présentant sous un jour différent » disent le même geste et la même fin : la source est une façon de faire la cible ; `est apparenté à` est interdit entre frères (§3, règle #1247), aucun autre verbe ne s’énonce avec sa raison. |
| 68 | Effet swish (2.3.1.1.4.6) | `Leverages` | Ancrage (2.3.1.1.4.1) | **retirer** | « vous cherchez à modifier le comportement de votre interlocuteur en perturbant ses habitudes de pensée » ne repose pas sur « un lien entre un signal et une réaction » : le swish ne dit pas le signal, l'ancrage ne dit pas la perturbation. |
| 69 | Exploiter le biais de négativité (2.3.1.1.5) | `PredatesOn` | Biais de négativité (6.3.1.2.1.1) | **changer → exploite** | `précède` échoue : la source le dit elle-même — son titre est `Exploiter le biais de négativité` —, le biais (« vous vous concentrez sur les éléments défavorables et pessimistes ») est l'instrument, pas une antériorité. La phrase du 27/12 : la source se sert de « Biais de négativité » pour axer votre discours sur des considérations défavorables et pessimistes — moyen et fin distincts (§4, rencontre 4). |
| 70 | Jeu de contraste (2.3.1.2.3.1) | `PredatesOn` | Effet de contraste (6.3.1.1.1.2.1.1) | **changer → exploite** | `précède` échoue : « vous poussez votre adversaire vers une position en la faisant contraster avec la position inverse » n'agit que par la cible — « votre jugement est influencé par la comparaison d'alternatives contrastées » —, qui existe sans le jeu. La phrase du 27/12 : la source se sert de « Effet de contraste » pour pousser votre adversaire vers une position — moyen et fin distincts (§4, rencontre 4). |
| 71 | Appel à la méthode Coué (2.3.1.3.1.1) | `Opposes` | Névrose d’échec (2.3.1.3.1.2) | **garder** | l'axe est l'attitude devant l'échec : la confiance organisée (« l'autosuggestion positive, comme la méthode Coué, pour renforcer la confiance en soi ») / l'organisation à l'échec (« vous vous organisez inconsciemment de manière à échouer ») ; les deux pôles. |
| 72 | Appel à la méthode Coué (2.3.1.3.1.1) | `Opposes` | Peur de l’échec (2.3.1.3.1.3) | **garder** | l'axe est l'attitude devant l'échec : la confiance (Coué) / « une peur intense et irrationnelle de l'échec, qui vous pousse à éviter les situations comportant un risque » ; les deux pôles. |
| 73 | Appel à la méthode Coué (2.3.1.3.1.1) | `Inverts` | Prophétie auto-destructrice (2.3.1.3.1.4) | **garder** | l'axe est le signe de la prophétie : favorable (l'autosuggestion positive de Coué) / défavorable (« vous faites une prédiction qui empêche ce qu'elle prédit de se réaliser ») ; les deux pôles. |
| 74 | Névrose d’échec (2.3.1.3.1.2) | `Leverages` | Peur de l’échec (2.3.1.3.1.3) | **retirer** | « de manière à échouer » : la source conduit à l’échec, et la cible fait le contraire — « qui vous pousse à éviter les situations comportant un risque d’échouer » ; le levier que la source nomme est ailleurs — « en surestimant les risques ou en vous imposant des conditions supplémentaires inutiles ». La phrase du 27/12 ne se lit pas : *la source se sert de « Peur de l’échec » pour échouer* — personne ne se sert d’une peur. `est apparenté à` est interdit entre frères ; aucun autre verbe ne s’énonce avec sa raison. |
| 75 | Névrose d’échec (2.3.1.3.1.2) | `Opposes` | Appel à la méthode Coué (2.3.1.3.1.1) | **garder** | réciproque du n° 71 : même axe, même verdict. |
| 76 | Peur de l’échec (2.3.1.3.1.3) | `Opposes` | Appel à la méthode Coué (2.3.1.3.1.1) | **garder** | réciproque du n° 72 : même axe, même verdict. |
| 77 | Appel à l’effet Pygmalion (2.3.1.3.2.1) | `Inverts` | Appel à l’effet Golem (2.3.1.3.2.2) | **garder** | l'axe est le signe de l'influence sur la réussite : positive (« l'assurant qu'il réussira ») / négative (« lui faisant comprendre que vous ne croyez pas en son succès ») ; les deux pôles. |
| 78 | Appel à l’effet Golem (2.3.1.3.2.2) | `Inverts` | Appel à l’effet Pygmalion (2.3.1.3.2.1) | **garder** | réciproque du n° 77 : même axe, même verdict. |
| 79 | Appel à l’effet Matthieu (2.3.1.3.2.3) | `Opposes` | Appel à l’effet Golem (2.3.1.3.2.2) | **garder** | l'axe est l'attente portée sur la réussite de l'autre : favorable (« ceux qui ont déjà des avantages sont plus susceptibles de réussir ») / défavorable (Golem, « vous ne croyez pas en son succès ») ; les deux pôles. |
| 80 | Appel à l’effet placebo (2.3.1.3.2.4) | `Inverts` | Appel à l’effet nocebo (2.3.1.3.2.5) | **garder** | l'axe est le sens de l'effet suggéré : amélioration (« un faux remède peut être efficace, en jouant sur la croyance de votre auditoire pour améliorer une situation ») / dégradation (« la situation se dégradera avec une certaine solution ») ; les deux pôles. |
| 81 | Appel à l’effet nocebo (2.3.1.3.2.5) | `Inverts` | Appel à l’effet placebo (2.3.1.3.2.4) | **garder** | réciproque du n° 80 : même axe, même verdict. |
| 82 | Appel à l’illusion perceptive (2.3.1.4) | `Leverages` | Influence subconsciente (2.3.1.5) | **retirer** | « à l’aide de trucages ou d’artifices afin de tromper les sens de quelqu’un » : le levier que la source nomme est le trucage, qu’elle cite ; elle agit « sciemment », et sa définition ne dit pas qu’elle passe par une influence subconsciente — « vous exercez une influence subtile sur quelqu’un, sans que cette personne en prenne conscience ». La phrase du 27/12 ne se lit pas : *la source se sert de « Influence subconsciente » pour tromper les sens de quelqu’un*. `est apparenté à` est interdit entre frères ; aucun autre verbe ne s’énonce avec sa raison. |
| 83 | Effet de l’expérimentateur (2.3.1.5.3) | `PredatesOn` | Effet de l’expérimentateur (6.3.1.1.1.2.2.6) | **retirer** | même titre (`Effet de l'expérimentateur`) : « votre argumentation est influencée inconsciemment par vos propres attentes » / « vos attentes influencent inconsciemment le comportement des autres » — deux formulations du même effet ; `précède` n'établit aucun ordre. Grain nommé : confluence (§6.4 A). |
| 84 | Appel à l’effet Linda (2.3.1.5.5) | `Inverts` | Effet Hans le malin (2.3.1.5.4) | **retirer** | l'axe lu (l'indice : celui que l'observateur prétend percevoir, « vous prétendez percevoir des signaux ou des informations cachés que les autres ne détectent pas », / celui qu'il laisse échapper, « vous transmettez des indices qui modifient le comportement ») ne tient pas : prétendre percevoir un indice et en émettre un sans le vouloir sont deux rôles distincts, que rien n'établit comme les deux pôles d'un même axe ; la contre-lecture du 29/12 a dit l'avis contraire que ce dossier attendait, et aucun verbe de ressemblance n'est permis entre frères. Rencontre 2 (§4) ; rétablissable par arbitrage. |
| 85 | Ingénierie sociale (politique) (2.3.1.6) | `Leverages` | Cadrage (2.3.1.1) | **retirer** | frères ; « au moyen de stratégies et de techniques diverses » : le cadrage (« impose un contexte qui oriente les conclusions ») est l'une de ces techniques, pas ce sur quoi la source repose — retirer le cadrage et l'ingénierie sociale garde ses autres moyens ; `est apparenté à` est interdit entre frères. Rencontre 3 (§4). |
| 86 | Ingénierie sociale (politique) (2.3.1.6) | `Leverages` | Influence subconsciente (2.3.1.5) | **retirer** | « influencez subtilement les comportements et les décisions sociales » et « influence subtile » : le geste est celui de la cible et la source n’a pas de fin qui lui soit propre ; la source est une façon de faire la cible ; entre frères, `est apparenté à` est interdit → retiré. |
| 87 | Incitation douce (2.3.1.6.1) | `Opposes` | Interface truquée (2.3.1.6.2) | **garder** | l'axe est l'intérêt servi par la conception : l'intérêt de l'utilisateur (« promouvoir des comportements bénéfiques ») / son contraire (« amener les utilisateurs à agir contre leur propre intérêt ») ; les deux pôles. |
| 88 | Interface truquée (2.3.1.6.2) | `Inverts` | Incitation douce (2.3.1.6.1) | **garder** | réciproque du n° 87 : même axe, même verdict. |
| 89 | Piège à clics (2.3.1.6.2.1) | `Leverages` | Mots fourbes (5.1.2.3.1) | **retirer** | « des titres accrocheurs ou trompeurs pour inciter les gens à cliquer » n'est pas « des termes sous-entendus pour donner l'illusion d'une affirmation précise » : le piège à clics attire, les mots fourbes simulent la précision. |
| 90 | Recherche d’attention (2.3.2.1.1.4) | `Leverages` | Vantardise (2.3.2.1.1.1) | **retirer** | frères ; « vous cherchez constamment à être le centre d'intérêt, en adoptant des comportements ou en racontant des histoires » ne repose pas sur « mettez en avant vos propres réalisations ou qualités » : la source peut se passer de la vantardise ; les verbes de ressemblance sont interdits entre frères. |
| 91 | Charme superficiel (2.3.2.1.3) | `Leverages` | Ingratiation (2.3.2.1.1) | **retirer** | frères ; « une séduction apparente et un charisme de surface » n'est pas « flattant ou en louant votre interlocuteur de manière excessive ou peu sincère » : séduire et flatter sont deux gestes distincts ; ni levier de l'un sur l'autre, et les verbes de ressemblance sont interdits entre frères. Rencontre 3 (§4). |
| 92 | Charme superficiel (2.3.2.1.3) | `Leverages` | Flirt (2.3.2.1.2) | **retirer** | « pour persuader ou manipuler les autres » et « pour gagner le soutien de votre interlocuteur, en détournant son jugement » disent le même geste et la même fin : la source est une façon de faire la cible ; `est apparenté à` est interdit entre frères (§3, règle #1247), aucun autre verbe ne s’énonce avec sa raison. |
| 93 | Prise de contrôle (2.3.2.2) | `Leverages` | Conditionnement social (2.3.2.4) | **retirer** | frères ; « soumettre votre auditoire à vos avis sans faire appel à sa raison » et « influencez un groupe en vous appuyant sur ses normes, ses rôles ou ses attentes sociales plutôt que sur des raisons » : même geste — influencer sans raison —, deux surfaces ; la source ne repose pas sur la cible, et `est apparenté à` est interdit entre frères. Rencontre 3 (§4). |
| 94 | Tactique du salami (2.3.2.2.1.1.1.3) | `Leverages` | Pied-dans-la-porte implicite (2.3.2.2.1.1.1.1) | **retirer** | « en faisant accepter progressivement des points mineurs qui, cumulés, mènent à votre objectif principal » et « pour ensuite faire accepter des requêtes plus importantes » disent le même geste et la même fin : la source est une façon de faire la cible ; `est apparenté à` est interdit entre frères (§3, règle #1247), aucun autre verbe ne s’énonce avec sa raison. |
| 95 | Leurre (2.3.2.2.1.1.4) | `PredatesOn` | Effet de leurre (6.3.1.1.1.2.1.4) | **retirer** | `précède` échoue (aucune date) ; `exploite` échoue aussi : le leurre — « vous séduisez votre auditoire avec une offre prometteuse, puis la changez » — ne se sert pas de l'effet de leurre — « vous êtes influencé par une option supplémentaire qui rend une des options existantes plus attrayante » ; retirer l'option supplémentaire, la manœuvre garde son mécanisme. Même radical, autre notion : aucun verbe ne s'énonce avec sa raison. Rencontre 4 (§4) ; verdict retourné par la contre-lecture du 29/12. |
| 96 | Leurre (2.3.2.2.1.1.4) | `Inverts` | Ce-n’est-pas-tout (2.3.2.2.1.1.3) | **garder** | l'axe est le sens de l'évolution de l'offre : elle se dégrade (leurre : « une offre prometteuse, puis la changez ») / elle s'améliore (« vous présentez d'abord une offre peu attrayante, puis vous l'améliorez ») ; les deux pôles. |
| 97 | Sophisme des coûts irrécupérables (2.3.2.2.1.1.4.1) | `PredatesOn` | Biais des coûts irrécupérables (6.3.1.2.3.1.1.3) | **changer → exploite** | `précède` échoue : « vous persuadez de la nécessité d'investir d'avantage pour ne pas perdre ce qui a déjà été investi » n'agit que par le biais — « vous continuez une action inutile car vous avez déjà investi » —, qui existe sans le sophisme. La phrase du 27/12 : la source se sert de « Biais des coûts irrécupérables » pour persuader de la nécessité d’investir davantage (la définition de la source écrit « d’avantage ») — moyen et fin distincts (§4, rencontre 4). |
| 98 | Piège de gratitude (2.3.2.2.1.2.7) | `PredatesOn` | Piège de gratitude (6.3.1.2.1.1.2.3) | **retirer** | même titre (`Piège de gratitude`) et définition identique — « vous vous sentez coupable ou frustré parce que vous pensez que vous devriez être plus reconnaissant » ; `précède` n'établit aucun ordre entre deux positions d'un même piège ; le corpus en porte une troisième (7.2.1.1.2.1.2). Grain nommé : confluence (§6.4 A). |
| 99 | Ingénierie sociale (sécurité) (2.3.2.2.5) | `Leverages` | Engagement (2.3.2.2.1) | **retirer** | frères ; « vous manipulez psychologiquement des personnes pour les amener à effectuer des actions ou à divulguer des informations confidentielles » est un genre de techniques — l'engagement (« assumer une responsabilité induite par votre proposition ») en est une, pas le levier du genre ; `est apparenté à` est interdit entre frères. Rencontre 3 (§4). |
| 100 | Ingénierie sociale (sécurité) (2.3.2.2.5) | `Leverages` | Perturbation-recadrage (2.3.2.2.2) | **retirer** | frères ; même raison que le n° 99 : la perturbation-recadrage (« déstabiliser votre interlocuteur avec un message déroutant, puis vous reformulez votre demande ») est une des techniques de la source, pas ce sur quoi elle repose. Rencontre 3 (§4). |
| 101 | Ingénierie sociale (sécurité) (2.3.2.2.5) | `Leverages` | Persistance (2.3.2.2.3) | **retirer** | frères ; même raison que le n° 99 : la persistance (« répétez le même message à plusieurs reprises afin d'obtenir l'adhésion ou l'obéissance ») est une des techniques de la source, pas ce sur quoi elle repose. Rencontre 3 (§4). |
| 102 | Appel à l’effet Stroop (2.3.2.3.1.1) | `Allows` | Fausse piste (7.2.1.1) | **garder** | `permet` : « vous perturbez l'attention de votre auditoire avec des informations non pertinentes » ouvre la possibilité de « détournez le débat de son sujet initial afin d'échapper aux arguments » ; la réciproque est fausse (détourner le débat n'impose pas le bruit). |
| 103 | Effet gaslighting (2.3.2.3.1.1.1) | `Leverages` | Mensonge (6.1.1) | **retirer** | « vous manipulez sciemment la réalité pour faire douter quelqu'un de ses propres souvenirs ou perceptions » ne dit pas « affirmez quelque chose que vous savez faux » : le gaslighting corrompt la perception de l'autre, le mensonge énonce un faux. Lecture fragile : la manipulation de la réalité peut passer par un mensonge. |
| 104 | Lance à incendie du mensonge (2.3.2.3.1.1.2) | `Leverages` | Déluge argumentatif (7.1.3.2.1) | **retirer** | « vous diffusez en masse des messages répétés sur de multiples canaux » n'est pas « parlez extrêmement vite pour présenter un maximum d'arguments » : moyens distincts (masse répétée / vitesse), effets distincts (adhésion / impossibilité de répondre à tous les points). |
| 105 | Lance à incendie du mensonge (2.3.2.3.1.1.2) | `Allows` | Effet gaslighting (2.3.2.3.1.1.1) | **retirer** | frères ; « diffusez en masse des messages répétés sur de multiples canaux (médias, réseaux sociaux), sans souci de vérité ni de cohérence » n'ouvre pas la manipulation « pour faire douter quelqu'un de ses propres souvenirs » ; `permet` échoue et les verbes de ressemblance sont interdits entre frères. |
| 106 | Chantage affectif (2.3.2.3.1.2.3) | `Leverages` | Voyage de culpabilité (2.3.2.3.1.2.2) | **retirer** | « en exploitant ses sentiments de peur, d'obligation ou de culpabilité » : la source n’a pas de fin qui lui soit propre, et la culpabilité n’est qu’un des trois sentiments qu’elle exploite — la peur et l’obligation suffisent ; le lien ne s’énonce avec aucun verbe ; entre frères, `est apparenté à` est interdit → retiré. |
| 107 | Humiliation (2.3.2.3.1.4.2) | `Leverages` | Abus verbal (2.3.2.3.1.4.3) | **retirer** | paire réciproque 107/108 sous un verbe dirigé : « vous utilisez la dégradation et l'humiliation pour manipuler autrui » et « vous recourez à des attaques verbales pour intimider ou dominer » — ni l'une ni l'autre définition ne dit qu'elle repose sur l'autre ; frères. Rencontre 1 (§4). |
| 108 | Abus verbal (2.3.2.3.1.4.3) | `Leverages` | Humiliation (2.3.2.3.1.4.2) | **retirer** | réciproque du n° 107 : même raison, même rencontre. |
| 109 | Jeu du chat et de la souris (2.3.2.3.2.1) | `IsRelatedTo` | Méthode hypercritique (7.2.2.1) | **garder** | « vous insistez sur chaque objection soulevée pour mieux asseoir votre point de vue » et « vous critiquez de manière disproportionnée pour embarrasser votre interlocuteur » pressent l'adversaire sur ses objections ; ni l'un ni l'autre n'est le cas particulier de l'autre, `reflète` échoue, `est apparenté à` est le résidu exact. |
| 110 | Gish gallop (2.3.2.3.2.2.1) | `Leverages` | Répandage (2.3.2.3.2.2.2) | **retirer** | « rendant difficile une réfutation complète et réfléchie » et « rendant difficile pour l'adversaire de répondre à tous les points » disent le même geste et la même fin : la source est une façon de faire la cible ; `est apparenté à` est interdit entre frères (§3, règle #1247), aucun autre verbe ne s’énonce avec sa raison. |
| 111 | Gish gallop (2.3.2.3.2.2.1) | `IsRelatedTo` | Gish gallop (7.2.1.2.3) | **retirer** | même titre (`Gish gallop`), définition à une tournure près — « submergez votre interlocuteur avec un flot rapide et continu d'arguments et de réclamations, rendant difficile une réfutation complète et réfléchie » ; paraphrase d'une même position. Grain nommé : confluence (§6.4 A). |
| 112 | Répandage (2.3.2.3.2.2.2) | `Leverages` | Gish gallop (7.2.1.2.3) | **changer → est apparenté à** | La raison du n° 110, en sens inverse : la cible est une façon de faire la source, elle ne s’en sert pas ; aucun verbe ne s’énonce avec sa raison, et les deux nœuds ne sont pas frères : `est apparenté à`. |
| 113 | Harcèlement (2.3.2.3.2.3) | `Leverages` | Pression répétée (2.3.2.3.2.2) | **garder** | « pour affaiblir psychologiquement l'autre » : la source se sert de « Pression répétée » pour affaiblir psychologiquement l'autre — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 114 | Comportement passif-agressif (2.3.2.3.3) | `Leverages` | Minimisation (2.3.2.3.6) | **retirer** | frères ; « vous exprimez votre opposition indirectement, par l'évitement, les sous-entendus » n'est pas « atténuez intentionnellement des éléments de vérité, l'importance des problèmes ou des sentiments d'autrui, pour minimiser leur impact ou pour détourner la responsabilité » : le moyen n'est pas nommé par la source ; les verbes de ressemblance sont interdits entre frères. |
| 115 | Bouderie (2.3.2.3.3.1.1) | `Leverages` | Refus du débat (7.1) | **garder** | « pour influencer l'autre personne » : la source se sert de « Refus du débat » pour influencer l'autre personne — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 116 | Conformité malveillante (2.3.2.3.3.2) | `Leverages` | Obstructionnisme (2.3.2.3.3.3) | **retirer** | frères ; « vous suivez les instructions à la lettre, mais de manière à provoquer un résultat indésirable » ne repose pas sur « refusez systématiquement de répondre ou de coopérer » : l'obéissance littérale et le refus sont deux gestes contraires. |
| 117 | Obstructionnisme (2.3.2.3.3.3) | `Leverages` | Mutisme actif (2.3.2.3.3.1) | **garder** | « pour éviter une confrontation ou comme stratégie pour gagner du temps » : la source se sert de « Mutisme actif » pour éviter une confrontation ou comme stratégie pour gagner du temps — moyen et fin distincts ; la cible se décrit sans la source et existe sans elle. |
| 118 | Triangulation (2.3.2.3.5) | `Leverages` | Tactiques de pression (2.3.2.3.2) | **retirer** | frères ; « faites intervenir un tiers pour influencer indirectement quelqu'un » n'est pas « une pression constante sur quelqu'un afin de le contraindre à se plier à vos attentes » : trianguler et presser sont deux tactiques distinctes ; ni levier, ni verbe de ressemblance permis entre frères. Rencontre 3 (§4). |
| 119 | Minimisation (2.3.2.3.6) | `Leverages` | Mots fourbes (5.1.2.3.1) | **retirer** | « atténuez intentionnellement des éléments de vérité, l'importance des problèmes ou des sentiments d'autrui, pour minimiser leur impact » n'est pas « des termes sous-entendus pour donner l'illusion d'une affirmation précise » : atténuer un fait et simuler la précision sont distincts. |
| 120 | Minimisation (2.3.2.3.6) | `Inverts` | Jouer la victime (2.3.2.3.4) | **garder** | l'axe est le sens de la responsabilité : on la détourne (minimisation, « pour détourner la responsabilité ») / on la revendique en victime (« vous vous présentez comme une victime, souvent de manière exagérée, pour gagner de la sympathie ou éviter d'assumer vos responsabilités ») ; les deux pôles. |
| 121 | Isolation pour faciliter l’abus (2.3.2.4.1.3) | `Allows` | Mise en place pour échouer (2.3.2.4.1.5) | **garder** | `permet` : « isolez un individu pour mieux contrôler et abuser de lui, souvent en le coupant de ses réseaux de soutien » crée les conditions de « une personne est presque certaine d'échouer » ; la réciproque est fausse (l'échec préparé n'impose pas l'isolement). |
| 122 | Narcissisme en milieu de travail (2.3.2.4.1.4) | `Leverages` | Bouc émissaire (2.3.2.4.1.2) | **retirer** | « tout en dénigrant ou exploitant vos collègues » : la source dénigre et exploite, c’est ce que dit sa définition ; elle ne dit pas qu’elle fait porter une faute — « cibler un individu ou un groupe pour le blâmer pour des problèmes dont il n’est pas responsable ». La phrase du 27/12 ne se lit pas : *la source se sert de « Bouc émissaire » pour chercher constamment admiration et attention*. `est apparenté à` est interdit entre frères ; aucun autre verbe ne s’énonce avec sa raison. |
| 123 | Mise en place pour échouer (2.3.2.4.1.5) | `Allows` | Bouc émissaire (2.3.2.4.1.2) | **garder** | `permet` : « créez des conditions dans lesquelles une personne est presque certaine d'échouer, souvent pour justifier des critiques ou des actions négatives ultérieures à son égard » ouvre la possibilité du bouc émissaire ; la réciproque est fausse. |
| 124 | Dynamiques de pouvoir intermédiaire (2.3.2.4.2) | `Leverages` | Abus de pouvoir (2.3.2.4.1) | **retirer** | « alternez entre flatterie envers vos supérieurs, compétition faussée avec vos pairs et autoritarisme envers vos subordonnés » : le geste de la source est celui de la cible — « pour manipuler ou contrôler les autres de manière abusive et dommageable » — et la source n’a pas de fin qui lui soit propre ; aucune phrase « la source se sert de [la cible] pour… » ne s’écrit ; entre frères, `est apparenté à` est interdit → retiré. |
| 125 | Paralangage (2.3.3.1) | `Leverages` | Chronémique (2.3.3.2) | **garder** | « Vous cherchez à influencer votre auditoire » : la source se sert de « Chronémique » pour influencer votre auditoire — moyen et fin distincts ; le levier qu’elle cite est « en modulant le ton, le volume ou le rythme de votre discours » ; la cible se décrit sans la source et existe sans elle. Lecture fragile : la chronémique est l’un des trois leviers que la source nomme (ton, volume, rythme). |
| 126 | Amical (2.3.3.4.2.1) | `Opposes` | Hostile (2.3.3.4.2.6) | **garder** | l'axe est le signe du geste : complicité (« un geste amical pour gagner leur sympathie ») / agression (« Votre geste agressif appuie vos paroles pour souligner votre résolution et intimider ») ; les deux pôles. |
| 127 | Click (2.3.3.4.2.1.1.2) | `IsRelatedTo` | Refus du débat (7.1) | **retirer** | « vous utilisez un claquement de langue pour indiquer discrètement votre accord ou complicité » n'est pas « esquivez le débat pour empêcher tout échange constructif » : aucun mécanisme commun. |
| 128 | Salut à trois doigts (2.3.3.4.2.4.4) | `Opposes` | Salut fasciste (2.3.3.4.2.4.5) | **garder** | l'axe est le sens politique du geste : résistance (« comme symbole de résistance ou de solidarité ») / fascisme (« associé historiquement au fascisme ») ; les deux pôles. |
| 129 | Salut fasciste (2.3.3.4.2.4.5) | `Opposes` | Poing levé (2.3.3.4.2.4.6) | **garder** | l'axe est le sens politique du geste : fascisme (salut) / solidarité et protestation (« un geste de solidarité, de résistance ou de protestation ») ; les deux pôles. |
| 130 | Applaudissement (2.3.3.4.2.5.1) | `PredatesOn` | Standing ovation (2.3.3.4.2.5.4) | **retirer** | frères ; `précède` échoue : aucune date n'établit que « frappez vos mains l'une contre l'autre » précède « vous vous levez et applaudissez » ; l'applaudissement n'a pas la standing ovation pour levier, et les verbes de ressemblance sont interdits entre frères. Rencontre 1 (§4) ; son retour (n° 131) est retiré depuis la contre-lecture du 29/12 : la paire 130 / 131 tombe entière. |
| 131 | Standing ovation (2.3.3.4.2.5.4) | `Leverages` | Applaudissement (2.3.3.4.2.5.1) | **retirer** | la standing ovation — « vous vous levez et applaudissez pour exprimer un respect ou une admiration exceptionnels » — a le moyen et la fin de l'applaudissement — « frappez vos mains l'une contre l'autre pour exprimer l'approbation ou l'appréciation » —, à un degré supérieur : elle est une façon de faire sa cible, non un procédé qui s'en sert pour une fin autre ; `exploite` échoue (décision du 27/12), et `est apparenté à` est interdit entre frères. Rencontre 1 (§4) ; la paire 130 / 131 tombe entière, verdict retourné après la contre-lecture du 29/12. |
| 132 | Hostile (2.3.3.4.2.6) | `Opposes` | Amical (2.3.3.4.2.1) | **garder** | réciproque du n° 126 : même axe, même verdict. |
| 133 | Bras croisés (2.3.3.4.4.2) | `Inverts` | Akimbo (2.3.3.4.4.1) | **garder** | l'axe est l'ouverture du corps : fermeture et défense (« les bras croisés envoient un signal de fermeture ou de défense ») / ouverture et affirmation (« En plaçant les mains sur les hanches et en écartant les coudes, vous exprimez une émotion, souvent l'autorité ou la détermination ») ; les deux pôles. |
| 134 | Habillement (2.3.3.5.2) | `Leverages` | Marqueur socioculturel (2.3.3.5.1) | **retirer** | frères ; « votre choix de vêtements est une stratégie pour affecter l'opinion de votre auditoire » et « adaptez votre apparence pour afficher des signes d'appartenance à un groupe et influencer votre auditoire » : même stratégie de l'apparence pour influencer, la source ne repose pas sur la cible ; `est apparenté à` est interdit entre frères. Rencontre 3 (§4). |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 47 | 35,1 % | 07, 09, 14, 19, 20, 23, 25, 26, 28, 29, 34, 36, 40, 42, 44, 45, 46, 48, 52, 61, 71, 72, 73, 75, 76, 77, 78, 79, 80, 81, 87, 88, 96, 102, 109, 113, 115, 117, 120, 121, 123, 125, 126, 128, 129, 132, 133 |
| retirer | 79 | 59,0 % | 01, 02, 03, 04, 05, 06, 08, 10, 11, 12, 13, 15, 16, 17, 18, 21, 22, 24, 27, 30, 31, 32, 33, 35, 37, 38, 39, 41, 43, 47, 49, 50, 55, 56, 57, 58, 59, 60, 62, 64, 65, 66, 67, 68, 74, 82, 83, 84, 85, 86, 89, 90, 91, 92, 93, 94, 95, 98, 99, 100, 101, 103, 104, 105, 106, 107, 108, 110, 111, 114, 116, 118, 119, 122, 124, 127, 130, 131, 134 |
| changer le verbe | 8 | 6,0 % | 51, 53, 54, 63, 69, 70, 97, 112 |
| **total** | **134** | **100 %** | les trois parts arrondies font 100,1 % — un dixième d’excès d’arrondi |

**Dérivé** de la table du §5, recalculé par instrument le 30/12. Par verbe d’origine : `PredatesOn` 14 (8 retirer, 6 changer) ; `Denounces` 5 (5 retirer) ; `Leverages` 73 (16 garder, 55 retirer, 2 changer) ; `Allows` 7 (5 garder, 2 retirer) ; `Opposes` 11 (11 garder) ; `Inverts` 14 (12 garder, 2 retirer) ; `IsRelatedTo` 10 (3 garder, 7 retirer). Par place : entre **frères**, 78 liens — 35 gardés, 43 retirés ; **hors hiérarchie**, 56 liens — 12 gardés, 36 retirés, 8 changés (5 vers `exploite`, 3 vers `est apparenté à`).

Trois écarts avec les cinq pilotes précédents. **`exploite` tient 16 liens sur 73** (21,9 %) : le plus grand **nombre** d’`exploite` tenus des six pilotes (le premier en tenait 14 sur 27, le second 4 sur 12, le troisième 3 sur 35, le quatrième 2 sur 26, le cinquième 4 sur 31) ; en **part**, c’est désormais la **troisième**, derrière le premier pilote (14 sur 27, soit 51,9 %) et le second (4 sur 12, soit 33,3 %). **Les deux verbes symétriques tiennent presque tous** : `s’oppose à` 11 sur 11, `inverse` 12 sur 14 (les deux retraits de la rencontre 2) ; `permet`, qui est un verbe dirigé, tient 5 sur 7. **`précède` ne tient aucune fois** : 0 sur 14 (6 changés, 8 retirés) ; `dénonce` 0 sur 5 ; `est apparenté à` 3 sur 10 — et en gagne 3 par changement, soit 6 liens après application.

| pilote | famille | liens | garder | retirer | changer | autre | part garder |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Abus de langage | 43 | 26 | 11 | 5 | 1 inversé | 60 % |
| 2 | Erreur de raisonnement | 29 | 11 | 13 | 3 | 2 descendus | 38 % |
| 3 | Obstruction | 46 | 6 | 36 | 4 | — | 13 % |
| 4 | Erreur mathématique | 55 | 20 | 27 | 7 | 1 descendu | 36 % |
| 5 | Insuffisance | 64 | 24 | 31 | 8 | 1 différé | 37,5 % |
| 6 | **Influence** | **134** | **47** | **79** | **8** | — | **35,1 %** |

**Dérivé** des tables des §6.1 des six pilotes, à leur base propre. La ligne 6 est recalculée par instrument sur la table du §5, mesurée le 30/12.

### 6.2 Les 79 retraits se répartissent en quatre causes

**Treize liens joignent deux positions d’un même sophisme** (03, 04, 15, 33, 35, 38, 50, 56, 58, 62, 83, 98, 111) : trois **copies** (définition identique mot pour mot, même titre : 15, 33, 98) et dix **homonymes** (même titre, définitions différentes : 03, 04, 35, 38, 50, 56, 58, 62, 83, 111). Quatre sont des `précède` (38, 62, 83, 98), cinq des `dénonce` (04, 15, 33, 56, 58), trois des `est apparenté à` (03, 35, 111) et un `exploite` (50) ; aucun n’a de date à invoquer, et le lien ne dit pas une relation entre deux sophismes : il relie deux positions d’un même sophisme. Retirer est juste dans les deux issues possibles — si l’owner fusionne les positions, le lien disparaît avec l’une d’elles ; s’il les garde comme deux positions assumées, aucune flèche n’a de sens entre deux nœuds qui disent la même chose. **Grain nommé : confluence** (§6.4 A et B).

**Trois liens tombent avec les paires réciproques sous un même verbe dirigé** (11, 107, 108) : 09 / 11 et 107 / 108 portent `exploite` dans les deux sens ; l’épreuve ne peut pas être vraie dans les deux sens (rencontre 1, §4). 107 et 108 tombent tous deux ; 09 tient, 11 tombe.

**Quarante liens entre frères ne passent pas l’épreuve de leur verbe** (01, 16, 18, 21, 22, 24, 32, 41, 43, 47, 49, 55, 57, 59, 67, 68, 74, 82, 84, 85, 86, 90, 91, 92, 93, 94, 99, 100, 101, 105, 106, 110, 114, 116, 118, 122, 124, 130, 131, 134) : dix de la rencontre 3 (18, 55, 85, 91, 93, 99, 100, 101, 118, 134) ; trois tombent avec les paires réciproques de la rencontre 1 (22 d’un côté, la paire 130 / 131 entière de l’autre) ; vingt-sept échouent à l’épreuve, vingt-quatre sous `exploite`, deux sous `inverse` (24, 84 — l’axe mince de la rencontre 2) et un sous `permet` (105). Ce n’est pas la règle #1247 qui les condamne — elle ne vise que les verbes de ressemblance — mais l’épreuve du verbe : la définition de la source ne dit pas qu’elle repose sur la cible, ou n’en ouvre pas la possibilité. Et le verbe de remplacement n’existe pas : `reflète` et `est apparenté à` sont interdits entre frères (§3).

**Vingt-trois liens hors hiérarchie ne laissent aucun verbe s’énoncer avec sa raison** (02, 05, 06, 08, 10, 12, 13, 17, 27, 30, 31, 37, 39, 60, 64, 65, 66, 89, 95, 103, 104, 119, 127) : seize sous `exploite`, quatre sous `est apparenté à` (05, 12, 37, 127), deux sous `précède` (66, 95 — même radical, autre notion : rencontre 4) et un sous `permet` (60) ; définition de la source et définition de la cible ne disent ni le même geste, ni le même défaut, ni un levier de l’un sur l’autre.

Les dix liens `exploite` relus le 29/12 (§4, point 5) **portent sur le troisième compte** : 32, 49, 59, 67, 86, 92, 94, 106, 110 et 124 s’ajoutent aux vingt-sept anciens liens entre frères et portent ce compte à 37. Aucun ne passe l’épreuve du 27/12 : la fin de la source est celle de la cible, ou la source n’a pas de fin qui lui soit propre ; les dix sont entre frères, donc `est apparenté à` est interdit et le verdict est `retirer`. Les trois que retire la contre-revue d’ai-01 du 30/12 (74, 82, 122 — §11) s’y ajoutent à leur tour et portent ce compte à 40 : entre frères aussi, pour la même raison de verbe.

### 6.3 La couche entière porte le même poids, mesuré hors pilote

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

**Mesuré** sur `master` `0a24a16b`, requête `C-HIE` de la commande du §2 (mêmes chiffres que le
§6.3 du troisième pilote : la couche est identique depuis `c3b5ab2a`). Par famille d’origine
(liens entre frères / liens sortants) : 1 : 28/64 ; 2 : 78/134 ; 3 : 29/55 ; 4 : 16/29 ;
5 : 17/30 ; 6 : 126/210 ; 7 : 20/46. **Symétriques** : 154 liens, dont 34 avec un retour stocké
au même verbe (`Inverts` 20, `Opposes` 12, `IsRelatedTo` 2) ; la grammaire (`S-R`) le voit :
20 + 12 + 20 + 2 = 54 liens réciproques au même verbe, dont 20 sous `exploite` (`S-R`).

Sur les 78 liens entre frères de la famille 2, **35 tiennent** et 43 ne passent pas l’épreuve de leur verbe (3 retraits de paires réciproques, 40 autres — dont les dix de la rencontre 3, les dix `exploite` relus le 29/12, §10, et les trois retirés le 30/12, §11). La
mesure de couche dit le **poids**, pas le verdict : les autres familles se liront lien par lien.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Même titre, deux positions — 27 groupes touchant la famille 2.** Le corpus porte 85 groupes
de même titre (`norm` : NFC, casse, espaces) sur 177 nœuds ; **27 groupes** contiennent au moins
un nœud de la famille 2, qui y compte **28 nœuds à titre partagé** (mesuré). Treize groupes sont
joints par un lien **sortant** de la famille — les treize retraits de confluence du §6.2 (03, 04,
15, 33, 35, 38, 50, 56, 58, 62, 83, 98, 111) —, quatre par un lien d’une **autre** famille
seulement (`Appel au doute et à la crainte` 2.2.2.4.1 / 6.1.1.2.2.2.1 ; `Appel à la panique
morale` 2.2.2.4.2 / 6.1.1.2.2.2.2 ; `Lavage de cerveau` 2.3.2.3.2.2.4 / 7.1.3.3.1 ; `Bouc
émissaire` 2.3.2.4.1.2 / 6.1.3.1.1.3.2), dix par **aucun** lien (`Appel à la minorité` 1.2.3.3.1.2
/ 2.2.1.3.2.1 ; `Question piège` 2.1.1.1.1 / 4.1.1.2 ; `Effet puits` 2.1.1.5.2.3 / 6.2.2.1.1.1 ;
`Exagération` 2.1.2.2.2 / 6.1.1.1.1.2 ; `Argument du bâton` 2.2.3.1.2 / 2.3.2.3.1.4.1.1 ;
`Équivoque antithétique` 2.3.1.1.1.1 / 6.2.2.2.3 ; `Culture de la peur` 2.3.1.6.3 / 6.1.1.2.2.2 ;
`Sophisme des coûts irrécupérables` 2.3.2.2.1.1.4.1 / 6.2.3.4 ; `Potin` 2.3.2.3.3.4 / 6.1.1.2.2.3 ;
`Minimisation` 2.3.2.3.6 / 6.1.1.1.1.1). Un groupe est **interne** à la famille 2 : `Argument du
bâton` (2.2.3.1.2, 2.3.2.3.1.4.1.1), sans lien entre ses deux positions. Quatre groupes comptent
trois nœuds : `Compliment empoisonné` (2.3.1.1.1.3, 5.3.3.1.1.1, 7.3.2.3.1), `Effet de
l’expérimentateur` (2.3.1.5.3, 6.1.3.2, 6.3.1.1.1.2.2.6), `Piège de gratitude` (2.3.2.2.1.2.7,
6.3.1.2.1.1.2.3, 7.2.1.1.2.1.2), `Gish gallop` (2.3.2.3.2.2.1, 4.3.1.4.1, 7.2.1.2.3). Ce qui touche
le pilote est dans les verdicts (les treize retraits) ; le reste — les dix groupes qu’aucun lien
ne joint, dont le groupe interne — est un constat pour l’owner, **non tranché** ici.

**B. Définition normalisée identique sous des titres différents.** Le corpus porte **39 groupes**
de définition normalisée identique (79 nœuds) ; **10 groupes** touchent la famille 2, qui y compte
**11 nœuds** (mesuré sur le même blob). Deux groupes unissent deux titres **différents** :
`Jargon scientifique` (2.1.1.5.1.2.4.1) et `Jargon juridique` (2.1.1.5.1.2.6) — **les deux dans la
famille 2, aucun lien entre eux** — ; `Lance à incendie du mensonge` (2.3.2.3.1.1.2) et `Lance à
incendie de mensonges` (6.1.1.2.1.6) — aucun lien entre eux, la source de la famille 2 porte vers
`Déluge argumentatif` (n° 104) et vers `Effet gaslighting` (n° 105). Les huit autres groupes sont
de même titre : `Appel à la minorité` (1.2.3.3.1.2 = 2.2.1.3.2.1, aucun lien) ; `Question piège`
(2.1.1.1.1 = 4.1.1.2, aucun lien) ; `Conjugaison émotive` (2.1.1.6.4 = 5.1.2.2.2.2, `dénonce` 15) ;
`Exagération` (2.1.2.2.2 = 6.1.1.1.1.2, aucun lien) ; `Métonymie` (2.1.3.6.5 = 5.3.2.3.1,
`dénonce` 33) ; `Appel au doute et à la crainte` (2.2.2.4.1 = 6.1.1.2.2.2.1, un lien entrant) ;
`Piège de gratitude` (2.3.2.2.1.2.7 = 6.3.1.2.1.1.2.3, `précède` 98 et un retour entrant) ;
`Potin` (2.3.2.3.3.4 = 6.1.1.2.2.3, aucun lien). **Quatorze liens sortants** touchent un nœud d’un
groupe de définition identique : trois copies directes (15, 33, 98) et onze vers ou depuis une
copie hors famille — 06 et 10 vers `Défaut d’élucidation` (5.1.1.1, copie de 7.1.3.1), 31 vers la
même, 16 depuis `Conjugaison émotive`, 30 vers `Conjugaison émotive` (5.1.2.2.2.2), 34 vers
`Métonymie` (5.3.2.3.1), 56 vers `Compliment empoisonné` (5.3.3.1.1.1), 104 et 105 depuis la copie
`Lance à incendie du mensonge`, 111 et 112 vers `Gish gallop` (7.2.1.2.3, copie de 4.3.1.4.1).
**Constat, hors périmètre** : le témoin `N-V` de la grammaire ne compare que les mêmes titres ;
une requête de définition identique sous titres différents manque.

**C. Cinq quasi-doublons entre familles.** Par comparaison des définitions normalisées (ratio
`difflib.SequenceMatcher` ≥ 0,80, préfiltre Jaccard de trigrammes ≥ 0,55, nœud de la famille 2
contre nœud hors famille 2, titres différents) : `Lance à incendie du mensonge` (2.3.2.3.1.1.2)
↔ `Lance à incendie de mensonges` (6.1.1.2.1.6), ratio 1,000 — déjà cité au B ; `Répandage`
(2.3.2.3.2.2.2) ↔ `Déluge argumentatif` (7.1.3.2.1), 0,963 ; `Pensée cliché` (2.1.1.4.3) ↔
`Pensée clichée` (1.1.1.4), 0,935 — c’est le lien 05, retiré ; `Sophisme sur-le-champ`
(2.3.2.3.2.2.3) ↔ `Sophisme de l’improvisation` (6.2.1.3.1), 0,861 ; `Sophisme sur-le-champ` ↔
`Sophisme de l’examen sur-le-champ` (7.2.2.1.1.1), 0,858. Aucune paire de ce type **à
l’intérieur** de la famille 2 (seuil 0,85). **Relevé, non tranché** : trois positions possibles
pour un mécanisme relèvent d’un grain « confluence » à nommer par l’owner.

**D. `+liens transverses`, une annotation qui ne recoupe pas la couche.** Cinq cellules non vides
sur 420 dans la famille (52 sur 1 408 dans le corpus) ; chacune porte un `path` valide, et aucune
des cinq sources ne porte de lien dans la couche — la couche ne recoupe pas l’annotation ici.
Colonne sans portée : `type lien transverse`, une valeur sur 420 (« Opposé », `2.2.3.1.4`), comme
dans le corpus (3 valeurs, toutes « Opposé »).

**E. La couche n’a pas bougé entre les deux bases.** De `6493571b` à `0a24a16b`, un seul commit
touche le CSV — `ea635dc4`, les espaces devant les signes doubles dans le CSV des Sophismes
(typographie, 504 lignes changées : `example_fr` 439, `Remarques` 36, `AIF_criticalQuestion` 26,
`exemple politique` 21, `desc_fr` 15, `proverbe` 8, `text_fr` 5, `nom_vulgarisé` 1, `latin1` 1 ;
aucune colonne `crossLink_*`) ; la couche est identique **lien pour lien** (568). **Mesuré.**

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5, recalculé par instrument le 30/12 ; aucun jeton déplacé ici. Si les 134 verdicts sont appliqués lors de la PR CSV unique prévue par l’ordre : **79 liens disparaissent** et **8 changent de colonne** (51, 53, 112 : vers `crossLink_IsRelatedTo` ; 54, 63, 69, 70, 97 : vers `crossLink_Leverages`) ; **77 lignes** du CSV sont touchées (source d’au moins un verdict non `garder` — moins que les 87 verdicts non `garder`, plusieurs sources portant deux liens modifiés ; 117 sources distinctes au total dans la famille). La famille 2 passe de **134 à 55 liens sortants** : 21 `exploite` (16 gardés + 5 changés), 6 `est apparenté à` (3 gardés + 3 changés), 11 `s’oppose à`, 12 `inverse`, 5 `permet`. La couche passe de **568 à 489** liens : `PredatesOn` 31 → 17, `Denounces` 9 → 4, `Leverages` 314 → 262, `Allows` 60 → 58, `Opposes` 25 → 25, `Inverts` 41 → 39, `Mirrors` 1 → 1, `IsRelatedTo` 87 → 83.

Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales et de l’OWL, et la relecture des tests de couche (`CrossLinkArrowCountTests`, `CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

## 8. Ce que le pilote n’établit pas

- il ne juge **aucun** des 52 liens entrants depuis une autre famille, ni les liens entre frères hors famille qui partagent un nœud avec la famille 2 (aucun contrôle de réciprocité inter-familles) ;
- les verdicts 02, 06, 10, 18, 21, 31, 46, 55, 60, 103, 125 sont des **lectures** (11 drapeaux « lecture fragile » dans la table du §5, recomptés par instrument le 30/12 : la liste de la révision du 29/12 (13 drapeaux) moins les n° 74 et 82, dont la contre-revue d’ai-01 du 30/12 retire le lien (§11) ; la première version du dossier en citait 13, dont le 09 — non drapeau — à la place du 60 — drapeau —), et les rencontres 1 à 5 en sont d’autres : la définition de la source n’y dit pas le dessein, l’axe est mince, ou deux précédents validés divergent. Un avis contraire les retourne sans toucher le reste — c’est ce que la contre-lecture du 29/12 a fait pour 24 et 84 (§4, rencontre 2 ; §9), et la relecture d’ai-01 du 29/12 l’a fait pour dix liens `exploite` (§10), et sa contre-revue du 30/12 pour trois autres (§11) ;
- les comptes propres à la famille 2 et les groupes du §6.4 viennent d’un instrument de lecture du blob **non versionné** : rejouables par la commande du §2 pour la couche entière, pas pour le détail par famille ;
- il ne tranche pas les **confluences** qu’il nomme (§6.2, §6.4 A à C) : fusionner ou distinguer des positions est une décision de taxonomie ;
- la famille dépasse le seuil d’une centaine de liens que l’ordre du cinquième pilote posait pour couper par sous-famille ; elle est lue **en un seul dossier** — une coupe reste possible si la contre-lecture la demande ;
- il ne dit rien des **colonnes voisines** au-delà de ce qu’il en mesure : `+liens transverses` est une annotation libre, non relue ici comme une source de liens ;
- il ne vérifie pas que les verdicts restent valables après l’application des cinq premiers pilotes : la couche appliquée au CSV n’est pas encore dans `master`.

## 9. Réponse à la contre-lecture de po-2023 (29/12/2026)

La contre-lecture porte sur la première version de ce dossier (tête `69603f62` de la PR #2795).
Elle est reprise point par point, et **aucune réserve n’est écartée** : cinq verdicts sont
retournés, deux passages du §6.1 sont rectifiés. Les comptes des §6 et §7 sont ceux de la table
révisée, recalculés par instrument le 29/12 : 134 lignes, 62 `garder`, 66 `retirer`, 6 `changer` ; cette table a été relue une seconde fois le 29/12 à la demande d’ai-01 (§10) : elle rendait 50 `garder`, 76 `retirer`, 8 `changer` ; la contre-revue d’ai-01 du 30/12 (§11) la porte à 47 `garder`, 79 `retirer`, 8 `changer` ;
234 fragments de définition cités dans le §5, tous retrouvés dans la définition de la source ou de
la cible de leur ligne.

| point de la contre-lecture | réponse | où |
|---|---|---|
| Recompte : 134 lignes, 65 garder, 61 retirer, 8 changements | Constaté sur la première version. La table révisée rendait 62 / 66 / 6 ; la relecture d’ai-01 du 29/12 (§10) la portait à 50 / 76 / 8 ; sa contre-revue du 30/12 (§11) la porte à 47 / 79 / 8. | §6.1 |
| Rencontre 4 : les changements 66 et 95 ne découlent pas des définitions citées | **Accepté : 66 et 95 sont retirés.** Même radical, autre notion — la définition de la source ne dit pas qu’elle se sert du biais que nomme la cible. Les cinq autres changements sont tenus. | §4 rencontre 4, §5 |
| Rencontre 1 : 23 et 131 semblent des composantes constitutives — confrontation demandée à la règle de la rencontre 3 | **Confrontation écrite : 131 est retiré, 23 est gardé.** | §4 rencontre 1, §5 |
| Rencontre 2 : 24 et 84 n’établissent pas deux pôles d’un même axe | **Accepté : 24 et 84 sont retirés**, comme le dossier s’y était engagé. Un arbitrage peut les rétablir. | §4 rencontre 2, §5 |
| Rencontre 3 : retrait cohérent, fragilité du 55 partagée | Constaté sans changement : les dix verdicts et le drapeau du 55 restent. | §4 rencontre 3, §5 |
| `exploite` : 32 sur 73 n’est pas la plus forte part | **Rectifié** : la table portait 31 liens tenus sur 73 (42,5 %), le plus grand **nombre** des six pilotes ; en **part**, c’était la seconde, derrière le premier pilote (14 sur 27, soit 51,9 %). La relecture d’ai-01 du 29/12 (§10) n’en retient que 19 (26,0 %) : toujours le plus grand **nombre**, mais la **troisième** en **part**, derrière le premier (51,9 %) et le second (33,3 %). Sa contre-revue du 30/12 (§11) en retient 16 (21,9 %) : même rang. | §6.1 |
| `permet` est un verbe dirigé, non symétrique | **Rectifié** : il est sorti de la phrase sur les verbes symétriques et compté à part (5 sur 7). | §6.1 |

Deux autres corrections, trouvées en remesurant la table révisée :

- la liste des drapeaux « lecture fragile » du §8 citait le n° 09, qui n’en porte pas, à la place
  du n° 60, qui en porte un. Elle était alors la liste mesurée : 11 drapeaux, le compte de la
  première version (13) moins les deux que leur avis contraire a retournés (24, 84) ;
- le nombre de lignes du CSV touchées (§7) passe de 63 à 66 : trois lignes de plus, celles des
  sources des liens 24, 84 et 131. Les liens 66 et 95 changeaient déjà de colonne et touchaient
  déjà leur ligne, de sorte que le nombre de lignes touchées égale par coïncidence le nombre de
  retraits.
- la relecture d’ai-01 du 29/12 (§10) porte les drapeaux « lecture fragile » de 11 à 13 (les
  n° 46 et 125 s’y ajoutent) et les lignes touchées de 66 à 74 : les 84 verdicts non `garder`
  se répartissent sur 74 lignes, plusieurs sources portant deux liens modifiés.
- la contre-revue d’ai-01 du 30/12 (§11) porte les drapeaux « lecture fragile » de 13 à 11 (les n° 74 et 82 en sortent, leur lien étant retiré) et les lignes touchées de 74 à 77 : les 87 verdicts non `garder` se répartissent sur 77 lignes.

La révision ne touche ni le tableau de couche du §6.3 (un poids, pas un verdict), ni les constats
hors verdict du §6.4.


---

## 10. Réponse à la contre-revue d’ai-01 (29/12/2026)

ai-01 a relu ce dossier le 29/12 et a demandé trois choses. Les trois sont faites, et la table du §5 a été refaite autour d’elles : **134 lignes, 50 `garder`, 76 `retirer`, 8 `changer`** au 29/12. La contre-revue du 30/12 la porte à 47 `garder`, 79 `retirer`, 8 `changer` (§11).

**1. Le n° 112.** La raison disait la raison du n° 110 en sens inverse : elle décrivait la source comme une façon de faire la cible, ce qui est la règle de `est apparenté à`, pas celle de `exploite`. Les deux nœuds ne sont pas frères : `est apparenté à` y est permis. **Verdict : `changer → est apparenté à`**, la raison écrite dans le §5.

**2. La phrase « la source se sert de [la cible] pour… » pour les autres.** Les 31 liens `exploite` gardés ont été relus un par un sur les définitions du corpus, et la phrase est maintenant écrite dans la raison de chaque ligne du §5 : la fin qu’elle nomme est extraite mot pour mot de la définition de la source — un instrument la soulève, elle n’est pas reformulée. Sur les 30 liens restés sous `exploite` après le n° 112 : **19 tiennent la phrase, 10 tombent et 1 change de verbe**. La contre-revue du 30/12 en retire trois de ceux qui tenaient (74, 82, 122) : **16 tiennent, 13 tombent** (§11). La fin nommée est reprise de la définition de la source, mise à l’infinitif (la source s’énonce à la première personne) ; le reste du fragment est mot pour mot, et le levier est cité à part quand il diffère de la fin (n° 125 ; c’était aussi le cas des n° 74 et 122 avant leur retrait, §11).

**3. Les comptes.** Les §6 et §7 sont recalculés par instrument sur la table révisée : 134 lignes, 50 `garder`, 76 `retirer`, 8 `changer` ; famille 2 : 134 → 58 liens sortants ; couche : 568 → 492. La ligne d’index et le corps de la PR portaient ces chiffres ; la contre-revue du 30/12 les porte à 47 / 79 / 8, famille 2 : 134 → 55, couche : 568 → 489 (§11).

### 10.1 Les 31 liens relus, avant et après

La colonne *après* est celle de la table actuelle : les n° 74, 82 et 122, gardés le 29/12, sont retirés par la contre-revue du 30/12 (§11).

| n° | lien (source → cible) | avant | après | la phrase, ou le motif |
|---|---|---|---|---|
| 07 | Fedspeak → Expression vague | garder | garder | la source se sert de « Expression vague » pour prévenir les réactions excessives à vos déclarations |
| 09 | Appel au charabia → Effet puits | garder | garder | la source se sert de « Effet puits » pour intimider votre auditoire |
| 14 | Acception sélective → Glissement lexical polysémique | garder | garder | la source se sert de « Glissement lexical polysémique » pour prendre, pour une communauté ciblée, un sens différent de celui que percevra le grand public |
| 19 | Sarcasme → Second degré | garder | garder | la source se sert de « Second degré » pour ridiculiser ou critiquer |
| 20 | Pince-sans-rire → Second degré | garder | garder | la source se sert de « Second degré » pour critiquer ou amuser |
| 23 | Conglobation → Énumération | garder | garder | la source se sert de « Énumération » pour convaincre votre auditoire |
| 28 | Prétérition → Allusion | garder | garder | la source se sert de « Allusion » pour attirer l'attention sur le sujet mentionné |
| 29 | Antilogie → Contradiction interne | garder | garder | la source se sert de « Contradiction interne » pour créer un effet rhétorique |
| 32 | Allégorie → Métaphore | garder | retirer | « pour évoquer une idée abstraite » et « pour exprimer une idée de manière plus imagée » disent le même geste et la même fin |
| 34 | Synecdoque → Métonymie | garder | garder | la source se sert de « Métonymie » pour déformer ou mettre l'accent sur un aspect de votre discours |
| 42 | Discours démagogique → Appel aux généralités flatteuses | garder | garder | la source se sert de « Appel aux généralités flatteuses » pour obtenir son approbation |
| 46 | Appel à l’exaspération → Appuyer là où ça fait mal | garder | garder | la source se sert de « Appuyer là où ça fait mal » pour lui faire perdre ses moyens |
| 49 | Appel à la véhémence → Argument du bâton | garder | retirer | « gagner un débat » et « pour remporter un débat au lieu de défendre votre position par la raison » disent le même geste et la même fin |
| 51 | Appel au ton → Évasion | garder | changer → est apparenté à | « plutôt que d'en examiner le fond » |
| 59 | Sophisme de la motte castrale → Appât et substitution | garder | retirer | « pour faire accepter une position plus ambitieuse et controversée » et « puis vous glissez subtilement vers vos idées contestables » disent le même geste et la même fin |
| 61 | Distanciation → Expression vague | garder | garder | la source se sert de « Expression vague » pour éviter de vous y engager pleinement |
| 67 | Appel à la dissociation → Recadrage | garder | retirer | « pour envisager différemment ses propres idées » et « en la présentant sous un jour différent » disent le même geste et la même fin |
| 74 | Névrose d’échec → Peur de l’échec | garder | retirer | retiré le 30/12 : la source conduit à l’échec quand la cible fait éviter l’échec — personne ne se sert d’une peur (§11) |
| 82 | Appel à l’illusion perceptive → Influence subconsciente | garder | retirer | retiré le 30/12 : la source trompe par des trucages, qu’elle nomme, non par une influence subconsciente (§11) |
| 86 | Ingénierie sociale (politique) → Influence subconsciente | garder | retirer | « influencez subtilement les comportements et les décisions sociales » et « influence subtile » |
| 92 | Charme superficiel → Flirt | garder | retirer | « pour persuader ou manipuler les autres » et « pour gagner le soutien de votre interlocuteur, en détournant son jugement » disent le même geste et la même fin |
| 94 | Tactique du salami → Pied-dans-la-porte implicite | garder | retirer | « en faisant accepter progressivement des points mineurs qui, cumulés, mènent à votre objectif principal » et « pour ensuite faire accepter des requêtes plus importantes » disent le même geste et l… |
| 106 | Chantage affectif → Voyage de culpabilité | garder | retirer | « en exploitant ses sentiments de peur, d'obligation ou de culpabilité » |
| 110 | Gish gallop → Répandage | garder | retirer | « rendant difficile une réfutation complète et réfléchie » et « rendant difficile pour l'adversaire de répondre à tous les points » disent le même geste et la même fin |
| 112 | Répandage → Gish gallop | garder | changer → est apparenté à | La raison du n° 110, en sens inverse |
| 113 | Harcèlement → Pression répétée | garder | garder | la source se sert de « Pression répétée » pour affaiblir psychologiquement l'autre |
| 115 | Bouderie → Refus du débat | garder | garder | la source se sert de « Refus du débat » pour influencer l'autre personne |
| 117 | Obstructionnisme → Mutisme actif | garder | garder | la source se sert de « Mutisme actif » pour éviter une confrontation ou comme stratégie pour gagner du temps |
| 122 | Narcissisme en milieu de travail → Bouc émissaire | garder | retirer | retiré le 30/12 : la source dénigre et exploite ses collègues, et sa définition ne dit pas qu’elle leur fait porter une faute (§11) |
| 124 | Dynamiques de pouvoir intermédiaire → Abus de pouvoir | garder | retirer | « alternez entre flatterie envers vos supérieurs, compétition faussée avec vos pairs et autoritarisme envers vos subordonnés » |
| 125 | Paralangage → Chronémique | garder | garder | la source se sert de « Chronémique » pour influencer votre auditoire |

### 10.2 Deux liens hors de la table d’ai-01

**106** (`Chantage affectif` → `Voyage de culpabilité`) : la source n’a pas de fin qui lui soit propre — la culpabilité n’est qu’un des trois sentiments qu’elle exploite, la peur et l’obligation suffisent ; aucun verbe ne s’énonce avec sa raison. **124** (`Dynamiques de pouvoir intermédiaire` → `Abus de pouvoir`) : le geste de la source est celui de la cible, et la source n’a pas de fin qui lui soit propre. Les deux sont entre frères : `est apparenté à` est interdit, le verdict est `retirer`.

### 10.3 Un lien gardé contre son avis

**34** (`Synecdoque` → `Métonymie`) : la fin qu’il nomme — « afin de déformer ou mettre l'accent sur un aspect de votre discours » — est distincte de celle de la cible, exactement comme au n° 23 que la contre-lecture du 29/12 avait gardé ; l’espèce se sert du genre pour une fin qui lui est propre. Le lien **tient** ; c’était le seul écart avec la table d’ai-01 du 29/12, et sa contre-revue du 30/12 retire son objection (§11).

### 10.4 Ce que cette relecture ne rejoue pas

Le CSV lui-même : les 79 retraits et les 8 changements n’y sont pas appliqués, c’est l’objet de la PR d’application prévue par l’ordre. Les 66 retraits déjà établis par les rencontres 1 à 4 : la relecture ne les rouvre pas. Les liens hors famille 2 : ils ne sont pas dans le périmètre de ce dossier. La relecture porte sur la table du §5 et sur ce dossier, rien d’autre.

## 11. Réponse à la contre-revue d’ai-01 (30/12/2026)

ai-01 a contre-revu la tête `ea4fb10b` de la PR : les comptes y sont tenus pour exacts ; il reste à
changer trois verdicts, à écrire la phrase sur cinq lignes, à corriger deux points de forme que sa
relecture reprend de la relecture NanoClaw, puis à refaire les §6 et §7, la ligne d’index et le corps
de la PR. Tout est fait, et la table du §5 rend : **134 lignes, 47 `garder`, 79 `retirer`, 8
`changer`**.

**1. Trois `exploite` retournés (74, 82, 122).** Le modèle « la source se sert de [la cible] pour… » était rempli, mais lu à voix haute il est faux : personne ne se sert d’une peur, et la peur de l’échec fait éviter l’échec quand la névrose d’échec y conduit (74) ; la source de 82 trompe par des trucages, qu’elle nomme, et ne passe pas par une influence subconsciente ; celle de 122 dénigre et exploite ses collègues, et sa définition ne dit pas qu’elle leur fait porter une faute. Les trois sont entre frères : `est apparenté à` n’est pas permis — **`retirer`**, la raison écrite dans le §5. Les drapeaux « lecture fragile » des n° 74 et 82 sortent de la liste du §8 avec leur lien.

**2. La phrase sur les cinq lignes changées vers `exploite` (54, 63, 69, 70, 97).** Elle est écrite sur chaque ligne du §5, avec un renvoi à la rencontre 4 (§4), qui la justifiait déjà : un procédé tire parti d’un biais. Les fins y sont nommées comme dans la table, mot pour mot de la définition de la source, mise à l’infinitif (au n° 97, la ligne du §5 signale la graphie de la base).

**3. Les comptes.** Recalculés par le même instrument, dans la même passe, sur la table d’avant (`ea4fb10b`) et sur la table d’après — l’avant rend les comptes que la version 3 publiait :

| | version 3 (29/12) | version 4 (30/12) |
|---|---:|---:|
| `garder` | 50 | 47 |
| `retirer` | 76 | 79 |
| `changer` | 8 | 8 |
| `exploite` gardés | 19 | 16 |
| drapeaux « lecture fragile » | 13 | 11 |
| lignes du CSV touchées | 74 | 77 |
| famille 2, liens sortants après application | 58 | 55 |
| couche, liens après application | 492 | 489 |

Après application, la famille compterait 21 `exploite` : 16 gardés et 5 changés vers `exploite`, tous portant la phrase (16 sur 16, 5 sur 5 — mesuré). Les huit changements de verbe ne bougent pas ; les autres verdicts ne sont pas rejoués (§11.1).

**4. Forme.** Le mot doublé du §6.2 est corrigé. Le libellé du contrôle des fragments dit ce que la mesure porte (§1, §5) : sur les 245 fragments cités dans les raisons du §5, 220 sont des définitions et 24 des titres ; le dernier est la formule de la règle citée au n° 124, qui n’est pas un fragment du corpus ; et le contrôle neutralise aussi la casse — 57 définitions ne se retrouvent qu’ainsi, la citation commençant par une minuscule là où la base porte une majuscule de début de phrase.

**5. Le n° 34.** Gardé contre l’avis d’ai-01 le 29/12 (§10.3), il ne fait plus écart : ai-01 retire
son objection.

### 11.1 Ce que cette révision ne rejoue pas

Les autres verdicts : la contre-revue n’en demande aucun autre, et cette révision ne les a pas rejoués. Le CSV : les 79 retraits et les 8 changements n’y sont pas appliqués, c’est l’objet de la PR d’application prévue par l’ordre.

---

*po-2024 — proposition, lecture seule ; aucune cellule modifiée.*
