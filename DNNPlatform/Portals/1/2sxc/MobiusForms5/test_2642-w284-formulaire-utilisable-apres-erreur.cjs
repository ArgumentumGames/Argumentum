#!/usr/bin/env node
'use strict';

// #2642 (W2-84) — banc hors ligne : le formulaire de contact (MobiusForms5) reste utilisable après toute erreur.
//
// Réutilise le DOM factice et le montage du banc W2-81 (`test_2642-w281-bouton-envoi.cjs`, requis comme
// module) et exécute le bundle réellement livré (`live/dist/scripts.min.js`, comparé à staging). Aucun
// réseau, aucun navigateur, aucun `npm install`, aucun artefact.
//
// P24-182 (#2642) : le faux `$2sxc` du banc W2-81 construit désormais la réponse (une promesse
// rejetée sur un corps vide, `json()` ne lève plus à l'appel) ; ici les réponses du serveur se
// décrivent donc en SPECS `{ ok, status, body }`, et `sansJson` désigne une réponse malformée,
// sans méthode `json()` — l'entrée du chemin d'habillage en erreur.
//
// Comportement éprouvé (chaque cas vient de #2648, c.7891059167 et c.7893524650) :
//   - modèle sans `#msgSending` (cas A) : l'envoi part quand même, l'alerte absente ne lève plus ;
//   - modèle sans `#msgError` (cas B, C) : réponse en erreur ou rejet de la requête → bouton et champs
//     rendus quand même, aucun rejet du gestionnaire ; le visiteur corrige et renvoie, la valeur
//     corrigée part dans le second envoi ;
//   - `getFormValues` qui rejette (cas D : `FileReader` absent, lecture en erreur, lecture annulée) :
//     bouton et champs rendus, `msgError` affichée, aucun envoi ;
//   - une exception avant l'envoi (le suivi, ici) : même sortie ;
//   - `sendForm` qui jette (plus de try/catch interne depuis W2-84) : bouton ET champs rendus —
//     `enableInputs` retirait l'attribut `disabled` à présent (`disabled="false"` laissait le champ
//     désactivé, mesuré dans Chromium le 20/12) ;
//   - après un enregistrement réussi, une erreur d'habillage (corps sans `json()`) ne rend pas le
//     bouton : W2-81 tient, un second clic enregistrerait deux fois.
//   - P24-197 : le chemin de succès ne lit plus le corps de la réponse (une 204 n'en a pas) ; le
//     `catch` de l'habillage n'est donc plus atteint dans le bundle livré. L'invariant « une
//     erreur d'habillage ne rend pas le bouton » est épinglé sur la SOURCE (le `catch` de
//     l'habillage ne rend ni le bouton ni les champs), par un mutant de source.
//
// Chaque scénario est rejoué sur des mutants du texte du bundle (une garde ou un branchement retiré à la
// fois) : le scénario ciblé doit ROUGIR. Un mutant qui SURVIT accuse le banc, pas le bundle.
//
// Témoin (le contrôle qui rougit sans le correctif) : copier l'ancien bundle hors du dépôt et lancer
//   MF5_BUNDLE=<chemin> node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs
// Les scénarios courent alors sur ce bundle ; les mutants ne sont pas joués.
//
//   node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w284-formulaire-utilisable-apres-erreur.cjs
//
// Sortie : 0 = BANC VERT, 1 = ROUGE.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const APP = __dirname;
const harness = require('./test_2642-w281-bouton-envoi.cjs');
const { mountApp, deferred, MESSAGE, ENDPOINT } = harness;

const SOURCE_DIR = path.join(APP, 'src', 'ts');
const readSource = file => fs.readFileSync(path.join(SOURCE_DIR, file), 'utf8');
const sourceIndex = readSource('index.ts');
const sourceForms = readSource('lib-2sxc-forms.ts');
const sourceAlerts = readSource('lib-2sxc-alerts.ts');

// Témoin : MF5_BUNDLE désigne un bundle hors dépôt (l'ancien) ; les scénarios courent dessus.
const TEMOIN = process.env.MF5_BUNDLE || null;
const BUNDLE_LIVE = path.join(APP, 'live', 'dist', 'scripts.min.js');
const BUNDLE_STAGING = path.join(APP, 'staging', 'dist', 'scripts.min.js');
const bundleText = fs.readFileSync(TEMOIN || BUNDLE_LIVE, 'utf8');

