# Mini-Spec: „Kein Netz“ und „Dienst gestört“ trennen (Issue #74, PWA-07)

## Problem

`paula/web/app.js`, Start (`laden({ganz:true,still:true}).catch`): Ohne Plan auf dem Gerät zeigt `#hinweis` nur
eine Meldung, wenn der Dienst eine `meldung` schickt. Kein Netz ohne Vorrat oder eine Störung (502 von Nginx als HTML,
ohne `meldung`) lassen die Seite leer; bei einer Störung wird auch ein vorhandener Vorrat nicht genutzt
(Vorrat nur bei `!f.status`). Im Betrieb setzt `api()` die Zeile „Ohne Netz“ bei einer 5xx-Antwort zurück
(`if (ohneNetz) netzZeigen(false)` vor `!antwort.ok`): Die App tut so, als sei alles wieder da, obwohl der Dienst gestört ist.
Die Zeile kennt nur einen Text (`netz.ohne`).

## Was ändert sich

- Ein Zustand der Verbindung statt eines Schalters: `da`, `ohne` (kein Netz: Wurf von `fetch`, Zeitgrenze,
  `navigator.onLine === false`) oder `gestoert` (Antwort mit Status ≥ 500). Vorbild
  `unified-inbox-app:inbox/oberflaeche/app.js#netzWeg/#netzDa/#pruefen`: zurück auf `da` nur nach einer echten Antwort
  des Dienstes (Status < 500) und nur, wenn das Gerät nicht selbst „offline“ meldet.
- Die schmale Zeile oben (`#netz`, BED-03) zeigt je Zustand ihren Satz: `netz.ohne` (wie bisher) oder neu `netz.gestoert`.
- Antwortet der Dienst gestört ohne eigene Meldung, nennt die kurze Meldung unten die Störung (`fehler.gestoert`)
  statt „Keine Verbindung“.
- Start mit Plan auf dem Gerät: Vorrat auch bei Störung (Status ≥ 500), Zeile „gestört“. Das bestehende Nachfragen im
  Takt (`frisch`, alle 4 s, dazu `online`, Rückkehr in die Seite) holt den Plan, sobald der Dienst wieder antwortet.
- Start ohne Plan auf dem Gerät: An Stelle des Plans steht immer ein Satz (`#hinweis`): die Meldung des Dienstes, sonst
  `start.ohne_netz` bzw. `start.gestoert`. Die Texte kommen in der Sprache des Geräts aus dem Vorrat des Service Workers
  (`/api/texte/de|en`); fehlen auch sie, zeigt die App einen festen zweisprachigen Ersatzsatz aus dem Gerüst
  (kein leeres Feld); er ist im Normalstart unsichtbar (kein Aufblitzen). Die App fragt im selben Takt selbst nach und startet normal, sobald der Dienst den Plan schickt.
- Änderungsnotiz 19 (Projektregel: jede App-Version hat eine Notiz).

### Neue Texte (Deutsch / Englisch)

- `app.netz.gestoert`: „Paula ist gerade gestört, Haken werden nachgetragen“ / „Paula is having trouble, ticks will be sent later“
- `app.fehler.gestoert`: „Paula ist gerade gestört. Bitte gleich noch einmal versuchen.“ / „Paula is having trouble right now. Please try again in a moment.“
- `app.start.ohne_netz`: „Keine Verbindung. Paula versucht es gleich von selbst wieder.“ / „No connection. Paula will try again on her own shortly.“
- `app.start.gestoert`: „Paula ist gerade gestört. Es geht gleich von selbst weiter.“ / „Paula is having trouble right now. She will carry on by herself shortly.“
- `app.notiz.19.datum`: „2026-12-28“
- `app.notiz.19.satz`: „Paula sagt dir jetzt, ob dein Netz fehlt oder sie selbst gestört ist.“ / „Paula now tells you whether your connection is down or she is having trouble herself.“
- Ersatzsatz im Gerüst (ohne Texte, gilt für kein Netz und Störung): „Paula ist gerade nicht erreichbar. / Paula can’t be reached right now.“

## Was darf sich nicht ändern

- Verhalten bei normaler Antwort, bei 4xx (Meldung des Dienstes), Haken ohne Netz und Nachtragen.
- Unbekannter Link (404) zeigt weiter die Meldung des Dienstes.
- Service Worker, Seiten ohne Event (`seite.js`), Gestaltung der Zeile.

## Acceptance Criteria

- **AC-1:** GIVEN kein Plan auf dem Gerät und kein Netz / WHEN die App startet / THEN steht an Stelle des Plans „Keine Verbindung. Paula versucht es gleich von selbst wieder.“, die Seite ist nie leer.
- **AC-2:** GIVEN kein Plan auf dem Gerät / WHEN der Dienst beim Start 502 mit einer HTML-Seite schickt / THEN steht an Stelle des Plans „Paula ist gerade gestört. Es geht gleich von selbst weiter.“
- **AC-3:** GIVEN ein Plan liegt auf dem Gerät / WHEN der Dienst beim Start 502 mit HTML schickt / THEN zeigt die App den Plan vom Gerät und oben die Zeile „Paula ist gerade gestört, Haken werden nachgetragen“.
- **AC-4:** GIVEN die App zeigt eine Störung oder „Ohne Netz“ / WHEN der Dienst wieder normal antwortet / THEN verschwindet die Zeile bzw. der Satz von selbst, ohne Neuladen, und der Plan erscheint; ohne Plan beim Start (AC-1/AC-2) ebenso.
- **AC-5:** GIVEN die App ist geladen und „Ohne Netz“ steht oben / WHEN der Dienst mit 502 antwortet / THEN verschwindet die Zeile nicht, sondern zeigt „gestört“ (kein „wieder da“ ohne echte Antwort).
- **AC-6:** GIVEN kein Plan und keine Texte im Vorrat / WHEN beim Start kein Netz ist oder der Dienst 502 schickt / THEN steht an Stelle des Plans „Paula ist gerade nicht erreichbar. / Paula can’t be reached right now.“; im Normalstart ist dieser Satz nie sichtbar.
- **AC-7:** Alle bestehenden Tests bleiben grün; neue Texte stehen in beiden Katalogen.

## Scope

- `paula/web/app.js` (Zustand, `netzZeigen`, `api`, Start mit Nachfragen), etwa 40 Zeilen.
- `paula/web/index.html` (Ersatzsatz im Gerüst, eine Zeile), `paula/texte_de.py`, `paula/texte_en.py`.
- `tests/test_oberflaeche.py`: Browsertests zuerst rot.
- `docs/umsetzung.md`: ein Absatz.

## Test Plan

- Browsertests (Playwright, Routen): kein Netz ohne Vorrat (AC-1), 502 HTML ohne Vorrat (AC-2), 502 HTML mit Vorrat
  (AC-3), Rückkehr nach Störung und nach kein Netz, auch ohne Plan beim Start (AC-4), 502 nach „Ohne Netz“ (AC-5);
  ohne Texte im Vorrat, kein Netz und 502 (AC-6); Uhr per `page.clock` vorgespult.
- Ganze Testsammlung grün.
- Nach dem Einspielen: Dienst antwortet, Seite lädt live.

## Definition of Done

- Klarstellung (Leitstand, 28.12.2026): Ersatzsatz neutral, da er bei kein Netz und Störung gleich erscheint.
- Tests grün, eingespielt und live geprüft, Doku nachgezogen, Issue #74 mit Beleg geschlossen.
