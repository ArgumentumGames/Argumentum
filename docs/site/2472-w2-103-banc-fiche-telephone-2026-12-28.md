# W2-103 (#2472) — Le banc de la fiche produit sur téléphone : lire sans commentaires, vérifier l'emboîtement

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-28 · **Issue** : #2472 (grain W2-103 de #458) · **Portée** : l'instrument `tools/test_2472-w2-100-mobile-articles.py` ; **aucun** fichier servi n'est touché, aucune pose.

Sauf mention contraire, chiffres **mesurés** le 28/12 depuis `master` `ffdae7a8` (`origin/master`), arbre de travail propre. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## La demande

Grain W2-103 de la feuille de route #458 : « le banc de la fiche sur téléphone retire les commentaires CSS et Razor avant de lire, et vérifie l'emboîtement de `flags` dans `image` ».

## Ce que le banc faisait avant (les deux défauts, mesurés)

**1. Il lisait le texte brut.** `_texte()` renvoyait le fichier sans retrait de commentaire. Les trois fichiers lus contiennent des commentaires : le CSS en compte 31 (`/* … */`), le gabarit en compte 13 (`<!-- … -->`, ses notes de balisage) et 1 (`@* … *@`, la note de W2-100), `_Assets.cshtml` en compte 1 (`@* … *@`, la note de W2-109). Un commentaire ne produit rien : lu comme du balisage, il peut **valider** une garde qui ne l'est plus (G2 : la règle `position:relative` commentée passait quand même) ou la **faire rougir à tort** (G4 : un `<div class="flags">` commenté devant le vrai faisait échouer l'ancrage).

**2. G4 mesurait une distance, pas un emboîtement.** L'ancrage du ruban (`.nbs .productdetail .image {position:relative;}`) suppose que le bloc `flags` est *imbriqué* dans le bloc `image`. L'ancienne garde prenait une fenêtre de 2 000 caractères après `class="image"` et regardait si `class="gallery"` s'y trouvait : c'est un repère de position, pas une mesure d'emboîtement — et sa mutation de contrôle inverse (`<div class="flags">` → `<div class="flagsX">`) ne prouvait qu'une absence de chaîne, pas une sortie de bloc.

## Ce qui a changé

- `_sans_commentaires()` retire les commentaires CSS (`/* */`), HTML (`<!-- -->`) et Razor (`@* *@`) ; `_texte()` passe par là. L'HTML d'abord : un commentaire HTML peut contenir `/*` ou `@*`, que les deux autres passages couperaient. Le Razor ensuite : un commentaire Razor peut contenir `/*`, que le passage CSS couperait en laissant un `*@` orphelin. Les trois syntaxes ne se chevauchent dans aucun des trois fichiers lus (mesuré : CSS 31 `/* */` et 0 `<!--` ; gabarit 13 `<!-- -->` et 1 `@* *@` ; `_Assets.cshtml` 1 `@* *@`).
- G4 vérifie la **profondeur d'imboîtement** : les `<div>` ouvrants sont parcourus avec une pile, la profondeur est le nombre de `<div>` encore ouverts ; le bloc `flags` doit s'ouvrir à une profondeur **supérieure** à celle du bloc `image`. Les classes sont comparées **par jeton** (`class="noimage"` ne contient pas le jeton `image`).
- La mutation de G4 est redevenue une vraie sortie de bloc : `<div class="flags">` devient `</div>\n<div class="flags">` (le bloc `image` se ferme avant `flags`).
- Un test supplémentaire, `test_les_commentaires_ne_font_pas_illusion`, couvre les deux directions : règle CSS commentée ⇒ G2 et G3 doivent rougir ; liste d'attente commentée ⇒ G1 doit rougir ; faux bloc `flags` commenté devant le vrai ⇒ G4 doit rester verte. Le test couvre les **trois** syntaxes : Razor (`@* … *@`), HTML (`<!-- … -->`, la syntaxe des 13 notes de balisage du gabarit) et, pour la profondeur, un `</div>` commenté en HTML qui ne doit pas décaler les profondeurs relevées.
- G5 vérifie la **chaîne d'ancêtres** du bouton « Retour », c'est-à-dire le sélecteur CSS lui-même : `.nbs .productdetail .purchasing > .row > .col-3`. Le parent du bouton porte `col-3`, son grand-parent `row`, l'arrière-grand-parent `purchasing` (enfants **directs**, comme le `>` du sélecteur), et les ancêtres portent `nbs` et `productdetail` (voir « La suite : G5 passe de la distance à la structure »).

## Preuves

```bash
python tools/test_2472-w2-100-mobile-articles.py     # 5 tests, OK, exit 0
```

