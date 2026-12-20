# W2-81 (#2642) — Bouton d'envoi du formulaire de contact : désactivé pendant l'envoi, rendu sur toute issue non enregistrée

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-20 · **Issue** : #2642 · **Portée** : préparation dans le dépôt ; **aucune pose**, aucun envoi vers le formulaire vivant.
**Instrument** : `DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs` (banc Node, `node:vm`, sans `npm install`).

## La demande

Décision d'ai-01 du 19/12 20:24Z (#2642, c.7874127523) :

> **Votre constat connexe (doubles envois de visiteurs, bouton non désactivé pendant l'envoi) : accepté comme grain séparé**, préparation seulement. Une PR qui désactive le bouton pendant l'envoi et ne le réactive pas après un enregistrement réussi, avec un banc. Aucune pose sans feu vert nommé. Priorité basse : depuis le correctif de `SendMail.cs`, la réponse en erreur qui réactivait le bouton après un enregistrement ne devrait plus se produire. C'est déduit du code, à confirmer par la mesure, pas mesuré.

Sauf mention contraire, les chiffres sont **mesurés** le 20/12. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## Ce que le code faisait (master `c6373d77`)

- `DNNPlatform/Portals/1/2sxc/MobiusForms5/src/ts/index.ts`, l. 21–82 : le gestionnaire de clic n'écarte aucun clic pendant l'envoi. Le bouton n'était désactivé qu'à la ligne 72, **après** la réponse de succès (`submitButtom.setAttribute("disabled", "")`). Pendant le vol (`sendForm`, l. 56–79), il restait cliquable : `disableInputs(mobiusWrapper, true)` (l. 49) ne touche que `input,textarea,select` (`lib-2sxc-forms.ts`, l. 84–87) et le `<button app-mobius5-send>` gardait son état.
- Chaque clic relance `sendForm` → `$2sxc(button).webApi.fetch(endpoint, formValues)` (`lib-2sxc-forms.ts`, l. 79–82) avec les mêmes valeurs : le serveur enregistre une entité de plus. C'est le mécanisme que la fiche W2-80 (§ « Ce qui s'est passé ») nomme comme candidat (SUPPOSÉ : doubles clics ou réessais ; douze exemplaires en trop sur 25 envois de visiteurs, écarts de 17 s à 2 min 26).
- Une réponse en erreur (`!result.ok`, l. 59–68) appelait `enableInputs` (l. 64) mais le bouton n'avait jamais été désactivé ; l'alerte `msgError` s'affichait.

## Le changement (branche `fix/2642-w281-bouton-envoi`)

`src/ts/index.ts` :

| Lignes | Ce qui change |
|---|---|
| 24–26 | à l'entrée du gestionnaire, après `preventDefault()` : `if (submitButtom.disabled) return` puis `setAttribute('disabled', '')` — la désactivation est posée **avant le premier `await`** (l. 38), un second clic pendant le vol est écarté |
| 33 | validation échouée : `removeAttribute('disabled')` avant `msgIncomplete` |
| 42–51 | reCAPTCHA : l'appel `getRecaptchaToken` est entouré d'un `try/catch` (l. 43–47) ; jeton absent **ou** exception → `removeAttribute('disabled')` et `msgRecap` (l. 49–50) |
| 69–74 | `sendForm` appelé sous `try/catch` : une exception devient une promesse rejetée, même chemin qu'un rejet réseau |
| 76–111 | `sending.then(succès, rejet)` : réponse en erreur (`!result.ok`, l. 79–89) → `removeAttribute('disabled')` (l. 85) + `msgError` ; **succès** (l. 91–99) → le `setAttribute("disabled", "")` existant reste (l. 93) et rien ne le retire ; rejet (l. 101–111 : pas de réponse — réseau, exception `$2sxc`) → `removeAttribute('disabled')` (l. 108) + `msgError` |

`live/dist/scripts.min.js` et `staging/dist/scripts.min.js` (identiques) et leurs `.map` : reconstruits depuis la source (ci-dessous). `test_2642-w281-bouton-envoi.cjs` : le banc.

## Reconstruction du bundle (outillage, mesuré)

- `npm ci --legacy-peer-deps --no-audit --no-fund --ignore-scripts` dans `DNNPlatform/Portals/1/2sxc/MobiusForms5` : 295 paquets, 108 Mo (`friendly-errors-webpack-plugin@1.7.0` déclare `webpack ^2||^3||^4` quand le projet porte `webpack ^5.56.0` → `--legacy-peer-deps`). `node_modules/` est git-ignoré.
- `webpack.config.js` porte `watch: true` : la reconstruction hors arbre charge la config, force `watch = false`, pose `context` et `output.path` vers un dossier de travail, et se lance avec `NODE_OPTIONS=--openssl-legacy-provider` (webpack 5 sous Node 24 : `ERR_OSSL_EVP_UNSUPPORTED`, md4). Compilation 6,3 s, rc 0.
- **Contrôle de reproductibilité** : à source inchangée (`c6373d77`), le rebuild rend le blob de master à l'octet — `scripts.min.js` sha256 `68fca479eea93d82…` (blob `82deabc2…`) et `.map` sha256 `031b47ebf690a9d8…` (= blob). Le worktree est en CRLF sur le joint de la ligne 1 (`autocrlf`), le blob est en LF : le rebuild écrit le blob LF.
- Sortie du grain : `scripts.min.js` **14 037 o**, sha256 `5bb9b81c0dc87ddb421c748ebd93f92a524e6dff357cb9a486bd072e0a05e6ef` (blob `e32ecf56001735a834f510ddc7813c150e87ef20`) ; `.map` 42 121 o, sha256 `b4495666f7133efb1ceec802ece04d143b519d4c744cfbbb8873717a79d9a04d` (blob `9566bdedad6bcf4c6caa62356da2434cc2057af1`) ; live et staging identiques (même blob `e32ecf56…`).
- `styles.min.css` **non touché** : la reconstruction locale rend 1 128 o contre 1 133 o au blob (dérive de version dart-sass) ; hors du grain, les feuilles de style ne changent pas.

