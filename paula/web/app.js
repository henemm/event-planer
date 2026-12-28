// Paula plant: die Web-App eines Events. Sie spricht nur mit /api/e/<schlüssel> und zeigt nur Texte aus dem
// Textkatalog (/api/texte/<sprache>); hier im Code steht kein sichtbarer Wortlaut.

const SCHLUESSEL = decodeURIComponent(location.pathname.split('/')[2] || '');
const API = '/api/e/' + encodeURIComponent(SCHLUESSEL);
const EMOJIS = ['🎄', '🎁', '⭐', '🕯️', '🎉', '🎂', '🥂', '🍽️', '🍗', '🥗', '🥐', '🍪', '☕', '🛒', '🧹', '🚗', '🚆', '🚶', '🎲', '🎵', '📷', '🏠', '❤️', '❗',
  '🎈', '🎆', '🍰', '🍕', '🍝', '🥘', '🍷', '🍺', '🧃', '🧊', '🔥', '🏕️', '🏖️', '🏔️', '🚲', '✈️', '🚌', '🧳', '🛏️', '🧺', '🐕', '👶', '💶', '📞'];
const GRUPPEN = ['frueh', 'vormittag', 'nachmittag', 'abend', 'irgendwann'];
const DAUERN = [30, 60, 90, 120, 180, 240];
const SPRACHEN = ['de', 'en'];
const ABFRAGE_MS = 4000;

const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const zwei = n => String(n).padStart(2, '0');
const schmal = () => matchMedia('(max-width:639px)').matches;

// ---- Gedächtnis des Geräts -----------------------------------------------------------------------------------
const MERK = 'paula.' + SCHLUESSEL;
function gemerkt() {
  try { return JSON.parse(localStorage.getItem(MERK)) || {}; } catch { return {}; }
}
function merken(k = MERK) {
  try {
    localStorage.setItem(k, JSON.stringify({
      ich: st.ich, nurMeine: st.nurMeine, ohneErledigtes: st.ohneErledigtes, ohneVergangene: st.ohneVergangene }));
  } catch { /* Ohne Speicher fragt die App beim nächsten Öffnen erneut. */ }
}

/** Events, die dieses Gerät schon geöffnet hat (für „Event wechseln“): Link-Schlüssel, Titel, Zeitraum. */
const MERK_EVENTS = 'paula.events';
function gemerkteEvents() {
  try { const l = JSON.parse(localStorage.getItem(MERK_EVENTS)); return Array.isArray(l) ? l.filter(e => e && typeof e.s === 'string') : []; } catch { return []; }
}
function eventsMerken(liste) {
  try { localStorage.setItem(MERK_EVENTS, JSON.stringify(liste)); } catch { /* Ohne Speicher gibt es nichts zu wechseln. */ }
}
function eventMerken() {
  try { localStorage.setItem(MERK_ZULETZT, SCHLUESSEL); } catch { /* dann kennt die Infoseite das zuletzt geöffnete Event nicht */ }
  const e = plan.event, liste = gemerkteEvents().filter(x => x.s !== SCHLUESSEL);
  liste.push({ s: SCHLUESSEL, titel: e.titel, von: e.erster_tag, bis: e.letzter_tag, emoji: e.emoji || '' });
  eventsMerken(liste.sort((a, b) => (a.von < b.von ? -1 : a.von > b.von ? 1 : 0)));
}
function eventVergessen() {
  eventsMerken(gemerkteEvents().filter(x => x.s !== SCHLUESSEL));
  try {
    for (const k of [MERK, MERK_PLAN, MERK_OFFEN]) localStorage.removeItem(k);
    if (localStorage.getItem(MERK_ZULETZT) === SCHLUESSEL) localStorage.removeItem(MERK_ZULETZT);
  } catch { /* nichts zu vergessen */ }
}

/** Der Link ist ersetzt: Was dieses Gerät zum Event weiß, zieht auf den neuen Schlüssel um, samt vorgemerkter Haken.
 *  Wer die alte Adresse hier wieder öffnet (etwa die installierte App), landet über `paula.umzug.<alt>` beim neuen Link. */
function geraetUmziehen(neu, hatteEmail) {
  const haken = vorgemerkt(); // erst jetzt: Während der Anfrage kann noch abgehakt worden sein
  eventsMerken(gemerkteEvents().map(x => (x.s === SCHLUESSEL ? { ...x, s: neu } : x)));
  try { if (localStorage.getItem(MERK_ZULETZT) === SCHLUESSEL) localStorage.setItem(MERK_ZULETZT, neu); } catch { /* siehe unten */ }
  eventVergessen();
  merken('paula.' + neu);
  try {
    if (Object.keys(haken).length) localStorage.setItem('paula.offen.' + neu, JSON.stringify(haken));
    localStorage.setItem(UMZUG + SCHLUESSEL, neu);
    localStorage.setItem('paula.plan.' + neu, JSON.stringify({ ...plan, event: { ...plan.event, schluessel: neu } }));
  } catch { /* Ohne Speicher fragt der neue Link „Wer bist du?“. */ }
  try {
    sessionStorage.setItem('paula.ersetzt', neu);
    if (hatteEmail) sessionStorage.setItem('paula.ersetzt.email', '1');
  } catch { /* dann ohne das Fenster „Der Link ist ersetzt“ */ }
}
const UMZUG = 'paula.umzug.';
const umgezogen = (() => { try { return localStorage.getItem(UMZUG + SCHLUESSEL); } catch { return null; } })();

// Die installierte App bleibt im Event ihrer Adresse; das zuletzt geöffnete braucht die Infoseite („Zu deinen Events“).
const MERK_ZULETZT = 'paula.zuletzt';
const alsApp = matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
if (alsApp) document.documentElement.classList.add('als-app');   // app.css: kein Überrollen der Seite als App
// ---- Höhe als App auf dem iPhone (Issue #27; übernommen von Frieda, Rechenregel wie bei Kotoba) -----------------
// Nach dem Schließen der Tastatur bleibt die Höhe des Fensters dort manchmal auf dem Stand mit Tastatur stehen: Alles
// Untere schwebt dann mitten im Bild. Gemessen wird die Unterkante eines unsichtbaren festen Ankers, gemerkt die
// größte je Breite (die Breite trennt Hoch- und Querformat); der Fehlbetrag steht in --hoehe-fehlt, und Plus-Knopf,
// Meldung und Hinweise rücken um ihn nach unten. Ein zu kleiner Messwert schadet nicht (das Maximum übergeht ihn),
// 0 ist keine Messung. Mit einem Eingabefeld im Fokus ist die Tastatur wirklich offen: dann 0.
// Nur iPhone: Wo ein Fenster bei gleicher Breite niedriger werden darf (Computer, iPad mit Fenstern, Android im
// geteilten Bild), hielte die Abhilfe das für den Fehler. Kein 100lvh wie bei Kotoba: Paulas Statusleiste ist
// „default“, und ob lvh dann den sichtbaren Bereich meldet, ist ohne Gerät nicht belegt.
if (navigator.standalone === true && /iPhone|iPod/.test(navigator.userAgent)) {
  const anker = document.createElement('div'), hoechste = new Map();   // Breite in px -> größte gesehene Unterkante
  anker.setAttribute('aria-hidden', 'true');
  anker.setAttribute('data-hoehe-anker', '');
  anker.style.cssText = 'position:fixed;left:0;bottom:0;width:1px;height:0;visibility:hidden;pointer-events:none';
  document.body.append(anker);
  const tippt = () => {
    const e = document.activeElement;
    return !!e && (e.isContentEditable || e.matches('textarea, select, input:not([type=checkbox],[type=radio],[type=button],[type=submit],[type=reset],[type=range],[type=color],[type=file])'));
  };
  const messen = () => {
    const breite = innerWidth, unten = anker.getBoundingClientRect().bottom;
    if (!breite || !unten) return;   // im Hintergrund kann 0 kommen, das ist keine Messung
    const max = Math.max(hoechste.get(breite) || 0, unten);
    hoechste.set(breite, max);
    const fehlt = tippt() ? 0 : max - unten;
    document.documentElement.style.setProperty('--hoehe-fehlt', (fehlt > 1 ? fehlt : 0) + 'px');
  };
  messen();
  for (const ev of ['resize', 'orientationchange', 'pageshow', 'focusin']) addEventListener(ev, messen);
  // Beim Verlassen eines Felds erst messen, wenn der Fokus angekommen ist und die Tastatur zu
  addEventListener('focusout', () => { setTimeout(messen, 50); setTimeout(messen, 400); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) messen(); });
  window.visualViewport?.addEventListener('resize', messen);
}

// ---- Ohne Netz -----------------------------------------------------------------------------------------------
// Der zuletzt geladene Plan liegt auf dem Gerät. Haken (Einträge und Unterpunkte) merkt sich die App zuerst und
// trägt sie dann beim Dienst nach; gelingt das nicht, bleiben sie vorgemerkt, bis das Netz zurück ist.
const MERK_PLAN = 'paula.plan.' + SCHLUESSEL, MERK_OFFEN = 'paula.offen.' + SCHLUESSEL;
// Verbindung (Issue #74): 'da', 'ohne' (kein Netz, Zeitgrenze) oder 'gestoert' (der Dienst antwortet mit Status ≥ 500).
let netz = 'da';
// Die abgelegte App bittet den Browser einmal je Start, ihre Daten nicht zu verdrängen; Antwort und Fehler sind egal.
// Im Browser-Tab nicht: Firefox fragt dort mit einem Dialog nach.
try { if (alsApp) navigator.storage?.persist?.()?.catch?.(() => {}); } catch { /* der Browser will nicht: wie bisher */ }
// Der Vorrat trägt seinen Abrufzeitpunkt und wird in einem Zug ersetzt (ganz oder gar nicht); älter als 30 Tage gilt er nicht mehr.
const VORRAT_ALTER_MS = 30 * 86400000, STAND_SCHREIBEN_MS = 60000;
let planZeit = null, planGeschrieben = 0; // Abrufzeitpunkt des gezeigten Plans (null: unbekannt) und letztes Schreiben
function planMerken(zeit = new Date()) {
  planZeit = zeit;
  planGeschrieben = Date.now();
  try { localStorage.setItem(MERK_PLAN, JSON.stringify({ v: 2, abgerufen: zeit.toISOString(), plan })); } catch { /* voller Speicher: dann ohne Vorrat */ }
}
function gemerkterPlan() {
  try {
    const roh = JSON.parse(localStorage.getItem(MERK_PLAN)), huelle = !!roh && roh.v === 2, p = huelle ? roh.plan : roh;
    if (!(p && p.event && Array.isArray(p.eintraege))) return null;
    const zeit = huelle ? new Date(roh.abgerufen) : null;
    if (zeit && !(Date.now() - zeit < VORRAT_ALTER_MS)) { localStorage.removeItem(MERK_PLAN); return null; }
    planZeit = zeit; // ohne Hülle (alter Stand): unbekannt
    return p;
  } catch { return null; }
}
/** „So., 27.12., 14:05“ in Ortszeit und Sprache der App. */
const standText = zeit => new Intl.DateTimeFormat(sprache, { weekday: 'short', day: 'numeric', month: 'numeric', hour: 'numeric', minute: '2-digit' }).format(zeit);
/** Wo die Haken liegen: Hat ein anderer Tab dieses Geräts den Link schon ersetzt, gehören sie zum neuen Schlüssel. */
function offenOrt() {
  let s = SCHLUESSEL;
  for (let n; (n = localStorage.getItem(UMZUG + s));) s = n;
  return 'paula.offen.' + s;
}
/** Vorgemerkte Haken: {'e<Eintrag>': true, 'u<Eintrag>.<Unterpunkt>': false}; je Ding gilt der letzte Wunsch. */
function vorgemerkt() {
  try { return JSON.parse(localStorage.getItem(offenOrt())) || {}; } catch { return {}; }
}
function vormerken(k, wert) {
  const v = vorgemerkt();
  if (wert === undefined) delete v[k]; else v[k] = wert;
  try { localStorage.setItem(offenOrt(), JSON.stringify(v)); } catch { /* dann gilt der Haken nur, wenn er gleich ankommt */ }
}
/** Vorgemerkte Haken über den Plan legen, damit sie sichtbar bleiben, bis der Dienst sie kennt. */
function ueberlagern() {
  for (const [k, wert] of Object.entries(vorgemerkt())) {
    const [nr, punkt] = k.slice(1).split('.').map(Number), e = eintrag(nr);
    if (!e) continue;
    if (k[0] === 'e') e.erledigt = wert;
    else { const u = e.unterpunkte.find(x => x.id === punkt); if (u) u.erledigt = wert; }
  }
}
function netzZeigen(zustand = netz) {
  netz = zustand;
  const z = $('#netz');
  z.lastElementChild.textContent = t(netz === 'gestoert' ? 'netz.gestoert' : 'netz.ohne');
  z.hidden = netz === 'da';
  const stand = $('#stand'); // Daten vom Gerät tragen ihren Stand (PWA-16)
  stand.hidden = netz === 'da' || !planZeit;
  if (!stand.hidden) stand.textContent = t('stand', { wann: standText(planZeit) });
}
let traegtNach = null; // der laufende Durchgang: Wer dazukommt, wartet auf ihn
function nachtragen() {
  return traegtNach ??= vorgemerktesSenden().finally(() => { traegtNach = null; });
}
async function vorgemerktesSenden() {
  for (;;) {
    if (wechselt) return; // nichts mehr an die alte Adresse: Die Haken ziehen mit um
    const [k, wert] = Object.entries(vorgemerkt())[0] || [];
    if (!k) break;
    const [nr, punkt] = k.slice(1).split('.');
    try {
      await api('PATCH', '/eintraege/' + nr + (k[0] === 'u' ? '/unterpunkte/' + punkt : ''), { erledigt: wert }, true);
    } catch (f) {
      if (!f.status || f.status >= 500) return; // kein Netz oder Dienst gestört: später noch einmal
      // 404: Gilt der ganze Link nicht mehr (ersetzt), bleibt der Haken vorgemerkt; das zeigt die Abfrage des Plans.
      if (f.status === 404) { try { await laden({ still: true }); } catch { return; } }
      if (wechselt) return;
      // Den Eintrag gibt es nicht mehr: Der Haken entfällt.
    }
    if (vorgemerkt()[k] === wert) vormerken(k);
  }
  await laden({ still: true }).catch(() => {});
}

const alt = gemerkt();
const st = {
  ich: Number.isInteger(alt.ich) ? alt.ich : null,
  ansicht: schmal() ? 'tag' : 'zeitraum',
  tag: null, // gezeigter Tag der Tag-Ansicht: Datum oder 'bald'
  nurMeine: !!alt.nurMeine, ohneErledigtes: !!alt.ohneErledigtes, ohneVergangene: alt.ohneVergangene !== false,
};
let plan = null; // Antwort von GET /api/e/<schlüssel>
let sprache = null;
let T = {}; // Textkatalog der Sprache
let offen = null; // geöffneter Dialog: {art: 'lesen'|'bearbeiten'|'filter'|'wer'|'einstellungen'|…, id}
let zieht = null; // Nummer der Karte, die gerade gezogen wird
let zeichnenOffen = false; // während des Ziehens eingetroffene Änderungen werden danach gezeichnet
let ersteZeichnung = true;
let gedrueckt = false; // ein Finger oder die Maustaste liegt gerade auf dem Plan
const abgehakt = new Map(); // eben abgehakt, noch in der Bedenkzeit: Eintrag -> Zeitpunkt des Tipps
let klappt = false; // abgehakte Karten klappen gerade zu
let wechselt = false; // die Seite geht gleich zu einer anderen Adresse oder lädt neu: keine Abfragen, nichts mehr merken
let mindestStand = 0; // Stand nach der letzten eigenen Änderung; ältere Antworten des Dienstes gelten nicht mehr

// ---- Texte und Formate ---------------------------------------------------------------------------------------
const fuellen = (text, angaben = {}) => text.replace(/\{(\w+)\}/g, (_, n) => angaben[n] ?? '');
const t = (schluessel, angaben) => fuellen(T['app.' + schluessel] ?? '', angaben);
const te = (schluessel, angaben) => esc(t(schluessel, angaben));

async function texteLaden(neu) {
  const vorher = sprache;
  [, T] = await anfrage('/api/texte/' + encodeURIComponent(neu), { cache: 'no-cache' });
  sprache = neu;
  document.documentElement.lang = neu;
  // Echter Sprachwechsel (nicht das erste Laden): Die Hinweise unten und der Block in den Einstellungen ziehen mit (Issue #35).
  if (vorher && vorher !== neu) { neueVersionZeigen(); versionBlock(); }
}

const datum = iso => new Date(iso + 'T12:00:00');
const heute = () => { const d = new Date(); return `${d.getFullYear()}-${zwei(d.getMonth() + 1)}-${zwei(d.getDate())}`; };
const teil = (iso, wahl) => new Intl.DateTimeFormat(sprache, wahl).format(datum(iso));
const tagAngaben = iso => ({
  wt: teil(iso, { weekday: 'short' }).replace('.', ''), wochentag: teil(iso, { weekday: 'long' }),
  tag: datum(iso).getDate(), monat: teil(iso, { month: 'long' }), monatszahl: datum(iso).getMonth() + 1,
});
const dKurz = iso => t('datum.kurz', tagAngaben(iso));
const dLang = iso => t('datum.lang', tagAngaben(iso));
const dZahl = iso => t('datum.zahl', tagAngaben(iso));
const dauer = m => (m < 60 || m % 30)
  ? t('dauer.min', { n: m })
  : t('dauer.std', { n: new Intl.NumberFormat(sprache).format(m / 60) });
const minuten = uhr => +uhr.slice(0, 2) * 60 + +uhr.slice(3);
const ende = z => { const e = minuten(z.beginn) + z.dauer; return `${zwei(Math.floor(e / 60) % 24)}:${zwei(e % 60)}`; };

// ---- Daten ---------------------------------------------------------------------------------------------------
const kid = tag => tag ?? 'bald';
const vonKid = k => (k === 'bald' ? null : k);
const person = id => plan.personen.find(p => p.id === id);
const ichPerson = () => person(st.ich);
const art = e => plan.arten.find(a => a.id === e.art);
const eintrag = id => plan.eintraege.find(e => e.id === id);
const emoji = e => e.emoji || art(e)?.emoji || '';
const fest = e => e.zeit?.art === 'uhrzeit';
const istVergangen = tag => tag !== null && tag < heute();
const meins = e => e.alle || e.zustaendig.includes(st.ich);
const zuSpaet = e => e.frist && !e.erledigt && e.frist < heute();
const alleTage = () => [null, ...plan.event.tage];
const tage = () => alleTage().filter(d => !(st.ohneVergangene && istVergangen(d)));
const liste = tag => plan.eintraege.filter(e => e.tag === tag && (!st.nurMeine || meins(e)) && (!st.ohneErledigtes || !e.erledigt || abgehakt.has(e.id)));

