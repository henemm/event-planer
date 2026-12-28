# Mini-Spec: „Stand von …“ an gespeicherten Daten (Issue #76, PWA-16)

## Problem

`paula/web/app.js` legt den zuletzt geladenen Plan in `localStorage` (`paula.plan.<Schlüssel>`) und zeigt ihn ohne Netz oder
bei einer Störung wieder an. Wie alt er ist, sieht der Nutzer nicht: Er kann nicht unterscheiden, ob der Plan von eben
oder von vor Wochen stammt. Der Plan wird zwar als Ganzes ersetzt (ein `setItem`) und ist je Event getrennt (Schlüssel
= geheimer Link), hat aber keine Altersgrenze.

## Was ändert sich

- Der Vorrat trägt seinen Abrufzeitpunkt: `paula.plan.<Schlüssel>` hält `{"v":2,"abgerufen":<ISO-Zeit>,"plan":{…}}` in
  einem einzigen `setItem` (ganz oder gar nicht, Vorbild `unified-inbox-app:inbox/oberflaeche/vorrat.js#ersetzen`). Alte
  Vorräte (der Plan selbst, ohne Hülle) werden weiter gelesen und gelten als „Stand unbekannt“, bis der nächste Abruf gelingt.
- Jeder gelungene Abruf, auch „nichts Neues“ (304), setzt den Zeitpunkt neu (bei 304 höchstens einmal je Minute
  geschrieben).
- Zeigt die App wegen fehlendem Netz oder Störung Daten vom Gerät, steht unter der Zeile `#netz` (BED-03) eine zweite
  schmale Zeile `#stand`: „Stand von Mo., 28.12., 14:05“ (Ortszeit des Geräts, Sprache der App). Ist der Stand
  unbekannt, bleibt die Zeile weg. Sobald das Netz zurück ist, verschwindet sie mit `#netz`.
- Altersgrenze (verlangt von PWA-16: „Der Vorrat ist … im Alter begrenzt“, Epic #72, vom PO freigegeben): Ein Vorrat, der älter als 30 Tage ist, wird nicht mehr gezeigt und beim Lesen gelöscht; die App verhält
  sich dann wie ohne Plan auf dem Gerät (Satz „Keine Verbindung …“).
- Änderungsnotiz 21.

### Neue Texte (Deutsch / Englisch)

- `app.stand`: „Stand von {wann}“ / „As of {wann}“
- `app.notiz.21.datum`: „2026-12-28“
- `app.notiz.21.satz`: „Ohne Netz zeigt Paula dir jetzt, wie alt der Plan auf deinem Gerät ist.“ / „Offline, Paula now shows how old the plan on your device is.“
- `app.notiz.21.punkt.1`: „Unter der Zeile „Ohne Netz“ steht dann „Stand von …“ mit Tag und Uhrzeit.“ / „Under the “Offline” line you now see “As of …” with day and time.“

## Was darf sich nicht ändern

- Text und Verhalten der Zeile `#netz` (bestehende Tests), Haken ohne Netz, Nachtragen, Service Worker.
- Pläne anderer Events: Schlüssel je Event unverändert.

## Acceptance Criteria

- **AC-1:** GIVEN die App hat den Plan geladen / WHEN der Vorrat gelesen wird / THEN steht in einem einzigen Eintrag der Plan samt Abrufzeitpunkt (nicht älter als eine Minute).
- **AC-2:** GIVEN ein Vorrat mit Stand 27.12. 14:05 Ortszeit / WHEN die App ohne Netz startet / THEN zeigt sie den Plan vom Gerät, die Zeile „Ohne Netz …“ und darunter „Stand von So., 27.12., 14:05“.
- **AC-3:** GIVEN dasselbe bei gestörtem Dienst (502) / THEN dieselbe Stand-Zeile unter „Paula ist gerade gestört …“; in Englisch „As of …“.
- **AC-4:** GIVEN „Ohne Netz“ mit Stand-Zeile / WHEN das Netz zurück ist / THEN verschwinden beide Zeilen ohne Neuladen.
- **AC-5:** GIVEN ein Vorrat ohne Hülle (alter Stand) / WHEN die App ohne Netz startet / THEN zeigt sie den Plan und keine Stand-Zeile.
- **AC-6:** GIVEN ein Vorrat, der 31 Tage alt ist / WHEN die App ohne Netz startet / THEN zeigt sie nicht den Plan, sondern „Keine Verbindung. Paula versucht es gleich von selbst wieder.“; der Vorrat ist gelöscht.
- **AC-7:** Alle bestehenden Tests bleiben grün; neue Texte stehen in beiden Katalogen; die Notiz ist gezählt.

## Scope

- `paula/web/app.js` (`planMerken`, `gemerkterPlan`, `laden`, `netzZeigen`, `gescheitert`), etwa 35 Zeilen.
- `paula/web/index.html` (eine Zeile), `paula/web/app.css` (eine Regel), Kataloge, `tests/notizen_stand.json`.
- `tests/test_oberflaeche.py`: Browsertests zuerst rot. `docs/umsetzung.md`: ein Absatz.

## Test Plan

- Browsertests (Playwright, `set_offline`, Routen, Vorrat per `localStorage` gesetzt): AC-1 bis AC-6.
- Betroffene Tests (Ohne Netz, Störung, Notizen) laufen mit.

## Definition of Done

- Tests grün, eingespielt und live geprüft, Doku nachgezogen, Beleg am Issue, Issue #76 geschlossen.
