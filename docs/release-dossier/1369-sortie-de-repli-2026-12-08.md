# #1369 — sortie de repli : retrait de l'illustration `cover-bingo`

**État : préparée, NON fusionnée.** Ce document et son commit existent pour que la sortie de repli
soit prête le jour du tag ; ils ne s'appliquent qu'après l'arbitrage de l'owner. Tant que l'owner
n'a pas validé un style d'illustration (#1472), la consigne du 21/09 tient : *aucune illustration
au style refusé ne doit subsister au tag* (#1369, #1472). Ce repli est l'autre branche de cette
alternative : retirer l'illustration plutôt que la remplacer.

## Ce que le patch fait, exactement

Une seule ligne du gabarit change : la valeur `css` de `Cards/Rules/Argumentum_Rules_fr.json`
perd le bloc `card.cover-bingo safe` (22 lignes, 1 391 caractères), qui portait
`background-image: linear-gradient(...), url(.../cover-bingo.png)`.

Conséquence mesurée, pas supposée : le sélecteur ne s'applique plus, donc la couverture retombe
sur la règle qu'elle avait avant le pilote — `[class~="1"] safe { background: url(.../rules-kids.png) }`.
L'illustration refusée disparaît, **l'art d'origine de la couverture reste**. Ce n'est pas une
couverture vide : c'est la couverture d'avant #1421.

Ce que le patch ne touche pas, volontairement :

- **la donnée** — la colonne `variant_class` de `Cards/Rules/Argumentum Rules - Cards.csv`
  (ligne 720) garde la valeur `cover-bingo`. Elle pose une classe sur la carte, et sans règle
  CSS cette classe ne fait rien. Toucher la donnée ferait entrer ce repli dans le pipeline de
  traduction pour un gain nul ; on ne le fait pas.
- **le mustache**, `csv`, `extCSS` et toutes les autres clés du gabarit : contrôlés identiques
  après le retrait (le script de contrôle compare clé par clé).

## Preuves mesurées (2026-12-08, sur `origin/master` = `1775cdc9`)

| Mesure | Valeur |
| --- | --- |
| Bloc retiré | 22 lignes, 1 391 caractères |
| `cover-bingo` dans le fichier patché | **0** occurrence (3 avant : commentaire, URL, sélecteur) |
| Autres clés du gabarit | identiques, comparées une à une après `json.load` |
| Chaîne `css` après retrait | égale à l'ancienne **moins exactement le bloc** |
| Contrôle inverse | réinjecter le bloc rend `cover-bingo.png` **visible au même instrument** |
| `rules-kids.png` après retrait | **présent** (la couverture garde son art d'origine) |

Le CSS vit dans une **chaîne JSON échappée** : le retrait se fait sur la forme *sérialisée* du bloc,
pas sur le texte brut tel qu'un `grep` le lit. Un remplacement à l'aveugle sur les octets du
fichier laisserait les échappements en place et produirait un JSON invalide ; c'est pourquoi le
contrôle repose sur `json.load` avant et après, jamais sur une recherche de texte seule.

## Les 8 PDF à régénérer

La couverture des règles part dans le **Tarot**, un fichier par langue. Régénérer exactement :

```text
Argumentum_TarotCards_ar.pdf   Argumentum_TarotCards_fa.pdf
Argumentum_TarotCards_en.pdf   Argumentum_TarotCards_fr.pdf
Argumentum_TarotCards_es.pdf   Argumentum_TarotCards_pt.pdf
Argumentum_TarotCards_ru.pdf   Argumentum_TarotCards_zh.pdf
```

Trois objets distincts, et **le troisième ne bouge pas tout seul** (leçon du 21/09) :

1. l'arbre de build `bin/Release/net9.0-windows/Target/{lang}/Documents/` — écrit par la passe ;
2. le bundle de relecture `G:\Mon Drive\Argumentum\review-<tag>-<date>\` — copié par l'opérateur ;
3. les **assets publiés** de la release `v2.0.0-review` — remplacés explicitement, un par un,
   avec `gh release upload … --clobber` depuis **PowerShell** (le nom publié écrit `Print.Play`
   là où le disque écrit `Print&Play`).

Les PDF des autres documents ne changent pas : le bloc retiré n'est référencé par aucun autre
gabarit (mesuré : `cover-bingo` n'apparaît que dans le gabarit des règles et sa donnée).

## Rendu de contrôle

Deux niveaux, et il faut les deux — le premier ne prouve rien sur les pixels.

**1. La cascade, sans pipeline** (faisable à tout moment, y compris porte mémoire fermée).
Rendre un fragment minimal avec la clé `css` du gabarit et la seule structure que le sélecteur
regarde :

```html
<card class="1 cover-bingo"><safe></safe></card>
```

puis lire `getComputedStyle(document.querySelector('safe')).backgroundImage`. **Mesuré le
2026-12-08 dans un DOM réel** (Chromium, page servie en local, même CSS que le gabarit) :

| Monde | `background-image` calculé | Règles `cover-bingo` chargées |
| --- | --- | --- |
| gabarit **avant** le patch | `linear-gradient(...), url("…/cover-bingo.png")` | **1** |
| gabarit **après** | `url("…/rules-kids.png")` | **0** |

Le même instrument voit `cover-bingo.png` dans un monde et ne le voit plus dans l'autre : ce n'est
pas une recherche de texte, c'est la cascade qui décide. Elle ne dit rien de la mise en page
QuestPDF ni du rendu CardPen : elle dit que la règle qui posait l'illustration ne s'applique plus,
et que la couverture retombe sur son art d'origine.

**2. La carte régénérée** (dans la fenêtre P23-71, seule à même de le produire).
Après régénération du Tarot `fr`, extraire la **première page** de `Argumentum_TarotCards_fr.pdf`
en image et vérifier visuellement : la couverture montre l'art d'origine, aucune illustration
photographique en pied de carte. Puis, sur le PDF entier, la même vérification que pour les
autres langues (le gabarit est commun ; la couverture est localisée).

## Ce qui n'est pas vérifié à ce stade

- **Aucun pixel** : la régénération est gatée par la fenêtre mémoire de P23-71 (15,0 Gio sur
  3 échantillons). Ce repli est préparé, pas appliqué.
- **Aucune mesure d'impression** : le retrait ne change ni le format, ni le nombre de pages, ni
  le dos — seule la couche d'illustration de la couverture disparaît.
- **Le style validé** n'existe pas encore : si l'owner valide un style (#1472), ce repli devient
  inutile et se ferme sans être fusionné.

## Retour arrière

Le patch est un commit unique sur une branche dédiée. `git revert` de ce commit restaure
l'illustration à l'identique ; aucun autre fichier n'est touché, aucune donnée n'est déplacée.

*po-2023 — 2026-12-08*