function melden(text) {
  const m = $('#meldung');
  if (!text) return;
  m.textContent = text;
  try { m.hidePopover(); m.showPopover(); } catch { /* sehr alte Browser: keine Meldung */ }
  clearTimeout(melden.uhr);
  melden.uhr = setTimeout(() => { try { m.hidePopover(); } catch { /* schon zu */ } }, 5000);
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

async function api(methode, pfad = '', daten, still = false) {
  const kopf = { 'Accept-Language': sprache || navigator.language || 'de' };
  if (st.ich) kopf['X-Paula-Person'] = String(st.ich);
  if (daten !== undefined) kopf['Content-Type'] = 'application/json';
  let antwort, inhalt;
  try {
    [antwort, inhalt] = await anfrage(API + pfad, { method: methode, headers: kopf, cache: 'no-store', body: daten === undefined ? undefined : JSON.stringify(daten) },
      a => (a.status === 304 ? null : a.json().catch(() => ({}))));
  } catch (f) {
    netzZeigen('ohne');
    if (!still) melden(t(plan ? 'netz.nur_haken' : 'fehler.netz'));
    throw f;
  }
  // Wieder da erst nach einer echten Antwort des Dienstes, und nur, wenn das Gerät nicht selbst „offline“ meldet.
  if (antwort.status >= 500) netzZeigen('gestoert');
  else if (netz !== 'da' && navigator.onLine !== false) netzZeigen('da');
  if (antwort.status === 304) return null;
  if (!antwort.ok) {
    if (!still) melden(inhalt.meldung || t(antwort.status >= 500 ? 'fehler.gestoert' : 'fehler.netz'));
    throw Object.assign(new Error(inhalt.fehler || 'fehler'), { status: antwort.status, meldung: inhalt.meldung });
  }
  if (methode !== 'GET' && Number.isInteger(inhalt.stand)) mindestStand = Math.max(mindestStand, inhalt.stand);
  return inhalt;
}

/** Plan holen; mit bekanntem Stand fragt die App nur, ob es Neues gibt (`?seit=`). */
async function laden({ ganz = false, still = false } = {}) {
  let neu;
  try {
    neu = await api('GET', plan && !ganz ? '?seit=' + plan.stand : '', undefined, still);
  } catch (f) {
    // Der Link gilt nicht mehr (ersetzt oder Event gelöscht): einmal neu laden; der Start räumt auf und zeigt die Meldung.
    if (f.status === 404 && plan && !wechselt) { wechselt = true; location.reload(); }
    throw f;
  }
  if (!neu && plan && !wechselt && Date.now() - planGeschrieben > STAND_SCHREIBEN_MS) planMerken(); // nichts Neues: der Plan ist trotzdem aktuell
  if (!neu || wechselt) return false;
  // Eine Antwort, die vor der letzten eigenen Änderung losgeschickt wurde, würde sie kurz zurücknehmen.
  if (plan && neu.stand < Math.max(mindestStand, plan.stand)) return false;
  plan = neu;
  planMerken();
  ueberlagern();
  eventMerken();
  if (st.ich && !ichPerson()) { st.ich = null; merken(); }
  const soll = ichPerson()?.sprache || plan.event.sprache;
  if (soll !== sprache) await texteLaden(soll);
  zeichnen();
  nachziehen();
  return true;
}

/** Eine Änderung senden und danach den Plan frisch holen. */
async function aendern(methode, pfad, daten) {
  try {
    return await api(methode, pfad, daten);
  } finally {
    await laden({ still: true }).catch(() => {});
  }
}

async function abhaken(id) {
  const e = eintrag(id);
  if (!e) return;
  e.erledigt = !e.erledigt; // sofort zeigen und vormerken; der Dienst bestätigt, sobald er erreichbar ist
  vormerken('e' + id, e.erledigt);
  if (e.erledigt) abgehakt.set(id, uhrzeit()); else abgehakt.delete(id);
  fristStarten();
  zeichnen(); nachziehen();
  await nachtragen();
}

// Bedenkzeit nach dem Abhaken (Issue #68): Gespeichert ist der Haken sofort, nur das Verschwinden wartet. Bis dahin
// nimmt ein zweiter Tipp ihn zurück. Jeder weitere Tipp startet die Frist für alle neu, damit beim schnellen Abhaken
// nichts unter dem Finger verrutscht.
const BEDENKZEIT_MS = 4000, ZUKLAPPEN_MS = 320;
const uhrzeit = () => document.timeline.currentTime;
const imWarten = e => e.erledigt && abgehakt.has(e.id);
const bewegt = e => (imWarten(e) ? ' frisch' : '');
/** Alter der Bewegung: Neuzeichnen ersetzt das ganze HTML, sie läuft dann weiter statt von vorn. Der Wert kommt über
 *  das Skript, weil die Sicherheitsregeln der Seite `style` im HTML nicht zulassen. */
function bewegungFortsetzen() {
  for (const k of document.querySelectorAll('.frisch')) {
    const seit = abgehakt.get(+(k.dataset.id ?? offen?.id));
    if (seit !== undefined) k.style.setProperty('--seit', Math.round(seit - uhrzeit()) + 'ms');
  }
}
function fristStarten(ms = BEDENKZEIT_MS) {
  clearTimeout(fristStarten.uhr);
  klappt = false; // ein Tipp während des Zuklappens: gleich fertig zeichnen
  if (abgehakt.size) fristStarten.uhr = setTimeout(fristEnde, ms);
}
function fristEnde() {
  if (gedrueckt || zieht) { fristStarten(300); return; }
  const gehen = new Set([...document.querySelectorAll('.card.halt, .duehint.done')].map(k => k.closest('.arow') ?? k));
  abgehakt.clear();
  if (!gehen.size) return;
  // Eine Gruppe, aus der alles geht, nimmt ihre Überschrift mit.
  for (const g of document.querySelectorAll('.grp')) {
    let k = g.nextElementSibling;
    while (gehen.has(k)) k = k.nextElementSibling;
    if (!k?.matches('.card, .arow')) gehen.add(g);
  }
  if (matchMedia('(prefers-reduced-motion:reduce)').matches) { zeichnen(); return; }
  klappt = true;
  for (const k of gehen) {
    k.style.overflow = 'hidden';
    const { paddingTop, paddingBottom } = getComputedStyle(k);
    k.animate([{ height: k.offsetHeight + 'px', minHeight: 0, paddingTop, paddingBottom, marginBottom: 0, opacity: 1 },
      { opacity: 0, offset: 0.6 },
      { height: 0, minHeight: 0, paddingTop: 0, paddingBottom: 0, marginBottom: '-7px', opacity: 0 }],
    { duration: ZUKLAPPEN_MS, easing: 'cubic-bezier(.3,0,.2,1)', fill: 'forwards' });
  }
  fristStarten.uhr = setTimeout(() => { klappt = false; zeichnen(); }, ZUKLAPPEN_MS);
}

// ---- Bausteine -----------------------------------------------------------------------------------------------
const svg = d => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const HAKEN = '<svg viewBox="0 0 14 14" fill="none" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 7.4l2.600 2.600L11 4.400"/></svg>';
const FAHNE = '<path d="M5 20V4M5 5h12l-2.500 4 2.500 4H5"/>';
const KASTEN = '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M8 12.500l3 3 5-6"/>';
/** Symbol des Events (#60): das Emoji, ohne Wahl der Paula-Haken (wie in index.html). */
const marke = emoji => emoji ? `<span class="mark" aria-hidden="true">${esc(emoji)}</span>`
  : '<svg class="mark" viewBox="0 0 56 56" aria-hidden="true"><rect x="4" y="4" width="48" height="48" rx="14" fill="var(--accent)"/><rect x="15" y="14" width="26" height="5" rx="2.5" fill="var(--on-accent)" opacity=".55"/><path d="M17 33l7 7 15-15" fill="none" stroke="var(--on-accent)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
/** Symbol für den Startbildschirm am iPhone: 180 x 180 Pixel, randlos auf Paulas Grün (iOS rundet selbst). */
function symbolBild(emoji) {
  const c = document.createElement('canvas'), g = c.getContext('2d');
  c.width = c.height = 180;
  g.fillStyle = '#1F6F5B'; g.fillRect(0, 0, 180, 180);
  g.font = '104px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif';
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(emoji, 90, 96);
  return c.toDataURL('image/png');
}
/** Tab, Startbildschirm und Kopfzeile folgen dem Emoji; gesetzt wird nur, wenn es sich geändert hat. Der Zusatz `v`
 *  ändert die Adresse, damit kein Zwischenspeicher das alte Bild hält. */
let gesetztesSymbol;
function symbolSetzen(emoji = '') {
  if (emoji === gesetztesSymbol) return;
  gesetztesSymbol = emoji;
  const zusatz = [...emoji].map(z => z.codePointAt(0).toString(16)).join('-');
  $('link[rel="icon"]').setAttribute('href', emoji ? '?symbol&v=' + zusatz : '?symbol');
  $('link[rel="apple-touch-icon"]').setAttribute('href', emoji ? symbolBild(emoji) : '/app/symbol-apple-180.png');
  $('.top .mark').outerHTML = marke(emoji);
  const knopf = $('#ev-em');   // offenes Fenster „Titel und Zeitraum“: nur das Feld nachführen, Eingaben bleiben
  if (knopf) knopf.innerHTML = marke(emoji);
}

const BILD = {
  zeit: '<circle cx="12" cy="12" r="8.500"/><path d="M12 7.500V12l3 2"/>',
  wer: '<circle cx="12" cy="8.500" r="3.500"/><path d="M5 20c.600-3.500 3.400-5.500 7-5.500s6.400 2 7 5.500"/>',
  ort: '<path d="M12 21s6-5.500 6-10.500a6 6 0 10-12 0C6 15.500 12 21 12 21z"/><circle cx="12" cy="10.500" r="2"/>',
  notiz: '<path d="M5 7h14M5 12h14M5 17h9"/>', punkte: KASTEN,
  feld: '<path d="M4 12.500V5.500A1.500 1.500 0 015.500 4h7l7.500 7.500-8.500 8.500z"/><circle cx="8.500" cy="8.500" r="1.200"/>',
  filter: '<path d="M4 6.500h16M7 12h10M10 17.500h4"/>',
  kalender: '<rect x="3.500" y="5" width="17" height="15" rx="3"/><path d="M3.500 10h17M8 3v4M16 3v4"/>',
  claude: '<path d="M4 6.500A2.500 2.500 0 016.500 4h11A2.500 2.500 0 0120 6.500v7a2.500 2.500 0 01-2.500 2.500H11l-4.500 4v-4A2.500 2.500 0 014 13.500z"/>',
  wasneu: '<path d="M11 4l1.900 5.100L18 11l-5.100 1.900L11 18l-1.900-5.100L4 11l5.100-1.900zM18.500 15.500v5M16 18h5"/>',
  erinnerungen: '<path d="M6 16V11a6 6 0 0112 0v5l1.500 2h-15zM10 20.500h4"/>',
  installieren: '<rect x="6.500" y="3" width="11" height="18" rx="2.500"/><path d="M12 8v6M9.500 11.500L12 14l2.500-2.500"/>',
  personen: '<circle cx="9" cy="9" r="3"/><circle cx="16.500" cy="10" r="2.300"/><path d="M3.500 19c.500-3 2.700-4.500 5.500-4.500s5 1.500 5.500 4.500M15.500 14.600c2.500 0 4.300 1.300 5 3.900"/>',
  arten: '<rect x="4" y="4" width="7" height="7" rx="2"/><rect x="13" y="4" width="7" height="7" rx="2"/><rect x="4" y="13" width="7" height="7" rx="2"/><rect x="13" y="13" width="7" height="7" rx="2"/>',
  felder: '<path d="M4 12.500V5.500A1.500 1.500 0 015.500 4h7l7.500 7.500-8.500 8.500z"/><circle cx="8.500" cy="8.500" r="1.200"/>',
  sprache: '<circle cx="12" cy="12" r="8.500"/><path d="M3.500 12h17M12 3.500c3 3 3 14 0 17M12 3.500c-3 3-3 14 0 17"/>',
  titel: '<path d="M4 20l1-4.500L16.500 4l3.500 3.500L8.500 19z"/><path d="M14 6.500l3.500 3.500"/>',
  wechseln: '<path d="M4 8.500h14M14.500 5l3.500 3.500-3.500 3.500M20 15.500H6M9.500 12L6 15.500 9.500 19"/>',
  neu: '<circle cx="12" cy="12" r="8.500"/><path d="M12 8v8M8 12h8"/>',
  link: '<path d="M10 14a4 4 0 005.700 0l3-3a4 4 0 00-5.700-5.700l-1.200 1.200M14 10a4 4 0 00-5.700 0l-3 3a4 4 0 005.700 5.700l1.200-1.200"/>',
  kopieren: '<rect x="8.500" y="8.500" width="11.500" height="11.500" rx="2.500"/><path d="M15.500 8.500v-2A2.500 2.500 0 0013 4H6.500A2.500 2.500 0 004 6.500V13a2.500 2.500 0 002.500 2.500h2"/>',
  loeschen: '<path d="M4.500 7h15M10 7V4.500h4V7M6.500 7l1 13h9l1-13M10.500 11v5.500M13.500 11v5.500"/>',
};
// ---- Personen-Kreise ------------------------------------------------------------------------------------------
// Jede Person hat eine feste Farbe (vom Dienst; nur über die Klassen f0 bis f7, wegen der strengen CSP) und ein Kürzel, das die App aus den Namen
// des Events rechnet: ein Zeichen, wenn kein anderer Name im Event so beginnt; sonst das erste Zeichen und das erste
// spätere Zeichen des Namens, dessen Paar in der Gruppe noch frei ist, zuletzt aus der Ausweichreihe (2–9, a–z).
// Wer früher dazukam, ist früher dran (Reihenfolge des Plans). Ein eigenes Emoji steht statt des Kürzels im Kreis.
const AUSWEICH = [...'23456789abcdefghijklmnopqrstuvwxyz'];
const gross = c => { const g = c.toUpperCase(); return [...g].length === 1 ? g : c; };
function kuerzelRechnen(personen) {
  const karte = new Map(), gruppen = new Map();
  for (const p of personen) {
    const k = ([...p.name][0] ?? '').toLowerCase();
    gruppen.set(k, [...(gruppen.get(k) ?? []), p]);
  }
  for (const gruppe of gruppen.values()) {
    const vergeben = new Set();
    for (const p of gruppe) {
      const [erstes = '', ...rest] = [...p.name];
      if (gruppe.length === 1) { karte.set(p.id, gross(erstes)); continue; }
      const frei = c => !vergeben.has(c.toLowerCase());
      const zweites = rest.filter(c => /[\p{L}\p{N}]/u.test(c)).find(frei) ?? AUSWEICH.find(frei) ?? 'z';
      vergeben.add(zweites.toLowerCase());
      karte.set(p.id, gross(erstes) + zweites.toLowerCase());
    }
  }
  return karte;
}
let kuerzelStand = '', kuerzelKarte = new Map();
/** Kürzel einer Person; neu gerechnet, sobald sich die Personen des Plans ändern. */
function kuerzel(id) {
  const stand = JSON.stringify(plan.personen.map(p => [p.id, p.name]));
  if (stand !== kuerzelStand) { kuerzelStand = stand; kuerzelKarte = kuerzelRechnen(plan.personen); }
  return kuerzelKarte.get(id) ?? '';
}
/** Kreis einer Person. Allein stehend trägt er ihren Namen für Vorleseprogramme; `stumm`, wo der Name daneben steht. */
function kreis(id, { stumm = false, gross: gr = false } = {}) {
  const p = person(id);
  if (!p) return '';
  const k = kuerzel(id), klassen = ['av', 'f' + ((p.farbe ?? 0) % 8)];
  if (p.emoji) klassen.push('bild'); else if ([...k].length > 1) klassen.push('zw');
  if (gr) klassen.push('gross');
  if (id === st.ich) klassen.push('me-av');
  const name = stumm ? 'aria-hidden="true"' : `role="img" aria-label="${esc(p.name)}" title="${esc(p.name)}"`;
  return `<span class="${klassen.join(' ')}" ${name}>${esc(p.emoji || k)}</span>`;
}

function ring(tag) {
  const alle = plan.eintraege.filter(e => e.tag === tag), fertig = alle.filter(e => e.erledigt).length, n = alle.length;
  return `<span class="prog" title="${te('fortschritt', { fertig, alle: n })}"><svg class="ring" viewBox="0 0 24 24" aria-hidden="true"><circle class="rt" cx="12" cy="12" r="9"/><circle class="rv" cx="12" cy="12" r="9" stroke-dasharray="${n ? 56.55 * fertig / n : 0} 56.55" transform="rotate(-90 12 12)"/></svg>${fertig}/${n}</span>`;
}

/** Frist-Hinweise: offene Einträge aus „Möglichst bald“, deren Frist an diesem Tag abläuft. */
function hinweise(tag) {
  if (tag === null) return '';
  return plan.eintraege.filter(e => e.tag === null && (!e.erledigt || abgehakt.has(e.id)) && e.frist === tag && (!st.nurMeine || meins(e)))
    .map(e => `<button class="duehint${e.erledigt ? ' done' : ''}" data-hint="${e.id}">${svg(FAHNE)}<span>${te(tag === heute() ? 'frist.heute' : 'frist.tag')} <b>${esc(emoji(e))} ${esc(e.titel)}</b></span></button>`).join('');
}

function karte(e, breit) {
  const fertig = e.unterpunkte.filter(u => u.erledigt).length;
  const wer = e.alle ? `<span class="all">${te('alle')}</span>` : e.zustaendig.length ? `<span class="who">${e.zustaendig.map(p => kreis(p)).join('')}</span>` : '';
  const zusatz = plan.felder.filter(f => e.zusatz[f.id] && (breit || f.auf_karte))
    .map(f => `<span>${esc(f.bezeichnung)} ${esc(e.zusatz[f.id])}</span>`).join('');
  const fuss = wer + (e.unterpunkte.length ? `<span class="cnt">${svg(KASTEN)}${fertig}/${e.unterpunkte.length}</span>` : '') + zusatz;
  const zeit = e.tag === null
    ? (e.frist ? `<span class="tm${zuSpaet(e) ? ' late' : ' soft'}">${te('frist.bis', { datum: dZahl(e.frist) })}</span>` : '')
    : (!breit && fest(e) ? `<span class="tm">${e.zeit.beginn} · ${esc(dauer(e.zeit.dauer))}</span>` : '');
  // Haken und Inhalt sind zwei Knöpfe nebeneinander; der Inhalt heißt für Screenreader so, wie er dasteht.
  // In der Bedenkzeit behält eine Karte, die danach verschwindet, ihre Höhe (halt).
  const halt = st.ohneErledigtes && imWarten(e), kurz = e.erledigt && !halt;
  return `<div class="card${e.erledigt ? ' done' : ''}${halt ? ' halt' : ''}${bewegt(e)}" data-id="${e.id}"${breit || schmal() ? '' : ' draggable="true"'}>
    <button class="chk" type="button" aria-pressed="${e.erledigt}" aria-label="${te('erledigt.titel', { titel: e.titel })}">${HAKEN}</button>
    <button class="cb" type="button">${kurz ? '' : zeit}<span class="ct"><span class="em">${esc(emoji(e))}</span> <span class="tt">${esc(e.titel)}</span></span>
      ${kurz ? '' : `${breit && e.ort ? `<span class="cd">${esc(e.ort)}</span>` : ''}${breit && e.notiz ? `<span class="cd">${esc(e.notiz)}</span>` : ''}${fuss ? `<span class="cf">${fuss}</span>` : ''}`}
    </button></div>`;
}

function inhalt(tag, breit) {
  const l = liste(tag), h = hinweise(tag);
  if (!l.length && !h) return `<div class="empty">${te('leer')}</div>`;
  const zeile = e => (breit && tag !== null
    ? `<div class="arow"><div class="at">${fest(e) ? `${e.zeit.beginn}<small>${esc(dauer(e.zeit.dauer))}</small>` : ''}</div>${karte(e, true)}</div>`
    : karte(e, breit));
  if (tag === null) return l.map(zeile).join('');
  return h + GRUPPEN.map(g => {
    const teil = l.filter(e => e.gruppe === g);
    return teil.length ? `<div class="grp">${te('gruppe.' + g)}</div>` + teil.map(zeile).join('') : '';
  }).join('');
}

// ---- Eigenes Emoji ---------------------------------------------------------------------------------------------
// Genau ein Emoji: ein sichtbares Zeichen (Graphem) in der Bauform eines Emojis, auch zusammengesetzt (Hautton,
// Verbindungszeichen, Flagge, Tastenzeichen). Die App prüft vorab; maßgeblich bleibt die Prüfung des Dienstes.
// Dieselbe Bauform wie im Dienst (_EMOJI in regeln.py): je Teil ein Grundzeichen, h\u00F6chstens ein U+FE0F und h\u00F6chstens
// ein Hautton, Teile mit U+200D verbunden; Flagge aus zwei Regionalzeichen; Tastenzeichen; Kennzeichen-Flagge nur mit
// Abschlusszeichen U+E007F.
const EMOJI_TEIL = String.raw`\p{Extended_Pictographic}\uFE0F?[\u{1F3FB}-\u{1F3FF}]?`;
const EMOJI_FORM = new RegExp(String.raw`^(?:${EMOJI_TEIL}(?:\u200D${EMOJI_TEIL})*|[\u{1F1E6}-\u{1F1FF}]{2}|[0-9#*]\uFE0F?\u20E3|\u{1F3F4}[\u{E0020}-\u{E007E}]+\u{E007F})$`, 'u');
const einEmoji = text => [...new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(text)].length === 1 && EMOJI_FORM.test(text);
/** Feld „Eigenes Emoji“ oben im Emoji-Fenster; eine Webseite kann die Emoji-Tastatur nicht selbst aufklappen. */
const emojiFeld = () => `<div class="emeigen"><label for="em-eigen">${te('emoji.eigen')}</label><input class="in" id="em-eigen" maxlength="32" autocomplete="off" aria-describedby="em-eigen-hinweis"><small class="hint" id="em-eigen-hinweis">${te('emoji.eigen.hinweis')}</small><p class="blatt-fehler" id="em-eigen-fehler" hidden>${te('emoji.falsch')}</p></div>`;
/** Die Emoji-Tastatur hat keine Eingabetaste: Ein gültiges Emoji gilt, sobald es im Feld steht. */
function emojiFeldBedienen(fertig) {
  const feld = $('#em-eigen'), fehler = $('#em-eigen-fehler');
  feld.oninput = () => {
    const text = feld.value.trim(), gut = !!text && einEmoji(text);
    fehler.hidden = !text || gut;
    if (gut) { feld.value = ''; fertig(text); }
  };
  // Das Feld steht oft in einem Formular: Die Eingabetaste schickt es nicht ab, ein gültiges Emoji gilt, sonst nichts.
  feld.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); feld.oninput(); } };
}