const unhandled = [];
process.on('unhandledRejection', reason => { unhandled.push(reason); });

const ok = () => ({ ok: true, status: 200, body: { saved: true } });
const ALL_ALERTS = harness.ALERT_IDS;
const alertsWithout = id => ALL_ALERTS.filter(a => a !== id);

// Bouton ET champ rendus, aucun rejet du gestionnaire.
function rendu(app, moment) {
  assert.equal(app.button.disabled, false, `${moment} : le bouton est rendu`);
  assert.equal(app.input.disabled, false, `${moment} : le champ est rendu (modifiable)`);
  assert.equal(app.button.handlerErrors.length, 0, `${moment} : aucun rejet du gestionnaire`);
}

// ----------------------------------------------------------------------------- scénarios

async function scenarioSansMsgSending(text = bundleText) {
  const app = mountApp(text, { alerts: alertsWithout('msgSending') });
  const flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1, 'sans #msgSending, l envoi part quand meme');
  assert.equal(app.button.disabled, true, 'bouton desactive pendant le vol');
  assert.deepEqual(app.visibleAlerts(), [], 'aucune alerte pendant le vol (le modele n en a pas)');
  flight.resolve(ok());
  await app.settle();
  assert.deepEqual(app.visibleAlerts(), ['msgOk']);
  assert.equal(app.button.disabled, true);
  assert.equal(app.button.handlerErrors.length, 0, 'aucun rejet du gestionnaire');
}

async function scenarioSansMsgErrorReponse(text = bundleText) {
  const app = mountApp(text, { alerts: alertsWithout('msgError') });
  let flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1);
  assert.equal(app.input.disabled, true, 'champ desactive pendant le vol');
  flight.resolve({ ok: false, status: 400 });
  await app.settle();
  rendu(app, 'reponse en erreur sans #msgError');
  assert.deepEqual(app.visibleAlerts(), [], 'aucune alerte : le modele n en a pas, et rien ne leve');
  // le visiteur corrige sa saisie et renvoie
  const corrige = MESSAGE + ' Corrige.';
  app.input.value = corrige;
  flight = deferred();
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 2, 'second envoi possible');
  assert.equal(app.fetchCtl.calls[1].formData.Message, corrige, 'la valeur corrigee part dans le second envoi');
  flight.resolve(ok());
  await app.settle();
  assert.equal(app.button.disabled, true);
  assert.deepEqual(app.visibleAlerts(), ['msgOk']);
}

async function scenarioSansMsgErrorRejet(text = bundleText) {
  const app = mountApp(text, { alerts: alertsWithout('msgError') });
  let flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1);
  flight.reject(new Error('connexion interrompue'));
  await app.settle();
  rendu(app, 'rejet de la requete sans #msgError');
  assert.deepEqual(app.visibleAlerts(), [], 'aucune alerte : le modele n en a pas, et rien ne leve');
  flight = deferred();
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 2, 'le visiteur peut reessayer');
  flight.resolve(ok());
  await app.settle();
  assert.equal(app.button.disabled, true);
}

async function scenarioFichierFileReaderAbsent(text = bundleText) {
  const app = mountApp(text, { file: {}, noFileReader: true });
  app.click();
  await app.settle(8);
  assert.equal(app.fetchCtl.calls.length, 0, 'aucun envoi quand la lecture du fichier est impossible');
  rendu(app, 'FileReader absent');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affichee');
}

async function scenarioFichierLectureErreur(text = bundleText) {
  const app = mountApp(text, { file: {}, fileRead: 'error' });
  app.click();
  await app.settle(8);
  assert.equal(app.fileReaderCtl.calls, 1, 'une lecture tentee');
  assert.equal(app.fetchCtl.calls.length, 0, 'aucun envoi quand la lecture echoue');
  rendu(app, 'lecture du fichier en erreur');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affichee');
}

async function scenarioFichierLectureAnnulee(text = bundleText) {
  const app = mountApp(text, { file: {}, fileRead: 'abort' });
  app.click();
  await app.settle(8);
  assert.equal(app.fileReaderCtl.calls, 1, 'une lecture tentee');
  assert.equal(app.fetchCtl.calls.length, 0, 'aucun envoi quand la lecture est annulee');
  rendu(app, 'lecture du fichier annulee');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affichee');
}

