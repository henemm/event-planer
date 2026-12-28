// Paula plant: der Helfer im Hintergrund (Service Worker). Er hält die App für Zeiten ohne Netz bereit und zeigt
// Erinnerungen an. Den Plan selbst und die Haken ohne Netz merkt sich die App (app.js); hier steht kein Wortlaut.
//
// Bewährtes Muster aus Hennings anderen Web-Apps (Frieda, Gregor, Kotoba), hier als eigene Kopie (Issue #21):
//  - Der Dienst setzt den Stand der Software ein (dienst.helfer_quelltext). Jede neue Version ist damit ein neuer Helfer
//    mit eigenem Vorrat „paula-<Kennung>“; die laufende Version bedient sich nur aus ihrem eigenen Vorrat.
//  - Eine neue Version wartet, bis man in der App auf „Aktualisieren“ tippt (Nachricht „uebernehmen“). Ohne Tipp
//    übernimmt sie der Browser erst, wenn keine Seite der App mehr offen ist. Sofortiges Übernehmen tauschte die
//    Dateien unter einer laufenden Seite aus.
//  - Ein Update, das nicht vollständig geladen wurde (Funkloch), wird verworfen; die alte, vollständige Version bleibt.
//    Die erste Installation darf unvollständig sein, der Rest füllt sich beim Benutzen.
//  - Der Plan, Änderungen und der Kalender gehen nie über den Vorrat.

const KENNUNG = '__KENNUNG__'; // vom Dienst ersetzt
const VERSION = '__VERSION__'; // Versionswort, z. B. „Lamm-Lampe“; zeigt die App im Hinweis
const PRAEFIX = 'paula-';
const VORRAT = PRAEFIX + KENNUNG;
const GERUEST = '/app/index.html'; // die Seite ist für jedes Event dieselbe
const DATEIEN = [GERUEST, '/app/app.js', '/app/spur.js', '/app/app.css', '/app/symbol.svg', '/app/symbol-192.png',
  '/app/schriften/bricolage-grotesque-latin-wght-normal.woff2', '/app/schriften/bricolage-grotesque-latin-ext-wght-normal.woff2',
  '/app/schriften/figtree-latin-wght-normal.woff2', '/app/schriften/figtree-latin-ext-wght-normal.woff2',
  '/api/texte/de', '/api/texte/en'];
const ALT = 'paula-1'; // Vorrat der Fassung vor #21, die sich noch still übernommen hat

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    // Wer noch die alte, stille Fassung hat, kennt den Hinweis nicht: dort einmal still übernehmen wie bisher.
    if (await caches.has(ALT)) self.skipWaiting();
    const vorrat = await caches.open(VORRAT);
    let fehlt = 0;
    // Einzeln statt addAll: addAll bricht bei einer fehlenden Datei alles ab und sagt nicht, ob es ein Update war.
    await Promise.all(DATEIEN.map(async d => {
      try {
        const antwort = await fetch(new Request(d, { cache: 'reload' }));
        if (antwort.ok) await vorrat.put(d, antwort); else fehlt++;
      } catch { fehlt++; }
    }));
    if (fehlt && self.registration.active) {
      await caches.delete(VORRAT);
      throw new Error(`${VORRAT}: ${fehlt} Datei(en) nicht geladen, die laufende Version bleibt`);
    }
  })());
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    // Alte Vorräte nur räumen, wenn der eigene da ist (wie Gregor): ein Helfer, dessen Vorrat das System geleert hat,
    // nähme sonst auch den letzten brauchbaren mit.
    if (await (await caches.open(VORRAT)).match(GERUEST)) {
      for (const name of await caches.keys()) if (name.startsWith(PRAEFIX) && name !== VORRAT) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

self.addEventListener('message', e => {
  if (e.data?.typ === 'version') e.ports[0]?.postMessage(VERSION);
  if (e.data?.typ === 'kennung') e.ports[0]?.postMessage(KENNUNG); // die App liest daraus die Änderungsnotizen (Issue #24)
  if (e.data?.typ === 'uebernehmen') self.skipWaiting();
});

/** Erst der Vorrat dieser Version, sonst das Netz (und merken). `als` ist die Adresse, unter der die Antwort liegt. */
async function ausVorrat(anfrage, als, e) {
  const vorrat = await caches.open(VORRAT), da = await vorrat.match(als);
  if (da) return da;
  const antwort = await fetch(anfrage);
  if (antwort.ok && antwort.type === 'basic') e.waitUntil(vorrat.put(als, antwort.clone()).catch(() => {}));
  return antwort;
}

self.addEventListener('fetch', e => {
  const anfrage = e.request, adresse = new URL(anfrage.url);
  if (anfrage.method !== 'GET' || adresse.origin !== location.origin) return;
  if (adresse.pathname.startsWith('/e/') && !adresse.search) e.respondWith(ausVorrat(anfrage, GERUEST, e));
  else if (adresse.pathname.startsWith('/app/') || adresse.pathname.startsWith('/api/texte/')) e.respondWith(ausVorrat(anfrage, adresse.pathname, e));
  // Alles andere (der Plan, Änderungen, Kalender, sw.js) geht unverändert ins Netz.
});

// Erinnerungen: Titel und Text kommen fertig vom Dienst, in der Sprache der Person.
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data.json(); } catch { /* ohne Inhalt bleibt nur der Name der App */ }
  e.waitUntil(self.registration.showNotification(d.titel || 'Paula plant', {
    body: d.text || '', tag: d.marke, icon: '/app/symbol-192.png', data: { link: d.link || '' } }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const link = e.notification.data?.link;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(fenster => {
    const offen = fenster.find(f => new URL(f.url).pathname === link) || (link ? null : fenster[0]);
    if (offen) return offen.focus();
    if (link) return self.clients.openWindow(link);
  }));
});
