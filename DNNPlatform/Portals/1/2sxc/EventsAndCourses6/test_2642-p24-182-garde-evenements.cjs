#!/usr/bin/env node
'use strict';

// #2642 (P24-182) — garde de l'application EventsAndCourses6 : le formulaire passe par `fetchRaw`.
//
// Pourquoi cette garde. W2-105 (#2642) a corrigé `sendForm` dans les DEUX copies du module partagé
// (`/2sxc/EventsAndCourses6/src/ts/lib-2sxc-forms.ts` et `/2sxc/MobiusForms5/src/ts/lib-2sxc-forms.ts`) :
// dans la bibliothèque servie (2sxc 22.01), `webApi.fetch` est dépréciée, lit le corps en JSON
// (`fetchJson`) et rejette sur le 204 sans corps d'un envoi accepté. Le banc de MobiusForms5
// (`MobiusForms5/test_2642-w281-bouton-envoi.cjs`) lit la source et le bundle de MobiusForms5 ;
// la copie d'EventsAndCourses6 n'était lue par AUCUN test (P3-2 de po-2024 sur #2751, 26/12/2026) :
// un retour en arrière sur cette copie passait la CI sans un rouge.
//
// Ce que la garde tient, sans réseau ni navigateur (Node std-lib seulement) :
//   - la SOURCE `src/ts/lib-2sxc-forms.ts` porte `sxc.webApi.fetchRaw(endpoint, formData)` une fois
//     et `sxc.webApi.fetch(` aucune fois ;
//   - le BUNDLE livré `live/dist/scripts.min.js` porte `webApi.fetchRaw(` une fois et
//     `webApi.fetch(` aucune fois (`webApi.fetchRaw(` ne contient pas `webApi.fetch(`, la parenthèse
//     tranche) ;
//   - le bundle et sa source restent d'accord sur le nom de l'appel (aucune autre source suivie
//     de l'application ne l'appelle).
//
// Chaque contrôle est rejoué sur un mutant du TEXTE (la source ou le bundle mutés en mémoire, aucun
// fichier écrit) : le contrat visé doit rougir. Un mutant qui SURVIT accuse la garde, pas le code.
//
//   node DNNPlatform/Portals/1/2sxc/EventsAndCourses6/test_2642-p24-182-garde-evenements.cjs
//
// Sortie : 0 = GARDE VERTE, 1 = ROUGE.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const APP = __dirname;
const SOURCE_FORMS = path.join(APP, 'src', 'ts', 'lib-2sxc-forms.ts');
const BUNDLE_LIVE = path.join(APP, 'live', 'dist', 'scripts.min.js');
const SOURCE_DIR = path.join(APP, 'src', 'ts');

const sourceForms = fs.readFileSync(SOURCE_FORMS, 'utf8');
const bundleLive = fs.readFileSync(BUNDLE_LIVE, 'utf8');

const occurrences = (text, needle) => text.split(needle).length - 1;

// ------------------------------------------------------------------- contrats de source

function checkSourceContract(formsText = sourceForms, dossier = SOURCE_DIR) {
  assert.equal(occurrences(formsText, 'sxc.webApi.fetchRaw(endpoint, formData)'), 1,
    'sendForm appelle sxc.webApi.fetchRaw(endpoint, formData) une fois');
  assert.equal(occurrences(formsText, 'sxc.webApi.fetch('), 0,
    'aucun appel a sxc.webApi.fetch (depreciee : elle rejette sur le 204 vide)');
  // Le `fetchRaw` est celui de sendForm : la ligne est dans le corps de la fonction.
  const sendForm = formsText.indexOf('export function sendForm(');
  const appel = formsText.indexOf('sxc.webApi.fetchRaw(endpoint, formData)');
  assert.ok(sendForm >= 0 && appel > sendForm,
    'l appel fetchRaw est dans sendForm');
  // Aucune autre source de l'application n appelle webApi.fetch( — la recherche est sur le dossier
  // src/ts, pas sur un fichier nommé : un second appelant caché rougirait ici.
  assert.ok(fs.existsSync(dossier), 'le dossier src/ts de l application est lisible');
  for (const file of fs.readdirSync(dossier).filter(name => name.endsWith('.ts'))) {
    if (file === 'lib-2sxc-forms.ts') continue;
    const text = fs.readFileSync(path.join(dossier, file), 'utf8');
    assert.equal(occurrences(text, 'webApi.fetch('), 0, `${file} n appelle pas webApi.fetch(`);
  }
}

