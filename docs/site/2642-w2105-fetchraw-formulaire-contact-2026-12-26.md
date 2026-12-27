# W2-105 (#2642) — Le formulaire de contact lit la réponse par `fetchRaw` : plus d'« une erreur est survenue » après un envoi accepté

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-26 · **Issue** : #2642 · **Portée** : préparation dans le dépôt ; **aucune pose**, aucune écriture dans l'arbre servi, aucun envoi vers le formulaire vivant.
**Instrument** : `DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs` (banc Node, `node:vm`, sans `npm install`), rejoué avec le faux `$2sxc` qui suit la bibliothèque servie.

Sauf mention contraire, les chiffres sont **mesurés** le 26/12 sur la branche `fix/2642-w2105-fetchraw-formulaire`, partie de `master` `0de2e4dd`. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## La demande

Grain d'ai-01 du 26/12 (#2642, c.8093167529, 12:38:55Z) :

> Le formulaire annonce « une erreur est survenue » après un envoi accepté (204) : `sendForm` appelle `sxc.webApi.fetch`, qui dans le 2sxc 22.01 servi est déprécié et lit la réponse comme du JSON (`fetchJson`) ; un 204 sans corps rejette, et `fetchRaw` rend la réponse avec `ok = true`. (1) `fetch` → `fetchRaw` dans `sendForm` ; la copie d'EventsAndCourses6 (l. 70) porte la même ligne : même correction, dans la même PR si la reconstruction ne change rien d'autre. (2) Reconstruire le bundle ; attendu (dérivé) : trois octets de plus (`Raw`), 14 602 au lieu de 14 599, rien d'autre ; un autre écart : s'arrêter et le publier. (3) Le faux `$2sxc` du banc suit la bibliothèque servie : `fetch` lit du JSON et rejette sur un corps vide, `fetchRaw` rend la réponse ; témoin exigé : avec ce faux, le bundle actuel est rouge sur l'envoi accepté. (4) La liste de pose, même forme que `tools/2642-w289-lot-4.txt`. (5) En lecture seule, un nombre et rien d'autre : combien de messages identiques, du même expéditeur, à moins d'une heure d'écart, dans `ContactSimple` ?

## La cause (mesurée)

`DNNPlatform/DesktopModules/ToSic.Sxc/js/2sxc.api.min.js` (2sxc 22.01, bibliothèque servie) : `fetch(e,t,n)` prévient que la méthode est dépréciée puis appelle `this.fetchJson(e,t,n)` ; `fetchJson` = `this.fetchRaw(e,t,n).then(e => e.json())` ; `fetchRaw` rend la `Response` brute. Un `204 No Content` n'a pas de corps : `.json()` rejette. Le rejet arrive dans la branche d'erreur du `.then` de `index.ts` (l. 93 : `showAlert(mobiusWrapper, 'msgError')`) : `msgError` s'affiche, `msgOk` (l. 105) jamais — alors que le serveur a enregistré la demande. La ligne fautive date de l'import de 2022.

## Le changement

| Fichier | Ce qui change |
|---|---|
| `DNNPlatform/Portals/1/2sxc/MobiusForms5/src/ts/lib-2sxc-forms.ts` | `sendForm` (l. 84–90) : `sxc.webApi.fetch(endpoint, formData)` → `sxc.webApi.fetchRaw(endpoint, formData)` (l. 89), commentaire W2-105 au-dessus. Rien d'autre |
| `DNNPlatform/Portals/1/2sxc/EventsAndCourses6/src/ts/lib-2sxc-forms.ts` | même correction (l. 72), même `if (!result.ok)` dans son `index.ts` (l. 68) |
| `MobiusForms5/live/dist/scripts.min.js`, `.map` et `staging/dist/…` | reconstruits depuis la source (ci-dessous) ; live et staging identiques |
| `EventsAndCourses6/live/dist/scripts.min.js`, `.map` | reconstruits depuis la source (ci-dessous) ; EC6 n'a pas de volet `staging/` |
| `test_2642-w281-bouton-envoi.cjs` | faux `$2sxc` fidèle à la bibliothèque servie : `fetch` → `fetchRaw().then(r => r.json())`, `fetchRaw` → la réponse ; `scenarioSucces` résout une réponse **204 sans corps** ; override `MF5_BUNDLE` pour rejouer un bundle hors dépôt ; contrats source (`sxc.webApi.fetchRaw(endpoint, formData)` ×1, `sxc.webApi.fetch(` ×0) et bundle (`webApi.fetchRaw(` ×1, `webApi.fetch(` ×0) |

`lib-2sxc-forms.ts` n'a que deux copies dans le dépôt (`git ls-files | grep lib-2sxc-forms`) : MobiusForms5 et EventsAndCourses6. Les deux sont corrigées ; aucun autre fichier n'appelle `webApi.fetch`.

## Reconstruction des bundles (recette `docs/site/2642-w281`, `w284`)

Hors arbre : `node_modules` de l'app (`npm ci --legacy-peer-deps --no-audit --no-fund --ignore-scripts`), `webpack.config.js` chargé et forcé (`watch=false`, `context`, `output.path`), `NODE_OPTIONS=--openssl-legacy-provider`, priorité BELOW_NORMAL. Le rebuild lit les octets du worktree : pour la reproduction des blobs d'avant, les sources ont été mises dans l'état de ligne de leur blob (`index.ts` de MobiusForms5 en LF comme dans la `.map` de W2-84, les autres TS en CRLF).

