#!/usr/bin/env node
'use strict';

// #2642 (W2-81) — banc hors ligne du bouton d'envoi du formulaire de contact (MobiusForms5).
//
// Le banc exécute le bundle réellement livré (`live/dist/scripts.min.js` ; et vérifie que
// `staging/dist/scripts.min.js` est le même octet pour octet) dans un bac à sable `node:vm`,
// avec un DOM factice minimal : aucun réseau, aucun navigateur, aucun `npm install`, aucun
// artefact. Il lit aussi `src/ts/index.ts` (gardes et rendus du bouton) et `src/ts/lib-2sxc-forms.ts`
// (`sendForm`).
//
// Le faux `$2sxc` suit la bibliothèque servie (2sxc 22.01, `webApi` de `2sxc.api.min.js`) :
// `webApi.fetch` lit le corps en JSON (`fetchJson`) et rejette sur un corps vide, `webApi.fetchRaw`
// rend la réponse brute dont l'appelant lit `.ok` (W2-105, #2642). Pour rejouer le bundle d'une
// autre révision (témoin), `MF5_BUNDLE` désigne un `scripts.min.js` hors dépôt.
//
// P24-182 (#2642) : le faux est désormais FIDÈLE. Une vraie `Response` ne lève pas à l'appel de
// `json()` : elle rend une promesse, rejetée quand le corps est vide (le 204 du formulaire de
// contact). Le faux d'avant levait à l'appel ; l'habillage du succès s'arrêtait donc au milieu
// dans le banc, alors qu'il va jusqu'au bout dans le navigateur. Le banc se surveille
// lui-même : la vérification « le faux répond comme le vrai » et le lot de mutants du faux
// (`json()` qui lève, `json()` qui résout toujours) doivent rougir si le faux redevient menteur.
//
// Comportement éprouvé :
//   - dès le clic, le bouton d'envoi est désactivé ; un second envoi pendant le vol est ignoré
//     (un seul appel à `webApi.fetchRaw`) ;
//   - après un enregistrement réussi, le bouton RESTE désactivé ;
//   - après une issue non enregistrée (validation, reCAPTCHA sans jeton ou en exception,
//     réponse en erreur, rejet de la requête, exception de `sendForm`), le bouton est RENDU
//     et l'alerte attendue est affichée : le visiteur peut réessayer.
//
// Chaque scénario est joué sur le bundle sain (VERT attendu), puis sur des mutants du texte
// du bundle (une seule garde ou un seul rendu retiré à la fois) : le scénario ciblé doit
// ROUGIR. Un mutant qui SURVIT accuse le banc, pas le bundle.
//
// Mesure de référence, Chromium (Playwright) le 20/12/2026 : `setAttribute('disabled','false')`
// laisse `disabled === true` (attribut booléen) ; `button.click()` sur un bouton désactivé ne
// déclenche aucun événement `click`. Le DOM factice suit ces deux règles, et le second clic
// du scénario 1 est délivré par `dispatchEvent` (comme un clic programmé) : c'est bien la
// garde JavaScript du gestionnaire qui est éprouvée.
//
//   node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-w281-bouton-envoi.cjs
//
// Sortie : 0 = BANC VERT, 1 = ROUGE.
//
// Le DOM factice et le montage (`mountApp`) sont aussi requis par le banc W2-84
// (`test_2642-w284-formulaire-utilisable-apres-erreur.cjs`) : ce fichier ne lance son bilan
// que lorsqu'il est le programme principal.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const APP = __dirname;
const BUNDLE_LIVE = path.join(APP, 'live', 'dist', 'scripts.min.js');
const BUNDLE_STAGING = path.join(APP, 'staging', 'dist', 'scripts.min.js');
const SOURCE_TS = path.join(APP, 'src', 'ts', 'index.ts');
const SOURCE_FORMS = path.join(APP, 'src', 'ts', 'lib-2sxc-forms.ts');
const DOM_ATTRIBUTE = 'mobius-600';
const ENDPOINT = 'app/auto/Edition/api/Form/ProcessForm?workflowId=ContactDefault';
const MESSAGE = 'Bonjour, je souhaite commander deux jeux.';
const ALERT_IDS = ['msgIncomplete', 'msgRecap', 'msgError', 'msgSending', 'msgOk'];

// Témoin (W2-105) : MF5_BUNDLE désigne un bundle hors dépôt (l'ancien) ; les scénarios courent dessus.
const bundleText = fs.readFileSync(process.env.MF5_BUNDLE || BUNDLE_LIVE, 'utf8');

// Un rejet non gere (bundle d'avant, mutant sans gestion du rejet) ne doit pas tuer le
// processus : il est consigne, et le bilan du scenario exige qu'il n'y en ait aucun.
const unhandled = [];
process.on('unhandledRejection', reason => { unhandled.push(reason); });