const schnell = tag => `<input class="quick" data-quick="${kid(tag)}" enterkeyhint="done" maxlength="200" aria-label="${te('schnell.name')}" placeholder="${te(tag === null ? 'schnell.bald' : 'schnell.tag')}">`;

// ---- Zeichnen ------------------------------------------------------------------------------------------------
function zeitraumText(a = plan.event.erster_tag, b = plan.event.letzter_tag) {
  if (a === b) return t('datum.kurz_monat', tagAngaben(a));
  const von = t(a.slice(0, 7) === b.slice(0, 7) ? 'datum.kurz' : 'datum.kurz_monat', tagAngaben(a));
  return t('zeitraum', { von, bis: t('datum.kurz_monat', tagAngaben(b)) });
}

function zeichnen() {
  if (!plan) return;
  // Neuzeichnen würde das Ziehen abbrechen; und ein Tipp, unter dem die Karte ausgetauscht wird, ginge verloren.
  if (klappt) return; // danach wird ohnehin gezeichnet
  if (zieht || gedrueckt) { zeichnenOffen = true; return; }
  const app = $('#app'), b = $('#board'), pg = $('#pager'), jetzt = heute();
  // Angefangene Schnelleingaben überstehen das Neuzeichnen.
  const tippt = document.activeElement?.closest?.('.quick');
  const fokus = tippt && { wo: tippt.closest('#board') ? '#board' : '#pager', k: tippt.dataset.quick, a: tippt.selectionStart, e: tippt.selectionEnd };
  const amHaken = document.activeElement?.matches?.('.card .chk') && document.activeElement.closest('.card');
  const hakenWahl = amHaken && `${amHaken.closest('#board') ? '#board' : '#pager'} .card[data-id="${amHaken.dataset.id}"] .chk`;
  const getippt = [...document.querySelectorAll('.quick')].filter(q => q.value)
    .map(q => [q.closest('#board') ? '#board' : '#pager', q.dataset.quick, q.value]);

  app.hidden = false; $('#hinweis').hidden = true; $('#fab').hidden = false;
  app.className = st.ansicht === 'tag' ? 'view-day' : 'view-span';
  document.title = `${plan.event.titel} · ${t('name')}`;
  $('meta[name="apple-mobile-web-app-title"]').content = plan.event.titel;   // Name auf dem Startbildschirm, falls das Manifest nicht lädt
  const ds = tage(), vergangen = alleTage().filter(istVergangen).length, streifen = st.ohneVergangene && vergangen > 0;
  if (!ds.some(d => kid(d) === st.tag)) st.tag = kid(ds.includes(jetzt) ? jetzt : ds[1] ?? null);

  $('#titel').textContent = plan.event.titel;
  symbolSetzen(plan.event.emoji);
  titelMessen();
  for (const [id, name, zeichen] of [['#zZurueck', 'zurueck', '‹'], ['#zHeute', 'heute', null], ['#zWeiter', 'weiter', '›']]) {
    $(id).setAttribute('aria-label', t('zeitraum.' + name)); $(id).textContent = zeichen ?? t('zeitraum.' + name);
  }
  $('#zeitraum').textContent = `${zeitraumText()} · ${t('name')}`;
  $('#ansicht').setAttribute('aria-label', t('ansicht'));
  for (const [id, name, an] of [['#vSpan', 'zeitraum', st.ansicht === 'zeitraum'], ['#vDay', 'tag', st.ansicht === 'tag']]) {
    $(id).title = t('ansicht.' + name); $(id).querySelector('.lbl').textContent = t('ansicht.' + name); $(id).setAttribute('aria-pressed', an);
  }
  $('#fBtn').setAttribute('aria-label', t('filter'));
  $('#fBtn').innerHTML = svg(BILD.filter) + (st.nurMeine || st.ohneErledigtes ? '<i class="dot"></i>' : '');
  $('#meBtn').setAttribute('aria-label', t('einstellungen'));
  $('#meBtn').innerHTML = st.ich ? kreis(st.ich) : `<span class="av">${svg(BILD.wer)}</span>`;
  $('#fab').setAttribute('aria-label', t('neu'));
  b.setAttribute('aria-label', t('ansicht.zeitraum')); pg.setAttribute('aria-label', t('ansicht.tag'));
  $('#active').innerHTML = (st.nurMeine ? `<button data-aus="nurMeine">${te('filter.meine')} ✕</button>` : '')
    + (st.ohneErledigtes ? `<button data-aus="ohneErledigtes">${te('filter.erledigtes.an')} ✕</button>` : '');

  const zeigen = `aria-label="${te('vergangene.zeigen')}"`;
  $('#strip').innerHTML = `<button class="arr" data-schritt="-1" aria-label="${te('tag.zurueck')}">‹</button><div class="days">${streifen ? `<button class="older" data-aelter ${zeigen}>‹</button>` : ''}${ds.map(d => `<button data-tag="${kid(d)}" aria-pressed="${kid(d) === st.tag}" class="${d === jetzt ? 'today' : ''}"${d ? ` title="${esc(dLang(d))}"` : ''}>${d === null
    ? `<span class="wd">${te('bald.kurz1')}</span><span class="vr">${te('bald.kurz2')}</span>`
    : `<span class="wd">${esc(tagAngaben(d).wt)}</span><span class="dn">${datum(d).getDate()}</span>`}${plan.eintraege.some(e => e.tag === d && !e.erledigt && e.zustaendig.includes(st.ich)) ? `<i class="pip" title="${te('tag.meins')}"></i>` : ''}</button>`).join('')}</div><button class="arr" data-schritt="1" aria-label="${te('tag.weiter')}">›</button>`;

  const links = b.scrollLeft;
  b.classList.toggle('has-stub', streifen);
  b.innerHTML = (streifen ? `<button class="stub" data-aelter ${zeigen}>‹<span>${te(vergangen === 1 ? 'vergangene.einer' : 'vergangene.mehrere', { n: vergangen })}</span></button>` : '')
    + ds.map(d => `<section class="col${d === jetzt ? ' today' : ''}${istVergangen(d) ? ' past' : ''}" data-tag="${kid(d)}">
    <div class="ch">${d === null
    ? `<div class="grow"><div class="vr">${te('bald')}</div><div class="sm">${te('bald.ohne')}</div></div>`
    : `<div class="dn">${datum(d).getDate()}</div><div class="grow"><div class="wd">${esc(tagAngaben(d).wochentag)}</div><div class="sm">${d === jetzt ? te('heute') : istVergangen(d) ? `<button class="link" data-ausblenden>${te('vergangene.ausblenden')}</button>` : '&nbsp;'}</div></div>`}${ring(d)}</div>
    <div class="cards">${inhalt(d, false)}</div>${schnell(d)}</section>`).join('');
  b.scrollLeft = links;

  pg.innerHTML = ds.map(d => `<section class="pg${d === null ? ' vor' : ''}" data-tag="${kid(d)}"><div class="pgin">
    <div class="dh1"><h2>${d === null ? te('bald') : esc(dLang(d))}${d === jetzt ? `<span class="badge">${te('heute')}</span>` : ''}</h2>${ring(d)}</div>
    ${d === null ? `<p class="hint">${te('bald.hinweis')}</p>` : ''}${inhalt(d, true)}${schnell(d)}</div></section>`).join('');
  bewegungFortsetzen();
  if (st.ansicht === 'tag') pg.scrollLeft = ds.findIndex(d => kid(d) === st.tag) * pg.clientWidth;
  else if (ersteZeichnung) heuteVorn(false);
  ersteZeichnung = false;
  blaetternZeigen();

  for (const [wo, k, wert] of getippt) { const q = document.querySelector(`${wo} [data-quick="${k}"]`); if (q) q.value = wert; }
  if (hakenWahl) document.querySelector(hakenWahl)?.focus({ preventScroll: true });
  if (fokus) {
    const q = document.querySelector(`${fokus.wo} [data-quick="${fokus.k}"]`);
    if (q) { q.focus({ preventScroll: true }); q.setSelectionRange(fokus.a, fokus.e); }
  }
}

/** Am Handy darf der Titel zwei Zeilen haben; bricht er um, wird er etwas kleiner (Klasse lang). */
function titelMessen() {
  const h = $('#titel');
  h.classList.remove('lang');
  if (h.getBoundingClientRect().height > 1.5 * parseFloat(getComputedStyle(h).lineHeight)) h.classList.add('lang');
}

/** Pfeilknöpfe der Zeitraum-Ansicht: nur ab 640 px und nur, wenn die Reihe nicht ganz hineinpasst. */
function blaetternZeigen() {
  const b = $('#board');
  $('#blaettern').hidden = !(st.ansicht === 'zeitraum' && !schmal() && b.scrollWidth > b.clientWidth + 1);
}
/** Stellt die Spalte von heute an den linken Rand der Reihe. */
function heuteVorn(weich) {
  const b = $('#board'), s = b.querySelector('.col.today');
  if (s) b.scrollTo({ left: b.scrollLeft + s.getBoundingClientRect().left - b.getBoundingClientRect().left, behavior: weich ? 'smooth' : 'auto' });
}
/** Blättert um rund 80 % der sichtbaren Breite; danach rastet die Reihe an einer Spalte ein. */
function blaettern(richtung) {
  const b = $('#board');
  b.scrollBy({ left: richtung * 0.8 * b.clientWidth, behavior: 'smooth' });
}

/** Was die Leseansicht zeigt: der Eintrag und die Kreise der Personen (Name, Emoji, Farbe, wer „ich“ ist). */
const leseMarke = e => JSON.stringify([e, st.ich, plan.personen.map(p => [p.id, p.name, p.emoji, p.farbe])]);
/** Nach neuen Daten den offenen Eintrag in der Leseansicht auffrischen (das Formular bleibt unberührt). Neu gebaut wird
 *  nur, wenn sich der Eintrag geändert hat; ein aufgeklappter Verlauf ist danach wieder offen und wird nachgeladen. */
function nachziehen() {
  if (offen?.art !== 'lesen') return;
  const e = eintrag(offen.id);
  if (e && leseMarke(e) === offen.marke) return;
  const auf = !!dlg.querySelector('details.verlauf')?.open, oben = dlg.scrollTop, amHaken = document.activeElement?.id === 'vDone';
  lesen(offen.id);
  if (amHaken) $('#vDone')?.focus({ preventScroll: true });
  dlg.scrollTop = oben;
  const neu = dlg.querySelector('details.verlauf');
  if (auf && neu) neu.open = true; // das Aufklappen lädt den Verlauf
}

// ---- Bedienung des Boards ------------------------------------------------------------------------------------
function ansicht(name) { st.ansicht = name; zeichnen(); }
function markieren() { document.querySelectorAll('#strip [data-tag]').forEach(k => k.setAttribute('aria-pressed', k.dataset.tag === st.tag)); }
function gehe(k, weich) {
  st.tag = k;
  const pg = $('#pager'), i = tage().findIndex(d => kid(d) === k);
  pg.scrollTo({ left: i * pg.clientWidth, behavior: weich ? 'smooth' : 'auto' });
  markieren();
  document.querySelector(`#strip [data-tag="${k}"]`)?.scrollIntoView({ inline: 'nearest', block: 'nearest' });
}
function schritt(richtung) {
  if (st.ansicht === 'tag') {
    const ds = tage(), i = ds.findIndex(d => kid(d) === st.tag) + richtung;
    if (i >= 0 && i < ds.length) gehe(kid(ds[i]), true);
  } else {
    const b = $('#board'), spalte = b.querySelector('.col');
    if (spalte) b.scrollBy({ left: richtung * (spalte.offsetWidth + 10), behavior: 'smooth' });
  }
}
function vergangeneZeigen(an) { st.ohneVergangene = !an; merken(); zeichnen(); }

async function schnellAnlegen(feld) {
  const text = feld.value.trim();
  if (!text || feld.dataset.sendet) return;
  feld.dataset.sendet = '1';
  try {
    await api('POST', '/eintraege/schnell', { tag: vonKid(feld.dataset.quick), text });
    feld.value = '';
  } catch { /* Die Meldung steht schon da; der Text bleibt zum Verbessern stehen. */ }
  delete feld.dataset.sendet;
  await laden({ still: true }).catch(() => {});
}

function aufTaste(e) {
  const q = e.target.closest('.quick');
  if (q) { if (e.key === 'Enter') schnellAnlegen(q); return; }
  if (e.key === 'ArrowRight') schritt(1);
  else if (e.key === 'ArrowLeft') schritt(-1);
}
function aufKlick(e) {
  const k = e.target.closest('.card'), h = e.target.closest('[data-hint]');
  if (e.target.closest('[data-aelter]')) return vergangeneZeigen(true);
  if (e.target.closest('[data-ausblenden]')) return vergangeneZeigen(false);
  if (h) return lesen(+h.dataset.hint);
  if (k && e.target.closest('.chk')) return abhaken(+k.dataset.id);
  if (k) lesen(+k.dataset.id);
}

// ---- Dialoge -------------------------------------------------------------------------------------------------
const dlg = $('#dlg'), frage = $('#frage');
// Solange das Formular eines Eintrags offen ist: eine Funktion, die sagt, ob darin etwas Ungespeichertes steht.
let ungespeichert = null;
function formularFertig() { ungespeichert = null; if (frage.open) frage.close(); }
/** Verlässt den Dialog über `weiter`; steht im Formular Ungespeichertes, kommt vorher die Rückfrage. */
function verlassen(weiter = () => dlg.close()) {
  if (!ungespeichert?.()) { formularFertig(); weiter(); return; }
  if (frage.open) return;
  frage.innerHTML = `<div class="dh"><h2 id="frageTitel">${te('verlassen.titel')}</h2></div><div class="db"><p class="hint">${te('verlassen.text')}</p>
   <div class="stapel"><button class="btn" type="button" id="frageSpeichern">${te('speichern')}</button><button class="btn quiet" type="button" id="frageVerwerfen">${te('verlassen.verwerfen')}</button><button class="btn quiet" type="button" id="frageWeiter">${te('verlassen.bleiben')}</button></div></div>`;
  $('#frageSpeichern').onclick = () => { frage.close(); $('#f').requestSubmit(); };
  $('#frageVerwerfen').onclick = () => { formularFertig(); weiter(); };
  $('#frageWeiter').onclick = () => frage.close();
  frage.showModal();
}
// Bildschirmtastatur: iOS und Android legen sie über die Seite. Das Formular rückt in den sichtbaren Rest, damit
// „Speichern“ auch beim Tippen zu sehen ist. Bleibt kaum Höhe übrig (Handy quer), bleibt alles, wie es ist.
const sicht = window.visualViewport;
function tastaturMessen() {
  const unten = innerHeight - sicht.height - sicht.offsetTop;
  const an = dlg.open && ungespeichert && sicht.scale < 1.05 && innerHeight - sicht.height > 120 && sicht.height > 300;
  dlg.style.setProperty('--tastatur', (an ? Math.max(0, unten) : 0) + 'px');
  dlg.style.setProperty('--oben', (an ? Math.max(0, sicht.offsetTop) : 0) + 'px');
}
if (sicht) for (const ev of ['resize', 'scroll']) sicht.addEventListener(ev, tastaturMessen);