| Fichier | Avant (`origin/master`) | Après | Écart |
|---|---|---:|---|
| `MobiusForms5/…/scripts.min.js` (live = staging) | 14 599 o, `38394b49…` | **14 602 o**, `ff0db101…` | +3 o (`Raw`) ; `après == avant.replace("webApi.fetch(", "webApi.fetchRaw(")` : **vrai** |
| `MobiusForms5/…/scripts.min.js.map` | 43 979 o, `f1008011…` | **44 282 o**, `a3725bf7…` | seuls `sourcesContent[3]` (lib-2sxc-forms.ts), `names` (`fetch` → `fetchRaw`) et `mappings` diffèrent |
| `MobiusForms5/…/styles.min.css` et `.map` | `ae07447c…`, `715211b2…` | identiques | aucun |
| `EventsAndCourses6/live/dist/scripts.min.js` | 13 438 o, `ae1a0a8b…` | **13 441 o**, `14bb6d5e…` | +3 o (`Raw`) ; même égalité `replace` : **vraie** |
| `EventsAndCourses6/live/dist/scripts.min.js.map` | 40 262 o, `937fa244…` | **40 479 o**, `f5a10849…` | seuls `sourcesContent[3]`, `names` et `mappings` diffèrent |
| `EventsAndCourses6/live/dist/styles.min.css` et `.map` | `35035560…`, `ea710695…` | identiques | aucun |

**Contrôle de reproductibilité** : avec la source d'avant dans l'état décrit, le rebuild rend les blobs `origin/master` **à l'octet** — MobiusForms5 `.js` 14 599 o `38394b49…` et `.map` 43 979 o `f1008011…`, EC6 `.js` 13 438 o `ae1a0a8b…` et `.map` 40 262 o `937fa244…`, CSS inchangés. La `.map` diffère donc du blob d'avant par la seule édition de `lib-2sxc-forms.ts` (plus la dérive `mappings`/`names` qu'elle entraîne).

## Le banc — témoin et vert

Faux `$2sxc` : `webApi.fetch(endpoint, formData)` → `webApi.fetchRaw(endpoint, formData).then(r => r.json())`, `webApi.fetchRaw` → la `Response` (comptée dans `fetchCtl.calls`). `scenarioSucces` résout `{ ok: true, status: 204, json() { throw new SyntaxError('Unexpected end of JSON input'); } }`, la réponse que le serveur envoie.

| Passage | Bundle | Résultat |
|---|---|---|
| témoin `MF5_BUNDLE=<blob d'avant>` `test_2642-w281` | `origin/master`, `38394b49…` | **ROUGE**, exit 1 : `BANC: 6/10 verifications OK` — 4 scénarios rouges sur l'envoi accepté (`succes-desactive-pendant-lenvoi-et-le-laisse-desactive`, `erreur-reponse-…`, `recaptcha-jeton-…`, `rejet-reseau-…`) |
| `test_2642-w281` (bundle corrigé) | branche, `ff0db101…` | **VERT**, exit 0 : `BANC: 10/10 verifications OK` / `mutants tues 8/8` |
| `test_2642-w284` (bundle corrigé) | branche, `ff0db101…` | **VERT**, exit 0 : `BANC: 13/13 verifications OK` / `mutants tues 15/15` |

Les ancres des 8 mutants de W2-281 tiennent sur le nouveau texte (aucune retouche). Le contrat source échoue sur la source d'avant (`sxc.webApi.fetch(` y est présent, `fetchRaw` absent).

EventsAndCourses6 n'a pas de banc hors ligne : sa correction est éprouvée par le rebuild seul (même ligne, même bibliothèque servie), pas par une simulation.

## ContactSimple — la question d'ai-01 (lecture seule)

Base servie `ArgumentumGames_staging` (`\SQLEXPRESS`, `sqlcmd -E`, lots `SELECT`/`PRINT`/`SET` uniquement, BELOW_NORMAL ; aucune valeur de contenu imprimée). Type `ContactSimple` = `AppId 50`, `ContentTypeId 309` : 100 entités dont 72 portent un message et un expéditeur non vides ; horodatage stocké `AAAA-MM-JJTHH:MM:SS` (heure locale, converti en 126).

**60** messages identiques, du même expéditeur, à moins d'une heure d'écart : 21 groupes (7 de 2, 13 de 3, 1 de 7 ; 67 paires ; écart maximal 146 s ; 21 groupes sous l'heure = tous ; nom d'expéditeur identique dans chaque paire). Sans la condition d'expéditeur, mêmes 67 paires.

## Liste de pose

`tools/2642-w289-lot-5.txt` (même forme que `lot-4` : chemin dépôt | sha256 servi attendu | sha256 cible | chemin servi) : 6 fichiers — MobiusForms5 `scripts.min.js` et `.map` en `live` et en `staging` (servi `38394b49…` / `f1008011…`), EventsAndCourses6 `live/dist/scripts.min.js` et `.map` (servi `6caab140…` — le blob d'avant en CRLF — / `937fa244…`). Aucun CSS. Pose sur feu vert nommé d'ai-01 seulement.

## Ce qui n'a pas été vérifié

- Aucun envoi réel au formulaire vivant, aucune pose, aucune écriture dans l'arbre servi ou la base : la preuve « un envoi de contrôle affiche `msgOk` » vient après la pose (feu vert d'ai-01, fenêtre 00:00–05:00Z).
- EventsAndCourses6 : pas de banc ni de navigateur ; le comportement sur son formulaire n'est pas simulé.
- Le `debug = true` de `index.ts` (console) n'est pas touché.