// --------------------------------------------------------------------------- la Reponse factice
//
// P24-182 (#2642). Une vraie `Response` ne leve pas a l'appel de `json()` : elle rend une
// promesse, REJETEE quand le corps est vide (le 204 du formulaire de contact). Le faux d'avant
// levait a l'appel : l'habillage du succes s'arretait au milieu dans le banc, alors qu'il va
// jusqu'au bout dans le navigateur (mesure M5 du 26/12 : 2 evenements `trackMobiusForm`).
//
// `spec` : { ok, status, body } — `body` absent = corps vide ; `sansJson` = reponse sans la
// methode `json()` (reponse malformee : l'habillage leve, le bouton ne revient pas).
function fakeResponse(spec = {}) {
  const { ok = true, status = 200, body, sansJson = false } = spec;
  if (sansJson) return { ok, status };
  return {
    ok,
    status,
    json() {
      if (body === undefined) return Promise.reject(new SyntaxError('Unexpected end of JSON input'));
      return Promise.resolve(body);
    },
  };
}

// Le banc se surveille lui-meme : le lot de mutants du faux remplace cette fabrique.
let construireReponse = fakeResponse;

// Le SEUL rejet tolere par le bilan : celui que l'application produit elle-meme en lisant le
// corps vide d'une reponse 204 (`console.log("success", result.json())` dans `index.ts`, debug
// actif). Mesure : une ligne `Uncaught (in promise) SyntaxError` dans la console du navigateur
// apres chaque envoi reussi (P3-1 de po-2024 sur #2751, 26/12/2026). Le correctif
// (`result.status` a la place de `result.json()`) demande un rebuild webpack : grain a part,
// hors de ce banc.
function estRejetDeLectureDuCorpsVide(reason) {
  return reason instanceof SyntaxError
    && /Unexpected end of JSON input/.test(String(reason && reason.message));
}

// --------------------------------------------------------------------------- DOM factice

class ClassList {
  constructor(owner) { this.owner = owner; }
  names() { return (this.owner.getAttribute('class') || '').split(/\s+/).filter(Boolean); }
  contains(name) { return this.names().includes(name); }
  add(name) { if (!this.contains(name)) this.owner.setAttribute('class', this.names().concat(name).join(' ')); }
  remove(name) { this.owner.setAttribute('class', this.names().filter(n => n !== name).join(' ')); }
  toggle(name, force) {
    const want = force === undefined ? !this.contains(name) : !!force;
    if (want) this.add(name); else this.remove(name);
    return want;
  }
}

class Element {
  constructor(tagName, attributes = {}) {
    this.tagName = String(tagName).toUpperCase();
    this._attrs = {};
    for (const [name, value] of Object.entries(attributes)) this._attrs[name] = String(value);
    this.children = [];
    this.parentElement = null;
    this.style = {};
    this.listeners = new Map();
    this.innerText = '';
    this.checked = false;
    this.classList = new ClassList(this);
    this.handlerErrors = [];
    this._value = this._attrs.value !== undefined ? this._attrs.value : '';
  }
  get attributes() { return Object.entries(this._attrs).map(([name, value]) => ({ name, value })); }
  setAttribute(name, value) { this._attrs[name] = String(value); }
  getAttribute(name) { return Object.prototype.hasOwnProperty.call(this._attrs, name) ? this._attrs[name] : null; }
  hasAttribute(name) { return Object.prototype.hasOwnProperty.call(this._attrs, name); }
  removeAttribute(name) { delete this._attrs[name]; }
  get id() { return this._attrs.id || ''; }
  get type() { return this._attrs.type !== undefined ? this._attrs.type : (this.tagName === 'INPUT' ? 'text' : ''); }
  get disabled() { return this.hasAttribute('disabled'); }
  set disabled(flag) { if (flag) this.setAttribute('disabled', ''); else this.removeAttribute('disabled'); }
  get value() { return this._value; }
  set value(v) { this._value = String(v); }
  get dataset() {
    const out = {};
    for (const [name, value] of Object.entries(this._attrs)) {
      if (!name.startsWith('data-')) continue;
      out[name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase())] = value;
    }
    return out;
  }
  appendChild(child) { child.parentElement = this; this.children.push(child); return child; }
  descendants() {
    const out = [];
    for (const child of this.children) { out.push(child); out.push(...child.descendants()); }
    return out;
  }
  querySelectorAll(selector) {
    const parts = selector.split(',').map(parseSelector);
    return this.descendants().filter(el => parts.some(part => matchesSelector(el, part)));
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  getElementsByClassName(name) { return this.descendants().filter(el => el.classList.contains(name)); }
  addEventListener(name, callback) {
    if (!this.listeners.has(name)) this.listeners.set(name, []);
    this.listeners.get(name).push(callback);
  }
  dispatch(name) {
    const event = { type: name, preventDefault() {}, currentTarget: this };
    for (const callback of [...(this.listeners.get(name) || [])]) {
      const result = callback(event);
      if (result && typeof result.then === 'function') result.catch(error => this.handlerErrors.push(error));
    }
  }
}

