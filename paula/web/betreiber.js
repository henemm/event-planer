// Seite des Betreibers: Events sehen, anlegen, löschen und den Link zum Weitergeben holen. Zugang mit dem
// Betreiber-Schlüssel (PAULA_BETREIBER_SCHLUESSEL), den sich das Gerät bis zum Abmelden merkt.
import { $, api, esc, kopieren, t, te, texteLaden, zeitraum, melden } from './seite.js';

const MERK = 'paula.betreiber';
let schluessel = null;
try { schluessel = localStorage.getItem(MERK); } catch { /* ohne Speicher bei jedem Öffnen anmelden */ }
let neu = null; // gerade angelegtes Event: sein Link steht oben, bis die Seite neu geladen wird

const aufruf = (methode, pfad, daten) => api(methode, '/api/betreiber/events' + pfad, daten, { Authorization: 'Bearer ' + schluessel });

function anmelden(meldung = '') {
  $('#inhalt').innerHTML = `
    <h1>${te('betreiber.anmelden.titel')}</h1>
    <p class="hint">${te('betreiber.anmelden.text')}</p>
    <form id="form" class="stapel">
      <div class="fld"><label for="schluessel">${te('betreiber.anmelden.feld')}</label>
        <input class="in" id="schluessel" type="password" autocomplete="current-password" required></div>
      <p class="blatt-fehler" id="fehler" role="alert" ${meldung ? '' : 'hidden'}>${esc(meldung)}</p>
      <div class="foot"><button class="btn">${te('betreiber.anmelden.knopf')}</button></div>
    </form>`;
  $('#form').addEventListener('submit', ereignis => {
    ereignis.preventDefault();
    schluessel = $('#schluessel').value.trim();
    uebersicht(true);
  });
}

function abmelden(meldung) {
  schluessel = null;
  try { localStorage.removeItem(MERK); } catch { /* nichts gemerkt */ }
  anmelden(meldung);
}

const linkZeile = (link, nr) => `<div class="addr"><span>${esc(link)}</span>
  <button class="btn quiet" type="button" data-kopieren="${nr}">${te('events.link.kopieren')}</button>
  <a class="btn quiet" href="${esc(link)}" target="_blank" rel="noopener">${te('betreiber.oeffnen')}</a></div>`;

function zeichnen(events) {
  const liste = events.map(e => `
    <li class="betreiber-event">
      <h3>${esc(e.titel)}</h3>
      <p class="hint">${esc(zeitraum(e.erster_tag, e.letzter_tag))} · ${e.anleger_name ? te('betreiber.anleger', { name: e.anleger_name }) : te('betreiber.anleger.betreiber')}</p>
      ${linkZeile(e.link, e.id)}
      <div class="foot"><button class="link loeschen" type="button" data-loeschen="${e.id}">${te('betreiber.loeschen')}</button></div>
    </li>`).join('');
  $('#inhalt').innerHTML = `
    <div class="blatt-zeile"><h1>${te('betreiber.titel')}</h1><button class="btn quiet" id="abmelden">${te('betreiber.abmelden')}</button></div>
    ${neu ? `<div class="betreiber-neu" id="neu"><h2>${te('events.angelegt', { titel: neu.titel })}</h2>
      <p class="hint">${te('events.angelegt.hinweis')}</p>${linkZeile(neu.link, 'neu')}</div>` : ''}
    <details class="betreiber-form" ${neu || events.length ? '' : 'open'}><summary>${te('events.neu')}</summary>
      <form id="form" class="stapel">
        <div class="fld"><label for="titel">${te('events.feld.titel')}</label><input class="in" id="titel" maxlength="120" required></div>
        <div class="row">
          <div class="fld"><label for="erster">${te('events.feld.erster')}</label><input class="in" id="erster" type="date" required></div>
          <div class="fld"><label for="letzter">${te('events.feld.letzter')}</label><input class="in" id="letzter" type="date" required></div>
        </div>
        <div class="fld"><label for="sprache">${te('sprache')}</label>
          <select class="in" id="sprache"><option value="de">${te('sprache.de')}</option><option value="en">${te('sprache.en')}</option></select></div>
        <div class="fld"><label for="personen">${te('betreiber.personen')}</label><input class="in" id="personen"></div>
        <p class="hint">${te('betreiber.personen.hinweis')}</p>
        <p class="blatt-fehler" id="fehler" role="alert" hidden></p>
        <div class="foot"><button class="btn">${te('events.anlegen')}</button></div>
      </form>
    </details>
    <h2>${te('betreiber.events')}</h2>
    ${events.length ? `<ul class="betreiber-liste">${liste}</ul>` : `<p class="hint">${te('betreiber.leer')}</p>`}`;
  $('#abmelden').addEventListener('click', () => abmelden());
  for (const knopf of document.querySelectorAll('[data-kopieren]')) {
    const e = knopf.dataset.kopieren === 'neu' ? neu : events.find(x => String(x.id) === knopf.dataset.kopieren);
    knopf.addEventListener('click', () => kopieren(knopf, e.link));
  }
  for (const knopf of document.querySelectorAll('[data-loeschen]')) knopf.addEventListener('click', () => loeschen(knopf));
  $('#erster').addEventListener('change', () => { if (!$('#letzter').value || $('#letzter').value < $('#erster').value) $('#letzter').value = $('#erster').value; });
  $('#form').addEventListener('submit', anlegen);
}

async function anlegen(ereignis) {
  ereignis.preventDefault();
  const fehler = $('#fehler');
  fehler.hidden = true;
  const personen = $('#personen').value.split(',').map(s => s.trim()).filter(Boolean);
  try {
    const { event } = await aufruf('POST', '', {
      titel: $('#titel').value, erster_tag: $('#erster').value, letzter_tag: $('#letzter').value,
      sprache: $('#sprache').value, personen });
    neu = event;
    await uebersicht();
    $('#neu')?.scrollIntoView({ block: 'nearest' });
  } catch (f) {
    if (f.status === 403) return abmelden(t('betreiber.anmelden.falsch'));
    fehler.textContent = f.message;
    fehler.hidden = false;
  }
}

async function loeschen(knopf) {
  if (!knopf.dataset.sicher) {  // zweiter Tipp, wie in der App
    knopf.dataset.sicher = '1';
    knopf.textContent = t('events.loeschen.sicher');
    return;
  }
  try {
    await aufruf('DELETE', '/' + knopf.dataset.loeschen);
    if (neu && String(neu.id) === knopf.dataset.loeschen) neu = null;
    melden(t('betreiber.geloescht'));
    await uebersicht();
  } catch (f) {
    if (f.status === 403) return abmelden(t('betreiber.anmelden.falsch'));
    melden(f.message);
  }
}

async function uebersicht(gerade = false) {
  try {
    const { events } = await aufruf('GET', '');
    if (gerade) try { localStorage.setItem(MERK, schluessel); } catch { /* dann beim nächsten Mal wieder anmelden */ }
    zeichnen(events);
  } catch (f) {
    if (f.status === 403) return abmelden(t('betreiber.anmelden.falsch'));
    if (gerade) anmelden(f.message); else melden(f.message);
  }
}

await texteLaden();
$('#name').textContent = t('name');
if (schluessel) uebersicht(); else anmelden();
