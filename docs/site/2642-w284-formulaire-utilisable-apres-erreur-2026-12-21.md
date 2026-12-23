# W2-84 (#2642) — Formulaire de contact : utilisable après toute erreur

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-21 · **Issue** : #2642 · **Portée** : préparation dans le dépôt ; **aucune pose**, aucune écriture dans l'arbre servi, aucun envoi vers le formulaire vivant.
**Instrument** : `DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs` (banc Node, `node:vm`, sans `npm install`), qui requiert le DOM factice du banc W2-81.

Sauf mention contraire, les chiffres sont **mesurés** le 21/12 sur la branche `fix/2642-w284-formulaire-utilisable-apres-erreur`, partie de `master` `88e93963`. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## La demande

Décision d'ai-01 du 21/12 (#2642, c.7901697779) :

> **W2-84 — le formulaire reste utilisable après toute erreur.** C'est la proposition de web2 du 20/12 (#2648 c.7893524650), qui n'avait pas de numéro (collision avec W2-82). - un `try/catch` externe qui **rend d'abord le bouton**, puis une alerte gardée sur la présence de l'élément ; - des alertes gardées dans les `.then` ; - `enableInputs` : `removeAttribute('disabled')` au lieu de `setAttribute('disabled','false')`. Le fichier est partagé : le dire, avec ses copies ; - le cas D (`getFormValues` qui rejette ou ne se règle jamais) tranché ; - scénarios et mutants au banc, une reconstruction du bundle, une PR signée `*web2*`, contre-revue de po-2024 ; - puis une seule pose W2-81 + W2-84, sur feu vert nommé.

