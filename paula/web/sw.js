// Paula plant: der Helfer im Hintergrund (Service Worker). Er hält die App für Zeiten ohne Netz bereit und zeigt
// Erinnerungen an. Den Plan selbst und die Haken ohne Netz merkt sich die App (app.js); hier steht kein Wortlaut.

const VORRAT = 'paula-1';
const GERUEST = '/app/index.html'; // die Seite ist für jedes Event dieselbe
const DATEIEN = [GERUEST, '/app/app.js', '/app/app.css', '/app/symbol.svg', '/app/symbol-192.png',
  '/app/schriften/bricolage-grotesque-latin-wght-normal.woff2', '/app/schriften/bricolage-grotesque-latin-ext-wght-normal.woff2',
  '/app/schriften/figtree-latin-wght-normal.woff2', '/app/schriften/figtree-latin-ext-wght-normal.woff2',
  '/api/texte/de', '/api/texte/en'];
const GEDULD_MS = 4000; // bei zähem Netz lieber den Vorrat zeigen als warten

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VORRAT).then(v => v.addAll(DATEIEN.map(d => new Request(d, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(namen => Promise.all(namen.filter(n => n !== VORRAT).map(n => caches.delete(n)))).then(() => self.clients.claim()));
});

/** Erst das Netz (und den Vorrat auffrischen), sonst der Vorrat. `als` ist die Adresse, unter der die Antwort liegt. */
async function frisch(anfrage, als) {
  const vorrat = await caches.open(VORRAT), da = await vorrat.match(als);
  const netz = fetch(anfrage).then(antwort => {
    if (antwort.ok) vorrat.put(als, antwort.clone());
    return antwort;
  });
  if (!da) return netz;
  netz.catch(() => {}); // läuft im Hintergrund weiter, auch wenn der Vorrat schneller war
  return Promise.race([netz, new Promise((_, nein) => setTimeout(nein, GEDULD_MS))]).catch(() => da);
}

self.addEventListener('fetch', e => {
  const anfrage = e.request, adresse = new URL(anfrage.url);
  if (anfrage.method !== 'GET' || adresse.origin !== location.origin) return;
  if (adresse.pathname.startsWith('/e/') && !adresse.search) e.respondWith(frisch(anfrage, GERUEST));
  else if (adresse.pathname.startsWith('/app/') || adresse.pathname.startsWith('/api/texte/')) e.respondWith(frisch(anfrage, adresse.pathname));
  // Alles andere (der Plan, Änderungen, Kalender) geht unverändert ins Netz.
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
