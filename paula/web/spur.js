// Paula plant: die Spur des Geräts (PWA-25, Issue #81). Das Gerät schreibt technische Ereignisse auf („Anfrage 12 s
// ohne Antwort“, „Fehler im Skript“, „ohne Netz“) und schickt sie von selbst an den eigenen Dienst
// (POST /api/geraetelog), damit Fehler und Hänger nicht unbemerkt bleiben. In der App ist davon nichts zu sehen.
//
// Nie aufgeschrieben, nie gesendet: Namen, Einträge, Notizen, Suchtexte, E-Mail-Adressen, Zugangs-Links. Das gilt
// schon hier, vor dem Schreiben: Adressen werden zur Ansicht gekürzt („/api/e/*/eintraege“), Fehlertexte von allem
// befreit, was Inhalt sein könnte (`kurz`), und es gibt nur Felder mit fester Form. Der Dienst prüft noch einmal.
//
// Die Spur darf die App nie stören: nichts wirft, nichts wartet, kein Netz heißt später nochmal. Sie liegt in
// localStorage (synchron, kann nicht hängen), 7 Tage und höchstens 1000 Zeilen. Vorbild: kotoba_line:client/src/trace.js.

const LOG = 'spur.log', GESENDET = 'spur.gesendet', GERAET = 'spur.geraet';
export const BEHALTEN_MS = 7 * 24 * 3600 * 1000;
export const HOECHSTENS = 1000;
const JE_ANFRAGE = 200, STAU_MS = [5000, 30000, 120000], SENDEN_ALLE_MS = 5 * 60 * 1000, SENDEN_GRENZE_MS = 5000;

// ---- Kürzen (spiegelt paula/geraetelog.py: ansicht, kurz) --------------------------------------------------------
/** Eine Adresse als Ansicht, ohne Schlüssel, Nummern und Suchangaben. */
export function ansicht(pfad) {
  const teile = String(pfad).split('?')[0].split('#')[0].split('/');
  const rein = s => s.replace(/[^A-Za-z0-9_.-]/g, '').slice(0, 20);
  if (teile[1] === 'api' && teile[2] === 'e') return ['/api/e/*', ...teile.slice(4, 5).map(rein)].join('/').replace(/\/$/, '');
  if (teile[1] === 'e') return '/e/*';
  if (['api', 'app', 'web'].includes(teile[1])) return teile.length > 2 ? teile.slice(0, 3).map(rein).join('/') : teile.join('/');
  return '?';
}
/** Ein Fehlertext ohne Anführungen, Adressen, Pfade, E-Mail-Adressen und lange Kennungen, höchstens `grenze` Zeichen. */
export function kurz(text, grenze = 80) {
  return String(text ?? '')
    .replace(/"[^"]*"|'[^']*'|`[^`]*`/g, '…').replace(/[a-z][a-z0-9+.-]*:\/\/\S*/gi, '…').replace(/\S*@\S*/g, '…')
    .replace(/(^|\s|\()\/\S*/g, '$1…').replace(/[A-Za-z0-9_-]{16,}/g, '…').split(/\s+/).filter(Boolean).join(' ').slice(0, grenze);
}
/** Von einem Fehler bleiben nur seine Art und eine bekannte Standardwendung des Browsers („Failed to fetch“); alles andere
 *  fällt weg, denn freier Text kann Inhalte enthalten und verrutschte Anführungszeichen machen Herausschneiden unsicher.
 *  Gleiche Liste wie `fehlertext` in paula/geraetelog.py. */
const KLASSE = /\b((?:[A-Z][A-Za-z]{0,30})?Error)\b/;
const BEKANNT = /[A-Za-z_$][\w$.]{0,40} is not (?:a function|defined|an object|iterable|a constructor)|Cannot (?:read|set) properties of (?:undefined|null)|Failed to fetch|Load failed|Script error|NetworkError when attempting to fetch resource|ResizeObserver loop[a-z ]{0,40}|Out of memory|Maximum call stack size exceeded|Zeitgrenze/;
export function fehlertext(f) {
  const t = `${f?.name ?? ''}: ${f?.message ?? ''}`.slice(0, 2000)
    .replace(/"[^"]*"|'[^']*'|`[^`]*`|“[^”]*”|‘[^’]*’/g, '').replace(/[a-z][a-z0-9+.-]*:\/\/\S*/gi, '').replace(/\S*@\S*/g, '').replace(/[A-Za-z0-9_-]{16,}/g, '');
  const k = KLASSE.exec(t), b = BEKANNT.exec(t);
  return [k?.[0], b?.[0]].filter(Boolean).join(': ').slice(0, 120) || (/^[A-Za-z]{1,30}$/.test(f?.name ?? '') ? f.name : 'Error');
}

// ---- Das Gerät: aufschreiben ---------------------------------------------------------------------------------
const speicher = () => { try { return localStorage; } catch { return undefined; } };
const lesen = (k, vorgabe) => { try { const r = speicher()?.getItem(k); return r == null ? vorgabe : JSON.parse(r); } catch { return vorgabe; } };
const schreiben = (k, w) => { try { speicher()?.setItem(k, JSON.stringify(w)); } catch { /* voll oder gesperrt: bleibt im Speicher */ } };

let zeilen, nummer, schmutzig, sendet, letzterVersuch = 0, letzteProbe = 0, wo = () => '';
function laden() {
  if (zeilen) return;
  const grenze = Date.now() - BEHALTEN_MS;
  zeilen = lesen(LOG, []).filter(z => z.t > grenze).slice(-HOECHSTENS);
  nummer = Math.max(zeilen.length ? zeilen[zeilen.length - 1].s : 0, lesen(GESENDET, 0));
}
function sichern() { schmutzig = undefined; if (zeilen) schreiben(LOG, zeilen); }
function geraet() {
  let id = lesen(GERAET, '');
  if (!/^[A-Za-z0-9-]{8,64}$/.test(id)) { id = crypto.randomUUID?.() ?? `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`; schreiben(GERAET, id); }
  return id;
}
/** Eine Zeile aufschreiben. Wirft nie und wartet nie. */
export function notieren(art, daten) {
  try {
    laden();
    const z = { s: ++nummer, t: Date.now(), k: art };
    if (daten && Object.keys(daten).length) z.d = daten;
    zeilen.push(z);
    if (zeilen.length > HOECHSTENS + 100) zeilen = zeilen.slice(-HOECHSTENS);
    schmutzig ??= setTimeout(sichern, 1000); // gebündelt; beim Verlassen sofort (unten)
  } catch { /* nie */ }
}

// ---- Senden --------------------------------------------------------------------------------------------------
/** Schickt, was der Dienst noch nicht hat. Wirft nie, blockiert nichts, versucht es bei Misserfolg später wieder. */
export function senden() {
  try {
    laden();
    const gesendet = lesen(GESENDET, 0), stapel = zeilen.filter(z => z.s > gesendet).slice(0, JE_ANFRAGE);
    if (sendet || !stapel.length || navigator.onLine === false || Date.now() - letzterVersuch < 10000) return;
    sichern();
    const abbruch = new AbortController(), uhr = setTimeout(() => abbruch.abort(), SENDEN_GRENZE_MS);
    sendet = fetch('/api/geraetelog', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: abbruch.signal, cache: 'no-store', keepalive: true,
      body: JSON.stringify({ geraet: geraet(), zeilen: stapel }),
    }).then(a => {
      // Angenommen oder endgültig abgelehnt (400, 413): nicht noch einmal schicken. Alles andere später.
      if (a.ok || a.status === 400 || a.status === 413) schreiben(GESENDET, stapel[stapel.length - 1].s);
      else letzterVersuch = Date.now();
    }).catch(() => { letzterVersuch = Date.now(); }).finally(() => { clearTimeout(uhr); sendet = undefined; });
  } catch { /* nie */ }
}

