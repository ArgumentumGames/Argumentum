# Téléchargements du site — texte français

**Épic :** #2173 · **Grain :** P24-84 · **Issue :** #2472 · **Lane :** po-2024 · **Date :** 2026-12-04
**Révisé :** 2026-12-04 — contre-lecture d'ai-01 sur #2488 (fiche 5, §1 constat 1)
**Cible :** app 33 du registre `docs/dnn-localization/eav-content.csv` (contenu `Link`, six fiches servies) · **Page servie :** `https://www.argumentum.games/Téléchargements`

Ce fichier est la source française de la page Téléchargements. Il ne part pas en ligne : l'owner le lit, puis le texte entre dans le registre, passe dans la chaîne de traduction de #2182, et web2 l'injecte après un essai à blanc publié et le feu vert d'ai-01. **Le texte des règles et le contenu des cartes ne sont pas touchés** (`AGENTS.md` §7) ; la page ne référence que des fichiers déjà servis.

## 1. Ce que la page sert aujourd'hui (mesuré)

Relevé du 2026-12-04 sur la page publique, en lecture seule (`curl -sS -L https://www.argumentum.games/Téléchargements`, 37 322 octets) :

- **six fiches**, chacune un titre, une description et un lien ; **aucun texte d'introduction**, aucune mention de licence — la page commence sur la première fiche ;
- chaque fiche est **une seule ancre** `<a>` qui enveloppe le titre, la description et le libellé du lien (mesuré : `t&#233;l&#233;charger` ×5, `En savoir plus` ×1) ;
- le pied de page (réseaux, contact) est porté par un autre module et ne relève pas de ce grain.

| # | Entité (app 33) | Titre servi | Ce que le lien sert (mesuré le 2026-12-04) |
|---:|---|---|---|
| 1 | `6A24AE92-8177-44EF-841B-6A7C41937597` | Cartes d'arguments fallacieux — version « Print and Play » allégée | PDF de **15 827 275 octets** (15,8 Mo), **14 pages A4** (595×842 pt), sur la release `v2.1.0-review` |
| 2 | `CA1C2089-710E-4F85-8C6B-EDE5BDE53253` | Cartes numériques | archive zip de **50 354 291 octets** (50,4 Mo) : **157 fichiers PNG 1417×1417 px** et un `.ini`, sous `Fallacies-Web/` |
| 3 | `D19EAD6C-D6AB-46F3-ADB4-EC6FA0AFA360` | Cartes numériques web légères | archive zip de **14 933 310 octets** (14,9 Mo) : **157 fichiers PNG 566×566 px** et un `.ini`, sous `Fallacies-Web-Light/` |
| 4 | `C50AC298-0283-46F8-A86D-72E5115F7BF5` | Cartes numériques - Affiche A0 | PDF de **26 432 763 octets** (26,4 Mo), **1 page** de 2384×3371 pt (A0), sur la release `v2.1.0-review` |
| 5 | `C0CAF546-D178-4E1C-BA6E-33E8AA692516` | MindMap de la Taxonomie des arguments fallacieux | archive zip de **6 417 247 octets** (6,4 Mo) : **deux fichiers**, `Argumentum_Fallacies_MindMap_Fr_2_cartes.svg` et `Argumentum_Fallacies_MindMap_Fr_Freemind.mm` — **français seulement** ; le `.mm` porte **1 013 nœuds** |
| 6 | `830C93A5-68F0-423B-B385-20E72251A3CC` | Vignettes de la classification de McCandless | **aucun fichier** : le lien ouvre une page HTML qui présente les vignettes (sprite et images au survol) |

Tailles obtenues par `curl -sS -L -w '%{size_download}'` sur chaque URL servie ; pages et boîte des PDF par comptage des objets `/Type /Page`, corroboré par `/Count` ; contenu des archives par `zipfile` sur les trois zip téléchargés le 2026-12-04.

Quatre constats mesurés :