## Le banc

`node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs` — Node v24.19.0 ; std-lib seule, aucun `npm install`, aucun réseau, aucun navigateur.

Il exécute le bundle **livré** (`live/dist/scripts.min.js`) dans `node:vm` avec un DOM factice minimal (attributs, classes, dataset, événements ; `$2sxc` et `grecaptcha` injectés) ; il lit aussi `src/ts/index.ts` et compare les deux dist.

| # | Vérification | Attendu |
|---|---|---|
| 1 | succès (`ok:true` pendant le vol) | bouton désactivé dès le clic (avant tout `await`), un seul `fetch` malgré un second clic délivré par `dispatchEvent`, `msgSending` puis `msgOk`, bouton toujours désactivé après succès, clic après succès sans effet |
| 2 | réponse en erreur (`ok:false`) | bouton rendu + `msgError` ; second clic → 2e `fetch` ; succès au 2e essai → bouton reste désactivé |
| 3 | validation échouée (`data-pristine-required` vide) | aucun `fetch`, bouton rendu, `msgIncomplete` ; champ rempli → l'envoi part |
| 4 | reCAPTCHA sans jeton (`execute` → null) | aucun `fetch`, bouton rendu, `msgRecap` |
| 5 | reCAPTCHA qui rejette | aucun `fetch`, bouton rendu, `msgRecap` |
| 6 | reCAPTCHA avec jeton | jeton dans `formValues.Recaptcha`, bouton désactivé pendant le vol |
| 7 | rejet de la requête (réseau) | bouton rendu + `msgError`, réessai possible |
| 8 | `sendForm` jette (`$2sxc` absent) | bouton rendu + `msgError`, réessai possible |
| 9 | contrat source TS | 1 garde `disabled`, 1 désactivation d'entrée, 4 rendus, 1 désactivation de succès ; désactivation avant le 1er `await` |
| 10 | contrat bundles | live == staging ; 4 `removeAttribute("disabled")`, 2 `setAttribute("disabled","")` ; `.map` livrés |

**Mutants (9)** — sur le texte du bundle livré, une garde ou un rendu retiré à la fois : `sans-desactivation-entree`, `sans-garde-disabled`, `reactive-apres-succes`, `sans-rendu-sur-reponse-en-erreur`, `sans-rendu-sur-validation-echouee`, `sans-rendu-sans-jeton-recaptcha`, `sans-catch-recaptcha`, `sans-rendu-sur-rejet-reseau`, `sans-catch-exception-sendform`. Chacun doit faire rougir son scénario ; sinon le banc le nomme `FAIL mutant … : SURVIT au scenario cible`.

**Mesures (20/12, processus en priorité BELOW_NORMAL)** :

- bundle du grain : `BANC: 10/10 verifications OK | mutants tues 9/9`, rc 0 ;
- témoin sur le bundle et la source d'avant (`c6373d77`, copie hors dépôt) : `BANC: 2/10 verifications OK | mutants tues 1/9`, rc 1 — les sept scénarios qui exigent le nouveau comportement rougissent ; seuls « validation échouée » et « reCAPTCHA sans jeton » passent (l'ancien code montrait déjà l'alerte ; il ne désactivait simplement jamais le bouton) ;
- référence DOM (Chromium via Playwright, 20/12) : `setAttribute('disabled','false')` → `disabled === true` (attribut booléen) ; `button.click()` sur un bouton désactivé ne déclenche aucun `click` ; `removeAttribute('disabled')` rétablit le clic. Le DOM factice suit ces règles ; le second clic du scénario 1 est délivré comme un `dispatchEvent` (clic programmé) : c'est la garde JavaScript qui est éprouvée.

## Constat voisin, non corrigé (hors grain)

- `lib-2sxc-forms.ts`, l. 89–92 : `enableInputs` pose `disabled="false"` sur chaque champ. Un attribut booléen présent désactive l'élément quelle que soit sa valeur (mesuré dans Chromium, ci-dessus) : **après une réponse en erreur, les champs restent désactivés** — le visiteur peut recliquer le bouton (rendu par ce grain) mais ne peut pas corriger sa saisie. De même `disableInputs(wrapper, false)` (l. 84–87) ignore `state` : les champs restent désactivés après succès. Ce grain ne les touche pas ; à dispatcher si souhaité.

## Ce qui n'est pas fait

- Aucune écriture dans l'arbre servi, aucune pose : les fichiers servis restent ceux d'avant. Le bundle corrigé n'atteint le site qu'après fusion et une pose sur feu vert nommé.
- Aucun envoi d'essai vers le formulaire vivant ; aucune mesure dans un vrai navigateur sur la page servie.
- Banc non branché en CI : `.github/workflows/python-tools-tests.yml` non modifié (le jeton de la lane n'a pas la portée `workflow`) ; précédent à suivre : job séparé `accordion4-bs5-contract` (`node …/*.cjs`, aucun `npm install`).
- `docs/site/README.md` : rangée ajoutée par l'outil d'insertion par slot (slot `e4`).

## État

PR ouverte (Réfs #2642). Fusion : ai-01 / mainteneur.

*web2*