Contre-épreuves (instrument qui prouve que ses contrôles sont réels), script hors dépôt, rejoué à la main (le script n'est pas versionné) :

| Défaut réintroduit | Effet mesuré |
| --- | --- |
| `_sans_commentaires` neutralisé | `test_les_commentaires_ne_font_pas_illusion` **échoue** (AssertionError : « une regle CSS commentee a suffi a valider l'ancre ») |
| ancienne G4 (distance + repère `gallery`) remise en place | `test_chaque_controle_inverse_failit_sa_garde` **échoue** sur `garde-ruban-dans-le-bloc-image` (« n'a pas vu sa mutation ») |

Les deux échecs sont **attendus** : ils prouvent que chaque contrôle détecte le défaut qu'il surveille. Sans eux, les nouveaux tests ne prouveraient rien.

## La contre-épreuve de la lane auteur (28/12 09:59Z)

Rejouée sur la tête `88445cc4` dans un worktree détaché, mesures contre la source. Le banc passe (4 tests, OK) et les deux contre-épreuves ci-dessus ont été rejouées : `_sans_commentaires` neutralisé fait échouer le test des commentaires, l'ancienne G4 remise en place fait échouer le contrôle inverse.

Un mutant **ajouté** par cette contre-épreuve a exposé un manque : `_sans_commentaires()` ne retirait que le CSS et le Razor. Or le gabarit se sert de `<!-- … -->` pour ses 13 notes de balisage : un faux bloc `flags` commenté **en HTML** devant le vrai faisait rougir G4 à tort (« le bloc flags precede le bloc image »), et un `</div>` commenté en HTML décalait les profondeurs relevées (le message passait de « profondeur 6 > 5 » à « profondeur 5 > 4 »). Le passage HTML a été ajouté, avec deux cas de test (E et F) : le mutant passe désormais au vert.

Trois mutants **ajoutés** par cette contre-épreuve, rejoués sur la tête corrigée (ils ne sont pas versionnés) : le vrai bloc `flags` supprimé ⇒ G4 **rougit** ; `class="image"` → `class="noimage"` ⇒ G4 **rougit** ; `class="row"` de `.purchasing` → `class="rowX"` ⇒ G5 **rougit** (cette mutation n'était pas dans la table `MUTATIONS`). Les deux mutants HTML sont, eux, versionnés : ce sont les cas E et F du test des commentaires.


## La suite : G5 passe de la distance à la structure (28/12 10:45Z)

Grain de suite annoncé par la contre-épreuve ci-dessus, fait dans la même branche : **G5 mesurait une distance** (`class="purchasing…"` … 2 000 caractères … `class="row"` … 600 … `class="col-3"`). Une distance ne dit rien de l'emboîtement, alors que le sélecteur CSS est `.nbs .productdetail .purchasing > .row > .col-3` : ce qui compte est l'enfant **direct**, et l'ancêtre `.nbs .productdetail`.

La garde reproduit maintenant le sélecteur. La pile des `<div>` ouverts donne, pour le bouton `text-right return`, la liste de ses ancêtres ; `col-3`, `row` et `purchasing` doivent en être les **trois parents consécutifs** (du plus proche au plus lointain), et `nbs` et `productdetail` doivent figurer parmi les ancêtres.

Trois cas ont été **mesurés** (script hors dépôt, avant/après) :

| Cas | Mutation du gabarit | G5 ancienne (distance) | G5 nouvelle (structure) |
| --- | --- | --- | --- |
| G | la vraie colonne devient `col-4`, une chaîne `purchasing/row/col-3` est posée **à côté** | **VERTE** (fausse verte) | ROUGE |
| H | le bloc `.purchasing` est renommé (`purchasingX`) | **VERTE** (fausse verte) | ROUGE |
| I | la ligne `.row` qui porte la colonne est renommée (`rowX`) | ROUGE | ROUGE |

La garde ancienne validait donc **deux** gabarits dont le bouton « Retour » n'est plus sous `.purchasing > .row > .col-3` : le sélecteur CSS ne s'y applique plus, la colonne du bouton déborde à nouveau sur téléphone, et le banc le disait intact. Les trois cas sont désormais **versionnés** (`test_la_colonne_du_bouton_retour_est_ancragee_par_la_structure`).

Contre-épreuve du test lui-même : avec l'**ancienne** G5 remise en place, ce test **échoue** sur son premier cas (« une chaine purchasing/row/col-3 posee a cote a suffi a valider le bouton : colonne du bouton Retour intacte ») ; avec la nouvelle G5, les 5 tests du banc passent. Le test reproduit donc le défaut, il ne le.describe pas.

## Ce qui n'a pas été vérifié

- Le gabarit et le CSS **servis** ne sont pas relus par ce banc : il lit le dépôt. Une pose peut casser le rendu sans que ce test rougisse (le témoin navigateur reste hors dépôt).
- Le banc n'est pas câblé dans `.github/workflows/python-tools-tests.yml` : rien ne l'exécute automatiquement. Câblage = grain distinct. (Le nombre de tests déjà câblés, écrit « 34 » dans une version précédente de cette note, n'est pas re-mesurable en l'état : mesuré sur le fichier du dépôt au 28/12 — 33 lignes `python tools/`, 52 fichiers `tools/test_*.py` distincts référencés, 41 jobs nommés.)
- Aucun rendu n'a été comparé avant/après : le gabarit et le CSS **produits** sont inchangés par ce PR (seuls `tools/` et `docs/` sont touchés).
- La chaîne `.nbs .productdetail` est vérifiée par **présence d'ancêtre**, pas par le fait que le `div` qui porte ces classes est le **même** que celui du contexte servi : le gabarit est lu hors de la page qui l'inclut.
