# P24-197 (#2642) — Le formulaire de contact ne lit plus le corps de la réponse : plus de rejet non géré après chaque envoi accepté

**Lane** : po-2024 (`myia-po-2024:Argumentum`) · **Date** : 2026-12-29 · **Issue** : #2642 · **Portée** : préparation dans le dépôt ; **aucune pose**, aucune écriture dans l'arbre servi, aucun envoi au formulaire vivant.
**Instrument** : `DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-p24-197-corps-vide.cjs` (banc Node, `node:vm`, sans `npm install`), plus les deux bancs du formulaire rejoués sur le bundle reconstruit.

Sauf mention contraire, les chiffres sont **mesurés** le 29/12/2026 sur `origin/master` `0a24a16b` et sur la branche `fix/2642-p24-197-lecture-corps-vide`. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## La demande

Grain du pool #458, item 10, repris tel quel :

> **P24-197** (#2642) : ce que #2786 a trouvé hors de son grain, `MobiusForms5/src/ts/index.ts` ligne 106 et les modules d'`EventsAndCourses6` en retard sur ceux du formulaire de contact. **Dire d'abord lesquels sont servis.** Contre-revue web2.

Le banc de #2786 (P24-182) désigne déjà le défaut et son correctif, dans son en-tête :

> Le SEUL rejet toléré par le bilan : celui que l'application produit elle-même en lisant le corps vide d'une réponse 204 (`console.log("success", result.json())` dans `index.ts`, debug actif). Mesure : une ligne `Uncaught (in promise) SyntaxError` dans la console du navigateur après chaque envoi réussi (P3-1 de po-2024 sur #2751, 26/12/2026). Le correctif (`result.status` à la place de `result.json()`) demande un rebuild webpack : **grain à part**, hors de ce banc.

C'est ce grain-ci.

## D'abord : qui est servi ?

Sonde en lecture seule (GET) sur les pages du site, le 29/12/2026 — trois balayages, un par famille de pages :

| Famille | Pages sondées | `2sxc/MobiusForms5` | `2sxc/EventsAndCourses6` | Autres apps vues |
|---|---:|---:|---:|---|
| Accueil de langue (`/`, `/en`, `/ru`, `/pt`, `/es`, `/ar`, `/fa`, `/zh`) | 8 | **8** | **0** | `Content`, `Accordion4` |
| Détails d'article (`/actus/details/…`) | 10 | **10** | **0** | `Content`, `Accordion4` |
| Pages FR (`/`, `/actus`, `/amis`, `/argumentation`, `/regles`, `/telechargements`) | 6 | **6** | **0** | `Content`, `Accordion4` |

**Deux réserves de forme sur ce tableau** (re-mesurées le 29/12, sur demande de la contre-revue de web2) :

- `/regles` et `/telechargements` répondent **404** sur le site servi aujourd'hui (`curl -o /dev/null -w "%{http_code}"` → `404`, contre `200` pour `/`, `/actus`, `/amis`, `/argumentation`). La page d'erreur **sert quand même le bundle** (2 occurrences de `MobiusForms5` dans son corps, comme les pages 200) : le décompte 24/24 tient, mais ces deux entrées ne sont pas des pages de contenu.
- Les 10 pages d'article ne sont liées que par **URL absolue** (`href="https://www.argumentum.games/actus/details/…"`). Une sonde qui cherche `href="/actus/details/` n'en trouve **aucune** et conclut à tort que le site n'a pas d'articles : c'est la forme des liens, pas leur absence.

**24 pages, 24 fois MobiusForms5, 0 fois EventsAndCourses6.** Les deux bundles sont pourtant atteignables par URL (HTTP 200) et leurs octets sont identiques aux blobs du dépôt (mesuré le 29/12) :

| Asset servi | sha256 | Taille |
|---|---|---:|
| `/Portals/1/2sxc/MobiusForms5/live/dist/scripts.min.js` | `ff0db10159ab3201bc653b02f641dadc8235535974dc0e0e74ac577cc3dae093` | 14 602 o |
| `/Portals/1/2sxc/MobiusForms5/staging/dist/scripts.min.js` | `ff0db10159ab3201bc653b02f641dadc8235535974dc0e0e74ac577cc3dae093` | 14 602 o |
| `/Portals/1/2sxc/EventsAndCourses6/live/dist/scripts.min.js` | `14bb6d5e34f66e272716b1429b96fe1cd0f37d23f651cb3458cd8040872a5a11` | 13 441 o |

**Conséquence, measured :** le défaut de la ligne 106 est **servi** (le formulaire de contact est sur toutes les pages) ; la copie d'EventsAndCourses6 porte le même défaut mais **n'est servie par aucune page** — c'est pourquoi elle n'est pas reprise dans ce grain (voir « Ce qui n'est pas fait, et pourquoi »).

## La cause (mesurée)

`DNNPlatform/Portals/1/2sxc/MobiusForms5/src/ts/index.ts` :

- l. 6 : `const debug = true;` — constante de compilation ;
- l. 104-117 : le chemin de succès est sous `try { … } catch (error) { … }` ;
- l. 106 (avant correctif) : `if(debug) console.log('success', result.json())`.

Le minifieur plie la condition (`debug` vaut `true`) : le bundle servi contient `console.log("success",e.json())` **sans condition** (mesuré le 29/12 sur le blob servi, 1 occurrence).

Or une vraie `Response.json()` **ne lève pas à l'appel** : elle rend une promesse, **rejetée** quand le corps est vide — et le formulaire de contact est enregistré par un **204 sans corps**. Le `try/catch` qui entoure l'habillage du succès ne voit donc jamais l'échec (une promesse rejetée n'est pas une exception), et chaque envoi accepté laisse un **rejet non géré** dans la console du visiteur. La mesure navigateur est celle de P3-1 de po-2024 sur #2751 (26/12/2026) : une ligne `Uncaught (in promise) SyntaxError` après chaque envoi réussi.

Le même motif existe dans la copie d'EventsAndCourses6 (`src/ts/index.ts` l. 80) : même ligne, même `debug = true`.

## Le changement

| Fichier | Ce qui change |
|---|---|
| `DNNPlatform/Portals/1/2sxc/MobiusForms5/src/ts/index.ts` | l. 106 : `console.log('success', result.json())` → `console.log('success', result.status)`, commentaire P24-197 au-dessus. **Une expression, rien d'autre** |
| `MobiusForms5/live/dist/scripts.min.js` et `.map`, `MobiusForms5/staging/dist/scripts.min.js` et `.map` | reconstruits depuis la source (recette ci-dessous) ; live et staging identiques octet pour octet |
| `MobiusForms5/test_2642-p24-197-corps-vide.cjs` | **nouveau** : banc du rejet non géré (4 vérifications, 1 mutant du bundle, 1 mutant du faux) |
| `MobiusForms5/test_2642-w281-bouton-envoi.cjs` | ancre du mutant `sans-catch-recaptcha` **re-mesurée** sur le bundle neuf (terser renomme ses variables) |
| `MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs` | le mutant de bundle « le catch de l'habillage rend le bouton » est **retiré** (devenu intuable) et l'invariant est repris **sur la source** ; deux assertions de contrat ajoutées ; `checkSourceContract` porte désormais aussi sur `index.ts` |
| `.github/workflows/python-tools-tests.yml` | job `mobiusforms5-p24-197-corps-vide` (slot `e5`), posé par l'outil `tools/458-p24-97-insert.py ci-job` |
| `tools/2642-p24-197-lot-6.txt` | **nouveau** : liste de pose (4 fichiers) |

## Reconstruction des bundles

Recette déjà éprouvée par W2-105 (fiche du 26/12) : `node_modules` de l'app, `webpack.config.js` forcé (`watch=false`), `NODE_OPTIONS=--openssl-legacy-provider`, `npm run build-prod -- --no-watch`. Le rebuild lit les octets du worktree : pour reproduire les blobs d'avant, les sources ont été mises dans l'état de ligne de leur blob (`index.ts` en LF comme dans la `.map`, les quatre `lib-2sxc-*.ts` en CRLF).

**Contrôle de reproductibilité** : avec la source d'avant dans cet état, la même chaîne d'outils restitue les blobs d'`origin/master` **à l'octet** — `scripts.min.js` 14 602 o `ff0db101…` et `.map` 44 282 o `a3725bf7…`. La dérive ci-dessous est donc **le changement**, pas l'outil.

**La chaîne d'outils, nommée** (réserve de la contre-revue de web2 du 29/12, mesures refaites ici) : les octets livrés se reproduisent avec **terser 5.9.0**, la version épinglée par le lockfile de `b35007ef`, **pas** avec le lockfile du dépôt aujourd'hui, **terser 5.51.4** (bumpé par #2756) — les deux versions sont lues dans `DNNPlatform/Portals/1/2sxc/MobiusForms5/package-lock.json` (mesuré). Dans le lockfile d'aujourd'hui, `friendly-errors-webpack-plugin@1.7.0` déclare des peers `webpack ^2.0.0 || ^3.0.0 || ^4.0.0` : `npm ci` échoue d'abord en ERESOLVE, et avec `--legacy-peer-deps` le rebuild **ne produit pas d'erreur mais d'autres octets** (14 552 o au lieu de 14 602 — mesuré par web2, non rejoué ici). Le rebuild de cette fiche est donc reproductible **avec terser 5.9.0** ; les bancs vérifient un **comportement**, pas une empreinte, et une dérive d'octets passerait inaperçue — d'où le nommage.

| Fichier | Avant (`origin/master`) | Après | Écart |
|---|---|---:|---|
| `MobiusForms5/…/scripts.min.js` (live = staging) | 14 602 o, `ff0db101…` | **14 602 o**, `5942be06…` | **0 octet** : `e.json()` → `e.status` (3 caractères de moins, 3 de plus) |
| `MobiusForms5/…/scripts.min.js.map` | 44 282 o, `a3725bf7…` | **44 641 o**, `b2866b2c…` | `sourcesContent` (le commentaire et la ligne), `names`, `mappings` |

**Le diff du bundle est un texte entièrement renommé, et c'est attendu.** terser tire ses noms de variables de la fréquence des caractères du fichier entier : remplacer `json()` par `status` change cet histogramme et déplace `o` et `a` dans tout le bundle. La différence sémantique est **une expression** ; la preuve n'est donc pas la lecture du diff mais le banc (ci-dessous), qui rejoue le bundle livré et détecte le défaut par son comportement.

## Le banc — témoin et vert

`test_2642-p24-197-corps-vide.cjs` monte le bundle **livré** (`live/dist/scripts.min.js`, et vérifie que `staging/dist/scripts.min.js` est le même octet pour octet) dans le bac à sable du banc W2-81, et lui fournit une réponse **fidèle** : une 204 sans corps dont `json()` rend une promesse **rejetée** (elle ne lève pas à l'appel).

| Passage | Bundle | Résultat |
|---|---|---|
| témoin `MF5_BUNDLE=<blob d'avant>` | `origin/master`, `ff0db101…` | **ROUGE**, exit 1 : `aucun rejet non gere apres un envoi accepte (1) : Unexpected end of JSON input` |
| `test_2642-p24-197-corps-vide.cjs` | branche, `5942be06…` | **VERT**, exit 0 : `BANC: 4/4 verifications OK | mutants tues 1/1 | faux tues 1/1` |
| `test_2642-w281-bouton-envoi.cjs` | branche, `5942be06…` | **VERT**, exit 0 : `BANC: 10/10 verifications OK | mutants tues 8/8` |
| `test_2642-w284-formulaire-utilisable-apres-erreur.cjs` | branche, `5942be06…` | **VERT**, exit 0 : `BANC: 13/13 verifications OK | mutants tues 15/15` |

Le lot de mutants du banc nouveau :

- **`relit-le-corps-vide`** (mutant du bundle) : remet `console.log("success",e.json())` → le scénario rouge (le rejet revient). Tué.
- **`faux-json-que-lve-a-l-appel`** (mutant du faux) : un faux dont `json()` **lève** à l'appel au lieu de rendre une promesse rejetée → le contrôle de fidélité du faux rouge. Tué. Ce mutant est dans le lot parce qu'un banc Decadeaux par un faux menteur verdirait un bundle défaillant : le défaut serait invisible.

Rejouer le témoin :

```
MF5_BUNDLE=<copie du scripts.min.js d'avant> node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-p24-197-corps-vide.cjs
```

## Les deux ancres et le mutant qui ne tenaient plus

Le rebuild renomme les variables de terser : **deux contrôles et mutants** des bancs existants ne tenaient plus sur le bundle neuf. Ils ont été repris, pas contournés.

1. **Banc W2-81** — le mutant `sans-catch-recaptcha` ne trouvait plus son ancre (0 occurrence) : l'ancre est **re-mesurée** sur le bundle neuf (`case 3:return a=s.sent()… case 4:return o=s.sent()…`), les sept autres ancres tenaient sans retouche.
2. **Banc W2-84** — le mutant `succes-rend-le-bouton-sur-erreur-dhabillage` **survivait** : il rendait le bouton dans le `catch` de l'habillage, mais ce `catch` n'était atteint que par la lecture du corps — disparue avec le correctif. Le mutant est **retiré du lot** (un mutant intuable accuse le banc, pas le bundle) et l'invariant est repris **sur la source**, où il est vérifiable : deux assertions du contrat de source (`habillage : le catch ne rend pas le bouton`, `habillage : le catch ne rend pas les champs`) et un **mutant de source** (`source-catch-habillage-rend-le-bouton`) qui doit les faire rougir. Tué.

## Ce qui n'est pas fait, et pourquoi

**EventsAndCourses6 — grain séparé.** La copie du module partagé est en retard sur celle du formulaire de contact, et son `index.ts` porte le même défaut (l. 80) ; mais :

- l'application **n'est servie par aucune page** (24 pages sondées, 0 occurrence) ;
- sa chaîne de build **n'est pas celle du formulaire** : `webpack.config.js` différent, `package-lock.json` différent (`file-loader`, `webpack-fix-style-only-entries`, `webpack ^5.55.1`), `live/dist` sans volet `staging/` ;
- la fiche du 21/12 (`docs/site/2642-w299-sendmail-eventsandcourses-2026-12-25.md`) actait déjà : « Une resynchronisation serait un grain séparé ».

Inventaire mesuré pour ce grain-là (29/12, sur `origin/master`) :

| Module partagé | MobiusForms5 | EventsAndCourses6 | Écart |
|---|---:|---:|---|
| `lib-2sxc-forms.ts` | 4 338 o | 3 231 o | W2-84 (rejets de lecture de fichier, `Field:`, `removeAttribute('disabled')`) et W2-105 (`fetchRaw`) |
| `lib-2sxc-alerts.ts` | 1 151 o | 996 o | garde de `showAlert` sur la présence de l'élément |
| `lib-2sxc-tracking.ts` | 741 o | 741 o | identiques |
| `lib-2sxc-recaptcha.ts` | 1 206 o | 1 206 o | identiques |

Le garde d'#2786 sur EC6 (`test_2642-p24-182-garde-evenements.cjs`) lit déjà la source et le bundle d'EC6 : une resync devrait être vérifiée par ce garde-là, puis par un rebuild reproductible d'EC6 — dont la chaîne d'outils n'est pas encore identifiée.

**`const debug = true`** (`index.ts` l. 6) n'est pas touché : le bundle servi journalise encore « Mobius5 loading, debug is enabled » et `console.log(formValues)` (l. 53) écrit les valeurs du formulaire dans la console du visiteur. C'est un autre défaut, hors du grain — comme pour W2-105, il est laissé à une décision de maintien.

## Liste de pose

`tools/2642-p24-197-lot-6.txt` — 4 fichiers, tous de MobiusForms5 (live et staging, `.js` et `.map`). Colonnes : chemin dans le dépôt | sha256 servi attendu | sha256 cible | chemin servi. Les cibles sont mesurées au commit de cette fiche ; le sha256 servi attendu (`ff0db101…`, `a3725bf7…`) est celui mesuré sur le site le 29/12. **Aucun CSS, aucun autre fichier.** Pose sur feu vert nommé d'ai-01 seulement.

## Ce qui n'a pas été vérifié

- Aucun envoi réel au formulaire vivant, aucune pose, aucune écriture dans l'arbre servi.
- Aucun navigateur : la ligne `Uncaught (in promise) SyntaxError` est la mesure du 26/12 (#2751) ; le banc la rejoue hors ligne, mais **la confirmation dans un navigateur reste à faire après la pose**.
- EventsAndCourses6 : ni simulée ni reconstruite (voir ci-dessus).
- La deuxième voie du formulaire (`webApi.fetch`, dépréciée) n'est pas rouverte : le bundle n'en contient plus d'appel (contrat du banc W2-81).
