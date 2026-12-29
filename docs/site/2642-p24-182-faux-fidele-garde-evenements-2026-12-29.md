# P24-182 (#2642) — Le faux `$2sxc` du banc W2-81 échoue comme une vraie `Response`, et EventsAndCourses6 a sa garde

**Lane** : po-2024 (`myia-po-2024:Argumentum`) · **Date** : 2026-12-29 · **Issue** : #2642 · **Portée** : bancs et garde seulement ; aucune source applicative touchée, aucun bundle reconstruit, aucune pose, aucun envoi vers le formulaire vivant.
**Branche** : `fix/2642-p24-182-faux-fidele-garde-evenements`, partie de `master` `6cbbc57d`, puis `master` `0a24a16b` fusionné dedans (29/12 05:2xZ).
**Instruments** : `DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs`, `…/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs`, `…/EventsAndCourses6/test_2642-p24-182-garde-evenements.cjs` (nouvelle garde). Node v24.6.0, std-lib seule, hors ligne.

Sauf mention contraire, les chiffres sont **mesurés** le 29/12 sur cette branche. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## La demande

Grain P24-182 du pool #458 :

> **P24-182** (#2642) : tes trois remarques sur #2751 : un faux `$2sxc` dont `json()` échoue comme le vrai, et une garde sur l'application Événements. Contre-revue web2.

Les trois remarques sont la contre-revue de po-2024 sur #2751 (commentaire du 26/12, 16:16:16Z), fusionnée le 27/12 à 04:19:52Z sur la tête `0f2156c8` :

- **P3-1** — dans `scenarioSucces`, le faux avait `json() { throw … }` : la lecture levait à l'appel. Une vraie `Response` ne lève pas à l'appel, elle rend une promesse rejetée (mesuré sous Chromium 159 et Node v24.6.0). Dans le banc, la levée arrêtait le `try` au `catch` ; dans un navigateur, `showConfigWarnings`, `disableInputs(…, false)` et `addTrackingEvent` s'exécutent (2 événements `trackMobiusForm`).
- **P3-2** — EventsAndCourses6 n'avait aucune garde : ni sa source ni son bundle n'étaient lus par un test.
- **P3-3** — la rangée d'index `9b` et #2746 : rien à corriger.

## Ce qui change

| Fichier | Ce qui change |
|---|---|
| `MobiusForms5/test_2642-w281-bouton-envoi.cjs` | le faux `$2sxc` construit la réponse (`fakeResponse(spec)`) : `json()` rend une promesse, **rejetée** quand le corps est vide (`body` absent → `SyntaxError('Unexpected end of JSON input')`), résolue sinon ; `sansJson` rend une réponse sans méthode `json()`. Les scénarios ne décrivent plus que la réponse du serveur (`{ ok, status, body }`). Nouvelle vérification `le-faux-repond-comme-le-vrai` (4 contrôles sur la fabrique et sur le faux `$2sxc`). Trois assertions à la fin du chemin de succès. Le bilan ne tolère plus qu'un seul rejet non géré : la lecture du corps vide par l'application elle-même. Deux **mutants du faux** |
| `MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs` | suit le faux : `ok()` rend une spec `{ ok, status, body }` ; le cas « habillage en erreur » sert une réponse sans `json()` (`sansJson`) |
| `EventsAndCourses6/test_2642-p24-182-garde-evenements.cjs` | **nouvelle garde** (Node, std-lib) : la source (`sxc.webApi.fetchRaw(endpoint, formData)` ×1, `sxc.webApi.fetch(` ×0, l'appel dans `sendForm`, aucun autre fichier de `src/ts` n'appelle `webApi.fetch(`) et le bundle (`webApi.fetchRaw(` ×1, `webApi.fetch(` ×0, la forme minifiée `$2sxc(t).webApi.fetchRaw(r,e)`) ; 4 mutants du texte |
| `.github/workflows/python-tools-tests.yml` | job `mobiusforms5-ec6-contracts` (ubuntu-latest, 5 min), **posé par `tools/458-p24-97-insert.py ci-job`** — donc dans la section balisée, devant l'ancre de son seau (slot 58) : une étape qui enchaîne les trois bancs (`&&` propage l'échec), aucune dépendance, aucun réseau |

## Les trois assertions de fin du chemin de succès (P24-182)

Sur la réponse 204 que le serveur envoie pour un envoi accepté, avec le faux fidèle :

