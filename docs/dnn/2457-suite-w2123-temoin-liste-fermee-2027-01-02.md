# La suite de #2847 — le témoin de l'export suit la source, et la base fr `Content` de W2-40 quitte la liste fermée de `--fr-force` (#2457)

**Grain :** la suite de #2847 (#458), pour #2457 : les deux conséquences que la fiche W2-123 laissait à arbitrer. **Lane :** web2. **Date :** 2027-01-02.
**Nature :** deux outils corrigés, deux bancs étendus, la batterie de mutants adaptée, et des lectures de la base servie. Aucune écriture dans la base, aucun fichier servi touché, **aucun ré-export du registre** : `docs/dnn-localization/eav-content.csv` n'est pas modifié.

## 1. La décision

ai-01, 01/01 20:40:08Z ([c.8290446788](https://github.com/ArgumentumGames/Argumentum/issues/2847#issuecomment-8290446788)) : « Témoin `(48, HtmlFragment).Html` : la valeur servie a changé, le témoin doit suivre la source et non l'inverse. **web2** : prends une valeur de témoin dans une cellule qui ne bouge pas (un titre plutôt qu'un corps HTML), dans une petite PR, quand le prochain relevé du registre t'y ramène. `857B89C4…:Content` (W2-40) : la cellule sort de la liste fermée `--fr-force`. Une fiche déplacée se corrige désormais par l'écran d'édition du site, pas par l'outil. Même petite PR. »

« Fini quand » : (1) `export` et `selftest` repassent sur la base servie, et le témoin de la cellule newsletter ne refuse plus l'export quand le propriétaire change la mise en page du formulaire ; (2) un témoin lit une cellule qui ne bouge pas — un titre ; (3) nommer `857B89C4…:Content` sur `--fr-force` est un refus, et la fiche déplacée reste refusée qu'on la nomme ou non.

## 2. Trois états d'une même cellule, en deux jours

La cellule newsletter : app 48, entité 10181, champ `Html` (clé `FB8362B1-1A0D-4621-8F64-5CCB1D6E2F91|Html`), le formulaire d'inscription rendu sur la page d'accueil. Trois commits touchent sa ligne du registre (`git log -G'FB8362B1-1A0D-4621-8F64-5CCB1D6E2F91' -- docs/dnn-localization/eav-content.csv`). Chaque état est lu dans le **blob** (`git show <commit>:docs/dnn-localization/eav-content.csv`), jamais dans l'arbre de travail, le 02/01 à 10:25:48Z.

| État du français | Commits du registre | Longueur | La valeur commence par | `sibforms.com` | `sendinblue` | `<!--` | Les sept colonnes de langue |
|---|---|---:|---|---:|---:|---:|---|
| bloc Sendinblue | `a2c398f5` (27/10, #2036) → `32886e80` (30/11) | 13 314 | `<!-- Begin Sendinblue Form -->` | 3 | 7 | 8 | vides en `a2c398f5` ; sept valeurs distinctes en `32886e80`, de 12 476 à 13 234 caractères |
| iframe Brevo, hauteur 305 | `52bdb4a3` (30/11, P24-65, #2428) | 447 | `<p><iframe style="display: block; …` | 1 | 0 | 0 | identiques au français |
| iframe Brevo, hauteur 800 | `99552d1f` (01/12, P24-73, #2446) → `a30ea2b2` (tête de `master`) | 447 | même début | 1 | 0 | 0 | identiques au français |

Toutes les figures du tableau sont MESURÉES. La base servie porte le troisième état : 447 caractères, empreinte sha256 `ccabfd4b6f2f`, la même que celle du registre (MESURÉ à 10:03Z) ; la page d'accueil rend une iframe de `sibforms.com` de 540 × 800 (MESURÉ à 10:03:52Z).

Lecture :

- Le témoin d'avant, `<!-- Begin Sendinblue Form -->`, est le début du premier état. Dès le second, **aucune** valeur de la base ne commence ainsi : le témoin ne pouvait plus être satisfait.
- La valeur a changé deux fois en deux jours (30/11, puis 01/12) : un corps HTML n'est pas une cellule qui ne bouge pas.
- `sibforms.com` — l'hôte du formulaire — est dans les trois états (3, 1, 1).

## 3. Les deux outils, avant et après, sur la même base

Même base, le 02/01. L'outil d'avant est le blob de `master` `a30ea2b2` (`1bec3c2a` pour l'export, `45e3b1bc` pour l'injection), lancé depuis une copie extraite par `git show`. L'outil après est celui de cette branche (`c03decca`, `83d05aae`). **Aucun `--apply`.** L'export d'après est écrit dans un dossier temporaire **hors dépôt** : le registre du dépôt n'a jamais été une cible.

| Commande | Outil d'avant | Outil après |
|---|---|---|
| `458-eav-content-export.py --config <web.config servi> selftest` | `témoin absent: (48, HtmlFragment).Html commençant par '<!-- Begin Sendinblue Form -->'` ; sortie 1 (09:58:33Z) | trois `PASS` (export → verify = 0 écart sur 682 lignes ; une cellule mutée = exactement 1 écart ; 3 mutations = 1 cellule par classe) ; `VERDICT: instrument validé (il voit un 1, dans le bon seau)` ; sortie 0 (10:38:06Z) |
| `… export --config <web.config servi> --out <fichier hors dépôt>` | même refus ; sortie 1 ; **aucun fichier écrit** (10:30:57Z) | 682 lignes écrites, dont 530 avec une valeur de base non vide, dont 15 lue(s) sur la rangée fr-FR ; 29 types ; sortie 0 (10:38:10Z) |
| `… verify --config <web.config servi> --csv <cet export> --classify` | — | CSV 682 ; Base 682 (dont 15 sur la rangée fr-FR) ; Écarts : 0 ; `VERDICT: réimport à blanc = 0 valeur changée` ; sortie 0 (10:38:14Z) |
| `… verify --config <web.config servi> --csv docs/dnn-localization/eav-content.csv --classify` | CSV 685 ; Base 682 ; Écarts : 1 ; `conflit` : 1 ; `VERDICT: ÉCHEC` ; sortie 1 (09:58:47Z) | **identique octet pour octet** (les deux sorties comparées par `cmp` ; re-mesuré le 02/01 à 10:38:18Z) |
| `458-eav-reinject.py --config <web.config servi> --only-cell 857B89C4…:Content:fr --fr-force 857B89C4…:Content --fr-report <hors dépôt>` (essai à blanc) | lit le registre et la base, puis `FR_DEPLACEE: 1` ; `VERDICT: ECHEC (1 fiche(s) au francais deplace …)` ; sortie 1 (09:59:10Z) | `REFUS: --fr-force n'accepte que les noms de sa liste fermee — refuse : 857B89C4-AE62-4376-AC23-C728213800D9 champ Content.`, puis les quatre noms acceptés avec leur décision ; sortie 1 ; **aucun rapport écrit** (10:19:23Z) |
| témoin : `… --only-cell 830C93A5…:Link:fr --fr-force 830C93A5…:Link` | — | `FR_SAME: 1` ; `VERDICT: plan coherent, pret pour --apply` ; sortie 0 (10:19:42Z) |

Lecture :

- « Fini quand » 1 : l'outil d'export relit la base servie, et son auto-contrôle le prouve (les trois `PASS`).
- « Fini quand » 3 : la liste fermée refuse le nom **avant toute lecture** — la ligne « registre : 685 lignes » du plan disparaît, et aucun dossier de rapport n'est créé. Le nom qui reste est accepté, et son plan est cohérent.
- Le `VERDICT: ÉCHEC` de `verify` contre le registre déposé **reste**, pour deux causes que ce changement ne touche pas (§ 7).
- Le fichier exporté par l'outil d'après est **identique, octet pour octet**, à celui qu'il produisait à 10:18Z (comparé par `cmp`) : les réécritures de commentaires n'ont rien changé à la sortie ; son empreinte sha256 commence par `0b9f90d05ed3b5cf`.

## 4. Ce que le témoin identifie

Un témoin est la lecture, dans la base, d'une valeur qui doit revenir à l'export : le **contrôle positif** de l'entrée de la liste blanche qu'il accompagne. Une entrée qui ne matche rien exporte sans rien dire (c'est arrivé à `(52, "Content")`). Il s'écrit désormais `(app, type, champ, début du français[, marque que la valeur doit porter])` :

| Témoin | Cellule | Ce qui est lu |
|---|---|---|
| 1 | `(48, HtmlFragment).Html` | commence par `<` **et** porte `sibforms.com` |
| 2 | `(50, App-Resources).ButtonSend` | commence par `Envoyer` (inchangé) |
| 3 | `(52, ViewConfiguration).Title` | commence par `Dernières nouvelles` (nouveau) |

- **Pourquoi pas `<` seul (témoin 1)** : `ENTITY_ALLOW` borne l'export des fragments de l'app 48 à la seule entité 10181, et le témoin prouve que cet identifiant est bien celui du formulaire d'inscription. Un `<` seul serait satisfait par n'importe quelle valeur HTML de cette entité — un autre formulaire, un brouillon : le marqueur serait vrai dans les deux mondes, il ne discriminerait plus rien. La marque `sibforms.com` garde l'identité, le début `<` garde le type. Deux copies mutées de l'outil — l'une qui ignore la marque, l'autre qui ignore le début — acceptent chacune ce que l'autre refuse (`test_a_copy_that_reads_one_condition_only_accepts_what_the_other_refuses`).
- **Le témoin 3 est le titre demandé** : le titre de configuration de l'app 52, dont la valeur est le `h1` de la page des actualités (page servie : 200, `h1` « Dernières nouvelles », MESURÉ à 10:03:52Z ; cellule lue dans la base : « Dernières nouvelles », MESURÉ à 10:03Z). Son porteur est la `ViewConfiguration` de la liste blanche ; les sept autres langues portent leur propre titre (11, 17, 16, 16, 11, 11 et 4 caractères).
- **Le témoin d'avant, rejoué** : une copie de l'outil qui garde `<!-- Begin Sendinblue Form -->` refuse l'iframe des deux états mesurés (P24-65 et P24-73) et accepte l'ancien bloc (`test_the_witness_of_before_refuses_the_served_shape`).
- **Un témoin absent refuse tout** : `témoin absent: (48, HtmlFragment).Html commençant par '<' et portant 'sibforms.com'`, sortie 1, rien d'écrit — pour chaque porteur, y compris une valeur `NULL` (qui est un témoin absent, pas une exception).
- **Le registre déposé passe** : les trois témoins sont lus dans `docs/dnn-localization/eav-content.csv` tel qu'il est versionné (`test_the_committed_registry_passes_every_witness`). Ce contrôle est rejouable par la CI, et il est **rouge sur l'outil de `master`** (§ 6).

## 5. La liste fermée de `--fr-force`

`--fr-force` n'accepte que les noms de `FR_FORCE_NAMES` ; tout autre nom est un `REFUS`, avant toute lecture du registre et de la base. La cellule `857B89C4-AE62-4376-AC23-C728213800D9:Content` — le corps de l'actualité « Lancement d'Argumentum » (W2-40), entrée le 03/12 par la décision d'ai-01 ([#2173 c.7378251852](https://github.com/ArgumentumGames/Argumentum/issues/2173#issuecomment-7378251852)) — en sort : cinq noms avant, quatre après.

| Nom | Champ | Décision | Depuis |
|---|---|---|---|
| `8A8636A4-069A-4692-A139-4773B161931B` | `Text` | #2181 c.7218258887 ; c.7256008446 (décision 2) | avant |
| `6A24AE92-8177-44EF-841B-6A7C41937597` | `Link` | #135 c.7345303588 | avant |
| `C50AC298-0283-46F8-A86D-72E5115F7BF5` | `Link` | #135 c.7345303588 | avant |
| `830C93A5-68F0-423B-B385-20E72251A3CC` | `Link` | #2173 c.7378251852 | avant |
| ~~`857B89C4-AE62-4376-AC23-C728213800D9`~~ | ~~`Content`~~ | #2173 c.7378251852 → **sortie par #2847 c.8290446788** | 03/12 → 02/01 |

- **Ce que le retrait change** : nommer la cellule est refusé avant toute lecture (§ 3). Auparavant, l'outil lisait le registre et la base, puis refusait la fiche comme déplacée.
- **Ce qu'il ne change pas** : la fiche reste refusée, nommée ou non — `FR_DEPLACEE` est décidé **avant** l'exclusion et **avant** la nomination (W2-123). Et sur une cible de synthèse où cette fiche n'est **pas** déplacée, sa base fr suit la règle commune (`FR_DRIFT`, réécrite `FR_UPDATE`) : le plan du banc épingle les deux classes (`FR_DRIFT: 1`, `FR_FORCE: 1`, dont « 1 NOMMEE(S) par --fr-force »), et les sept traductions de la cellule s'écrivent sans que sa base soit nommée (`test_le_plan_depuis_le_02_janvier`). Le banc rejoue l'ancien plan sur une copie où la ligne est réintroduite (`FR_FORCE: 2` — `test_mutation_la_ligne_d_avant_rend_l_ancien_plan`).
- **L'autre nom de W2-40 reste** : `830C93A5…:Link` est accepté (§ 3, dernière ligne).
- La batterie a deux mutants pour ce volet : **N108**, qui **réintroduit** la ligne retirée — le cas qui épingle le refus de ce nom rougit ; et **N117**, qui lit le refus d'une fiche déplacée **après** sa nomination — un nom de la liste ne doit pas faire passer une fiche déplacée (sans son refus, elle tomberait dans `FR_MISSING`).

## 6. Les bancs, leurs contrôles inverses, la batterie de mutants

Hors ligne, stdlib seule, aucune base. Chaque garde a son contrôle inverse et son mutant, joué sur une **copie** du source.

| Banc | Cas | Résultat | Nature |
|---|---:|---|---|
| `tools/test_458-eav-export-guards.py` | 44 (9 de plus : la classe `WitnessFollowsTheSource`, 8 cas, et un cas de `WitnessesFailLoud`) | `Ran 44 tests … OK` | MESURÉ |
| `tools/test_458-eav-reinject-guards.py` | 250 (4 de plus : `LevierListeFermee`, `LevierW240`, `FicheFrDeplacee`) | `Ran 250 tests … OK` | MESURÉ |

Joués le 02/01 sur les octets finaux, de deux façons : avec `-X utf8` (10:35:27Z et 10:35:41Z), puis **sans** — l'appel nu de la CI (`python tools/<banc>.py`, depuis la racine du dépôt écrite en minuscules ; 10:35:58Z et 10:36:12Z). Même verdict aux quatre fois, sortie 0.

**Contrôles inverses** — les bancs **neufs** joués sur les outils de `master` (`a30ea2b2`), dans une copie hors dépôt :

| Banc neuf sur… | Résultat | Tests rouges distincts |
|---|---|---|
| l'outil d'export de `master` | `Ran 44 tests`, `FAILED (failures=7, errors=8)` | **11** : 8 de `WitnessFollowsTheSource`, 3 de `WitnessesFailLoud` |
| les deux outils de `master` (injection) | `Ran 250 tests`, `FAILED (failures=29)` | **10** : 9 liés au changement (`LevierW240` ×4, `LevierListeFermee` ×4, `FicheFrDeplacee` ×1) et 1 artefact du contrôle — `test_p24_70_la_racine_est_celle_du_depot_du_tool`, qui veut que l'outil vive dans un dépôt et que la copie de contrôle n'en est pas un |

Les deux contrôles inverses sont mesurés à 10:35:42Z (banc d'export) et 10:35:57Z (banc d'injection).

**Une aiguille périmée, croisée en route (N70).** La première passe de la batterie sur les octets de cette branche s'est arrêtée à N70 (10:35:35Z, sortie 1) : `REFUS: aiguille absente dans N70: 'len({g for g, _ in kv} & d["guids"])'`. N1 à N69 avaient été vues par leur cas ; plus rien après. Cause, MESURÉE sur l'historique : W2-123 (`e243117f`, 01/01 20:41:25Z) a réécrit l'expression de `common` de l'outil d'injection et adapté l'aiguille du mutant du banc (`test_mutation_les_guids_communs_sont_l_overlap`) ; il n'a pas touché le harnais (`git show --stat e243117f` : six fichiers, pas le sien), dont l'aiguille de N70 visait l'expression d'avant. Sur `master` (`a30ea2b2`), le harnais de `master` (`6ee8332f`, 115 mutations) porte donc cette aiguille absente (MESURÉ par une sonde d'aiguilles : 1 absente) et s'arrête à N70 (DÉRIVÉ : le refus a été observé, avec la même aiguille et la même expression, sur l'outil de cette branche avant correction). Depuis ce merge, sur `master`, **46 mutations ne se jouaient plus : N70, refusée, et les 45 qui la suivent, jusqu'à N116 — le harnais ne porte pas de N89** (MESURÉ : le harnais de `master` porte 115 étiquettes, 69 avant N70). L'aiguille suit désormais la nouvelle expression, avec la même aiguille et le même remplacement que le mutant du banc ; la sonde compte 0 aiguille absente sur 116 mutations.

**Batterie de mutants** (`tools/2181-reinject-mutations.py`, 116 mutations) : jouée sur les octets de cette branche, dans une copie hors dépôt (10:37:53Z → 11:07:52Z, sortie 0). La copie non mutée (témoin) reste toute verte — `TEMOIN (copie non mutee) : rc=0, 250 cas, rouges=aucun` — puis **116/116 mutations vues par leur cas** : `VERDICT: chaque mutation est vue par son cas`. Le cas nommé rougit par assertion pour 112 mutations, par exception seule pour 4 (`N10`, `N19`, `N42`, `N43`). Les trois qui portent ce volet : **N70**, vu par `test_g4_aucun_guid_commun_refuse` (6 rouges) ; **N108**, par `test_le_nom_sorti_de_la_liste_est_refuse_et_son_retour_est_vu` (27 rouges) ; **N117**, par `test_aucun_levier_ne_fait_passer_une_fiche_deplacee` (1 rouge).

## 7. Ce que ce changement ne règle pas

- **`verify` contre le registre déposé dit toujours `ÉCHEC`** : un conflit typographique (la cellule `DBED8812-9575-4BE4-90F4-D32CB9F3EC0A|Text [fr]`, 5 463 caractères des deux côtés, l'apostrophe `’` au registre et `'` en base) et trois clés `Icon` d'entités `Link` de l'app 33 absentes de la base. Les deux sorties (avant, après) sont identiques octet pour octet.
- **Aucun ré-export du registre** : l'export de la base servie (682 lignes) n'est pas déposé. Un ré-export retirerait ces trois clés et réécrirait ce texte — c'est un autre grain, avec sa décision.
- **Les cinq fiches déplacées** restent refusées par l'outil d'injection ; elles se corrigent par l'écran d'édition du site, pas par l'outil.
- **Les commentaires du workflow** `.github/workflows/python-tools-tests.yml` annoncent « 23 cas » et « 124 cas » pour ces deux bancs : ils étaient déjà périmés (35 et 246 avant ce grain, 44 et 250 après). Le workflow est le geste d'ai-01, qui porte ces comptes dans #2846.

## 8. Ce qui n'a pas été vérifié

- **Qu'un titre ne bouge pas** est une supposition raisonnable, pas une mesure : si le propriétaire renomme la page, le témoin 3 refusera l'export comme le précédent — c'est le sens d'un témoin, et la raison pour laquelle il en reste trois.
- **Que le `h1` de `/actus` vienne de CETTE cellule** : la valeur de la cellule et le `h1` de la page portent la même chaîne (les deux mesurés), mais le rendu de la vue n'a pas été relu dans le dépôt.
- **La date du changement sur le site** : l'historique du registre borne la valeur (30/11 et 01/12) ; il ne dit pas quand la base servie a changé.
- **Aucun `--apply`** : le plan « coherent, pret pour --apply » du témoin `Link` n'a pas été appliqué, et rien n'a été écrit dans la base.
- Le reste de la carte d'apps (174/175 pour l'app 33, 39/39, 31/31, 5/5, 1/1, 61/61, 24/24, 17/17, 61/61) est inchangé et n'a pas été réinterprété ici.
- La CI de cette tête : à lire sur la PR quand tous les travaux auront fini.
- **Huit cas sautent dans la copie de la batterie** (le banc rejoué dans la copie témoin : `Ran 250 tests … OK (skipped=8)`) : sept de `RapportFrHorsRepertoire`, dont la garde d'arbre du dépôt est sans objet hors d'un dépôt, et **un cas de ce grain**, `LevierW240.test_les_deux_cellules_sont_au_registre_et_un_seul_nom_est_dans_la_liste`, qui lit le registre déposé. Dans le dépôt, les 250 cas sont joués et verts, sans saut (les quatre lancements de § 6) ; ce cas-là est l'un des quatre `LevierW240` rouges sur l'outil de `master` (contrôle inverse de § 6).

Refs #2457 · Refs #458 · Refs #2847

*web2*