function zeigen(html, seite) {
  formularFertig();
  dlg.className = seite ? 'side' : '';
  dlg.innerHTML = html;
  if (!dlg.open) dlg.showModal();
  dlg.scrollTop = 0;
  neuVerbergen(); // ein Formular ist offen: der Hinweis auf eine neue Version wartet (Issue #21)
}
function oeffnen(titel, html, seite, zu = true) {
  zeigen(`<div class="dh"><h2>${esc(titel)}</h2>${zu ? `<button class="x" data-zu aria-label="${te('schliessen')}">×</button>` : ''}</div><div class="db">${html}</div>`, seite);
}
const zeileLesen = (bild, html) => svg(BILD[bild]) + `<div>${html}</div>`;

function lesen(id) {
  const e = eintrag(id);
  if (!e) { if (dlg.open) dlg.close(); return; }
  const z = [];
  let wann;
  if (e.tag === null) wann = e.frist ? t('frist.bis', { datum: dZahl(e.frist) }) : t('bald.ohne');
  else if (fest(e)) wann = `${t('zeit.spanne', { von: e.zeit.beginn, bis: ende(e.zeit) })} · ${dauer(e.zeit.dauer)}`;
  else wann = T['tageszeit.' + e.zeit.wert] ?? '';
  z.push(zeileLesen('zeit', `<b>${e.tag === null ? te('bald') : esc(dLang(e.tag))}</b><small${zuSpaet(e) ? ' class="tm late"' : ''}>${esc(wann)}</small>`));
  if (e.alle) z.push(zeileLesen('wer', `<b>${te('alle')}</b>`));
  else if (e.zustaendig.length) z.push(zeileLesen('wer', `<span class="who">${e.zustaendig.map(p => `<span class="p">${kreis(p, { stumm: true })}${esc(person(p)?.name ?? '')}</span>`).join('')}</span>`));
  if (e.ort) z.push(zeileLesen('ort', esc(e.ort)));
  if (e.notiz) z.push(zeileLesen('notiz', esc(e.notiz).replace(/\n/g, '<br>')));
  if (e.unterpunkte.length) z.push(zeileLesen('punkte', `<div class="subs">${e.unterpunkte.map(u => `<label><input type="checkbox" data-punkt="${u.id}"${u.erledigt ? ' checked' : ''}><span>${esc(u.text)}</span></label>`).join('')}</div>`));
  for (const f of plan.felder) if (e.zusatz[f.id]) z.push(zeileLesen('feld', `<small>${esc(f.bezeichnung)}</small>${esc(e.zusatz[f.id])}`));
  const a = art(e), kopf = [a?.bezeichnung, e.erledigt ? t('erledigt.klein') : ''].filter(Boolean).join(' · ');
  offen = { art: 'lesen', id, marke: leseMarke(e) };
  zeigen(`<div class="vh${e.erledigt ? ' done' : ''}${bewegt(e)}"><button class="chk" id="vDone" aria-pressed="${e.erledigt}" aria-label="${te('erledigt')}">${HAKEN}</button>
    <div><div class="vk">${esc(kopf)}</div><h2 class="vt">${esc(emoji(e))} ${esc(e.titel)}</h2></div>
    <button class="x" data-zu aria-label="${te('schliessen')}">×</button></div>
   <div class="db"><div class="vl">${z.join('')}</div>
    <div class="move"><span class="lb">${te('verschieben')}</span><div class="opts">${alleTage().map(d => `<button class="pill" data-nach="${kid(d)}" aria-pressed="${d === e.tag}">${d === null ? te('bald') : esc(dKurz(d))}</button>`).join('')}</div></div>
    <div class="foot"><button class="btn quiet" type="button" id="vEdit">${te('bearbeiten')}</button><span class="spacer"></span><button class="btn" type="button" data-zu>${te('fertig')}</button></div>${verlaufZeile(e)}</div>`, true);
  bewegungFortsetzen();
  const verlauf = dlg.querySelector('details.verlauf');
  if (verlauf) verlauf.ontoggle = () => { if (verlauf.open) verlaufLaden(id, verlauf); };
  $('#vDone').onclick = () => abhaken(id);
  $('#vEdit').onclick = () => bearbeiten(id);
  dlg.querySelectorAll('[data-punkt]').forEach(c => { c.onchange = () => {
    const u = eintrag(id)?.unterpunkte.find(x => x.id === +c.dataset.punkt);
    if (u) u.erledigt = c.checked;
    vormerken(`u${id}.${c.dataset.punkt}`, c.checked);
    zeichnen();
    nachtragen();
  }; });
  dlg.querySelectorAll('[data-nach]').forEach(k => { k.onclick = () => aendern('PATCH', '/eintraege/' + id, { tag: vonKid(k.dataset.nach) }).catch(() => {}); });
}

// ---- Änderungsverlauf je Eintrag ---------------------------------------------------------------------------------
// Der Plan nennt je Eintrag nur die letzte Änderung (`zuletzt`); die Liste holt die App erst beim Aufklappen.
// Zeitpunkte kommen in Weltzeit und stehen hier nach der Uhr des Geräts da: heute, gestern oder mit Datum.
const lokalerTag = d => `${d.getFullYear()}-${zwei(d.getMonth() + 1)}-${zwei(d.getDate())}`;
function wannText(am) {
  const d = new Date(am), tag = lokalerTag(d), uhr = `${zwei(d.getHours())}:${zwei(d.getMinutes())}`, gestern = new Date();
  gestern.setDate(gestern.getDate() - 1);
  if (tag === heute()) return t('verlauf.heute', { uhr });
  if (tag === lokalerTag(gestern)) return t('verlauf.gestern', { uhr });
  return t('verlauf.sonst', { datum: dZahl(tag), uhr });
}
function zuletztText(z) {
  const wann = wannText(z.am), angelegt = z.art === 'angelegt';
  const text = z.name
    ? t(angelegt ? 'verlauf.angelegt.von' : 'verlauf.zuletzt', { name: z.name, wann })
    : t(angelegt ? 'verlauf.angelegt.ohne' : 'verlauf.zuletzt.ohne', { wann });
  return z.quelle === 'claude' ? `${text} · ${t('verlauf.claude')}` : text;
}
function verlaufZeile(e) {
  if (e.zuletzt) return `<details class="verlauf"><summary><span>${esc(zuletztText(e.zuletzt))}</span><span class="pfeil" aria-hidden="true">›</span></summary></details>`;
  // Eintrag aus der Zeit vor dem Verlauf: nur der Tag der Anlage, nichts zum Aufklappen.
  return e.erstellt ? `<p class="verlauf">${te('verlauf.angelegt.am', { datum: dZahl(lokalerTag(new Date(e.erstellt))) })}</p>` : '';
}
function wertText(feld, w) {
  if (feld === 'tag') return w === null ? t('bald') : dKurz(w);
  if (feld === 'frist') return w ? dZahl(w) : t('verlauf.leer');
  if (feld === 'zeit') return !w ? t('verlauf.leer') : fest({ zeit: w }) ? t('zeit.spanne', { von: w.beginn, bis: ende(w) }) : T['tageszeit.' + w.wert] ?? w.wert;
  if (feld === 'zustaendig') return w.alle ? t('alle') : w.namen.length ? w.namen.join(', ') : t('verlauf.niemand');
  return w || t('verlauf.leer');
}
function angabeTexte(a) {
  if (a.feld === 'notiz') return [t('verlauf.notiz')];
  if (a.feld === 'erledigt') return [t(a.neu ? 'verlauf.erledigt.ja' : 'verlauf.erledigt.nein')];
  if (a.feld === 'unterpunkt') return [t(a.neu ? 'verlauf.unterpunkt.ja' : 'verlauf.unterpunkt.nein', { text: a.text })];
  if (a.feld === 'unterpunkte') {
    return [...(a.dazu.length ? [t('verlauf.unterpunkte.dazu', { liste: a.dazu.join(', ') })] : []),
      ...(a.weg.length ? [t('verlauf.unterpunkte.weg', { liste: a.weg.join(', ') })] : [])];
  }
  if (a.feld === 'titel') return [t('verlauf.titel', { alt: a.alt, neu: a.neu })];
  if (a.feld === 'zusatz') return [t('verlauf.zusatz', { name: a.name, alt: a.alt || t('verlauf.leer'), neu: a.neu || t('verlauf.leer') })];
  return [t('verlauf.' + a.feld, { alt: wertText(a.feld, a.alt), neu: wertText(a.feld, a.neu) })];
}
function verlaufEintrag(z) {
  const was = z.art === 'angelegt' ? [t('verlauf.angelegt')] : z.angaben.flatMap(angabeTexte);
  const wie = [z.quelle === 'claude' ? t('verlauf.claude') : '', wannText(z.am)].filter(Boolean).join(' · ');
  return `${person(z.person) ? kreis(z.person, { stumm: true }) : '<span class="avl"></span>'}<div><b>${esc(z.name ?? t('verlauf.jemand'))}</b> <small>${esc(wie)}</small>${was.map(w => `<span class="was">${esc(w)}</span>`).join('')}</div>`;
}
async function verlaufLaden(id, knoten) {
  let v;
  try { v = await api('GET', `/eintraege/${id}/verlauf`, undefined, true); } catch { return; }
  if (!v || !knoten.isConnected || !knoten.open) return;
  knoten.querySelector('.vliste')?.remove();
  knoten.insertAdjacentHTML('beforeend', `<div class="vliste">${v.aenderungen.map(verlaufEintrag).join('')}</div>`);
}

function bearbeiten(id, tagNeu) {
  const e = id ? eintrag(id) : {
    titel: '', tag: vonKid(tagNeu ?? st.tag), zeit: null, frist: null, zustaendig: st.ich ? [st.ich] : [], alle: false,
    art: plan.event.schnell_art ?? plan.arten[0]?.id ?? null, emoji: '', ort: '', notiz: '', unterpunkte: [], zusatz: {},
  };
  if (!e) return;
  const uhr = fest(e), mehr = e.ort || e.notiz || e.unterpunkte.length || Object.keys(e.zusatz).length;
  const dauern = [...new Set([...DAUERN, uhr ? e.zeit.dauer : 60])].sort((a, b) => a - b);
  offen = { art: 'bearbeiten', id };
  oeffnen(t(id ? 'eintrag.bearbeiten' : 'neu'), `<form id="f" class="db-form">
   <div class="fld"><label for="e-t">${te('feld.titel')}</label><div class="trow"><button type="button" class="in embtn" id="e-em" aria-label="${te('emoji.waehlen')}" aria-expanded="false"></button><input class="in title-in" id="e-t" value="${esc(e.titel)}" placeholder="${te('feld.titel.frage')}" maxlength="200" required></div>
    <div class="emgrid" id="emgrid" hidden>${emojiFeld()}<button type="button" class="none" data-em="">${te('emoji.keins')}</button>${EMOJIS.map(m => `<button type="button" data-em="${m}">${m}</button>`).join('')}</div></div>
   <div class="fld"><span class="lb">${te('feld.art')}</span><div class="opts">${plan.arten.map(a => `<label class="opt"><input type="radio" name="art" value="${a.id}"${e.art === a.id ? ' checked' : ''}><span>${esc(a.emoji)} ${esc(a.bezeichnung)}</span></label>`).join('')}</div></div>
   <div class="row">
    <div class="fld breit"><label for="e-tag">${te('feld.tag')}</label><select class="in" id="e-tag">${alleTage().map(d => `<option value="${kid(d)}"${d === e.tag ? ' selected' : ''}>${d === null ? te('bald.wahl') : esc(`${tagAngaben(d).wochentag}, ${dZahl(d)}`)}</option>`).join('')}</select></div>
    <div class="fld" id="fristF"><label for="e-frist">${te('feld.frist')} <i>· ${te('freiwillig')}</i></label><div class="mit-x"><input class="in" type="date" id="e-frist" value="${e.frist ?? ''}" max="${plan.event.letzter_tag}"><button type="button" class="weg" id="e-frist-x" aria-label="${te('frist.leeren')}">×</button></div></div>
   </div>
   <div class="fld" id="zeitF"><span class="lb">${te('feld.zeit')}</span>
    <div class="opts"><label class="opt"><input type="radio" name="za" id="e-za-t" value="t"${uhr ? '' : ' checked'}><span>${te('zeit.tageszeit')}</span></label><label class="opt"><input type="radio" name="za" id="e-za-u" value="u"${uhr ? ' checked' : ''}><span>${te('zeit.uhrzeit')}</span></label></div>
    <div class="row" id="zeitT"><select class="in" id="e-tz" aria-label="${te('zeit.tageszeit')}">${GRUPPEN.map(g => `<option value="${g}"${(e.zeit?.wert ?? 'irgendwann') === g ? ' selected' : ''}>${esc(T['tageszeit.' + g] ?? g)}</option>`).join('')}</select></div>
    <div class="row" id="zeitU"><div class="fld"><input class="in" type="time" id="e-uhr" aria-label="${te('zeit.beginn')}" value="${uhr ? e.zeit.beginn : '12:00'}"></div>
     <div class="fld"><select class="in" id="e-dauer" aria-label="${te('zeit.dauer')}">${dauern.map(m => `<option value="${m}"${(uhr ? e.zeit.dauer : 60) === m ? ' selected' : ''}>${te('zeit.dauer.wahl', { dauer: dauer(m) })}</option>`).join('')}</select></div></div>
   </div>
   <div class="fld"><span class="lb">${te('feld.zustaendig')}</span><div class="opts">
    <label class="opt"><input type="checkbox" id="e-alle"${e.alle ? ' checked' : ''}><span>${te('alle')}</span></label>
    ${plan.personen.map(p => `<label class="opt mit-kreis"><input type="checkbox" name="wer" value="${p.id}"${!e.alle && e.zustaendig.includes(p.id) ? ' checked' : ''}><span>${esc(p.name)}</span>${kreis(p.id, { stumm: true })}</label>`).join('')}</div></div>
   <details class="more" id="e-mehr"${mehr ? ' open' : ''}><summary>${te(plan.felder.length ? 'mehr.felder' : 'mehr')}</summary><div class="stack">
    <div class="fld"><label for="e-ort">${te('feld.ort')}</label><input class="in" id="e-ort" value="${esc(e.ort)}" maxlength="200"></div>
    <div class="fld"><label for="e-notiz">${te('feld.notiz')}</label><textarea class="in" id="e-notiz" maxlength="4000">${esc(e.notiz)}</textarea></div>
    <div class="fld"><span class="lb">${te('feld.unterpunkte')}</span><div class="subs" id="punkte"></div>
     <input class="in" id="e-punkt" placeholder="${te('unterpunkt.neu')}" aria-label="${te('unterpunkt.name')}" maxlength="200" enterkeyhint="enter"></div>
    ${plan.felder.length ? `<div class="row">${plan.felder.map(f => `<div class="fld"><label for="e-z-${f.id}">${esc(f.bezeichnung)} <i>· ${te(f.auf_karte ? 'zusatz.karte' : 'zusatz')}</i></label><input class="in" id="e-z-${f.id}" data-feld="${f.id}" value="${esc(e.zusatz[f.id] ?? '')}" maxlength="200"></div>`).join('')}</div>` : ''}
    </div></details>
   <div class="foot"><button class="btn" type="submit">${te('speichern')}</button><button class="btn quiet" type="button" id="abbruch">${te('abbrechen')}</button><span class="spacer"></span>${id ? `<button class="link loeschen" type="button" id="weg">${te('loeschen')}</button>` : ''}</div>
  </form>`, true);

  let eigen = e.emoji;
  const emZeigen = () => {
    const gewaehlt = dlg.querySelector('[name=art]:checked');
    $('#e-em').textContent = eigen || plan.arten.find(a => a.id === +gewaehlt?.value)?.emoji || '';
    $('#e-em').style.opacity = eigen ? 1 : 0.5;
  };
  emZeigen();
  dlg.querySelectorAll('[name=art]').forEach(k => k.addEventListener('change', emZeigen));
  $('#e-em').onclick = () => { const g = $('#emgrid'); g.hidden = !g.hidden; $('#e-em').setAttribute('aria-expanded', !g.hidden); };
  const emGewaehlt = zeichen => { eigen = zeichen; emZeigen(); $('#emgrid').hidden = true; $('#e-em').setAttribute('aria-expanded', 'false'); };
  $('#emgrid').onclick = ev => { const k = ev.target.closest('[data-em]'); if (k) emGewaehlt(k.dataset.em); };
  emojiFeldBedienen(emGewaehlt);
  const passend = () => {
    const bald = $('#e-tag').value === 'bald', u = $('#e-za-u').checked;
    $('#fristF').hidden = !bald; $('#zeitF').hidden = bald; $('#zeitU').hidden = !u; $('#zeitT').hidden = u;
  };
  passend();
  // iOS trägt beim Antippen eines leeren Datumsfelds sofort heute ein und graut spätere Tage nicht aus:
  // deshalb ein Knopf zum Leeren, und ein zu spätes Datum rückt auf den letzten Tag des Events.
  const fristX = () => { $('#e-frist-x').hidden = !$('#e-frist').value; };
  fristX();
  // Safari (WebKit): `valueAsDate = null` setzt bei einem bestehenden Eintrag die Frist aus dem Attribut `value` wieder ein,
  // deshalb wird zuerst `defaultValue` (das Attribut) geleert. Ohne `valueAsDate = null` hält Safari ein eben
  // eingetipptes und geleertes Feld wegen `max` für ungültig und schickt nichts ab.
  $('#e-frist-x').onclick = () => { const f = $('#e-frist'); f.defaultValue = ''; f.value = ''; f.valueAsDate = null; fristX(); };
  $('#e-frist').oninput = fristX;
  $('#e-frist').onchange = () => {
    const f = $('#e-frist'), letzter = plan.event.letzter_tag;
    if (f.value > letzter) { f.value = letzter; melden(t('frist.hoechstens', { datum: dLang(letzter) })); }
    fristX();
  };
  $('#e-tag').onchange = passend; $('#e-za-u').onchange = passend; $('#e-za-t').onchange = passend;
  $('#e-alle').onchange = ev => { if (ev.target.checked) dlg.querySelectorAll('[name=wer]').forEach(c => { c.checked = false; }); };
  dlg.querySelectorAll('[name=wer]').forEach(c => { c.onchange = () => { $('#e-alle').checked = false; }; });

  const punkte = e.unterpunkte.map(u => ({ ...u }));
  const punkteZeigen = () => {
    $('#punkte').innerHTML = punkte.map((u, i) => `<div class="zeile"><label><input type="checkbox" data-i="${i}"${u.erledigt ? ' checked' : ''}><span>${esc(u.text)}</span></label><button type="button" class="weg" data-weg="${i}" aria-label="${te('unterpunkt.entfernen', { text: u.text })}">×</button></div>`).join('');
  };
  punkteZeigen();
  $('#punkte').onchange = ev => { const i = ev.target.dataset.i; if (i !== undefined) punkte[+i].erledigt = ev.target.checked; };
  $('#punkte').onclick = ev => { const k = ev.target.closest('[data-weg]'); if (k) { punkte.splice(+k.dataset.weg, 1); punkteZeigen(); } };
  const punktDazu = () => { const feld = $('#e-punkt'), text = feld.value.trim(); if (text) { punkte.push({ text, erledigt: false }); punkteZeigen(); feld.value = ''; } };
  $('#e-punkt').onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); punktDazu(); } };

  $('#abbruch').onclick = () => verlassen(id ? () => lesen(id) : undefined);
  if (id) {
    $('#weg').onclick = async ev => {
      // Erst der zweite Tipp löscht: ein Plan gehört allen.
      if (!ev.target.dataset.sicher) { ev.target.dataset.sicher = '1'; ev.target.textContent = t('loeschen.sicher'); return; }
      await aendern('DELETE', '/eintraege/' + id).then(() => { formularFertig(); dlg.close(); }).catch(() => {});
    };
  }
  const eingaben = () => {
    const tag = vonKid($('#e-tag').value), alle = $('#e-alle').checked, gewaehlt = dlg.querySelector('[name=art]:checked');
    const daten = {
      titel: $('#e-t').value, emoji: eigen, art: gewaehlt ? +gewaehlt.value : null, tag, alle,
      zustaendig: alle ? [] : [...dlg.querySelectorAll('[name=wer]:checked')].map(c => +c.value),
      ort: $('#e-ort').value, notiz: $('#e-notiz').value,
      unterpunkte: punkte.map(u => (u.id ? { id: u.id, text: u.text, erledigt: u.erledigt } : { text: u.text, erledigt: u.erledigt })),
      zusatz: Object.fromEntries([...dlg.querySelectorAll('[data-feld]')].map(f => [f.dataset.feld, f.value])),
    };
    if (tag === null) daten.frist = $('#e-frist').value || null;
    else daten.zeit = $('#e-za-u').checked
      ? { art: 'uhrzeit', beginn: $('#e-uhr').value || '12:00', dauer: +$('#e-dauer').value }
      : { art: 'tageszeit', wert: $('#e-tz').value };
    return daten;
  };
  const stand = () => JSON.stringify([eingaben(), $('#e-punkt').value.trim()]), anfang = stand();
  ungespeichert = () => stand() !== anfang;
  $('#f').onsubmit = async ev => {
    ev.preventDefault();
    punktDazu(); // ein noch nicht bestätigter Unterpunkt geht nicht verloren
    const daten = eingaben();
    try {
      if (id) { await aendern('PATCH', '/eintraege/' + id, daten); lesen(id); }
      else { await aendern('POST', '/eintraege', daten); formularFertig(); dlg.close(); }
    } catch { /* Die Meldung steht schon da; das Formular bleibt offen. */ }
  };
  if (!id) $('#e-t').focus();
}

