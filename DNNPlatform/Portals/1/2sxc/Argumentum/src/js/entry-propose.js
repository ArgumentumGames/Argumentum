// #2865 - A01-33: correct the card in place. Loaded only for an account allowed to propose.
// The texts of the card become editable, the contributor says why, and the page sends the fields
// that changed. The server writes a new version; the entry itself is never modified.
// Every label comes from the markup (data-*), so this file holds no text shown to a reader.
(function () {
  'use strict';
  var box = document.querySelector('.argu-propose');
  if (!box) { return; }
  var card = box.closest('.argu-card');
  var page = box.closest('.argu-entry');
  var fields = Array.prototype.slice.call(card.querySelectorAll('[data-field]'));
  var open = box.querySelector('.argu-propose-open');
  var form = box.querySelector('.argu-propose-form');
  var reason = box.querySelector('textarea');
  var send = box.querySelector('.argu-propose-send');
  var note = box.querySelector('.argu-propose-note');
  var shown = {};

  function read(field) { return field.innerText.replace(/\r\n?/g, '\n').trim(); }
  function say(code) { note.textContent = code ? (box.getAttribute('data-' + code) || box.getAttribute('data-failed')) : ''; }

  function start() {
    card.classList.add('argu-card-editing');
    fields.forEach(function (field) {
      shown[field.dataset.field] = { text: field.textContent, hidden: field.hidden };
      field.hidden = false;
      field.setAttribute('contenteditable', 'plaintext-only');
      // A browser without plaintext-only ignores the value: plain editing, read back as text.
      if (!field.isContentEditable) { field.setAttribute('contenteditable', 'true'); }
      field.setAttribute('role', 'textbox');
      field.setAttribute('aria-multiline', 'true');
      shown[field.dataset.field].read = read(field);
    });
    open.hidden = true;
    form.hidden = false;
    say('');
    fields[0].focus();
  }

  function stop() {
    card.classList.remove('argu-card-editing');
    fields.forEach(function (field) {
      field.textContent = shown[field.dataset.field].text;
      field.hidden = shown[field.dataset.field].hidden;
      ['contenteditable', 'role', 'aria-multiline'].forEach(function (name) { field.removeAttribute(name); });
    });
    open.hidden = false;
    form.hidden = true;
    say('');
    open.focus();
  }

  function submit() {
    var body = { Kind: page.dataset.kind, Key: page.dataset.key, Lang: page.lang, Reason: reason.value };
    fields.forEach(function (field) {
      var text = read(field);
      if (text !== shown[field.dataset.field].read) { body[field.dataset.field] = text; }
    });
    send.disabled = true;
    say('');
    window.$2sxc(Number(box.dataset.module)).webApi.fetchRaw('app/auto/api/Proposal/Send', body)
      .then(function (answer) { return answer.ok ? answer.json() : {}; })
      .then(function (answer) {
        if (!answer.number) { send.disabled = false; say(answer.refusal || 'failed'); return; }
        // The new version is listed under the card: the reload shows it, and the address points to it.
        window.location.hash = 'version-' + answer.number;
        window.location.reload();
      })
      .catch(function () { send.disabled = false; say('failed'); });
  }

  open.addEventListener('click', start);
  box.querySelector('.argu-propose-cancel').addEventListener('click', stop);
  send.addEventListener('click', submit);
})();
