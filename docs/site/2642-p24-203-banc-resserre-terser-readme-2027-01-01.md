# P24-203 (#2642) — le banc W2-81 ne tolère plus le rejet que #2791 a supprimé, et le README du module nomme terser 5.9.0

**Lane** : po-2024 (`myia-po-2024:Argumentum`) · **Date** : 2027-01-01 · **Issue** : #2642 · **Portée** : dépôt seulement ; aucun rebuild, aucun bundle touché, aucune pose.
**Instrument** : `DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs` (banc Node, `node:vm`), et le `package-lock.json` du module lu par programme.

Sauf mention contraire, les chiffres sont **mesurés** le 01/01/2027 sur `origin/master` `d9647bfc` et sur la branche `fix/2642-p24-203-banc-resserre-readme-terser` (Node v24.6.0, Git Bash, Windows). Les chiffres d'octets de la reproduction du bundle sont ceux de web2 (contre-revue de #2791, 29/12/2026) : ils sont **rapportés**, non rejoués ici.

## La demande

Grain du pool #458, item 7, repris tel quel :

> **P24-203** (#2642) : le banc de #2786 tolère encore le rejet que #2791 a supprimé (`estRejetDeLectureDuCorpsVide`) : le resserrer. Écrire dans le README du module la version de terser qui refait les fichiers à l'octet (5.9.0, pas 5.51.4).

## Ce qui change

| Fichier | Ce qui change |
|---|---|
| `DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs` | la fonction `estRejetDeLectureDuCorpsVide` et son filtre dans le bilan sont **retirés** ; le bilan exige `unhandled.length === 0` et **nomme la raison** : `rejet non gere pendant le scenario (N) : <message>` ; en-tête et commentaire du compteur mis à jour. Aucun compte ne change : 11 vérifications, 8 mutants du bundle, 2 mutants du faux |
| `DNNPlatform/Portals/1/2sxc/MobiusForms5/README.md` | section nouvelle « Reconstruire le bundle (dépôt Argumentum, #2642 / P24-203) » : **terser 5.9.0** (lockfile de `b35007ef`), pas 5.51.4 (lockfile d'aujourd'hui, bump #2756) ; `npm ci` échoue en ERESOLVE, `--legacy-peer-deps` est nécessaire ; la recette ; et l'avertissement que les bancs vérifient un comportement, pas une empreinte |

Le nom `estRejetDeLectureDuCorpsVide` ne survit dans le **code** que dans le commentaire qui explique le retrait : `git grep -n estRejetDeLectureDuCorpsVide -- DNNPlatform` → **1 occurrence, un commentaire** (la fonction n'existe plus). Sans le filtre de chemin, le même `git grep` rend **5 lignes** sur la tête : le commentaire du banc, plus les quatre lignes de la présente fiche et de sa rangée d'index, qui citent le nom. Les deux autres bancs du formulaire n'avaient aucune tolérance : `test_2642-w284-formulaire-utilisable-apres-erreur.cjs` l. 514 et `test_2642-p24-197-corps-vide.cjs` l. 91 exigent déjà zéro rejet non géré (mesuré).

## Pourquoi la tolérance pouvait partir

P24-182 (#2786) tolérait **un seul** rejet non géré : celui que l'application produisait elle-même en lisant le corps vide de la 204 (`console.log("success", result.json())`, `index.ts`). P24-197 (#2791) a supprimé cette lecture : le bundle livré journalise `result.status`. Sur le bundle de `d9647bfc`, mesure : `console.log("success",e.status)` → **1** occurrence, `console.log("success",e.json())` → **0**. Plus aucune source de rejet n'existe dans les scénarios : la tolérance ne couvrait plus rien d'offert, elle ne couvrait plus que le défaut.

## Mesures — avant / après

| Passage | Banc de `master` (`d9647bfc`, tolérant) | Banc de la branche (resserré) |
|---|---|---|
| bundle livré (`5942be06…`), sans `MF5_BUNDLE` | `BANC: 11/11 verifications OK \| mutants tues 8/8 \| mutants du faux tues 2/2`, exit 0 | idem, exit 0 |
| témoin « relit le corps » : bundle livré, `e.status` → `e.json()` (une expression, copie hors dépôt) | **VERT**, exit 0 — `OK succes-desactive-pendant-lenvoi-et-le-laisse-desactive`, 11/11 | **ROUGE**, exit 1 — `ROUGE succes-desactive-pendant-lenvoi-et-le-laisse-desactive: rejet non gere pendant le scenario (1) : Unexpected end of JSON input` ; 10/11, mutants 8/8 |
| témoin « bundle d'avant P24-197 » : blob `ff0db101…` de `1fabe411^` | 11/11 vérifications OK, exit 1 (seule l'ancre du mutant `sans-catch-recaptcha` manque : 7/8) — le scénario de succès, lui, **passe** | **ROUGE**, exit 1 — même message sur le scénario de succès ; 10/11, mutants 7/8 (même ancre absente) |

Le premier témoin est le plus net : le **même** bundle fautif passe le banc de `master` (la tolérance avalait le rejet) et rougit sur le banc resserré, sur le scénario nommé. Le second est le bundle réellement servi avant le correctif.

Commandes qui rejouent ces mesures (depuis la racine de la branche ; `MF5_BUNDLE` désigne un bundle hors dépôt) :

```
node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs
git show 1fabe411^:DNNPlatform/Portals/1/2sxc/MobiusForms5/live/dist/scripts.min.js > .tmp/mf5-avant.min.js
MF5_BUNDLE=.tmp/mf5-avant.min.js node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs
node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs
node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-p24-197-corps-vide.cjs
node DNNPlatform/Portals/1/2sxc/EventsAndCourses6/test_2642-p24-182-garde-evenements.cjs
```

Les trois autres bancs, sur la branche : W2-84 `BANC: 13/13 verifications OK | mutants tues 15/15` ; P24-197 `BANC: 4/4 verifications OK | mutants tues 1/1 | faux tues 1/1` ; garde EC6 `GARDE: 2/2 verifications OK | mutants tues 4/4`. Tous exit 0.

Les échanges de fichier pour mesurer l'avant (banc de `master` remis dans l'arbre, puis le mien) se sont faits par copie de sauvegarde et restauration, jamais par `git checkout` ; sha256 du banc resserré avant et après l'échange : `deb72714eeaf8302987b9a8328044ad7d5905a3336443f293a5133944f6dd1b9`, identique.

## La note du README — ce qui est mesuré ici

Lus par programme dans `DNNPlatform/Portals/1/2sxc/MobiusForms5/package-lock.json` (mesuré le 01/01/2027) :

| Origine du lockfile | `node_modules/terser` |
|---|---|
| `origin/master` (`d9647bfc`) | **5.51.4** |
| `b35007ef` (27/12) | **5.9.0** |

`friendly-errors-webpack-plugin` **1.7.0**, peers `webpack ^2.0.0 || ^3.0.0 || ^4.0.0` (même lockfile, mesuré) : c'est la source de l'`ERESOLVE` de `npm ci`. Les tailles et empreintes des deux bundles (14 602 o `5942be06…` avec 5.9.0 ; 14 552 o `33c2aad8…` avec 5.51.4) sont celles mesurées par web2 le 29/12 ; le rebuild n'a **pas** été rejoué ici. La note est en français, langue de travail des mainteneurs, dans un README amont 2sxc par ailleurs en anglais ; une resynchronisation du module avec l'amont l'emporterait — le fait est retrouvable dans cette fiche et dans celle de P24-197.

## Ce qui n'est pas fait, et pourquoi

- **Aucun bundle reconstruit, aucune source applicative touchée** : le grain est un resserrement de banc et une note. Les blobs `live`/`staging` restent ceux de `d9647bfc`.
- **Aucun nouveau mutant au lot du banc** : le mutant du défaut (`relit-le-corps-vide`) est déjà au lot de `test_2642-p24-197-corps-vide.cjs`, qui le tue ; l'ajouter à W2-81 doublerait le même contrôle. L'effet du resserrement est montré par les deux témoins ci-dessus.
- **EventsAndCourses6** : rien, son banc n'a pas de tolérance de ce genre.

## Ce qui n'a pas été vérifié

- Les contrôles CI sur la tête de la PR (le job `mobiusforms5-ec6-contracts` joue les trois bancs ; il ne fige aucun compte et le workflow n'est pas touché par ce grain).
- Le rebuild `npm ci` / webpack : ni rejoué ni re-mesuré ; les octets cités sont ceux de web2 (29/12/2026).
- Aucun navigateur : tout est hors ligne, dans `node:vm`.
