# #2438 — pilote de requalification des liens transverses : la tranche `6.3.2` de la famille « Tricherie »

- **Issue** : #2438 (pilotage des liens transverses), pool #458 point 9 (ordre po-2024)
- **Lane** : po-2024
- **Date** : 2027-01-01
- **Base** : `master` `d9647bfc` (blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`)
- **Statut** : lecture seule — aucune cellule du CSV n’est modifiée par ce dossier

---

## 1. Ce que ce pilote fait, et ce qu’il ne fait pas

**Il fait** : il lit les **26 liens transverses sortants** dont la source est dans la tranche `6.3.2`
de la famille « Tricherie » (racine 6), et rend un verdict argumenté pour chacun, sur la grille des
huit verbes (§3). Les 26 verdicts sont dans le §5 ; les rencontres à valider par la contre-lecture
sont dans le §4 ; les constats hors verdict sont dans le §6.4.

**Il ne fait pas** :

- il ne modifie **aucune** cellule du CSV — la PR d’application, une seule pour toute la famille, est
  un autre grain ;
- il ne tranche **aucune** question de taxonomie (faut-il fusionner deux positions quasi identiques ?),
  il les relève ;
- il ne rejoue **pas** les passes en navigateur ni la régénération : il ne parle que de la couche de
  liens, qui est monolingue.

La tranche `6.3.2` est la troisième des **quatre** en que la sous-famille `6.3` (131 liens) est
découpée, pour tenir la taille d’un dossier lisible : `6.3.1.1` (40 liens, dossier voisin),
`6.3.1.2` (41 liens, dossier voisin), `6.3.2` (26, ici), `6.3.3` (24). Les tranches `6.3.1.1`,
`6.3.1.2` et `6.3.3` ne sont pas lues ici ; les projections de la famille qui les concernent sont
signalées comme telles (§7).

---

## 2. Le corpus mesuré

**Mesuré** sur `master` `d9647bfc` : blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`, sha256
`2a4ebc6da3ccafb23130302aa47611218c39f9cf6533d8280ed316e1a788f230`, 4 192 289 octets — 1 408 nœuds,
175 cartes, 568 liens transverses.

La tranche :

| mesure | valeur |
|---|---:|
| liens sortants | 26 |
| sources distinctes | 23 |
| cibles distinctes | 21 |
| liens internes à la famille « Tricherie » | 20 |
| entre **frères** | 20 |
| hors hiérarchie | 6 |
| liens sous un verbe **dirigé** (`précède`, `dénonce`, `exploite`, `permet`) | 21 |
| liens sous un verbe **symétrique** (`s’oppose à`, `inverse`, `reflète`, `est apparenté à`) | 5 |
| nœuds touchés (sources + cibles) | 37 |

Par verbe : `Leverages` 15, `Allows` 6, `IsRelatedTo` 3, `Inverts` 1, `Opposes` 1.

Découpage interne, mesuré : `6.3.2` porte 26 liens ; `6.3.2.1` 13 (dont 1 lien dont la source est le
nœud `6.3.2.1` lui-même, `6.3.2.1.1` 7, `6.3.2.1.2` 3, `6.3.2.1.3` 2) ; `6.3.2.2` 9 (dont 1 lien
dont la source est le nœud `6.3.2.2` lui-même, `6.3.2.2.1` 1, `6.3.2.2.2` 7) ; `6.3.2.3` 4 (tous
sous `6.3.2.3.1`).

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
    --family Tricherie --prefix 6.3.2
```

Le contrôle des fragments cités est le même outil, en mode contrôle (§6.5) :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.2 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01.md
```

La mesure de similitude des définitions (quasi-doublons et copies) est le même instrument, en mode
`--quasi-doublons` :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.2 --quasi-doublons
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

1. **Les deux liens gardés sur la même source** (24 et 25, `Biais de groupe` `exploite` → `Biais de
   désirabilité sociale` et `Biais de comparaison sociale`) : le dossier soutient que le désir d’être
   perçu favorablement, ou la comparaison aux autres, sont le **moyen** par lequel la position
   s’extrême en groupe, et que la fin — des positions plus extrêmes — est distincte de la cible. Les
   deux liens sont de la même forme et partagent la même source ; la contre-lecture est attendue sur
   eux ensemble. **Un lien garde, l’autre retiré, serait-il plus juste ?**
2. **Le lien 05** — `Illusion d’agence externe` `inverse` → `Chance morale` : l’axe proposé est
   **à qui l’action est attribuée**, la source au pôle *extérieur* et la cible au pôle *soi*. Mais la
   source parle de *vos propres actions* et la cible de *résultats chanceux* : le même défaut
   d’attribution porte-t-il vraiment sur un axe unique ?
3. **Le lien 06** — `Illusion d’agence externe` `s’oppose à` → `Dispositionalisme` : l’épreuve du
   verbe échoue (on peut tenir les deux à la fois : attribuer ses propres actions à des forces
   extérieures et expliquer un comportement par une disposition interne ne s’excluent pas). Le
   dossier propose donc `inverse` — les deux pôles de l’axe *la cause est-elle dans la personne ou
   dans les circonstances*. **Le passage de `s’oppose à` à `inverse` est-il justifié, ou faut-il
   retirer le lien ?**
4. **Le lien 17** — `Populisme` `exploite` → `Démagogie` : les deux clauses de l’épreuve du 27/12
   tirent en sens inverse. La source **simplifie** les problèmes complexes, donc privilégie les
   passions populaires au détriment de la réflexion — c’est bien « une façon de faire » la cible ;
   mais la source nomme aussi une fin propre (« mobiliser la population contre une élite perçue
   comme corrompue »), qui n’est pas celle de la cible (« obtenir du soutien »). **Moyen et fin
   distincts, ou genre ?**
5. **Le lien 12** — `Sophisme de régression` `est apparenté à` → `Sophisme de régression` : les deux
   nœuds portent **le même nom**, dans deux familles, avec deux définitions qui disent la même
   chose sans être identiques (ratio `difflib` 0,330, Jaccard 0,236). La grille interdit `est
   apparenté à` entre deux nœuds de même nom. **Faut-il signaler le doublon de nom à la taxonomie,
   plutôt que trancher le lien ?**

---

## 5. Les 26 verdicts

| # | source | verbe | cible | verdict | raison |
|---|---|---|---|---|---|
| 01 | Biais d’attribution (6.3.2.1) | `Leverages` | Essentialisme (6.3.2.2) | **retirer** | « Vous attribuez à tort des comportements ou des événements à certaines causes, souvent en sous-estimant l’influence des circonstances extérieures. » n’a pas « Vous présentez certains traits ou caractéristiques comme naturels et inhérents à des groupes ou à des catégories. » pour levier : retirer la cible ne prive pas la source de son mécanisme. C’est l’inverse — l’essentialisme est un cas de la source (attribuer aux traits naturels en négligeant les circonstances) ; le verbe honnête serait `est apparenté à`, interdit entre frères (règle #1247). |
| 02 | Erreur fondamentale d’attribution (6.3.2.1.1.1.1) | `Allows` | Attribution défensive (6.3.2.1.1.1.2) | **retirer** | « Vous attribuez un comportement ou un événement principalement aux caractéristiques d’une personne, en négligeant les facteurs contextuels. » n’ouvre pas la possibilité de « Vous attribuez la responsabilité à la personne concernée afin de vous convaincre que vous ne subiriez pas une situation similaire. » : le second geste est le premier, assorti d’une motivation de plus — et la réciproque est donc vraie, ce que `permet` exclut. Aucun verbe ne s’énonce avec sa raison. |
| 03 | Attribution défensive (6.3.2.1.1.1.2) | `Leverages` | Erreur fondamentale d’attribution (6.3.2.1.1.1.1) | **retirer** | le geste de la source est celui de la cible : « Vous attribuez la responsabilité à la personne concernée afin de vous convaincre que vous ne subiriez pas une situation similaire. » attribue à la personne, comme « Vous attribuez un comportement ou un événement principalement aux caractéristiques d’une personne, en négligeant les facteurs contextuels. » La cible n’est donc pas un instrument de la source, c’est son propre geste : la source **est une façon de faire** la cible. Le verbe honnête serait `est apparenté à`, interdit entre frères (règle #1247). |
| 04 | Biais d’attribution hostile (6.3.2.1.1.1.3) | `Leverages` | Erreur fondamentale d’attribution (6.3.2.1.1.1.1) | **retirer** | « Vous interprétez les intentions ambiguës des autres comme malveillantes, même en l’absence de preuves concrètes. » attribue un caractère à l’autre sans preuve : c’est un cas de « Vous attribuez un comportement ou un événement principalement aux caractéristiques d’une personne, en négligeant les facteurs contextuels. » — instance, pas levier. Entre frères, `est apparenté à` est interdit (règle #1247) ; aucun autre verbe ne s’énonce. |
| 05 | Illusion d’agence externe (6.3.2.1.1.2) | `Inverts` | Chance morale (6.3.2.1.1.3) | **garder** | l’axe est **à qui l’action est attribuée** : « Vous attribuez à tort vos propres actions ou décisions à des forces ou à des agents extérieurs. » occupe le pôle *extérieur*, « Vous attribuez des résultats chanceux à vos propres mérites ou compétences. » le pôle *soi* — même défaut (attribuer une action ou un résultat à un agent qui n’en est pas l’auteur), polarité opposée sur un axe unique. **Lecture fragile** (rencontre 2). |
| 06 | Illusion d’agence externe (6.3.2.1.1.2) | `Opposes` | Dispositionalisme (6.3.2.1.1.1) | **changer le verbe** | `s’oppose à` échoue à son épreuve : on peut tenir les deux à la fois, « Vous attribuez à tort vos propres actions ou décisions à des forces ou à des agents extérieurs. » et « Vous expliquez un comportement par une disposition interne de la personne plutôt que par la situation. » ne s’excluent pas. Les deux positions occupent les pôles opposés de l’axe **la cause est-elle dans la personne ou dans les circonstances** : même défaut, polarité opposée — c’est `inverse`, pas `s’oppose à`. **Verdict fragile** (rencontre 3). |
| 07 | Chance morale (6.3.2.1.1.3) | `Leverages` | Dispositionalisme (6.3.2.1.1.1) | **retirer** | « Vous attribuez des résultats chanceux à vos propres mérites ou compétences. » attribue un résultat à votre propre compétence : c’est exactement « Vous expliquez un comportement par une disposition interne de la personne plutôt que par la situation. » — la source **est une façon de faire** la cible (instance), pas un levier. Entre frères, le verbe honnête est interdit (règle #1247). |
| 08 | Biais d’attribution des traits (6.3.2.1.1.4) | `Leverages` | Dispositionalisme (6.3.2.1.1.1) | **retirer** | « Vous attribuez des caractéristiques variables imprédictibles à vous-même et aux autres basées sur des comportements observés. » explique un comportement par une disposition : c’est une instance de « Vous expliquez un comportement par une disposition interne de la personne plutôt que par la situation. », non un levier ; `est apparenté à` est interdit entre frères (règle #1247). |
| 09 | Sophisme de préjudice (6.3.2.1.2.1) | `Allows` | Empoisonnement du puits (7.2.3) | **retirer** | « Vous partez du principe que l’adversaire devrait être d’accord avec votre conclusion, ce qui fausse le débat dès le départ. » n’ouvre pas la possibilité de « Vous discréditez l’autre partie au moyen d’informations préjudiciables afin d’affaiblir sa position. » : la présomption d’accord n’a pas besoin de l’intoxication du puits, et la réciproque — discourager l’autre partie rend disponible le principe que l’adversaire devrait être d’accord avec votre conclusion — se tient. Aucun verbe ne s’énonce avec sa raison. |
| 10 | Narcissisme collectif (6.3.2.1.2.2) | `Leverages` | Homogénéité du groupe externe (6.3.2.1.2.3) | **retirer** | « Vous exprimez un orgueil et un sentiment de supériorité exagérés pour un groupe auquel vous appartenez, souvent en dépréciant les autres groupes. » n’a pas « Vous percevez les membres d’un groupe extérieur comme étant plus similaires entre eux que les membres de votre propre groupe. » pour levier : la perception de l’homogénéité extérieure est un effet possible de l’orgueil, non son instrument. Aucun verbe ne s’énonce avec sa raison. |
| 11 | Mentalité de l’îlot (6.3.2.1.2.2.1) | `Leverages` | Favoritisme endogroupe (6.3.2.1.2.2.2) | **retirer** | « Votre argument laisse entendre que votre communauté est la seule à détenir la vérité. » n’a pas « Vous favorisez les membres de votre propre groupe par rapport à ceux d’un groupe extérieur. » pour levier : la revendication de vérité exclusive est une position, le favoritisme un comportement ; aucun des huit verbes ne s’énonce avec sa raison. |
| 12 | Sophisme de régression (6.3.2.1.3.2) | `IsRelatedTo` | Sophisme de régression (3.2.1.3) | **retirer** | **même nom** des deux côtés : la grille interdit `est apparenté à` entre deux nœuds qui portent le même nom (c’est un doublon, pas une parenté). Les définitions ne sont pas identiques (ratio `difflib` 0,330, Jaccard 0,236) mais disent la même chose : « Vous attribuez un résultat à des causes spécifiques alors qu’il pourrait simplement s’agir d’un retour à la moyenne statistique. » et « Vous attribuez une cause erronée à ce qui n’est que le résultat d’une fluctuation tout à fait normale. » La source **est une façon de faire** la cible ; le verbe honnête est ici interdit. **Grain nommé : même titre** (§6.4 A). |
| 13 | Pari de Galilée (6.3.2.1.3.3) | `IsRelatedTo` | Tirer une mauvaise conclusion (4.3.1.1.3) | **garder** | hors hiérarchie ; « Vous pensez que si vos idées sont critiquées ou si vous êtes persécuté, cela prouve leur validité. » est un cas de « Vous interprétez incorrectement les prémisses pour arriver à une conclusion erronée. » : la source **est une façon de faire** la cible, sans levier ni fin distincte (décision du 27/12) ; `est apparenté à` est le résidu exact et il est permis ici. |
| 14 | Essentialisme (6.3.2.2) | `Leverages` | Biais d’attribution (6.3.2.1) | **retirer** | le lien 01 en sens inverse : « Vous présentez certains traits ou caractéristiques comme naturels et inhérents à des groupes ou à des catégories. » n’a pas « Vous attribuez à tort des comportements ou des événements à certaines causes, souvent en sous-estimant l’influence des circonstances extérieures. » pour levier — le lien 01 est le cas, celui-ci le genre ; et entre frères, `est apparenté à` est interdit (règle #1247). |
| 15 | Stéréotype implicite (6.3.2.2.1.2) | `Allows` | Erreur d’attribution de groupe (6.3.2.2.1.1) | **retirer** | « Vous portez des jugements et adoptez des attitudes automatiques envers des personnes ou des groupes, sans en avoir conscience. » n’ouvre pas la possibilité de « Vous attribuez les actions ou les comportements d’un individu aux caractéristiques supposées du groupe auquel il appartient. » : les deux disent la même chose — l’attribution au groupe supposée — dans deux formulations, et la réciproque n’est pas fausse. Entre frères, `est apparenté à` est interdit (règle #1247). |
| 16 | Ethnocentrisme (6.3.2.2.2) | `Leverages` | Stéréotype (6.3.2.2.1) | **retirer** | « Vous interprétez et jugez les autres cultures à travers le prisme de votre propre culture, ce qui fausse votre perception et vos interactions avec elles. » ne s’appuie pas sur « Vous vous appuyez sur des croyances généralisées, souvent simplistes, concernant les caractéristiques d’un groupe de personnes. » : le prisme du lien est votre propre culture, non une croyance sur l’autre ; retirer la cible ne prive pas la source de son mécanisme. Aucun verbe ne s’énonce avec sa raison. |
| 17 | Populisme (6.3.2.2.2.1.5.1) | `Leverages` | Démagogie (2.2.1.2.3.1) | **changer le verbe** | hors hiérarchie ; la source **est une façon de faire** la cible : « Vous utilisez une rhétorique qui mobilise la population contre une élite perçue comme corrompue ou déconnectée, souvent en simplifiant les problèmes complexes. » simplifie, donc privilégie les passions populaires au détriment de la réflexion, comme « Vous privilégiez les passions populaires au détriment de la réflexion pour obtenir du soutien. » — et la fin de la source (mobiliser la population) est celle de la cible (obtenir du soutien) : pas de fin distincte. L’épreuve du 27/12 écarte `exploite` et `est apparenté à` est le résidu exact. **Verdict fragile** (rencontre 4). |
| 18 | Dévalorisation culturelle de soi (6.3.2.2.2.2) | `Allows` | Xenocentrisme (6.3.2.2.2.4) | **retirer** | « Vous considérez votre propre culture comme inférieure à celle d’autres pays. » n’ouvre pas la possibilité de « Vous préférez les pratiques culturelles d’autres cultures à celles de votre propre société. » : la réciproque se tient — préférer les pratiques d’autres cultures rend disponible le jugement que la sienne est inférieure. Aucun verbe ne s’énonce avec sa raison. |
| 19 | Allophilie (6.3.2.2.2.3) | `Allows` | Dévalorisation culturelle de soi (6.3.2.2.2.2) | **retirer** | « Vous éprouvez de l’admiration ou de l’affection pour des groupes différents du vôtre, au point d’en biaiser votre jugement. » n’ouvre pas la possibilité de « Vous considérez votre propre culture comme inférieure à celle d’autres pays. » : les deux disent l’admiration pour l’autre et le jugement biaisé, dans deux formulations ; la réciproque n’est pas fausse, `permet` ne passe donc pas. Aucun verbe ne s’énonce avec sa raison. |
| 20 | Allophilie (6.3.2.2.2.3) | `Allows` | Xenocentrisme (6.3.2.2.2.4) | **retirer** | même source que 19, autre cible : « Vous éprouvez de l’admiration ou de l’affection pour des groupes différents du vôtre, au point d’en biaiser votre jugement. » et « Vous préférez les pratiques culturelles d’autres cultures à celles de votre propre société. » disent la même famille de mécanisme, et la réciproque de `permet` n’est pas fausse. Entre frères, le verbe honnête (`est apparenté à`) est interdit (règle #1247). |
| 21 | Xenocentrisme (6.3.2.2.2.4) | `Leverages` | Dévalorisation culturelle de soi (6.3.2.2.2.2) | **retirer** | « Vous préférez les pratiques culturelles d’autres cultures à celles de votre propre société. » n’a pas « Vous considérez votre propre culture comme inférieure à celle d’autres pays. » pour levier : la préférence est le geste, le jugement de dévalorisation en est le contenu, non l’instrument ; entre frères, `est apparenté à` est interdit (règle #1247). |
| 22 | Primitivisme (6.3.2.2.2.4.5) | `Leverages` | Évasion (6.3.2.2.2.4.4) | **retirer** | « Vous idéalisez des cultures perçues comme » n’a pas « Vous évitez ou à niez les réalités de votre propre culture ou environnement en vous plongeant dans une culture ou un contexte différent. » pour levier : la fuite est l’effet de l’idéalisation, non son instrument — le lien est écrit dans le sens inverse de celui que la relation supporte. Aucun verbe ne s’énonce avec sa raison. |
| 23 | Biais d’autorité (6.3.2.3.1.4.1) | `IsRelatedTo` | Argument d’autorité (1.2.1) | **garder** | hors hiérarchie ; « Vous croyez qu’une affirmation est vraie uniquement parce qu’une autorité la soutient, sans examiner les faits. » est un cas de « Vous accordez plus de crédibilité ou de confiance aux opinions ou affirmations des autorités ou des experts. » : la source **est une façon de faire** la cible (aucun levier, aucune fin distincte) ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 24 | Biais de groupe (6.3.2.3.1.7) | `Leverages` | Biais de désirabilité sociale (6.3.2.3.1.2) | **garder** | « Vous tendez à adopter des positions plus extrêmes ou risquées en groupe qu’individuellement. » ne coexiste pas simplement avec « Vous répondez ou agissez de manière à être perçu favorablement par les autres. » : le désir d’être perçu favorablement est le **moyen** par lequel la position s’extrême en groupe ; la cible se décrit sans la source — elle ne mentionne ni le groupe ni l’extrémité — et la fin (des positions plus extrêmes) est autre chose que la cible. Un moyen et une fin distincts : `exploite` tient. **Lecture fragile** (rencontre 1). |
| 25 | Biais de groupe (6.3.2.3.1.7) | `Leverages` | Biais de comparaison sociale (6.3.2.3.1.3) | **garder** | même source que 24, autre moyen : « Vous vous évaluez en vous comparant aux autres, par envie ou pour vous percevoir sous un jour favorable. » est le mécanisme par lequel la position se déplace en groupe ; la cible se décrit sans la source, et la fin — des positions plus extrêmes — reste autre chose que la cible. `exploite` tient. **Lecture fragile** (rencontre 1). |
| 26 | Effet de la rime comme raison (6.3.2.3.1.8) | `Leverages` | Accent (5.3.1.3) | **changer le verbe** | hors hiérarchie ; « Vous considérez qu’une affirmation est plus vraie si elle rime ou a un flux rythmique. » et « Vous utilisez l’intonation ou l’accentuation pour suggérer un message différent des mots employés. » sollicitent la même ressource — la prosodie — mais la source n’a pas la cible pour levier : le flux rythmique n’est pas l’accentuation, et la fin de la source (une affirmation paraît plus vraie) n’est pas la fin de la cible (suggérer un autre message). Même famille de mécanisme, sans relation plus précise : `est apparenté à` est le résidu exact (décision du 27/12), et il est permis ici. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 5 | 19,2 % | 05, 13, 23, 24, 25 |
| changer le verbe | 3 | 11,5 % | 06 (→ `inverse`), 17 et 26 (→ `est apparenté à`) |
| retirer | 18 | 69,2 % | 01, 02, 03, 04, 07, 08, 09, 10, 11, 12, 14, 15, 16, 18, 19, 20, 21, 22 |
| **total** | **26** | **100 %** | |

**Dérivé** de la table du §5. Par verbe d’origine : `Leverages` 15 (2 garder, 2 changer, 11 retirer) ;
`Allows` 6 (6 retirer) ; `IsRelatedTo` 3 (2 garder, 1 retirer) ; `Inverts` 1 (1 garder) ; `Opposes` 1
(1 changer). Par place : entre **frères**, 20 liens — 3 gardés (05, 24, 25), 1 changé (06), 16
retirés ; **hors hiérarchie**, 6 liens — 2 gardés (13, 23), 2 changés (17, 26), 2 retirés (09, 12).

La part de liens gardés (19,2 %) se compare aux tranches déjà lues de la famille : 6.1 à 35,6 %,
6.2 à 35,3 %, 6.3.1.1 à 2,5 %, 6.3.1.2 à 22,0 %. La tranche porte **deux** liens `inverse` (05 gardé,
06 issu d’un changement de verbe) ; la tranche précédente en portait quatre (35, 36, 38, 39), tous
gardés. Elle porte aussi deux liens `exploite` dont le moyen est social.

### 6.2 Les 18 retraits se répartissent en trois causes

- **Une liaison unit deux positions d’un même sophisme, sous le même nom** (12) : même titre, dans
  deux familles, deux définitions qui disent la même chose sans être identiques (ratio `difflib`
  0,330). Le verbe honnête — `est apparenté à` — est interdit entre deux nœuds de même nom.
  **Grain nommé : même titre** (§6.4 A).
- **Sept liens unissent deux frères par une relation d’instance** (01, 03, 04, 07, 08, 14, 15) : la
  relation voulue est l’instance — un effet et son cas — mais `est apparenté à` est interdit entre
  frères (règle #1247), et aucun autre verbe ne s’énonce.
- **Les dix autres** n’énoncent aucun verbe avec leur raison (02, 09, 10, 11, 16, 18, 19, 20, 21,
  22) : la définition de la source ne nomme pas la caractéristique de sa cible, la réciproque de
  `permet` n’est pas fausse, et les verbes de ressemblance sont interdits ou sans objet.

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

**Mesuré** sur `master` `d9647bfc`, requête `C-HIE` de la commande du §2 — les mêmes chiffres que
le §6.3 des dix pilotes précédents : la couche est identique depuis `0a24a16b` (le blob du CSV y est
le même que sur `d9647bfc`). Par famille d’origine (liens entre frères / liens sortants) :
1 (Insuffisance) : 28/64 ; 2 (Influence) : 78/134 ; 3 (Erreur mathématique) : 29/55 ;
4 (Erreur de raisonnement) : 16/29 ; 5 (Abus de langage) : 17/30 ; **6 (Tricherie) : 126/210** ;
7 (Obstruction) : 20/46.

La mesure de couche dit le **poids**, pas le verdict : la famille « Tricherie » (126 liens entre
frères sur 210) se lit sous-famille par sous-famille ; il reste un morceau de `6.3` après celui-ci.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Un même sophisme, deux formulations, deux familles.** `Sophisme de régression` existe en
`6.3.2.1.3.2` (« Vous attribuez un résultat à des causes spécifiques alors qu’il pourrait simplement
s’agir d’un retour à la moyenne statistique. ») et en `3.2.1.3` (« Vous attribuez une cause erronée à
ce qui n’est que le résultat d’une fluctuation tout à fait normale. ») : même nom, définitions
différentes (ratio `difflib` 0,330, Jaccard 0,236) mais même contenu. **Relevé, non tranché** : la
fusion des deux positions, ou leur conservation sous un seul nom, est une décision de taxonomie.

**B. La structure du corpus et la grille ne se recouvrent pas.** Sur les 26 liens de la tranche,
**sept** unissent un effet à une position dont il est le cas, entre frères (§6.2) — la relation
voulue par le corpus est l’instance, que la grille ne peut écrire qu’avec `est apparenté à`, verbe
interdit entre frères (règle #1247). **Constat, pas verdict** : la structure (un effet et son cas
sous le même parent) est peut-être ce qu’il faut corriger, plutôt que les flèches.

**C. Trois paires réciproques.** `01`/`14` (biais d’attribution et essentialisme), `02`/`03` (erreur
fondamentale et attribution défensive), `18`/`21` (dévalorisation de soi et xénocentrisme) — dans
chacune, un seul des deux liens a un sens qui passe, et le corpus écrit donc la même relation en
double. S’y ajoutent `19` et `20`, qui partagent la source *Allophilie* et visent deux cibles du même
cluster.

**D. Deux liens du même nœud portent les deux verbes d’axe.** `Illusion d’agence externe` est liée
en `inverse` à `Chance morale` (05) et en `s’oppose à` à `Dispositionalisme` (06) — mais l’épreuve de
`s’oppose à` (peut-on tenir les deux à la fois ?) échoue sur 06 : les deux positions sont compatibles.
Le verbe d’axe qui passe est `inverse`, dans les deux cas.

**E. Deux liens sont écrits dans le sens inverse de celui que la relation supporte.** Le lien 22
(`Primitivisme` `exploite` → `Évasion`) : la fuite est l’effet de l’idéalisation, non son instrument.
Le lien 09 (`Sophisme de préjudice` `permet` → `Empoisonnement du puits`) : c’est le discouragement
de l’autre partie qui rend disponible la présomption d’accord. **Constat, pas verdict** : la
correction de ces deux liens relève d’une décision sur la taxonomie.

### 6.5 Le contrôle des fragments cités

Chaque « … » du §5 est une sous-chaîne **verbatim** de la définition ou du titre de l’une des deux
extrémités du lien, après normalisation (NFC, casse pliée, apostrophes unifiées, blancs réduits).
Le contrôle est rejoué par l’instrument, en confrontant la table des verdicts à la tranche :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.2 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01.md
```

Il sort en 1 à la première citation introuvable, ou si le nombre de lignes, le numéro, la source, le
verbe, la cible ou le verdict d’une ligne s’écartent de la tranche. Les citations sont extraites
par appariement de guillemets : une citation est **tronquée** quand la définition du corpus porte
elle-même des guillemets imbriqués — c’est le cas du lien 22, dont la citation de la source s’arrête
avant « moins développées ».

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5 ; aucun jeton déplacé ici. Si les 26 verdicts sont appliqués lors de la
PR CSV unique prévue par l’ordre : **18 liens disparaissent**, **3 liens changent de colonne** (06 :
`s’oppose à` → `inverse` ; 17 et 26 : `crossLink_Leverages` → `crossLink_IsRelatedTo`) ; **aucun ne
change de source ni de cible**. La tranche `6.3.2` passe de **26 à 8 liens sortants** : 2 `inverse`
(05 gardé, 06 issu du changement de verbe), 4 `est apparenté à` (13 et 23 gardés, 17 et 26 issus
des deux changements), 2 `exploite` (24, 25). La couche passe de **568 à 550** liens : `PredatesOn`
31 → 31, `Denounces` 9 → 9, `Leverages` 314 → 301 (11 retraits et 2 changements de colonne),
`Allows` 60 → 54, `Opposes` 25 → 24, `Inverts` 41 → 42, `Mirrors` 1 → 1, `IsRelatedTo` 87 → 88
(1 retrait et 2 arrivées).

Sur la seule lecture de cette tranche, la famille « Tricherie » perdrait **18** de ses 210 liens
sortants — ceux que cette tranche juge. Les trois autres tranches de `6.3` (`6.3.1.1`, 40 liens ;
`6.3.1.2`, 41 ; `6.3.3`, 24) ne sont pas lues ici : toute projection sur la famille entière est
**supposée**, non mesurée.

Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales
et de l’OWL, et la relecture des tests de couche (`CrossLinkArrowCountTests`,
`CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n’établit pas

- **Les trois autres tranches de `6.3`** : ni `6.3.1.1`, ni `6.3.1.2`, ni `6.3.3` ne sont lues ici.
- **La décision de taxonomie** : la fusion des positions quasi identiques (§6.4 A) n’appartient pas à
  ce dossier.
- **La structure** : le constat du §6.4 B (des effets et leur cas sous le même parent) n’est pas une
  proposition de correction — la refonte de la taxonomie est un autre grain.
- **La coquille du corpus** : il n’y en a pas dans cette tranche — les définitions citées ont été
  relues une à une dans le CSV.
- **Les traductions** : les huit colonnes de langue ne sont pas lues ; la couche de liens est
  monolingue.
- **L’effet de la suppression sur le rendu** : aucune carte mentale n’est régénérée, aucun test de
  couche n’est rejoué ici.

*po-2024*
