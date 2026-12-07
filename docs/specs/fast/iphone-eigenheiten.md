# Mini-Spec: Abgelegte App auf dem iPhone – Höhe, Überrollen, Symbol, Haken (Issue #27, Epic #29)

## Ergebnis der Prüfung

Vorgabe des Tech Leads: Bewährtes aus den anderen Apps übernehmen, statt es neu zu erfinden oder erst am Gerät nachzustellen. Gelesen wurden Frieda (`engine/vorlage.html`, Abschnitt „Höhe als App vom Home-Bildschirm“), Kotoba (`client/src/viewport.js`, `client/src/ui/base.css`, `client/test/client.test.js`) und Gregor (`tests/test_pwa_maskable_icon.py`).

- **Höhenfehler:** Übernommen wird Friedas Weg, weil Paula wie Frieda fest unten stehende Teile hat (`position:fixed`): ein unsichtbarer Anker am unteren Rand wird gemessen, je Breite die größte Unterkante gemerkt, der Fehlbetrag steht in `--hoehe-fehlt`, und alles Untere rückt um ihn nach unten. Aus Kotoba stammt dieselbe Grundidee („merken statt messen“, das Maximum übergeht zu kleine Werte, 0 ist keine Messung, je Breite getrennt) und der Test dazu.
  - **Nicht übernommen: Kotobas `100lvh`.** Kotoba läuft mit Statusleiste `black-translucent` (die Seite reicht über den ganzen Bildschirm); Paula hat `default`. Ob `lvh` bei Paula den sichtbaren Bereich oder den ganzen Bildschirm meldet, lässt sich ohne Gerät nicht belegen; ein zu großer Wert schöbe alles Untere aus dem Bild. Folge: Ist die Höhe schon beim Start falsch und nie richtig gewesen, hilft diese Abhilfe nicht (Kotobas Befund vom 11.9.2026). Zeigt sich das am iPhone, wird es ein eigenes Issue.
  - **Enger als Frieda: nur iPhone.** Friedas Abhilfe gilt für jede abgelegte App. Auf Geräten mit Fenstern, deren Höhe sich bei gleicher Breite ändern darf (Computer, iPad mit Fenstern, Android im geteilten Bild), hielte sie ein kleiner gezogenes Fenster für den Fehler und schöbe Unteres aus dem Bild. Der Fehler ist nur vom iPhone bekannt; dort gibt es solche Fenster nicht.
- **Überrollen:** Kotoba setzt `overscroll-behavior: none` an `html` und `body`. Paula übernimmt es nur senkrecht (`overscroll-behavior-y`) und nur als abgelegte App: Waagerecht bleibt alles wie heute (das Brett rollt in sich, die Zurück-Geste vom Rand bleibt unberührt), und im Browser-Tab bleibt „zum Neuladen herunterziehen“ erhalten.
- **Maskierbares Symbol:** Gregors Randprüfung samt Positivkontrolle wird übernommen, ohne neue Abhängigkeit (Gregor nutzt Pillow; Paula liest die PNG-Datei mit Bordmitteln). Geprüft wird strenger als bei Gregor der Kreis mit 80 % Durchmesser (das ist die Fläche, die Android garantiert). Gerechnet liegt Paulas Zeichen bei höchstens 25 % Abstand von der Mitte (erlaubt: 40 %); am Symbol ist voraussichtlich nichts zu ändern.
- **Haken über dem Kästchen:** Nachgestellt am 7.12.2026 in Playwright-WebKit mit iPhone-Profil (macOS) und im iOS-Simulator (iOS 27.2, Safari), hell und dunkel, mit Paulas echtem Stilblatt: Der Haken liegt jeweils **im** Kästchen. Der Befund aus der Live-Prüfung zu #22 ist dort nicht nachzustellen; er kann aus dem WebKit für Linux stammen, das Kästchen anders zeichnet als das iPhone. Ein Test misst es künftig in beiden Browsern; die GitHub-Prüfung läuft unter Linux und zeigt, ob der Fehler dort besteht. Nur wenn der Test dort rot ist, wird das Stilblatt geändert (kleinster Eingriff, Aussehen auf dem iPhone unverändert).

## Was ändert sich

- **Höhe (`paula/web/app.js`, `paula/web/app.css`):** Läuft Paula als abgelegte App auf einem iPhone (`navigator.standalone === true` und „iPhone“ oder „iPod“ im User-Agent), misst sie beim Start und bei `resize`, `orientationchange`, `pageshow`, `focusin`, nach `focusout` (50 ms und 400 ms), beim Sichtbarwerden und bei `visualViewport.resize` die Unterkante eines unsichtbaren festen Ankers und setzt `--hoehe-fehlt` an `<html>`: größte je Breite gesehene Unterkante minus jetzige, ab mehr als 1 px; 0, solange ein Eingabefeld den Fokus hat (dann ist die Tastatur wirklich offen). Plus-Knopf (`.fab`), Meldung (`.meldung`) und beide Hinweise (`.neu`: `#neu`, `#tipp`, auch in der Handy-Regel) ziehen `var(--hoehe-fehlt,0px)` von ihrem Abstand nach unten ab.
- **Überrollen:** Als abgelegte App (`alsApp`, jedes Gerät) bekommt `<html>` die Klasse `als-app`; `html.als-app` und sein `body` haben `overscroll-behavior-y:none`.
- **Symbol:** nur der Test; `symbol-maske-512.png` und `werkzeuge/symbole.py` werden nur geändert, falls der Test rot ist.
- **Haken:** nur der Test; das Stilblatt nur, falls er in einem der Browser rot ist.
- **Notiz 5** in beiden Katalogen und Eintrag in `tests/notizen_stand.json`:
  - Satz: „Als App auf dem iPhone bleibt jetzt alles Untere an seinem Platz.“ / „As an app on the iPhone, everything at the bottom now stays in place.“
  - Punkt 1: „Plus-Knopf, Hinweise und Meldungen stehen auch nach dem Schließen der Tastatur am unteren Rand.“ / „The plus button, hints and messages stay at the bottom edge after the keyboard closes.“
  - Punkt 2: „Als App lässt sich die Seite nicht mehr über ihren Rand hinausziehen.“ / „As an app, the page no longer stretches past its edge when you pull it.“