function filter() {
  const schalter = (id, name, an, klein = '') => `<label class="sw"><span><b>${te(name)}</b>${klein}</span><input type="checkbox" id="${id}" data-schalter="${id}"${an ? ' checked' : ''}></label>`;
  offen = { art: 'filter' };
  oeffnen(t('filter'), schalter('nurMeine', 'filter.meine', st.nurMeine, ichPerson() ? `<br><small class="hint">${te('filter.meine.hinweis', { name: ichPerson().name })}</small>` : '')
    + schalter('ohneErledigtes', 'filter.erledigtes', st.ohneErledigtes) + schalter('ohneVergangene', 'filter.vergangene', st.ohneVergangene)
    + `<div class="foot"><span class="spacer"></span><button class="btn" data-zu>${te('fertig')}</button></div>`);
  dlg.querySelectorAll('[data-schalter]').forEach(c => { c.onchange = () => { st[c.dataset.schalter] = c.checked; merken(); zeichnen(); }; });
}

// ---- Einstellungen (hinter dem Personen-Kreis) -----------------------------------------------------------------
const zurueck = () => `<div class="foot"><button class="btn quiet" type="button" data-menue>${te('zurueck')}</button></div>`;
const wahl = (name, wert, text, an) => `<label class="opt"><input type="radio" name="${name}" value="${wert}"${an ? ' checked' : ''}><span>${esc(text)}</span></label>`;

const kurzliste = namen => (namen.length ? namen.join(', ') : t('keine'));

function einstellungen() {
  const ich = ichPerson();
  if (!ich) return wer();
  offen = { art: 'einstellungen' };
  const punkt = (seite, fett, klein, art = '') => `<button data-seite="${seite}"${art ? ` class="${art}"` : ''}>${svg(BILD[seite])}<span><b>${esc(fett)}</b><small>${esc(klein)}</small></span></button>`;
  const anleger = person(plan.event.anleger);
  const loeschenKlein = plan.event.anleger === st.ich ? t('events.loeschen.klein')
    : anleger ? t('events.loeschen.nur', { name: anleger.name }) : t('events.loeschen.nur.betreiber');
  oeffnen(t('einstellungen'), `<div class="menu">${punkt('wer', ich.name, t('wer.wechseln'))}${punkt('kalender', t('kalender'), t('kalender.klein'))}${
    punkt('claude', t('claude'), t('claude.klein'))}${punkt('erinnerungen', t('erinnerungen'), t('erinnerungen.klein'))}${
    punkt('sprache', t('sprache'), t('sprache.' + ich.sprache))}${punkt('wasneu', t('wasneu'), t('wasneu.klein'))}<div class="lb trenner">${te('event')}</div>${linkZeile()}${
    punkt('titel', t('events.titel'), t('events.titel.klein', { titel: plan.event.titel, zeitraum: zeitraumText() }))}${
    punkt('personen', t('personen'), kurzliste(plan.personen.map(p => p.name)))}${punkt('arten', t('arten'), kurzliste(plan.arten.map(a => a.bezeichnung)))}${
    punkt('felder', t('felder'), kurzliste(plan.felder.map(f => f.bezeichnung)))}${punkt('loeschen', t('events.loeschen'), loeschenKlein, 'rot')}<div class="lb trenner">${te('events.meine')}</div>${
    punkt('wechseln', t('events.wechseln'), kurzliste(gemerkteEvents().map(e => e.titel)))}${punkt('neu', t('events.neu'), t('events.neu.klein'))}${alsApp ? '' : punkt('installieren', t('installieren'), t('installieren.klein'))}</div><p class="hint version" id="version"></p>`);
  linkZeileBedienen();
  versionBlock();
  // Stand der Software, damit sichtbar ist, ob die neueste Version läuft.
  anfrage('/api/gesundheit', { cache: 'no-store' }).then(([, g]) => {
    if (g.version && offen?.art === 'einstellungen' && $('#version')) $('#version').textContent = t('version', { version: g.version });
  }).catch(() => {});
}

/** Persönliche Adressen für Kalender und Konnektor; sie ändern sich nicht, also je Person nur einmal holen. */
let adressen = null;
async function adressenHolen() {
  if (adressen?.ich !== st.ich) adressen = { ich: st.ich, daten: await api('GET', `/personen/${st.ich}/adressen`) };
  return adressen.daten;
}
const adressFeld = () => `<div class="addr"><span id="adresse"></span><button class="btn quiet" type="button" id="kopieren" disabled>${te('adresse.kopieren')}</button></div>`;
/** Füllt das Adressfeld des offenen Dialogs; `welche` nennt die gerade gewünschte Adresse. */
async function adresseZeigen(seite, welche) {
  const daten = await adressenHolen().catch(() => null);
  if (!daten || offen?.art !== seite) return;
  const knopf = $('#kopieren');
  const setzen = () => { $('#adresse').textContent = daten[welche()]; knopf.textContent = t('adresse.kopieren'); };
  setzen();
  knopf.disabled = false;
  knopf.onclick = async () => {
    try { await navigator.clipboard.writeText(daten[welche()]); knopf.textContent = t('adresse.kopiert'); } catch { melden(t('adresse.fehler')); }
  };
  return setzen;
}

function kalender() {
  offen = { art: 'kalender' };
  oeffnen(t('kalender'), `<p class="hint" id="kalHinweis">${te('kalender.hinweis')}</p>
   <div class="opts">${wahl('umfang', 'kalender', t('kalender.dieses'), true)}${wahl('umfang', 'kalender_alle', t('kalender.alle'), false)}</div>
   <div class="opts">${wahl('abo', 'alles', t('kalender.alles'), true)}${wahl('abo', 'meins', t('kalender.meins'), false)}</div>
   <div class="fld" id="kalWahl" hidden><span class="lb">${te('kalender.liste')}</span><div id="kalListe"></div></div>
   <p class="hint" id="kalWahlHinweis" hidden>${te('kalender.wahl.hinweis')}</p>${adressFeld()}${zurueck()}`);
  const gewaehlt = name => dlg.querySelector(`[name=${name}]:checked`).value;
  adresseZeigen('kalender', () => `${gewaehlt('umfang')}_${gewaehlt('abo')}`).then(setzen => {
    if (setzen) dlg.querySelectorAll('.opt input').forEach(k => {
      k.onchange = () => { $('#kalHinweis').textContent = gewaehlt('umfang') === 'kalender' ? t('kalender.hinweis') : t('kalender.alle.hinweis'); setzen(); };
    });
  });
  kalenderWahl();
}

/** Welche Arten dieses Events im eigenen Kalender-Abo erscheinen: ein Haken je Art und einer für alles, was keine Art hat.
 *  Jede Änderung gilt sofort (wie bei den Erinnerungen); scheitert schon das Laden, bleibt die Seite beim Adressfeld. */
async function kalenderWahl() {
  const pfad = `/personen/${st.ich}/kalender`;
  let stand = await api('GET', pfad, undefined, true).catch(() => null);
  if (!stand || offen?.art !== 'kalender' || !$('#kalListe')) return;
  const zeile = (name, merkmal, an) => `<label class="sw"><span>${name}</span><input type="checkbox" ${merkmal}${an ? ' checked' : ''}></label>`;
  $('#kalListe').innerHTML = stand.arten.map(a => zeile(esc(`${a.emoji} ${a.bezeichnung}`.trim()), `data-kalender-art="${a.id}"`, a.zeigen)).join('')
    + zeile(te('kalender.ohne_art'), 'data-kalender-ohne', stand.ohne_art);
  const ohne = c => 'kalenderOhne' in c.dataset;
  const eins = c => { c.checked = ohne(c) ? stand.ohne_art : !!stand.arten.find(a => String(a.id) === c.dataset.kalenderArt)?.zeigen; };
  const setzen = () => dlg.querySelectorAll('#kalListe input').forEach(eins);
  // Die Änderungen gehen nacheinander an den Dienst; erst nach der letzten ausstehenden zeigen alle Haken den
  // gespeicherten Stand. So überschreibt die Antwort auf einen früheren Haken keinen späteren.
  let kette = Promise.resolve(), ausstehend = 0;
  dlg.querySelectorAll('#kalListe input').forEach(c => {
    c.onchange = () => {
      const daten = ohne(c) ? { ohne_art: c.checked } : { arten: { [c.dataset.kalenderArt]: c.checked } };
      ausstehend++;
      kette = kette.then(() => api('PATCH', pfad, daten))
        .then(neu => { stand = neu; }, () => eins(c)) // bei einem Fehler: nur dieser Haken zurück auf den alten Zustand
        .then(() => { if (!--ausstehend) setzen(); });
    };
  });
  $('#kalWahl').hidden = $('#kalWahlHinweis').hidden = false;
}

function claude() {
  offen = { art: 'claude' };
  oeffnen(t('claude'), `<div id="claudeAnmelden"></div><p class="hint">${te('claude.hinweis', { name: ichPerson().name })}</p>${adressFeld()}<p class="hint">${te('claude.aufnehmen')}</p><div id="claudeVerbunden"></div>${zurueck()}`);
  adresseZeigen('claude', () => 'konnektor');
  claudeLaden(true);
}

// Anmeldung statt Adresse (#78): Die Abschnitte kommen nur, wenn die Anmeldung eingeschaltet ist (Angabe bei den
// Adressen); sonst bleibt der Dialog wie bisher bei der Adresse, und die App fragt die Liste gar nicht erst ab.
const claudePfad = () => `/personen/${st.ich}/claude`;
async function claudeLaden(erstes = false) {
  if (!(await adressenHolen().catch(() => null))?.anmeldung) return;
  const stand = await api('GET', claudePfad(), undefined, true).catch(() => null);
  if (!stand || offen?.art !== 'claude' || !$('#claudeVerbunden')) return;
  if (erstes) claudeAnmelden(stand.mcp);
  claudeListe(stand.liste);
}
/** Fehler direkt am Knopf, nie als Fenster. */
function amKnopf(fehler, f) {
  fehler.textContent = f.meldung || t(f.status >= 500 ? 'fehler.gestoert' : 'fehler.netz');
  fehler.hidden = false;
}
function claudeAnmelden(mcp) {
  $('#claudeAnmelden').innerHTML = `<span class="lb">${te('claude.anmelden.titel')}</span><p class="hint">${te('claude.anmelden.text')}</p>
   <button class="btn" type="button" id="codeNeu">${te('claude.code.neu')}</button><p class="knopf-fehler" id="codeFehler" role="alert" hidden></p>
   <div id="codeFeld" class="stapel" hidden><p id="code"></p><div class="addr"><span id="mcpAdresse"></span><button class="btn quiet" type="button" id="mcpKopieren">${te('adresse.kopieren')}</button></div></div>`;
  const knopf = $('#codeNeu'), fehler = $('#codeFehler'), kopieren = $('#mcpKopieren');
  knopf.onclick = async () => {
    knopf.disabled = true;
    fehler.hidden = true;
    try {
      const neu = await api('POST', claudePfad() + '/code', undefined, true);
      const uhrzeit = new Intl.DateTimeFormat(sprache, { hour: 'numeric', minute: '2-digit' }).format(new Date(neu.gueltig_bis));
      $('#code').textContent = t('claude.code.gueltig', { code: neu.code, uhrzeit });
      $('#mcpAdresse').textContent = mcp;
      kopieren.textContent = t('adresse.kopieren');
      $('#codeFeld').hidden = false;
    } catch (f) { amKnopf(fehler, f); }
    knopf.disabled = false;
  };
  kopieren.onclick = async () => {
    try { await navigator.clipboard.writeText(mcp); kopieren.textContent = t('adresse.kopiert'); } catch { melden(t('adresse.fehler')); }
  };
}
/** Je Anmeldung eine Karte mit Name, „verbunden seit“ und „zuletzt benutzt“; die Karte der Adresse steht immer da. */
function claudeListe(liste) {
  const tag = iso => new Intl.DateTimeFormat(sprache).format(new Date(iso));
  const knopf = a => `<button class="btn quiet" type="button" data-familie="${esc(a.id)}">${te('claude.trennen')}</button><p class="knopf-fehler" role="alert" hidden></p>`;
  const karte = a => `<div class="karte">${a.id === 'adresse' ? `<div><b>${te('claude.adresse.name')}</b></div>`
    : `<div><b>${esc(a.name)}</b><p class="hint">${te('claude.liste.seit', { datum: tag(a.seit) })} · ${a.zuletzt ? te('claude.liste.zuletzt', { datum: tag(a.zuletzt) }) : te('claude.liste.nie')}</p></div>`}${knopf(a)}</div>`;
  $('#claudeVerbunden').innerHTML = `<span class="lb">${te('claude.liste.titel')}</span><div id="claudeListe">${liste.length > 1 ? '' : `<p class="hint">${te('claude.liste.leer')}</p>`}${liste.map(karte).join('')}</div>`;
  dlg.querySelectorAll('#claudeListe [data-familie]').forEach(k => { k.onclick = () => trennenFragen(k); });
}
/** Rückfrage vor dem Lösen einer Verbindung nach dem Muster `ersetzenFragen`: roter Knopf, Fokus auf „Abbrechen“. */
function trennenFragen(knopf) {
  if (frage.open) return;
  knopf.nextElementSibling.hidden = true;
  const art = knopf.dataset.familie === 'adresse' ? 'adresse' : 'text';
  frage.innerHTML = `<div class="dh"><h2 id="frageTitel">${te('claude.trennen.frage')}</h2></div><div class="db"><p class="hint">${te('claude.trennen.' + art)}</p>
   <div class="stapel"><button class="btn rot" type="button" id="frageTrennen">${te('claude.trennen')}</button><button class="btn quiet" type="button" id="frageAbbrechen">${te('abbrechen')}</button></div></div>`;
  $('#frageTrennen').onclick = () => { frage.close(); trennen(knopf); };
  $('#frageAbbrechen').onclick = () => frage.close();
  frage.showModal();
  $('#frageAbbrechen').focus();
}
async function trennen(knopf) {
  const familie = knopf.dataset.familie;
  knopf.disabled = true;
  try {
    await api('DELETE', `${claudePfad()}/${encodeURIComponent(familie)}`, undefined, true);
  } catch (f) {
    knopf.disabled = false;
    if (knopf.isConnected) amKnopf(knopf.nextElementSibling, f); else melden(f.meldung || t('fehler.netz'));
    return;
  }
  melden(t('claude.getrennt'));
  if (familie === 'adresse') { adressen = null; adresseZeigen('claude', () => 'konnektor'); }
  claudeLaden();
}

// Erinnerungen kommen als Mitteilungen des Browsers (Web-Push). Jedes Gerät schaltet sie einmal ein; der Dienst
// erfährt dabei, wohin er schicken soll und in welcher Zeitzone das Gerät lebt (ein Event kennt keine).
const pushGeht = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
const istApple = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
async function pushAbo() {
  const helfer = await navigator.serviceWorker.ready;
  return helfer.pushManager.getSubscription();
}
async function geraetMelden(abo) {
  const a = abo.toJSON();
  await api('PUT', '/geraet', { endpunkt: a.endpoint, p256dh: a.keys.p256dh, auth: a.keys.auth,
    zeitzone: Intl.DateTimeFormat().resolvedOptions().timeZone }, true);
}
/** Ist dieses Gerät eingeschaltet, erfährt der Dienst bei jedem Start (und nach einem Namenswechsel), für wen es gilt. */
async function geraetAbgleichen() {
  if (!st.ich || !pushGeht() || Notification.permission !== 'granted') return;
  const abo = await pushAbo();
  if (abo) await geraetMelden(abo);
}
async function pushEin() {
  const [, { schluessel }] = await anfrage('/api/push', { cache: 'no-cache' });
  if (!schluessel) return 'fehlt';
  if (await Notification.requestPermission() !== 'granted') return 'gesperrt';
  const roh = atob(schluessel.replace(/-/g, '+').replace(/_/g, '/'));
  const helfer = await navigator.serviceWorker.ready;
  const abo = await helfer.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: Uint8Array.from(roh, c => c.charCodeAt(0)) });
  await geraetMelden(abo);
  return 'an';
}
async function pushAus() {
  const abo = await pushAbo();
  if (!abo) return;
  await api('DELETE', '/geraet', { endpunkt: abo.endpoint }, true).catch(() => {});
  await abo.unsubscribe();
}

