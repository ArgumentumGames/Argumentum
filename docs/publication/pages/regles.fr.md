# Règles du jeu — texte français

**Épic :** #2173 · **Grain :** P24-85 · **Issue :** #2472 · **Lane :** po-2024 · **Date :** 2026-12-04
**Cible :** app 33 du registre `docs/dnn-localization/eav-content.csv` (cellule `2538A3F0-…`, l'introduction) et app 60 du même registre (les cinq jeux) · **Page servie :** `https://www.argumentum.games/Règles`

Ce fichier est la source française de la page Règles. Il ne part pas en ligne : l'owner le lit, puis le texte entre dans le registre, passe dans la chaîne de traduction de #2182, et web2 l'injecte après un essai à blanc publié et le feu vert d'ai-01. **Le texte des règles n'est pas touché** (`AGENTS.md` §7) : ni les résumés, ni le matériel, ni l'installation, ni le déroulé, ni les variantes, ni la carte mémo des cinq jeux. Ce fichier propose deux choses — une introduction et un guide de choix — et pose la question du lien vers des règles imprimables.

## 1. Ce que la page sert aujourd'hui (mesuré)

Relevé du 2026-12-04 sur la page publique, en lecture seule (`curl -sS -L -A "Mozilla/5.0" https://www.argumentum.games/R%C3%A8gles`, HTTP 200 ; **l'agent HTTP fait partie de la mesure** — voir ci-dessous). **La taille de la page servie dépend de l'agent HTTP, pas de l'instant** — **39 363 octets** avec un agent navigateur (`-A "Mozilla/5.0"`), **38 638 octets** avec l'agent par défaut de `curl`, constants à client constant (2 requêtes par agent le 2026-12-04) — et **le texte visible, lui, est stable** : **3 672 caractères**, relevés sur huit requêtes rapprochées, puis sur douze autres d'un rendu différent — *texte visible au sens strict : scripts et styles retirés, balises retirées, entités décodées, espaces réduits*. *(Corrigé le 2026-12-04 après la réserve de po-2023, c.7409728589 : la première version annonçait quatre tailles « instables » — 38 594, 38 638, 39 319 et 39 363 — et « 769 octets d'écart maximal ». **38 594 et 39 319 sont des nombres de caractères**, pas des tailles : ce sont les deux mêmes rendus comptés en caractères — 44 octets multi-octets de moins dans chaque cas — et « 769 » mélangeait les deux unités ; l'écart réel, en octets, est de **725**. L'amplitude « 22 605 à 29 605 » des pages de détail vient de ce que ce sont **cinq pages différentes**, non d'une variation d'une requête à l'autre.)* Une extraction qui **garde** le contenu des scripts et des styles donne **4 163 caractères** sur le rendu de 38 638 octets et **4 166** sur celui de 39 363 : les **3 caractères** d'écart sont l'enveloppe `//<![CDATA[` d'un script que seul le second rendu porte (une fois `<![CDATA[` retiré comme une balise, il reste `//` et un espace). Deux relectures de po-2023 ont ainsi divergé sans se contredire — la première (c.7404001881), sur un rendu de 38 638 octets, a retiré son 4 166 comme non rejouable ; la seconde (c.7404058645), sur un rendu de 39 363 octets, le reproduisait. Sur un même rendu, l'écart entre les deux méthodes — **491** ou **494 caractères** — est le contenu même des scripts et des styles. La cause n'est **pas** la longueur des jetons anti-forgery : `__VIEWSTATE` (348 caractères), `__EVENTVALIDATION` (112) et `__VIEWSTATEGENERATOR` (8) sont de **longueur constante** ; seule leur **valeur** change d'une requête à l'autre. L'écart entre ces deux rendus est **mesuré** : celui de 39 363 octets porte un **bloc de postback** que celui de 38 638 n'a pas — deux champs cachés `__EVENTTARGET` / `__EVENTARGUMENT`, le script `__doPostBack` et un appel à `WebResource.axd` (respectivement 3, 3, 1 et 1 occurrence, contre 0) ; les scripts inline passent de **20 à 22** ; les deux rendus diffèrent de **725 octets** (39 363 − 38 638). Ce bloc avait été **constaté par po-2023** sans être reproduit sur mes huit premières requêtes (constantes à 38 638 octets) ; mes douze suivantes l'ont toutes servi (constantes à 39 363 octets) : les deux séries venaient donc de **deux agents différents** — *déduit, non observé : je n'ai pas relevé l'agent de ces vingt requêtes* — et po-2023 l'a établi de son côté par une mesure directe (c.7409728589 : 34 requêtes sur 34 à 38 638 octets avec un agent sans « Mozilla », 14 sur 14 à 39 363 avec un agent « Mozilla » ; le rendu qui porte le bloc de postback est celui du client navigateur). Je l'ai ensuite **re-mesuré moi-même** : sur `/Règles`, deux requêtes par agent, et sur les cinq pages de détail, une par agent et par page (§1 tableau et §5) — les chiffres de po-2023 reproduits, et l'écart de 725 octets retrouvé sur les six pages. Ce qui est mesuré ci-dessous, c'est le **contenu**, et il est stable :

- `lang="fr-FR"`, `dir="ltr"`, titre « Règles | Argumentum » ;
- **quatre modules** : le **603** (l'introduction), le **602** (les cinq jeux), le **587** (le pied « Retrouvez-nous ») et le **600** (le formulaire de contact) ; les deux derniers ne relèvent pas de ce grain (mesuré par `grep -o 'id="module-[0-9]*"'`, qui donne exactement `module-603`, `module-602`, `module-587`, `module-600`) ;
- l'introduction : un titre « Les règles d'Argumentum » et **quatre paragraphes** ;
- puis les **cinq jeux**, chacun avec son titre, son nombre de joueurs, un paragraphe de résumé et un lien vers sa propre page de détail ;
- **aucun guide de choix**, **aucun lien vers un fichier imprimable**.

| # | Entité (app 60) | Titre servi | Joueurs (servi) | Clé d'URL | Page de détail servie |
|---:|---|---|---|---|---|
| 1 | `AE1EDEFA-6F1B-4593-8230-97FA1EDF4F78` | L'école des menteurs | de 3 à 10 | `l-ecole-des-menteurs` | `/Règles/details/l-ecole-des-menteurs/mid/602` → 200, **29 605 o** (curl) / **30 330 o** (navigateur) |
| 2 | `36AF82F9-4DA4-4CA8-81A7-231FB936DF5D` | Le Bingo mixologie argumentative | de 1 à 20 | `le-bingo-mixologie-argumentative` | → 200, **22 716 o** (curl) / **23 441 o** (navigateur) |
| 3 | `0167188C-C8A7-4CDB-BE0F-FC3926979996` | Le moulin à baratin | de 2 à 8 | `le-moulin-a-baratin` | → 200, **22 605 o** (curl) / **23 330 o** (navigateur) |
| 4 | `64E365CA-D01D-4C07-8108-4A0782561D9E` | Le dernier beau parleur | de 1 à 8 | `le-dernier-beau-parleur` | → 200, **22 699 o** (curl) / **23 424 o** (navigateur) |
| 5 | `430DEE14-DCC8-490D-AA45-6721D04EFF89` | La parlote coinchée | 4 | `la-parlote-coinchee` | → 200, **24 449 o** (curl) / **25 174 o** (navigateur) |

Les deux tailles de chaque ligne ont été relevées **le 2026-12-04, sur la même page, avec les deux agents** : l'agent par défaut de `curl` et `-A "Mozilla/5.0"`. L'écart est **constant : 725 octets**, comme sur la page principale (§1) — c'est le même bloc de postback, et non une variation d'une requête à l'autre. Ce qui est stable, c'est le HTTP 200, le nombre de sections et le nombre de liens.

L'ordre servi est celui du tableau ci-dessus (école → bingo → moulin → beau parleur → parlote) ; il diffère de l'ordre des cartes imprimées (école → bingo → **beau parleur → moulin** → parlote), et l'appariement des compteurs se fait donc **par titre**, jamais par position (§3).

Les cinq pages de détail servent le même squelette de sections — Résumé, Matériel, Installation, Contenu, Variantes, Carte mémo — dont le nombre de sections mesuré varie : école **15**, bingo **7**, beau parleur **9**, moulin **10**, parlote **10** (titres de niveau h1 à h4 de la page, le titre du jeu déduit).

Trois constats mesurés :

1. **La page ne dit pas quel jeu choisir.** Le texte visible de `/Règles` ne contient **aucune** occurrence de « classe », « soirée », « formation », « public », « occasion » ni « situation » (0 pour chacun) ; les seuls jeux de mots de contexte sont « école » (2, dans le nom du jeu) et « équipe » (1, dans le résumé de la parlote). Les cinq jeux sont alignés, dans l'ordre, avec leur nombre de joueurs et un paragraphe : la personne qui arrive sur la page doit déjà savoir lequel elle veut.
2. **Aucune règle imprimable n'est accessible, et une promesse de téléchargement est sans lien.** Sur `/Règles` comme sur la page de détail d'un jeu, le nombre de liens est **50** et **25** respectivement, dont **0** vers un fichier (`.pdf`, `.zip`, dossier `Downloads`, release GitHub). En revanche la page de détail de **l'école des menteurs** affiche bien les étiquettes de l'application — « carte mémo » (**3 occurrences** sans distinction de casse, après décodage des entités HTML) et la phrase « Vous pouvez télécharger la carte mémo suivante pour retrouver facilement les règles. » (**1**) — **sans aucun lien derrière**. Les **quatre autres** pages de jeu n'affichent **ni l'étiquette ni la phrase** (**0** et **0** chacune) : c'est la même distribution que celle du champ `Memo` dans le registre, renseigné pour un seul jeu (§2.3). Aucun document de règles n'est publié non plus : la release `v2.1.0-review` porte **80 fichiers**, tous des cartes (`Argumentum_Fallacies…`, `Argumentum_PokerCards…`, `Argumentum_TarotCards…`), **aucun document de règles** ; et les cinq fichiers de la page Téléchargements n'en contiennent pas davantage (§2.3).
3. **Les nombres de joueurs sont justes et ne sont pas une cellule du registre.** L'instrument [`docs/corpus/rules-site-vs-cards.py`](../../corpus/rules-site-vs-cards.py) compare la page servie aux 15 cartes imprimées : pour le français, **5 comparaisons sur 5 concordantes** (école 3-10, bingo 1-20, moulin 2-8, beau parleur 1-8, parlote 4), chacune par appariement de titre. Le même instrument a servi à la clôture de #1502 (**40 lignes sur 40 concordantes** sur les 8 langues, relevé d'ai-01 le 04/12). Il faut noter que le nombre de joueurs **n'existe pas dans le registre** : parmi les 68 enregistrements de l'app 60, aucun ne porte de nombre de joueurs ; les champs des jeux ne sont pas les mêmes pour tous — l'école des menteurs et le moulin à baratin en portent **huit** (`Title`, `Summary`, `Material`, `Installation`, `Content`, `Variants`, `Memo`, `UrlKey`), le bingo, le beau parleur et la parlote en portent **sept** : **aucune ligne `Memo`** (les autres enregistrements de l'app appartiennent à l'album de démonstration et aux étiquettes de sections) — le nombre vient du module, il n'est donc pas modifiable depuis le registre. Ce n'était pas le sujet : il est juste.

## 2. Les cellules cibles

| Section | Cellule | Champ | Ce que cette PR propose |
|---|---|---|---|
| L'introduction | `2538A3F0-9785-458E-9F8A-EDF4001B1BBE` (app 33) | `Text` | **réécrite** (§2.1) — le lien vers l'école des menteurs est **reconduit tel quel** |
| Le guide « quel jeu pour quelle situation » | *(aucune)* | — | **nouveau bloc, plan pour web2** (§2.2) |
| Les règles imprimables | *(aucune)* | — | **lien à créer** — la cible est un choix de l'owner (§2.3) |
| Les cinq résumés | app 60 : `AE1EDEFA…`, `36AF82F9…`, `0167188C…`, `64E365CA…`, `430DEE14…` | `Summary` | **inchangés** — le texte des règles reste intact (§3) |
| Les cinq pages de jeu | idem | `Material`, `Installation`, `Content`, `Variants`, `Memo` | **inchangés** (§3) |

### 2.1 L'introduction, proposée

> Argumentum se joue de cinq façons différentes, avec les mêmes cartes d'arguments fallacieux : chaque jeu met l'argument trompeur en scène autrement, et s'adresse à un public différent.
>
> La règle pour débuter, pour découvrir les cartes, c'est celle de <a href="/R%C3%A8gles/details/l-ecole-des-menteurs/mid/602" target="_blank" rel="noopener"><strong>l'école des menteurs</strong></a>.
>
> Chaque jeu a ses règles, son matériel et son déroulé : ils sont détaillés dans la page du jeu. Pour savoir lequel choisir, le guide ci-dessous, **dont l'emplacement reste à trancher (§4)**, dit à qui s'adresse chaque jeu et combien de joueurs il demande.
>
> Nous rassemblons dans cette page les règles que nous avons imaginées et toutes celles que vous nous conseillez.
>
> N'hésitez pas à proposer une variante, une amélioration ou un nouveau jeu !
>
> [à confirmer par l'owner : vers quoi doivent pointer les « règles imprimables » ? Le paragraphe vient ici une fois la cible choisie ; il ne part pas en ligne sous cette forme. Voir §2.3 pour ce qui a été mesuré.]

*(Le second paragraphe **reconduit l'ancre telle quelle** : dans la cellule, elle est `<a href="/R%C3%A8gles/details/l-ecole-des-menteurs/mid/602" target="_blank" rel="noopener"><strong>l'&eacute;cole des menteurs</strong></a>` — 604 caractères, 4 `<p>`, une seule ancre. La proposition porte l'ancre, pas seulement le gras : l'appliquer en gras seul **supprimerait le lien**. Le troisième paragraphe est nouveau, les quatrième et cinquième sont ceux de la page actuelle, **dans le même ordre et en deux paragraphes distincts**, avec la même invitation à proposer une variante.)*

### 2.2 Le guide « quel jeu pour quelle situation » — proposé

C'est le bloc que la page n'a pas. Il s'agit d'un **nouveau bloc** : il n'existe pas de cellule à réécrire, donc une nouvelle entité et un emplacement de module — **plan à demander à web2** avant toute injection. Le texte ci-dessous est la proposition ; le tableau de gauche est le format qui semble le plus lisible d'un coup d'œil, mais une liste de paragraphes ferait aussi l'affaire.

> **Quel jeu pour quelle situation ?**
>
> Les cinq jeux utilisent les cartes d'arguments fallacieux du jeu ; quatre d'entre eux ajoutent le paquet de cartes scénario, et le bingo se joue autour d'un débat ou d'un discours.
>
> - **Pour découvrir le jeu, ou pour lancer un groupe qui n'a jamais joué** : **l'école des menteurs**, de 3 à 10 joueurs. Chacun joue le baratineur à son tour et improvise une saynète à partir d'un scénario tiré au hasard ; le groupe devine quelle carte d'argument fallacieux il a jouée. C'est le jeu que la page désigne pour débuter.
> - **Autour d'un débat ou d'une conférence** : **le bingo mixologie argumentative**, de 1 à 20 joueurs. Une grille de cartes est tirée au sort ; pendant le débat, chacun repère les cartes illustrées, et le joueur qui en a repéré le plus emporte la partie, après validation par la majorité. Hors les cartes, le matériel se résume à un débat ou un discours, de quoi prendre des notes et un chronomètre.
> - **Pour une partie courte, où l'on cherche vite** : **le moulin à baratin**, de 2 à 8 joueurs. À chaque manche, un scénario est tiré ; l'un des joueurs dispose d'un temps limité pour trouver le plus grand nombre d'arguments fallacieux illustrant les cartes piochées successivement.
> - **Pour un jeu de société où l'on argumente à tour de rôle** : **le dernier beau parleur**, de 1 à 8 joueurs. Les joueurs proposent leurs arguments autour d'un scénario, puis se défaissent de leurs cartes en repérant les arguments fallacieux employés par les autres — on y apprend surtout à ne pas en commettre.
> - **À quatre joueurs, en deux équipes** : **la parlote coinchée**. Chaque équipe reçoit une main de cartes qu'elle utilise à tour de rôle sur un scénario tiré au sort ; le niveau de spécificité des cartes détermine leur force, et deux couleurs, dites d'atout, peuvent être jouées à tout moment et l'emportent sur les autres. On y apprend à évaluer la spécificité d'un argument et à coopérer.

Chaque ligne est tirée du texte servi de chaque jeu (le résumé et le matériel, mesurés §1) ; les **nombres de joueurs** sont ceux que la page affiche et que l'instrument confronte aux cartes.

### 2.3 Les règles imprimables — trois voies, l'owner tranche

La page n'a aujourd'hui **aucun** lien vers un document de règles (constat 2), et les pages de jeu **annoncent** déjà un téléchargement de carte mémo sans lien derrière. Ce que la mesure permet d'établir :

- la release `v2.1.0-review` publie **80 fichiers**, tous des cartes — **aucun document de règles** ;
- la page Téléchargements sert **cinq** fichiers (deux PDF, deux archives d'images, une carte mentale) — **aucun document de règles** ;
- l'application porte les étiquettes « Carte mémo » et « Télécharger la carte mémo », et le champ `Memo` est renseigné **pour un seul jeu** (l'école des menteurs, 278 caractères) ; il est **vide** pour le moulin à baratin (ligne présente, **0 caractère**) et **absent** des trois autres (bingo, beau parleur, parlote — **aucune ligne `Memo`**) — et les pages de jeu suivent la même distribution (seule celle de l'école des menteurs affiche l'étiquette « carte mémo », §1, constat 2) ;
- les cartes mémo existent dans le dépôt (`Cards/Memo/`, `Generation/CardPen/Memo`) mais **aucun fichier imprimable** n'en est publié.

> [à confirmer par l'owner : quelle est la « règle imprimable » que la page doit proposer ?]
>
> - **Voie A — publier un PDF des règles par jeu** et le lier depuis chaque page de jeu. Cela suppose de produire et de publier un fichier : hors de la portée de cette lane, et le format est à définir.
> - **Voie B — câbler la carte mémo** que les pages annoncent déjà : publier la carte mémo de chaque jeu et relier le bouton « Télécharger la carte mémo ». Le champ `Memo` n'est renseigné que pour l'école des menteurs : il est vide pour le moulin et absent des trois autres — les quatre autres jeux auraient d'abord leur carte mémo à écrire.
> - **Voie C — ne rien lier**, et retirer des pages de jeu la promesse « Vous pouvez télécharger la carte mémo suivante pour retrouver facilement les règles. », qui est aujourd'hui seguida d'aucun lien.
>
> Quelle que soit la voie retenue, le paragraphe du §2.1 ne part pas en ligne avec le trou.

## 3. Le texte des règles reste intact

Ce que ce grain **ne touche pas**, et qui est vérifié tel quel :

- les cinq résumés (`Summary`), les cinq pages de jeu (`Material`, `Installation`, `Content`, `Variants`, `Memo`) : **aucune cellule de l'app 60 n'est écrite par cette PR** ;
- les cinq pages de détail `/Règles/details/…/mid/602` : leur contenu est le texte des règles, réécrit par le owner s'il le veut, jamais par cette lane ;
- le lien vers l'école des menteurs, déjà présent dans l'introduction (ancre exacte : `<a href="/R%C3%A8gles/details/l-ecole-des-menteurs/mid/602" target="_blank" rel="noopener">`), est **reconduit tel quel** dans la proposition du §2.1 : la proposition porte l'ancre, pas seulement le texte en gras — l'appliquer en gras seul supprimerait le lien.

Ce que la comparaison site ↔ cartes imprimées établit au passage, et que ce grain constate sans le modifier : les sections servies correspondent section par section aux sections des cartes (école **15** sections, bingo **7**, beau parleur **9**, moulin **10**, parlote **10**), et les **compteurs de joueurs concordent** — 5/5 en français, 40/40 sur les 8 langues au relevé de #1502. L'instrument indique aussi, par son contrôle « par rang », que l'appariement par position produirait **2 faux écarts** : l'ordre du site et celui des cartes diffèrent (moulin/parleur inversés), c'est le titre qui apparie.

## 4. Ce qui n'est pas vérifié, et ce que l'owner doit décider

**À décider par l'owner** (rien ne part en ligne sans sa lecture) :

1. L'introduction du §2.1 convient-elle ? (le texte actuel est conservé, sauf l'ajout du renvoi au guide)
2. Le guide du §2.2 : les cinq situations proposées sont-elles les bonnes ? L'owner connaît ses publics, la page ne les connaît pas.
3. Les règles imprimables : voie A, B ou C (§2.3) ?
4. Le guide est-il un tableau ou une liste de paragraphes ?

**Non vérifié par cette lane :**

- **Aucune base n'a été lue ni écrite** : la page publique a été lue en GET, le registre en lecture locale sur les **blobs git** de `master` (jamais l'arbre de travail).
- **Le rendu après injection n'est pas mesuré** : la mise en page du guide (un bloc de plus dans la colonne) n'est pas vérifiée.
- **L'emplacement du nouveau bloc** (module, position dans la colonne) n'est pas tranché : il dépend de la page servie, dont la structure est celle de deux modules de contenu (603 et 602) plus le pied et le formulaire.
- **Les sept autres langues** ne sont pas re-mesurées ici ; l'instrument les rejoue sur demande (`python -I docs/corpus/rules-site-vs-cards.py --langs fr,en,ru,pt,es,ar,fa,zh`).
- **Les fichiers de carte mémo** ne sont pas vérifiés : leur existence, leur format et leur publication ne sont pas établies ici.
- **Le nombre de joueurs** n'est pas une cellule du registre (§1, constat 3) : il ne peut donc pas être corrigé depuis le registre, et ne l'est pas.

## 5. Sources

- Page Règles publique et les cinq pages de jeu, relevées le 2026-12-04 en lecture seule, **avec les deux agents HTTP** (`/Règles` : 38 638 octets avec l'agent par défaut de `curl`, 39 363 avec `-A "Mozilla/5.0"` ; détail, dans l'ordre du tableau du §1 — 29 605 / 22 716 / 22 605 / 22 699 / 24 449 octets avec l'agent de `curl`, 30 330 / 23 441 / 23 330 / 23 424 / 25 174 avec l'agent navigateur). L'écart entre les deux agents est **mesuré sur les six pages : 725 octets à chaque fois** — le bloc de postback (`__EVENTTARGET`, `__EVENTARGUMENT`, `__doPostBack`, `WebResource.axd` : 3 / 3 / 1 / 1 occurrences avec l'agent navigateur, 0 avec l'autre ; 18 → 20 scripts sur les pages de détail, 20 → 22 sur `/Règles`). La variation **ne vient pas** des jetons anti-forgery, dont la longueur est constante (348 / 112 / 8 caractères). Le **texte visible est stable**, 3 672 caractères sur huit requêtes rapprochées puis sur douze autres — *scripts et styles retirés, balises retirées, entités décodées, espaces réduits* ; sans le retrait des scripts et des styles : 4 163 caractères sur le rendu de 38 638 octets, 4 166 sur celui de 39 363 — l'écart est l'enveloppe CDATA d'un script de postback. Les nombres **38 594 et 39 319** cités dans la première version sont ces deux rendus **comptés en caractères** (44 octets multi-octets de moins), non des tailles en octets.
- Registre `docs/dnn-localization/eav-content.csv` : app 33 (cellule `2538A3F0-…`, champ `Text`), app 60 (les cinq jeux : `Title`, `Summary`, `Material`, `Installation`, `Content`, `Variants`, `Memo`, `UrlKey` ; et les étiquettes de sections de l'application).
- [`docs/corpus/rules-site-vs-cards.py`](../../corpus/rules-site-vs-cards.py) — instrument #1502 : compteurs de joueurs des 8 langues × 5 variantes et matrice de correspondance pages Règles ↔ 15 cartes imprimées.
- Release `v2.1.0-review` — liste des 80 fichiers publiés, mesurée le 2026-12-04.
- [`pages/telechargements.fr.md`](telechargements.fr.md) — les cinq fichiers servis par la page Téléchargements (grain P24-84, PR #2488).
- Règles communes d'écriture : [`docs/publication/articles/README.md`](../articles/README.md).
- Issue #2472 (état et chemin de clôture), Épic #2173.
