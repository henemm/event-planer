# Mini-Spec: Infoseite führt zum eigenen Event (Issue #52)

Die offene Seite `/neu` („Dein eigenes Event“, mit Bremsen und Telegram-Meldung, #39 und #42) ist fertig und live.
Es fehlt nur der Weg dorthin von der Infoseite unter `/` (#40). Product Owner, 9.12.2026: „Ich möchte, dass jede
Person auf paula.henemm.com die Möglichkeit hat, ein eigenes Event zu starten.“ Nichts an `/neu` ändert sich.

## Was ändert sich

- `info.html`: in der ersten Karte die Knopfzeile `.info-knoepfe` ist immer sichtbar und enthält den Link
  `#neu` auf `/neu`; `#zu` („Zu deinen Events“) bleibt darin und erscheint nur bei bekanntem Gerät.
- `info.js`: setzt den Wortlaut von `#neu` aus `app.info.neu`. Neues Gerät: `#neu` ist ein gefüllter Knopf (`btn`).
  Bekanntes Gerät: zuerst „Zu deinen Events“ (gefüllt), daneben `#neu` als ruhiger Knopf (`btn quiet`).
- Textkataloge (de, en):
  - neu `app.info.neu`: „Eigenes Event anlegen“ / „Create your own event“ (Name aus dem Plan zu #40).
  - `app.info.kein_link`: „Du hast einen Link zu einem Event bekommen? Öffne ihn, dann bist du dabei. Sonst legst du
    hier dein eigenes Event an.“ / „Been sent a link to an event? Open it and you're in. Otherwise, create your own
    event here.“
  - `app.info.schritt.1`: „Öffne den Link, den du zu einem Event bekommen hast, oder leg mit „Eigenes Event anlegen“
    dein eigenes an.“ / „Open the link you were sent for an event, or create your own with “Create your own event”.“
  - Schritte 2 bis 4 bleiben.
- `docs/umsetzung.md`: Abschnitt zur Infoseite um den Knopf ergänzt; Hinweis „kein Verweis auf /neu“ entfällt.

## Was darf sich nicht ändern

- `/neu`, `/api/neu`, Bremsen, Telegram-Meldung.
- Die übrige Infoseite (Prinzipien, Bilder, Gespräche, Fuß, Sprachwahl); die Infoseite schreibt nichts ins Gerät.
- „Zu deinen Events“ erscheint weiter nur bei bekanntem Gerät und führt nach `/e/<schlüssel>`.

## Acceptance Criteria

- **AC-1:** GIVEN ein neues Gerät, Deutsch, 390×844 WHEN `/` geöffnet wird THEN steht in der ersten Karte über
  „So funktioniert Paula“ ein sichtbarer gefüllter Knopf „Eigenes Event anlegen“ mit `href="/neu"`, kein
  „Zu deinen Events“, und der Satz darunter lautet wie oben; Schritt 1 lautet wie oben.
- **AC-2:** GIVEN ein bekanntes Gerät (`paula.events`, `paula.zuletzt`) WHEN `/` geöffnet wird THEN stehen
  „Zu deinen Events“ (zuerst, gefüllt, `/e/<schlüssel>`) und „Eigenes Event anlegen“ (ruhig, `/neu`) in der ersten Karte; daneben, am schmalen Handy darunter.
- **AC-3:** GIVEN Englisch (`?sprache=en`) WHEN geöffnet THEN heißt der Knopf „Create your own event“, Satz und
  Schritt 1 englisch wie oben.
- **AC-4:** GIVEN die Infoseite WHEN „Eigenes Event anlegen“ angetippt wird THEN öffnet sich „Dein eigenes Event“
  (`/neu`), und dort lässt sich ein Event anlegen (Ende-zu-Ende im Browser).
- **AC-5:** Die bestehenden Tests der Infoseite und von `/neu` bleiben grün (angepasst nur an die neuen Wortlaute).

## Scope

- `paula/web/info.html`, `paula/web/info.js`, `paula/texte_de.py`, `paula/texte_en.py` (App-Code, etwa 20 Zeilen)
- `tests/test_oberflaeche.py` (Tests), `docs/umsetzung.md` (Doku)

## Test Plan

- Browser-Tests in `tests/test_oberflaeche.py` (Playwright, Handybreite): AC-1 bis AC-3 an der Infoseite,
  AC-4 als Weg Infoseite → Knopf → `/neu` → Event anlegen → Event offen.
- Bestehende Tests der Infoseite an die neuen Wortlaute angepasst (AC-5), ganze Testsuite grün.
- Abnahme live nach dem Einspielen mit Chromium 390×844 als neues und als bekanntes Gerät, Test-Event danach löschen.

## Definition of Done

- Tests zuerst rot, dann grün; ganze Testsuite grün.
- Live eingespielt (vorher gesichert), Abnahme im Browser belegt, Test-Event gelöscht.
- Issue #52 mit Ergebnis kommentiert und geschlossen.