async function scenarioFichierLu(text = bundleText) {
  const app = mountApp(text, { file: { name: 'piece.pdf' } });
  const flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;
  app.click();
  await app.settle(8);
  assert.equal(app.fetchCtl.calls.length, 1, 'le fichier lu, l envoi part');
  const files = app.fetchCtl.calls[0].formData.Files;
  assert.equal(files.length, 1);
  assert.equal(files[0].Field, 'Piece');
  assert.equal(files[0].Name, 'piece.pdf');
  assert.equal(typeof files[0].Encoded, 'string', 'le fichier part encode (donnees), pas comme une promesse');
  assert.equal(app.fetchCtl.calls[0].endpoint, ENDPOINT);
  flight.resolve(ok());
  await app.settle();
  assert.deepEqual(app.visibleAlerts(), ['msgOk']);
}

async function scenarioExceptionAvantEnvoi(text = bundleText) {
  const app = mountApp(text, { trackingThrows: true });
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 0);
  rendu(app, 'exception avant l envoi');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affichee');
}

async function scenarioSendFormJetteRendLesChamps(text = bundleText) {
  const app = mountApp(text);
  app.setSxcThrows(new Error('$2sxc absent'));
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 0);
  assert.equal(app.wrapper.classList.contains('disable'), false, 'la classe disable est retiree');
  rendu(app, 'sendForm qui jette');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affichee');
  // le champ est vraiment modifiable : le visiteur corrige, l envoi suivant part avec la nouvelle valeur
  app.setSxcThrows(null);
  const flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;
  const corrige = MESSAGE + ' Corrige.';
  app.input.value = corrige;
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1, 'second envoi apres l exception');
  assert.equal(app.fetchCtl.calls[0].formData.Message, corrige);
  flight.resolve(ok());
  await app.settle();
  assert.equal(app.button.disabled, true);
}

async function scenarioRejetRendLesChamps(text = bundleText) {
  const app = mountApp(text);
  const flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;
  app.click();
  await app.settle();
  assert.equal(app.input.disabled, true, 'champ desactive pendant l envoi');
  flight.reject(new Error('connexion interrompue'));
  await app.settle();
  assert.equal(app.wrapper.classList.contains('disable'), false, 'la classe disable est retiree');
  rendu(app, 'rejet de la requete');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affichee');
}

async function scenarioSuccesSansCorpsJson(text = bundleText) {
  const app = mountApp(text);
  // P24-182 : reponse malformee, sans methode `json()` — l'habillage (`result.json()` dans le
  // journal) leve, et le try/catch local doit garder le bouton desactive.
  app.fetchCtl.behavior = () => Promise.resolve({ ok: true, status: 200, sansJson: true });
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1);
  assert.equal(app.button.disabled, true, 'apres un enregistrement reussi, une erreur d habillage ne rend pas le bouton');
  assert.deepEqual(app.visibleAlerts(), ['msgOk'], 'la confirmation est affichee avant le journal');
  assert.equal(app.button.handlerErrors.length, 0, 'aucun rejet du gestionnaire');
}

// ------------------------------------------------------------------- contrats de source

