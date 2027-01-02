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

La tranche `6.3.2` est la troisième des **quatre tranches** en lesquelles la sous-famille `6.3`
(131 liens) est découpée, pour tenir la taille d’un dossier lisible : `6.3.1.1` (40 liens, #2858),
`6.3.1.2` (41 liens, #2859), `6.3.2` (26, ici), `6.3.3` (24, #2861). Les tranches `6.3.1.1`,
`6.3.1.2` et `6.3.3` ne sont pas lues ici ; l’effet des six tables réunies est mesuré au §7.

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

Le même instrument, en mode `--copies`, liste les nœuds du périmètre dont la définition est
**identique** à celle d’un autre nœud, dans le périmètre ou hors de lui. Sur cette tranche
(`--family Tricherie --prefix 6.3.2 --copies`) : **0 nœud copié, 0 paire** — **mesuré**. Ce zéro
est cohérent avec le §6.4 A : la seule paire de même titre parmi les 26 liens de la tranche
(`--quasi-doublons`, n° 12 : `Sophisme de régression`, `6.3.2.1.3.2` et `3.2.1.3`) a deux
définitions distinctes (ratio `difflib` 0,330). Le même mode, joué sur la tranche `6.3.1.2`, rend
4 paires (#2859) : il voit ce qu’il ne trouve pas ici.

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

## 4. Rencontres — six points à valider par la contre-lecture

1. **Les deux liens de la même source** (24 et 25, `Biais de groupe` `exploite` → `Biais de
   désirabilité sociale` et `Biais de comparaison sociale`) : le dossier soutient que le désir d’être
   perçu favorablement, ou la comparaison aux autres, sont le **moyen** par lequel la position
   s’extrême en groupe, et que la fin — des positions plus extrêmes — est distincte de la cible. Les
   deux liens sont de la même forme et partagent la même source ; la contre-lecture est attendue sur
   eux ensemble. **La contre-lecture du 01/01 y répond : le point à trancher n’est pas la paire mais
   l’épreuve** — un lien gardé et l’autre retiré n’aurait aucun fondement dans le corpus, puisque les
   deux liens sont de même forme. L’épreuve qui gouverne `exploite` dans cette tranche est écrite au
   §6.1 ; la rencontre 6 en porte la question, et les deux formes possibles y ont leurs conséquences
chiffrées. **L’arbitrage de la coordination du 01/01/2027 tranche pour la forme forte** : les deux
2. **Le lien 05** — `Illusion d’agence externe` `inverse` → `Chance morale` : l’axe proposé est
   **à qui le fait imputé est-il attribué**, la source au pôle *extérieur* et la cible au pôle *soi*.
   La formulation initiale — « à qui l’action est attribuée » — portait sur le mauvais objet : la source
   attribue « vos propres actions ou décisions », la cible « des résultats chanceux » ; le fait
   imputé change d’un côté à l’autre, c’est l’agent de l’imputation qui reste. La contre-lecture du
   01/01 confirme l’axe sous cette formulation et rappelle un appui mesuré : les 41 liens `Inverts`
   de la couche sont **tous** entre frères (41/41), et le lien 05 en est un.
3. **Le lien 06** — `Illusion d’agence externe` `s’oppose à` → `Dispositionalisme` : l’épreuve du
   verbe échoue (on peut tenir les deux à la fois : attribuer ses propres actions à des forces
   extérieures et expliquer un comportement par une disposition interne ne s’excluent pas). Le
   dossier propose donc `inverse` — les deux pôles de l’axe *la cause est-elle dans la personne ou
   hors de la personne*. La contre-lecture du 01/01 partage le verdict et précise l’axe : le pôle de
   la source est un **agent extérieur** (des forces, des agents), non « les circonstances » ; le pôle
   exact de la cible est « la personne ». Elle en tire la conséquence mesurée du §6.4 D : après le
   changement, ce nœud porte **deux** liens `inverse`, seul cas de la couche. **Le passage de
   `s’oppose à` à `inverse` est-il justifié, ou faut-il retirer le lien ?**
4. **Le lien 17** — `Populisme` `exploite` → `Démagogie` : les deux clauses de l’épreuve du 27/12
   tirent en sens inverse. La source **simplifie** les problèmes complexes, donc privilégie les
   passions populaires au détriment de la réflexion — c’est bien « une façon de faire » la cible ;
   mais la source nomme aussi une fin propre (« mobiliser la population contre une élite perçue
   comme corrompue »), qui n’est pas celle de la cible (« obtenir du soutien »). Un rival reste à
   écarter : `reflète`, le rival naturel d’un couple particulier/générique — la règle du 06/12 y
   répond (le particulier n’est pas substituable au générique : une démagogie n’est pas toujours un
   populisme, et le populisme ajoute le pôle « contre une élite perçue comme corrompue » que la
   démagogie ne dit pas). **Moyen et fin distincts, ou genre ?**
5. **Le lien 12** — `Sophisme de régression` `est apparenté à` → `Sophisme de régression` : les deux
   nœuds portent **le même nom**, dans deux familles, avec deux définitions qui ne sont pas
   identiques (ratio `difflib` 0,330, Jaccard 0,236 — **en dessous** des seuils de la famille, 0,80
   et 0,85 : par l’instrument du corpus, la paire est *distincte*, pas un quasi-doublon). La grille
   interdit `est apparenté à` entre deux nœuds de même nom. La contre-lecture du 01/01 fait la
   remarque qui change l’ordre des questions : **le verdict ne dépend pas du jugement « même
   contenu »** — si les définitions disent la même chose, le verbe honnête (`est apparenté à`) est
   interdit par le même nom ; si elles ne disent pas la même chose, aucun verbe ne s’énonce ; dans
   les deux cas le lien se retire. Le grain de taxonomie (fusionner les deux positions, ou les
   conserver sous un seul nom) peut donc être décidé **plus tard, sans rouvrir le lien**.
   **Faut-il signaler le doublon de nom à la taxonomie, plutôt que trancher le lien ?** — les deux
   questions sont indépendantes : le signalement est fait (§6.4 A), le lien est tranché.
6. **L’épreuve qui gouverne `exploite`** — la contre-lecture du 01/01 a montré que la tranche
   appliquait **deux règles au même verbe** : les liens 10 et 16 sont retirés pour une raison que
   les liens 24 et 25 ne partagent pas. L’épreuve est écrite au §6.1 ; la question qu’elle porte est
   une **décision de grille, pas de tranche** — la contre-lecture le dit, et n’a pas d’autorité
   pour la trancher : **la clause « la cible est l’instrument » exige-t-elle que la source nomme cet
   instrument ?** Forme forte (dans les 25 liens `exploite` des deux pilotes fusionnés qui
   appliquent l’épreuve du 27/12, la définition de la source nomme le mécanisme : 24 et 25 tombent)
   ou forme faible (24 et 25 tiennent). Les deux formes et leurs conséquences chiffrées sont au §6.1 ;
   **la coordination a tranché le 01/01/2027 pour la forme forte** : les liens 24 et 25 sont retirés (leur ligne du §5).

---

## 5. Les 26 verdicts

| # | source | verbe | cible | verdict | raison |
|---|---|---|---|---|---|
| 01 | Biais d’attribution (6.3.2.1) | `Leverages` | Essentialisme (6.3.2.2) | **retirer** | « Vous attribuez à tort des comportements ou des événements à certaines causes, souvent en sous-estimant l’influence des circonstances extérieures. » n’a pas « Vous présentez certains traits ou caractéristiques comme naturels et inhérents à des groupes ou à des catégories. » pour levier : retirer la cible ne prive pas la source de son mécanisme. C’est l’inverse — l’essentialisme est un cas de la source (attribuer aux traits naturels en négligeant les circonstances) ; le verbe honnête serait `est apparenté à`, interdit entre frères (règle #1247). |
| 02 | Erreur fondamentale d’attribution (6.3.2.1.1.1.1) | `Allows` | Attribution défensive (6.3.2.1.1.1.2) | **retirer** | « Vous attribuez un comportement ou un événement principalement aux caractéristiques d’une personne, en négligeant les facteurs contextuels. » n’ouvre pas la possibilité de « Vous attribuez la responsabilité à la personne concernée afin de vous convaincre que vous ne subiriez pas une situation similaire. » : le second geste est le premier, assorti d’une motivation de plus — et la réciproque est donc vraie, ce que `permet` exclut. Aucun verbe ne s’énonce avec sa raison. |
| 03 | Attribution défensive (6.3.2.1.1.1.2) | `Leverages` | Erreur fondamentale d’attribution (6.3.2.1.1.1.1) | **retirer** | le geste de la source est celui de la cible : « Vous attribuez la responsabilité à la personne concernée afin de vous convaincre que vous ne subiriez pas une situation similaire. » attribue à la personne, comme « Vous attribuez un comportement ou un événement principalement aux caractéristiques d’une personne, en négligeant les facteurs contextuels. » La cible n’est donc pas un instrument de la source, c’est son propre geste : la source **est une façon de faire** la cible. Le verbe honnête serait `est apparenté à`, interdit entre frères (règle #1247). |
| 04 | Biais d’attribution hostile (6.3.2.1.1.1.3) | `Leverages` | Erreur fondamentale d’attribution (6.3.2.1.1.1.1) | **retirer** | « Vous interprétez les intentions ambiguës des autres comme malveillantes, même en l’absence de preuves concrètes. » attribue un caractère à l’autre sans preuve : c’est un cas de « Vous attribuez un comportement ou un événement principalement aux caractéristiques d’une personne, en négligeant les facteurs contextuels. » — instance, pas levier. Entre frères, `est apparenté à` est interdit (règle #1247) ; aucun autre verbe ne s’énonce. |
| 05 | Illusion d’agence externe (6.3.2.1.1.2) | `Inverts` | Chance morale (6.3.2.1.1.3) | **garder** | l’axe est **à qui le fait imputé est-il attribué** : « Vous attribuez à tort vos propres actions ou décisions à des forces ou à des agents extérieurs. » occupe le pôle *extérieur*, « Vous attribuez des résultats chanceux à vos propres mérites ou compétences. » le pôle *soi* — même défaut (attribuer un fait à un agent qui n’en est pas l’auteur), polarité opposée sur un axe unique ; le fait imputé varie (actions ou décisions d’un côté, résultats chanceux de l’autre), l’agent de l’imputation ne varie pas. **Lecture fragile** (rencontre 2). |
| 06 | Illusion d’agence externe (6.3.2.1.1.2) | `Opposes` | Dispositionalisme (6.3.2.1.1.1) | **changer le verbe** | `s’oppose à` échoue à son épreuve : on peut tenir les deux à la fois, « Vous attribuez à tort vos propres actions ou décisions à des forces ou à des agents extérieurs. » et « Vous expliquez un comportement par une disposition interne de la personne plutôt que par la situation. » ne s’excluent pas. Les deux positions occupent les pôles opposés de l’axe **la cause est-elle dans la personne ou dans les circonstances** : même défaut, polarité opposée — c’est `inverse`, pas `s’oppose à`. **Verdict fragile** (rencontre 3). |
| 07 | Chance morale (6.3.2.1.1.3) | `Leverages` | Dispositionalisme (6.3.2.1.1.1) | **retirer** | « Vous attribuez des résultats chanceux à vos propres mérites ou compétences. » attribue un résultat à votre propre compétence : c’est exactement « Vous expliquez un comportement par une disposition interne de la personne plutôt que par la situation. » — la source **est une façon de faire** la cible (instance), pas un levier. Entre frères, le verbe honnête est interdit (règle #1247). |
| 08 | Biais d’attribution des traits (6.3.2.1.1.4) | `Leverages` | Dispositionalisme (6.3.2.1.1.1) | **retirer** | « Vous attribuez des caractéristiques variables imprédictibles à vous-même et aux autres basées sur des comportements observés. » explique un comportement par une disposition : c’est une instance de « Vous expliquez un comportement par une disposition interne de la personne plutôt que par la situation. », non un levier ; `est apparenté à` est interdit entre frères (règle #1247). |
| 09 | Sophisme de préjudice (6.3.2.1.2.1) | `Allows` | Empoisonnement du puits (7.2.3) | **inverser le sens** | l’épreuve de `permet` échoue dans le sens écrit et passe dans le sens renversé : « Vous partez du principe que l’adversaire devrait être d’accord avec votre conclusion, ce qui fausse le débat dès le départ. » n’ouvre pas la possibilité de « Vous discréditez l’autre partie au moyen d’informations préjudiciables afin d’affaiblir sa position. » — la présomption d’accord n’a pas besoin de l’intoxication du puits ; mais discourager l’autre partie rend disponible cette présomption, et la réciproque (la présomption d’accord rend disponible l’intoxication) est fausse. L’épreuve ne échoue donc que d’un côté : c’est la condition du septième verdict (arbitrage du 06/12, §1.3). La flèche s’écrit à l’envers — `Empoisonnement du puits (7.2.3)` `permet` → `Sophisme de préjudice (6.3.2.1.2.1)` ; la ligne reste ici, dans le sens de la couche, pour que le contrôle la confronte. |
| 10 | Narcissisme collectif (6.3.2.1.2.2) | `Leverages` | Homogénéité du groupe externe (6.3.2.1.2.3) | **retirer** | « Vous exprimez un orgueil et un sentiment de supériorité exagérés pour un groupe auquel vous appartenez, souvent en dépréciant les autres groupes. » n’a pas « Vous percevez les membres d’un groupe extérieur comme étant plus similaires entre eux que les membres de votre propre groupe. » pour levier : la perception de l’homogénéité extérieure est un effet possible de l’orgueil, non son instrument — c’est la clause 1 de l’épreuve du §6.1 qui n’est pas remplie. Aucun verbe ne s’énonce avec sa raison. |
| 11 | Mentalité de l’îlot (6.3.2.1.2.2.1) | `Leverages` | Favoritisme endogroupe (6.3.2.1.2.2.2) | **retirer** | « Votre argument laisse entendre que votre communauté est la seule à détenir la vérité. » n’a pas « Vous favorisez les membres de votre propre groupe par rapport à ceux d’un groupe extérieur. » pour levier : la revendication de vérité exclusive est une position, le favoritisme un comportement — c’est la clause 1 de l’épreuve du §6.1 qui n’est pas remplie ; aucun des huit verbes ne s’énonce avec sa raison. |
| 12 | Sophisme de régression (6.3.2.1.3.2) | `IsRelatedTo` | Sophisme de régression (3.2.1.3) | **retirer** | **même nom** des deux côtés : la grille interdit `est apparenté à` entre deux nœuds qui portent le même nom (c’est un doublon, pas une parenté). Les définitions ne sont pas identiques (ratio `difflib` 0,330, Jaccard 0,236) mais disent la même chose : « Vous attribuez un résultat à des causes spécifiques alors qu’il pourrait simplement s’agir d’un retour à la moyenne statistique. » et « Vous attribuez une cause erronée à ce qui n’est que le résultat d’une fluctuation tout à fait normale. » La source **est une façon de faire** la cible ; le verbe honnête est ici interdit. **Grain nommé : même titre** (§6.4 A). |
| 13 | Pari de Galilée (6.3.2.1.3.3) | `IsRelatedTo` | Tirer une mauvaise conclusion (4.3.1.1.3) | **garder** | hors hiérarchie ; « Vous pensez que si vos idées sont critiquées ou si vous êtes persécuté, cela prouve leur validité. » est un cas de « Vous interprétez incorrectement les prémisses pour arriver à une conclusion erronée. » : la source **est une façon de faire** la cible, sans levier ni fin distincte (décision du 27/12) ; `est apparenté à` est le résidu exact et il est permis ici. |
| 14 | Essentialisme (6.3.2.2) | `Leverages` | Biais d’attribution (6.3.2.1) | **retirer** | le lien 01 en sens inverse : « Vous présentez certains traits ou caractéristiques comme naturels et inhérents à des groupes ou à des catégories. » n’a pas « Vous attribuez à tort des comportements ou des événements à certaines causes, souvent en sous-estimant l’influence des circonstances extérieures. » pour levier — le lien 01 est le cas, celui-ci le genre ; et entre frères, `est apparenté à` est interdit (règle #1247). |
| 15 | Stéréotype implicite (6.3.2.2.1.2) | `Allows` | Erreur d’attribution de groupe (6.3.2.2.1.1) | **retirer** | « Vous portez des jugements et adoptez des attitudes automatiques envers des personnes ou des groupes, sans en avoir conscience. » n’ouvre pas la possibilité de « Vous attribuez les actions ou les comportements d’un individu aux caractéristiques supposées du groupe auquel il appartient. » : les deux disent la même chose — l’attribution au groupe supposée — dans deux formulations, et la réciproque n’est pas fausse. Entre frères, `est apparenté à` est interdit (règle #1247). |
| 16 | Ethnocentrisme (6.3.2.2.2) | `Leverages` | Stéréotype (6.3.2.2.1) | **retirer** | « Vous interprétez et jugez les autres cultures à travers le prisme de votre propre culture, ce qui fausse votre perception et vos interactions avec elles. » ne s’appuie pas sur « Vous vous appuyez sur des croyances généralisées, souvent simplistes, concernant les caractéristiques d’un groupe de personnes. » : l’instrument de la source est nommé par la source elle-même — « le prisme de votre propre culture » — et ce n’est pas la cible ; c’est la clause 1 de l’épreuve du §6.1 qui n’est pas remplie. Aucun verbe ne s’énonce avec sa raison. |
| 17 | Populisme (6.3.2.2.2.1.5.1) | `Leverages` | Démagogie (2.2.1.2.3.1) | **changer le verbe** | hors hiérarchie ; la source **est une façon de faire** la cible : « Vous utilisez une rhétorique qui mobilise la population contre une élite perçue comme corrompue ou déconnectée, souvent en simplifiant les problèmes complexes. » simplifie, donc privilégie les passions populaires au détriment de la réflexion, comme « Vous privilégiez les passions populaires au détriment de la réflexion pour obtenir du soutien. » — et la fin de la source (mobiliser la population) est celle de la cible (obtenir du soutien) : pas de fin distincte. L’épreuve du 27/12 écarte `exploite` ; `reflète` est écarté par la règle du 06/12 (le particulier n’est pas substituable au générique : une démagogie n’est pas toujours un populisme, et le populisme ajoute le pôle « contre une élite perçue comme corrompue » que la démagogie ne dit pas) ; `est apparenté à` est le résidu exact. **Verdict fragile** (rencontre 4). |
| 18 | Dévalorisation culturelle de soi (6.3.2.2.2.2) | `Allows` | Xenocentrisme (6.3.2.2.2.4) | **retirer** | « Vous considérez votre propre culture comme inférieure à celle d’autres pays. » n’ouvre pas la possibilité de « Vous préférez les pratiques culturelles d’autres cultures à celles de votre propre société. » : la réciproque se tient — préférer les pratiques d’autres cultures rend disponible le jugement que la sienne est inférieure. Aucun verbe ne s’énonce avec sa raison. |
| 19 | Allophilie (6.3.2.2.2.3) | `Allows` | Dévalorisation culturelle de soi (6.3.2.2.2.2) | **retirer** | « Vous éprouvez de l’admiration ou de l’affection pour des groupes différents du vôtre, au point d’en biaiser votre jugement. » n’ouvre pas la possibilité de « Vous considérez votre propre culture comme inférieure à celle d’autres pays. » : les deux disent l’admiration pour l’autre et le jugement biaisé, dans deux formulations ; la réciproque n’est pas fausse, `permet` ne passe donc pas. Aucun verbe ne s’énonce avec sa raison. |
| 20 | Allophilie (6.3.2.2.2.3) | `Allows` | Xenocentrisme (6.3.2.2.2.4) | **retirer** | même source que 19, autre cible : « Vous éprouvez de l’admiration ou de l’affection pour des groupes différents du vôtre, au point d’en biaiser votre jugement. » et « Vous préférez les pratiques culturelles d’autres cultures à celles de votre propre société. » disent la même famille de mécanisme, et la réciproque de `permet` n’est pas fausse. Entre frères, le verbe honnête (`est apparenté à`) est interdit (règle #1247). |
| 21 | Xenocentrisme (6.3.2.2.2.4) | `Leverages` | Dévalorisation culturelle de soi (6.3.2.2.2.2) | **retirer** | « Vous préférez les pratiques culturelles d’autres cultures à celles de votre propre société. » n’a pas « Vous considérez votre propre culture comme inférieure à celle d’autres pays. » pour levier : la préférence est le geste, le jugement de dévalorisation en est le contenu, non l’instrument ; entre frères, `est apparenté à` est interdit (règle #1247). |
| 22 | Primitivisme (6.3.2.2.2.4.5) | `Leverages` | Évasion (6.3.2.2.2.4.4) | **retirer** | « Vous idéalisez des cultures perçues comme » **[citation tronquée]** n’a pas « Vous évitez ou à niez les réalités de votre propre culture ou environnement en vous plongeant dans une culture ou un contexte différent. » pour levier : la fuite est l’effet de l’idéalisation, non son instrument ; la flèche renversée (`Évasion` `exploite` → `Primitivisme`) échoue de la même façon, la définition de la source ne nommant pas l’idéalisation. Aucun verbe ne s’énonce dans aucun des deux sens. |
| 23 | Biais d’autorité (6.3.2.3.1.4.1) | `IsRelatedTo` | Argument d’autorité (1.2.1) | **garder** | hors hiérarchie ; « Vous croyez qu’une affirmation est vraie uniquement parce qu’une autorité la soutient, sans examiner les faits. » est un cas de « Vous accordez plus de crédibilité ou de confiance aux opinions ou affirmations des autorités ou des experts. » : la source **est une façon de faire** la cible (aucun levier, aucune fin distincte) ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 24 | Biais de groupe (6.3.2.3.1.7) | `Leverages` | Biais de désirabilité sociale (6.3.2.3.1.2) | **retirer** | « Vous tendez à adopter des positions plus extrêmes ou risquées en groupe qu’individuellement. » ne nomme aucun instrument : « Vous répondez ou agissez de manière à être perçu favorablement par les autres. » n’est ni l’un ni l’autre nommé par la source, ni son plus proche voisin. Sous la forme forte de l’épreuve du §6.1 — un lien `exploite` tient si la définition de la source nomme l’instrument, ou son plus proche voisin (arbitrage de la coordination du 01/01/2027) —, la clause 1 n’est pas remplie. Les deux nœuds sont frères, et `est apparenté à` y est interdit (règle #1247) : aucun autre verbe ne s’énonce avec sa raison. **Retirer.** |
| 25 | Biais de groupe (6.3.2.3.1.7) | `Leverages` | Biais de comparaison sociale (6.3.2.3.1.3) | **retirer** | même source que 24, autre moyen : « Vous vous évaluez en vous comparant aux autres, par envie ou pour vous percevoir sous un jour favorable. » n’est pas non plus nommé par la source, ni son plus proche voisin. La clause 1 de l’épreuve du §6.1 n’est donc pas remplie sous la forme forte (arbitrage de la coordination du 01/01/2027) ; les deux nœuds sont frères, et `est apparenté à` y est interdit (règle #1247) : aucun autre verbe ne s’énonce avec sa raison. **Retirer.** |
| 26 | Effet de la rime comme raison (6.3.2.3.1.8) | `Leverages` | Accent (5.3.1.3) | **changer le verbe** | hors hiérarchie ; « Vous considérez qu’une affirmation est plus vraie si elle rime ou a un flux rythmique. » et « Vous utilisez l’intonation ou l’accentuation pour suggérer un message différent des mots employés. » sollicitent la même ressource — la prosodie — mais la source n’a pas la cible pour levier : le flux rythmique n’est pas l’accentuation, et la fin de la source (une affirmation paraît plus vraie) n’est pas la fin de la cible (suggérer un autre message). Même famille de mécanisme, sans relation plus précise : `est apparenté à` est le résidu exact (décision du 27/12), et il est permis ici. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 3 | 11,5 % | 05, 13, 23 |
| changer le verbe | 3 | 11,5 % | 06 (→ `inverse`), 17 et 26 (→ `est apparenté à`) |
| inverser le sens | 1 | 3,8 % | 09 |
| retirer | 19 | 73,1 % | 01, 02, 03, 04, 07, 08, 10, 11, 12, 14, 15, 16, 18, 19, 20, 21, 22, 24, 25 |
| **total** | **26** | **100 %** | les quatre parts arrondies font 99,9 % |

**Dérivé** de la table du §5. Par verbe d’origine : `Leverages` 15 (0 garder, 2 changer, 13 retirer) ;
`Allows` 6 (1 inverser le sens, 5 retirer) ; `IsRelatedTo` 3 (2 garder, 1 retirer) ; `Inverts` 1
(1 garder) ; `Opposes` 1 (1 changer). Par place : entre **frères**, 20 liens — 1 gardé (05),
1 changé (06), 18 retirés ; **hors hiérarchie**, 6 liens — 2 gardés (13, 23), 2 changés (17, 26),
1 inversé (09), 1 retiré (12).

La part de liens **gardés** (11,5 %) se compare aux tranches déjà déposées de la famille, sur la
même métrique : 6.1 à 31,1 % (14 garder sur 45), 6.2 à 29,4 % (10 sur 34), 6.3.1.1 à 0 % (0 sur
40), 6.3.1.2 à 22,0 % (9 sur 41), 6.3.3 à 33,3 % (8 sur 24). Les liens **conservés**, tous verdicts
confondus, sont 7 sur 26 dans cette tranche, soit 26,9 %. La tranche porte **deux** liens `inverse`
(05 gardé, 06 issu d’un changement de verbe) ; la tranche précédente en portait quatre (35, 36, 38,
39), tous gardés. Elle porte quinze liens `exploite`, **aucun gardé** : les deux dont le moyen est social (24 et 25) sont retirés par l’arbitrage de la coordination du 01/01/2027 (§6.1).

**L’épreuve qui gouverne `exploite` dans cette tranche.** Un lien `exploite` tient si les trois
clauses suivantes sont réunies :

1. **la cible est l’instrument** dont la source se sert — elle n’est ni un effet de la source, ni une
   position, ni une autre formulation de la source ;
2. **moyen et fin distincts** (décision du 27/12) : la fin est autre chose que la cible, et la cible
   se décrit sans décrire la source ;
3. **la cible peut exister sans la source** (décision du 27/12).

La clause 1 pose la seule question ouverte de cette tranche : **exige-t-elle que la source nomme
l’instrument ?** —

- **forme forte** : oui. C’est la pratique des deux pilotes déjà fusionnés qui appliquent l’épreuve
  du 27/12 (§4.5 du cinquième pilote, Insuffisance ; puis Influence). **Mesuré** sur leurs tables
  du §5 : 25 liens y finissent en `exploite` — Insuffisance garde les n° 27, 43, 57 et 58 ; Influence
  garde seize `exploite` (07, 09, 14, 19, 20, 23, 28, 29, 34, 42, 46, 61, 113, 115, 117, 125) et en
  fait changer cinq vers `exploite` (54, 63, 69, 70, 97). **Lu par la lane, à contre-lire** : dans
  les 25, la définition de la source nomme le mécanisme, et le moyen est ce que la cible nomme —
  deux fois par son plus proche voisin (Influence 61 : « évasive » pour « si vagues » ; Influence
  125 : « le rythme » pour « le temps de parole et les pauses »). Les quatre pilotes antérieurs au
  27/12 (Abus de langage, Erreur de raisonnement, Erreur mathématique, Obstruction) font finir 24
  autres liens en `exploite` (**mesuré**) sans cette épreuve — la décision du 27/12 ne les rouvre
  pas —, et au moins un ne nomme pas l’instrument (**lu** : Abus de langage, n° 12,
  `Sophisme de la solution parfaite` → `Faux dilemme`). Sous la forme forte — celle que la
  coordination a arbitrée le 01/01/2027 —, les liens 24 et 25
  tombent (leur source ne nomme aucun instrument) : la tranche passe de 8 à 6 liens sortants
  conservés, la famille de 210 à 60 liens sortants, la couche de 568 à 419 liens (**dérivé** : les
- **forme faible** : non (écartée par l’arbitrage du 01/01/2027). Il suffit que la cible en soit un et que la fin soit distincte. Sous cette
  forme, les liens 24 et 25 tiendraient, et la raison du lien 16 serait redérivée sur la seule clause 1
  (« l’instrument de la source est nommé par la source elle-même, et ce n’est pas la cible »).

**La tranche applique la forme forte, arbitrée par la coordination le 01/01/2027** : « un lien
`exploite` tient si la définition de la source **nomme** l’instrument, ou son plus proche voisin ».
Les liens 24 et 25 sont donc retirés (leur ligne du §5, et les comptes du §6.1 et du §7). La forme
faible est écrite ci-dessus pour mémoire : elle n’est pas appliquée.

### 6.2 Les 19 retraits se répartissent en trois causes

- **Une liaison unit deux positions d’un même sophisme, sous le même nom** (12) : même titre, dans
  deux familles, deux définitions qui disent la même chose sans être identiques (ratio `difflib`
  0,330). Le verbe honnête — `est apparenté à` — est interdit entre deux nœuds de même nom.
  **Grain nommé : même titre** (§6.4 A).
- **Sept liens unissent deux frères par une relation d’instance** (01, 03, 04, 07, 08, 14, 15) : la
  relation voulue est l’instance — un effet et son cas — mais `est apparenté à` est interdit entre
  frères (règle #1247), et aucun autre verbe ne s’énonce.
- **Les onze autres** n’énoncent aucun verbe avec leur raison (02, 10, 11, 16, 18, 19, 20, 21,
  22, 24, 25) : la clause 1 de l’épreuve du §6.1 n’est pas remplie (la cible est un effet, une
  position, ou un instrument que la source nomme autrement — c’est le cas de 24 et 25, dont la
  source ne nomme ni l’instrument ni son plus proche voisin, sous la forme forte arbitrée le
  01/01/2027), la réciproque de `permet` n’est pas fausse, et les
  verbes de ressemblance sont interdits ou sans objet.
le septième verdict de l’arbitrage du 06/12.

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
mathématique 26/12, insuffisance 26/12, obstruction 26/12, influence 29/12) et des quatre tranches de la
famille déjà lues (6.1, 6.2, 6.3.1.1, 6.3.1.2).
Une réserve, mesurée par la contre-lecture du 01/01, et une différence de forme relevée par la
contre-lecture du 02/01 (PR #2862) : le tableau de « erreur de raisonnement » est à son §6.2 — son §6.3
est, comme celui du premier pilote (abus de langage, 05/12), celui des verbes symétriques, et n’est pas
comparé ici — et le pilote « insuffisance » porte le même décompte par famille d’origine, mais en deux
séries (les liens sortants, puis les liens entre frères) au lieu des paires ; les tranches de la
famille le portent en paires. La couche est identique depuis `0a24a16b`.
Par famille d’origine (liens entre frères / liens sortants) :
1 (Insuffisance) : 28/64 ; 2 (Influence) : 78/134 ; 3 (Erreur mathématique) : 29/55 ;
4 (Erreur de raisonnement) : 16/29 ; 5 (Abus de langage) : 17/30 ; **6 (Tricherie) : 126/210** ;
7 (Obstruction) : 20/46.

Sur la couche, les deux notions ne coïncident pas : **315** liens sont internes à une famille, dont
**314** entre frères (l’écart tient à `Opposes` : 23 internes, 22 entre frères) — **mesuré**, comme
le reste du tableau : `python -I tools/2438-p24-183-tricherie-liens.py --base d9647bfc --format
json`, sans `--family`, rend `internes` 315 et `par_place` « frères » 314, « hors hiérarchie » 254
(la contre-lecture du 01/01 l’avait rapporté). Le seul lien interne qui ne soit pas entre frères est
`6.2.3.4.1` `Opposes` → `6.2.1.1.1`, un cousin à l’intérieur de la famille « Tricherie ». Dans cette
tranche, les deux notions coïncident : les 20 liens internes sont tous entre frères (**mesuré**, §2).
Un lecteur qui reporte « internes » et « entre frères » sur la couche doit les distinguer.

La mesure de couche dit le **poids**, pas le verdict : la famille « Tricherie » (126 liens entre
frères sur 210) se lit sous-famille par sous-famille ; le morceau qui suivait celui-ci, `6.3.3`, est
déposé (#2861).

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
Le verbe d’axe qui passe est `inverse`, dans les deux cas. **État d’après** : après le changement de
verbe de 06, `6.3.2.1.1.2` porte **deux** liens `inverse` (vers `Chance morale` et vers
`Dispositionalisme`) — **le seul nœud de la couche dans ce cas** : les 41 liens `Inverts` de la couche
sont sur **41 sources distinctes** (aucune n’en porte deux) ; le passage de 06 à `inverse` y porte le
compteur à 42 liens sur 41 sources (**mesuré**, plan de la famille appliqué, §7 : `6.3.2.1.1.2` est
alors la seule source de la couche qui en porte deux). Les deux liens sont sur **deux axes différents**
— « à qui le fait imputé est-il attribué »
(05) et « la cause est-elle dans la personne ou hors de la personne » (06) — et ils sont quasi
redondants : « attribuer à un agent extérieur » contre « expliquer par la personne » se tiennent sur
un axe très proche de celui de 05. **Décision : les deux liens d’axe sont gardés**, sur deux axes
distincts ; le fait mesuré est consigné pour la coordination, qui peut vouloir n’en garder qu’un.

**E. Un lien est écrit dans le sens inverse de celui que la relation supporte ; l’autre ne l’est pas.**
Le lien 09 (`Sophisme de préjudice` `permet` → `Empoisonnement du puits`) : c’est le discouragement
de l’autre partie qui rend disponible la présomption d’accord. La flèche renversée **passe** l’épreuve
de `permet` — sa réciproque est fausse —, la flèche écrite échoue ; l’épreuve ne échoue donc que d’un
côté, ce qui est exactement la condition du septième verdict (arbitrage du 06/12, §1.3).
**Verdict : inverser le sens** (§5, ligne 09) — la flèche s’écrit `Empoisonnement du puits (7.2.3)`
`permet` → `Sophisme de préjudice (6.3.2.1.2.1)`. Le lien 22 (`Primitivisme` `exploite` →
`Évasion`) : la fuite est l’effet de l’idéalisation, non son instrument, et la flèche renversée
échoue aussi — la définition de la source ne nomme pas l’idéalisation. **Verdict : retirer**, car
**aucun verbe ne s’énonce dans aucun des deux sens** ; c’est une décision de lien, non de taxonomie.

### 6.5 Le contrôle des fragments cités

Chaque « … » du §5 est une sous-chaîne **verbatim** de la définition ou du titre de l’une des deux
extrémités du lien, après normalisation (NFC, casse pliée, apostrophes unifiées, blancs réduits).
Le contrôle est rejoué par l’instrument, en confrontant la table des verdicts à la tranche :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.2 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01.md
```

Ce que le contrôle fait, exactement : il **collecte** les problèmes dans une liste et les imprime
ensemble (`PROBLEMES (n)`) avant de sortir en 1 — il ne s’arrête pas à la première anomalie. Il
confronte le nombre de lignes, le numéro, la source, le verbe et la cible de chaque ligne à la
tranche ; le **verdict**, lui, n’est confronté qu’au **vocabulaire** (`garder`, `retirer`,
`changer le verbe`, `inverser le sens` ; la forme `changer → <verbe>` est admise et se compte comme
« changer le verbe »), jamais à la tranche, qui ne porte aucun verdict : remplacer un `garder`
par un `retirer` — un verdict faux mais légal — laisse le contrôle sortir en 0. Preuve par mutation,
rejouée par la contre-lecture du 01/01.

Les citations sont extraites par appariement de guillemets : une citation est **tronquée** quand la
définition du corpus porte elle-même des guillemets imbriqués — c’est le cas du lien 22, dont la
citation de la source s’arrête avant « moins développées ». La cellule du §5 porte désormais le
repère **[citation tronquée]**, pour que le lecteur ne prenne pas la citation pour la définition
entière.

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5 ; aucun jeton déplacé ici. Si les 26 verdicts sont appliqués lors de la
PR CSV unique prévue par l’ordre : **19 liens disparaissent**, **3 liens changent de colonne** (06 :
`s’oppose à` → `inverse` ; 17 et 26 : `crossLink_Leverages` → `crossLink_IsRelatedTo`), **un lien
change de source et de cible** (09 : la flèche s’écrit `Empoisonnement du puits` `permet` →
`Sophisme de préjudice`, §6.4 E) ; aucun autre ne change de source ni de cible. La tranche `6.3.2`
passe de **26 à 6 liens sortants** : 2 `inverse` (05 gardé, 06 issu du changement de verbe), 4 `est
apparenté à` (13 et 23 gardés, 17 et 26 issus des deux changements) ; le lien
09 devient un lien **entrant** dans la famille, sa source passant de `6.3.2.1.2.1` à `7.2.3`. La
couche, **cette tranche seule appliquée**, passe de **568 à 549** liens : `PredatesOn` 31 → 31, `Denounces` 9 → 9, `Leverages` 314 → 299
(13 retraits et 2 changements de colonne), `Allows` 60 → 55 (5 retraits ; le lien 09 reste un
`permet`), `Opposes` 25 → 24, `Inverts` 41 → 42, `Mirrors` 1 → 1, `IsRelatedTo` 87 → 88 (1 retrait et
2 arrivées).

**Sur la famille entière.** Les six tranches pavent la famille « Tricherie » exactement : 45 (6.1) +
34 (6.2) + 40 (6.3.1.1) + 41 (6.3.1.2) + 26 (6.3.2) + 24 (6.3.3) = **210**, le nombre de liens
sortants de la famille mesuré au §6.3. La projection se déduit donc tranche par tranche, en
appliquant les six tables déposées :

| tranche | liens de la tranche | conservés | retirés |
|---|---:|---:|---:|
| 6.1 | 45 | 15 | 30 |
| 6.2 | 34 | 11 | 23 |
| 6.3.1.1 | 40 | 0 | 40 |
| 6.3.1.2 | 41 | 12 | 29 |
| 6.3.2 | 26 | 6 (+ 1 déplacé) | 19 |
| 6.3.3 | 24 | 16 | 8 |
| **total** | **210** | **60** | **149** |

**Dérivé** des tables du §5 des six dossiers déposés (#2856, #2857, #2858, #2859, #2860, #2861) :
chaque compte se relit avec l’instrument, `python -I tools/2438-p24-183-tricherie-liens.py --base
d9647bfc --family Tricherie --sub 6.1 --check-doc <dossier>` pour 6.1 et 6.2, et `python -I
tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc --family Tricherie --prefix 6.3.1.1
--check-doc <dossier>` pour les quatre tranches de `6.3`.

La famille « Tricherie » passe de **210 à 60 liens sortants** — **mesuré**, au 01/01/2027, après les
contre-revues de web2 et l’arbitrage de la coordination : l’instrument de plan (#2862,
`tools/2438-p24-215-plan-liens.py`) rejoue sur la couche de `d9647bfc` les six tables du §5 des six
dossiers de tranche et compte **44 garder, 149 retirer, 16 changer de verbe, 1 inverser le sens** —
166 opérations sur 169 cellules. Les 60
sont les 44 gardés et les 16 changements de verbe ; le lien inversé, 09, quitte les liens sortants
de la famille. La couche passe de **568 à 419** liens : `Leverages` 314 → 207, `Allows` 60 → 29,
`IsRelatedTo` 87 → 79, `Opposes` 25 → 23, `Inverts` 41 → 42, `PredatesOn` 31 → 29, `Denounces` 9 → 9,
`Mirrors` 1 → 1. De ces 60 liens, 24 vont à un nœud de la famille (23 entre frères, 1 à un cousin).
Ces chiffres valent **sous l’hypothèse que les six tables sont appliquées telles quelles** ; ils
intègrent l’arbitrage du 01/01/2027 sur la forme forte de l’épreuve du §6.1, qui retire les liens 24
et 25 — deux liens `exploite` gardés jusqu’ici.
Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales
et de l’OWL, et la relecture des tests de couche (`CrossLinkArrowCountTests`,
`CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n’établit pas

- **Les trois autres tranches de `6.3`** : `6.3.1.1`, `6.3.1.2` et `6.3.3` sont lues et déposées
  (#2858, #2859, #2861) — leurs **comptes** sont repris pour la projection du §7, leur **fond** n’est
  pas jugé ici.
- **La décision de taxonomie** : le doublon de nom de `6.3.2.1.3.2` et `3.2.1.3` (§6.4 A) — les
  fusionner, ou les conserver sous un seul nom — n’appartient pas à ce dossier ; le verdict du lien 12
  s’en tient indépendant.
- **La structure** : le constat du §6.4 B (des effets et leur cas sous le même parent) n’est pas une
  proposition de correction — la refonte de la taxonomie est un autre grain.
- **La coquille du corpus** : il y en a une — la définition de `6.3.2.2.2.4.4` (*Évasion*), citée au
  §5 ligne 22, porte « Vous **évitez ou à niez** les réalités… » ; le « à » n’a rien à faire là. Le
  défaut est **français seul** : les sept autres colonnes de langue sont correctes (**mesuré** — les
  huit colonnes relues dans le CSV ; la relecture « une à une » du §8 l’avait laissé passer). La
  correction tient à un caractère dans une seule colonne ; elle appartient au grain d’application
  CSV, pas à ce dossier.
- **Les traductions** : les huit colonnes de langue ne sont pas lues ; la couche de liens est
  monolingue.
- **L’effet de la suppression sur le rendu** : aucune carte mentale n’est régénérée, aucun test de
  couche n’est rejoué ici.

*po-2024*