function parseSelector(raw) {
  let rest = raw.trim();
  const constraints = [];
  rest = rest.replace(/:not\(\[([a-zA-Z0-9_-]+)\^=([^\]]+)\]\)/g, (_, name, value) => {
    constraints.push({ name, value });
    return '';
  });
  let checked = false;
  if (rest.includes(':checked')) { checked = true; rest = rest.replace(':checked', ''); }
  let tag = null;
  const tagMatch = rest.match(/^[a-zA-Z][a-zA-Z0-9-]*/);
  if (tagMatch) { tag = tagMatch[0].toLowerCase(); rest = rest.slice(tagMatch[0].length); }
  const ids = [];
  rest = rest.replace(/#([a-zA-Z0-9_-]+)/g, (_, id) => { ids.push(id); return ''; });
  const classes = [];
  rest = rest.replace(/\.([a-zA-Z0-9_-]+)/g, (_, name) => { classes.push(name); return ''; });
  const attrs = [];
  rest = rest.replace(/\[([a-zA-Z0-9_:-]+)(?:([~^$*|]?=)("([^"]*)"|'([^']*)'|([^\]]+)))?\]/g,
    (_, name, op, _quoted, dq, sq, bare) => {
      attrs.push({ name, op: op || null, value: dq !== undefined ? dq : sq !== undefined ? sq : bare });
      return '';
    });
  if (rest.trim() !== '') throw new Error(`selecteur non supporte par le DOM factice : ${raw}`);
  return { tag, ids, classes, attrs, constraints, checked };
}

function matchesSelector(el, sel) {
  if (sel.tag && el.tagName.toLowerCase() !== sel.tag) return false;
  for (const id of sel.ids) if (el.id !== id) return false;
  for (const name of sel.classes) if (!el.classList.contains(name)) return false;
  for (const a of sel.attrs) {
    const value = el.getAttribute(a.name);
    if (a.op === null) { if (value === null) return false; }
    else if (a.op === '=') { if (value !== a.value) return false; }
    else if (a.op === '^=') { if (value === null || !value.startsWith(a.value)) return false; }
    else throw new Error(`operateur non supporte : ${a.op}`);
  }
  for (const c of sel.constraints) {
    const value = el.getAttribute(c.name);
    if (value !== null && value.startsWith(c.value)) return false;
  }
  if (sel.checked && !el.checked) return false;
  return true;
}

// ------------------------------------------------------------------------ montage du bac

function deferred() {
  let resolve; let reject;
  const promise = new Promise((res, rej) => { resolve = res; reject = rej; });
  return { promise, resolve, reject };
}

function mountApp(text, options = {}) {
  const form = new Element('form');
  const wrapper = new Element('div', { class: DOM_ATTRIBUTE, 'data-webservice': ENDPOINT });

  // options.alerts : the alert ids the template carries (default: all five) — the W2-84 bench
  // mounts templates that lack one of them.
  const alerts = {};
  for (const id of (options.alerts || ALERT_IDS)) {
    const alert = wrapper.appendChild(new Element('div', { id, class: 'alert app-mobius5-message' }));
    alert.style.display = 'none';
    alerts[id] = alert;
  }
  const input = wrapper.appendChild(new Element('input', { name: 'Message', id: 'Message', type: 'text' }));
  input.value = options.requiredEmpty ? '' : MESSAGE;
  if (options.requiredEmpty) input.setAttribute('data-pristine-required', '');
  // options.file : a file field carrying one file (W2-84)
  let fileInput = null;
  if (options.file) {
    const name = options.file.name || 'piece.pdf';
    fileInput = wrapper.appendChild(new Element('input', { name: 'Piece', id: 'Piece', type: 'file' }));
    fileInput.value = `C:\\fakepath\\${name}`;
    fileInput.files = [{ name }];
  }
  if (options.recaptcha) wrapper.appendChild(new Element('div', { class: 'recaptcha', 'data-sitekey': 'cle-de-site-factice' }));
  const warning = wrapper.appendChild(new Element('div', { 'app-mobius5-config-warning': '' }));
  warning.style.display = 'none';
  const button = wrapper.appendChild(new Element('button', { 'app-mobius5-send': '', type: 'button', class: 'btn btn-primary' }));
  button.innerText = 'Envoyer';

  const tracking = [];
  const document = {
    getElementsByTagName: tag => (String(tag).toLowerCase() === 'form' ? [form] : []),
    querySelectorAll: selector => (selector === `[${DOM_ATTRIBUTE}]` ? [wrapper] : []),
    createElement: tag => new Element(tag),
    dispatchEvent: event => {
      if (options.trackingThrows) throw new Error('suivi indisponible');
      tracking.push(event);
      return true;
    },
  };
  const window = {};
  const fetchCtl = { calls: [], behavior: null };
  const recaptcha = { calls: [], behavior: () => Promise.resolve(null) };
  let sxcThrows = null;

  // The fake follows the served 2sxc 22.01 library (DNNPlatform/DesktopModules/ToSic.Sxc/js/2sxc.api.min.js):
  // `webApi.fetch` → `fetchJson` → `fetchRaw(...).then(r => r.json())` (a 204 has no body: the read rejects)
  // and `webApi.fetchRaw` → the raw Response, whose `.ok` the caller reads (W2-105, #2642).
  // P24-182 : le faux CONSTRUIT la reponse (une promesse rejetee sur un corps vide), au lieu de
  // servir un objet fige ; les scenarios ne decrivent plus que la reponse du serveur.
  const $2sxc = () => {
    if (sxcThrows) throw sxcThrows;
    const webApi = {
      fetch(endpoint, formData) {
        return webApi.fetchRaw(endpoint, formData).then(response => response.json());
      },
      fetchRaw(endpoint, formData) {
        const call = { endpoint, formData };
        fetchCtl.calls.push(call);
        const spec = fetchCtl.behavior
          ? fetchCtl.behavior(call)
          : { ok: true, status: 200, body: { saved: true } };
        return Promise.resolve(spec).then(construireReponse);
      },
    };
    return { webApi };
  };
  const grecaptcha = {
    execute: (sitekey, opts) => { recaptcha.calls.push({ sitekey, opts }); return recaptcha.behavior(); },
  };

  // File reading stub (W2-84): the event a real FileReader fires is chosen by fileReaderCtl.behavior —
  // 'load' (default), 'error' or 'abort'. options.noFileReader leaves the global out of the context.
  const fileReaderCtl = { calls: 0, behavior: options.fileRead || 'load' };
  class FileReaderStub {
    constructor() { this.result = null; this.error = null; this.onload = null; this.onerror = null; this.onabort = null; }
    readAsDataURL(file) {
      fileReaderCtl.calls += 1;
      const behavior = fileReaderCtl.behavior;
      setImmediate(() => {
        if (behavior === 'error') { this.error = new Error('lecture refusee'); if (this.onerror) this.onerror({ target: this }); }
        else if (behavior === 'abort') { if (this.onabort) this.onabort({ target: this }); }
        else { this.result = 'data:application/pdf;base64,UElFQ0U='; if (this.onload) this.onload({ target: this }); }
      });
    }
  }
  const context = vm.createContext({
    window, document, console: { log: () => {} },
    HTMLElement: Element,
    NodeList: class NodeList {},
    CustomEvent: class CustomEvent { constructor(type, opts) { this.type = type; this.detail = opts && opts.detail; } },
    $2sxc, grecaptcha,
  });
  if (!options.noFileReader) context.FileReader = FileReaderStub;
  vm.runInContext(text, context, { filename: 'scripts.min.js' });
  window.appMobius5.init({ domAttribute: DOM_ATTRIBUTE });

  return {
    wrapper, button, alerts, input, fileInput, fileReaderCtl, warning, tracking, fetchCtl, recaptcha, context,
    setSxcThrows(error) { sxcThrows = error; },
    click() { button.dispatch('click'); },
    async settle(rounds = 4) { for (let i = 0; i < rounds; i++) await new Promise(resolve => setImmediate(resolve)); },
    visibleAlerts() { return Object.keys(alerts).filter(id => alerts[id].style.display === 'block'); },
  };
}

// ----------------------------------------------------------------------------- scénarios

async function scenarioSucces(text = bundleText) {
  const app = mountApp(text);
  const flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;

  app.click();
  assert.equal(app.button.disabled, true, 'le bouton est desactive des le clic, avant tout await');
  assert.equal(app.fetchCtl.calls.length, 0, 'aucun fetch avant getFormValues');

  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1, 'un seul fetch apres le clic');
  assert.equal(app.fetchCtl.calls[0].endpoint, ENDPOINT, 'l endpoint vient de data-webservice');
  assert.equal(app.fetchCtl.calls[0].formData.Message, MESSAGE, 'la valeur du champ part dans la demande');
  assert.equal(app.button.disabled, true, 'bouton desactive pendant le vol');
  assert.deepEqual(app.visibleAlerts(), ['msgSending'], 'msgSending affiche pendant le vol');

  app.click(); // second clic pendant le vol, delivre par dispatchEvent
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1, 'le second clic pendant le vol est ignore (1 seul fetch)');

  // the accepted response as the server sends it: 204, empty body — the fake builds a Response
  // whose json() returns a rejected promise (P24-182 : it does not throw at the call)
  flight.resolve({ ok: true, status: 204 });
  await app.settle();
  assert.equal(app.button.disabled, true, 'apres un enregistrement reussi, le bouton RESTE desactive');
  assert.deepEqual(app.visibleAlerts(), ['msgOk'], 'msgOk affiche apres succes');
  assert.equal(app.fetchCtl.calls.length, 1);
  // Fin du chemin de succes (P24-182) : la lecture du corps vide ne LEVE pas, l'habillage va
  // donc jusqu'au bout — ces trois assertions meurent si le faux redevient menteur (json() qui
  // leve a l'appel) ou si un retour en arriere arrete l'habillage apres le journal.
  assert.equal(app.tracking.length, 2, 'le second evenement trackMobiusForm est emis (le clic, puis l issue)');
  assert.equal(app.warning.style.display, 'block', 'l avertissement de configuration est affiche');
  assert.equal(app.wrapper.classList.contains('disable'), false, 'la classe disable est retiree');

  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1, 'un clic apres succes ne relance pas d envoi');
  assert.equal(app.button.disabled, true);
}

