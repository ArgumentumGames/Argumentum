# W2-103 (#2472) — Le banc de la fiche produit sur téléphone : lire sans commentaires, vérifier l'emboîtement

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-28 · **Issue** : #2472 (grain W2-103 de #458) · **Portée** : l'instrument `tools/test_2472-w2-100-mobile-articles.py` ; **aucun** fichier servi n'est touché, aucune pose.

Sauf mention contraire, chiffres **mesurés** le 28/12 depuis `master` `ffdae7a8` (`origin/master`), arbre de travail propre. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## La demande

Grain W2-103 de la feuille de route #458 : « le banc de la fiche sur téléphone retire les commentaires CSS et Razor avant de lire, et vérifie l'emboîtement de `flags` dans `image` ».

## Ce que le banc faisait avant (les deux défauts, mesurés)

**1. Il lisait le texte brut.** `_texte()` renvoyait le fichier sans retrait de commentaire. Les trois fichiers lus contiennent des commentaires : le CSS en compte 31 (`/* … */`), le gabarit et `_Assets.cshtml` en comptent un chacun (`@* … *@`, les notes de W2-100 et W2-109). Un commentaire ne produit rien : lu comme du balisage, il peut **valider** une garde qui ne l'est plus (G2 : la règle `position:relative` commentée passait quand même) ou la **faire rougir à tort** (G4 : un `<div class="flags">` commenté devant le vrai faisait échouer l'ancrage).

**2. G4 mesurait une distance, pas un emboîtement.** L'ancrage du ruban (`.nbs .productdetail .image {position:relative;}`) suppose que le bloc `flags` est *imbriqué* dans le bloc `image`. L'ancienne garde prenait une fenêtre de 2 000 caractères après `class="image"` et regardait si `class="gallery"` s'y trouvait : c'est un repère de position, pas une mesure d'emboîtement — et sa mutation de contrôle inverse (`<div class="flags">` → `<div class="flagsX">`) ne prouvait qu'une absence de chaîne, pas une sortie de bloc.

## Ce qui a changé

- `_sans_commentaires()` retire les commentaires CSS (`/* */`) et Razor (`@* *@`) ; `_texte()` passe par là. Le Razor d'abord : un commentaire Razor peut contenir `/*`, que le passage CSS couperait en laissant un `*@` orphelin.
- G4 vérifie la **profondeur d'imboîtement** : les `<div>` ouvrants sont parcourus avec une pile, la profondeur est le nombre de `<div>` encore ouverts ; le bloc `flags` doit s'ouvrir à une profondeur **supérieure** à celle du bloc `image`. Les classes sont comparées **par jeton** (`class="noimage"` ne contient pas le jeton `image`).
- La mutation de G4 est redevenue une vraie sortie de bloc : `<div class="flags">` devient `</div>\n<div class="flags">` (le bloc `image` se ferme avant `flags`).
- Un test supplémentaire, `test_les_commentaires_ne_font_pas_illusion`, couvre les deux directions : règle CSS commentée ⇒ G2 et G3 doivent rougir ; liste d'attente commentée ⇒ G1 doit rougir ; faux bloc `flags` commenté devant le vrai ⇒ G4 doit rester verte.

## Preuves

```bash
python tools/test_2472-w2-100-mobile-articles.py     # 4 tests, OK, exit 0
```

Contre-épreuves (instrument qui prouve que ses contrôles sont réels), script hors dépôt, rejoué à la main (le script n'est pas versionné) :

| Défaut réintroduit | Effet mesuré |
| --- | --- |
| `_sans_commentaires` neutralisé | `test_les_commentaires_ne_font_pas_illusion` **échoue** (AssertionError : « une regle CSS commentee a suffi a valider l'ancre ») |
| ancienne G4 (distance + repère `gallery`) remise en place | `test_chaque_controle_inverse_failit_sa_garde` **échoue** sur `garde-ruban-dans-le-bloc-image` (« n'a pas vu sa mutation ») |

Les deux échecs sont **attendus** : ils prouvent que chaque contrôle détecte le défaut qu'il surveille. Sans eux, les nouveaux tests ne prouveraient rien.

## Ce qui n'a pas été vérifié

- Le gabarit et le CSS **servis** ne sont pas relus par ce banc : il lit le dépôt. Une pose peut casser le rendu sans que ce test rougisse (le témoin navigateur reste hors dépôt).
- Le banc n'est pas câblé dans `.github/workflows/python-tools-tests.yml` (34 tests câblés à ce jour) : rien ne l'exécute automatiquement. Câblage = grain distinct.
- Aucun rendu n'a été comparé avant/après : le gabarit et le CSS **produits** sont inchangés par ce PR (seul `tools/` est touché).