function checkSourceContract(formsText = sourceForms, indexText = sourceIndex) {
  // P24-197 (#2642) : le contrat porte aussi sur `index.ts` (le chemin de succes), pour que les
  // mutants de source du chemin de succes aient un contrat qui les voie.
  const sourceIndex = indexText;
  const count = (src, needle) => src.split(needle).length - 1;
  // enableInputs : removeAttribute, jamais disabled="false"
  assert.equal(count(formsText, "elem.setAttribute('disabled', 'false')"), 0, 'enableInputs ne pose plus disabled="false"');
  assert.equal(count(formsText, "elem.removeAttribute('disabled')"), 1, 'enableInputs retire l attribut disabled');
  // lecture de fichier : rejets branches, gestionnaires poses avant readAsDataURL
  assert.equal(count(formsText, 'reader.onerror ='), 1, 'onerror branche');
  assert.equal(count(formsText, 'reader.onabort ='), 1, 'onabort branche');
  assert.ok(formsText.includes("(error) => reject(error)"), 'promiseFileMap propage le rejet');
  assert.equal(count(formsText, 'reader.readAsDataURL(file)'), 1, 'une seule lecture, readAsDataURL(file)');
  const onload = formsText.indexOf('reader.onload =');
  const read = formsText.indexOf('reader.readAsDataURL(file)');
  assert.ok(onload >= 0 && onload < read, 'les gestionnaires sont poses avant readAsDataURL');
  // W2-88 (#2642) : les deux autres gestionnaires aussi — compter leurs occurrences ne voit pas
  // un onerror/onabort deplace apres la lecture (P3 mesure de po-2024 sur #2657 : le banc restait
  // vert). Les trois mutants de source ci-dessous epinglent l'ordre reel.
  for (const handler of ['onerror', 'onabort']) {
    const at = formsText.indexOf(`reader.${handler} =`);
    assert.ok(at >= 0, `${handler} branche avant readAsDataURL (introuvable dans la source)`);
    assert.ok(at < read, `${handler} branche avant readAsDataURL (pose apres la lecture)`);
  }
  // alerte gardee sur la presence de l element
  assert.ok(sourceAlerts.includes('if (message) message.style.display = \'block\';'), 'showAlert est gardee sur la presence de l element');
  // handler : try/catch externe ; rendu du bouton, puis des champs, puis alerte
  const call = sourceIndex.indexOf('await submitMobius5(event, mobiusWrapper, submitButtom)');
  const catchStart = sourceIndex.indexOf('} catch (error) {', call);
  assert.ok(call > 0 && catchStart > call, 'le corps de l envoi est sous le try du gestionnaire');
  const catchBlock = sourceIndex.slice(catchStart, sourceIndex.indexOf('  })', catchStart));
  const button = catchBlock.indexOf("submitButtom.removeAttribute('disabled')");
  const fields = catchBlock.indexOf('enableInputs(mobiusWrapper)');
  const alert = catchBlock.indexOf("showAlert(mobiusWrapper, 'msgError')");
  assert.ok(button >= 0 && fields > button && alert > fields, 'catch externe : bouton rendu d abord, puis les champs, puis l alerte');
  // les trois sorties en erreur (reponse en erreur, rejet, catch externe) : champs et bouton avant l alerte
  let exits = 0;
  let from = 0;
  for (;;) {
    const msg = sourceIndex.indexOf("showAlert(mobiusWrapper, 'msgError')", from);
    if (msg < 0) break;
    const before = sourceIndex.slice(Math.max(0, msg - 200), msg);
    assert.ok(before.includes('enableInputs(mobiusWrapper)'), 'les champs sont rendus avant msgError');
    assert.ok(before.includes("submitButtom.removeAttribute('disabled')"), 'le bouton est rendu avant msgError');
    exits += 1;
    from = msg + 1;
  }
  assert.equal(exits, 3, 'trois sorties en erreur : reponse en erreur, rejet, catch externe');
  // plus de try/catch interne autour de sendForm : le catch externe couvre l exception synchrone
  assert.equal(sourceIndex.includes('sending = Promise.reject(error)'), false, 'plus de try/catch interne autour de sendForm');
  assert.ok(sourceIndex.includes('return sendForm(formValues, submitButtom, endpoint).then('), 'sendForm rend la promesse enchaine');
  // succes : le bouton reste desactive, l habillage est sous try/catch local
  const successDisabled = sourceIndex.indexOf('submitButtom.setAttribute("disabled", "")');
  const successTry = sourceIndex.indexOf('try {', successDisabled);
  assert.ok(successDisabled > 0 && successTry > successDisabled && successTry - successDisabled < 300, 'succes : bouton desactive puis try/catch local');
  // P24-197 (#2642) : le chemin de succes ne lit plus le corps de la reponse — l'unique source
  // d'exception de l habillage a disparu avec lui. L invariant « une erreur d habillage ne rend
  // pas le bouton » est donc epingle ICI, sur la source : le catch de l habillage ne rend NI le
  // bouton NI les champs (un second clic enregistrerait deux fois).
  const successCatch = sourceIndex.indexOf('} catch (error) {', successTry);
  assert.ok(successCatch > successTry, 'succes : le try de l habillage a son catch');
  const successCatchBlock = sourceIndex.slice(successCatch, sourceIndex.indexOf('}', successCatch + 18) + 1);
  assert.ok(!successCatchBlock.includes("removeAttribute('disabled')"), 'habillage : le catch ne rend pas le bouton');
  assert.ok(!successCatchBlock.includes('enableInputs('), 'habillage : le catch ne rend pas les champs');
}