- `docs/umsetzung.md`: Paket 16 und ein Abschnitt „Abgelegte App auf dem iPhone“.

## Was darf sich nicht ändern

- Im Browser-Tab und auf jedem Gerät, das kein iPhone mit abgelegter App ist: `--hoehe-fehlt` wird nie gesetzt, kein Anker im Dokument, alle Abstände wie heute.
- Als abgelegte App auf dem iPhone ohne den Fehler: `--hoehe-fehlt` ist `0px`, alles steht wie heute; Drehen (andere Breite) übernimmt keine Höhe aus dem Hochformat.
- Waagerechtes Rollen des Bretts, senkrechtes Rollen der Seite, Rollen in Dialogen (`overscroll-behavior:contain` dort bleibt).
- Aussehen der Haken, des Symbols und aller Seiten; alle bestehenden Tests.

## Betroffene Dateien

`paula/web/app.js` (etwa 25 Zeilen), `paula/web/app.css` (5 Regeln), `paula/texte_de.py`, `paula/texte_en.py`, `tests/bild.py` (neu, liest PNG), `tests/test_symbol.py` (neu), `tests/test_oberflaeche.py`, `tests/test_auslieferung.py`, `tests/notizen_stand.json`, `docs/umsetzung.md`.

## Akzeptanzkriterien

- **AC-01 (Unteres bleibt unten):** GIVEN Paula als abgelegte App auf dem iPhone, Fenster 390 × 844 / WHEN das Fenster bei gleicher Breite 60 px weniger Höhe meldet und kein Eingabefeld den Fokus hat / THEN ist `--hoehe-fehlt` `60px`, und die Unterkanten von Plus-Knopf, Meldung und Hinweis liegen auf den Pixel dort, wo sie vorher lagen (Chromium und WebKit).
- **AC-02 (Tastatur offen):** GIVEN der Zustand aus AC-01 / WHEN ein Textfeld den Fokus bekommt / THEN ist `--hoehe-fehlt` `0px`; nach dem Verlassen des Felds wieder `60px`.
- **AC-03 (Drehen):** GIVEN Paula als abgelegte App auf dem iPhone im Hochformat gemessen / WHEN das Fenster 844 × 390 meldet / THEN ist `--hoehe-fehlt` `0px`.
- **AC-04 (ohne Fehler nichts):** GIVEN (a) ein iPhone im Browser-Tab, (b) ein Android-Gerät oder Computer als abgelegte App / WHEN das Fenster kleiner wird / THEN ist `--hoehe-fehlt` nicht gesetzt, kein Anker im Dokument, und der Plus-Knopf folgt dem Fenster wie heute.
- **AC-05 (Rechenregel):** GIVEN die Messwerte 859, dann 798 bei Breite 394 / THEN bleibt 859 gemerkt (Fehlbetrag 61); in umgekehrter Reihenfolge ebenso; eine Messung mit 0 ändert nichts; eine andere Breite hat ihr eigenes Maximum (Kotobas Test, an Paula angepasst).
- **AC-06 (Überrollen):** GIVEN Paula als abgelegte App / THEN haben `html` und `body` `overscroll-behavior-y: none` und `overscroll-behavior-x: auto`, das Brett rollt waagerecht, die Seite senkrecht; im Browser-Tab ist beides `auto`.
- **AC-07 (Symbol):** GIVEN `symbol-maske-512.png` / THEN ist es 512 × 512, ohne durchsichtige Stellen, und außerhalb des Kreises mit 80 % Durchmesser trägt jeder Bildpunkt die Hintergrundfarbe; dieselbe Prüfung schlägt beim randfüllenden `symbol-512.png` an (Positivkontrolle).
- **AC-08 (Haken im Kästchen):** GIVEN „Kalender abonnieren“ und „Arten“, hell und dunkel, in WebKit mit iPhone-Profil und in Chromium / WHEN ein Haken gesetzt ist / THEN weicht außerhalb des Kästchens (1 px Spielraum) kein Bildpunkt vom Hintergrund ab; die Prüfung schlägt an, wenn der Haken künstlich über den Rand gezeichnet wird (Positivkontrolle).
- **AC-09 (Notiz 5):** GIVEN die Kataloge / THEN steht Notiz 5 wörtlich wie oben in beiden Sprachen, und `tests/notizen_stand.json` endet mit dem Stand der App und der Nummer 5.

## Manuelle Test-Schritte

Keine; alles automatisiert. Der Höhenfehler selbst tritt nur auf dem echten iPhone auf; dort bestätigt der Product Owner am Ende, dass Unteres unten bleibt (Kommentar im Issue).
