# Mini-Spec: Haken ohne Netz robuster speichern (Issue #28, Epic #29)

## Ergebnis der Prüfung (das Issue verlangt: „prüfen und, wo nötig, umstellen“)

- **Kein Umzug nach IndexedDB.** In heutigem WebKit ist IndexedDB nicht haltbarer als `localStorage`: Der Browser räumt die Daten einer Adresse als Ganzes (WebKit „Updates to Storage Policy“, https://webkit.org/?p=14403), und die Sieben-Tage-Regel für selten besuchte Seiten erfasst beide gleich (WebKit „Full Third-Party Cookie Blocking and More“, https://webkit.org/?p=10218); die abgelegte App ist davon ausgenommen (https://webkit.org/blog/11338/cname-cloaking-and-web-privacy/). Kotobas Grund für IndexedDB ist vor allem die Größe (ein ganzes Kartendeck); Paulas vorgemerkte Haken sind wenige Bytes. Ein Umzug brächte mehr Code, einen asynchronen Speicher und ein Umzugsrisiko, aber keine zusätzliche Haltbarkeit.
- **Schon vorhanden (aus Kotoba bekannt als das Wesentliche):** `nachtragen()` schickt einzeln nacheinander, streicht einen vorgemerkten Haken erst nach der Antwort des Dienstes und nur, wenn der Wunsch inzwischen nicht geändert wurde, und lässt bei fehlendem Netz oder gestörtem Dienst alles stehen.
- **Übernommen wird Friedas Bitte an den Browser,** die Daten nicht zu verdrängen (`navigator.storage.persist()`), beim Start der abgelegten App.

## Was ändert sich

- Startet Paula als abgelegte App (`alsApp`), ruft sie einmal je Start `navigator.storage.persist()` auf, wenn der Browser das kennt; das Ergebnis und ein Fehler werden ignoriert (Vorlage Frieda, `engine/vorlage.html:7102`). Im Browser-Tab wird nicht gefragt (Firefox zeigt dort einen Dialog).
- Zwei fehlende Tests für das vorhandene Verhalten kommen dazu (siehe unten), damit es abgesichert bleibt.
- Neue Notiz 3 im Katalog (Deutsch/Englisch) und Eintrag in `tests/notizen_stand.json`. Satz: „Als App abgelegt, bittet Paula dein Gerät jetzt, ihre Daten nicht wegzuräumen.“ / „When installed as an app, Paula now asks your device not to clear its data.“ Punkt 1: „So bleiben dein Plan und vorgemerkte Haken auch ohne Netz erhalten.“ / „That keeps your plan and pending ticks safe while you are offline.“
- `docs/umsetzung.md`: Abschnitt „Ohne Netz“ um die Bitte, die Begründung gegen IndexedDB mit Quellen und die Tests ergänzt.

## Was darf sich nicht ändern

- Ablage von Plan und vorgemerkten Haken (`localStorage` `paula.plan.<schlüssel>`, `paula.offen.<schlüssel>`), `nachtragen()`, `ueberlagern()`, Anzeige „Ohne Netz“.
- Im Browser-Tab kein Aufruf von `persist()`; kein sichtbarer Text, kein Dialog von Paula.
- Service Worker, Dienst, alle bestehenden Tests.

## Betroffene Dateien

`paula/web/app.js` (etwa 3 Zeilen), `paula/texte_de.py`, `paula/texte_en.py` (Notiz 3), `tests/test_oberflaeche.py`, `tests/notizen_stand.json`, `docs/umsetzung.md`.

## Inline-Tests (werden während der Umsetzung geschrieben, je erst rot)

- `test_abgelegte_app_bittet_um_dauerhaften_speicher`: als App gestartet (`display-mode: standalone` nachgestellt, `navigator.storage.persist` per Init-Skript gezählt) → genau ein Aufruf; im Browser-Tab → kein Aufruf; wirft `persist()` oder fehlt `navigator.storage`, startet die App ohne Fehler.
- `test_haken_bleibt_vorgemerkt_wenn_der_dienst_gestoert_ist`: Dienst antwortet auf den Haken mit 500 → Haken bleibt sichtbar und in `paula.offen.…`; nach Erholung des Dienstes wird nachgetragen und der Vormerker gestrichen. (Nur ergänzen, falls kein bestehender Test genau das prüft.)
- `test_haken_waehrend_des_nachtragens_erneut_umgestellt`: Antwort auf den ersten Haken verzögert, währenddessen denselben Haken zurückstellen → am Ende gilt der letzte Wunsch beim Dienst und in der Anzeige, kein Vormerker bleibt hängen. (Nur ergänzen, falls `test_haken_tipp_geht_bei_antwort_dazwischen_nicht_verloren` das nicht schon abdeckt.)
- Katalog: Notiz 3 wörtlich in beiden Sprachen (Muster wie die Tests zu Notiz 1 und 2).

## Manuelle Test-Schritte

Keine; alles automatisiert. Am echten iPhone lässt sich die Wirkung nicht beobachten (der Browser entscheidet still).
