# Kontext: Änderungsnotizen im Versions-Hinweis (Issue #24, Epic #29)

## Request Summary

Der Hinweis „Neue Version verfügbar: ‹Wort›“ sagt in einem Satz, was neu ist, und klappt auf „Mehr erfahren“ die Einzelheiten im Hinweis selbst auf; mehrere verpasste Versionen werden zusammengefasst. Entwurf A ist vom Product Owner am 6.12.2026 freigegeben (Issue #24, Kommentar „Entwurf freigegeben“, Texte wörtlich im Entwurfs-Kommentar; Bilder in `docs/artifacts/aenderungsnotizen/`).

## Related Files

| Datei | Rolle heute |
|---|---|
| `paula/web/app.js` | Abschnitt „Neue Version“: `helfer`, `wartet()`, `neueVersionZeigen()` (füllt `#neu`, fragt das Wort per `MessageChannel` `{typ:'version'}`), `uebernehmen()`; seit #25 `versionBlock()` in den Einstellungen |
| `paula/web/index.html` | `<div class="neu" id="neu" role="status" hidden><span></span><button … id="neuSpaeter"><button … id="neuLaden"></div>` |
| `paula/web/app.css` | `.neu` (fest unten, über dem Plus-Knopf am Handy) |
| `paula/web/sw.js` | Vorrat `paula-<KENNUNG>` mit Gerüst, Skript, Gestaltung, Texten beider Sprachen (`/api/texte/de`, `/api/texte/en`); antwortet auf `{typ:'version'}` mit dem Wort |
| `paula/dienst.py` | `helfer_quelltext()` setzt `KENNUNG` (`STAND_DER_APP`, Prüfsumme über App-Dateien und App-Texte) und `VERSION` (Wort) in `sw.js` ein; `app_texte` liefert alle `app.…`-Schlüssel |
| `paula/texte_de.py`, `paula/texte_en.py` | `app.neu.da`, `app.neu.da_ohne`, `app.neu.laden`, `app.neu.spaeter`, seit #25 `app.version.…` |
| `tests/test_oberflaeche.py` | Abschnitt „Neue Version“ (Chromium und WebKit), Fixtures `versionen`, `helfer_dienst` |
| `tests/test_dienst.py`, `tests/test_auslieferung.py` | Helfer-Stand, Textkatalog |

## Abgleich

Vorbild Kotoba (`client/changelog.json`, `client/src/whats-new.js`, `client/src/update.js`); Frieda und Gregor haben keine Änderungsnotizen zur App-Version.
- Je Version ein Satz (`summary`, eine Zeile) und eine Liste (`notes`), neueste zuerst.
- Notizen der WARTENDEN Version aus deren Vorrat lesen (der alte Helfer liefert sonst die alten Notizen):
  ```js
  const cache = await caches.open(`kotoba-shell-${version}`);
  const hit = await cache.match(changelogUrl);
  if (hit) return await hit.json();
  ```
  Scheitert das Lesen: leere Liste, Hinweis mit Standardsatz ohne „Mehr erfahren“.
- `notesSince(changelog, from, to)`: alle Einträge mit `from < n <= to`, neueste zuerst. Zusammenfassung: ein Eintrag → sein Satz; mehrere → „N Aktualisierungen auf einmal:“ und bis zu 4 Sätze, Rest „und N weitere, unter „Mehr erfahren““.
- Tests (Kotoba `client/test/whats-new.test.js`): übersprungene Versionen neueste zuerst ohne die vorhandene; hört bei der wartenden Version auf; nichts bei unlesbarem Log; Satz/Rest-Zählung; „changelog hat einen Eintrag für die Version, die sw.js installiert“; jeder Eintrag hat Satz (einzeilig) und Liste; keine Nummer doppelt.

## Technischer Ansatz (als Tech Lead festgelegt)

1. **Notizen im Textkatalog**, beide Sprachen, gleiche Schlüssel: `app.notiz.<n>.satz` (ein Satz, keine Zeilenumbrüche) und `app.notiz.<n>.punkt.<k>` (k = 1, 2, …), n = laufende Nummer ab 1. Die erste Notiz (n = 1) beschreibt diese Auslieferung selbst plus die beiden vorigen (#22 Kalender-Arten, #25 Aktualisieren in den Einstellungen) in einfacher Sprache, Du-Form; sinnvoll zu einem Eintrag zusammengefasst oder als n = 1 bis 3 — Spec legt fest.
2. **Kein Merker auf dem Gerät nötig:** „von“ ist die höchste Nummer im Katalog der laufenden App (ihre eigenen Texte), „bis“ die höchste im Katalog der wartenden Version. Kotobas Merker dient vor allem einem „Aktualisiert“-Blatt nach stillem Update, das hier nicht gebaut wird (vom Product Owner im Entwurf als „nicht geplant“ gezeigt). Abweichung vom Issue-Text („Merker zuletzt gezeigt“) bewusst, Begründung in der Spec.
3. **Texte der wartenden Version aus ihrem Vorrat:** `sw.js` antwortet auf `{typ:'version'}` zusätzlich mit seiner `KENNUNG`; die App öffnet `caches.open('paula-' + kennung)` und liest `/api/texte/<sprache der Person>`. Fehlt etwas: Standardsatz, ohne „Mehr erfahren“. Achtung: ältere wartende Helfer (vor dieser Version) antworten nur mit dem Wort → Standardsatz.
4. **Anzeige im Hinweis (`#neu`)** nach Entwurf A: Überschrift, Satz bzw. Zusammenfassung, „Mehr erfahren“/„Weniger“ klappt im Hinweis auf (bei mehreren: je Gruppe Satz fett, darunter die Punkte). Der Hinweis darf am Handy nicht über die Kopfzeile wachsen (aufgeklappt rollbar). Zurückhalten bei offenem Formular und Schnellfeld wie bisher. In den Einstellungen (#25) unter „Neue Version verfügbar: …“ derselbe Satz bzw. dieselbe Zusammenfassungszeile (ohne Aufklappen).
5. **Test „jede App-Version hat eine Notiz“:** Datei `tests/notizen_stand.json` ordnet `STAND_DER_APP` der höchsten Notiznummer zu (liegt außerhalb der Prüfsumme, daher kein Kreis). Ein Test schlägt fehl, wenn der aktuelle Stand fehlt, mit der Meldung, eine Notiz zu schreiben und den Stand einzutragen. Damit braucht jede Änderung an der App eine Notiz (wie bei Kotoba).
6. **Tests** im Stil der vorhandenen „Neue Version“-Tests (neuer Helfer unter derselben Adresse mit geänderten Texten per `monkeypatch`): Satz erscheint; mehrere → Zusammenfassung; „Mehr erfahren“/„Weniger“; Notizen kommen aus der wartenden Version, nicht aus der laufenden; wartender Helfer ohne Kennung bzw. leerer Vorrat → Standardsatz; Einstellungen zeigen den Satz; Englisch; Katalog-Tests (gleiche Schlüssel, Satz einzeilig, Nummern lückenlos).

## Risks

- Der Hinweis wird höher; Überdeckung von Plus-Knopf und Plan am Handy prüfen (aufgeklappt).
- Neue Pflicht für jede künftige App-Änderung (Notiz plus Stand-Eintrag) — betrifft auch andere Sitzungen; in `docs/umsetzung.md` und CLAUDE.md-nahen Hinweisen festhalten.
- Kein `style=` (CSP), Texte nur aus dem Katalog.

## Analysis

- **Type:** Feature. **Affected Files:** `paula/web/app.js`, `paula/web/app.css`, `paula/web/sw.js` (Antwort um Kennung erweitern), `paula/texte_de.py`, `paula/texte_en.py`; evtl. `paula/web/index.html`; Tests `tests/test_oberflaeche.py`, `tests/test_auslieferung.py`, `tests/test_dienst.py`, neu `tests/notizen_stand.json`; Doku `docs/umsetzung.md`.
- **Scope/Risk:** rund 110 Zeilen App-Code in 5–6 Dateien; mittleres Risiko (Weg der Versionsübernahme, nur lesend erweitert).
- **Alternative (verworfen):** eigene Datei `notizen.json` wie Kotoba statt Katalog — widerspricht der Regel „sichtbare Texte nur im Textkatalog je Sprache“.
- **Open Questions:** keine.
