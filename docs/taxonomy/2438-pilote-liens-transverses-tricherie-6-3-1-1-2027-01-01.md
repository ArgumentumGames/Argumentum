# #2438 — pilote de requalification des liens transverses : la tranche `6.3.1.1` de la famille « Tricherie »

- **Issue** : #2438 (pilotage des liens transverses), pool #458 point 9 (ordre po-2024)
- **Lane** : po-2024
- **Date** : 2027-01-01
- **Base** : `master` `d9647bfc` (blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`)
- **Statut** : lecture seule — aucune cellule du CSV n’est modifiée par ce dossier

---

## 1. Ce que ce pilote fait, et ce qu’il ne fait pas

**Il fait** : il lit les **40 liens transverses sortants** dont la source est dans la tranche `6.3.1.1`
de la famille « Tricherie » (racine 6), et rend un verdict argumenté pour chacun, sur la grille des huit
verbes (§3). Les 40 verdicts sont dans le §5 ; les rencontres à valider par la contre-lecture sont
dans le §4 ; les constats hors verdict sont dans le §6.4.

**Il ne fait pas** :

- il ne modifie **aucune** cellule du CSV — la PR d’application, une seule pour toute la famille, est
  un autre grain ;
- il ne tranche **aucune** question de taxonomie (faut-il fusionner deux positions quasi identiques ?),
  il les relève ;
- il ne rejoue **pas** les passes en navigateur ni la régénération : il ne parle que de la couche de
  liens, qui est monolingue.

La tranche `6.3.1.1` est la première des **quatre** en que la sous-famille `6.3` (131 liens) est
découpée, pour tenir la taille d’un dossier lisible : `6.3.1.1` (40 liens), `6.3.1.2` (41),
`6.3.2` (26), `6.3.3` (24). Les trois autres tranches ne sont pas lues ici ; les projections de la
famille qui les concernent sont signalées comme telles (§7).

---

## 2. Le corpus mesuré

**Mesuré** sur `master` `d9647bfc` : blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`, sha256
`2a4ebc6da3ccafb23130302aa47611218c39f9cf6533d8280ed316e1a788f230`, 4 192 289 octets — 1 408 nœuds,
175 cartes, 568 liens transverses.

La tranche :

| mesure | valeur |
|---|---:|
| liens sortants | 40 |
| sources distinctes | 26 |
| cibles distinctes | 30 |
| liens internes à la famille « Tricherie » | 29 |
| entre **frères** | 29 |
| hors hiérarchie | 11 |
| liens sous un verbe **dirigé** (`précède`, `dénonce`, `exploite`, `permet`) | 33 |
| liens sous un verbe **symétrique** (`s’oppose à`, `inverse`, `reflète`, `est apparenté à`) | 7 |
| nœuds touchés (sources + cibles) | 41 |

Par verbe : `Leverages` 18, `Allows` 15, `IsRelatedTo` 6, `Opposes` 1.

Découpage interne, mesuré : `6.3.1.1` porte 1 lien, `6.3.1.1.1` 15, `6.3.1.1.2` 24 ; au niveau
suivant : `6.3.1.1.1.1` 1, `6.3.1.1.1.2` 11, `6.3.1.1.1.3` 3, `6.3.1.1.2.1` 11, `6.3.1.1.2.2` 3,
`6.3.1.1.2.3` 10.

**Rejeu** (lecture seule, depuis la racine d’un checkout) :

```
python -I tools/2539-crosslink-grammar-witnesses.py --base d9647bfc \
    --query C-LIENS --query C-FAM --query C-HIE --format markdown
```

La table du §5, les comptes par verbe et par place viennent d’un instrument **versionné** de la
lecture du blob, qui suit la même règle de lecture que la grammaire (`parse` : découpage sur `;`,
cible résolue sur `path`, première occurrence gagne). L’instrument de base ne sait filtrer que sur
les deux premiers composants du `path` ; un second instrument prend un **préfixe de profondeur
libre**, ce qui permet de lire une tranche :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.1
```

Le contrôle des fragments cités est le même outil, en mode contrôle (§6.5) :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.1 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01.md
```

La mesure de similitude des définitions (quasi-doublons et copies) est le même instrument, en mode
`--quasi-doublons` :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.1 --quasi-doublons
```

---

## 3. Les huit verbes — renvoi

Le sens est celui du premier pilote (§3), repris du résolveur
([`CrossLinkResolver.cs`](../../Generation/Converters/Argumentum.AssetConverter/Mindmapper/CrossLinkResolver.cs),
l. 24–27 : les quatre derniers verbes sont symétriques). Rappel des épreuves appliquées ici, citées
sans modification :

| verbe | épreuve (premier pilote, §3) |
|---|---|
| précède | « La source est attestée **avant** la cible, et la cible hérite de son schéma ou y répond. L’épreuve : nommer la date ou l’attribution qui établit l’ordre. » |
| dénonce | « L’épreuve : la source peut-elle se paraphraser « vous reprochez à votre adversaire de… » ? » |
| exploite | « Le procédé de la source **utilise la cible comme levier** : il ne fonctionne pas sans elle, alors que la cible peut exister sans lui. L’épreuve : retirer la cible et demander si la source perd son mécanisme. » |
| permet | « L’épreuve : la réciproque doit être fausse (la cible peut se produire sans la source). » |
| s’oppose à | « L’épreuve : peut-on tenir les deux à la fois ? » |
| inverse | « L’épreuve : nommer l’axe, puis montrer que chaque terme en occupe le pôle opposé. » |
| reflète | « Même schéma inférentiel sous une autre surface » ; « L’épreuve : écrire le schéma commun et montrer la substitution. » |
| est apparenté à | « Résidu honnête » ; « L’épreuve : lequel des sept autres verbes peut être énoncé **avec sa raison** ? Si un seul le peut, c’est lui qu’il faut écrire. » |

Deux règles de la grille sont utilisées sans être rappelées à chaque ligne : `reflète` et
`est apparenté à` sont **interdits entre frères** (règle #1247, tenue par le test) ; `reflète`
exige une substitution qui **conserve la forme de l’erreur** — « le particulier n’est pas
substituable au générique » (arbitrage du 06/12, §1.2). L’épreuve du 27/12 s’applique à `exploite` :
la phrase « la source se sert de [la cible] pour… » doit se lire dans la définition de la source, et
**la fin qu’elle nomme doit être extraite mot pour mot** de cette définition. Un troisième
interdit est tenu par la même règle : `est apparenté à` ne vaut pas entre deux nœuds qui portent le
**même nom** (c’est un doublon, pas une parenté — arbitrage du 06/12).

---

## 4. Rencontres — cinq points à valider par la contre-lecture

1. **Le lien 14 (`s’oppose à`) ne tient pas** : « Vous oubliez une tâche ou vous n’y prêtez pas
   attention par manque de concentration. » et « Vous retenez mieux les informations après les avoir
   révisées ou testées. » se tiennent **ensemble** — on peut être distrait et conserver mieux ce
   qu’on a testé. L’épreuve de l’opposition est donc-faite : ce n’est pas une opposition, c’est une
   complémentarité.
2. **Trois flèches sont à l’envers** (03, 19, 28) : dans les trois cas, c’est la **cible** qui
   emploie la source, et non l’inverse — « Votre formulation impose un contexte qui oriente les
   conclusions. » produit « Vous réagissez différemment selon la manière dont une information ou une
   situation est présentée. » ; l’appel à la pitié exploite l’effet victime identifiable ; la règle du
   pic et de la fin explique la négligence de la durée. Le lien écrit dit le contraire. Aucun des six
   verdicts de la grille n’exprime l’inversion — le premier pilote l’a nommé comme un septième
   verdict (§4 du 05/12) ; ici le lien est donc retiré, et la direction juste est nommée dans la
   raison.
3. **Quatre flèches portent une relation d’instance entre frères** (04, 08, 10 et 12) : l’effet de
   leurre est un cas de l’effet de contraste (04 et 08), la mentalisation un cas de l’illusion de
   connaissance asymétrique (10 et 12). La relation honnête serait `est apparenté à` — que la règle
   #1247 interdit entre frères. **La flèche n’a donc pas de verbe** : c’est un fait de structure,
   pas une faute de rédaction (rencontre structurelle, §6.4 B).
4. **Cinq liaisons unissent deux positions d’un même sophisme** (17, 21, 26, 34, 39) : deux
   **copies** mot pour mot (26 et 39, ratio 1,000) et trois **quasi-doublons** (mêmes titres ;
   ratios 0,825 / 0,837 / 0,812 pour 21, 34 et 17 — au-dessus du seuil de 0,80 du critère du pilote
   Influence §6.4 C ; le lien 17 est à la limite, son préfiltre Jaccard de 0,55 n’étant pas atteint :
   0,544). Elles ne portent ni date, ni schéma, ni mécanisme : elles relient deux positions d’un
   même sophisme.
5. **Les deux verdicts qui ne sont pas des retraits sont fragiles** : le lien 40
   (`Preuve anecdotique` `exploite` `Insensibilité à la taille de l’échantillon`) et le lien 29
   (`Biais d’économie de temps` `exploite` `Erreur numérique`). Ils sont les deux seules flèches de
   la tranche où la relation se lit dans la définition de la source ; la contre-lecture est
   particulièrement attendue sur eux (§5).

---

## 5. Les 40 verdicts

| # | source | verbe | cible | verdict | raison |
|---|---|---|---|---|---|
| 01 | Biais d’attention (6.3.1.1) | `Leverages` | Biais émotionnels (6.3.1.2) | **retirer** | « Vous accordez plus d’attention à certains types d’informations en fonction de vos intérêts ou de votre état émotionnel. » : l’état émotionnel y est une **condition de l’attention**, pas le mécanisme de la cible — « Votre jugement et votre raisonnement sont influencés par vos émotions. » Le levier exigé par l’épreuve du 27/12 manque ; entre frères, les verbes de ressemblance sont interdits. |
| 02 | Effet de suffixe (6.3.1.1.1.1.1.3) | `Leverages` | Rappel en série (6.3.1.1.1.1.1.2) | **retirer** | « Vous avez tendance à oublier les derniers éléments d’une série si ceux-ci sont suivis d’éléments non pertinents. » ne dit rien de « Vous vous souvenez des éléments dans l’ordre où ils ont été présentés. » : oublier la fin d’une série et se souvenir de l’ordre sont deux mécanismes distincts ; le levier exigé manque. |
| 03 | Effet de cadrage (6.3.1.1.1.2.1) | `Allows` | Cadrage (2.3.1.1) | **retirer** | la flèche est à l’envers : « Votre formulation impose un contexte qui oriente les conclusions. » (la cible) est ce qui produit « Vous réagissez différemment selon la manière dont une information ou une situation est présentée. » (la source) ; la réciproque de `permet` est donc vraie, et la source ne nomme pas la caractéristique de la cible. |
| 04 | Effet de contraste (6.3.1.1.1.2.1.1) | `Allows` | Effet de leurre (6.3.1.1.1.2.1.4) | **retirer** | « Vous êtes influencé par une option supplémentaire qui rend une des options existantes plus attrayante. » est un cas de « Votre jugement est influencé par la comparaison d’alternatives contrastées » : la relation est une instance, non une production ; la réciproque de `permet` n’est donc pas fausse, et `est apparenté à` est interdit entre frères (rencontre 3). |
| 05 | Effet de Von Restorff (6.3.1.1.1.2.1.2) | `Leverages` | Effet de contraste (6.3.1.1.1.2.1.1) | **retirer** | « Vous vous souvenez mieux des éléments qui se distinguent nettement du reste. » ne nomme rien de « Votre jugement est influencé par la comparaison d’alternatives contrastées » : la mémorisation d’un élément saillant et la comparaison d’alternatives ne se servent pas l’une l’autre ; le levier exigé manque. |
| 06 | Effet d’ancrage (6.3.1.1.1.2.1.3) | `Allows` | Ancrage (2.3.1.1.4.1) | **retirer** | « Vous vous fiez trop fortement à la première information reçue lors de la prise de décisions. » et « Vous créez un lien entre un signal et une réaction pour provoquer cette réaction chez votre public à l’avenir. » ne nomment aucun mécanisme commun : l’ancrage d’une décision et un conditionnement signal-réaction sont deux choses. |
| 07 | Effet de leurre (6.3.1.1.1.2.1.4) | `IsRelatedTo` | Leurre (2.3.2.2.1.1.4) | **retirer** | « Vous êtes influencé par une option supplémentaire qui rend une des options existantes plus attrayante. » est un effet cognitif ; « Vous séduisez votre auditoire avec une offre prometteuse, puis la changez pour arriver à vos fins. » est une manipulation : la ressemblance est dans l’image du leurre, pas dans un mécanisme partagé, et aucun des sept autres verbes ne s’énonce avec sa raison. |
| 08 | Effet de leurre (6.3.1.1.1.2.1.4) | `Leverages` | Effet de contraste (6.3.1.1.1.2.1.1) | **retirer** | réciproque du lien 04 : « Vous êtes influencé par une option supplémentaire » est un cas de « la comparaison d’alternatives contrastées », pas un procédé qui s’en sert ; le levier exigé manque, et `est apparenté à` est interdit entre frères (rencontre 3). |
| 09 | Effet d’autoréférence (6.3.1.1.1.2.2) | `Leverages` | Effet de cadrage (6.3.1.1.1.2.1) | **retirer** | « Vous vous souvenez mieux des informations liées directement à vous-même. » ne nomme rien de « Vous réagissez différemment selon la manière dont une information ou une situation est présentée. » : la mémoire de ce qui vous concerne et la présentation d’une information sont deux mécanismes distincts ; le levier exigé manque. |
| 10 | Biais de mentalisation (6.3.1.1.1.2.2.1) | `Allows` | Illusion de connaissance asymétrique (6.3.1.1.1.2.2.4) | **retirer** | « Vous croyez comprendre les autres mieux qu’ils ne vous comprennent. » contient déjà la surestimation que « Vous pensez savoir ce que les autres ont en tête, souvent en surestimant votre capacité à comprendre leurs pensées et leurs émotions. » énonce : la réciproque de `permet` n’est pas fausse, et les verbes de ressemblance sont interdits entre frères. |
| 11 | Biais de mentalisation (6.3.1.1.1.2.2.1) | `Leverages` | Réalisme naïf (6.3.1.1.1.2.2.5) | **retirer** | « Vous pensez savoir ce que les autres ont en tête » ne dit rien de « Vous croyez que votre perception du monde est la réalité objective. » : la théorie de l’esprit et le réalisme naïf sont deux mécanismes distincts ; le levier exigé manque. |
| 12 | Illusion de connaissance asymétrique (6.3.1.1.1.2.2.4) | `Leverages` | Biais de mentalisation (6.3.1.1.1.2.2.1) | **retirer** | réciproque du lien 10 : « Vous croyez comprendre les autres mieux qu’ils ne vous comprennent. » ne sert pas de levier à « Vous pensez savoir ce que les autres ont en tête » ; la relation est une instance, et `est apparenté à` est interdit entre frères. |
| 13 | Réalisme naïf (6.3.1.1.1.2.2.5) | `Allows` | Illusion de connaissance asymétrique (6.3.1.1.1.2.2.4) | **retirer** | « Vous croyez que votre perception du monde est la réalité objective. » et « Vous croyez comprendre les autres mieux qu’ils ne vous comprennent. » ne nomment aucun mécanisme commun : le réalisme naïf porte sur le monde, l’illusion de connaissance sur les autres ; la source ne rend pas la cible possible. |
| 14 | Distraction (6.3.1.1.1.3.2) | `Opposes` | Effet test (6.3.1.1.1.3.3) | **retirer** | l’épreuve de `s’oppose à` échoue : « Vous oubliez une tâche ou vous n’y prêtez pas attention par manque de concentration. » et « Vous retenez mieux les informations après les avoir révisées ou testées. » peuvent être tenues ensemble — la distraction et l’effet test sont complémentaires (rencontre 1). |
| 15 | Effet test (6.3.1.1.1.3.3) | `Leverages` | Effet de génération (6.3.1.1.1.3.6) | **retirer** | « Vous retenez mieux les informations après les avoir révisées ou testées. » ne dit pas que ce procédé se sert de « Vous vous souvenez mieux des informations que vous avez générées vous-même. » : les deux effets de mémoire sont proches, mais le levier exigé manque. |
| 16 | Biais d’automatisation (6.3.1.1.1.3.5) | `Allows` | Distraction (6.3.1.1.1.3.2) | **retirer** | « Vous dépendez excessivement des systèmes automatisés, parfois au détriment de votre propre jugement ou de vos capacités. » ne nomme ni l’oubli d’une tâche ni le manque de concentration : la source énonce une perte de jugement, la cible un manque d’attention ; le premier ne rend pas le second possible. |
| 17 | Effet de vérité illusoire (6.3.1.1.2.1.1) | `IsRelatedTo` | Effet de vérité illusoire (2.3.1.1.1.8) | **retirer** | même titre, définition quasi identique (ratio `difflib` 0,812) : « Vous subissez ou exploitez le fait qu’une information fausse, suffisamment répétée, finit par être acceptée. » et « Vous subissez ou vous appuyez sur le fait qu’une information fausse suffisament répétée a plus de chance d’être acceptée. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 18 | Effet de vérité illusoire (6.3.1.1.2.1.1) | `Leverages` | Heuristique de disponibilité (6.3.1.1.2.1.6) | **retirer** | « Vous subissez ou exploitez le fait qu’une information fausse, suffisamment répétée, finit par être acceptée. » ne nomme pas « la facilité avec laquelle vous pouvez en rappeler des exemples » : la répétition et la facilité de rappel sont deux mécanismes distincts ; le levier exigé manque. |
| 19 | Effet victime identifiable (6.3.1.1.2.1.2) | `Allows` | Appel à la pitié (2.2.1.4) | **retirer** | la flèche est à l’envers : « Vous faites appel à la compassion de votre auditoire pour gagner son soutien sans argumenter sur le fond. » est ce qui exploite « Vous êtes plus touché par le sort d’une personne identifiable que par celui d’un grand nombre de personnes. » ; la source ne rend pas la cible possible. |
| 20 | Effet victime identifiable (6.3.1.1.2.1.2) | `Leverages` | Heuristique de disponibilité (6.3.1.1.2.1.6) | **retirer** | « Vous êtes plus touché par le sort d’une personne identifiable que par celui d’un grand nombre de personnes. » ne nomme ni la fréquence ni la probabilité d’un événement : le levier exigé manque. |
| 21 | Appel à la nouveauté (6.3.1.1.2.1.3) | `IsRelatedTo` | Appel à la nouveauté (1.2.3.2) | **retirer** | même titre, définition quasi identique (ratio `difflib` 0,825) : « Le caractère inédit ou prétendument moderne de votre argument vous suffit pour en garantir la validité. » et « Vous estimez que le caractère inédit ou prétendument moderne d’un argument suffit à en garantir la validité. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 22 | Appel à la nouveauté (6.3.1.1.2.1.3) | `IsRelatedTo` | Appel à la temporalité comme cause (4.1.3.4) | **retirer** | « Le caractère inédit ou prétendument moderne de votre argument » et « Vous supposez qu’un événement est la cause d’un autre uniquement parce qu’il l’a précédé dans le temps. » ne nomment aucun mécanisme commun : la nouveauté d’un argument et l’antériorité d’un fait sont deux Sophismes distincts ; aucun des sept autres verbes ne s’énonce avec sa raison. |
| 23 | Appel à la nouveauté (6.3.1.1.2.1.3) | `Leverages` | Effet de récence (6.3.1.1.2.1.4) | **retirer** | « Le caractère inédit ou prétendument moderne de votre argument vous suffit pour en garantir la validité. » ne se sert pas de « Vous vous souvenez mieux des informations les plus récentes. » comme d’un levier : le lien n’exprime pas un procédé, mais une causalité ; le levier exigé manque. |
| 24 | Effet de récence (6.3.1.1.2.1.4) | `Allows` | Heuristique de disponibilité (6.3.1.1.2.1.6) | **retirer** | « Vous vous souvenez mieux des informations les plus récentes. » ne nomme pas la caractéristique de la cible — « la facilité avec laquelle vous pouvez en rappeler des exemples » : la récence n’est pas la disponibilité, et la source ne rend pas la cible possible. |
| 25 | Heuristique de disponibilité (6.3.1.1.2.1.6) | `Leverages` | Effet de récence (6.3.1.1.2.1.4) | **retirer** | réciproque du lien 24 : « Vous évaluez la fréquence ou la probabilité d’un événement en fonction de la facilité avec laquelle vous pouvez en rappeler des exemples. » ne se sert pas de « Vous vous souvenez mieux des informations les plus récentes. » comme d’un levier ; le levier exigé manque. |
| 26 | Effet du lampadaire (6.3.1.1.2.1.7) | `Allows` | Effet du lampadaire (1.3.1.1.3) | **retirer** | même titre, définition **identique mot pour mot** (ratio `difflib` 1,000) : « Vous cherchez vos réponses là où il est facile de regarder, en ignorant des pistes plus importantes mais moins accessibles. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 27 | Effet du lampadaire (6.3.1.1.2.1.7) | `Leverages` | Heuristique de disponibilité (6.3.1.1.2.1.6) | **retirer** | « Vous cherchez vos réponses là où il est facile de regarder » ne dit pas que vous évaluez « la fréquence ou la probabilité d’un événement en fonction de la facilité avec laquelle vous pouvez en rappeler des exemples » : la facilité de regarder et la facilité de rappeler sont deux mécanismes ; le levier exigé manque. |
| 28 | Négligence de la durée (6.3.1.1.2.2.1) | `Allows` | Règle du pic et de la fin (6.3.1.1.2.2.3) | **retirer** | la flèche est à l’envers : « Vous jugez une expérience principalement d’après son pic d’intensité et sa fin. » explique « Vous sous-estimez l’importance de la durée d’une expérience dans son évaluation globale. » ; la réciproque de `permet` n’est donc pas fausse, et la source ne nomme pas la caractéristique de la cible. |
| 29 | Biais d’économie de temps (6.3.1.1.2.2.2) | `Leverages` | Erreur numérique (3.3.2.3) | **changer le verbe** | `exploite` échoue : « Vous surestimez le temps que vous gagnerez en augmentant votre vitesse. » n’a pas de clause de levier. Mais « Vous utilisez des chiffres inexacts ou mal interprétés dans votre argumentation. » englobe la source : une majoration du temps gagné est un chiffre inexact ; le particulier n’est pas substituable au générique, et aucun des sept autres verbes ne s’énonce avec sa raison — d’où `est apparenté à`. **Verdict fragile** (rencontre 5). |
| 30 | Règle du pic et de la fin (6.3.1.1.2.2.3) | `Leverages` | Négligence de la durée (6.3.1.1.2.2.1) | **retirer** | réciproque du lien 28 : « Vous jugez une expérience principalement d’après son pic d’intensité et sa fin. » ne se sert pas de « Vous sous-estimez l’importance de la durée d’une expérience dans son évaluation globale. » comme d’un levier ; le levier exigé manque. |
| 31 | Insensibilité à la taille de l’échantillon (6.3.1.1.2.3.1) | `Allows` | Corrélation illusoire (6.3.1.1.2.3.2) | **retirer** | « Vous ne tenez pas compte de la taille de l’échantillon lorsque vous évaluez la fiabilité des données. » ne nomme pas « Vous percevez une relation entre deux variables qui ne sont pas liées. » : la source ne rend pas la cible possible. |
| 32 | Insensibilité à la taille de l’échantillon (6.3.1.1.2.3.1) | `Allows` | Illusion de validité (6.3.1.1.2.3.3) | **retirer** | « Vous ne tenez pas compte de la taille de l’échantillon lorsque vous évaluez la fiabilité des données. » ne nomme pas « Vous surestimez vos capacités interprétatives et prédictives en présence de corrélations. » : la source ne rend pas la cible possible. |
| 33 | Insensibilité à la taille de l’échantillon (6.3.1.1.2.3.1) | `Allows` | Preuve anecdotique (6.3.1.1.2.3.4) | **retirer** | « Vous ne tenez pas compte de la taille de l’échantillon lorsque vous évaluez la fiabilité des données. » ne nomme pas « Vous basez votre argumentation sur un événement isolé » : la source ne rend pas la cible possible. |
| 34 | Insensibilité à la taille de l’échantillon (6.3.1.1.2.3.1) | `IsRelatedTo` | Insensibilité à la taille de l’échantillon (3.1.1.1.1.2) | **retirer** | même titre, définition quasi identique (ratio `difflib` 0,837) : « Vous ne tenez pas compte de la taille de l’échantillon lorsque vous évaluez la fiabilité des données. » et « Vous ne prenez pas en compte la taille de l’échantillon dans l’évaluation de la fiabilité des données. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 35 | Corrélation illusoire (6.3.1.1.2.3.2) | `Allows` | Illusion de validité (6.3.1.1.2.3.3) | **retirer** | « Vous percevez une relation entre deux variables qui ne sont pas liées. » ne nomme pas « Vous surestimez vos capacités interprétatives et prédictives » : la source ne rend pas la cible possible. |
| 36 | Corrélation illusoire (6.3.1.1.2.3.2) | `Leverages` | Insensibilité à la taille de l’échantillon (6.3.1.1.2.3.1) | **retirer** | « Vous percevez une relation entre deux variables qui ne sont pas liées. » ne se sert pas de « Vous ne tenez pas compte de la taille de l’échantillon » comme d’un levier ; le levier exigé manque. |
| 37 | Corrélation illusoire (6.3.1.1.2.3.2) | `Leverages` | Preuve anecdotique (6.3.1.1.2.3.4) | **retirer** | « Vous percevez une relation entre deux variables qui ne sont pas liées. » ne se sert pas de « Vous basez votre argumentation sur un événement isolé » comme d’un levier ; le levier exigé manque. |
| 38 | Preuve anecdotique (6.3.1.1.2.3.4) | `Allows` | Corrélation illusoire (6.3.1.1.2.3.2) | **retirer** | « Vous basez votre argumentation sur un événement isolé, qui ne suffit pas à démontrer une règle générale. » ne nomme pas « Vous percevez une relation entre deux variables qui ne sont pas liées. » : la source ne rend pas la cible possible. |
| 39 | Preuve anecdotique (6.3.1.1.2.3.4) | `IsRelatedTo` | Preuve anecdotique (1.1.2.1) | **retirer** | même titre, définition **identique mot pour mot** (ratio `difflib` 1,000) : « Vous basez votre argumentation sur un événement isolé, qui ne suffit pas à démontrer une règle générale. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 40 | Preuve anecdotique (6.3.1.1.2.3.4) | `Leverages` | Insensibilité à la taille de l’échantillon (6.3.1.1.2.3.1) | **garder** | « Vous basez votre argumentation sur un événement isolé, qui ne suffit pas à démontrer une règle générale. » porte la caractéristique de la cible — ne pas tenir compte de la taille de l’échantillon, puisque l’événement isolé « ne suffit pas à démontrer une règle générale » ; la fin est propre à la source (« basez votre argumentation »), distincte de la fin de la cible (« évaluez la fiabilité des données »), et la cible se décrit sans elle. **Lecture fragile** (rencontre 5). |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 1 | 2,5 % | 40 |
| changer le verbe | 1 | 2,5 % | 29 (→ `est apparenté à`) |
| retirer | 38 | 95,0 % | 01 à 28 sauf 29, 30 à 39 |
| **total** | **40** | **100 %** | |

**Dérivé** de la table du §5. Par verbe d’origine : `Leverages` 18 (1 garder, 1 changer, 16 retirer) ;
`Allows` 15 (15 retirer) ; `IsRelatedTo` 6 (6 retirer) ; `Opposes` 1 (1 retirer). Par place : entre
**frères**, 29 liens — 1 gardé, 28 retirés ; **hors hiérarchie**, 11 liens — 1 changé, 10 retirés.

La part de liens gardés de cette tranche (2,5 %) est la plus basse de tous les pilotes : les huit qui
l’ont précédée gardaient de 13 % (Obstruction) à 60 % (Abus de langage) des liens de leur tranche. La
tranche ne porte presque que des flèches d’**effet à effet**, que la grille ne sait pas écrire (§6.4 B).

### 6.2 Les 38 retraits se répartissent en cinq causes

- **Cinq liaisons unissent deux positions d’un même sophisme** (17, 21, 26, 34, 39) : deux copies
  mot pour mot (26, 39) et trois quasi-doublons (17, 21, 34). **Grain nommé : confluence** (§6.4 A).
- **Trois flèches sont à l’envers** (03, 19, 28) : la cible emploie la source, le lien écrit l’inverse.
- **Un lien est une opposition qui n’en est pas une** (14) : les deux positions se tiennent ensemble.
- **Quatre liens unissent deux frères par une relation d’instance** (04, 08, 10 et 12) : la relation
  honnête serait `est apparenté à`, que la règle #1247 interdit entre frères.
- **Les vingt-cinq autres** n’énoncent aucun verbe avec leur raison : la définition de la source ne
  nomme pas la caractéristique de sa cible, la réciproque de `permet` n’est pas fausse, et les
  verbes de ressemblance sont interdits ou sans objet.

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

**Mesuré** sur `master` `d9647bfc`, requête `C-HIE` de la commande du §2 — les mêmes chiffres que le
§6.3 des huit pilotes précédents : la couche est identique depuis `0a24a16b`. Par famille d’origine
(liens entre frères / liens sortants) : 1 : 28/64 ; 2 : 78/134 ; 3 : 29/55 ; 4 : 16/29 ; 5 : 17/30 ;
**6 : 126/210** ; 7 : 20/46.

La mesure de couche dit le **poids**, pas le verdict : la famille « Tricherie » (126 liens entre frères
sur 210) se lit sous-famille par sous-famille ; il reste trois morceaux de `6.3` après celui-ci.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Cinq liaisons unissent deux positions d’un même sophisme.** Même titre, définitions identiques
ou quasi identiques (ratio `difflib` / préfiltre Jaccard de trigrammes) : `Effet de vérité illusoire`
(6.3.1.1.2.1.1 / 2.3.1.1.1.8, ratio 0,812, Jaccard 0,544 — le préfiltre de 0,55 du critère du pilote
Influence §6.4 C n’est pas atteint), `Appel à la nouveauté` (6.3.1.1.2.1.3 / 1.2.3.2, ratio 0,825,
Jaccard 0,681), `Effet du lampadaire` (6.3.1.1.2.1.7 / 1.3.1.1.3, ratio 1,000, Jaccard 1,000),
`Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1 / 3.1.1.1.1.2, ratio 0,837, Jaccard
0,648), `Preuve anecdotique` (6.3.1.1.2.3.4 / 1.1.2.1, ratio 1,000, Jaccard 1,000). **Relevé, non
tranché** : la fusion de deux positions est une décision de taxonomie.

