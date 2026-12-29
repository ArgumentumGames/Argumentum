#!/usr/bin/env node
'use strict';

// #2642 (P24-197) — le formulaire de contact ne lit plus le corps vide de la reponse acceptee.
//
// Ce que montre le grain : dans `src/ts/index.ts`, le chemin de succes journalisait
// `result.json()`. Une vraie `Response` ne leve pas a l'appel de `json()` : elle rend une
// promesse, REJETEE quand le corps est vide — or le formulaire de contact est enregistre par un
// 204 sans corps. Le `try/catch` qui entoure l'habillage du succes ne voyait donc jamais
// l'echec, et chaque envoi accepte laissait un rejet non gere dans la console du visiteur
// (mesure P3-1 de po-2024 sur #2751, 26/12/2026). Le correctif lit le statut : `result.status`.
//
// Le banc execute le bundle reellement livre (`live/dist/scripts.min.js`, et verifie que
// `staging/dist/scripts.min.js` est le meme octet pour octet) dans le bac a sable du banc
// W2-81 (`test_2642-w281-bouton-envoi.cjs`, qui fournit le DOM factice et `mountApp`).
// Aucun reseau, aucun navigateur, aucun `npm install`, aucun artefact.
//
// Le faux de reponse est FIDELLE : une reponse 204 sans corps rend une promesse rejetee quand
// on lit son JSON — elle ne leve pas a l'appel. Le banc se surveille lui-meme :
//   - le mutant du bundle qui relit le corps vide doit ROUGIR (le banc voit le defaut) ;
//   - le mutant du faux qui leve a l'appel doit ROUGIR (le faux ne ment pas sur la bibliotheque
//     servie) ; sans ce mutant, un banc memakai par un faux menteur verdirait un bundle defaillant.
//
// Temonin : `MF5_BUNDLE=<un autre scripts.min.js>` joue le bundle designe (le bundle d'avant le
// correctif doit faire ROUGIR ce banc).
//
//   node DNNPlatform/Portals/1/2sxc/MobiusForms5/test_2642-p24-197-corps-vide.cjs
//
// Sortie : 0 = BANC VERT, 1 = ROUGE.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const APP = __dirname;
const BUNDLE_LIVE = path.join(APP, 'live', 'dist', 'scripts.min.js');
const BUNDLE_STAGING = path.join(APP, 'staging', 'dist', 'scripts.min.js');
const SOURCE_TS = path.join(APP, 'src', 'ts', 'index.ts');
const HARNESS = path.join(APP, 'test_2642-w281-bouton-envoi.cjs');

const { mountApp } = require(HARNESS);

// Temoin : MF5_BUNDLE désigne un bundle hors dépôt (l'ancien) ; le scenario court dessus.
const bundleText = fs.readFileSync(process.env.MF5_BUNDLE || BUNDLE_LIVE, 'utf8');

// Un rejet non gere (le defaut que ce banc cherche) ne doit pas tuer le processus : il est
// consigne, et le bilan du scenario exige qu'il n'y en ait aucun.
const unhandled = [];
process.on('unhandledRejection', reason => { unhandled.push(reason); });

const occurrences = (text, needle) => text.split(needle).length - 1;

// ----------------------------------------------------------------- la reponse factice (fidele)

/**
 * La reponse du serveur pour un envoi accepte : 204, corps vide.
 *
 * Fidele a la bibliotheque servie : `json()` rend une promesse REJETEE (elle ne leve pas a
 * l'appel). Une reponse qui leve a l'appel ferait croire au banc que le defaut est absent.
 */
function reponseAccepteeSansCorps() {
  return {
    ok: true,
    status: 204,
    json() {
      return Promise.reject(new SyntaxError('Unexpected end of JSON input'));
    },
  };
}

// --------------------------------------------------------------------------- le scenario

/**
 * Un envoi accepte (204 sans corps) ne doit laisser AUCUN rejet non gere : c'est tout le
 * grain. Le `try/catch` du code source ne peut pas le voir (une promesse rejetee ne se leve
 * pas), le banc le voit, lui.
 */
async function scenarioEnvoiAccepteSansRejetNonGere(text = bundleText) {
  unhandled.length = 0;
  const app = mountApp(text);
  app.fetchCtl.behavior = () => Promise.resolve(reponseAccepteeSansCorps());

  app.click();
  await app.settle(8);
  await new Promise(resolve => setTimeout(resolve, 0));

  assert.deepEqual(app.visibleAlerts(), ['msgOk'], 'le succes est affiche');
  assert.equal(app.button.disabled, true, 'apres un envoi accepte, le bouton reste desactive');
  assert.equal(app.fetchCtl.calls.length, 1, 'un seul envoi');
  assert.equal(
    unhandled.length,
    0,
    `aucun rejet non gere apres un envoi accepte (${unhandled.length}) : ` +
    unhandled.map(reason => String(reason && reason.message)).join(' | '),
  );
}

// ------------------------------------------------------------------ fidelite du faux (garde)

// Le temoin propre du faux : il doit se comporter comme la bibliotheque servie. Un faux qui
// leve a l'appel rendrait le scenario incapable de voir le defaut — c'est ce que prouve le
// mutant du faux.
async function checkFideliteDuFaux(fabrique = reponseAccepteeSansCorps) {
  const reponse = fabrique();
  let promesse = null;
  let leve = null;
  try {
    promesse = reponse.json();
  } catch (error) {
    leve = error;
  }
  assert.equal(
    leve,
    null,
    `json() a leve a l'appel (${leve && leve.message}) : une vraie Response rend une promesse rejetee`,
  );
  assert.ok(promesse instanceof Promise, 'json() rend une promesse, comme une vraie Response');
  await assert.rejects(promesse, error => error instanceof SyntaxError,
    'sur un corps vide, la promesse rejette (elle ne leve pas a l\'appel)');
}

