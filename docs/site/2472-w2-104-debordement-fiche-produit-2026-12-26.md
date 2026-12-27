# W2-104 — le reste de 3 px de defilement horizontal sur la fiche produit

**Date :** 2026-12-26 · **Lane :** `myia-web2:Argumentum` · **Issue :** [#2472](https://github.com/ArgumentumGames/Argumentum/issues/2472) · **Demande :** ai-01, file du 26/12 12:50Z sur [#458](https://github.com/ArgumentumGames/Argumentum/issues/458#issuecomment-8093422813), point 5 : « W2-104 (#2472), après la pose de W2-100 : le reste de 3 px de défilement horizontal sur la fiche produit. À mesurer à 390 px **et** sur écran large avant de choisir la règle ; ne pas masquer le débordement. »

**Host de mesure :** `https://www.argumentum.games` (la production). Jamais `dnn.argumentum.myia.io` (preprod po-2023).

**Pages lues :** `/Acheter-le-jeu` sert la fiche produit (`…/Acheter-le-jeu/Detail/catid/140/eid/130/le-jeu-de-cartes-argumentum`, 1 `.productdetail`, 0 `.productlist`, 0 `.product`).

---

## 1. Ce qui est mesure avant correctif

Instrument : navigateur (Playwright), en-tetes et feuilles de style lus dans le CSSOM de la page servie, **cache navigateur vide** (voir §5). Fenetre 390 x 844 :

| Mesure | Valeur |
|---|---|
| Largeur utile (`documentElement.clientWidth`) | **375 px** |
| `scrollWidth` du document | **378 px** → **3 px de debordement** |
| `.container` | left 0 → right 375, `padding-left/right: 12px`, `--bs-gutter-x: 1.5rem` |
| `.productdetail` | left 12 → right 363 |
| `.productdetail > .row` | **left -3 → right 378** (largeur 381), `margin-left/right: -15px`, `--bs-gutter-x: 30px` |
| Colonnes `col-4` / `col-8` | -3 → 124 / 124 → 378, `padding` 15 px de chaque cote |
| `.purchasing` et sa `.row` | 139 → 363 ; la ligne 124 → 378 (`col-3` a `width:100%` de W2-100 : 124 → 378, 254 px) |
| Titre `h1` | 12 → 363 |
| Image / prix / bouton « Retour » | 12 → 109 (97 px) / 139 → 363 (224 px) / 274,1 → 363 |
| Ruban `.outofstock` | 124 → 378 (254 px) |

**Cause (regles effectivement chargees, `theme.min.css` de la peau 2shineBS5)** :

```css
.row { --bs-gutter-x: 30px; margin-left: calc(-0.5*var(--bs-gutter-x)); margin-right: calc(-0.5*var(--bs-gutter-x)); }   /* -> -15 px */
.container, .container-fluid, … { --bs-gutter-x: 1.5rem; padding-right: calc(var(--bs-gutter-x)*.5); padding-left: calc(var(--bs-gutter-x)*.5); }   /* -> 12 px */
```

La `.row` tire ses marges negatives de **sa** gouttiere (30 px → -15 px) alors que le conteneur padde de la **sienne** (1,5 rem → 12 px) : la ligne depasse de 3 px de chaque cote. Sous 576 px le conteneur occupe toute la largeur utile : les 3 px de droite font defiler la page.

**Balayage des largeurs** (meme page, avant correctif) :

| Fenetre | Largeur utile | `scrollWidth` | Debordement | Padding du conteneur |
|---:|---:|---:|---:|---:|
| 360 | 345 | 348 | **+3** | 12 px |
| 390 | 375 | 378 | **+3** | 12 px |
| 414 | 399 | 402 | **+3** | 12 px |
| 576 | 561 | 561 | 0 | 12 px (conteneur centre, 540 px) |
| 768 | 753 | 753 | 0 | 12 px (720 px) |
| 992 | 977 | 977 | 0 | 12 px (960 px) |
| 1200 | 1185 | 1185 | 0 | 12 px (1 140 px) |
| 1399 | 1384 | 1384 | 0 | 12 px |
| 1400 | 1385 | 1385 | 0 | **45 px** (`@media (min-width:1400px)` de la peau) |
| 1440 | 1425 | 1425 | 0 | 45 px (conteneur 1 320 px, 52,5 → 1 372,5) |
| 1920 | 1905 | 1905 | 0 | 45 px |

**Ecran large** : aucun debordement (`scrollWidth` = largeur utile) ; a 1440 px la `.row` va de 82,5 a 1 342,5 dans un conteneur 52,5 → 1 372,5 : la marge centree du conteneur absorbe les 3 px. Le defaut n'existe que sous 576 px.

## 2. Les deux regles candidates, mesurees par injection

CSS candidat injecte dans la page servie (meme fenetre 390 x 844, memes conditions) ; **aucune** des deux ne masque le debordement (`scrollWidth` revient a 375 par la geometrie de la ligne, pas par un `overflow`).

| Mesure a 390 px | Avant | C1 : `.row {margin-left:-12px; margin-right:-12px}` | C2 : `.row {--bs-gutter-x: 1.5rem}` (retenue) |
|---|---|---|---|
| `scrollWidth` | 378 | **375** | **375** |
| `.productdetail > .row` | -3 → 378 | 0 → 375 | 0 → 375 |
| Image | 12 → 109 (97 px) | 15 → 110 (95 px) | **12 → 113 (101 px)** |
| Prix | 139 → 363 (224 px), top 794,9 | 143 → 357 (214 px), **top 818,9** | **137 → 363 (226 px), top 794,9** |
| Bouton « Retour » | 274,1 → 363, top 709,7 | 268,1 → 357, top 733,7 | **274,1 → 363, top 709,7** |
| Ruban `.outofstock` | 124 → 378 | 128 → 372, top 899,9 | 125 → 375, top 875,9 |
| Padding des colonnes | 15 px | 15 px | 12 px |

- **C1** ramene la ligne dans le viewport mais decale le contenu de 3 px vers l'interieur (image a 15 au lieu de 12, prix a 357 au lieu de 363) et **le prix passe sur une ligne de plus** : `top` du prix 794,9 → 818,9, bouton 709,7 → 733,7, ruban 875,9 → 899,9 (la page grandit d'environ 24 px).
- **C2** donne a la `.row` la gouttiere du conteneur (`--bs-gutter-x: 1.5rem`, celle que la peau declare sur `.container`) : ses marges negatives egalent le padding du conteneur (12 px), la ligne occupe 0 → 375, et **le contenu garde son alignement a 12 px** (image left 12, prix right 363, bouton a sa place, aucun changement vertical). Seule la gouttiere entre colonnes passe de 30 a 24 px (padding des colonnes 15 → 12 px).
- **C2 aux autres largeurs** : 360 → 345/345 (0), 414 → 399/399 (0), 576 → 561/561 (inchange), 1440 → 1 425/1 425 et `.row` right 1 342,5 (inchange) : la regle est sous `@media (max-width:575.98px)` seulement.