function checkBundleContract() {
  const live = fs.readFileSync(BUNDLE_LIVE);
  const staging = fs.readFileSync(BUNDLE_STAGING);
  assert.ok(live.equals(staging), 'live/dist et staging/dist portent le meme scripts.min.js');
  assert.ok(fs.existsSync(BUNDLE_LIVE + '.map'), 'scripts.min.js.map livre a cote du bundle');
  assert.ok(fs.existsSync(BUNDLE_STAGING + '.map'), 'scripts.min.js.map livre cote staging');
  const text = live.toString('utf8');
  const count = needle => text.split(needle).length - 1;
  assert.equal(count('setAttribute("disabled","false")'), 0, 'plus jamais disabled="false" dans le bundle');
  assert.equal(count('onerror='), 1, 'onerror branche dans le bundle');
  assert.equal(count('onabort='), 1, 'onabort branche dans le bundle');
  assert.equal(count('"submit failed"'), 1, 'catch externe present dans le bundle');
  assert.equal(count('"success handler failed"'), 1, 'try/catch local du succes present dans le bundle');
  assert.equal(count('r&&(r.style.display="block")'), 1, 'alerte gardee dans le bundle');
  assert.equal(count('removeAttribute("disabled")'), 6, 'six retraits dans le bundle (5 bouton + 1 champs)');
  assert.equal(count('setAttribute("disabled","")'), 2, 'deux poses : entree et succes');
}

// ------------------------------------------------------------------------------- mutants

const MUTANTS = [
  {
    name: 'alerte-non-gardee',
    from: 'r&&(r.style.display="block")',
    to: 'r.style.display="block"',
    scenario: scenarioSansMsgSending,
  },
  {
    name: 'catch-externe-sans-rendu-du-bouton',
    from: 'console.log("submit failed",t),i.removeAttribute("disabled"),(0,l.enableInputs)(n),(0,u.showAlert)(n,"msgError")',
    to: 'console.log("submit failed",t),(0,l.enableInputs)(n),(0,u.showAlert)(n,"msgError")',
    scenario: scenarioExceptionAvantEnvoi,
  },
  {
    name: 'catch-externe-sans-rendu-des-champs',
    from: 'i.removeAttribute("disabled"),(0,l.enableInputs)(n),(0,u.showAlert)(n,"msgError")',
    to: 'i.removeAttribute("disabled"),(0,u.showAlert)(n,"msgError")',
    scenario: scenarioSendFormJetteRendLesChamps,
  },
  {
    name: 'enableInputs-pose-disabled-false',
    from: 'forEach((function(e){return e.removeAttribute("disabled")}))}',
    to: 'forEach((function(e){return e.setAttribute("disabled","false")}))}',
    scenario: scenarioRejetRendLesChamps,
  },
  {
    name: 'promiseFileMap-sans-rejet',
    from: 'e.Encoded.then((function(r){return t(n(n({},e),{Encoded:r}))}),(function(e){return r(e)}))',
    to: 'e.Encoded.then((function(r){return t(n(n({},e),{Encoded:r}))}))',
    scenario: scenarioFichierFileReaderAbsent,
  },
  {
    name: 'lecture-sans-onerror',
    from: ',n.onerror=function(){r(n.error||new Error("file read failed"))}',
    to: '',
    scenario: scenarioFichierLectureErreur,
  },
  {
    name: 'lecture-sans-onabort',
    from: ',n.onabort=function(){r(n.error||new Error("file read aborted"))}',
    to: '',
    scenario: scenarioFichierLectureAnnulee,
  },
  // P24-197 (#2642) : le mutant « le catch de l habillage rend le bouton » est RETIRE de ce lot
  // de mutants de bundle. Apres le correctif, le chemin de succes ne lit plus le corps de la
  // reponse : le `catch` n est plus atteint dans le bundle livre, et le mutant ne peut plus etre
  // tue (il SURVIVAIT — un banc qui accuse un mutant devenu intunable). L invariant est repris
  // tel quel, sur la SOURCE : voir `SOURCE_MUTANTS_INDEX` plus bas.
];