async function erinnerungen(zustand) {
  offen = { art: 'erinnerungen' };
  const ich = ichPerson();
  if (!zustand) {
    if (!pushGeht()) zustand = istApple() && !alsApp ? 'iphone' : 'geht_nicht';
    else if (Notification.permission === 'denied') zustand = 'gesperrt';
    else zustand = Notification.permission === 'granted' && await pushAbo().catch(() => null) ? 'an' : 'aus';
    if (offen?.art !== 'erinnerungen') return; // inzwischen woanders
  }
  if (['iphone', 'gesperrt', 'geht_nicht', 'fehlt'].includes(zustand)) {
    oeffnen(t('erinnerungen'), `<p>${te('erinnerungen.' + zustand)}</p>${zustand === 'iphone' ? `<button class="btn los" type="button" data-seite="installieren">${te('erinnerungen.iphone.wie')}</button>` : ''}${zurueck()}`);
    return;
  }
  const schalter = feld => `<label class="sw"><span>${te('erinnerungen.' + feld)}</span><input type="checkbox" data-erinnerung="erinnerung_${feld}"${ich['erinnerung_' + feld] ? ' checked' : ''}></label>`;
  const oben = zustand === 'an'
    ? `<div class="an"><span>${te('erinnerungen.an')}</span><button class="btn quiet" type="button" id="pushAus">${te('erinnerungen.aus')}</button></div>`
    : `<button class="btn los" type="button" id="pushEin">${te('erinnerungen.ein')}</button><p class="hint">${te('erinnerungen.ein.hinweis')}</p>`;
  oeffnen(t('erinnerungen'), `${oben}<hr class="linie">${schalter('eintrag')}${schalter('frist')}<p class="hint">${te('erinnerungen.hinweis')}</p>${zurueck()}`);
  dlg.querySelectorAll('[data-erinnerung]').forEach(c => {
    c.onchange = () => aendern('PATCH', '/personen/' + st.ich, { [c.dataset.erinnerung]: c.checked }).catch(() => { c.checked = !c.checked; });
  });
  const knopf = $('#pushEin') || $('#pushAus');
  knopf.onclick = async () => {
    knopf.disabled = true;
    try {
      const neu = knopf.id === 'pushEin' ? await pushEin() : (await pushAus(), 'aus');
      if (offen?.art === 'erinnerungen') erinnerungen(neu);
    } catch {
      melden(t(netz === 'ohne' ? 'netz.nur_haken' : 'erinnerungen.fehler'));
      knopf.disabled = false;
    }
  };
}

/** „App installieren“: ein Knopf, wo der Browser einen anbietet; sonst der Weg dorthin in Worten. */
let einbau = null;
addEventListener('beforeinstallprompt', e => { e.preventDefault(); einbau = e; neueVersionZeigen(); });
addEventListener('appinstalled', () => { einbau = null; neueVersionZeigen(); });
function installieren() {
  offen = { art: 'installieren' };
  const kopf = text => `<div class="symbol"><img src="/app/symbol.svg" alt=""><p>${te(text)}</p></div>`;
  let html;
  if (einbau) html = `${kopf('installieren.text')}<button class="btn los" type="button" id="einbauen">${te('installieren.jetzt')}</button>`;
  else if (istApple()) html = `${kopf('installieren.iphone.text')}<ol class="schritte">${[1, 2, 3].map(n => `<li>${te('installieren.iphone.' + n)}</li>`).join('')}</ol>`;
  else html = `<p>${te('installieren.sonst')}</p>`;
  oeffnen(t('installieren'), html + zurueck());
  if (einbau) $('#einbauen').onclick = async () => { const e = einbau; einbau = null; await e.prompt(); dlg.close(); };
}

function sprachwahl() {
  offen = { art: 'sprache' };
  oeffnen(t('sprache'), `<div class="opts">${SPRACHEN.map(s => wahl('sprache', s, t('sprache.' + s), s === ichPerson().sprache)).join('')}</div>${zurueck()}`);
  dlg.querySelectorAll('[name=sprache]').forEach(k => {
    // Nach dem Speichern lädt die App Plan und Texte neu; der Dialog erscheint dann in der neuen Sprache.
    k.onchange = () => aendern('PATCH', '/personen/' + st.ich, { sprache: k.value }).catch(() => {}).then(() => { if (offen?.art === 'sprache') sprachwahl(); });
  });
}

/** „Was ist neu“ (Issue #70): alle Notizen der laufenden Version, neueste zuerst, nach Tag gruppiert. */
function wasNeu() {
  offen = { art: 'wasneu' };
  oeffnen(t('wasneu'), `<div class="wasneu" id="wasneu"></div>${zurueck()}`);
  let tag = '';
  for (const n of notizenAus(T)) {
    if (n.datum && n.datum !== tag) {
      tag = n.datum;
      const jahr = tag.slice(0, 4) === heute().slice(0, 4) ? {} : { year: 'numeric' };
      $('#wasneu').append(el('h3', teil(tag, { day: 'numeric', month: 'long', ...jahr }), 'lb trenner'));
    }
    $('#wasneu').append(el('p', n.satz), punktListe(n.punkte));
  }
  notizMerken(hoechsteNotiz(T)); // wer die Liste gelesen hat, braucht den Hinweis „Aktualisiert“ nicht mehr
}

// ---- Verwaltung: Personen, Arten, Zusatzfelder des Events (jede Änderung gilt sofort) --------------------------
const textFeld = (id, name, wert, laenge, nenner) => `<input class="in" data-id="${id}" data-text="${name}" value="${esc(wert)}" maxlength="${laenge}" aria-label="${te(nenner)}">`;
const wegKnopf = (id, name) => `<button type="button" class="weg" data-weg="${id}" aria-label="${te('entfernen', { name })}">×</button>`;
const anSchalter = (id, name, text, an) => `<label class="sw eng"><span>${te(text)}</span><input type="checkbox" data-id="${id}" data-an="${name}"${an ? ' checked' : ''}></label>`;
const neuZeile = (titel, platz, laenge, davor = '') => `<form class="fld" id="neuF"><label for="neuText">${te(titel)}</label><div class="vz">${davor}<input class="in" id="neuText" placeholder="${te(platz)}" maxlength="${laenge}"><button class="btn">${te('hinzufuegen')}</button></div></form>`;

/** Gemeinsame Bedienung der drei Dialoge: Text ändern, Schalter, Entfernen (erst der zweite Tipp), Hinzufügen. */
function verwalten(seite, pfad, neuZeichnen, neuDaten) {
  dlg.querySelectorAll('[data-text]').forEach(feld => {
    feld.onkeydown = ev => { if (ev.key === 'Enter') feld.blur(); };
    feld.onchange = async () => {
      try {
        await aendern('PATCH', `/${pfad}/${feld.dataset.id}`, { [feld.dataset.text]: feld.value });
        feld.value = feld.defaultValue = feld.value.trim();
        if (seite === 'personen') personenKreise();
      } catch { feld.value = feld.defaultValue; }
    };
  });
  dlg.querySelectorAll('[data-an]').forEach(c => {
    c.onchange = () => aendern('PATCH', `/${pfad}/${c.dataset.id}`, { [c.dataset.an]: c.checked }).catch(() => { c.checked = !c.checked; });
  });
  dlg.querySelectorAll('[data-weg]').forEach(k => {
    k.onclick = async () => {
      if (!k.dataset.sicher) { k.dataset.sicher = '1'; k.className = 'link loeschen'; k.textContent = t('entfernen.sicher'); return; }
      await aendern('DELETE', `/${pfad}/${k.dataset.weg}`).catch(() => {});
      if (!st.ich) wer(); // man hat sich selbst entfernt
      else if (offen?.art === seite) neuZeichnen();
    };
  });
  $('#neuF').onsubmit = async ev => {
    ev.preventDefault();
    const text = $('#neuText').value.trim();
    if (!text) return;
    try {
      await aendern('POST', '/' + pfad, neuDaten(text));
      if (offen?.art === seite) { neuZeichnen(); $('#neuText').focus(); }
    } catch { /* Die Meldung steht schon da (z. B. Bezeichnung vergeben). */ }
  };
}

function personen() {
  offen = { art: 'personen' };
  oeffnen(t('personen'), `<p class="hint">${te('personen.hinweis')}</p>
   <div class="vl2">${plan.personen.map(p => `<div class="vz"><button type="button" class="avk" data-kreis="${p.id}"></button>${textFeld(p.id, 'name', p.name, 60, 'personen.name')}${wegKnopf(p.id, p.name)}</div>`).join('')}</div>
   ${neuZeile('personen.neu', 'wer.neu.name', 60)}${zurueck()}`);
  verwalten('personen', 'personen', personen, name => ({ name }));
  personenKreise();
}

/** Die Kreise der Personen-Seite (nach jedem Umbenennen neu, weil sich Kürzel anderer Personen mit ändern können).
 *  Ein Tipp auf den Kreis öffnet die Emoji-Wahl für diese Person. */
function personenKreise() {
  dlg.querySelectorAll('[data-kreis]').forEach(k => {
    const id = +k.dataset.kreis, p = person(id);
    if (!p) return;
    k.innerHTML = kreis(id, { stumm: true, gross: true });
    k.setAttribute('aria-label', t('personen.emoji', { name: p.name }));
    k.onclick = () => emojiWahl(k, async zeichen => {
      await aendern('PATCH', '/personen/' + id, { emoji: zeichen }).catch(() => {});
      if (offen?.art === 'personen') personen();
    }, t('personen.emoji.keins', { kuerzel: kuerzel(id) }), t('personen.emoji', { name: p.name }));
  });
}

/** Emoji-Auswahl unter einer Zeile auf- und zuklappen; `fertig` bekommt das gewählte Emoji. Für Personen mit eigenem
 *  Text für „Kein Emoji“ und einer Überschrift. */
function emojiWahl(knopf, fertig, keinsText = t('arten.emoji.keins'), titel = '') {
  const zeile = knopf.closest('.vz'), alt = dlg.querySelector('.emgrid'), war = alt?.previousElementSibling === zeile;
  alt?.remove();
  if (war) return;
  zeile.insertAdjacentHTML('afterend', `<div class="emgrid">${titel ? `<p class="emtitel">${esc(titel)}</p>` : ''}${emojiFeld()}<button type="button" class="none" data-em="">${esc(keinsText)}</button>${EMOJIS.map(m => `<button type="button" data-em="${m}">${m}</button>`).join('')}</div>`);
  zeile.nextElementSibling.onclick = ev => { const k = ev.target.closest('[data-em]'); if (k) fertig(k.dataset.em); };
  emojiFeldBedienen(fertig);
}

function arten(neuEmoji = '⭐') {
  offen = { art: 'arten' };
  const emKnopf = (id, zeichen) => `<button type="button" class="in embtn klein" data-emoji="${id}" aria-label="${te('arten.emoji')}">${esc(zeichen)}</button>`;
  oeffnen(t('arten'), `<p class="hint">${te('arten.hinweis')}</p>
   <div class="vl2">${plan.arten.map(a => `<div class="vb"><div class="vz">${emKnopf(a.id, a.emoji)}${textFeld(a.id, 'bezeichnung', a.bezeichnung, 40, 'bezeichnung')}${wegKnopf(a.id, a.bezeichnung)}</div>${anSchalter(a.id, 'im_kalender', 'arten.kalender', a.im_kalender)}</div>`).join('')}</div>
   ${neuZeile('arten.neu', 'bezeichnung', 40, emKnopf('neu', neuEmoji))}
   ${plan.arten.length ? `<div class="fld"><span class="lb">${te('arten.schnell')}</span><div class="opts">${plan.arten.map(a => wahl('schnell', a.id, `${a.emoji} ${a.bezeichnung}`.trim(), a.id === plan.event.schnell_art)).join('')}</div></div>` : ''}${zurueck()}`);
  verwalten('arten', 'arten', arten, bezeichnung => ({ bezeichnung, emoji: neuEmoji }));
  dlg.querySelectorAll('[data-emoji]').forEach(k => {
    k.onclick = () => emojiWahl(k, async zeichen => {
      if (k.dataset.emoji === 'neu') { neuEmoji = zeichen; k.textContent = zeichen; dlg.querySelector('.emgrid').remove(); return; }
      await aendern('PATCH', '/arten/' + k.dataset.emoji, { emoji: zeichen }).catch(() => {});
      if (offen?.art === 'arten') arten(neuEmoji);
    });
  });
  dlg.querySelectorAll('[name=schnell]').forEach(k => { k.onchange = () => aendern('PATCH', '', { schnell_art: +k.value }).catch(() => {}); });
}

function felder() {
  offen = { art: 'felder' };
  oeffnen(t('felder'), `<p class="hint">${te('felder.hinweis')}</p>
   <div class="vl2">${plan.felder.map(f => `<div class="vb"><div class="vz">${textFeld(f.id, 'bezeichnung', f.bezeichnung, 40, 'bezeichnung')}${wegKnopf(f.id, f.bezeichnung)}</div>${anSchalter(f.id, 'auf_karte', 'felder.karte', f.auf_karte)}</div>`).join('')}</div>
   ${neuZeile('felder.neu', 'bezeichnung', 40)}${zurueck()}`);
  verwalten('felder', 'felder', felder, bezeichnung => ({ bezeichnung }));
}

// ---- Events: Titel und Zeitraum (nur der Anleger), Link für alle, Event wechseln, neues Event --------------------
const eventLink = (s = SCHLUESSEL) => `${location.origin}/e/${encodeURIComponent(s)}`;
const linkFeld = () => `<div class="fld"><span class="lb">${te('events.link')}</span><div class="addr"><span id="link">${esc(eventLink())}</span><button class="btn quiet" type="button" id="linkKopieren">${te('events.link.kopieren')}</button></div></div>`;
function linkBedienen() {
  const knopf = $('#linkKopieren');
  knopf.onclick = async () => {
    try { await navigator.clipboard.writeText(eventLink()); knopf.textContent = t('events.link.kopiert'); } catch { melden(t('adresse.fehler')); }
  };
}
/** Der Link in den Einstellungen: ein Tipp auf das Symbol kopiert ihn, „Kopiert“ erscheint daneben. */
const linkZeile = () => `<div class="teilen">${svg(BILD.link)}<span><b>${te('events.link')}</b><small id="link">${esc(eventLink())}</small></span><span class="da" id="linkStand" role="status"></span><button type="button" id="linkSymbol" aria-label="${te('events.link.kopieren')}">${svg(BILD.kopieren)}</button></div>`;
function linkZeileBedienen() {
  $('#linkSymbol').onclick = async () => {
    try { await navigator.clipboard.writeText(eventLink()); $('#linkStand').textContent = t('events.link.kopiert'); } catch { melden(t('adresse.fehler')); }
  };
}
const eventFelder = (titel, erster, letzter, hinweis, symbol = '') => `<div class="fld"><label for="ev-t">${te('events.feld.titel')}</label><div class="vz">${symbol}<input class="in" id="ev-t" value="${esc(titel)}" maxlength="120" required></div></div>
   <div class="row"><div class="fld"><label for="ev-a">${te('events.feld.erster')}</label><input class="in" type="date" id="ev-a" value="${erster}" required></div>
    <div class="fld"><label for="ev-b">${te('events.feld.letzter')}</label><input class="in" type="date" id="ev-b" value="${letzter}" required></div></div>
   <div class="fld"><label for="ev-m">${te('events.feld.email')} <i>· ${te('freiwillig')}</i></label><input class="in" type="email" id="ev-m" maxlength="254" autocomplete="email"><p class="hint">${hinweis}</p></div>`;
function eventEingabe() {
  const daten = { titel: $('#ev-t').value, erster_tag: $('#ev-a').value, letzter_tag: $('#ev-b').value };
  if ($('#ev-m').value.trim()) daten.email = $('#ev-m').value;
  return daten;
}

/** Emoji-Feld für das Symbol des Events: Alle im Event dürfen es ändern; ein Tipp gilt sofort, das Fenster bleibt stehen. */
const symbolKnopf = () => `<button type="button" class="in embtn klein" id="ev-em" aria-label="${te('events.symbol.vorlesen')}">${marke(plan.event.emoji)}</button>`;
function symbolBedienen() {
  const knopf = $('#ev-em');
  knopf.onclick = () => emojiWahl(knopf, async zeichen => {
    dlg.querySelector('.emgrid')?.remove();
    await aendern('PATCH', '', { emoji: zeichen }).catch(() => {});
    knopf.innerHTML = marke(plan.event.emoji);
  }, t('events.symbol.keins'), t('events.symbol'));
}

function eventTitel() {
  offen = { art: 'titel' };
  const e = plan.event, anleger = person(e.anleger);
  if (e.anleger !== st.ich) {
    oeffnen(t('events.titel'), `<div class="vz">${symbolKnopf()}<div><b>${esc(e.titel)}</b><p class="hint">${te('events.zeitraum.lang', { von: dLang(e.erster_tag), bis: dLang(e.letzter_tag) })}</p></div></div>
     <p class="hint">${anleger ? te('events.nur', { name: anleger.name }) : te('events.nur.betreiber')}</p>${linkFeld()}${zurueck()}`);
    symbolBedienen();
    return linkBedienen();
  }
  const email = te('events.email.hinweis') + (e.hat_email ? ` ${te('events.email.da')} <button type="button" class="link" id="evOhne">${te('events.email.weg')}</button>` : '');
  oeffnen(t('events.titel'), `<form id="evF" class="db-form">${eventFelder(e.titel, e.erster_tag, e.letzter_tag, email, symbolKnopf())}
    <div class="foot"><button class="btn">${te('speichern')}</button><button class="btn quiet" type="button" data-menue>${te('zurueck')}</button></div></form>
   ${linkFeld()}<button class="btn quiet" type="button" id="linkErsetzen">${te('events.ersetzen')}</button><p class="knopf-fehler" id="ersetzenFehler" role="alert" hidden></p>`);
  symbolBedienen();
  linkBedienen();
  $('#linkErsetzen').onclick = ersetzenFragen;
  $('#evF').onsubmit = async ev => {
    ev.preventDefault();
    await aendern('PATCH', '', eventEingabe()).then(() => { if (offen?.art === 'titel') einstellungen(); }).catch(() => {});
  };
  if (e.hat_email) $('#evOhne').onclick = () => aendern('PATCH', '', { email: '' }).then(() => { if (offen?.art === 'titel') eventTitel(); }).catch(() => {});
}