async function scenarioErreurReponse(text = bundleText) {
  const app = mountApp(text);
  let flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;

  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1);
  assert.equal(app.button.disabled, true, 'desactive pendant le vol');

  flight.resolve({ ok: false, status: 400 });
  await app.settle();
  assert.equal(app.button.disabled, false, 'une reponse en erreur rend le bouton');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affiche');

  flight = deferred();
  app.click();
  assert.equal(app.button.disabled, true, 'le bouton est de nouveau desactive au second essai');
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 2, 'le visiteur peut reessayer : second fetch');
  flight.resolve({ ok: true, status: 200, body: {} });
  await app.settle();
  assert.equal(app.button.disabled, true, 'apres le second envoi reussi, le bouton reste desactive');
  assert.deepEqual(app.visibleAlerts(), ['msgOk']);
}

async function scenarioValidation(text = bundleText) {
  const app = mountApp(text, { requiredEmpty: true });
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 0, 'aucun envoi quand la validation echoue');
  assert.equal(app.button.disabled, false, 'la validation echouee rend le bouton');
  assert.deepEqual(app.visibleAlerts(), ['msgIncomplete'], 'msgIncomplete affiche');

  app.input.value = MESSAGE;
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1, 'champ rempli, le visiteur peut envoyer');
}

