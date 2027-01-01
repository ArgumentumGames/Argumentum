# W2-121 — les 183 illustrations posées dans l'application 2sxc du portail 1 (#2812)

**Pose du 2027-01-01, 01:12Z→01:20Z, sur feu vert nommé d'ai-01 (post de 01:07Z).** Ajout seul : le dossier
`images/` de l'application `Argumentum` du portail 1. Rien n'est supprimé, rien n'est renommé, aucun autre
dossier n'est touché.

## Ce qui a été posé

Les copies allégées de la page d'une fiche, fabriquées par l'outil du dépôt depuis `master` à `b9331a5a` :

```
python -I -X utf8 tools/2812-a01-26-illustrations.py --out <dossier hors de l'arbre servi>
```

- **183 fichiers** : 182 images de sophisme (`images/fallacy/<PK>.png`, la clé de la fiche) et
  1 image de vertu (`images/virtue/0.png`, la même pour toutes — le jeu imprimé n'en a qu'une).
- **17 898 707 octets** en tout (17,1 Mo), chaque image posée sur la couleur de sa famille pour sept
  familles sur sept — la transparence remplacée, pour que l'image partagée telle quelle ne prenne pas un
  fond noir.
- **Aucune carte sans image** ; **6 images du jeu sans fiche, laissées de côté et nommées** par l'outil
  (`python -I -X utf8 tools/2812-a01-26-illustrations.py --check` rend la liste complète) :
  `1.2.1.2.alt.png`, `2.3.1.1.8.png`, `4.2.1.5.1.png`, `6.1.3.1.1.2.png`, `6.3.1.3.1.png`, `7.2.1.6.png`
  (variantes et feuilles sans rangée de deck — l'outil ne fabrique que ce que le CSV du deck nomme).
- Prérequis du poste : Pillow (`pip install Pillow`), absent du poste avant la pose, installé pour
  l'occasion.

## Comment la copie s'est faite

- Le dossier `images/` **n'existait pas** dans l'application : la comparaison des noms avant copie a
  rendu **0 nom déjà pris** — les 183 fichiers sont tous des ajouts, aucun n'a été écrasé.
- Copie fichier par fichier, refus de l'écrasement, aucun dossier supprimé ni renommé, dans
  `Portals/1/2sxc/Argumentum/images/` de l'arbre servi — le chemin que la vue
  `_FallacyDetail_Root.cshtml` lit (`App.Folder.Url + "/images/" + kind + "/" + key + ".png"`, contrôlé
  par `File.Exists(MapPath(url))` avant l'affichage).

## Preuves (mesurées après la pose)

- **Empreintes** : les 183 sha256 du dossier fabriqué et ceux du dossier servi sont **identiques deux à
  deux** ; le total d'octets lu sur l'arbre servi (17 898 707) égale celui du dossier fabriqué.
- **Droits** : les fichiers copiés héritent du dossier parent les entrées de lecture des deux pools
  d'applications (inherited ACEs du dossier `Argumentum` de l'arbre servi) — les fichiers sources, hors
  de l'arbre servi, n'en portaient pas ; la copie les a repris du parent, non du fichier source.
- **Lecture anonyme sur trois adresses** (sans compte ni en-tête d'authentification), toutes **200,
  `image/png`** :
  - `Portals/1/2sxc/Argumentum/images/fallacy/1.png` — 127 567 o ;
  - `Portals/1/2sxc/Argumentum/images/fallacy/989.png` — 53 344 o ;
  - `Portals/1/2sxc/Argumentum/images/virtue/0.png` — 47 865 o.
- **Accueil et `/Règles` relus à 200** juste après la pose (83 980 o et 40 083 o), sans changement
  d'état visible.
- **Cache des images** (relevé le 01/01 après la pose) : les trois adresses d'images rendent
  `Cache-Control: public,max-age=31536000` — **un an**. Une image **remplacée sous le même nom** restera
  donc l'ancienne chez les visiteurs déjà venus ; le jour où une image change, son adresse devra changer
  aussi. `Content-Type: image/png`, `X-Content-Type-Options: nosniff`, `ETag` et `Last-Modified` présents ;
  la CSP servie est toujours en `Report-Only` (en-tête `Content-Security-Policy-Report-Only`).

## Ce que cette pose ne prouve pas

- **Aucune page de fiche n'a été lue avec son image rendue** : la page d'essai A01-26 est réservée aux
  administrateurs, et la vraie page publique n'existe pas encore au moment de la pose. Les trois lectures
  HTTP prouvent que les adresses des images seules se servent, pas qu'un visiteur voit l'image dans sa
  page. *(ai-01 a mesuré le contraire depuis un compte d'administrateur, le 01/01 : les pages `/Sophismes`
  et `/Vertus`, posées à 01:13Z, montrent bien l'image rendue — en français à 1280 points et en russe sur
  un téléphone. Cette lecture n'est pas la mienne ; elle vaut pour le compte qui l'a faite.)*
- La **taille affichée** (640 px de côté) et le **fond de couleur** n'ont pas été rejoués dans un
  navigateur : c'est l'outil du dépôt, relu par son contrat CI, qui les garantit.

## Retour arrière

Supprimer le dossier `images/` posé (183 fichiers, aucun n'existait avant). Rien d'autre ne dépend du
dossier : la vue l'ignore (`File.Exists` rend `null`) s'il est absent.

## La suite

Rien d'autre ne s'écrit sur l'arbre servi sans un nouveau feu vert nommé. La page publique d'une fiche
(décision et pose d'ai-01) lira ces adresses telles quelles.
