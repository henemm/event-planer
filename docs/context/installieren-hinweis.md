# Kontext: Einmaliger Hinweis „Auf den Startbildschirm legen“ (Issue #26, Epic #29)

## Request Summary

Wer seinen Namen gewählt hat, bekommt einmal je Gerät einen kleinen Hinweis unten, Paula als App abzulegen. Der Product Owner hat am 6.12.2026 entschieden: Der Hinweis wird gebaut, Entwurf A (Issue #26, Kommentar „Entwurf freigegeben“ mit allen Texten und Regeln wörtlich; Bilder in `docs/artifacts/installieren-hinweis/`).

## Related Files

| Datei | Rolle heute |
|---|---|
| `paula/web/app.js` | `installieren()` (Seite in den Einstellungen), `einbau` (gemerktes `beforeinstallprompt`), `istApple()`, `alsApp` (als App geöffnet), Abschnitt „Neue Version“ mit `#neu`, `neueVersionZeigen()`, `eingabeOffen()` (offener Dialog oder angefangenes Schnellfeld) |
| `paula/web/index.html` | `#neu` (Versions-Hinweis, `role="status"`) |
| `paula/web/app.css` | `.neu` (fest unten, am Handy über dem Plus-Knopf) |
| `paula/texte_de.py`, `paula/texte_en.py` | `app.installieren.…` |
| `tests/test_oberflaeche.py` | Tests zu „App installieren“ und Abschnitt „Neue Version“ |
| `tests/notizen_stand.json` | seit #24: jeder Stand der App braucht eine Notiz (neue Notiz n = 2 für diese Auslieferung) |

## Abgleich

**Gregor** (`frontend/src/routes/+layout.svelte:67-84, 231-235`), als Kopie übernommen:
```ts
function iosHinweisFaellig(): boolean {
  if (localStorage.getItem(IOS_HINWEIS_MERKER) === 'gesehen') return false;
  const ua = navigator.userAgent;
  const istIos = /iPad|iPhone|iPod/.test(ua);
  const istSafari = /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS/.test(ua);
  const vomStartbildschirm =
    window.matchMedia('(display-mode: standalone)').matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true;
  return istIos && istSafari && !vomStartbildschirm;
}
```
Hinweis fest unten mit `role="status"`, ein Knopf; der Merker wird erst beim Schließen gesetzt (wer nicht schließt, sieht ihn beim nächsten Start wieder); nie zwei Hinweise unten übereinander. Tests (gefälschter iPhone-Safari-User-Agent): erscheint, Schließen, bleibt weg auch nach Seitenwechsel; als App geöffnet erscheint er nicht.

**Kotoba** (`client/src/install.js`): iPad als „MacIntel mit Touch“ erkennen (`navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1`); Chromium über gemerktes `beforeinstallprompt` mit „Später“ und „Installieren“; Schreibfehler am Merker schlucken (privater Modus); nie über einer Karte oder einem Formular. Tests: bietet einem Browser-Tab an, der es noch nicht gesehen hat; sagt der installierten App nichts; einmal je Gerät.

**Frieda:** nur Text in den Einstellungen.

## Technischer Ansatz (als Tech Lead festgelegt)

1. Eigenes Element neben `#neu` (z. B. `#tipp`, gleiche Gestaltung wie der Versions-Hinweis), Inhalt aus dem Katalog: Überschrift, Satz, Knöpfe.
2. `installHinweisFaellig()`: Person gewählt; nicht `alsApp`; Merker `localStorage` `paula.installhinweis` nicht gesetzt (gilt fürs Gerät, nicht je Event); und entweder iPhone/iPad in Safari (Gregors Prüfung, iPad-Erkennung nach Kotoba bzw. vorhandenes `istApple()`) oder ein gemerktes `beforeinstallprompt` (`einbau`). Sonst (Computer ohne Angebot des Browsers, andere Browser auf dem iPhone) nie.
3. Zeigen nach dem Zeichnen des Plans und sobald `beforeinstallprompt` eintrifft; nicht bei `eingabeOffen()` (kommt nach dem Schließen bzw. Leeren); nie zusammen mit dem Versions-Hinweis: Solange `#neu` sichtbar ist oder eine Version wartet und nicht mit „Später“ weggetippt ist, bleibt der Hinweis verborgen; erscheint der Versions-Hinweis, verschwindet dieser ohne Merker.
4. Knöpfe: iPhone „Verstanden“ → Merker, weg. Android „Später“ → Merker, weg; „Installieren“ → `einbau.prompt()`, Merker, weg (auch wenn die Person im Dialog des Browsers ablehnt). Wer nichts tippt, sieht ihn beim nächsten Start wieder (wie Gregor).
5. Merker lesen und schreiben in `try/catch`.
6. Texte `app.installhinweis.…` in beiden Katalogen (Englisch nach Gregor: “Tap “Share” at the bottom, then “Add to Home Screen”. …”); neue Notiz n = 2 in einfacher Sprache und `tests/notizen_stand.json` nachtragen.
7. Tests (Chromium mit gefälschtem User-Agent; WebKit wo sinnvoll): Gregors zwei Fälle; `beforeinstallprompt` nachgestellt mit „Später“ und „Installieren“ (prompt wird genau einmal gerufen); Computer ohne Angebot: nie; Chrome auf dem iPhone (CriOS): nie; nicht über offenem Dialog und angefangenem Schnellfeld, kommt danach; nie zusammen mit dem Versions-Hinweis; ohne gewählten Namen („Wer bist du?“) nicht, nach der Wahl ja; Merker gilt auch in einem zweiten Event; Englisch; kein `style=`, axe hell/dunkel, Tippflächen 44 px.

## Risks

- Zwei feste Hinweise unten dürfen sich nie überlagern.
- `beforeinstallprompt` kommt spät oder nie; der Hinweis darf dann nicht blinken oder hängen.
- Kein `style=` (CSP), Texte nur aus dem Katalog.

## Analysis

- **Type:** Feature (nur Web-App). **Affected Files:** `paula/web/app.js`, `paula/web/index.html`, `paula/web/app.css`, `paula/texte_de.py`, `paula/texte_en.py`; Tests `tests/test_oberflaeche.py`, `tests/test_auslieferung.py`, `tests/notizen_stand.json`; Doku `docs/umsetzung.md`, `docs/produkt.md` (Abschnitt zur installierbaren App, falls vorhanden).
- **Scope/Risk:** rund 60 Zeilen App-Code in 5 Dateien; niedriges Risiko.
- **Alternativen (verworfen vom Product Owner):** eigenes Blatt (B), nicht bauen.
- **Open Questions:** keine.