1. **Le registre porte onze entités `Link` dans l'app 33, la page en sert six.** **Trois variantes « Print and Play »** sont dans le registre mais pas sur la page : **deux complètes** (cartes d'arguments fallacieux — cartes tarot — et cartes scénario) et **une allégée** (cartes scénario) (`Cartes scénario` et `complète` : 0 occurrence dans le HTML servi) ; l'entité `Demo link` est un reste de la démonstration 2sxc du module ; l'entité `Twitter` sert le pied de page. Publier ou non ces variantes appartient à la refonte #135, dont le brouillon couvre déjà l'ensemble complet.
2. **Le registre et la page ne disent pas la même chose pour McCandless.** La cellule `fr` du champ `Link` porte `https://www.argumentum.games/fallacies/fallacies.html` ; la page servie ouvre encore une adresse en `http://` sur l'ancien domaine du site. La note [`2173-liens-http-2026-12-02.md`](../../dnn-localization/2173-liens-http-2026-12-02.md) a relevé le 2026-12-02 que le registre portait alors la forme `http://` et proposait la forme `https://` : la cellule a changé depuis, **la page servie non**. L'écart et sa republication appartiennent à web2.
3. **La licence n'est écrite nulle part alors que la page affirme un droit d'usage.** La description servie des cartes numériques dit qu'elles sont « librement utilisables pour appuyer et illustrer vos travaux d'analyse rhétorique » — sans licence citée. Or [`LICENSE-CONTENT.md`](../../../LICENSE-CONTENT.md) place sous CC BY-SA 4.0 **exactement** les cinq CSV et les deux ontologies qu'il énumère : **aucun PDF, aucune archive d'images, ni le SVG de la carte mentale** n'y figurent. La page ne peut donc pas annoncer CC BY-SA pour ces fichiers ; ce qu'elle annonce relève d'une décision de l'owner (§2.1).