// ------------------------------------------------------------------- contrat du bundle

function checkBundleContract(text = bundleLive) {
  assert.equal(occurrences(text, 'webApi.fetchRaw('), 1,
    'le bundle appelle webApi.fetchRaw une fois');
  assert.equal(occurrences(text, 'webApi.fetch('), 0,
    'le bundle n appelle pas webApi.fetch (depreciee)');
  // La reponse brute part telle quelle : le bundle ne lit pas le corps (`result.json()`) dans sendForm.
  assert.ok(text.includes('$2sxc(t).webApi.fetchRaw(r,e)'),
    'sendForm minifie rend la reponse brute : $2sxc(t).webApi.fetchRaw(r,e)');
}

// ------------------------------------------------------------------------------- mutants

// La source mutee : `fetchRaw` -> `fetch` (retour en arriere de W2-105), ou un appel `fetch` en plus.
const MUTANTS = [
  {
    name: 'source-fetchraw-devient-fetch',
    cible: 'source',
    mute: text => text.replace('sxc.webApi.fetchRaw(endpoint, formData)', 'sxc.webApi.fetch(endpoint, formData)'),
  },
  {
    name: 'source-appel-fetch-en-plus',
    cible: 'source',
    mute: text => `${text}\n// mutant : un second appel deprecie\n// sxc.webApi.fetch(endpoint, formData)\n`,
  },
  {
    name: 'bundle-fetchraw-devient-fetch',
    cible: 'bundle',
    mute: text => text.replace('webApi.fetchRaw(', 'webApi.fetch('),
  },
  {
    name: 'bundle-fetchraw-en-double',
    cible: 'bundle',
    mute: text => text.replace('webApi.fetchRaw(r,e)', 'webApi.fetchRaw(r,e),webApi.fetchRaw(r,e)'),
  },
];

function runMutant(mutant) {
  const original = mutant.cible === 'source' ? sourceForms : bundleLive;
  const mute = mutant.mute(original);
  if (mute === original) throw new Error('ancre du mutant absente : le texte mute est identique a l original');
  const contract = mutant.cible === 'source' ? checkSourceContract : checkBundleContract;
  try {
    contract(mute);
  } catch (error) {
    if (error instanceof assert.AssertionError) return; // le contrat cible rougit : mutant tue
    throw error;
  }
  throw new Error('SURVIT au contrat cible (le mutant reste vert)');
}

// ------------------------------------------------------------------------------- execution

function main() {
  const verifications = [
    ['contrat-source-evenements', () => checkSourceContract()],
    ['contrat-bundle-evenements', () => checkBundleContract()],
  ];

  let ok = 0;
  const failures = [];
  for (const [name, fn] of verifications) {
    try {
      fn();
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
      runMutant(mutant);
      console.log(`OK mutant ${mutant.name} tue`);
      killed += 1;
    } catch (error) {
      failures.push(`mutant:${mutant.name}`);
      console.log(`FAIL mutant ${mutant.name} : ${error.message}`);
    }
  }

  console.log(`GARDE: ${ok}/${verifications.length} verifications OK | mutants tues ${killed}/${MUTANTS.length}`);
  process.exit(failures.length ? 1 : 0);
}

if (require.main === module) {
  try {
    main();
  } catch (error) {
    console.log(`ROUGE garde: ${error && error.stack ? error.stack : error}`);
    process.exit(1);
  }
} else {
  module.exports = { checkSourceContract, checkBundleContract };
}