**Regle retenue : C2.**

## 3. Le correctif

Fichier : `DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css` (+12 lignes, 0 suppression).

```css
@media (max-width:575.98px) {
  .nbs .productdetail .row {--bs-gutter-x: 1.5rem;}
}
```

- Blob avant (`origin/master` `0de2e4dd`) : 8 025 o, sha256 `a82d6f1d1d3191fde55deed44135282d11e26e6dbdd73eb047da0d320f4e729f`.
- Blob apres (octets LF) : 8 752 o, sha256 `16073ecfa60b134738f39b6393f39f87aea4a14e67d0201a01ca07e6981023e4`.
- La peau `2shineBS5` n'est pas touchee : son defaut de gouttiere est commun au site ; la regle est limitee aux lignes de la fiche produit NBrightBuy.

## 4. La garde (banc)

`tools/test_2472-w2-104-debordement-fiche-produit.py` — stdlib, hors ligne, 3 tests, 3 gardes + leurs mutations :

| Garde | Ce qu'elle epingle |
|---|---|
| `garde-ligne-gouttiere-conteneur` | sous `@media (max-width:575.98px)`, `.nbs .productdetail .row` prend `--bs-gutter-x: 1.5rem` |
| `garde-gouttiere-de-la-peau` | la premisse dans `theme.min.css` de la peau : `.row` 30px, `.container` 1.5rem, padding a la moitie de la gouttiere |
| `garde-sans-masquage` | aucun `overflow` / `overflow-x` sur un selecteur `productdetail` du theme |