async function scenarioRecaptchaSansJeton(text = bundleText) {
  const app = mountApp(text, { recaptcha: true });
  app.recaptcha.behavior = () => Promise.resolve(null);
  app.click();
  await app.settle();
  assert.equal(app.recaptcha.calls.length, 1, 'grecaptcha.execute appele');
  assert.equal(app.recaptcha.calls[0].sitekey, 'cle-de-site-factice');
  assert.equal(app.fetchCtl.calls.length, 0, 'aucun envoi sans jeton');
  assert.equal(app.button.disabled, false, 'sans jeton, le bouton est rendu');
  assert.deepEqual(app.visibleAlerts(), ['msgRecap'], 'msgRecap affiche');
}

async function scenarioRecaptchaRejette(text = bundleText) {
  const app = mountApp(text, { recaptcha: true });
  app.recaptcha.behavior = () => Promise.reject(new Error('script reCAPTCHA bloque'));
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 0, 'aucun envoi quand grecaptcha rejette');
  assert.equal(app.button.disabled, false, 'une exception du reCAPTCHA rend le bouton');
  assert.deepEqual(app.visibleAlerts(), ['msgRecap'], 'msgRecap affiche');
}

async function scenarioRecaptchaJeton(text = bundleText) {
  const app = mountApp(text, { recaptcha: true });
  const flight = deferred();
  app.recaptcha.behavior = () => Promise.resolve('jeton-de-test');
  app.fetchCtl.behavior = () => flight.promise;
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1, 'un seul fetch avec le jeton');
  assert.equal(app.fetchCtl.calls[0].formData.Recaptcha, 'jeton-de-test', 'le jeton part dans formValues.Recaptcha');
  assert.equal(app.button.disabled, true, 'le bouton reste desactive pendant le vol apres le reCAPTCHA');
  flight.resolve({ ok: true, status: 200, body: {} });
  await app.settle();
  assert.equal(app.button.disabled, true);
  assert.deepEqual(app.visibleAlerts(), ['msgOk']);
}

async function scenarioRejetReseau(text = bundleText) {
  const app = mountApp(text);
  let flight = deferred();
  app.fetchCtl.behavior = () => flight.promise;
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1);
  flight.reject(new Error('connexion interrompue'));
  await app.settle();
  assert.equal(app.button.disabled, false, 'un rejet de la requete rend le bouton');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affiche');

  flight = deferred();
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 2, 'le visiteur peut reessayer apres un rejet');
  flight.resolve({ ok: true, status: 200, body: {} });
  await app.settle();
  assert.equal(app.button.disabled, true);
}

