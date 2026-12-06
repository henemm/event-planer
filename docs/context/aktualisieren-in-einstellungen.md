# Kontext: „Aktualisieren“ und „Auf Neueres prüfen“ in den Einstellungen (Issue #25, Epic #29)

## Request Summary

Unter der Versionszeile der Einstellungen kann man selbst nach einer neuen Version sehen lassen; wartet eine Version (auch nach „Später“), steht dort „Aktualisieren“. Entwurf A ist vom Product Owner am 6.12.2026 freigegeben (Issue #25, Kommentar „Entwurf freigegeben“ mit allen Texten wörtlich; Bilder in `docs/artifacts/aktualisieren-in-einstellungen/`).

## Related Files

| Datei | Rolle heute |
|---|---|
| `paula/web/app.js` | `einstellungen()` zeigt `<p class="hint version" id="version">`; Abschnitt „Neue Version“: `helfer` (Registrierung), `wartet()`, `neueVersionZeigen()`, `uebernehmen()`, `helferAnmelden()`, Nachsehen höchstens einmal je Minute |
| `paula/web/app.css` | `.version`, `.neu` |
| `paula/web/sw.js` | wartet auf `{typ: 'uebernehmen'}`, antwortet auf `{typ: 'version'}` (unverändert) |
| `paula/texte_de.py`, `paula/texte_en.py` | `app.version`, `app.neu.…` |
| `tests/test_oberflaeche.py` | Abschnitt „Neue Version“ (Chromium und WebKit): Dienst liefert unter derselben Adresse einen neuen Helfer (`STAND_DER_APP`, `VERSION`, `WEB` per `monkeypatch`) |
| `docs/umsetzung.md` | Abschnitt „Neue Version ankündigen (Issue #21)“ |

## Abgleich mit den Schwester-Projekten

**Frieda** (`frieda-reist/engine/vorlage.html:6940`, `swPruefen`), wird als Kopie übernommen:

```js
async function swPruefen() {
  if (!SW_REG) return null;
  if (navigator.onLine) { try { await SW_REG.update(); } catch (e) {} }
  // Läuft schon eine Prüfung des Browsers, legt er den Klick mit ihr zusammen; sie kann sw.js vor dem neuen
  // Stand gelesen haben. Darum genau eine zweite Prüfung, die sw.js nach dem Klick liest (Issue #705).
  if (navigator.onLine && !SW_REG.installing && !SW_REG.waiting) { try { await SW_REG.update(); } catch (e) {} }
  const w = SW_REG.installing;
  if (w) {
    releaseZeige("seite.rahmen.release.laedt");
    await new Promise(fertig => {
      const zeit = setTimeout(fertig, 90000);
      w.addEventListener("statechange", () => { if (w.state !== "installing") { clearTimeout(zeit); fertig(); } });
    });
  }
  return swWartet();   // SW_REG.waiting && navigator.serviceWorker.controller ? SW_REG.waiting : null
}
```

- Knopf neben dem Versionstext, dazu eine Statuszeile mit `role="status"`; nur die Statuszeile wird ersetzt, damit Fokus und Knopf bleiben.
- Friedas Tests (`engine/tests/pwa_browser.mjs` ab Zeile 106, Chromium und WebKit; der Testserver verzögert unter `/__verz/<ms>` nur `sw.js`: Inhalt vom Eintreffen der Anfrage merken, schlafen, dann antworten):
  1. Zusammengelegte Prüfung (#705): `sw.js` um 3 s verzögern, selbst `update()` auslösen, warten bis `sw.js` angefragt ist, neue Version bereitstellen, Verzögerung aus, Knopf klicken, bis 30 s auf „Aktualisieren“ warten, klicken, neue Version läuft.
  2. Kein neuer Stand: ein Klick fragt `sw.js` genau zweimal an, danach ist kein Helfer installierend oder wartend, Meldung „Aktuell“.
  3. Ohne Netz (nur Chromium): keine Anfrage, Meldung „Ohne Netz nicht prüfbar.“
  4. Neuer Stand schon bei der ersten Prüfung: „Aktualisieren“ erscheint, nur eine Anfrage.

**Kotoba** (`client/src/screens/settings.js:218`, `waitingUpdate`): „Später“ behält die wartende Version; die Einstellungen bieten „Aktualisieren“, solange eine wartet; beim Tipp „Wird aktualisiert …“, Knopf gesperrt. Übernommen: wartende Version bleibt in den Einstellungen erreichbar, Knopf beim Tipp gesperrt. Nicht übernommen: Kasten ganz oben (Variante B, vom Product Owner verworfen).

**Gregor:** keine manuelle Prüfung.

## Risks

- Der Klick darf die Drossel „höchstens einmal je Minute“ des selbsttätigen Nachsehens nicht brauchen (der Knopf prüft immer), und das selbsttätige Nachsehen darf weiter nicht laufen, solange eine Version wartet.
- Browser ohne Service Worker (oder noch nicht angemeldet): kein Knopf, nur die Versionszeile wie heute.
- WebKit legt gleichzeitige Prüfungen zusammen (Frieda #705); deshalb die zweite Prüfung und der Test mit verzögertem `sw.js`.
- Kein `style=` im erzeugten HTML (CSP); Texte nur aus dem Katalog, beide Sprachen.

## Analysis

- **Type:** Feature (nur Web-App).
- **Affected Files:** `paula/web/app.js` (MODIFY), `paula/web/app.css` (MODIFY), `paula/texte_de.py` (MODIFY), `paula/texte_en.py` (MODIFY); Tests `tests/test_oberflaeche.py` (Abschnitt „Neue Version“), `tests/test_auslieferung.py` (Texte); Doku `docs/umsetzung.md`, `docs/produkt.md` falls dort die Version erwähnt ist.
- **Scope/Risk:** rund 60 Zeilen App-Code in 4 Dateien; niedriges bis mittleres Risiko (berührt den Weg der Versionsübernahme, aber nur lesend plus dem vorhandenen `uebernehmen()`).
- **Technical Approach:**
  1. `einstellungen()` hängt unter `#version` einen Block an: Statuszeile (`role="status"`, anfangs leer bzw. „Neue Version verfügbar: …“, wenn `wartet()`), Knopf (`Auf Neueres prüfen` bzw. `Aktualisieren`). Ohne `helfer` kein Block.
  2. `helferPruefen()` als Kopie von Friedas `swPruefen` (zweites `update()`, bis 90 s auf `installing` warten), Statuszeile „Prüfe …“ → „Neue Version wird geladen …“ → Ergebnis; Knopf währenddessen gesperrt. `navigator.onLine === false`: keine Anfrage, „Ohne Netz nicht prüfbar.“ Scheitert `update()` mit Fehler und nichts wartet: „Gerade nicht prüfbar. Bitte später noch einmal.“
  3. Wartet eine Version: Wort wie im Hinweis per `MessageChannel` erfragen (vorhandene Funktion wiederverwenden), Knopf ruft das vorhandene `uebernehmen()`; beim Tipp gesperrt.
  4. Wartet schon beim Öffnen der Einstellungen eine Version (auch nach „Später“), steht sofort „Aktualisieren“ da.
  5. Texte `app.version.pruefen`, `.pruefe`, `.laedt`, `.aktuell`, `.offline`, `.fehler` in beiden Katalogen; „Neue Version verfügbar…“ und „Aktualisieren“ nutzen die vorhandenen `app.neu.…`. Englisch nach Frieda: „Check for newer version“, „Checking …“, „Downloading the new version …“, „Up to date: there is no newer version.“, „Can't check while offline.“, „Can't check right now. Please try again later.“
  6. Tests als Kopie von Friedas vier Fällen, im Stil der vorhandenen „Neue Version“-Tests (Chromium und WebKit, Verzögerung von `sw.js` im Dienst der Bühne), dazu: wartet nach „Später“ → Einstellungen zeigen „Aktualisieren“ und der Tipp lädt die neue Version.
- **Alternative (verworfen):** Variante B, Kasten oben (Kotoba).
- **Dependencies:** keine. **Open Questions:** keine.
