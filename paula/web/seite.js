// Gemeinsame Bausteine der kleinen Seiten ohne Event („Link erneut schicken“, Betreiber). Wie in app.js steht hier
// kein sichtbarer Wortlaut; alle Texte kommen aus dem Textkatalog (/web/texte/<sprache>, Schlüssel app.…).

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
  [, T] = await anfrage('/web/texte/' + sprache, { cache: 'no-cache' });
  document.documentElement.lang = sprache;
  document.title = t('name');
}

/** Link „Datenschutz“ unter der Karte der kleinen Seiten; ohne eingetragene Adresse der Instanz kommt keiner. */
export async function datenschutzLink() {
  try {
    const [antwort, adressen] = await anfrage('/api/datenschutz', { cache: 'no-cache' });
    const ziel = antwort.ok && adressen[sprache];
    if (!ziel) return;
    const a = document.createElement('a');
    a.className = 'datenschutz';
    a.href = ziel;
    a.target = '_blank';
    a.rel = 'noopener';
    a.textContent = t('datenschutz');
    $('#inhalt').after(a);
  } catch { /* ohne Antwort kein Link */ }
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

/** Jeder Abruf mit Zeitgrenze (Issue #73): nach `grenze` ms bricht er ab, auch wenn nur das Lesen des Inhalts hängt.
 *  Gelesen wird hier drin (`lesen`); der Wettlauf mit der Uhr beendet auch ein Lesen, das den Abbruch nicht bemerkt.
 *  Gibt `[antwort, daten]`; Zeitablauf wirft wie ein Netzfehler. */
const GRENZE_MS = 10000;
async function anfrage(pfad, optionen = {}, lesen = a => a.json(), grenze = GRENZE_MS) {
  const abbruch = new AbortController();
  let uhr;
  const ablauf = new Promise((_, nein) => {
    uhr = setTimeout(() => { nein(new Error('Zeitgrenze ' + pfad)); abbruch.abort(); }, grenze);
  });
  try {
    return await Promise.race([fetch(pfad, { ...optionen, signal: abbruch.signal }).then(async a => [a, await lesen(a)]), ablauf]);
  } finally { clearTimeout(uhr); }
}

/** Aufruf der Schnittstelle; Fehler kommen als Ausnahme mit dem Text des Dienstes (oder „keine Verbindung“). */
export async function api(methode, pfad, daten, koepfe = {}) {
  let antwort, inhalt;
  try {
    [antwort, inhalt] = await anfrage(pfad, {
      method: methode, cache: 'no-store',
      headers: { 'Content-Type': 'application/json', 'Accept-Language': sprache, ...koepfe },
      body: daten === undefined ? undefined : JSON.stringify(daten),
    }, a => a.json().catch(() => ({})));
  } catch { throw Object.assign(new Error(t('fehler.netz')), { netz: true }); }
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
  [, T] = await anfrage('/web/texte/' + sprache, { cache: 'no-cache' });
  document.documentElement.lang = sprache;
  document.title = t('info.titel');
  return sprache;
}