- `app.tracking.length === 2` — le second événement `trackMobiusForm` est émis (le clic, puis l'issue) ;
- `app.warning.style.display === 'block'` — `showConfigWarnings` a joué ;
- `app.wrapper.classList.contains('disable') === false` — `disableInputs(…, false)` a joué.

Ces trois appels suivent le journal (`console.log("success", e.json())` dans le bundle) : avec le faux qui lève, ils ne s'exécutent pas et les trois assertions meurent. C'est le tueur du mutant du faux.

## Mesures avant / après (29/12)

Sur `master` `6cbbc57d` :

```
node …/MobiusForms5/test_2642-w281-bouton-envoi.cjs
BANC: 10/10 verifications OK | mutants tues 8/8          (rc 0)

node …/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs
BANC: 13/13 verifications OK | mutants tues 15/15        (rc 0)
```

Sur cette branche :

```
node …/MobiusForms5/test_2642-w281-bouton-envoi.cjs
BANC: 11/11 verifications OK | mutants tues 8/8 | mutants du faux tues 2/2   (rc 0)

node …/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs
BANC: 13/13 verifications OK | mutants tues 15/15        (rc 0)

node …/EventsAndCourses6/test_2642-p24-182-garde-evenements.cjs
GARDE: 2/2 verifications OK | mutants tues 4/4           (rc 0)
```

## Témoins (le contrôle qui rougit sans le correctif)

| Témoin | Résultat |
|---|---|
| Banc W2-81 sur le bundle d'avant W2-105 (`281f1941`, `MF5_BUNDLE=…`) | `BANC: 7/11` rc 1 — 4 rouges (succès, erreur-réponse, reCAPTCHA-jeton, rejet-réseau), les mêmes qu'au 26/12 ; mutants du faux 2/2 |
| Garde EventsAndCourses6 sur les fichiers d'avant W2-105 (`27675a95`) | `GARDE: 0/2 verifications OK | mutants tues 1/4` rc 1 — les deux contrats rouges (`0 !== 1` sur `fetchRaw`) ; **3 des 4 mutants** n'y trouvent pas leur ancre (le texte d'alors ne porte pas `fetchRaw`), le 4e (`source-appel-fetch-en-plus`) s'applique et est tué — mesuré le 29/12, le bilan affiche « mutants tues 1/4 » ; la garde reste rouge 0/2 dans tous les cas |

## Mutants (tous tués)

| Mutant | Tué par |
|---|---|
| `faux-json-que-lve-a-l-appel` (`json()` lève à l'appel) | `fidelite` **et** `fin-du-succes` |
| `faux-json-qui-resout-sur-un-corps-vide` (`json()` résout toujours) | `fidelite` |
| `source-fetchraw-devient-fetch` | `contrat-source-evenements` |
| `source-appel-fetch-en-plus` | `contrat-source-evenements` |
| `bundle-fetchraw-devient-fetch` | `contrat-bundle-evenements` |
| `bundle-fetchraw-en-double` | `contrat-bundle-evenements` |

Les huit mutants du bundle du banc W2-81 restent tués (8/8), les quinze mutants du banc W2-84 aussi (15/15).

## Ce que je n'ai pas corrigé (déclaré)

1. **Le rejet non géré de MobiusForms5** — `src/ts/index.ts` l. 106 : `if(debug) console.log('success', result.json())`. Sur un 204, `result.json()` rend une promesse rejetée que personne ne lit : une ligne `Uncaught (in promise) SyntaxError` dans la console du navigateur après chaque envoi réussi (mesuré le 26/12). Le correctif (`result.status` à la place de `result.json()`) demande un rebuild webpack (pas de `node_modules` ici, hors du grain) : **grain à part**. Le banc ne l'exige pas (il tolère ce seul rejet, filtré sur son type et son message) : quand le correctif passera, le banc restera vert.
2. **La copie EventsAndCourses6 des modules partagés est en retard sur celle de MobiusForms5** — `lib-2sxc-forms.ts` l. 82 : `enableInputs` pose encore `setAttribute('disabled', 'false')` (le bundle EC6 porte `setAttribute("disabled","false")` ×1 et `removeAttribute("disabled")` ×0) ; `lib-2sxc-alerts.ts` l. 13 : `showAlert` n'a pas la garde sur la présence de l'élément ; la lecture de fichier n'a ni `onerror` ni `onabort` (la promesse ne se règle jamais). Ce sont les correctifs W2-84 et W2-88, faits sur MobiusForms5 seulement. La garde livrée ici ne couvre que `fetchRaw` : **grain séparé** pour porter ces correctifs à EC6.

## Non vérifié

- Aucun navigateur réel monté ici : les mesures de la console et des 2 événements `trackMobiusForm` sont celles du 26/12 (Chromium 159), rappelées, pas rejouées.
- Aucun `npm install`, aucun rebuild webpack : les bundles sont ceux de #2751, inchangés.
- Le job CI **a** tourné sur la tête `29871d70` (29/12 02:41Z) : `mobiusforms5-ec6-contracts` **vert en 21 s**. Mais le job `Sorted insertion contract (#458 P24-97)` était **rouge** : le job était écrit à la main, hors de la section balisée — le contrat l'ignore comme un job d'« ancien » (`ci_legacy_problems`) et le nomme. Corrigé le 29/12 : le job est posé par l'outil (`check` : VERT, `Ran 32 tests`, `OK` ; `yaml.safe_load` : 60 jobs). Les trois commandes ont été jouées sur la même machine (Node v24.6.0) ; un banc Node sur `ubuntu-latest` reste non mesuré ici pour ces trois fichiers.
- EventsAndCourses6 n'est pas simulé : la garde lit sa source et son bundle, elle ne l'exécute pas.

## Re-mesurer

```bash
node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs
node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs
node DNNPlatform/Portals/1/2sxc/EventsAndCourses6/test_2642-p24-182-garde-evenements.cjs

# témoin du banc W2-81 : le bundle d'avant W2-105
git show 281f1941:DNNPlatform/Portals/1/2sxc/MobiusForms5/live/dist/scripts.min.js > /tmp/mf5-avant.min.js
MF5_BUNDLE=/tmp/mf5-avant.min.js node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs

# témoin de la garde : copier la garde et les fichiers d'EventsAndCourses6 de 27675a95
# dans un dossier jetable (src/ts/ et live/dist/scripts.min.js), puis jouer la copie.
```

*po-2024*
