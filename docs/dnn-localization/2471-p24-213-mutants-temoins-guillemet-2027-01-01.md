# P24-213 — les deux mutants de #2835, les deux témoins de po-2023 sur #2766, le `»` orphelin

Grain P24-213 (#458, point 6), lane po-2024, 2027-01-01. Trois pièces, toutes mesurées sur
`d9647bfc` (la base de la branche `fix/2471-p24-213-mutants-temoins-guillemet`, `origin/master`
du 01/01/2027) : l'auto-test de la garde des articles et du registre, celui de la garde des noms
de jeux, et la prose du dépôt pour le guillemet fermant sans ouvrant.

## 1. Les deux mutants que #2835 laissait passer

Contre-revue d'ai-01 (commentaire `8270537995` sous #2835) :

1. « `run()` n'envoie plus `ARTICLES_ATTENDUS` à la règle 1 : auto-test vert, garde verte. Un cas
   qui appelle `run()` avec un article en moins suffit. »
2. « Les adresses comparées triées au lieu de dans l'ordre : vert aussi. Deux liens échangés ne
   seraient plus vus. »

`tools/test_2471-p24-192-articles-registre.py` gagne deux contrôles (23 → 25), et rien d'autre :

- **5d — deux adresses de liens échangées.** Une fixture de deux liens dont le markdown et le
  HTML portent les deux mêmes adresses dans l'ordre inverse, le texte visible identique
  (jetons égaux) : `rule1_problems` doit rendre un seul écart, celui des adresses. Une
  comparaison triée ne verrait rien.
- **5e — le branchement de `run()`.** `run(registry, articles)` sur la fixture d'un seul article
  (le dépôt en attend neuf) doit porter « le dépôt porte 1 article(s) ; 9 attendu(s) ». Jusqu'ici
  seul `rule1_problems(…, 2)` était éprouvé : la règle l'était, son câblage non.

Mutants rejoués sur l'arbre du grain, un par copie sauvegardée puis restaurée (jamais
`git checkout --`) :

| mutant | ce qui change | auto-test |
|---|---|---|
| M-A | `run()` appelle `rule1_problems(articles_dir, cells)` sans `ARTICLES_ATTENDUS` | ROUGE (1 échec) : `règle 1 : run() sur un dépôt d'un seul article doit rougir du compte attendu` |
| M-B | `sorted(adresses_exp) != sorted(adresses_got)` | ROUGE (1 échec) : `règle 1 : deux adresses de liens échangées doivent rougir` |

Après restauration, sha256 identique avant et après (`70a97557…`) ; auto-test **VERT (25
contrôles)** ; garde sur le dépôt **VERT (articles : 9 ; cellules épinglées : 294)**.

Reproduire : `python -I -X utf8 tools/test_2471-p24-192-articles-registre.py --self-test` puis
`python -I -X utf8 tools/test_2471-p24-192-articles-registre.py`.

## 2. Les deux témoins de po-2023 sur #2766

Contre-revue de po-2023 (commentaire `8147248671` sous #2766) : « Retirer un des deux jeux
`Game Rule` laisse `verifier` sans écart […] ; le comptage par sous-chaîne trouve encore le titre
[…] Recommandation : ajouter un témoin inverse pour ces deux cas et préciser ou renforcer le
contrat de la garde. » Repris par ai-01 (`8150078034`) puis par le corps de #458 (P24-213).

La garde a été renforcée sur les deux points, puis les deux témoins sont devenus des contrôles de
l'auto-test (`tools/test_2471-p24-188-noms-jeux.py`, 29 → 31 contrôles).

**Règle 3 — le référentiel est complet.** Le registre porte ses cinq rangées `Game Rule` de champ
`Title` (`JEUX_ATTENDUS = 5`, mesuré sur `d9647bfc` le 01/01/2027). Une rangée retirée est un écart
`règle 3 | registre|Game Rule | le registre porte N jeu(x) ; 5 attendu(s)`. L'épingle est hors de
l'outil pour l'auto-test (paramètre `jeux_attendus`), dans l'outil pour la garde (`main`) et pour
le témoin du dépôt : un jeu ajouté ou retiré rougit jusqu'à ce que l'épingle soit mise à jour.

**Règle 2 — ce qui compte comme une citation.** Le texte est rendu (balises ôtées, `<em>` gardé
comme deux sentinelles, entités HTML décodées, NFC, sans casse) ; un NOM est un segment délimité
— entre guillemets (`« … »`, `“ … ”`, `" … "`) ou dans un `<em>` ; les guillemets qui doublent un
`<em>` ne comptent qu'une fois (le russe écrit `«Школа лжецов»` dans son `<em>`, mesuré sur le
registre). Une citation est un nom dont le texte EST le titre, ou une occurrence du titre hors de
tout nom délimité. Un nom plus long qui contient le titre — `The school of impostors` — n'est
plus une citation : il ne trouve plus « The school ».