4. **Le fichier FreeMind ne porte pas description, exemple et lien sur chacun de ses nœuds.** Le `.mm` servi (**762 912 octets**, entrées d'archive datées du 31/03/2022) compte **1 013 nœuds**, chacun doté d'une note : **922** portent une description, **798** un exemple, **986** un lien — donc **91 nœuds sans description, 215 sans exemple, 27 sans lien**, et **783** seulement qui portent les trois. Les 27 nœuds sans lien sont des têtes de famille abstraites (« Insuffisance », « Argument bâclé », « Justification triviale »…). Des 986 liens, **974** sont des adresses `http(s)` vers **47 sites** — Wikipédia en français (350) et en anglais (231), RationalWiki (99), Logically Fallacious (81)… ; les 47 hôtes relevés sont français ou anglophones, à la lecture de leurs noms. Les **10** autres sont des ancres internes (**2** identifiants précédés de `#`, **8** nus) et **2** sont mal formés (une adresse sans schéma, une phrase anglaise à la place d'une URL). Aucune de ces dix ancres ne peut résoudre : le fichier ne donne un identifiant qu'à **un seul** nœud, la racine, et aucun des dix identifiants visés ne figure dans le CSV de la taxonomie.

## 2. Les cellules cibles

| Section | Cellule (app 33) | Champ | Ce que cette PR propose |
|---|---|---|---|
| L'introduction | *(aucune)* | — | **nouveau bloc, plan pour web2** (§2.1) |
| 1. Print and Play allégée | `6A24AE92-8177-44EF-841B-6A7C41937597` | `Description` | **réécrite** (§2.2) |
| 2. Cartes numériques | `CA1C2089-710E-4F85-8C6B-EDE5BDE53253` | `Description` | **réécrite** (§2.2) |
| 3. Cartes numériques web légères | `D19EAD6C-D6AB-46F3-ADB4-EC6FA0AFA360` | `Description` | **réécrite** (§2.2) |
| 4. Affiche A0 | `C50AC298-0283-46F8-A86D-72E5115F7BF5` | `Title` + `Description` | **titre corrigé** (tiret cadratin), **description réécrite** (§2.2) |
| 5. MindMap | `C0CAF546-D178-4E1C-BA6E-33E8AA692516` | `Description` | **réécrite** (§2.2) |
| 6. McCandless | `830C93A5-68F0-423B-B385-20E72251A3CC` | `Title` + `Description` + `LinkText`, ou l'entité | **mise à jour** ou **retrait** — l'owner tranche (§2.3) |

Les titres des fiches 1 à 3 et 5 restent tels quels : ils nomment correctement le fichier. La correction du titre 4 (« Cartes numériques - Affiche A0 » → « Cartes numériques — Affiche A0 ») est typographique et ne demande pas d'arbitrage (`AGENTS.md` §7).

### 2.1 L'introduction, proposée

> Les fichiers d'Argumentum se téléchargent librement. Ils servent à jouer sans la boîte — imprimer les cartes et les découper —, à illustrer un propos dans un document ou sur les réseaux, ou à étudier la taxonomie des sophismes dans son ensemble.
>
> Deux familles s'y côtoient : les **cartes à imprimer** et les **affiches**, d'un côté ; les **cartes numériques** et la **carte mentale**, de l'autre, pour l'écran et pour vos propres supports. Chaque fiche ci-dessous dit ce que le fichier contient, sous quel format il se présente et à qui il s'adresse.
>
> [à confirmer par l'owner : sous quelle licence les fichiers proposés au téléchargement — PDF, archives d'images, carte mentale — sont-ils distribués ? `LICENSE-CONTENT.md` ne couvre que les cinq CSV et les deux ontologies ; la page ne peut donc pas reprendre la formule « librement utilisables » qui figure aujourd'hui sur la fiche des cartes numériques sans une licence qui la fonde. La phrase se place ici, et la fiche n°2 s'y adosse.]

*(Le troisième paragraphe reste un trou tant que l'owner n'a pas répondu ; il ne part pas en ligne sous cette forme.)*

### 2.2 Les descriptions, fiche par fiche

**1. Cartes d'arguments fallacieux — version « Print and Play » allégée** — `6A24AE92-…`

> Vous voulez essayer Argumentum avant de l'acheter, ou y jouer sans la boîte ? Cette version allégée du paquet des arguments fallacieux s'imprime sur du A4 ordinaire, en quatorze pages, et économise l'encre : imprimez, découpez. C'est le format des classes, des ateliers et des premières parties — de quoi découvrir le jeu avant de passer au paquet complet.

**2. Cartes numériques** — `CA1C2089-…`

> Les 157 cartes des arguments fallacieux en images carrées de 1417 pixels de côté, une par carte, prêtes à illustrer un article, une présentation ou une publication. L'archive les range dans un dossier unique, chaque fichier portant le nom de sa carte dans la taxonomie : vous retrouvez celle d'un sophisme sans avoir à la chercher. C'est le format des documents et des supports de cours ; pour les réseaux, voyez plutôt la fiche suivante.

**3. Cartes numériques web légères** — `D19EAD6C-…`

> Les mêmes 157 cartes, en images de 566 pixels de côté, pensées pour les réseaux sociaux et les pages web : elles restent nettes à la taille où on les affiche et pèsent trois fois moins que les grandes. Comptez quinze mégaoctets pour l'archive entière, contre cinquante pour les images pleine résolution.

**4. Cartes numériques — Affiche A0** — `C50AC298-…`

> L'affiche qui rassemble toutes les cartes numériques en une seule mosaïque, au format A0 (841 × 1189 mm) : de quoi habiller un mur de classe, un couloir ou un stand, et donner à voir d'un coup d'œil l'étendue de la taxonomie. Le fichier est un PDF unique, à faire imprimer par un imprimeur ou un service en ligne.

**5. MindMap de la Taxonomie des arguments fallacieux** — `C0CAF546-…`

> La taxonomie des sophismes dessinée comme une carte mentale : les grandes familles d'arguments trompeurs, leur hiérarchie, et les cartes retenues pour le jeu. L'archive contient deux fichiers — un SVG, pour regarder la carte dans un navigateur ou l'imprimer en grand, et un fichier FreeMind, pour la parcourir nœud par nœud : presque tous les nœuds y portent une description et un lien vers une documentation externe, en français ou en anglais, et près de huit sur dix un exemple. C'est l'outil des curieux et des enseignants qui veulent voir la structure d'ensemble plutôt que carte par carte. Version française pour l'instant.

*(Les proportions viennent du relevé du §1, constat 4 : **922** nœuds sur 1 013 portent une description, **986** un lien — dont 974 vers un site externe —, **798** un exemple. La formulation précédente, « chaque nœud y porte sa description, son exemple et un lien », a été retirée sur la contre-lecture d'ai-01 : 215 nœuds sur 1 013 n'ont pas d'exemple et 27 n'ont pas de lien.)*

**6. Vignettes de la classification de McCandless** — `830C93A5-…` — **deux options, l'owner tranche (§2.3)**

*Option A — mise à jour de la fiche :*

> Un jeu d'icônes d'arguments fallacieux, d'après les illustrations de McCandless : de petites vignettes pour annoter un texte volumineux, et l'image détaillée de chaque argument au survol. C'est un travail antérieur, distinct des cartes du jeu ; le lien n'ouvre pas un fichier mais la page qui présente les vignettes.

## 3. McCandless — mettre à jour, ou retirer

La fiche n°6 est la seule de la page qui **ne livre aucun fichier** et dont le texte annonce son propre remplacement : « Issues d'un précédent travail, et en attendant de vous proposer un format similaire basé sur les cartes numériques de la taxonomie… ». Deux gestes sont proposés ; l'owner choisit.

- **Option A — la garder, mise à jour.** Le texte de §2.2 supprime la promesse non datée (« en attendant… ») et dit ce que la fiche est : un jeu de vignettes d'une autre origine, qui ne se télécharge pas d'ici. La fiche garde sa place tant que la taxonomie n'a pas son équivalent.
- **Option B — la retirer de la page.** La page ne sert alors que des **fichiers Argumentum**. Le retrait est une **désactivation d'entité** dans la base, geste de web2 : **aucun fichier n'est supprimé**, aucune archive n'est touchée. La page `fallacies.html` que la fiche ouvre reste en ligne, elle ne fait simplement plus partie de cette page-ci.

Dans les deux cas, le lien servi doit être republié depuis la cellule du registre, qui porte déjà l'adresse `https://` (§1, constat 2).

## 4. Ce qui n'est pas vérifié, et ce que l'owner doit décider

**À décider par l'owner** (rien ne part en ligne sans sa lecture) :

1. L'introduction du §2.1 convient-elle ?
2. **La licence** : quelle phrase la page peut-elle porter sur les PDF, les archives d'images et la carte mentale ? Tant que la réponse manque, le trou du §2.1 reste un trou et la formule « librement utilisables » de la fiche n°2 ne se réécrit pas seule.
3. **McCandless** : option A (mise à jour) ou option B (retrait) ?
4. Les cinq descriptions du §2.2 : garder, réécrire comme proposé, ou corriger ?

**Non vérifié par cette lane :**

- **Aucune base n'a été lue ni écrite** : la page publique l'a été en lecture seule, le registre en lecture locale. L'injection et la publication appartiennent à web2.
- **Le rendu après injection n'est pas mesuré** : la page est servie par un module 2sxc, et la mise en page des fiches (image, ordre, libellé du lien) n'est pas vérifiée ici.
- **Les tailles et les contenus sont datés du 2026-12-04** : ils changeront au prochain tag (#134) et à la refonte de la page (#135). Les chiffres de ce fichier ne valent que pour les fichiers aujourd'hui servis.
- **Le nombre de cartes du paquet complet n'est pas affirmé** : le brouillon #135 en attend 175 par langue pour la version 2.0, valeur **dérivée** de la configuration de génération, pas re-mesurée ici. Les 157 fichiers PNG des fiches 2 et 3 sont, eux, **mesurés** dans les archives servies.
- **Le texte des règles et le contenu des cartes ne sont pas touchés** ; la page Règles et la page Amis relèvent des grains P24-85 et P24-86.
- **La cible des dix ancres internes du `.mm` n'a pas été identifiée** : le fichier ne donne un identifiant qu'à un seul de ses 1 013 nœuds (la racine), et le CSV de la taxonomie (1 408 **records** ; 1 525 lignes physiques) ne contient aucun de ces dix identifiants — il ne comporte aucun GUID, seulement la clé `PK`. Ces ancres ne peuvent pas, en l'état, résoudre vers la carte mentale.

## 5. Sources

- Page Téléchargements publique, relevée le 2026-12-04 en lecture seule ; les trois archives et les deux PDF téléchargés le même jour pour en mesurer le contenu.
- Registre `docs/dnn-localization/eav-content.csv`, app 33 : les onze entités `Link`, leurs champs `Title`, `Description`, `Link`, `LinkText`.
- Le fichier FreeMind de l'archive servie (`.mm`, 762 912 octets), mesuré nœud par nœud le 2026-12-04 : descriptions, exemples et liens de ses 1 013 nœuds, avec [`tools/2488-mindmap-node-census.py`](../../../tools/2488-mindmap-node-census.py) — `python tools/2488-mindmap-node-census.py <fichier.mm>`, dont `--self-test` rejoue hors ligne le piège du compte par sous-arbre et le nœud « exemple seul » (12 contrôles) ; le CSV de la taxonomie (`Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv`) pour la recherche des cibles d'ancre.
- [`LICENSE-CONTENT.md`](../../../LICENSE-CONTENT.md) — périmètre énuméré de CC BY-SA 4.0.
- [`135-downloads-assets-table.md`](../135-downloads-assets-table.md) et [`downloads-v2.0.0.fr.md`](../downloads-v2.0.0.fr.md) — la refonte complète de la page, hors de ce grain.
- [`2173-liens-http-2026-12-02.md`](../../dnn-localization/2173-liens-http-2026-12-02.md) — le relevé des liens `http://` du site.
- Règles communes d'écriture : [`docs/publication/articles/README.md`](../articles/README.md).
- Issue #2472 (état et chemin de clôture), Épic #2173.
