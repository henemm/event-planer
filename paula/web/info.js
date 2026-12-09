// Infoseite unter / (Issue #40): erklärt Paula in einfacher Sprache. Wie in app.js steht hier kein
// sichtbarer Wortlaut; alle Texte kommen aus dem Textkatalog (Schlüssel app.info.…). Die Seite schreibt nichts ins Gerät.
import { $, t, te, texteLadenMitWahl } from './seite.js';

const BILDER = ['wer', 'tag', 'zeitraum', 'eintrag'];
const GESPRAECHE = [['heute', 4], ['eintragen', 4], ['offen', 2]];

/** Schlüssel des zuletzt geöffneten Events, wenn das Gerät es kennt (paula.zuletzt steht in paula.events), sonst null. */
function bekanntesEvent() {
  try {
    const zuletzt = localStorage.getItem('paula.zuletzt');
    const events = JSON.parse(localStorage.getItem('paula.events'));
    if (typeof zuletzt === 'string' && zuletzt && Array.isArray(events) && events.some(e => e && e.s === zuletzt)) return zuletzt;
  } catch { /* gesperrter oder kaputter Speicher: Gerät gilt als unbekannt */ }
  return null;
}

/** Abstand von einem Bild zum nächsten in der Galerie (Breite plus Lücke). */
function schritt(galerie) {
  const [a, b] = galerie.children;
  return b ? b.offsetLeft - a.offsetLeft : galerie.clientWidth;
}

/** Nummer des Bildes, das gerade vorn steht (ab 0). Ganz rechts zählt das letzte Bild. */
function stelle(galerie) {
  const n = galerie.children.length;
  if (galerie.scrollLeft >= galerie.scrollWidth - galerie.clientWidth - 1) return n - 1;
  return Math.min(n - 1, Math.max(0, Math.round(galerie.scrollLeft / schritt(galerie))));
}

function zaehlen() {
  const galerie = $('#galerie');
  $('#zaehler').textContent = t('info.bild.zaehler', { i: stelle(galerie) + 1, n: galerie.children.length });
}

/** Um ein Bild vor (1) oder zurück (-1); an den Enden bleibt die Galerie stehen. */
function blaettern(richtung) {
  const galerie = $('#galerie');
  const ziel = Math.min(galerie.children.length - 1, Math.max(0, stelle(galerie) + richtung));
  const ruhig = matchMedia('(prefers-reduced-motion: reduce)').matches;
  galerie.scrollTo({ left: ziel * schritt(galerie), behavior: ruhig ? 'auto' : 'smooth' });
}

const sprache = await texteLadenMitWahl();
$('#name').textContent = t('name');
for (const id of ['#linkOben', '#linkUnten']) $(id).textContent = t('info.link');
$('#titel').textContent = t('info.titel');
$('#lead').textContent = t('info.lead');
$('#keinLink').textContent = t('info.kein_link');
const event = bekanntesEvent();
$('#neu').textContent = t('info.neu');
if (event) {
  $('#zu').textContent = t('info.zu');
  $('#zu').href = '/e/' + encodeURIComponent(event);
  $('#zu').hidden = false;
  $('#neu').classList.add('quiet');  // Der Weg zu den eigenen Events führt, das neue Event steht ruhig daneben (Issue #52)
}

$('#prinzipienTitel').textContent = t('info.prinzipien');
$('#prinzipien').innerHTML = [1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => `
  <div class="info-prinzip"><h3>${te(`info.prinzip.${n}.titel`)}</h3><p>${te(`info.prinzip.${n}.text`)}</p></div>`).join('');

$('#bilderTitel').textContent = t('info.bilder');
$('#bilderEin').textContent = t('info.bilder.ein');
const galerie = $('#galerie');
galerie.setAttribute('aria-label', t('info.bilder'));
galerie.innerHTML = BILDER.map(name => `
  <figure><img src="/web/info/${name}-${sprache}.webp" alt="${te(`info.bild.${name}`)}" width="585" height="1050" loading="lazy">
    <figcaption>${te(`info.bild.${name}`)}</figcaption></figure>`).join('');
$('#zurueck').setAttribute('aria-label', t('info.bild.zurueck'));
$('#vor').setAttribute('aria-label', t('info.bild.vor'));
$('#zurueck').addEventListener('click', () => blaettern(-1));
$('#vor').addEventListener('click', () => blaettern(1));
galerie.addEventListener('keydown', ereignis => {
  const richtung = { ArrowRight: 1, ArrowLeft: -1 }[ereignis.key];
  if (!richtung) return;
  ereignis.preventDefault();
  blaettern(richtung);
});
galerie.addEventListener('scroll', zaehlen, { passive: true });
zaehlen();

$('#gespraecheTitel').textContent = t('info.gespraeche');
$('#gespraecheEin').textContent = t('info.gespraeche.ein');
$('#gespraeche').innerHTML = GESPRAECHE.map(([name, zeilen]) => `
  <div class="info-gespraech"><h3>${te(`info.gespraech.${name}.titel`)}</h3>${Array.from({ length: zeilen }, (_, i) => {
    const claude = i % 2 === 1;
    return `<div class="blase ${claude ? 'claude' : 'person'}"><small>${te(claude ? 'info.gespraech.claude'
      : `info.gespraech.${name}.person`)}</small><span>${te(`info.gespraech.${name}.${i + 1}`)}</span></div>`;
  }).join('')}</div>`).join('');

$('#schritteTitel').textContent = t('info.schritte');
$('#schritte').innerHTML = [1, 2, 3, 4].map(n => `<li>${te(`info.schritt.${n}`)}</li>`).join('');

$('#spracheText').textContent = t('info.sprache');
for (const [id, wert] of [['#spracheDe', 'de'], ['#spracheEn', 'en']]) {
  const link = $(id);
  link.textContent = t('info.sprache.' + wert);
  if (wert === sprache) link.setAttribute('aria-current', 'true');
}
