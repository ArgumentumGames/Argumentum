# Acheter le jeu — texte français de la fiche produit

**Épic :** #2173 · **Grain :** P24-86 · **Issue :** #2472 · **Lane :** po-2024 · **Date :** 2026-12-04
**Cible :** fiche produit `NBrightBuy` (produit `ItemId 130`, rangée de langue `PRDLANG 131` `fr-FR`) — copie versionnée dans `docs/dnn-localization/458-buy-the-game-item131-pivot.csv` · **Page servie :** `https://www.argumentum.games/Acheter-le-jeu/Detail/catid/140/eid/130/le-jeu-de-cartes-argumentum`

Ce fichier est la source française de la fiche « Acheter le jeu ». Il ne part pas en ligne : l'owner le lit, puis le texte entre dans la fiche, passe dans la chaîne de traduction de #2182, et web2 l'injecte après un essai à blanc publié et le feu vert d'ai-01. **Le texte des règles et le contenu des cartes ne sont pas touchés** (`AGENTS.md` §7).

## 1. Ce que la page sert aujourd'hui (mesuré)

Relevé du 2026-12-04 sur la page publique, en lecture seule (`curl -sS -L` sur l'URL ci-dessus) : **39 906 octets** avec un agent navigateur (`-A "Mozilla/5.0"`), **39 181 octets** avec l'agent par défaut de `curl` — l'écart de **725 octets** est le bloc de postback du site (deux champs cachés `__EVENTTARGET` / `__EVENTARGUMENT`, le script `__doPostBack`, un appel `WebResource.axd` : 3 / 3 / 1 / 1 occurrences avec l'agent navigateur, 0 avec l'autre ; 29 scripts contre 27), **pas** une variation d'une requête à l'autre ; **1 990 caractères** de texte visible (scripts et styles retirés, balises retirées, entités décodées, espaces réduits), **identiques sur les deux rendus** (même empreinte du texte extrait) ; trois délimiteurs de modules (630, 620, 633).

- fil d'Ariane : **« Cartes »** (catégorie 140) ; titre **« Le jeu de cartes Argumentum »** ;
- résumé : « Argumentum est un jeu de cartes dans lequel les joueurs vont à tour de rôle essayer de faire deviner une carte d'argument fallacieux aux autres joueurs, au cours d'une saynète d'improvisation. » ;
- prix affiché : **« à partir de 25,00€ »** ; **trois modèles** : « Argumentum V1 » (34,00€), « Argumentum V1 lot de 10 » (300,00€), « Argumentum V1 - sans envoi » (25,00€) ;
- **deux images** (la boîte, les cartes) ; deux onglets : **« En savoir plus »** et **« Modèles »** ;
- **« Pas de stock disponible »** : **5 occurrences** (1 sur l'image, 1 sous le prix, 3 sur les modèles).

Cinq constats mesurés :

1. **Le texte servi est celui du pivot versionné, à trois écarts près.** Comparaison mot à mot de la description servie et de la valeur `fr` du pivot [`458-buy-the-game-item131-pivot.csv`](../../dnn-localization/458-buy-the-game-item131-pivot.csv) (682 caractères visibles côté servi, 676 côté pivot) : **trois différences seulement** — les marqueurs `## ` et ` ##` de part et d'autre d'« En Rupture », et « scenarii » sans accent là où le pivot porte « scénarii ». Tout le reste est identique.
2. **Les marqueurs `##` sont visibles par le visiteur.** La fiche les porte en clair (`<h2><strong>## En Rupture ## …`) et le module les rend tels quels : la page affiche « **Modèles ## En Rupture ##** Nous vous prions de nous excuser… ». C'est un des deux défauts de fiche déjà relevés par l'issue #1188 — **ici il est remesuré, sur la page servie**, et non repris d'une note.
3. **La fiche n'est pas dans le registre EAV.** « En Rupture » compte **0 occurrence** dans `docs/dnn-localization/eav-content.csv` (l'app 33 des contenus du site) : la fiche vit dans le module `NBrightBuy` de la base, hors du registre ; le dépôt n'en garde qu'un **pivot préparé le 2026-11-03 par po-2023 et jamais appliqué en base**. Le dépôt et la page ne sont donc pas deux versions du même texte : le dépôt est une source préparée, la base est l'état servi.
4. **La boutique sert le français quelle que soit la langue demandée.** `https://www.argumentum.games/en/Acheter-le-jeu/Detail/catid/140/eid/130/le-jeu-de-cartes-argumentum` **redirige une fois** vers l'URL sans préfixe de culture et sert **la même page** (39 906 octets, « En Rupture » ×1, « Le jeu de cartes Argumentum » ×4). Le lien de menu des deux accueils pointe déjà cette route sans culture. C'est le comportement relevé le 2026-11-03, toujours vrai.
5. **Un libellé allemand subsiste dans la page, mais il n'est pas dans les données de la fiche.** `<a id="to-shine-to-top" href="#" title="Nach oben">` — l'ancre « retour en haut » du **skin** (2shinebs5). Elle n'apparaît pas dans le texte visible, mais elle est dans le HTML et s'affiche en infobulle. C'est le second des deux défauts de fiche de #1188 : sa **source** est le skin, pas la fiche produit — la correction ne se fait pas dans cette fiche. **Ce n'est pas une question pour l'owner** : la coordination verse ce libellé sur #458 comme **grain de site** (décision du 2026-12-04, lecture du fusionneur sur cette PR) ; il ne figure donc pas au §4.

Deux points relevés au passage, signalés sans être corrigés :

- dans la fiche française, le lien « taxonomie des arguments fallacieux » pointe `fallacies_fr.html` (page française) et le lien « plusieurs langues » pointe `fallacies_en.html` (page anglaise) ;
- la fiche annonce **70 cartes « argument », 78 cartes « scénario », 5 cartes « mémo »**, soit **153 cartes** ; l'archive des cartes numériques servie pour la page Téléchargements contient **157 fichiers PNG**. **Les deux chiffres ne se contredisent pas : ils ne comptent pas le même objet.** Les 157 PNG sont l'**image web de la taxonomie** — mesuré le 2026-12-04 par cette lane, en lisant le **dossier central** de l'archive par requêtes `Range` (sans téléchargement complet) : **159 entrées**, soit 1 dossier `Fallacies-Web/`, **157 PNG** et 1 `desktop.ini` ; les PNG se répartissent en **7 couvertures de famille** (`1_insuffisance.png` … `7_obstruction.png`) et **150 fiches numérotées** (2 à 6 niveaux de points dans le nom), **sans aucune carte de scénario ni carte mémo**. Les 153 de la fiche décrivent la composition d'un **deck physique** (70 + 78 + 5).

## 2. Les textes de la fiche

| Élément | Valeur servie (2026-12-04) | Où elle vit | Ce que cette PR propose |
|---|---|---|---|
| `txtproductname` | Le jeu de cartes Argumentum | `PRDLANG 131` | **inchangée** |
| `txtsummary` | Argumentum est un jeu de cartes dans lequel… improvisation. | `PRDLANG 131` | **inchangée** |
| `description`, 1er paragraphe | « ## En Rupture ## Nous vous prions de nous excuser pour le retard de sortie de la nouvelle version. » | `PRDLANG 131` | **marqueurs `##` retirés** (§3.1) |
| `description`, 2e paragraphe | « Argumentum 2.0 contiendra 2 fois plus de cartes de scenarii… » | `PRDLANG 131` | **« scenarii » → « scénarii »** (§3.1) |
| `description`, 3e et 4e paragraphes | le jeu en une saynète, « Un moment transgressif et jubilatoire, de la rhétorique et du FUN. », la composition des paquets | `PRDLANG 131` | **inchangés** |
| légende image 1 | « La boite du jeu Argumentum » | `PRDLANG 131` | **« boite » → « boîte »** (§3.1) |
| légende image 2 | « Les cartes du jeu Argumentum » | `PRDLANG 131` | **inchangée** |
| noms des modèles | Argumentum V1 · Argumentum V1 lot de 10 · Argumentum V1 - sans envoi | rangées de modèle de la fiche | **inchangés** : ce sont des identifiants de déclinaison, laissés en français par décision du 2026-11-03 |
| prix | 34,00€ · 300,00€ · 25,00€ | base | **hors périmètre** : ni lu ni écrit par cette lane |
| « Pas de stock disponible », « En savoir plus », « Modèles », « Retour », « Cartes » | chaînes du module et de la catégorie | ressources du module `NBrightBuy` | **hors périmètre de la fiche** : à trancher dans le module, pas ici |

## 3. Les retouches proposées

### 3.1 Les trois corrections de forme

**Ces trois corrections sont typographiques : elles sont appliquées sans arbitrage** (`AGENTS.md` §7 — la typographie, accents compris, se corrige toujours, sans demander ; décision de coordination du 2026-12-04, révisable par l'owner). Les marqueurs `##` sont retirés, l'accent de « scénarii » est rétabli, « boite » devient « boîte ». **Elles ne sont donc pas des questions** : le §4 ne les pose pas. Ce qui reste à l'arbitrage de l'owner, c'est la **phrase** d'annonce de la 2.0 (§4, point 1).

*Paragraphe d'ouverture de la description —* actuel :

> ## En Rupture ## Nous vous prions de nous excuser pour le retard de sortie de la nouvelle version.

*proposé :*

> En Rupture — Nous vous prions de nous excuser pour le retard de sortie de la nouvelle version.

*(Les marqueurs `##` sont une syntaxe de titre Markdown : le module de la boutique rend le HTML tel quel et les affiche donc au visiteur. Le tiret remplace la marque retirée.)*

*2e paragraphe —* actuel : « Argumentum 2.0 contiendra 2 fois plus de cartes de **scenarii** et de la taxonomie des arguments fallacieux, et sortira dans plusieurs langues. »

*proposé :* « Argumentum 2.0 contiendra 2 fois plus de cartes de **scénarii** et de la taxonomie des arguments fallacieux, et sortira dans plusieurs langues. »

*(L'accent manque dans la fiche servie ; le pivot du dépôt porte déjà la forme accentuée. **Rétablir l'accent est une correction typographique**, appliquée sans arbitrage. La phrase elle-même — l'annonce de la 2.0 — n'est pas de la typographie et reste à l'arbitrage de l'owner, voir §4, point 1.)*

*Légende de la première image —* actuel : « La **boite** du jeu Argumentum » · proposé : « La **boîte** du jeu Argumentum ». *(La légende apparaît dans l'image principale et dans la vignette ; la correction est typographique.)*

### 3.2 Ce que le grain ne retouche pas

Les **noms de modèles** restent en français : « Argumentum V1 », « lot de 10 », « - sans envoi » sont des **identifiants de déclinaison** attachés au flux de commande, et les traduire changerait des libellés de SKU. C'est une exclusion nommée le 2026-11-03, à lever seulement par arbitrage explicite.

## 4. Ce qui n'est pas vérifié, et ce que l'owner doit décider

**Ne sont pas des questions de ce fichier** : les marqueurs `##` et l'accent de « scénarii » (§3.1 — corrections typographiques, appliquées sans arbitrage) et le libellé « Nach oben » (§1, constat 5 — grain de site, versé sur #458). Les **153** cartes de la fiche et les **157** PNG de l'archive ne sont pas non plus une question : ce sont deux objets différents (§1, dernier point).

**À décider par l'owner** (rien ne part en ligne sans sa lecture) :

1. **L'annonce de la version 2.0** (« 2 fois plus de cartes de scénarii », « sortira dans plusieurs langues ») : elle est servie sans date et sans lien. La phrase reste-t-elle, et le lien « plusieurs langues » doit-il pointer sur la page française ou sur une page qui annonce les langues ?
2. **Le double état du stock** : la page dit « Pas de stock disponible » (5 fois) et « En Rupture » dans la description. Les deux formulations restent-elles, ou n'en reste-t-il qu'une ?
3. **La fiche est-elle française seulement ?** Elle l'est de fait : la route `/en/…` redirige vers la page française. La boutique doit-elle le rester, ou le lien de menu et l'onglet doivent-ils reprendre la culture demandée — auquel cas la fiche en-US du pivot devient le sujet d'un autre grain (§1, constat 4) ?
4. **La fiche décrit-elle le jeu V1 réellement en vente, ou faut-il la réécrire pour la v2 ?** Question fermée — **a)** la fiche décrit le jeu V1 en vente et reste telle quelle ; **b)** la fiche est à réécrire pour la v2, et son sujet devient celui d'un autre grain. Ce qui la motive : la fiche s'intitule « Argumentum V1 » et annonce **70 cartes « argument »**, tandis que le deck de la v2 en compte **175** — *mesuré le 2026-12-04 sur le blob `master` de la taxonomie : 175 des 1 408 rangées portent une `carte` non vide (`python -I` sur `git show origin/master:"Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"`, module `csv`) ; même compte épinglé par le contrat CI `PdfDeckCountContractTests`, à 175 depuis #1288*.

**Non vérifié par cette lane :**

- **Aucune base n'a été lue ni écrite** : la page publique l'a été en lecture seule, le dépôt en lecture locale. L'injection et la publication appartiennent à web2.
- **Les prix, le stock et les modèles** viennent de la base et n'ont pas été relus ; ils ne sont mesurés que tels que la page les affiche.
- **Le rendu après injection n'est pas mesuré** : la fiche est rendue par le module `NBrightBuy`, et la mise en page des onglets et des modèles n'est pas vérifiée ici. La liste des modèles est injectée par le navigateur : le HTML livré porte une balise `<select>` vide.
- **Les sept autres langues** ne sont pas servies par cette route (§1, constat 4) ; leur fiche, elle, existe déjà dans la base (rangées `PRDLANG` en-US, traduites en 2023 d'après une version française plus ancienne — voir §5).
- **Les chiffres du §1 valent pour le 2026-12-04** : prix, stock et disponibilité changent.

## 5. Sources

- Fiche « Acheter le jeu » publique, relevée le 2026-12-04 en lecture seule ; la variante `/en/…` relevée le même jour (une redirection).
- [`458-buy-the-game-item131-pivot.csv`](../../dnn-localization/458-buy-the-game-item131-pivot.csv) — le texte FR versionné de la fiche (source du §1, constat 1).
- [`458-buy-the-game-item131-enus-2026-11-03.md`](../../dnn-localization/458-buy-the-game-item131-enus-2026-11-03.md) — l'inventaire de la fiche (produit 130, rangées de langue 131 / 148 / 149, `NBrightBuyLang`), l'exclusion des noms de modèles, la redirection de la route `/en/`, la lettre morte des deux rangées en-US de 2023.
- [`1188-dossier-arbitrage-canal.md`](../../distribution/1188-dossier-arbitrage-canal.md) — les deux défauts de fiche (`## En Rupture ##`, « Nach oben »), ici remesurés sur la page servie (§1, constats 2 et 5) ; la boutique y est notée **dormante**.
- [`458-grain-crlf-accueil-acheter-2026-11-03.md`](../../dnn-localization/458-grain-crlf-accueil-acheter-2026-11-03.md) — le contenu de la fiche 131 et les retouches de forme déjà identifiées.
- Règles communes d'écriture : [`docs/publication/articles/README.md`](../articles/README.md).
- Issue #2472 (état et chemin de clôture), Épic #2173.