- **Sur la branche** : 3 tests, **OK** (0,2 s). Les commentaires CSS sont retires avant lecture.
- **Controle inverse** : chaque garde a sa mutation dans une copie jetable ; les 3 mutations echouent sur la garde nommee.
- **Controle sur `master` intact** (copie de l'outil, CSS de `origin/master`) : `garde-ligne-gouttiere-conteneur` **rouge**, les deux gardes de couplage passent.
- Le banc de W2-100 (`tools/test_2472-w2-100-mobile-articles.py`) reste **vert** (3 tests OK) apres l'ajout.

## 5. Observation hors correctif — le cache du CSS

`https://www.argumentum.games/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css` est servi avec `Cache-Control: public, max-age=31536000` (1 an), `Last-Modified: Sat, 26 Dec 2026 00:00:19 GMT` (date de la pose W2-100), sans parametre de version dans le lien.

Mesure : un profil de navigateur qui avait charge la page **avant** la pose W2-100 a reaffiche l'ancien CSS sans revalidation (`scrollWidth` 402 px, `col-3` 63,5 px, aucune regle W2-100 dans le CSSOM) ; apres vidage du cache seulement, le CSS servi (8 025 o, `a82d6f1d…`, `W2-100` present) est lu et la mesure est 378 px. Un visiteur de retour qui a en cache l'ancien CSS ne voit donc pas le correctif avant expiration ou rechargement force. Le temoin d'apres pose doit **vider le cache**. Non traite ici (versionnage du lien = geste a part).

## 6. La pose (a faire sur feu vert nomme)

Un seul fichier a recopier dans l'arbre servi (`staging-1041/DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css`, chemin de l'arbre servi dans la fiche de la lane), droits conserves (`/reset` puis re-mesure). CSS statique : pas de recyclage, pas d'`iisreset`, aucun ecrit sur la base.

Temoin d'apres pose (navigateur, **cache vide**) sur `https://www.argumentum.games/Acheter-le-jeu` : a 390 px `scrollWidth` = `clientWidth` = 375 (0 debordement), `.row` 0 → 375, image left 12, prix right 363 ; a 360 et 414 : 0 ; a 1440 : inchange ; sha256 servi = `16073ecf…`.

## 7. Ce qui n'a pas ete verifie

- Aucune pose : la mesure d'apres est faite par **injection** du CSS candidat dans la page servie, pas par le fichier pose.
- Les 8 langues : seul le fr a ete mesure ; la regle est symetrique gauche/droite mais le rendu ar/fa (RTL) n'a pas ete vu.
- La liste des produits : `/Acheter-le-jeu` sert la fiche produit (0 `.productlist`, 0 `.product`), aucune page de liste n'a ete atteinte.
- Les autres pages du site : l'accueil a 14 `.row` qui vont jusqu'a 378 px mais `scrollWidth` 375 (un ancetre les contient ; non qualifie) ; hors grain.
- Le mecanisme du cache (§5) est mesure sur un seul profil de navigateur ; la duree reelle pour un visiteur n'est pas mesuree.

*web2*