/** Rückfrage vor dem Ersetzen des Links; der Fokus liegt auf „Abbrechen“, weil es sich nicht zurücknehmen lässt. */
function ersetzenFragen() {
  if (frage.open) return;
  $('#ersetzenFehler').hidden = true;
  const absaetze = ['text', 'folgen', ...(plan.event.hat_email ? ['email'] : [])];
  frage.innerHTML = `<div class="dh"><h2 id="frageTitel">${te('events.ersetzen.frage')}</h2></div><div class="db">${absaetze.map(a => `<p class="hint">${te('events.ersetzen.' + a)}</p>`).join('')}
   <div class="stapel"><button class="btn rot" type="button" id="frageErsetzen">${te('events.ersetzen')}</button><button class="btn quiet" type="button" id="frageAbbrechen">${te('abbrechen')}</button></div></div>`;
  $('#frageErsetzen').onclick = () => { frage.close(); linkErsetzen(); };
  $('#frageAbbrechen').onclick = () => frage.close();
  frage.showModal();
  $('#frageAbbrechen').focus();
}
async function linkErsetzen() {
  const knopf = $('#linkErsetzen'), fehler = $('#ersetzenFehler');
  knopf.disabled = true;
  await nachtragen(); // vorgemerkte Haken noch über den alten Link
  const hatteEmail = plan.event.hat_email;
  wechselt = true; // sonst hielte die eigene Abfrage den alten Link für ungültig und räumte das Gerät leer
  try {
    const { schluessel } = await api('POST', '/link', undefined, true);
    if (!schluessel) throw new Error('antwort');
    geraetUmziehen(schluessel, hatteEmail);
    location.replace(eventLink(schluessel));
  } catch (f) {
    wechselt = false;
    frisch(); // inzwischen Abgehaktes jetzt senden, die Abfrage läuft weiter
    knopf.disabled = false;
    const text = f.status ? f.meldung || t('fehler.netz') : t('netz.nur_haken');
    if (!dlg.open || !fehler.isConnected) { melden(text); return; } // die Ansicht ist inzwischen verlassen
    fehler.textContent = text;
    fehler.hidden = false;
    fehler.scrollIntoView({ block: 'nearest' });
  }
}
/** Direkt nach dem Ersetzen: der neue Link zum Weitergeben. */
function ersetztZeigen() {
  let hatteEmail;
  try {
    if (sessionStorage.getItem('paula.ersetzt') !== SCHLUESSEL) return;
    hatteEmail = sessionStorage.getItem('paula.ersetzt.email');
    for (const k of ['paula.ersetzt', 'paula.ersetzt.email']) sessionStorage.removeItem(k);
  } catch { return; }
  offen = { art: 'ersetzt' };
  oeffnen(t('events.ersetzt'), `<p class="hint">${te('events.ersetzt.hinweis')}</p>${linkFeld()}${hatteEmail ? `<p class="hint">${te('events.ersetzt.email')}</p>` : ''}<p class="hint">${te('events.ersetzt.neu_einrichten')}</p>`);
  linkBedienen();
}

/** Seite „Event löschen“: erklärt, was verschwindet; löschen kann nur, wer das Event angelegt hat. */
function eventLoeschen() {
  offen = { art: 'loeschen' };
  const e = plan.event, anleger = person(e.anleger), darf = e.anleger === st.ich;
  const zahl = (n, eins, mehr) => te(n === 1 ? eins : mehr, { n });
  const umfang = darf ? `<p class="hint">${zahl(plan.personen.length, 'events.loeschen.person', 'events.loeschen.personen')} · ${zahl(plan.eintraege.length, 'events.loeschen.eintrag', 'events.loeschen.eintraege')}</p>` : '';
  const hinweis = darf ? '' : `<p><b>${anleger ? te('events.loeschen.hinweis', { name: anleger.name }) : te('events.loeschen.hinweis.betreiber')}</b></p>`;
  // Die Knöpfe stehen gleich unter dem Text, damit sie am iPhone nicht unter der Leiste von Safari liegen.
  oeffnen(t('events.loeschen'), `<div><b>${esc(e.titel)}</b><p class="hint">${te('events.zeitraum.lang', { von: dLang(e.erster_tag), bis: dLang(e.letzter_tag) })}</p>${umfang}</div>
   <p>${te('events.loeschen.text')}</p>${hinweis}
   <div class="foot umbruch">${darf ? `<button class="btn rot" type="button" id="evWeg">${te('events.loeschen')}</button>` : ''}<button class="btn quiet" type="button" data-menue>${te('zurueck')}</button></div>`);
  if (!darf) return;
  const knopf = $('#evWeg');
  knopf.onclick = async () => {
    // Erst der zweite Tipp löscht: Mit dem Event verschwinden alle Einträge, für alle.
    if (!knopf.dataset.sicher) { knopf.dataset.sicher = '1'; knopf.textContent = t('events.loeschen.sicher'); return; }
    wechselt = true; // die laufende Abfrage lädt nicht dazwischen neu
    try { await api('DELETE', ''); } catch { wechselt = false; return; }
    eventVergessen();
    const anderes = gemerkteEvents()[0];
    if (anderes) location.href = eventLink(anderes.s); else location.reload();
  };
}

function eventWechseln() {
  offen = { art: 'wechseln' };
  oeffnen(t('events.meine'), `<div class="menu">${gemerkteEvents().map(e => `<button data-event="${esc(e.s)}">${marke(e.emoji)}<span><b>${esc(e.titel)}</b><small>${esc(zeitraumText(e.von, e.bis))}</small></span>${e.s === SCHLUESSEL ? `<span class="da">${te('events.offen')}</span>` : ''}</button>`).join('')}</div>
   <p class="hint">${te('events.geraet')}</p><div class="foot"><button class="btn" type="button" data-seite="neu">${te('events.neu')}</button><button class="btn quiet" type="button" data-menue>${te('zurueck')}</button></div>`);
  dlg.querySelectorAll('[data-event]').forEach(k => {
    k.onclick = () => { if (k.dataset.event === SCHLUESSEL) dlg.close(); else location.href = eventLink(k.dataset.event); };
  });
}

/** Legt ein eigenes Event an und öffnet es; dort ist man sofort unter demselben Namen dabei. */
function eventNeu() {
  offen = { art: 'neu' };
  oeffnen(t('events.neu'), `<form id="evF" class="db-form">${eventFelder('', '', '', te('events.email.hinweis'))}<p class="hint">${te('events.neu.hinweis', { name: ichPerson().name })}</p>
    <div class="foot"><button class="btn">${te('events.anlegen')}</button><button class="btn quiet" type="button" data-menue>${te('zurueck')}</button></div></form>`);
  $('#ev-a').onchange = () => { if (!$('#ev-b').value) $('#ev-b').value = $('#ev-a').value; };
  $('#evF').onsubmit = async ev => {
    ev.preventDefault();
    try {
      const { event } = await api('POST', '/events', eventEingabe());
      try {
        localStorage.setItem('paula.' + event.schluessel, JSON.stringify({ ich: event.ich }));
        sessionStorage.setItem('paula.neu', event.schluessel);
      } catch { /* Ohne Speicher fragt das neue Event „Wer bist du?“. */ }
      location.href = eventLink(event.schluessel);
    } catch { /* Die Meldung steht schon da; das Formular bleibt offen. */ }
  };
  $('#ev-t').focus();
}

/** Direkt nach dem Anlegen: der Link zum Weitergeben. */
function eventAngelegt() {
  offen = { art: 'angelegt' };
  oeffnen(t('events.angelegt', { titel: plan.event.titel }), `<p class="hint">${te('events.angelegt.hinweis')}</p>${linkFeld()}<p class="hint">${te('events.angelegt.spaeter')}</p>`);
  linkBedienen();
}
function geradeAngelegt() {
  try {
    if (sessionStorage.getItem('paula.neu') !== SCHLUESSEL) return false;
    sessionStorage.removeItem('paula.neu');
    return true;
  } catch { return false; }
}

const SEITEN = { wer: () => wer(), kalender, claude, erinnerungen: () => erinnerungen(), installieren, sprache: sprachwahl, wasneu: wasNeu, personen: () => personen(), arten: () => arten(), felder: () => felder(),
  titel: eventTitel, loeschen: eventLoeschen, wechseln: eventWechseln, neu: eventNeu };

/** „Wer bist du?“: beim ersten Öffnen Pflicht, später über die Einstellungen zum Wechseln. */
function wer() {
  offen = { art: 'wer' };
  oeffnen(t('wer'), `<p class="hint">${te('wer.hinweis')}</p>
   <div class="people">${plan.personen.map(p => `<button data-ich="${p.id}">${kreis(p.id, { stumm: true })}${esc(p.name)}</button>`).join('')}</div>
   <form class="fld" id="neuF"><label for="neuName">${te('wer.neu')}</label><div class="row"><input class="in neu-name" id="neuName" placeholder="${te('wer.neu.name')}" maxlength="60"><button class="btn" id="neuBtn">${te('wer.eintragen')}</button></div></form>`, false, !!st.ich);
  const setzen = async id => {
    st.ich = id; merken();
    const soll = ichPerson()?.sprache || plan.event.sprache;
    if (soll !== sprache) await texteLaden(soll).catch(() => {});
    dlg.close(); zeichnen();
    geraetAbgleichen().catch(() => {});
  };
  dlg.querySelectorAll('[data-ich]').forEach(k => { k.onclick = () => setzen(+k.dataset.ich); });
  $('#neuF').onsubmit = async ev => {
    ev.preventDefault();
    const name = $('#neuName').value.trim();
    if (!name) return;
    try {
      const antwort = await api('POST', '/personen', { name });
      await laden({ ganz: true });
      await setzen(antwort.person.id);
    } catch { /* Die Meldung steht schon da (z. B. Name vergeben). */ }
  };
}

// ---- Start ---------------------------------------------------------------------------------------------------
$('#vSpan').onclick = () => ansicht('zeitraum');
$('#vDay').onclick = () => ansicht('tag');
$('#fBtn').onclick = filter;
$('#meBtn').onclick = einstellungen;
$('#fab').onclick = () => bearbeiten(0, st.ansicht === 'tag' ? st.tag : kid(plan.event.tage.includes(heute()) ? heute() : plan.event.tage[0]));
$('#active').onclick = e => { const k = e.target.closest('[data-aus]'); if (k) { st[k.dataset.aus] = false; merken(); zeichnen(); } };
$('#strip').onclick = e => {
  const k = e.target.closest('[data-tag]'), s = e.target.closest('[data-schritt]');
  if (e.target.closest('[data-aelter]')) vergangeneZeigen(true);
  else if (k) gehe(k.dataset.tag, true);
  else if (s) schritt(+s.dataset.schritt);
};
for (const id of ['#board', '#pager']) {
  $(id).addEventListener('click', aufKlick); $(id).addEventListener('keydown', aufTaste);
  $(id).addEventListener('pointerdown', () => { gedrueckt = true; clearTimeout(sperre); sperre = setTimeout(losgelassen, 3000); });
}
// Erst nach dem Tipp (und seinem Klick) wird nachgeholt, was inzwischen zu zeichnen war. Bleibt das Loslassen aus
// (Kontextmenü, Fenster verliert den Fokus, App im Hintergrund), löst ein Notausstieg die Sperre, spätestens nach 3 s.
let sperre;
function losgelassen() {
  clearTimeout(sperre);
  if (!gedrueckt) return;
  setTimeout(() => { gedrueckt = false; if (zeichnenOffen && !zieht) { zeichnenOffen = false; zeichnen(); } }, 0);
}
for (const name of ['pointerup', 'pointercancel', 'dragend', 'contextmenu', 'blur']) addEventListener(name, losgelassen);
document.addEventListener('visibilitychange', losgelassen);
$('#zZurueck').onclick = () => blaettern(-1);
$('#zWeiter').onclick = () => blaettern(1);
$('#zHeute').onclick = () => heuteVorn(true);
let rollt;
$('#pager').addEventListener('scroll', () => {
  clearTimeout(rollt);
  rollt = setTimeout(() => {
    const pg = $('#pager'), d = tage()[Math.round(pg.scrollLeft / pg.clientWidth)];
    if (d !== undefined && st.ansicht === 'tag' && kid(d) !== st.tag) {
      st.tag = kid(d); markieren();
      document.querySelector(`#strip [data-tag="${st.tag}"]`)?.scrollIntoView({ inline: 'nearest', block: 'nearest' });
    }
  }, 120);
});
addEventListener('resize', () => {
  if (!plan) return;
  if (st.ansicht === 'tag') { const pg = $('#pager'); pg.scrollLeft = tage().findIndex(d => kid(d) === st.tag) * pg.clientWidth; }
  titelMessen(); blaetternZeigen();
});
dlg.addEventListener('click', e => {
  const seite = e.target.closest('[data-seite]');
  if ((e.target === dlg && st.ich) || e.target.closest('[data-zu]')) verlassen();
  else if (e.target.closest('[data-menue]')) einstellungen();
  else if (seite) SEITEN[seite.dataset.seite]();
});

// Ziehen: eine Karte der Zeitraum-Ansicht auf eine andere Spalte legen verschiebt den Eintrag dorthin.
const brett = $('#board');
const ohneRahmen = () => brett.querySelectorAll('.col.over').forEach(s => s.classList.remove('over'));
function ziehenEnde() {
  zieht = null;
  ohneRahmen();
  brett.querySelector('.card.zieht')?.classList.remove('zieht');
  if (zeichnenOffen) { zeichnenOffen = false; zeichnen(); }
}
brett.addEventListener('dragstart', e => {
  const k = e.target.closest?.('.card');
  if (!k) return;
  zieht = +k.dataset.id;
  e.dataTransfer.effectAllowed = 'move';
  e.dataTransfer.setData('text/plain', k.dataset.id);
  k.classList.add('zieht');
});
brett.addEventListener('dragover', e => {
  const s = e.target.closest?.('.col');
  if (!zieht || !s) return;
  e.preventDefault(); // erlaubt das Ablegen
  e.dataTransfer.dropEffect = 'move';
  if (!s.classList.contains('over')) { ohneRahmen(); s.classList.add('over'); }
});
brett.addEventListener('dragleave', e => { if (!e.relatedTarget || !brett.contains(e.relatedTarget)) ohneRahmen(); });
brett.addEventListener('drop', e => {
  const s = e.target.closest?.('.col'), id = zieht, ziel = s && vonKid(s.dataset.tag);
  if (!id || !s) return;
  e.preventDefault();
  ziehenEnde();
  if (eintrag(id) && eintrag(id).tag !== ziel) aendern('PATCH', '/eintraege/' + id, { tag: ziel }).catch(() => {});
});
brett.addEventListener('dragend', ziehenEnde);
// Escape und die Zurück-Geste von Android. Chrome lässt `cancel` nicht jedes Mal aufhalten: Escape wird deshalb schon als
// Taste abgefangen, und ein trotzdem geschlossenes Formular geht mit seinen Eingaben wieder auf.
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && dlg.open && !frage.open && ungespeichert?.()) { e.preventDefault(); verlassen(); }
});
dlg.addEventListener('cancel', e => {
  if (e.target !== dlg) return;
  if (!st.ich) e.preventDefault();
  else if (ungespeichert?.()) { e.preventDefault(); if (e.defaultPrevented) verlassen(); } // sonst fängt `close` es auf
});
dlg.addEventListener('close', () => {
  if (ungespeichert?.()) { dlg.showModal(); verlassen(); return; }
  formularFertig();
  offen = null;
  if (plan && !st.ich) wer();
});

// ---- Neue Version (Issue #21) -----------------------------------------------------------------------------------
// Eine neue Version wartet im Hintergrund, bis man auf „Aktualisieren“ tippt (sw.js). Der Hinweis erscheint nur, wenn
// nichts Ungespeichertes offen ist: kein Dialog, kein angefangenes Schnellfeld. Er kommt wieder, sobald das zu ist.
let helfer = null, gewollt = false, spaeter = '';
// Die Anmeldung ist durch, gescheitert oder hängt länger als `HELFER_FRIST_MS`: Es gilt als geklärt, ob eine Version wartet.
let helferFest = !navigator.serviceWorker;
const HELFER_FRIST_MS = 6000; // liefert `register()` so lange nichts, wartet der Hinweis `#tipp` nicht länger (Issue #35)
const wartet = () => (helfer?.waiting && navigator.serviceWorker.controller ? helfer.waiting : null);
const eingabeOffen = () => dlg.open || [...document.querySelectorAll('.quick')].some(f => f.value.trim());
/** Fragt den Helfer; nach 1 s gilt die Antwort als leer. Trifft sie danach doch noch ein, geht sie an `verspaetet` (Issue #35). */
const helferFragen = (w, typ, verspaetet) => new Promise(fertig => {
  const kanal = new MessageChannel();
  let abgelaufen = false;
  const zeit = setTimeout(() => { abgelaufen = true; fertig(''); }, 1000);
  kanal.port1.onmessage = m => {
    const antwort = String(m.data || '');
    if (!abgelaufen) { clearTimeout(zeit); fertig(antwort); } else if (antwort) verspaetet?.(antwort);
  };
  w.postMessage({ typ }, [kanal.port2]);
});
const versionVon = w => helferFragen(w, 'version');

// Änderungsnotizen (Issue #24): `app.notiz.<n>.satz` und `.punkt.<k>` im Textkatalog. Der Hinweis zeigt die Notizen,
// die die wartende Version mehr hat als die laufende (von < n ≤ bis), neueste zuerst.
const hoechsteNotiz = katalog => Math.max(0, ...Object.keys(katalog).map(s => +(/^app\.notiz\.(\d+)\.satz$/.exec(s)?.[1] ?? 0)));
/** Die Notizen eines Katalogs mit einer Nummer über `von`, neueste zuerst. */
function notizenAus(katalog, von = 0) {
  const notizen = [];
  for (let n = hoechsteNotiz(katalog); n > von; n--) {
    const feld = f => katalog[`app.notiz.${n}.${f}`], satz = feld('satz'), punkte = [];
    for (let k = 1; feld('punkt.' + k); k++) punkte.push(feld('punkt.' + k));
    if (satz) notizen.push({ n, datum: feld('datum'), satz, punkte });
  }
  return notizen;
}
/** Liest die neuen Notizen aus dem Vorrat der wartenden Version (der laufende Helfer lieferte die alten Texte).
 *  Jeder Fehler ergibt eine leere Liste; ein Helfer vor #24 nennt seine Kennung nicht und landet ebenfalls dort.
 *  Nennt er sie erst nach der Zeitgrenze, wird sie gemerkt, und Hinweis und Einstellungen lesen neu (Issue #35). */
async function notizenDerWartenden(w, fuer) {
  try {
    const kennung = w.kennung || await helferFragen(w, 'kennung', spaet => { w.kennung = spaet; w.gelesen = null; neueVersionZeigen(); versionBlock(); });
    w.kennung ||= kennung; // nie eine inzwischen spät eingetroffene Kennung mit der leeren Antwort überschreiben
    const vorrat = 'paula-' + kennung;
    if (!await caches.has(vorrat)) return []; // nicht einfach öffnen: das legte einen leeren Vorrat an
    const katalog = await (await (await caches.open(vorrat)).match('/api/texte/' + fuer)).json();
    return notizenAus(katalog, hoechsteNotiz(T));
  } catch { return []; }
}
/** Die Notizen der wartenden Version in der Sprache der Seite: je Helfer und Sprache einmal gelesen, auch wenn
 *  Hinweis und Einstellungen zugleich fragen (Issue #35). `w.notizen` ist das Ergebnis des letzten Lesens. */
