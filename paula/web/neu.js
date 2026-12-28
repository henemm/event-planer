// Eigenes Event ohne Admin (/neu): Jede Person legt hier ohne den Admin ein Event an und ist danach dessen Anleger.
// Nach dem Anlegen merkt das Gerät die Person wie eventNeu() in app.js; die App zeigt dann einmal „‹Titel› ist angelegt“.
import { $, api, t, te, texteLaden, sprache, datenschutzLink } from './seite.js';

function formular() {
  $('#inhalt').innerHTML = `
    <h1>${te('neu_event.titel')}</h1>
    <p class="hint">${te('neu_event.einleitung')}</p>
    <form id="form" class="stapel" novalidate>
      <div class="fld"><label for="titel">${te('neu_event.feld.titel')}</label>
        <input class="in" id="titel" maxlength="120" required></div>
      <div class="row"><div class="fld"><label for="erster">${te('neu_event.feld.erster')}</label>
        <input class="in" id="erster" type="date" required></div>
        <div class="fld"><label for="letzter">${te('neu_event.feld.letzter')}</label>
        <input class="in" id="letzter" type="date"></div></div>
      <div class="fld"><label for="name-feld">${te('neu_event.feld.name')}</label>
        <input class="in" id="name-feld" maxlength="60" autocomplete="given-name" required></div>
      <div class="fld"><label for="email">${te('neu_event.feld.email')}</label>
        <input class="in" id="email" type="email" maxlength="254" autocomplete="email" inputmode="email">
        <p class="hint">${te('neu_event.email.hinweis')}</p></div>
      <p class="blatt-fehler" id="fehler" role="alert" hidden></p>
      <div class="foot"><button class="btn" id="senden">${te('neu_event.knopf')}</button></div>
    </form>`;
  $('#erster').addEventListener('change', () => { if (!$('#letzter').value) $('#letzter').value = $('#erster').value; });
  $('#form').addEventListener('submit', async ereignis => {
    ereignis.preventDefault();
    const fehler = $('#fehler'), erster = $('#erster').value, email = $('#email').value.trim();
    const daten = { titel: $('#titel').value, erster_tag: erster, letzter_tag: $('#letzter').value || erster,
      name: $('#name-feld').value, sprache };
    if (email) daten.email = email;
    fehler.hidden = true;
    $('#senden').disabled = true;
    try {
      const { event } = await api('POST', '/api/neu', daten);
      try {
        localStorage.setItem('paula.' + event.schluessel, JSON.stringify({ ich: event.ich }));
        sessionStorage.setItem('paula.neu', event.schluessel);
      } catch { /* Ohne Speicher fragt das Event „Wer bist du?“. */ }
      location.href = '/e/' + event.schluessel;
    } catch (f) {
      fehler.textContent = f.message;
      fehler.hidden = false;
      $('#senden').disabled = false;
    }
  });
}

await texteLaden();
$('#name').textContent = t('name');
formular();
datenschutzLink();