// ------------------------------------------------------------------- contrats de source

function checkContratSource() {
  const src = fs.readFileSync(SOURCE_TS, 'utf8');
  // La ligne de code, pas le commentaire qui la decrit.
  assert.equal(occurrences(src, "console.log('success', result.json())"), 0,
    'le code source ne lit plus le corps de la reponse acceptee');
  assert.equal(occurrences(src, "console.log('success', result.status)"), 1,
    'le journal du succes lit le statut de la reponse');
}

function checkContratBundle() {
  const live = fs.readFileSync(BUNDLE_LIVE);
  const staging = fs.readFileSync(BUNDLE_STAGING);
  assert.ok(live.equals(staging), 'live/dist et staging/dist portent le meme scripts.min.js');
  assert.ok(fs.existsSync(BUNDLE_LIVE + '.map'), 'scripts.min.js.map livre a cote du bundle');
  const text = live.toString('utf8');
  assert.equal(occurrences(text, 'console.log("success",e.json())'), 0,
    'le bundle livre ne lit plus le corps de la reponse acceptee');
  assert.equal(occurrences(text, 'console.log("success",e.status)'), 1,
    'le bundle livre journalise le statut de la reponse');
}

// ------------------------------------------------------------------------------- mutants

// Ancre re-mesuree sur le bundle livre par ce grain (rebuild du 29/12/2026). Le mutant relit le
// corps vide : c'est le defaut que ce grain corrige, et le scenario cible doit ROUGIR.
const MUTANTS_BUNDLE = [
  {
    name: 'relit-le-corps-vide',
    from: 'console.log("success",e.status)',
    to: 'console.log("success",e.json())',
    scenario: scenarioEnvoiAccepteSansRejetNonGere,
  },
];

// Le banc se surveille lui-meme : un faux qui ne ressemble pas au vrai doit le faire rougir.
// `faux-json-que-lve-a-l-appel` : `json()` leve a l'appel au lieu de rendre une promesse
// rejetee. Le defaut du bundle devient alors invisible pour le scenario — la fidelite doit le dire.
const FABRIQUES_FAUSSES = [
  {
    name: 'faux-json-que-lve-a-l-appel',
    fabrique() {
      return {
        ok: true,
        status: 204,
        json() {
          throw new SyntaxError('Unexpected end of JSON input');
        },
      };
    },
  },
];

async function runMutant(mutant) {
  const hits = occurrences(bundleText, mutant.from);
  if (hits !== 1) throw new Error(`ancre du mutant absente ou multiple (${hits} fois) : le banc ne voit plus ce qu'il croit`);
  const mutated = bundleText.replace(mutant.from, mutant.to);
  try {
    await mutant.scenario(mutated);
  } catch (error) {
    return; // le scenario cible rougit : mutant tue
  }
  throw new Error('SURVIT au scenario cible (le mutant reste vert)');
}

async function runFausseFabrique(mutant) {
  try {
    await checkFideliteDuFaux(mutant.fabrique);
  } catch (error) {
    return; // la fidelite detecte le faux menteur : mutant tue
  }
  throw new Error('SURVIT au controle de fidelite (le faux menteur passe)');
}

// ------------------------------------------------------------------------------- execution

async function main() {
  const verifications = [
    ['envoi-accepte-sans-rejet-non-gere', scenarioEnvoiAccepteSansRejetNonGere],
    ['fidelite-du-faux', async () => checkFideliteDuFaux()],
    ['contrat-source-ts', async () => checkContratSource()],
    ['contrat-bundle-livre', async () => checkContratBundle()],
  ];

  let ok = 0;
  const failures = [];
  for (const [name, fn] of verifications) {
    unhandled.length = 0;
    try {
      await fn();
      ok += 1;
      console.log(`OK ${name}`);
    } catch (error) {
      failures.push(name);
      console.log(`ROUGE ${name}: ${error.message}`);
    }
  }

  let killed = 0;
  for (const mutant of MUTANTS_BUNDLE) {
    try {
      await runMutant(mutant);
      console.log(`OK mutant ${mutant.name} tue`);
      killed += 1;
    } catch (error) {
      failures.push(`mutant:${mutant.name}`);
      console.log(`FAIL mutant ${mutant.name} : ${error.message}`);
    }
  }

  let fauxTues = 0;
  for (const mutant of FABRIQUES_FAUSSES) {
    try {
      await runFausseFabrique(mutant);
      console.log(`OK faux ${mutant.name} tue`);
      fauxTues += 1;
    } catch (error) {
      failures.push(`faux:${mutant.name}`);
      console.log(`FAIL faux ${mutant.name} : ${error.message}`);
    }
  }

  const total = verifications.length;
  const red = failures.filter(f => !f.startsWith('mutant:') && !f.startsWith('faux:')).length;
  console.log(
    `BANC: ${total - red}/${total} verifications OK | mutants tues ${killed}/${MUTANTS_BUNDLE.length}` +
    ` | faux tues ${fauxTues}/${FABRIQUES_FAUSSES.length}`,
  );
  process.exit(failures.length ? 1 : 0);
}

main().catch(error => {
  console.log(`ROUGE banc: ${error && error.stack ? error.stack : error}`);
  process.exit(1);
});