Mesures faites avant d'écrire, sur le registre du dépôt (`docs/dnn-localization/eav-content.csv`)
avec le comptage neuf : 84 rangées `News` dont la colonne `fr` est non vide, 1 470 comparaisons
langue à langue (5 jeux × 7 traductions), **0 écart**, **0 occurrence hors nom délimité**. La
garde reste donc verte sans rien ré-épingler ; l'ancien comptage (sous-chaîne) et le neuf donnent
le même verdict sur les données actuelles — le neuf seul voit le nom rallongé.

Nouveaux contrôles :

- « témoin de po-2023 : un jeu retiré du registre est un écart d'inventaire (règle 3) » — la
  rangée du second jeu supprimée, `jeux_attendus=2` : un seul écart, `règle 3`, « le registre
  porte 1 jeu(x) ; 2 attendu(s) ».
- « témoin de po-2023 : un nom plus long qui contient le titre n'est pas une citation
  (`The school of impostors`) » — la cellule anglaise de l'article 9 remplacée par
  `<em>The school of impostors</em><em>The mill</em>` : `règle 2 | en : Rules_01 (The school)
  cité 0 fois, le fr 1 fois`.

Mutants rejoués (même méthode que §1) :

| mutant | ce qui change | auto-test | garde sur le dépôt |
|---|---|---|---|
| M-C | retour au comptage par sous-chaîne `norm(cellule).count(titre)` | ROUGE (1 échec) : `témoin de po-2023 : un nom plus long qui contient le titre n'est pas une citation` | vert (le compte ne bouge pas sur les données actuelles) |
| M-D | l'écart de la règle 3 retiré | ROUGE (1 échec) : `témoin de po-2023 : un jeu retiré du registre est un écart d'inventaire (règle 3)` | vert |
| M-E | `JEUX_ATTENDUS = 4` | ROUGE (1 échec) : `témoin : le registre et les cartes du dépôt sont verts` (écart `règle 3 … 5 jeu(x) ; 4 attendu(s)`) | ROUGE (1 écart), rc 1 |

Après restauration, sha256 identique (`2c1c6e1e…`). Auto-test **VERT, 31 contrôles** ; garde sur le
dépôt **VERT** : `jeux : 5 ; articles : 14 (84 rangées, dont 2 citent un jeu) ; citations
comptées : 48`, règle 1 : 40 paires, 0 écart ; règle 2 : 0 écart ; règle 3 : 0 écart.

Reproduire : `python -I -X utf8 tools/test_2471-p24-188-noms-jeux.py --self-test` puis
`python -I -X utf8 tools/test_2471-p24-188-noms-jeux.py`.

**CI** (`.github/workflows/python-tools-tests.yml`) : le pas `p24-188-noms-jeux-garde` épingle le
compte hors de l'outil — `grep -q "self-test : 29 "` devient `grep -q "self-test : 31 "`, et le
commentaire du pas dit les trois règles et les deux témoins ; le commentaire du pas
`p24-192-articles-registre` passe de 23 à 25 contrôles. Aucun autre pas touché.

## 3. Le `»` orphelin

Recensement des `»` sans ouvrant dans tous les fichiers texte suivis (`.csv`, `.json`, `.md`,
`.html`, `.txt`, `.mm`, `.svg`, `.xml`, `.xlf`, `.resx` ; profondeur remise à zéro après chaque
fermant orphelin) : **27 fichiers**. Trois familles, une seule est de la prose :

- **la prose du dépôt — un seul cas, corrigé.** `docs/dnn-localization/2471-p24-194-guillemets-es-ar-2026-12-28.md`,
  ligne 178 : `là où son style est 《 », qu'il n'emploie que dans deux cellules` ; le fermant du
  style chinois est `》` — corrigé en `《 》`. Un caractère, un octet de chaque côté.
- **les glyphes de police des cartes mentales** (16 fichiers `Cards/Fallacies/Mindmaps/**/*.svg`
  et leurs `.html` in-line) : `<glyph unicode="»" horiz-adv-x="56.0" …/>` — la déclaration d'un
  glyphe, pas du texte rendu. Rien à corriger ;
- **des littéraux de code dans cinq fiches** (trois `docs/quality/134-p24-150-…`,
  `docs/taxonomy/2438-pilote-liens-transverses-insuffisance-2026-12-26.md`,
  `docs/translation/458-fidelite-virtues-pt-2026-10-07.md`) : le `»` y est nommé entre accents
  graves comme caractère (`?`, `!`, `:`, `;`, `»`), jamais écrit comme ponctuation de phrase ;
- **les copies `Data/` de la taxonomie des sophismes** (voir ci-dessous) et l'exemple CardPen gelé :
  un défaut de contenu, pas de prose, laissé tel quel.

### Copies `Data/` de la taxonomie — mesuré, non corrigé

`Generation/Converters/Argumentum.AssetConverter/Data/Mindmap/Argumentum Fallacies - Taxonomy.csv`
(colonne `example_fr`) et `…/Data/Dnn2sxc/Argumentum Fallacies - Taxonomy.csv` (même colonne)
portent **5 cellules chacun** avec un guillemet fermant `»` sans ouvrant `«` :

- quatre cellules ouvrent par un **guillemet droit** `"` et ferment par `»` — `"Paris ! Paris
  outragé ! Paris brisé ! Paris martyrisé ! Mais Paris libéré ! »`, `"Infiniment, la pluie, La
  longue pluie, La pluie. » Emile Verhaeren`, `"La surface du pain est merveilleuse […] »`, `"Elle
  a la chaleur, l'humour […] » ` ;