async function scenarioSendFormJette(text = bundleText) {
  const app = mountApp(text);
  app.setSxcThrows(new Error('$2sxc absent'));
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 0);
  assert.equal(app.button.disabled, false, 'une exception de sendForm rend le bouton');
  assert.deepEqual(app.visibleAlerts(), ['msgError'], 'msgError affiche');

  app.setSxcThrows(null);
  app.click();
  await app.settle();
  assert.equal(app.fetchCtl.calls.length, 1, 'le visiteur peut reessayer apres l exception');
}

// --------------------------------------------------------------------- fidelite du faux (P24-182)

// Le temoin propre de l'outil : le faux doit se comporter comme la bibliotheque servie.
async function checkFideliteDuFaux() {
  // 1. corps vide : `json()` rend une promesse REJETEE — elle ne leve pas a l'appel
  const vide = construireReponse({ ok: true, status: 204 });
  let promesse;
  try {
    promesse = vide.json();
  } catch (error) {
    assert.fail(`json() a leve a l appel (${error && error.message}) : une vraie Response rend une promesse rejetee`);
  }
  assert.ok(promesse instanceof Promise, 'json() rend une promesse, comme une vraie Response');
  await assert.rejects(promesse, error => error instanceof SyntaxError,
    'sur un corps vide, la promesse rejette (elle ne leve pas a l appel)');
  // 2. corps present : la promesse se resout sur le corps
  const plein = construireReponse({ ok: true, status: 200, body: { saved: true } });
  assert.deepEqual(await plein.json(), { saved: true }, 'avec un corps, json() resout sur le corps');
  // 3. le faux `$2sxc` sert bien cette reponse, et son `fetch` deprecie lit le corps en JSON
  const app = mountApp(bundleText);
  app.fetchCtl.behavior = () => ({ ok: true, status: 204 });
  const brute = await app.context.$2sxc().webApi.fetchRaw(ENDPOINT, {});
  const lue = brute.json();
  assert.ok(lue instanceof Promise, 'le faux sert une reponse dont json() rend une promesse');
  await assert.rejects(lue, error => error instanceof SyntaxError);
  await assert.rejects(app.context.$2sxc().webApi.fetch(ENDPOINT, {}), error => error instanceof SyntaxError,
    'le fetch deprecie rejette sur un corps vide (comme fetchJson de la bibliotheque servie)');
  // 4. la reponse malformee (sans `json()`) existe : c'est l'entree du chemin d'habillage en erreur
  assert.equal(typeof construireReponse({ ok: true, status: 200, sansJson: true }).json, 'undefined',
    'sansJson rend une reponse sans methode json()');
}

// ------------------------------------------------------------------- contrats de source

function checkSourceContract() {
  const src = fs.readFileSync(SOURCE_TS, 'utf8');
  const count = needle => src.split(needle).length - 1;
  assert.equal(count('if (submitButtom.disabled) return'), 1, 'garde disabled a l entree du gestionnaire');
  assert.equal(count("submitButtom.setAttribute('disabled', '')"), 1, 'desactivation a l entree');
  assert.equal(count("submitButtom.removeAttribute('disabled')"), 5,
    'cinq rendus : validation, recaptcha, reponse en erreur, rejet, catch externe (W2-84)');
  assert.equal(count('submitButtom.setAttribute("disabled", "")'), 1, 'succes : le bouton reste desactive');
  const handler = src.indexOf("submitButtom.addEventListener('click'");
  const disable = src.indexOf("submitButtom.setAttribute('disabled', '')");
  const firstAwait = src.indexOf('await getFormValues');
  assert.ok(handler >= 0 && disable > handler && disable < firstAwait,
    'la desactivation precede le premier await du gestionnaire');

  // W2-105 (#2642): sendForm reads the response through webApi.fetchRaw — the served 2sxc 22.01
  // `fetch` is deprecated, reads the body as JSON (`fetchJson`) and rejects on the empty 204.
  const forms = fs.readFileSync(SOURCE_FORMS, 'utf8');
  const formsCount = needle => forms.split(needle).length - 1;
  assert.equal(formsCount('sxc.webApi.fetchRaw(endpoint, formData)'), 1,
    'sendForm appelle sxc.webApi.fetchRaw');
  assert.equal(formsCount('sxc.webApi.fetch('), 0, 'sendForm n appelle plus sxc.webApi.fetch');
}