**B. La structure du corpus et la grille ne se recouvrent pas.** Sur les 40 liens de la tranche,
**douze** portent une intention que les huit verbes ne savent pas écrire — cinq confluences
(§6.4 A), quatre relations d’instance, trois flèches à l’envers (§6.4 C) — et un treizième est une
opposition qui n’en est pas une (§6.4 D) ; les **vingt-sept** autres n’énoncent aucun verbe avec
leur raison, et deux d’entre eux seulement subsistent (le lien 29, changé de verbe, le lien 40,
gardé). La tranche est faite de flèches d’effet à effet, et l’intention du corpus y est presque
toujours l’**instance**
(l’effet de leurre est un effet de contraste) ou la **composante causale** (l’irradiation est un
biais d’attention ; la règle du pic et de la fin explique la négligence de la durée). Ni l’une ni
l’autre ne s’écrit avec l’un des huit verbes : `est apparenté à` — le seul qui porte le résidu — est
interdit entre frères (règle #1247), et `exploite` exige une clause de levier que les définitions
d’effet n’ont pas. **Constat, pas verdict** : la structure (un effet et son genre sous le même
parent) est peut-être ce qu’il faut corriger, plutôt que les flèches.

**C. Trois flèches sont à l’envers** (03, 19, 28) : le lien écrit « la source produit la cible » là
où la cible produit la source. Le premier pilote a nommé « inverser le sens » comme un septième
verdict que la grille ne couvre pas ; ces trois liens sont donc retirés, la direction juste étant
nommée dans la raison de chacun.

**D. Une opposition qui n’en est pas une** (14) : distraction et effet test sont complémentaires.
Le §4 du premier pilote et le §6.4 B du pilote Influence relèvent le même point : l’épreuve de
`s’oppose à` (« peut-on tenir les deux à la fois ? ») ne vaut que si la réponse est **non**.

**E. Les quinze `permet` de la tranche ne tiennent pas** : dans aucun cas la définition de la
source ne porte la caractéristique de sa cible, ni ne la rend possible. C’est le premier lot de la
famille « Tricherie » où les `permet` tombent **tous** — les deux `permet` gardés en 6.1 et les quatre
en 6.2 tenaient tous par une clause de rendu que leurs définitions portaient ; ici, aucune source
n’en porte.

### 6.5 Le contrôle des fragments cités

Chaque « … » du §5 est une sous-chaîne **verbatim** de la définition ou du titre de l’une des deux
extrémités du lien, après normalisation (NFC, casse pliée, apostrophes unifiées, blancs réduits).
Le contrôle est rejoué par l’instrument, en confrontant la table des verdicts à la couche :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.1 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01.md
```

Il sort en 1 à la première citation introuvable, ou si le nombre de lignes, le numéro, la source, le
verbe, la cible ou le verdict d’une ligne s’écartent de la couche.

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5 ; aucun jeton déplacé ici. Si les 40 verdicts sont appliqués lors de la
PR CSV unique prévue par l’ordre : **38 liens disparaissent**, **1 lien change de colonne** (29 :
`crossLink_Leverages` → `crossLink_IsRelatedTo`) ; **aucun ne change de source ni de cible**. La
tranche `6.3.1.1` passe de **40 à 2 liens sortants** : 1 `exploite`, 1 `est apparenté à`. La couche
passe de **568 à 531** liens : `PredatesOn` 31 → 31, `Denounces` 9 → 9, `Leverages` 314 → 298,
`Allows` 60 → 45, `Opposes` 25 → 24, `Inverts` 41 → 41, `Mirrors` 1 → 1, `IsRelatedTo` 87 → 82.

La famille « Tricherie » ne passe pas de 210 à 188 liens sortants sur la seule lecture de cette
tranche : les trois autres tranches de `6.3` (`6.3.1.2`, 41 liens ; `6.3.2`, 26 ; `6.3.3`, 24) ne
sont pas lues ici. Toute projection sur la famille entière est **supposée**, non mesurée.

Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales
et de l’OWL, et la relecture des tests de couche (`CrossLinkArrowCountTests`,
`CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n’établit pas

- **Les trois autres tranches de `6.3`** : ni `6.3.1.2`, ni `6.3.2`, ni `6.3.3` ne sont lues ici.
- **La décision de taxonomie** : la fusion des positions quasi identiques (§6.4 A) n’appartient pas à
  ce dossier.
- **La structure** : le constat du §6.4 B (des effets et leur genre sous le même parent) n’est pas
  une proposition de correction — la refonte de la taxonomie est un autre grain.
- **Les traductions** : les huit colonnes de langue ne sont pas lues ; la couche de liens est
  monolingue.
- **L’effet de la suppression sur le rendu** : aucune carte mentale n’est régénérée, aucun test de
  couche n’est rejoué ici.

*po-2024*