// ---- Anfragen und Hänger ---------------------------------------------------------------------------------------
const offene = new Map();
let offeneNr = 0;
const ergebnis = r => (typeof r === 'number' ? (r < 400 ? 'ok' : String(r)) : /^Zeitgrenze/.test(r?.message ?? '') ? 'zeit' : 'net');

/** Beginn einer Anfrage der App; gibt die Funktion zurück, die sie beendet (mit Status oder Fehler). */
export function angefangen(pfad) {
  try {
    const id = ++offeneNr, p = ansicht(pfad), seit = Date.now();
    offene.set(id, { p, seit, gemeldet: 0 });
    return r => {
      try {
        const o = offene.get(id);
        offene.delete(id);
        const ms = Date.now() - seit;
        // Die App fragt im Takt nach Neuem: Gelungenes und Schnelles nur als Stichprobe alle 5 min, alles andere immer.
        const erg = ergebnis(r), jetzt = Date.now();
        if (erg !== 'ok' || ms >= 3000 || jetzt - letzteProbe >= 300000) { notieren('req', { p, ms, r: erg }); if (erg === 'ok') letzteProbe = jetzt; }
        if (o?.gemeldet) notieren('unstuck', { w: kurz(wo(), 24), ms });
      } catch { /* nie */ }
    };
  } catch { return () => {}; }
}

function wacht() {
  if (document.visibilityState !== 'visible') return;
  const jetzt = Date.now(), w = kurz(wo(), 24);
  if (w !== wacht.zuletzt) { notieren('screen', { w }); wacht.zuletzt = w; }
  for (const o of offene.values()) {
    if (o.gemeldet < STAU_MS.length && jetzt - o.seit >= STAU_MS[o.gemeldet]) {
      o.gemeldet++;
      notieren('stuck', { w, ms: jetzt - o.seit, open: [...offene.values()].slice(0, 5).map(x => `${x.p} ${Math.round((jetzt - x.seit) / 100) / 10}s`), online: navigator.onLine });
    }
  }
}

/** Startet die Spur: Start, Rückkehr in die App, Netz, Fehler, Hänger. `ort` nennt die Ansicht in einem Wort. */
export function start({ ort, version }) {
  try {
    if (typeof window === 'undefined') return;
    wo = ort || wo;
    notieren('start', { v: kurz(version, 30) || undefined, online: navigator.onLine, standalone: matchMedia('(display-mode: standalone)').matches || navigator.standalone === true, sw: !!navigator.serviceWorker?.controller });
    addEventListener('online', () => { notieren('online'); setTimeout(senden, 2000); });
    addEventListener('offline', () => notieren('offline'));
    addEventListener('pagehide', sichern);
    document.addEventListener('visibilitychange', () => {
      notieren(document.visibilityState === 'visible' ? 'shown' : 'hidden', { online: navigator.onLine });
      if (document.visibilityState === 'hidden') { sichern(); senden(); }
    });
    addEventListener('error', e => notieren('error', { m: e.error ? fehlertext(e.error) : 'Script error', at: `${String(e.filename ?? '').split('?')[0].split('/').pop().replace(/[^\w.-]/g, '').slice(0, 30)}:${e.lineno ?? ''}` }));
    addEventListener('unhandledrejection', e => notieren('rejection', { m: fehlertext(e.reason) }));
    setInterval(() => { try { wacht(); } catch { /* nie */ } }, 1000);
    setInterval(senden, SENDEN_ALLE_MS);
    setTimeout(senden, 8000); // nach dem Start, nie vor dem Plan
  } catch { /* nie */ }
}
