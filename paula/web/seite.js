// Gemeinsame Bausteine der kleinen Seiten ohne Event („Link erneut schicken“, Betreiber). Wie in app.js steht hier
// kein sichtbarer Wortlaut; alle Texte kommen aus dem Textkatalog (/api/texte/<sprache>, Schlüssel app.…).

export const $ = s => document.querySelector(s);
export const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

let T = {};
export let sprache = 'de';
const fuellen = (text, angaben = {}) => text.replace(/\{(\w+)\}/g, (_, n) => angaben[n] ?? '');
export const t = (schluessel, angaben) => fuellen(T['app.' + schluessel] ?? '', angaben);
export const te = (schluessel, angaben) => esc(t(schluessel, angaben));

/** Sprache des Browsers (Deutsch oder Englisch), dann die Texte dazu. */
export async function texteLaden() {
  sprache = (navigator.languages || [navigator.language]).map(s => String(s).slice(0, 2).toLowerCase())
    .find(s => s === 'de' || s === 'en') || 'de';
  T = await (await fetch('/api/texte/' + sprache, { cache: 'no-cache' })).json();
  document.documentElement.lang = sprache;
  document.title = t('name');
}

/** Datum ohne Wochentag, im Format der Sprache. */
export const datum = iso => new Intl.DateTimeFormat(sprache, { day: 'numeric', month: 'short', year: 'numeric' })
  .format(new Date(iso + 'T12:00:00'));
export const zeitraum = (von, bis) => von === bis ? datum(von) : t('events.zeitraum.lang', { von: datum(von), bis: datum(bis) });

/** Kurze Meldung unten am Rand. */
export function melden(text) {
  const m = $('#meldung');
  m.textContent = text;
  try { m.hidePopover(); m.showPopover(); } catch { /* sehr alte Browser: keine Meldung */ }
  clearTimeout(melden.uhr);
  melden.uhr = setTimeout(() => { try { m.hidePopover(); } catch { /* schon zu */ } }, 5000);
}

/** Text in die Zwischenablage; der Knopf sagt kurz „Kopiert“. */
export async function kopieren(knopf, text) {
  try {
    await navigator.clipboard.writeText(text);
    knopf.textContent = t('events.link.kopiert');
    setTimeout(() => { knopf.textContent = t('events.link.kopieren'); }, 2500);
  } catch { melden(t('adresse.fehler')); }
}

/** Aufruf der Schnittstelle; Fehler kommen als Ausnahme mit dem Text des Dienstes (oder „keine Verbindung“). */
export async function api(methode, pfad, daten, koepfe = {}) {
  let antwort;
  try {
    antwort = await fetch(pfad, {
      method: methode, cache: 'no-store',
      headers: { 'Content-Type': 'application/json', 'Accept-Language': sprache, ...koepfe },
      body: daten === undefined ? undefined : JSON.stringify(daten),
    });
  } catch { throw Object.assign(new Error(t('fehler.netz')), { netz: true }); }
  const inhalt = await antwort.json().catch(() => ({}));
  if (!antwort.ok) throw Object.assign(new Error(inhalt.meldung || t('fehler.netz')), { status: antwort.status, code: inhalt.fehler });
  return inhalt;
}

/** Sprache aus der Adresse (`?sprache=de|en`), sonst die des Browsers (Deutsch, wenn keine passt); dann die Texte dazu.
 *  Für die Infoseite unter / (Issue #40); Titel des Tabs ist `app.info.titel`. Gibt die gewählte Sprache zurück. */
export async function texteLadenMitWahl() {
  const gewaehlt = new URLSearchParams(location.search).get('sprache');
  sprache = gewaehlt === 'de' || gewaehlt === 'en' ? gewaehlt
    : (navigator.languages || [navigator.language]).map(s => String(s).slice(0, 2).toLowerCase())
      .find(s => s === 'de' || s === 'en') || 'de';
  T = await (await fetch('/api/texte/' + sprache, { cache: 'no-cache' })).json();
  document.documentElement.lang = sprache;
  document.title = t('info.titel');
  return sprache;
}
