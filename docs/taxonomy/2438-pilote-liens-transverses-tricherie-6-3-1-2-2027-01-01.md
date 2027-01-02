# #2438 — pilote de requalification des liens transverses : la tranche `6.3.1.2` de la famille « Tricherie »

- **Issue** : #2438 (pilotage des liens transverses), pool #458 point 9 (ordre po-2024)
- **Lane** : po-2024
- **Date** : 2027-01-01
- **Base** : `master` `d9647bfc` (blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`)
- **Statut** : lecture seule — aucune cellule du CSV n’est modifiée par ce dossier

---

## 1. Ce que ce pilote fait, et ce qu’il ne fait pas

**Il fait** : il lit les **41 liens transverses sortants** dont la source est dans la tranche `6.3.1.2`
de la famille « Tricherie » (racine 6), et rend un verdict argumenté pour chacun, sur la grille des huit
verbes (§3). Les 41 verdicts sont dans le §5 ; les rencontres à valider par la contre-lecture sont
dans le §4 ; les constats hors verdict sont dans le §6.4.

**Il ne fait pas** :

- il ne modifie **aucune** cellule du CSV — la PR d’application, une seule pour toute la famille, est
  un autre grain ;
- il ne tranche **aucune** question de taxonomie (faut-il fusionner deux positions quasi identiques ?),
  il les relève ;
- il ne rejoue **pas** les passes en navigateur ni la régénération : il ne parle que de la couche de
  liens, qui est monolingue.

La tranche `6.3.1.2` est la deuxième des **quatre** en lesquelles la sous-famille `6.3` (131 liens) est
découpée, pour tenir la taille d’un dossier lisible : `6.3.1.1` (40 liens, #2858), `6.3.1.2`
(41 liens, ici), `6.3.2` (26, #2860), `6.3.3` (24, #2861). Les tranches `6.3.1.1`, `6.3.2` et `6.3.3` ne
sont pas lues ici ; l’effet des six tables réunies est mesuré au §7.

---

## 2. Le corpus mesuré

**Mesuré** sur `master` `d9647bfc` : blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`, sha256
`2a4ebc6da3ccafb23130302aa47611218c39f9cf6533d8280ed316e1a788f230`, 4 192 289 octets — 1 408 nœuds,
175 cartes, 568 liens transverses.

La tranche :

| mesure | valeur |
|---|---:|
| liens sortants | 41 |
| sources distinctes | 35 |
| cibles distinctes | 33 |
| liens internes à la famille « Tricherie » | 29 |
| entre **frères** | 29 |
| hors hiérarchie | 12 |
| liens sous un verbe **dirigé** (`précède`, `dénonce`, `exploite`, `permet`) | 31 |
| liens sous un verbe **symétrique** (`s’oppose à`, `inverse`, `reflète`, `est apparenté à`) | 10 |
| nœuds touchés (sources + cibles) | 54 |

Par verbe : `Leverages` 24, `Allows` 7, `IsRelatedTo` 6, `Inverts` 4.

Découpage interne, mesuré : `6.3.1.2` porte 41 liens, dont **1** dont la source est le nœud
`6.3.1.2` lui-même ; `6.3.1.2.1` 10 (`6.3.1.2.1.1` 6, `6.3.1.2.1.2` 4) ; `6.3.1.2.2` 18 (2 liens
dont la source est le nœud lui-même, `6.3.1.2.2.1` 5, `6.3.1.2.2.2` 8, `6.3.1.2.2.3` 3) ;
`6.3.1.2.3` 12 (`6.3.1.2.3.1` 5, `6.3.1.2.3.2` 6, `6.3.1.2.3.3` 1).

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
    --family Tricherie --prefix 6.3.1.2
```

Le contrôle des fragments cités est le même outil, en mode contrôle (§6.5) :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.2 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01.md
```

La mesure de similitude des définitions (quasi-doublons et copies) est le même instrument, en mode
`--quasi-doublons` :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.2 --quasi-doublons
```

Le relevé des **copies de définition** — les nœuds du périmètre dont la définition est identique à
celle d’un autre nœud, jumeau du périmètre ou hors périmètre (ici, les quatre jumeaux relevés sont
hors périmètre — mesuré), et le verbe qui unit les deux, s’il y en a un — est le même instrument,
en mode `--copies` :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.2 --copies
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
| permet | « La source **ouvre la possibilité** de la cible : une fois le geste de la source fait, la cible devient disponible. L’épreuve : la réciproque doit être fausse (la cible peut se produire sans la source). Ce que le verbe ne dit pas : une simple coexistence, ni une identité. » |
| s’oppose à | « L’épreuve : peut-on tenir les deux à la fois ? » |
| inverse | « La source et la cible sont **le même défaut à polarité opposée sur un axe unique**. L’épreuve : nommer l’axe, puis montrer que chaque terme en occupe le pôle opposé. » |
| reflète | « Même schéma inférentiel sous une autre surface » ; « L’épreuve : écrire le schéma commun et montrer la substitution. » |
| est apparenté à | « Résidu honnête : **même famille de mécanisme, sans relation plus précise** » ; « L’épreuve : lequel des sept autres verbes peut être énoncé **avec sa raison** ? Si un seul le peut, c’est lui qu’il faut écrire. » |

Trois interdits sont repris sans être rappelés à chaque ligne :

- **règle #1247** : `reflète` et `est apparenté à` sont **interdits entre frères** (le parent encode
  déjà la proximité) ; `est apparenté à` est en outre interdit quand les deux nœuds portent le **même
  nom** — c’est un doublon, pas une parenté ;
- **décision du 27/12** (pilote « Insuffisance » §4.5) : « `exploite` demande un **moyen et une fin
  distincts**. On doit pouvoir écrire « la source se sert de [la cible] pour… », la cible se
  décrivant sans décrire la source, et la suite de la phrase disant autre chose que la cible. Si la
  source **est une façon de faire** la cible, le verbe est `est apparenté à`. » ;
- **règle du 06/12** : `reflète` exige une substitution qui **conserve la forme de l’erreur** — « le
  particulier n’est pas substituable au générique ».

---

## 4. Rencontres — cinq points à valider par la contre-lecture

1. **Les deux verdicts `garder` les plus contestables** : le lien 05 (`Fausses obligations` `permet`
   → `Piège de gratitude`) et le lien 40 (`Argument du changement` `exploite` → `Conditionnement
   social`). Pour le 05, la clause « imposant des attentes irréalistes à vous-même ou aux autres »
   nomme-t-elle la caractéristique de la cible (« vous pensez que vous devriez être plus reconnaissant
   dans votre situation actuelle ») ? Pour le 40, « en vous appuyant typiquement le contrôle social »
   est-il le levier nommé (« en vous appuyant sur ses normes, ses rôles ou ses attentes sociales ») et
   « pour répondre à vos besoins et désirs » la fin distincte ? **Les deux lectures sont possibles ;
   la contre-lecture est attendue sur elles.**
2. **Les trois changements de verbe** (17, 33, 34) : dans les trois cas, la source **est une façon de
   faire** la cible, ce que la décision du 27/12 fait passer à `est apparenté à` — la relation est
   une instance, pas un levier. Le lien 17 (`Généralisation abusive` → `Argument bâclé`) est le plus
   discutable des trois : la définition de la cible — « à partir d’impressions ou d’anecdotes, sans
   preuve solide » — ne nomme ni les impressions ni les anecdotes ; c’est « sans preuve solide » qui
   répond à « une généralisation qui n’est pas valide dans cette situation ». **Les trois liens
   tombent hors hiérarchie**, où `est apparenté à` est permis.
3. **La paire 05 / 07 est une seule relation écrite deux fois** : `Fausses obligations` `permet` →
   `Piège de gratitude` (05) et `Piège de gratitude` `exploite` → `Fausses obligations` (07).
   Le lien 05 est gardé et le 07 est retiré : le 07 dit l’inverse de ce qui se passe — ce sont les
   déclarations impératives qui rendent possible la culpabilité de la dette, pas l’inverse. **Faut-il
   garder les deux liens en miroir, ou n’en garder qu’un ?**
4. **Les quatre liens `inverse`** (35, 36, 38, 39) tiennent tous : l’axe est « **le destinataire de
   l’imputation** », et les pôles sont « l’autre » (renvoyer la balle, blâmer la
   victime) contre « soi » (autoflagellation). Le lien 39 (`Personnalisation` `inverse` →
   `Projection psychologique`) est le plus fragile des quatre : les deux positions paraissent
   porter la même idée — la responsabilité ne vous appartient pas — et ne diffèrent que par le
   **receveur** de l’imputation (l’événement, l’adversaire). **L’axe est-il un axe unique ?**
5. **Les quatre liens de la famille « événement futur »** (21, 22, 23, 24) unissent trois positions
   (`Constructions erronnées`, `Focalisme`, `Biais d’impact`, `Biais de projection affective`) sans
   qu’aucun verbe ne s’énonce : le rapport est de **composante causale** ou d’**instance**, non de
   production. **Constat, pas verdict** (§6.4 B).

---

## 5. Les 41 verdicts

| # | source | verbe | cible | verdict | raison |
|---|---|---|---|---|---|
| 01 | Biais émotionnels (6.3.1.2) | `Leverages` | Biais d’attention (6.3.1.1) | **retirer** | « Votre jugement et votre raisonnement sont influencés par vos émotions. » ne se sert pas de « Vous accordez plus d’attention à certains types d’informations en fonction de vos intérêts ou de votre état émotionnel. » comme d’un levier : retirer la cible ne prive pas la source de son mécanisme. La relation est une instance — le biais émotionnel est un cas du biais d’attention — et les deux nœuds sont **frères** (6.3.1.1 et 6.3.1.2 sous le même parent), où `est apparenté à` est interdit (règle #1247). |
| 02 | Psychologie inversée (6.3.1.2.1.1.1.1) | `Leverages` | Appel à la liberté (2.3.2.2.1.2.5) | **retirer** | « Vous faites le contraire de ce qu’on vous demande, en pensant que c’est ce que l’autre personne veut vraiment. » ne nomme ni le rappel de la liberté de choix ni l’incitation à accepter : la cible « Vous rappelez à votre interlocuteur sa liberté de choix pour l’inciter à accepter votre proposition. » se décrit sans la source, et la source ne sert pas de la cible. Aucun verbe ne s’énonce avec sa raison. |
| 03 | Sophisme d’une masse fixe de travail (6.3.1.2.1.1.1.3.1) | `IsRelatedTo` | Réductionnisme causal (4.1.3.1) | **garder** | hors hiérarchie ; « Vous assumez à tort que la quantité de travail disponible dans une économie est fixe, ignorant le potentiel de création d’emplois. » est une application du réductionnisme causal : attribuer l’emploi à une quantité fixe en négligeant un facteur est attribuer une cause de façon trop simpliste. La source **est une façon de faire** la cible, sans levier ni fin distincte — `est apparenté à` est le résidu exact (décision du 27/12), et il est permis ici. |
| 04 | Disqualification du positif (6.3.1.2.1.1.2.1.1) | `Leverages` | Amplification et minimisation (6.3.1.2.1.1.2.1.2) | **retirer** | « Vous rejetez les expériences positives en affirmant qu’elles ne comptent pas. » est un cas de « Vous exagérez l’importance des problèmes ou minimisez l’importance de vos réussites. » — la relation est une instance, pas un levier : retirer la cible ne prive pas la source de son mécanisme. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 05 | Fausses obligations (6.3.1.2.1.1.2.2) | `Allows` | Piège de gratitude (6.3.1.2.1.1.2.3) | **garder** | « Vous utilisez des déclarations impératives comme « doit » ou « ne doit pas », imposant des attentes irréalistes à vous-même ou aux autres. » rend possible « Vous vous sentez coupable ou frustré parce que vous pensez que vous devriez être plus reconnaissant dans votre situation actuelle » (première proposition de la cible) : la clause « imposant des attentes irréalistes à vous-même » porte la caractéristique de la cible, le mot « doit » rejoignant « devriez ». La réciproque est fausse — le piège de gratitude peut se produire sans déclarations impératives. **Lecture fragile** (rencontre 1). |
| 06 | Piège de gratitude (6.3.1.2.1.1.2.3) | `IsRelatedTo` | Piège de gratitude (2.3.2.2.1.2.7) | **retirer** | même titre, définition **identique mot pour mot** (ratio `difflib` 1,000) : « Vous vous sentez coupable ou frustré parce que vous pensez que vous devriez être plus reconnaissant dans votre situation actuelle, ou vous utilisez ce sentiment d’autrui pour asseoir votre contrôle. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 07 | Piège de gratitude (6.3.1.2.1.1.2.3) | `Leverages` | Fausses obligations (6.3.1.2.1.1.2.2) | **retirer** | la flèche est à l’envers : « Vous vous sentez coupable ou frustré parce que vous pensez que vous devriez être plus reconnaissant dans votre situation actuelle » ne se sert pas de « Vous utilisez des déclarations impératives comme « doit » ou « ne doit pas », imposant des attentes irréalistes à vous-même ou aux autres. » comme d’un levier ; c’est l’inverse qui se passe, et le lien 05 l’écrit dans ce sens. |
| 08 | Biais d’optimisme (6.3.1.2.1.2.1) | `Leverages` | Supériorité illusoire (6.3.1.2.1.2.2) | **retirer** | « Vous croyez être moins exposé que les autres aux événements négatifs. » ne nomme rien de « Vous surestimez vos propres qualités et capacités par rapport à celles des autres. » : l’exposition aux événements négatifs et les qualités surestimées sont deux caractéristiques distinctes, et retirer la cible ne prive pas la source de son mécanisme. Aucun verbe ne s’énonce avec sa raison. |
| 09 | Biais d’optimisme (6.3.1.2.1.2.1) | `Leverages` | Excès de confiance (6.3.1.2.1.2.3) | **retirer** | « Vous croyez être moins exposé que les autres aux événements négatifs. » ne se sert pas de « Vous avez une confiance excessive dans la justesse de vos croyances ou de vos prédictions. » comme d’un levier, et sa fin (« aux événements négatifs ») n’est pas la fin de la cible. La relation est une instance entre **frères** : `est apparenté à` y est interdit (règle #1247). |
| 10 | Cynisme naïf (6.3.1.2.1.2.2.2) | `Leverages` | Angle mort du biais (6.3.1.2.1.2.2.1) | **retirer** | « Vous supposez que les autres sont plus égoïstes et manipulateurs que vous. » est un cas de « Vous êtes moins conscient de vos propres biais que de ceux des autres. » — la relation est une instance, pas un levier. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 11 | Effet du tiers (6.3.1.2.1.2.2.4) | `Leverages` | Angle mort du biais (6.3.1.2.1.2.2.1) | **retirer** | « Vous pensez que les messages médiatiques affectent les autres plus qu’ils ne vous affectent. » est un cas de « Vous êtes moins conscient de vos propres biais que de ceux des autres. » — instance, pas levier. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 12 | Raisonnement émotionnel (6.3.1.2.2) | `IsRelatedTo` | Raisonnement émotionnel (1.1.2.3.2) | **retirer** | même titre, définition **identique mot pour mot** (ratio `difflib` 1,000) : « Vous considérez que quelque chose est vrai parce que vous le ressentez fortement, même en l’absence de preuve. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 13 | Raisonnement émotionnel (6.3.1.2.2) | `Leverages` | Effet de valence (6.3.1.2.1) | **retirer** | « Vous considérez que quelque chose est vrai parce que vous le ressentez fortement, même en l’absence de preuve. » ne nomme pas « La valence positive ou négative de vos émotions rend votre jugement excessivement optimiste ou pessimiste. » : la conviction fondée sur une émotion forte et le jugement excessivement optimiste sont deux mécanismes distincts. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 14 | Biais du risque zéro (6.3.1.2.2.1.1) | `Leverages` | Biais de négligence de la probabilité (6.3.1.2.2.1.5) | **retirer** | « Vous préférez éliminer un petit risque complètement plutôt que de réduire un plus grand risque. » ne se sert pas de « Vous ignorez ou minimisez la probabilité d’événements dans vos évaluations et prises de décision. » comme d’un levier : traiter un petit risque comme entier n’est pas ignorer sa probabilité, c’est l’inverse. Aucun verbe ne s’énonce avec sa raison. |
| 15 | Effet de pseudo-certitude (6.3.1.2.2.1.2) | `Leverages` | Biais de négligence de la probabilité (6.3.1.2.2.1.5) | **retirer** | « Vous considérez un résultat comme certain alors qu’il reste incertain dans une décision à plusieurs étapes. » ne se sert pas de « Vous ignorez ou minimisez la probabilité d’événements » comme d’un levier : la source est une surestimation de la certitude, la cible une abstention de la probabilité. La relation est une instance entre **frères** : `est apparenté à` y est interdit (règle #1247). |
| 16 | Généralisation abusive (6.3.1.2.2.1.3) | `IsRelatedTo` | Conclusion hâtive (4.3.1) | **garder** | hors hiérarchie ; « Vous faites une généralisation qui n’est pas valide dans cette situation. » est un cas de « Vous tirez des conclusions trop vite, sans disposer de suffisamment de preuves. » — la source **est une façon de faire** la cible, sans levier ni fin distincte (décision du 27/12) ; `est apparenté à` est le résidu exact et il est permis ici. |
| 17 | Généralisation abusive (6.3.1.2.2.1.3) | `Leverages` | Argument bâclé (1.1) | **changer le verbe** | hors hiérarchie ; la source **est une façon de faire** la cible — une généralisation qui n’est pas valide dans cette situation est un argument construit sans preuve solide — donc pas un moyen au service d’une fin distincte : l’épreuve du 27/12 écarte `exploite` et `est apparenté à` est le résidu exact. **Verdict fragile** (rencontre 2). |
| 18 | Biais de négligence de la probabilité (6.3.1.2.2.1.5) | `Allows` | Biais du risque zéro (6.3.1.2.2.1.1) | **retirer** | « Vous ignorez ou minimisez la probabilité d’événements dans vos évaluations et prises de décision. » n’ouvre pas la possibilité de « Vous préférez éliminer un petit risque complètement plutôt que de réduire un plus grand risque. » : ignorer une probabilité ne rend pas disponible une préférence entre deux risques, qui est un arbitrage de probabilité. La réciproque (lien 14) ne passe pas non plus. |
| 19 | Conclusion hâtive (6.3.1.2.2.2.1) | `IsRelatedTo` | Argument bâclé (1.1) | **garder** | hors hiérarchie ; « Vous tirez des conclusions trop vite, sans disposer de preuves suffisantes. » est un cas de « Vous construisez un argument à partir d’impressions ou d’anecdotes, sans preuve solide. » : la source **est une façon de faire** la cible, sans levier ni fin distincte (décision du 27/12) ; `est apparenté à` est le résidu exact et il est permis ici. |
| 20 | Conclusion hâtive (6.3.1.2.2.2.1) | `IsRelatedTo` | Conclusion hâtive (4.3.1) | **retirer** | même titre, définition quasi identique (ratio `difflib` 0,818, Jaccard 0,846) : « Vous tirez des conclusions trop vite, sans disposer de preuves suffisantes. » et « Vous tirez des conclusions trop vite, sans disposer de suffisamment de preuves. » — le lien unit deux positions d’un même sophisme. Grain nommé : confluence (§6.4 A). |
| 21 | Effet d’attente (6.3.1.2.2.2.2) | `Leverages` | Constructions erronnées (6.3.1.2.2.2.3) | **retirer** | « Vos attentes préalables modifient la façon dont vous vivez réellement l’événement. » ne se sert pas de « Vous construisez une représentation imparfaite d’un événement futur, menant à des prédictions inexactes. » comme d’un levier : la fin de la source (l’événement vécu) n’est pas la fin de la cible, et le rapport est de composante causale. Aucun verbe ne s’énonce avec sa raison. |
| 22 | Focalisme (6.3.1.2.2.2.3.1) | `Allows` | Biais d’impact (6.3.1.2.2.2.3.3) | **retirer** | « Vous vous concentrez trop sur certains aspects d’un événement futur, en ignorant d’autres facteurs importants. » ne nomme pas la caractéristique de « Vous surestimez l’impact émotionnel des événements futurs, tant en intensité qu’en durée. » : la source ne parle ni d’impact ni d’émotion. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 23 | Biais de projection affective (6.3.1.2.2.2.3.2) | `Leverages` | Focalisme (6.3.1.2.2.2.3.1) | **retirer** | « Vous prétez à tort vos émotions et préférences actuelles à des évènements futurs. » est un cas de « Vous vous concentrez trop sur certains aspects d’un événement futur, en ignorant d’autres facteurs importants. » — instance, pas levier : retirer la cible ne prive pas la source de son mécanisme. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 24 | Biais d’impact (6.3.1.2.2.2.3.3) | `Leverages` | Focalisme (6.3.1.2.2.2.3.1) | **retirer** | « Vous surestimez l’impact émotionnel des événements futurs, tant en intensité qu’en durée. » est un cas de « Vous vous concentrez trop sur certains aspects d’un événement futur, en ignorant d’autres facteurs importants. » — instance, pas levier. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 25 | Passéisme (6.3.1.2.2.2.4.2) | `Allows` | Déclinisme (6.3.1.2.2.2.4.3) | **retirer** | « Vous vous souvenez du passé de manière plus positive qu’il ne l’était en réalité. » n’ouvre pas la possibilité de « Vous croyez que la société ou le monde se détériore constamment. » : la source ne nomme ni la société ni la croyance en la dégradation. Le rapport est de composante causale, non de production ; aucun verbe ne s’énonce avec sa raison. |
| 26 | Déclinisme (6.3.1.2.2.2.4.3) | `Leverages` | Passéisme (6.3.1.2.2.2.4.2) | **retirer** | « Vous croyez que la société ou le monde se détériore constamment. » ne se sert pas de « Vous vous souvenez du passé de manière plus positive qu’il ne l’était en réalité. » comme d’un levier : la croyance en la dégradation ne se déduit pas du souvenir, et la fin de la source n’est pas celle de la cible. Aucun verbe ne s’énonce avec sa raison. |
| 27 | Biais du statu quo (6.3.1.2.2.3.1) | `Leverages` | Biais d’omission (6.3.1.2.2.3.3) | **retirer** | « Vous avez tendance à préférer le maintien de l’état actuel des choses, même lorsque de meilleures options existent. » ne se sert pas de « Vous jugez les actions négatives comme étant plus graves que les inactions équivalentes. » comme d’un levier : la fin de la source (maintenir l’état actuel) n’est pas la fin de la cible, et retirer la cible ne prive pas la source de son mécanisme. Aucun verbe ne s’énonce avec sa raison. |
| 28 | Réactance (6.3.1.2.2.3.2) | `Allows` | Appel à la liberté (2.3.2.2.1.2.5) | **retirer** | « Vous résistez à faire ce qui vous est dit de faire, pour préserver votre liberté de choix. » ne nomme pas le mécanisme de « Vous rappelez à votre interlocuteur sa liberté de choix pour l’inciter à accepter votre proposition. » : la source préserve **sa** liberté, la cible rappelle **celle de l’interlocuteur** pour le faire accepter. Aucun verbe ne s’énonce avec sa raison. **Lecture proche** (rencontre 1). |
| 29 | Biais d’omission (6.3.1.2.2.3.3) | `Allows` | Biais du statu quo (6.3.1.2.2.3.1) | **retirer** | « Vous jugez les actions négatives comme étant plus graves que les inactions équivalentes. » n’ouvre pas la possibilité de « Vous avez tendance à préférer le maintien de l’état actuel des choses, même lorsque de meilleures options existent. » : la source ne nomme ni le maintien de l’état ni les options meilleures. La réciproque (lien 27) ne passe pas non plus. |
| 30 | Biais des coûts irrécupérables (6.3.1.2.3.1.1.3) | `Leverages` | Effet IKEA (6.3.1.2.3.1.1.2) | **retirer** | « Vous continuez une action inutile car vous avez déjà investi du temps, de l’argent ou des efforts. » est un cas de « Vous valorisez plus les choses dans lesquelles vous avez investi du temps et de l’effort. » — la relation est une instance, pas un levier : les deux positions portent le même mécanisme, l’investissement passé augmentant la valeur perçue. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 31 | Effet de disposition (6.3.1.2.3.1.1.4) | `Leverages` | Biais des coûts irrécupérables (6.3.1.2.3.1.1.3) | **retirer** | « Vous avez tendance à vendre des actifs gagnants trop tôt et à conserver des actifs perdants trop longtemps. » est un cas de « Vous continuez une action inutile car vous avez déjà investi du temps, de l’argent ou des efforts. » — instance, pas levier. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 32 | Effet autruche (6.3.1.2.3.1.3.1) | `Allows` | Biais de normalité (6.3.1.2.3.1.3.2) | **retirer** | « Vous évitez les informations négatives ou menaçantes. » n’ouvre pas la possibilité de « Vous sous-estimez la probabilité d’événements négatifs si ceux-ci ne se sont pas produits récemment. » : la source ne nomme ni la probabilité ni le passé récent, et le rapport est de composante causale. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |
| 33 | Biais de normalité (6.3.1.2.3.1.3.2) | `Leverages` | Oubli de la fréquence de base (3.2.2.2.1) | **changer le verbe** | hors hiérarchie ; la source **est une façon de faire** la cible : « Vous sous-estimez la probabilité d’événements négatifs si ceux-ci ne se sont pas produits récemment. » est ignorer les statistiques de départ dans le calcul des probabilités. Ce n’est donc pas un moyen au service d’une fin distincte : l’épreuve du 27/12 écarte `exploite` et `est apparenté à` est le résidu exact. **Verdict fragile** (rencontre 2). |
| 34 | Hypocrisie morale (6.3.1.2.3.1.4) | `Leverages` | Contradiction interne (4.3.2.2) | **changer le verbe** | hors hiérarchie ; ce n’est **pas** une instance : « Vous vous autorisez à agir de manière contraire à vos principes ou valeurs après avoir accompli un acte positif ou moral. » porte sur une **conduite**, « Votre argumentation comporte des éléments qui se contredisent entre eux. » sur une **argumentation**. Le mécanisme est le même — se contredire — sans relation plus précise : c’est le résidu honnête, `est apparenté à`, permis ici ; l’épreuve du 27/12 écarte `exploite` pour la même raison que sur les lignes 17 et 33. **Verdict fragile** (rencontre 2). |
| 35 | Renvoyer la balle (6.3.1.2.3.2.1.1) | `Inverts` | Autoflagellation (6.3.1.2.3.2.1.3) | **garder** | l’axe est **le destinataire de l’imputation** : « Vous attribuez à une autre personne ou groupe une responsabilité qui est en réalité la vôtre. » occupe le pôle *l’autre*, « Vous vous accusez vous-même pour un malheur duquel vous n’êtes pas responsable. » le pôle *soi* — inversion sur un axe unique. |
| 36 | Blâmer la victime (6.3.1.2.3.2.1.2) | `Inverts` | Autoflagellation (6.3.1.2.3.2.1.3) | **garder** | même axe, autre occupant du pôle *l’autre* : « Votre argument vise à rendre la victime responsable d’avoir subi un préjudice. » contre « Vous vous accusez vous-même pour un malheur duquel vous n’êtes pas responsable. » — inversion sur un axe unique. |
| 37 | Blâmer la victime (6.3.1.2.3.2.1.2) | `Leverages` | Renvoyer la balle (6.3.1.2.3.2.1.1) | **retirer** | « Votre argument vise à rendre la victime responsable d’avoir subi un préjudice. » et « Vous attribuez à une autre personne ou groupe une responsabilité qui est en réalité la vôtre. » occupent le **même pôle** de l’axe de la responsabilité imputée : la source ne se sert pas de la cible comme d’un levier, et l’inversion ne peut pas se dire non plus. Aucun verbe ne s’énonce avec sa raison. |
| 38 | Autoflagellation (6.3.1.2.3.2.1.3) | `Inverts` | Renvoyer la balle (6.3.1.2.3.2.1.1) | **garder** | réciproque du lien 35, même axe et mêmes pôles inversés : « Vous vous accusez vous-même pour un malheur duquel vous n’êtes pas responsable. » (pôle *soi*) contre « Vous attribuez à une autre personne ou groupe une responsabilité qui est en réalité la vôtre. » (pôle *l’autre*). |
| 39 | Personnalisation (6.3.1.2.3.2.2) | `Inverts` | Projection psychologique (6.3.1.2.3.2.1) | **garder** | l’axe est **le destinataire de l’imputation** : « Vous attribuez une responsabilité personnelle, y compris l’éloge ou le blâme qui en résulte, à des événements sur lesquels vous avez peu ou pas de contrôle. » met la charge sur soi, « Vous attribuez vos propres défauts à votre adversaire afin de détourner l’attention de vos erreurs. » la met sur l’adversaire — inversion sur un axe unique. **Lecture fragile** (rencontre 4). |
| 40 | Argument du changement (6.3.1.2.3.2.2.1) | `Leverages` | Conditionnement social (2.3.2.4) | **garder** | hors hiérarchie ; c’est l’épreuve du **27/12** qui passe — moyen et fin distincts : « Vous vous attendez à ce que les autres changent pour répondre à vos besoins et désirs, en vous appuyant typiquement le contrôle social. » — le levier est « en vous appuyant typiquement le contrôle social », la fin distincte est « répondre à vos besoins et désirs », et « Vous influencez un groupe en vous appuyant sur ses normes, ses rôles ou ses attentes sociales plutôt que sur des raisons. » se décrit sans décrire la source. L’épreuve du premier pilote (*il ne fonctionne pas sans elle*) **échouerait** ici : « typiquement » rend le levier *habituel*, non nécessaire — retirer le conditionnement social laisse la source intacte. Un moyen et une fin distincts : `exploite` tient. **Lecture fragile** (rencontre 1). |
| 41 | Égotisme (6.3.1.2.3.3) | `Leverages` | Projection mentale (6.3.1.2.3.2) | **retirer** | « Vous avez une vision exagérément positive de vous-même. » est un cas de « Vous considérez que votre manière d’envisager le monde reflète exactement la réalité. » — instance, pas levier : retirer la cible ne prive pas la source de son mécanisme. Les deux nœuds sont **frères** : `est apparenté à` y est interdit (règle #1247). |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 9 | 22,0 % | 03, 05, 16, 19, 35, 36, 38, 39, 40 |
| changer le verbe | 3 | 7,3 % | 17, 33, 34 (→ `est apparenté à`) |
| retirer | 29 | 70,7 % | 01, 02, 04, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 18, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 37, 41 |
| **total** | **41** | **100 %** | |

**Dérivé** de la table du §5. Par verbe d’origine : `Leverages` 24 (1 garder, 3 changer, 20 retirer) ;
`Allows` 7 (1 garder, 6 retirer) ; `IsRelatedTo` 6 (3 garder, 3 retirer) ; `Inverts` 4 (4 garder).
Par place : entre **frères**, 29 liens — 5 gardés (05, 35, 36, 38, 39), 24 retirés ; **hors hiérarchie**,
12 liens — 4 gardés (03, 16, 19, 40), 3 changés (17, 33, 34), 5 retirés (02, 06, 12, 20, 28).

La part de liens gardés (22,0 %) se compare aux cinq autres tranches de la famille, à leurs têtes du
01/01/2027, après les contre-revues de web2 : 6.1 à 31,1 % (14 garder sur 45), 6.2 à 29,4 % (10 sur
34), 6.3.1.1 à 0 % (0 sur 40), 6.3.2 à 19,2 % (5 sur 26), 6.3.3 à 33,3 % (8 sur 24) — 46 garder sur
les 210 liens de la famille (**dérivé** des six tables du §5, les PR #2856 à #2861). La tranche porte
quatre liens `inverse` justes (trois paires de nœuds), un `exploite` qui passe l’épreuve du 27/12,
et cinq liens hors hiérarchie où la source est une façon de faire la cible (03, 16, 19 gardés ; 17 et
33 changés en `est apparenté à`) — ce que la grille sait écrire quand les nœuds ne sont pas frères.

### 6.2 Les 29 retraits se répartissent en cinq causes

- **Trois liaisons unissent deux positions d’un même sophisme** (06, 12, 20) : deux copies mot pour
  mot (06, 12) et un quasi-doublon (20). **Grain nommé : confluence** (§6.4 A).
- **Onze liens unissent deux frères par une relation d’instance** (01, 04, 09, 10, 11, 15, 23, 24, 30,
  31, 41) : la relation voulue est l’instance — un effet et son cas — mais `est apparenté à` est interdit
  entre frères (règle #1247), et aucun autre verbe ne s’énonce. **Lecture**, et non mesure : sur ces
  onze, la qualification d’instance est solide pour six (04, 10, 11, 15, 30, 31) et lâche pour cinq
  (01, 09, 23, 24, 41) — voir §6.4 B.
- **Une flèche est à l’envers** (07) : la cible emploie la source, le lien écrit l’inverse.
- **Trois paires réciproques dont aucun sens ne passe** (14/18, 25/26 et 27/29) : la relation entre
  les deux positions n’est ni production ni instance.
- **Les huit autres** n’énoncent aucun verbe avec leur raison : la définition de la source ne nomme
  pas la caractéristique de sa cible, la réciproque de `permet` n’est pas fausse, et les verbes de
  ressemblance sont interdits ou sans objet.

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
mathématique 26/12, insuffisance 26/12, obstruction 26/12, influence 29/12) et des trois tranches de la
famille déjà lues (6.1, 6.2, `6.3.1.1`).
Une réserve, mesurée par la contre-lecture du 01/01, et une différence de forme relevée par la
contre-lecture du 02/01 (PR #2862) : le tableau de « erreur de raisonnement » est à son §6.2 — son §6.3
est, comme celui du premier pilote (abus de langage, 05/12), celui des verbes symétriques, et n’est pas
comparé ici — et le pilote « insuffisance » porte le même décompte par famille d’origine, mais en deux
séries (les liens sortants, puis les liens entre frères) au lieu des paires ; les tranches de la
famille le portent en paires. La couche est identique depuis `0a24a16b`. Par famille d’origine (liens entre frères /
liens sortants) : 1 : 28/64 ; 2 : 78/134 ; 3 : 29/55 ; 4 : 16/29 ; 5 : 17/30 ; **6 : 126/210** ;
7 : 20/46.

La mesure de couche dit le **poids**, pas le verdict : la famille « Tricherie » (126 liens entre frères
sur 210) se lit sous-famille par sous-famille ; les deux autres morceaux de `6.3` sont déposés
(`6.3.2`, #2860 ; `6.3.3`, #2861).

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Trois liaisons unissent deux positions d’un même sophisme ; la liste de fusion en compte cinq
paires, dont une seule est sans lien.** Même titre, définitions identiques ou quasi identiques (ratio
`difflib` / préfiltre Jaccard de trigrammes) : `Piège de gratitude` (6.3.1.2.1.1.2.3 / 2.3.2.2.1.2.7,
ratio 1,000, Jaccard 1,000), `Raisonnement émotionnel` (6.3.1.2.2 / 1.1.2.3.2, ratio 1,000, Jaccard
1,000), `Conclusion hâtive` (6.3.1.2.2.2.1 / 4.3.1, ratio 0,818, Jaccard 0,846).

Deux **copies exactes** de plus sont dans la tranche. `Projection mentale` (6.3.1.2.3.2 /
1.1.2.3.1) est jointe à son jumeau par **un seul** lien, un `précède` : `1.1.2.3.1` porte
`crossLink_PredatesOn = 6.3.1.2.3.2`. `Avoir toujours raison` (6.3.1.2.3.2.2.2 / 4.1.1.7), elle,
n’est jointe par **aucun lien**, dans aucun sens : aucun de ses deux nœuds ne porte de lien, sortant
ou entrant (**mesuré**).

La liste de fusion du grain de taxonomie compte donc **cinq paires**. **Quatre apparaissent encore
dans un journal de liens** : trois par un lien dont la source est dans la tranche (`est apparenté à` :
06, 12, 20), les deux premières portant de plus le `précède` en sens inverse (Influence n° 98 ;
Insuffisance n° 23) ; la quatrième, `Projection mentale`, par le seul `précède` d’Insuffisance n° 22.
**Une seule est invisible** : `Avoir toujours raison`. Les trois `précède` portent le verdict
`retirer` de leur pilote et les trois liens de la tranche le verdict `retirer` du §5 — verdicts **non
encore joués sur le CSV** : les six liens sont présents dans la couche de `d9647bfc`. Si les verdicts
sont appliqués, les cinq paires disparaissent de tout journal de liens (**dérivé**). **Relevé, non
tranché** : la fusion de deux positions est une décision de taxonomie.

*Mesure.* Le mode `--copies` de l’instrument (§2) liste les quatre paires de copies exactes du
périmètre et le verbe qui unit chaque paire — les quatre jumeaux sont hors périmètre :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.2 --copies
```

| noeud du perimetre | titre | jumeau | titre | meme titre | lien |
|---|---|---|---|---|---|
| `6.3.1.2.1.1.2.3` | Piège de gratitude | `2.3.2.2.1.2.7` | Piège de gratitude | oui | IsRelatedTo, PredatesOn |
| `6.3.1.2.2` | Raisonnement émotionnel | `1.1.2.3.2` | Raisonnement émotionnel | oui | IsRelatedTo, PredatesOn |
| `6.3.1.2.3.2` | Projection mentale | `1.1.2.3.1` | Projection mentale | oui | PredatesOn |
| `6.3.1.2.3.2.2.2` | Avoir toujours raison | `4.1.1.7` | Avoir toujours raison | oui | aucun |

La dernière ligne est la seule paire que la couche ne joint pas ; l’avant-dernière n’est jointe que
par le `précède` du jumeau.

**B. La structure du corpus et la grille ne se recouvrent pas.** Sur les 41 liens de la tranche,
**onze** unissent un effet à une position dont il est le cas, entre frères (§6.2) — la relation
voulue par le corpus est l’instance, que la grille ne peut écrire qu’avec `est apparenté à`, verbe
interdit entre frères (règle #1247).

**Lecture, et non mesure** : sur ces onze, la qualification d’instance est **solide pour six**
(04, 10, 11, 15, 30, 31) et **lâche pour cinq** (01, 09, 23, 24, 41) — 01 met en regard deux
sous-familles de `6.3.1`, 09 met « vous croyez être moins exposé » en regard d’une confiance
excessive, 23 et 24 mettent l’impact émotionnel en regard d’une concentration, 41 met une vision
positive de soi en regard d’une représentation du monde. Le grain de taxonomie ne doit donc pas
hériter d’une liste de onze hyponymes comme d’une mesure : il en reçoit cinq à traiter.

**Constat, pas verdict** : la structure (un effet et son cas sous le même parent) est peut-être
ce qu’il faut corriger, plutôt que les flèches.

**C. Neuf paires portent la relation deux fois, dans les deux sens ; une seule a un sens qui
passe.** Sur les 41 paires de la tranche, la couche en porte **neuf** dont les deux cellules
existent :

| paire | cellules | verdicts |
|---|---|---|
| 01 / son retour | `Leverages` 6.3.1.2 → 6.3.1.1 **et** `Leverages` 6.3.1.1 → 6.3.1.2 | retirer / retirer |
| 05 / 07 | `Allows` / `Leverages` | **garder / retirer** |
| 06 / `précède` | `est apparenté à` / `précède` (Influence n° 98) | retirer / retirer |
| 12 / `précède` | `est apparenté à` / `précède` (Insuffisance n° 23) | retirer / retirer |
| 14 / 18 | `Leverages` / `Allows` | retirer / retirer |
| 22 / 24 | `Allows` / `Leverages` | retirer / retirer |
| 25 / 26 | `Allows` / `Leverages` | retirer / retirer |
| 27 / 29 | `Leverages` / `Allows` | retirer / retirer |
| 35 / 38 | `Inverts` / `Inverts` | garder / garder |

**05/07 est la seule paire dont les deux cellules ne sont pas du même avis** : une seule reste, le
05, dans le sens que la grille justifie. Sept de ces neuf paires ont **les deux cellules**
retirées — 01 et son retour, 06 et son `précède`, 12 et son `précède`, 14/18, 22/24, 25/26, 27/29 —
ce qui est la situation normale et attendue. Les nommer toutes ne change aucun verdict, mais le
grain d’application devra **vérifier, pour chaque retrait, que l’autre cellule de la paire tombe
aussi** (§7).
**Neuf liens entrent dans la tranche depuis l’extérieur, et huit sont déjà jugés.** **Mesuré** sur la
couche de `d9647bfc` : neuf liens dont la source est hors tranche ont leur cible dans la tranche. Huit
sont dans la table d’un pilote fusionné — cinq `retirer`, trois `changer → exploite` :

| pilote | n° | cellule de la couche | cible (dans la tranche) | verdict |
|---|---:|---|---|---|
| erreur mathématique | 01 | `3.1` `précède` → `6.3.1.2.2.1.3` | `Généralisation abusive` | retirer |
| Influence | 63 | `2.3.1.1.2` `précède` → `6.3.1.2.3.1.3.3` | `Validation subjective` | changer → exploite |
| Influence | 69 | `2.3.1.1.5` `précède` → `6.3.1.2.1.1` | `Biais de négativité` | changer → exploite |
| Influence | 97 | `2.3.2.2.1.1.4.1` `précède` → `6.3.1.2.3.1.1.3` | `Biais des coûts irrécupérables` | changer → exploite |
| Influence | 98 | `2.3.2.2.1.2.7` `précède` → `6.3.1.2.1.1.2.3` | `Piège de gratitude` | retirer |
| Insuffisance | 22 | `1.1.2.3.1` `précède` → `6.3.1.2.3.2` | `Projection mentale` | retirer |
| Insuffisance | 23 | `1.1.2.3.2` `précède` → `6.3.1.2.2` | `Raisonnement émotionnel` | retirer |
| Insuffisance | 53 | `1.3.1.2` `précède` → `6.3.1.2.3.1.2.2` | `Biais rétrospectif` | retirer |

Le neuvième est le retour du lien 01 (`6.3.1.1` `exploite` → `6.3.1.2`) : il appartient au dossier de
la tranche `6.3.1.1` (#2858), qui le retire (son n° 01). Les cinq `retirer` tombent avec leur pilote ;
deux sont la réciproque d’un retrait de la tranche (06 et Influence n° 98 ; 12 et Insuffisance n° 23).
**Les trois `changer → exploite` ne tombent pas** : elles quittent `crossLink_PredatesOn` pour
`crossLink_Leverages` et **restent**, sous un autre verbe, sur un nœud de la tranche. Aucune ne forme
de paire réciproque avec un lien de la tranche (**mesuré** : `Validation subjective` et `Biais de
négativité` ne portent aucun lien sortant ; `Biais des coûts irrécupérables` (6.3.1.2.3.1.1.3) n’en
porte qu’un, vers `Effet IKEA` — le lien 30, retiré). Aucun verdict du §5 n’en dépend.

**D. Les sept `permet` de la tranche : un seul tient.** `05` est gardé ; `18`, `22`, `25`, `28`, `29`
et `32` sont retirés, faute pour la source de nommer la caractéristique de sa cible.

C’est la **deuxième** tranche de la famille où les `permet` tombent en nombre, et non la première :
lus dans les six dossiers de tranche, à leurs têtes du 01/01/2027 — 6.1 en porte 6 et en garde **2**
(n° 08, 36 ; #2856) ; 6.2 en porte 4 et en garde **3** (n° 10, 11, 15 ; le 30 y a été retiré sur la
contre-revue du 01/01 — #2857) ; `6.3.1.1` en porte 15 et n’en garde **aucun** (#2858) : ils y tombent
**tous**, et non « presque tous » ; `6.3.2` en porte 6 et n’en garde aucun non plus (cinq retraits,
une inversion de sens — #2860) ; `6.3.3` n’en porte aucun (#2861). Sur la famille, 38 `permet`, dont
6 gardés. Ceux qui tenaient tenaient par une clause de rendu que leurs définitions portaient.

*Mesure.* `python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc --family
Tricherie --prefix <tranche> --format json`, puis comptage des liens de verbe `Allows` ; les
« gardés » sont lus dans le tableau des verdicts de chaque dossier.

**E. Les quatre `inverse` tiennent tous, mais l’axe est le même quatre fois.** `renvoyer la balle`,
`blâmer la victime` et `autoflagellation` occupent trois positions sur un axe unique — le
destinataire de l’imputation — et le corpus en tire **une paire réciproque** (35/38), **une flèche
inverse simple** (36 : `Blâmer la victime` → `Autoflagellation` n’a **aucune** réciproque dans la
couche) et **une flèche entre deux positions du même pôle** (37 : `Blâmer la victime` → `Renvoyer
la balle` ; les deux positions occupent le pôle *l’autre*, comme le dit la ligne 37 elle-même).
Le lien 37 n’est donc pas une flèche « dans le même sens que 35 » : il va d’un occupant du pôle
*l’autre* à un autre occupant du même pôle.

**F. Trois défauts de typographie dans la couche, à traiter au grain d’application du CSV.**
`Argument du changement` (6.3.1.2.3.2.2.1) : « en vous appuyant typiquement **le** contrôle social » —
il manque « sur ». `Biais de projection affective` (6.3.1.2.2.2.3.2) : « Vous **prétez** à tort » — la
forme verbale est fautive : pour « vous prêtez », l’accent circonflexe est remplacé par un accent
aigu. Le titre `Constructions erronnées` (6.3.1.2.2.2.3) : l’orthographe courante est « erronées ».
Les citations du §5 sont **verbatim** : c’est bien la couche qui porte la faute.

**Mesuré** : les trois fautes sont françaises et tiennent en trois cellules — la colonne `desc_fr`
des deux nœuds de définition, `text_fr` pour le titre. **Lu**, non mesuré : les quinze autres cellules
de langue de ces trois nœuds ne montrent rien à corriger en typographie (anglais, espagnol, portugais
et russe lus par la lane, l’anglais aussi par web2 ; arabe, chinois et persan parcourus sans être
jugés). Le grain d’application corrigera ces trois cellules et fera porter la recherche de la faute
sur les huit langues, comme toujours.

*Relevé, non tranché, hors grain* : le titre persan de `Biais de projection affective` (`text_fa` de
6.3.1.2.2.2.3.2) se traduit par « biais de prévision des effets affectifs », non par « biais de
projection affective » — une question de traduction, que ce dossier ne tranche pas.

### 6.5 Le contrôle des fragments cités

Chaque « … » du §5 est une sous-chaîne **verbatim** de la définition ou du titre de l’une des deux
extrémités du lien, après normalisation (NFC, casse pliée, apostrophes unifiées, blancs réduits).
Le contrôle est rejoué par l’instrument, en confrontant la table des verdicts à la tranche :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.1.2 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01.md
```

Il **collecte** les problèmes et les affiche tous (`PROBLEMES (n)`, puis un par ligne) avant de sortir
en 1 ; il sort en 0 quand il n’en trouve aucun — il ne s’arrête pas à la première faute. Ce qu’il
confronte à la tranche, ligne par ligne : le **nombre de lignes, le numéro, la source, le verbe et
la cible** ; le **verdict**, lui, n’est vérifié que **par son vocabulaire** (`garder`, `retirer`,
`changer le verbe`, `inverser le sens` ; la forme `changer → <verbe>` est admise et se compte comme
« changer le verbe »).

**Ce que le contrôle ne lit pas.** Il est **aveugle aux jugements** : transformer un `garder` en
`retirer` le laisse vert — il vérifie le vocabulaire du verdict, pas le bien-fondé de la raison — et
il ne lit pas les mentions de fragilité (« Lecture fragile »). Il est donc **discriminant sur la
fidélité à la couche** (numéro, source, verbe, cible, vocabulaire, fragments, ordre) et **muet sur
les raisons**.

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5 ; aucun jeton déplacé ici. Si les 41 verdicts sont appliqués lors de la
PR CSV unique prévue par l’ordre : **29 liens disparaissent**, **3 liens changent de colonne** (17, 33
et 34 : `crossLink_Leverages` → `crossLink_IsRelatedTo`) ; **aucun ne change de source ni de cible**.
La tranche `6.3.1.2` passe de **41 à 12 liens sortants** : 6 `est apparenté à` (03, 16, 19 gardés,
17, 33, 34 issus des trois changements de verbe), 1 `exploite` (40), 1 `permet` (05) et 4 `inverse`
(35, 36, 38, 39). La couche
passe de **568 à 539** liens : `PredatesOn` 31 → 31, `Denounces` 9 → 9, `Leverages` 314 → 291
(20 retraits et 3 changements de colonne), `Allows` 60 → 54, `Opposes` 25 → 25, `Inverts` 41 → 41,
`Mirrors` 1 → 1, `IsRelatedTo` 87 → 87 (3 retraits et 3 arrivées).

La famille « Tricherie » passe de **210 à 60 liens sortants** si les six tranches sont lues ensemble
— **mesuré**, au 01/01/2027, après les contre-revues de web2 et l’arbitrage de la coordination sur la
forme forte de l’épreuve de `exploite` : l’instrument de plan (#2862,
`tools/2438-p24-215-plan-liens.py`) rejoue sur la couche de `d9647bfc` les six tables du §5 des six
dossiers de tranche (les PR #2856 à #2861) et compte **44 garder, 149 retirer, 16 changer de verbe,
1 inverser le sens** — 166 opérations sur 169 cellules. La couche passe de **568 à 419** liens :
`Leverages` 314 → 207, `Allows` 60 → 29, `IsRelatedTo` 87 → 79, `Opposes` 25 → 23, `Inverts` 41 → 42,
`PredatesOn` 31 → 29, `Denounces` 9 → 9, `Mirrors` 1 → 1. De ces 60 liens, 24 vont à un nœud de la
famille (23 entre frères, 1 à un cousin). Si cette tranche seule est lue, la famille passe à 181
(**dérivé** : 210 − 29).

**Ce que le grain d’application devra vérifier — trois choses, pas deux.**

1. **Les 29 retraits de la tranche.** Elle porte **neuf paires dont les deux cellules existent**
   (§6.4 C) : pour chaque retrait, il faudra s’assurer que l’autre cellule de la paire tombe aussi —
   dans cette tranche ou dans le dossier qui la juge. Sept des neuf tombent entièrement ; 35/38 garde
   ses deux cellules ; 05/07 est la seule paire dont les deux cellules ne sont pas du même avis, le 05
   restant et le 07 tombant. C’est la garantie qu’une paire ne reste pas à moitié liée.
2. **Les cinq cellules déjà jugées `retirer` par les pilotes fusionnés** (§6.4 C : erreur
   mathématique n° 01 ; Influence n° 98 ; Insuffisance n° 22, 23, 53) : elles tombent avec leur pilote.
3. **Les trois cellules déjà jugées `changer → exploite`** (Influence n° 63, 69, 97) : elles **ne
   tombent pas**. Elles changent de colonne et restent, sous un autre verbe, sur un nœud de la
   tranche ; aucune ne forme de paire avec un lien de la tranche.

Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales
et de l’OWL, et la relecture des tests de couche (`CrossLinkArrowCountTests`,
`CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n’établit pas

- **Les trois autres tranches de `6.3`** : ni `6.3.1.1`, ni `6.3.2`, ni `6.3.3` ne sont lues ici.
- **La décision de taxonomie** : la fusion des positions quasi identiques (§6.4 A) n’appartient pas à
  ce dossier.
- **La structure** : le constat du §6.4 B (des effets et leur cas sous le même parent) n’est pas une
  proposition de correction — la refonte de la taxonomie est un autre grain.
- **Les traductions** : les huit colonnes de langue ne sont pas lues ; la couche de liens est
  monolingue.
- **L’effet de la suppression sur le rendu** : aucune carte mentale n’est régénérée, aucun test de
  couche n’est rejoué ici.

*po-2024*