- une cellule n'a **aucun ouvrant** : `Pour qui sont ces serpents qui sifflent sur vos têtes ? »
  — Racine (Andromaque, acte V, scène 5)`.

Les deux fichiers `.mm` de la même arborescence (`Argumentum_Fallacies_MindMap_Fr.mm`,
`Argumentum_Fallacies_MindMap_Fr_3.mm`) reprennent les quatre premiers entre `<i>"… »</i>` dans
leur `<richcontent TYPE="NOTE">` (4 chacun).

La référence, `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv`, est propre : `« Paris !
Paris outragé ! […] Paris libéré ! »` (espaces insécables), et l'exemple de Racine y est seul —
sans attribution de source. Les artefacts publiés (`Cards/Fallacies/Mindmaps/fr/*.content.svg`)
portent le texte sans aucun guillemet. `Generation/CardPen/examples/Argumentum_Fallacies_Face_Francais_Bis_edition_fevrier_2022.json`
porte le même défaut : référence imprimée gelée, jamais modifiée.

Pourquoi non corrigé : l'écart avec la référence n'est pas seulement typographique — l'attribution
`— Racine (Andromaque, acte V, scène 5)` n'existe que dans ces copies, et l'exemple du pain comme
celui de l'Indesit n'ont pas d'équivalent dans le CSV de référence. Corriger les guillemets sans
toucher au texte laisse la copie en désaccord avec la référence ; aligner l'un et l'autre est un
geste éditorial, pas la correction d'une citation. Le grain le déclare et ne le fait pas.

## Fichiers du grain

- `tools/test_2471-p24-192-articles-registre.py` — contrôles 5d, 5e ; en-tête 23 → 25 contrôles.
- `tools/test_2471-p24-188-noms-jeux.py` — règle 3 (`JEUX_ATTENDUS`), comptage par noms
  délimités (`texte_nomme`, `noms`, `citations`), deux témoins, en-tête et sortie `règle 3`.
- `.github/workflows/python-tools-tests.yml` — compte épingle 29 → 31 ; commentaires des deux pas.
- `docs/dnn-localization/2471-p24-194-guillemets-es-ar-2026-12-28.md` — `《 »` → `《 》`.
- `docs/dnn-localization/README.md` — la rangée d'index de cette fiche.

Aucun appel payant, aucune sonde HTTP, aucune écriture hors du dépôt, aucun rendu.

*po-2024*