async function runMutant(mutant) {
  const hits = bundleText.split(mutant.from).length - 1;
  if (hits !== 1) throw new Error(`ancre du mutant absente ou multiple (${hits} fois) : le banc ne voit plus ce qu il croit`);
  const mutated = bundleText.replace(mutant.from, mutant.to);
  try {
    await mutant.scenario(mutated);
  } catch (error) {
    return; // le scenario cible rougit : mutant tue
  }
  throw new Error('SURVIT au scenario cible (le mutant reste vert)');
}

// W2-88 (#2642) : mutants de SOURCE. Les mutants ci-dessus portent sur le texte du bundle, et le
// FileReader factice delivre son evenement en differe : aucun scenario ne voit l ORDRE des
// branchements dans la source. Ici le texte de lib-2sxc-forms.ts est mute DANS LE TEXTE seulement
// (aucun fichier n est ecrit) et passe au contrat de source, qui doit rougir :
//   - apres-la-lecture : la ligne `reader.<gestionnaire> = …` est retiree de sa place et replacee
//     juste apres readAsDataURL(file) ;
//   - retire : la ligne du gestionnaire est retiree (le compte des occurrences doit rougir) ;
//   - lecture-double : la lecture apparait deux fois (le compte des lectures doit rougir).
// `onload` est le temoin du lot pour l ordre : sa place etait deja comparee, son mutant doit
// mourir avec ou sans W2-88 ; `onerror` et `onabort` sont les deux que la comparaison d avant
// laissait passer (controle de po-2024 du 21/12 : 13/13 sur une copie deplacee). En TEMOIN, comme
// les autres, ils ne sont pas joues.
const SOURCE_MUTANTS = [];
for (const handler of ['onload', 'onerror', 'onabort']) {
  SOURCE_MUTANTS.push(
    { name: `source-${handler}-apres-la-lecture`, action: 'deplace', handler },
    { name: `source-${handler}-retire`, action: 'retire', handler },
  );
}
SOURCE_MUTANTS.push({ name: 'source-lecture-double', action: 'double', handler: null });

// La ligne du gestionnaire, et la ligne de lecture. Ancres multiples ou absentes => le banc est
// accuse, pas le mutant (la mutation doit etre reelle pour que « SURVIT » signifie quelque chose).
function mutateSource(formsText, mutant) {
  const ligne = h => new RegExp(`^[ \\t]*reader\\.${h} = [^\\r\\n]*\\r?\\n`, 'mg');
  const lecture = /^[ \t]*reader\.readAsDataURL\(file\);\r?\n/mg;
  if (mutant.action === 'double') {
    const m = formsText.match(lecture);
    if (!m || m.length !== 1) throw new Error('readAsDataURL(file) : ancre absente ou multiple');
    return formsText.replace(lecture, m[0] + m[0]);
  }
  const trouve = formsText.match(ligne(mutant.handler));
  if (!trouve || trouve.length !== 1) throw new Error(`reader.${mutant.handler} = : ancre absente ou multiple`);
  const texte = formsText.replace(ligne(mutant.handler), '');
  if (mutant.action === 'retire') return texte;
  const lu = texte.match(lecture);
  if (!lu || lu.length !== 1) throw new Error('readAsDataURL(file) : ancre absente ou multiple');
  return texte.replace(lecture, `${lu[0]}${trouve[0]}`);
}

function runSourceMutant(mutant) {
  let mutated;
  try {
    mutated = mutateSource(sourceForms, mutant);
  } catch (error) {
    throw new Error(`ancre du mutant absente ou multiple : ${error.message}`);
  }
  if (mutated === sourceForms) throw new Error('ancre du mutant absente ou multiple : le texte mute est identique a la source');
  try {
    checkSourceContract(mutated);
  } catch (error) {
    if (error instanceof assert.AssertionError) return; // le contrat de source rougit : mutant tue
    throw error;
  }
  throw new Error('SURVIT au contrat de source (le contrat ne voit pas l ordre)');
}

// P24-197 (#2642) — mutants de SOURCE du chemin de succes (`index.ts`).
//
// Le lot de mutants de bundle ne peut plus porter l invariant « une erreur d habillage ne rend
// pas le bouton » : apres le correctif, le chemin de succes ne lit plus le corps de la reponse,
// et le `catch` de l habillage n est plus atteint dans le bundle livre. L invariant est donc
// mutants sur la SOURCE, ou le contrat de source le voit (le catch de l habillage ne rend ni le
// bouton ni les champs).
const SOURCE_MUTANTS_INDEX = [
  {
    name: 'source-catch-habillage-rend-le-bouton',
    pattern: "\\} catch \\(error\\) \\{\\r?\\n([ \\t]*)if \\(debug\\) console\\.log\\('success handler failed', error\\);",
    replacement: "} catch (error) {\n$1submitButtom.removeAttribute('disabled')\n$1if (debug) console.log('success handler failed', error);",
  },
];