function checkBundleContract() {
  const live = fs.readFileSync(BUNDLE_LIVE);
  const staging = fs.readFileSync(BUNDLE_STAGING);
  assert.ok(live.equals(staging), 'live/dist et staging/dist portent le meme scripts.min.js');
  assert.ok(fs.existsSync(BUNDLE_LIVE + '.map'), 'scripts.min.js.map livre a cote du bundle');
  assert.ok(fs.existsSync(BUNDLE_STAGING + '.map'), 'scripts.min.js.map livre cote staging');
  const text = live.toString('utf8');
  assert.equal(text.split('removeAttribute("disabled")').length - 1, 6,
    'le bundle porte six retraits : les cinq rendus du bouton, et celui des champs (enableInputs, W2-84)');
  assert.equal(text.split('setAttribute("disabled","")').length - 1, 2,
    'le bundle porte la desactivation a l entree et au succes');
  assert.equal(text.split('webApi.fetchRaw(').length - 1, 1,
    'le bundle appelle webApi.fetchRaw (W2-105)');
  assert.equal(text.split('webApi.fetch(').length - 1, 0, 'le bundle n appelle plus webApi.fetch');
}

// ------------------------------------------------------------------------------- mutants

// Ancres re-mesurees sur le bundle du grain W2-84 (#2642, rebuild du 21/12/2026) : le texte minifie
// a change avec le catch externe, la garde d'alerte et enableInputs. Le mutant
// « sans-catch-exception-sendform » est retire : le try/catch interne autour de sendForm a ete
// supprime (W2-84), le catch externe du gestionnaire couvre l'exception synchrone — meme sortie.
const MUTANTS = [
  {
    name: 'sans-desactivation-entree',
    from: 'i.setAttribute("disabled",""),r.label=1;',
    to: 'r.label=1;',
    scenario: scenarioSucces,
  },
  {
    name: 'sans-garde-disabled',
    from: 'if(e.preventDefault(),i.disabled)return[2];',
    to: 'if(e.preventDefault(),!1)return[2];',
    scenario: scenarioSucces,
  },
  {
    name: 'reactive-apres-succes',
    from: 'r.setAttribute("disabled","");try{',
    to: 'r.removeAttribute("disabled");try{',
    scenario: scenarioSucces,
  },
  {
    name: 'sans-rendu-sur-reponse-en-erreur',
    from: 'r.removeAttribute("disabled"),(0,u.showAlert)(t,"msgError"),(0,u.showConfigWarnings)(t,"app-mobius5-config-warning"),void(0,f.addTrackingEvent)',
    to: '(0,u.showAlert)(t,"msgError"),(0,u.showConfigWarnings)(t,"app-mobius5-config-warning"),void(0,f.addTrackingEvent)',
    scenario: scenarioErreurReponse,
  },
  {
    name: 'sans-rendu-sur-validation-echouee',
    from: '(r.removeAttribute("disabled"),(0,u.showAlert)(t,"msgIncomplete"),[2])',
    to: '((0,u.showAlert)(t,"msgIncomplete"),[2])',
    scenario: scenarioValidation,
  },
  {
    name: 'sans-rendu-sans-jeton-recaptcha',
    from: 'r.removeAttribute("disabled"),[2,(0,u.showAlert)(t,"msgRecap")]',
    to: '[2,(0,u.showAlert)(t,"msgRecap")]',
    scenario: scenarioRecaptchaSansJeton,
  },
  {
    name: 'sans-catch-recaptcha',
    // P24-197 (#2642) : ancres re-mesurees sur le bundle livre par ce grain (rebuild du
    // 29/12/2026). terser renomme ses variables selon la frequence des caracteres : la lecture
    // du corps remplacee par le statut a deplace `o` et `a`. Les ancres des autres mutants
    // n'en dependent pas : elles sont mesurees, pas supposees.
    from: 's.trys.push([2,4,,5]),[4,(0,c.getRecaptchaToken)(t)];case 3:return a=s.sent(),[3,5];case 4:return o=s.sent(),console.log("recaptcha error",o),[3,5];case 5:if(!a)return',
    to: '[4,(0,c.getRecaptchaToken)(t)];case 3:return a=s.sent(),[3,5];case 5:if(!a)return',
    scenario: scenarioRecaptchaRejette,
  },
  {
    name: 'sans-rendu-sur-rejet-reseau',
    from: 'r.removeAttribute("disabled"),(0,u.showAlert)(t,"msgError"),(0,u.showConfigWarnings)(t,"app-mobius5-config-warning"),(0,f.addTrackingEvent)',
    to: '(0,u.showAlert)(t,"msgError"),(0,u.showConfigWarnings)(t,"app-mobius5-config-warning"),(0,f.addTrackingEvent)',
    scenario: scenarioRejetReseau,
  },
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

// --------------------------------------------------------------------------- mutants du faux
//
// P24-182 : le banc se surveille lui-meme. Un faux qui ne ressemble pas au vrai doit le faire
// rougir — la fidelite (temoin de l'outil) ou la fin du chemin de succes.
//   - `faux-json-que-lve-a-l-appel` : `json()` leve a l'appel au lieu de rendre une promesse
//     rejetee. L'habillage s'arrete au journal : les trois assertions de la fin du succes meurent.
//   - `faux-json-qui-resout-sur-un-corps-vide` : `json()` resout toujours, meme sur un 204. Le
//     faux pretend qu'un corps vide porte un corps : la fidelite doit le dire.
const FABRIQUES_FAUSSES = [
  {
    name: 'faux-json-que-lve-a-l-appel',
    fabrique(spec = {}) {
      const { ok = true, status = 200, body } = spec;
      return {
        ok,
        status,
        json() {
          if (body === undefined) throw new SyntaxError('Unexpected end of JSON input');
          return Promise.resolve(body);
        },
      };
    },
  },
  {
    name: 'faux-json-qui-resout-sur-un-corps-vide',
    fabrique(spec = {}) {
      const { ok = true, status = 200, body } = spec;
      return {
        ok,
        status,
        json() { return Promise.resolve(body === undefined ? {} : body); },
      };
    },
  },
];

async function runFauxMutant(mutant) {
  const precedente = construireReponse;
  construireReponse = mutant.fabrique;
  const tues = [];
  try {
    for (const [cible, jouer] of [['fidelite', checkFideliteDuFaux], ['fin-du-succes', scenarioSucces]]) {
      try {
        await jouer();
      } catch (error) {
        tues.push(cible); // la cible rougit : mutant tue par elle
      }
    }
  } finally {
    construireReponse = precedente;
  }
  if (!tues.length) throw new Error('SURVIT : ni la fidelite ni la fin du chemin de succes ne rougissent');
  return tues;
}

// ------------------------------------------------------------------------------- execution

async function main() {
  const verifications = [
    ['succes-desactive-pendant-lenvoi-et-le-laisse-desactive', scenarioSucces],
    ['erreur-reponse-rend-le-bouton-et-permet-un-second-envoi', scenarioErreurReponse],
    ['validation-echouee-rend-le-bouton-sans-envoi', scenarioValidation],
    ['recaptcha-sans-jeton-rend-le-bouton', scenarioRecaptchaSansJeton],
    ['recaptcha-qui-rejette-rend-le-bouton', scenarioRecaptchaRejette],
    ['recaptcha-jeton-joint-a-la-demande', scenarioRecaptchaJeton],
    ['rejet-reseau-rend-le-bouton', scenarioRejetReseau],
    ['sendform-qui-jette-rend-le-bouton', scenarioSendFormJette],
    ['le-faux-repond-comme-le-vrai', async () => checkFideliteDuFaux()],
    ['contrat-source-ts', async () => checkSourceContract()],
    ['contrat-bundles-live-staging', async () => checkBundleContract()],
  ];

  let ok = 0;
  const failures = [];
  for (const [name, fn] of verifications) {
    unhandled.length = 0;
    try {
      await fn();
      const inattendus = unhandled.filter(reason => !estRejetDeLectureDuCorpsVide(reason));
      if (inattendus.length) throw new Error(`rejet non gere pendant le scenario (${inattendus.length})`);
      ok += 1;
      console.log(`OK ${name}`);
    } catch (error) {
      failures.push(name);
      console.log(`ROUGE ${name}: ${error.message}`);
    }
  }

  let killed = 0;
  for (const mutant of MUTANTS) {
    try {
      await runMutant(mutant);
      console.log(`OK mutant ${mutant.name} tue`);
      killed += 1;
    } catch (error) {
      failures.push(`mutant:${mutant.name}`);
      console.log(`FAIL mutant ${mutant.name} : ${error.message}`);
    }
  }

  let killedFaux = 0;
  for (const mutant of FABRIQUES_FAUSSES) {
    try {
      const tues = await runFauxMutant(mutant);
      console.log(`OK mutant du faux ${mutant.name} tue (${tues.join(', ')})`);
      killedFaux += 1;
    } catch (error) {
      failures.push(`mutant-faux:${mutant.name}`);
      console.log(`FAIL mutant du faux ${mutant.name} : ${error.message}`);
    }
  }

  const total = verifications.length;
  console.log(`BANC: ${total - failures.filter(f => !f.startsWith('mutant')).length}/${total} verifications OK | mutants tues ${killed}/${MUTANTS.length} | mutants du faux tues ${killedFaux}/${FABRIQUES_FAUSSES.length}`);
  process.exit(failures.length ? 1 : 0);
}

if (require.main === module) {
  main().catch(error => {
    console.log(`ROUGE banc: ${error && error.stack ? error.stack : error}`);
    process.exit(1);
  });
} else {
  module.exports = { Element, ClassList, mountApp, deferred, DOM_ATTRIBUTE, ENDPOINT, MESSAGE, ALERT_IDS };
}