Origine : les cas A à D mesurés par po-2024 le 20/12 (#2648 c.7891059167) et ma réponse (c.7893524650).

## Ce que le code faisait (`master` `88e93963`)

- **Cas A — modèle sans `#msgSending`** : `index.ts` l. 62–63 fait `disableInputs(mobiusWrapper, true)` puis `showAlert(mobiusWrapper, 'msgSending')`. `showAlert` (`lib-2sxc-alerts.ts` l. 13) écrit `(wrapper.querySelector('#msgSending') as HTMLElement).style.display = 'block'` sans garde : `null.style` lève une `TypeError`, le gestionnaire n'a pas de `catch` → champs et bouton restent désactivés, aucun envoi, aucune alerte.
- **Cas B, C — modèle sans `#msgError`** : la réponse en erreur (`index.ts` l. 82) et le rejet (`index.ts` l. 105) appellent `showAlert(mobiusWrapper, 'msgError')` **avant** `enableInputs` et `removeAttribute('disabled')` : la même `TypeError` dans le `.then` → rejet non géré, bouton et champs restent désactivés.
- **Cas D — `getFormValues` qui rejette ou ne se règle jamais** : `getFieldValue` (`lib-2sxc-forms.ts` l. 62–66) ne branche que `reader.onload` ; `FileReader` en erreur ou annulé ne règle jamais la promesse. `promiseFileMap` (l. 15–17) fait `file.Encoded.then((result) => resolve(...))` sans gestionnaire de rejet : une promesse rejetée (ex. `FileReader` absent → `ReferenceError` dans l'exécuteur) laisse la promesse de `promiseFileMap` pendante, donc `Promise.all` puis `await getFormValues` (l. 38) pendants : bouton désactivé, aucun message, pour toujours.
- **`enableInputs`** (`lib-2sxc-forms.ts` l. 89–92) pose `setAttribute('disabled', 'false')`. Un attribut booléen présent désactive l'élément quelle que soit sa valeur (mesuré dans Chromium le 20/12, fiche W2-81) : après une réponse en erreur, le bouton revient (W2-81) mais **les champs restent désactivés**.
- **Exception synchrone de `sendForm`** : `index.ts` l. 70–74 la convertissait en `Promise.reject` ; le rejet passait par `enableInputs` (défaut ci-dessus).

## Le changement (branche `fix/2642-w284-formulaire-utilisable-apres-erreur`)

| Fichier | Ce qui change |
|---|---|
| `src/ts/lib-2sxc-alerts.ts` | `showAlert` : l'élément `#<id>` est cherché, affiché **seulement s'il existe** (`if (message)`) — plus de `TypeError` quand le modèle ne porte pas l'alerte. Toutes les alertes du formulaire passent par cette fonction : la garde couvre le vol (`msgSending`), le succès (`msgOk`) et les sorties en erreur |
| `src/ts/lib-2sxc-forms.ts` | `enableInputs` : `elem.removeAttribute('disabled')` remplace `setAttribute('disabled', 'false')`. `getFieldValue` (cas `file`) : `reader.onerror` et `reader.onabort` rejettent (`reader.error`, à défaut une `Error` neuve), gestionnaires posés **avant** `readAsDataURL` ; `promiseFileMap` propage le rejet (`(error) => reject(error)`) |
| `src/ts/index.ts` | le corps du gestionnaire devient `submitMobius5(event, mobiusWrapper, submitButtom)` appelé sous un `try/catch` **externe** : le `catch` consigne, puis **rend d'abord le bouton** (`removeAttribute('disabled')`), puis les champs (`enableInputs`), puis `showAlert('msgError')` (gardée). Dans les deux `.then` (réponse en erreur, rejet) : `enableInputs` puis `removeAttribute('disabled')` **avant** `showAlert` et `showConfigWarnings`. Succès : `setAttribute("disabled", "")` d'abord, puis l'habillage sous un `try/catch` local consigné — une erreur après un enregistrement réussi **ne rend pas le bouton** (un second clic enregistrerait deux fois, W2-81). Le `try/catch` interne autour de `sendForm` est supprimé : le `catch` externe couvre l'exception synchrone, même sortie |
| `live/dist/scripts.min.js`, `.map` et `staging/dist/…` | reconstruits depuis la source (ci-dessous), live et staging identiques |
| `test_2642-w281-bouton-envoi.cjs` | harnais exporté (DOM factice, `mountApp`) et étendu (`alerts`, `file`, `fileRead`, `noFileReader`, `trackingThrows`) ; ancres des mutants re-mesurées sur le nouveau texte ; contrats 4 → 5 rendus du bouton (source) et 4 → 6 `removeAttribute("disabled")` (bundle) ; mutant `sans-catch-exception-sendform` retiré (le `try/catch` interne qu'il retirait n'existe plus : le mutant serait équivalent) |
| `test_2642-w284-formulaire-utilisable-apres-erreur.cjs` | nouveau banc |

## Le fichier partagé et ses copies (mesuré : `git ls-files | grep lib-2sxc-`)

`lib-2sxc-forms.ts` et `lib-2sxc-alerts.ts` portent en tête « shared code used in various 2sxc apps … EventsAndCourses6, MobiusForms5 … Gallery7 ». État mesuré sur `88e93963` :

| Fichier | Copies dans le dépôt | Blob avant | Blob après |
|---|---|---|---|
| `lib-2sxc-alerts.ts` | 2 : `EventsAndCourses6` (`1a452b88…`), `MobiusForms5` (`1a452b88…`, identiques) | `1a452b88…` | `MobiusForms5` seul change |
| `lib-2sxc-forms.ts` | 2 : `EventsAndCourses6` (`d4b7decf…`), `MobiusForms5` (`31526dbd…`, **déjà différents**) | `31526dbd…` | `MobiusForms5` seul change |
| `lib-2sxc-recaptcha.ts`, `lib-2sxc-tracking.ts` | 2 chacune, identiques — non touchées | | |

Gallery7 n'a **aucun** fichier `lib-2sxc-*.ts` (mesuré). Seules les copies MobiusForms5 sont modifiées : les copies d'EventsAndCourses6 gardent les défauts (hors grain). Une resynchronisation serait un grain séparé.

## Le cas D, tranché

- **Rejette** : `FileReader` absent (`ReferenceError` dans l'exécuteur), `onerror`, `onabort` → la promesse rejette, `promiseFileMap` propage, `await getFormValues` lève, le `catch` externe rend bouton et champs et affiche `msgError` ; aucun envoi.
- **Ne se règle jamais** : `FileReader` envoie toujours `load`, `error` ou `abort` (SUPPOSÉ d'après la spécification, non mesuré dans un vrai navigateur — le banc simule les trois). Aucun minuteur n'est posé : une promesse qui ne se règle jamais sans événement (ex. un `FileReader` qui ne répond pas) laisserait le bouton désactivé — résidu déclaré, hors d'un `try/catch`.

## Reconstruction du bundle (mesuré)

- Depuis le clone principal (où vit `node_modules/`, 295 paquets, git-ignoré), webpack hors arbre : `watch=false`, `context` = dossier de l'app, `output.path` = dossier de travail, `NODE_OPTIONS=--openssl-legacy-provider` (webpack 5 sous Node 24), priorité BELOW_NORMAL. Compilation 7,2 s, rc 0. Même recette que W2-81 (scripts hors dépôt).
- `scripts.min.js` **14 599 o**, sha256 `38394b495b91bf50acaf2eea9caffa6cabee91eb44c8febe82d2dee437a5b9d7`, blob `c34301097d468291dc811680e05b6b15753c96fe` ; `.map` 43 979 o, sha256 `f1008011d62b4197d3c234b2fcbb19ba1e537f0954ebff5c6345c4d18c24b572`, blob `4c140885d9fa92a09b5727312e739ac457f13ea4`. Live et staging : même blob. W2-81 avait laissé le blob `e32ecf56…` (sha256 `5bb9b81c…`) ; `master` d'avant #2648 portait `82deabc2…`.
- `styles.min.css` non touché (dérive dart-sass déjà constatée par W2-81 : 1 128 o rendus contre 1 133 o au blob).
- Marqueurs comptés dans le bundle : `removeAttribute("disabled")` ×6 (5 rendus du bouton + `enableInputs`), `setAttribute("disabled","")` ×2, `setAttribute("disabled","false")` ×0, `onerror=` ×1, `onabort=` ×1.

## Le banc W2-84

`node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs` — Node v24.19.0, std-lib seule, BELOW_NORMAL. Il exécute le bundle livré dans le DOM factice du banc W2-81 (`require('./test_2642-w281-bouton-envoi.cjs')`), avec un `FileReader` factice qui joue `load`, `error` ou `abort`.

| # | Vérification | Attendu |
|---|---|---|
| 1 | modèle sans `#msgSending` (cas A) | l'envoi part (1 `fetch`), aucune alerte pendant le vol, puis `msgOk`, bouton toujours désactivé, 0 rejet du gestionnaire |
| 2 | modèle sans `#msgError`, réponse en erreur (cas B) | bouton et champ rendus, aucune alerte, 0 rejet ; la valeur corrigée part dans le second envoi |
| 3 | modèle sans `#msgError`, rejet de la requête (cas C) | bouton et champ rendus, aucune alerte, 0 rejet ; réessai possible |
| 4 | `FileReader` absent (cas D) | 0 `fetch`, bouton et champ rendus, `msgError` |
| 5 | lecture du fichier en erreur (`onerror`) | 0 `fetch`, bouton et champ rendus, `msgError` |
| 6 | lecture du fichier annulée (`onabort`) | 0 `fetch`, bouton et champ rendus, `msgError` |
| 7 | fichier lu (`load`) — témoin du chemin nominal | 1 `fetch`, `Files[0]` : `Field: Piece`, `Name: piece.pdf`, `Encoded` chaîne de données |
| 8 | exception avant l'envoi (le suivi jette) | 0 `fetch`, bouton et champ rendus, `msgError`, 0 rejet du gestionnaire |
| 9 | `sendForm` jette (`$2sxc` absent) | 0 `fetch`, classe `disable` retirée, bouton et champ rendus, `msgError` ; le visiteur corrige, le second envoi part avec la valeur corrigée |
| 10 | rejet réseau | champ désactivé pendant le vol puis rendu, classe `disable` retirée, `msgError` |
| 11 | succès sans corps `json()` | bouton **toujours désactivé**, `msgOk` affiché avant le journal, 0 rejet du gestionnaire |
| 12 | contrat source TS | `enableInputs` : 0 `disabled="false"`, 1 `removeAttribute` ; `onerror`/`onabort` posés avant `readAsDataURL` ; `promiseFileMap` propage le rejet ; `showAlert` gardée ; `catch` externe : bouton puis champs puis alerte ; les 3 sorties en erreur rendent champs et bouton avant `msgError` ; plus de `Promise.reject` interne |
| 13 | contrat bundles | live == staging, `.map` livrés ; 0 `disabled="false"`, `onerror=` ×1, `onabort=` ×1, marqueurs du `catch` et du succès présents, alerte gardée présente |

**Mutants (8)** — sur le texte du bundle livré, une garde ou un branchement retiré à la fois : `alerte-non-gardee` (scénario 1), `catch-externe-sans-rendu-du-bouton` (8), `catch-externe-sans-rendu-des-champs` (9), `enableInputs-pose-disabled-false` (10), `promiseFileMap-sans-rejet` (4), `lecture-sans-onerror` (5), `lecture-sans-onabort` (6), `succes-rend-le-bouton-sur-erreur-dhabillage` (11). Chacun doit faire rougir son scénario ; sinon le banc le nomme `FAIL mutant … : SURVIT au scenario cible`.

**Mesures (21/12, BELOW_NORMAL)** :

- bundle du grain : `BANC: 13/13 verifications OK | mutants tues 8/8`, rc 0 ;
- **témoin** — mêmes scénarios sur l'ancien bundle (blob `e32ecf56…`, copie hors dépôt, `MF5_BUNDLE=<chemin>`) : `BANC: 3/13 verifications OK`, rc 1. Les dix scénarios du nouveau comportement rougissent (1–6, 8–11) ; passent le chemin nominal (7) et les deux contrats, qui lisent l'arbre de travail ;
- banc W2-81 rejoué sur le nouveau bundle : `BANC: 10/10 verifications OK | mutants tues 8/8`, rc 0.

## Ce qui n'est pas fait

- Aucune pose, aucune écriture dans l'arbre servi : le bundle corrigé n'atteint le site qu'après fusion et la pose unique W2-81 + W2-84 sur feu vert nommé.
- Aucune mesure dans un vrai navigateur sur la page servie ; le comportement du `FileReader` réel (trois événements) est SUPPOSÉ.
- Pas de minuteur sur une promesse qui ne se règle jamais sans événement (résidu déclaré).
- Copies EventsAndCourses6 de `lib-2sxc-forms.ts` / `lib-2sxc-alerts.ts` non touchées ; `disableInputs(wrapper, false)` ignore toujours `state` (hors grain W2-81, toujours hors grain).
- Bancs non branchés en CI (jeton de la lane sans portée `workflow`).
- `docs/site/README.md` : rangée ajoutée par l'outil d'insertion par slot (slot `6f`).

## État

PR #2657 ouverte le 21/12 (correctif `b2a6083e`, `Refs #2642`). Fusion : ai-01 / mainteneur ; contre-revue attendue (po-2024).

**22/12** : PR #2657 fusionnée (`281f1941`) ; contre-revue de po-2024 favorable (commentaire du 21/12 16:01Z, un P3 → W2-88 ci-dessous). La pose W2-81 + W2-84 attend son feu vert nommé.

*web2*

---

## Addendum du 22/12 (web2) — W2-88 : le contrat de source fixe aussi l'ordre d'`onerror` et d'`onabort`

Le P3 mesuré par po-2024 sur #2657 (contre-revue du 21/12) : le contrat de source compare seulement `indexOf('reader.onload =')` à `indexOf('reader.readAsDataURL(file)')` ; pour `onerror` et `onabort` il compte les occurrences, sans regarder leur place. Ses deux lignes déplacées **après** la lecture laissaient, d'après son relevé, les deux bancs verts (13/13 et 10/10). Repris par ai-01 comme grain **W2-88** (#458, ordres web2 de la passe du 22/12 17:47Z) : dépôt seul, une PR à part après la fusion de #2657.

**Changement** (`test_2642-w284-formulaire-utilisable-apres-erreur.cjs` seul ; ni les sources TS, ni les bundles) :

- `checkSourceContract` prend le texte de `lib-2sxc-forms.ts` en paramètre (défaut : celui de l'arbre) ; l'ordre de chacun des **trois** gestionnaires est comparé à la lecture, et le nombre d'occurrences de `reader.readAsDataURL(file)` est fixé à 1.
- **Sept mutants de source** ajoutés : `source-<gestionnaire>-apres-la-lecture` ×3, `source-<gestionnaire>-retire` ×3, `source-lecture-double`. La mutation se fait **dans le texte**, aucun fichier n'est écrit ; une ancre absente ou multiple est un défaut du banc (`FAIL`), pas un mutant tué. Le mutant d'`onload` est le témoin du lot : son ordre était déjà comparé, il doit mourir avec ou sans W2-88.

**Mesures (MESURÉ le 22/12, Node v24.19.0, sur des copies minimales de l'app sous `.tmp/` : sources TS, bundles et bancs)** :

| Passage | Résultat |
|---|---|
| Banc W2-88 sur la source de l'arbre | `BANC: 13/13 verifications OK \| mutants tues 15/15`, rc 0 |
| Banc de `master` (`9b94a038`), source de l'arbre | `13/13 \| 8/8`, rc 0 |
| Banc de `master`, source **déplacée** (`onerror` et `onabort` après la lecture) | **`13/13 \| 8/8`, rc 0 — l'angle mort est reproduit** |
| Banc W2-88, source déplacée | **rc 1** : `ROUGE contrat-source-ts: onerror branche avant readAsDataURL (pose apres la lecture)` ; `12/13`, `14/15` |
| Mutant du **banc** : la boucle des deux comparaisons ajoutées retirée, source de l'arbre | `13/13`, **13/15** : survivent exactement `source-onerror-apres-la-lecture` et `source-onabort-apres-la-lecture` (`SURVIT au contrat de source`) |

Dans le passage « W2-88, source déplacée », le mutant `source-onabort-apres-la-lecture` échoue sur `ancre du mutant absente ou multiple : le texte mute est identique a la source` : la source y est déjà mutée de la même façon, et le banc le dit au lieu de compter un mort de plus.

**Non vérifié** : ces bancs Node ne tournent pas en CI (aucun workflow ne cite `2642`, mesuré le 22/12 ; po-2024 a proposé le câblage dans un grain séparé). Aucun navigateur réel : le contrat compare des positions dans le texte de la source, il ne prouve rien sur le `FileReader` d'un navigateur. Le banc W2-81 n'a pas été rejoué sur la source déplacée par cette lane (le 10/10 de po-2024 est son relevé). Le bundle livré n'est pas retouché.

*web2*