function runIndexMutant(mutant) {
  const trouve = sourceIndex.match(new RegExp(mutant.pattern, 'g')) || [];
  if (trouve.length !== 1) {
    throw new Error(`ancre du mutant absente ou multiple (${trouve.length} fois) : le banc ne voit plus ce qu'il croit`);
  }
  const mutated = sourceIndex.replace(new RegExp(mutant.pattern), mutant.replacement);
  if (mutated === sourceIndex) throw new Error('ancre du mutant absente ou multiple : le texte mute est identique a la source');
  try {
    checkSourceContract(sourceForms, mutated);
  } catch (error) {
    if (error instanceof assert.AssertionError) return; // le contrat de source rougit : mutant tue
    throw error;
  }
  throw new Error('SURVIT au contrat de source (le contrat ne voit pas le catch de l habillage)');
}

// ------------------------------------------------------------------------------- execution

async function main() {
  const verifications = [
    ['modele-sans-msgSending-l-envoi-part-quand-meme', scenarioSansMsgSending],
    ['modele-sans-msgError-reponse-en-erreur-rend-bouton-et-champs', scenarioSansMsgErrorReponse],
    ['modele-sans-msgError-rejet-rend-bouton-et-champs', scenarioSansMsgErrorRejet],
    ['file-reader-absent-rend-bouton-et-champs', scenarioFichierFileReaderAbsent],
    ['lecture-fichier-en-erreur-rend-bouton-et-champs', scenarioFichierLectureErreur],
    ['lecture-fichier-annulee-rend-bouton-et-champs', scenarioFichierLectureAnnulee],
    ['fichier-lu-part-encode-dans-la-demande', scenarioFichierLu],
    ['exception-avant-l-envoi-rend-bouton-et-champs', scenarioExceptionAvantEnvoi],
    ['sendForm-qui-jette-rend-bouton-et-champs', scenarioSendFormJetteRendLesChamps],
    ['rejet-reseau-rend-aussi-les-champs', scenarioRejetRendLesChamps],
    ['succes-sans-corps-json-ne-rend-pas-le-bouton', scenarioSuccesSansCorpsJson],
    ['contrat-source-ts', async () => checkSourceContract()],
    ['contrat-bundles-live-staging', async () => checkBundleContract()],
  ];

  if (TEMOIN) console.log(`TEMOIN : scenarios joues sur ${TEMOIN} ; mutants non joues`);

  let okCount = 0;
  const failures = [];
  for (const [name, fn] of verifications) {
    unhandled.length = 0;
    try {
      await fn();
      if (unhandled.length) throw new Error(`rejet non gere pendant le scenario (${unhandled.length})`);
      okCount += 1;
      console.log(`OK ${name}`);
    } catch (error) {
      failures.push(name);
      console.log(`ROUGE ${name}: ${error.message}`);
    }
  }

  let killed = 0;
  const mutantsTotal = MUTANTS.length + SOURCE_MUTANTS.length + SOURCE_MUTANTS_INDEX.length;
  if (!TEMOIN) {
    for (const [mutants, run] of [
      [MUTANTS, runMutant],
      [SOURCE_MUTANTS, m => { runSourceMutant(m); }],
      [SOURCE_MUTANTS_INDEX, m => { runIndexMutant(m); }],
    ]) {
      for (const mutant of mutants) {
        try {
          await run(mutant);
          console.log(`OK mutant ${mutant.name} tue`);
          killed += 1;
        } catch (error) {
          failures.push(`mutant:${mutant.name}`);
          console.log(`FAIL mutant ${mutant.name} : ${error.message}`);
        }
      }
    }
  }

  const total = verifications.length;
  console.log(`BANC: ${okCount}/${total} verifications OK | mutants tues ${killed}/${TEMOIN ? 0 : mutantsTotal}`);
  process.exit(failures.length ? 1 : 0);
}

main().catch(error => {
  console.log(`ROUGE banc: ${error && error.stack ? error.stack : error}`);
  process.exit(1);
});