function notizenVon(w) {
  if (w.gelesen?.sprache !== sprache) {
    const lauf = w.gelesen = { sprache, notizen: notizenDerWartenden(w, sprache) };
    lauf.notizen.then(n => { if (w.gelesen === lauf) w.notizen = n; });
  }
  return w.gelesen.notizen;
}
// Notiztexte kommen nur über textContent in die Seite.
const el = (art, text, klasse) => { const e = document.createElement(art); e.textContent = text; if (klasse) e.className = klasse; return e; };
const punktListe = texte => { const l = document.createElement('ul'); l.append(...texte.map(x => el('li', x))); return l; };
const satzListe = notizen => punktListe(notizen.slice(0, 4).map(n => n.satz));
/** Die eine Zeile unter der Überschrift: der Satz der Notiz, die Zusammenfassung mehrerer oder der Standardsatz. */
const notizenKurz = notizen => notizen.length > 1 ? t('neu.mehrere', { n: notizen.length }) : notizen[0]?.satz ?? t('neu.standard');

// „Aktualisiert“ (Issue #70): War die App zu, während eine Version wartete, startet sie still mit der neuen. Dann sagt
// derselbe Hinweis einmal, was neu ist. Das Gerät merkt sich dafür die höchste gezeigte Notiz (Vorbild: Kotoba).
const NOTIZ_MERKER = 'paula.notiz'; // gilt fürs Gerät, nicht je Event
const KANNTE_PAULA = gemerkteEvents().length > 0; // beim Laden gelesen, bevor dieses Event dazukommt: Erstbesuch oder nicht
let notizGezeigt = 0; // hält bis zum Neuladen, auch wenn sich der Merker nicht schreiben lässt
let zeigtAktualisiert = false; // der Hinweis `#neu` meldet gerade die laufende Version, nicht eine wartende
function notizMerker() {
  try { return Math.max(notizGezeigt, parseInt(localStorage.getItem(NOTIZ_MERKER), 10) || 0); } catch { return notizGezeigt; }
}
function notizMerken(n) {
  notizGezeigt = Math.max(n, notizMerker());
  try { localStorage.setItem(NOTIZ_MERKER, notizGezeigt); } catch { /* privater Modus */ }
}
/** Die Notizen der laufenden Version, die auf diesem Gerät noch niemand gesehen hat. Ein neues Gerät hat nichts
 *  verpasst; ein bekanntes ohne Merker (Stand vor #70) bekommt nur die neueste. */
function verpassteNotizen() {
  const hoechste = hoechsteNotiz(T);
  if (!notizMerker()) {
    if (!KANNTE_PAULA) notizMerken(hoechste); else return notizenAus(T, hoechste - 1);
  }
  return notizenAus(T, notizMerker());
}

let neuAuf = false; // die Einzelheiten sind aufgeklappt; gilt, solange der Hinweis sichtbar bleibt
const mehrKnopf = Object.assign(el('button', '', 'neu-mehr'), { id: 'neuMehrKnopf', type: 'button' });
mehrKnopf.setAttribute('aria-controls', 'neuMehr');
mehrKnopf.onclick = () => { neuAuf = !neuAuf; neueVersionZeigen(); };
// Hinweis auf das Ablegen als App (`#tipp`, Issue #26): einmal je Gerät, nur wo es ein Angebot gibt (iPhone/iPad in Safari oder
// ein gemerktes `beforeinstallprompt` auf einem Gerät mit Berührung), und nie zugleich mit dem Versions-Hinweis.
// Er wartet deshalb beim Laden, bis der Helfer angemeldet ist (`helferFest`, höchstens `HELFER_FRIST_MS`): Eine schon wartende Version geht vor.
const TIPP_MERKER = 'paula.installhinweis'; // gilt fürs Gerät, nicht je Event
let tippErledigt = false; // getippt; hält bis zum Neuladen, auch wenn sich der Merker nicht schreiben lässt
const tippGemerkt = () => { try { return localStorage.getItem(TIPP_MERKER) === '1'; } catch { return false; } };
const tippMerken = () => { tippErledigt = true; try { localStorage.setItem(TIPP_MERKER, '1'); } catch { /* privater Modus */ } };
const istSafari = () => /Safari/.test(navigator.userAgent) && !/CriOS|FxiOS|EdgiOS|OPiOS/.test(navigator.userAgent);
function tippFaellig() {
  if (!helferFest || !plan || !sprache || !st.ich || !ichPerson() || alsApp || tippErledigt || tippGemerkt()) return false;
  const angebot = einbau ? matchMedia('(pointer: coarse)').matches : istApple() && istSafari();
  if (!angebot || eingabeOffen() || !$('#neu').hidden) return false;
  const w = wartet();
  return !w || w.notizen !== undefined; // erst wenn feststeht, was der Versions-Hinweis zeigt: kein Aufblitzen davor
}
/** Blendet den Hinweis ein oder aus; gerufen nur am Ende von `neueVersionZeigen()` und `neuVerbergen()`. */
function tippZeigen() {
  const da = tippFaellig();
  // Nur abweichende Werte setzen: Ein sichtbarer Hinweis mit role="status" wird sonst erneut angesagt (Issue #35).
  const setze = (e, was, wert) => { if (e[was] !== wert) e[was] = wert; };
  if (da) { // der Inhalt steht vor dem Einblenden, damit role="status" ihn vorliest
    setze($('#tippTitel'), 'textContent', t('installhinweis.titel'));
    setze($('#tippText'), 'textContent', t(einbau ? 'installhinweis.android' : 'installhinweis.iphone'));
    setze($('#tippSpaeter'), 'textContent', t('installhinweis.spaeter'));
    setze($('#tippInstallieren'), 'textContent', t('installhinweis.installieren'));
    setze($('#tippVerstanden'), 'textContent', t('installhinweis.verstanden'));
    setze($('#tippSpaeter'), 'hidden', !einbau);
    setze($('#tippInstallieren'), 'hidden', !einbau);
    setze($('#tippVerstanden'), 'hidden', !!einbau);
  }
  setze($('#tipp'), 'hidden', !da);
}
function neuVerbergen() {
  $('#neu').hidden = true;
  neuAuf = zeigtAktualisiert = false;
  tippZeigen();
}
async function neueVersionZeigen() {
  const w = wartet();
  if (!plan || !sprache || eingabeOffen()) return neuVerbergen(); // ohne geladene Texte gäbe es keine Notizen zu lesen
  if (!w) return aktualisiertZeigen();
  const version = w.version ??= await versionVon(w);
  const notizen = await notizenVon(w);
  if (notizen !== w.notizen) return; // überholt (Sprache gewechselt oder späte Kennung): der neuere Aufruf zeichnet
  if (wartet() !== w || eingabeOffen() || spaeter === (version || '-')) return neuVerbergen();
  hinweisZeichnen(version ? t('neu.da', { version }) : t('neu.da_ohne'), notizen, false);
}
/** Meldet einmal die laufende Version, wenn sie ohne Hinweis übernommen hat. Eine wartende Version geht vor, deshalb
 *  erst, wenn feststeht, ob eine wartet (`helferFest`). */
async function aktualisiertZeigen() {
  if (!helferFest || !st.ich || !verpassteNotizen().length) return neuVerbergen();
  const c = navigator.serviceWorker?.controller, version = c ? c.version ??= await versionVon(c) : '';
  if (wartet()) return neueVersionZeigen();
  const notizen = verpassteNotizen(); // nach dem Warten neu gelesen: Sprache und Merker können gewechselt haben
  if (eingabeOffen() || !notizen.length) return neuVerbergen();
  hinweisZeichnen(version ? t('aktualisiert', { version }) : t('aktualisiert.ohne'), notizen, true);
}
/** Füllt `#neu` und blendet ihn ein: `aktualisiert` meldet die laufende Version („OK“), sonst die wartende. */
function hinweisZeichnen(titel, notizen, aktualisiert) {
  if (!notizen.length || zeigtAktualisiert !== aktualisiert) neuAuf = false;
  zeigtAktualisiert = aktualisiert;
  const mehrere = notizen.length > 1, kurz = $('#neuKurz'), mehr = $('#neuMehr');
  $('#neuTitel').textContent = titel;
  $('#neuSatz').textContent = notizenKurz(notizen);
  // Zugeklappt (nur bei mehreren): höchstens vier Sätze und der Rest als Zahl. Aufgeklappt: je Notiz ihre Punkte, bei
  // mehreren unter ihrem Satz in fett.
  kurz.replaceChildren(...(mehrere ? [satzListe(notizen)] : []), ...(notizen.length > 4 ? [el('p', t('neu.rest', { n: notizen.length - 4 }))] : []));
  mehr.replaceChildren(...notizen.flatMap(n => [...(mehrere ? [el('p', n.satz, 'neu-kopf')] : []), punktListe(n.punkte)]));
  kurz.hidden = neuAuf || !mehrere;
  mehr.hidden = !neuAuf;
  // Der Knopf steht nur da, wenn es Einzelheiten gibt, und bleibt beim Auf- und Zuklappen an seinem Platz (Fokus).
  if (!notizen.length) mehrKnopf.remove(); else if (!mehrKnopf.isConnected) mehr.after(mehrKnopf);
  mehrKnopf.textContent = t(neuAuf ? 'neu.weniger' : 'neu.mehr');
  mehrKnopf.setAttribute('aria-expanded', neuAuf);
  $('#neuSpaeter').textContent = t('neu.spaeter');
  $('#neuSpaeter').hidden = aktualisiert;
  $('#neuLaden').textContent = t(aktualisiert ? 'aktualisiert.ok' : 'neu.laden');
  $('#neu').hidden = false;
  tippZeigen();
}

// Nachsehen lassen und „Aktualisieren“ unter der Versionszeile der Einstellungen (Issue #25). Eine wartende Version
// bleibt dort erreichbar, auch nach „Später“. Ohne angemeldeten Helfer gibt es den Block nicht.
let pruefung = ''; // solange eine Prüfung läuft: der Schlüssel ihrer Meldung
/** Setzt Statuszeile und Knopf aus dem Zustand; `meldung` ist das Ergebnis einer Prüfung, die nichts gefunden hat. */
async function versionBlock(meldung = '') {
  const w = wartet();
  if (w) w.version ??= await versionVon(w);
  if (w && sprache) await notizenVon(w);
  if (offen?.art !== 'einstellungen' || !helfer || !$('#version')) return;
  if (!$('#versionBlock')) $('#version').insertAdjacentHTML('afterend',
    '<div class="version-block" id="versionBlock"><p class="hint" id="versionStatus" role="status"></p><p class="hint" id="versionSatz" hidden></p><button class="btn" id="versionKnopf" type="button"></button></div>');
  const s = $('#versionStatus'), satz = $('#versionSatz'), k = $('#versionKnopf'), da = pruefung ? null : wartet();
  // Nur der Text wechselt, damit Fokus und Knopf stehen bleiben.
  s.textContent = pruefung ? t(pruefung) : !da ? meldung : da.version ? t('neu.da', { version: da.version }) : t('neu.da_ohne');
  // Wartet eine Version: derselbe Satz wie im Hinweis, bei mehreren Notizen darunter ihre Sätze (Issue #24).
  const notizen = da?.notizen ?? [];
  satz.textContent = da ? notizenKurz(notizen) : '';
  satz.hidden = !da;
  $('#versionBlock ul')?.remove();
  if (notizen.length > 1) satz.after(satzListe(notizen));
  k.textContent = t(da ? 'neu.laden' : 'version.pruefen');
  k.disabled = !!pruefung || gewollt; // nach dem Tipp auf „Aktualisieren“ gesperrt bis zum Neuladen, auch nach erneutem Öffnen
  k.onclick = () => { k.disabled = true; if (da) uebernehmen(); else versionPruefen(); };
}
async function versionPruefen() {
  const zeigen = schluessel => { pruefung = schluessel; versionBlock(); };
  zeigen('version.pruefe');
  const ergebnis = await helferPruefen(() => zeigen('version.laedt'));
  pruefung = '';
  versionBlock(ergebnis && t(ergebnis));
}
/** Sieht nach einer neuen Version (Kopie von `swPruefen` aus Frieda); liefert den Schlüssel der Meldung oder '', wenn eine wartet. */
async function helferPruefen(laedt) {
  if (!navigator.onLine) return 'version.offline';
  let gestoert = false;
  const nachsehen = () => helfer.update().then(() => { gestoert = false; }, () => { gestoert = true; });
  await nachsehen();
  // Läuft schon eine Prüfung des Browsers, legt er den Tipp mit ihr zusammen; sie kann sw.js vor dem neuen Stand
  // gelesen haben. Darum genau eine zweite Prüfung, die sw.js nach dem Tipp liest (Frieda #705).
  if (!helfer.installing && !helfer.waiting) await nachsehen();
  const w = helfer.installing;
  if (w) {
    laedt();
    await new Promise(fertig => {
      const zeit = setTimeout(fertig, 90e3);
      w.addEventListener('statechange', () => { if (w.state !== 'installing') { clearTimeout(zeit); fertig(); } });
    });
  }
  if (wartet()) return '';
  // Lädt der Helfer nach der Wartezeit noch oder ist sein Laden gescheitert, gibt es Neueres, nur nicht jetzt.
  return gestoert || w?.state === 'installing' || w?.state === 'redundant' ? 'version.fehler' : 'version.aktuell';
}
function uebernehmen() {
  gewollt = true;
  const w = wartet();
  if (!w) return location.reload();
  if (w.notizen?.length) notizMerken(w.notizen[0].n); // gelesen vor dem Tipp: danach nicht noch einmal „Aktualisiert“
  w.postMessage({ typ: 'uebernehmen' });
  setTimeout(() => location.reload(), 4000); // falls der Wechsel ausbleibt, lädt die Seite trotzdem neu
}
function helferAnmelden() {
  if (!navigator.serviceWorker) return;
  let neuGeladen = false;
  // Neu laden nur nach dem Tipp, nicht beim ersten Besuch (da übernimmt der Helfer nur die Seite).
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (gewollt && !neuGeladen) { neuGeladen = true; location.reload(); } });
  setTimeout(() => { if (!helferFest) { helferFest = true; neueVersionZeigen(); } }, HELFER_FRIST_MS);
  navigator.serviceWorker.register('/sw.js').then(reg => {
    helfer = reg;
    helferFest = true;
    neueVersionZeigen();
    versionBlock(); // die Einstellungen können schon offen sein
    reg.addEventListener('updatefound', () => {
      const w = reg.installing;
      w?.addEventListener('statechange', () => { if (w.state === 'installed') { neueVersionZeigen(); versionBlock(); } });
    });
    // Als App vom Startbildschirm sieht iOS selten von selbst nach: beim Zurückkehren und jede halbe Stunde,
    // höchstens einmal je Minute.
    let zuletzt = Date.now();
    const nachsehen = () => {
      if (document.visibilityState !== 'visible' || !navigator.onLine || reg.waiting || Date.now() - zuletzt < 60e3) return;
      zuletzt = Date.now();
      reg.update().catch(() => {});
    };
    document.addEventListener('visibilitychange', nachsehen);
    addEventListener('pageshow', nachsehen);
    setInterval(nachsehen, 30 * 60e3);
  }).catch(() => { helferFest = true; neueVersionZeigen(); });
}
$('#neuLaden').onclick = () => {
  if (!zeigtAktualisiert) return uebernehmen();
  notizMerken(hoechsteNotiz(T));
  neuVerbergen();
};
$('#tippVerstanden').onclick = $('#tippSpaeter').onclick = () => { tippMerken(); tippZeigen(); };
$('#tippInstallieren').onclick = async () => {
  const e = einbau;
  einbau = null; // erst leeren und merken, dann fragen: prompt() läuft genau einmal, der Hinweis ist sofort weg
  tippMerken();
  tippZeigen();
  try { await e?.prompt(); } catch { /* der Browser lehnt ab: der Merker bleibt */ }
};
$('#neuSpaeter').onclick = async () => { spaeter = (await versionVon(wartet()).catch(() => '')) || '-'; neuVerbergen(); };
dlg.addEventListener('close', () => neueVersionZeigen());
document.addEventListener('input', e => { if (e.target.closest?.('.quick')) neueVersionZeigen(); });

let nochmalStarten = false; // der Start ohne Plan ist gescheitert: im Takt der Abfrage noch einmal (Issue #74)
const frisch = () => {
  if (!plan && nochmalStarten && !document.hidden && !wechselt) return starten();
  if (!plan || document.hidden || wechselt) return;
  if (Object.keys(vorgemerkt()).length) nachtragen(); else laden({ still: true }).catch(() => {});
};
setInterval(frisch, ABFRAGE_MS);
addEventListener('online', frisch);
helferAnmelden(); // ohne ihn läuft die App wie bisher, nur nicht ohne Netz
document.addEventListener('visibilitychange', frisch);
addEventListener('focus', frisch);

document.fonts?.addEventListener('loadingdone', () => { if (plan) titelMessen(); });

const gestartet = () => {
  if (!st.ich) wer(); else if (geradeAngelegt()) eventAngelegt(); else ersetztZeigen();
  if (Object.keys(vorgemerkt()).length) nachtragen();
  geraetAbgleichen().catch(() => {});
  neueVersionZeigen();
};
const starten = () => { nochmalStarten = false; return laden({ ganz: true, still: true }).then(gestartet).catch(gescheitert); };
// Hat dieses Gerät den Link ersetzt, geht es ohne Abruf der alten Adresse zum neuen.
if (umgezogen) location.replace(eventLink(umgezogen)); else starten();
async function gescheitert(f) {
  if (f.status === 404) eventVergessen(); // das Event gibt es nicht mehr: auch nicht mehr unter „Event wechseln“
  const vorrat = (!f.status || f.status >= 500) && gemerkterPlan();
  if (vorrat) { // kein Netz oder Dienst gestört: der zuletzt geladene Plan vom Gerät
    plan = vorrat;
    ueberlagern();
    if (st.ich && !ichPerson()) st.ich = null;
    await texteLaden(ichPerson()?.sprache || plan.event.sprache).catch(() => {});
    zeichnen();
    netzZeigen(f.status ? 'gestoert' : 'ohne');
    if (!st.ich) wer();
    neueVersionZeigen();
    return;
  }
  // Statt des Plans steht ein Satz da: die Meldung des Dienstes (in der Sprache des Geräts), sonst kein Netz bzw.
  // gestört aus dem Vorrat der Texte; fehlen auch sie, bleibt der feste Ersatzsatz des Gerüsts. Bei kein Netz und
  // Störung fragt die App im Takt selbst nach.
  const h = $('#hinweis'), vorbei = f.status && f.status < 500;
  if (f.meldung || vorbei) { h.textContent = f.meldung || ''; h.hidden = !f.meldung; return; }
  if (!sprache) await texteLaden(/^en\b/i.test(navigator.language) ? 'en' : 'de').catch(() => {});
  h.textContent = t(f.status ? 'start.gestoert' : 'start.ohne_netz') || h.textContent;
  h.hidden = false;
  nochmalStarten = true;
}
