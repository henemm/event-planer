# Mini-Spec: Feinschliff an den Hinweisen unten (Issue #35)

Teil von Epic #29. Gesammelte kleine Befunde der Gegenprüfungen zu #22, #24 und #26. Ein Schritt, ein Pull Request.

## Was ändert sich

- **Teil 1, Hinweis „Paula plant als App“ (`#tipp`):** `tippZeigen()` schreibt Titel, Text, Knopftexte und die
  Sichtbarkeit der Knöpfe nur noch, wenn der Wert abweicht. Ein sichtbarer Hinweis wird bei `appinstalled`, einem
  zweiten `beforeinstallprompt` oder einem Leerzeichen im Schnellfeld nicht mehr angefasst.
- **Teil 2a, Änderungsnotizen bei Sprachwechsel:** Die Notizen der wartenden Version werden je Helfer und Sprache
  gemerkt. Wechselt die Sprache der Person, während eine Version wartet, liest die App sie in der neuen Sprache neu
  und zeichnet Hinweis und Block in den Einstellungen sofort neu, ohne Neuladen.
- **Teil 2b, späte Antwort auf `kennung`:** Antwortet der wartende Helfer erst nach der Zeitgrenze von 1 s, wird die
  verspätete Antwort angenommen: Die App merkt sich die Kennung, liest die Notizen neu und zeigt sie. Ein Helfer, der
  nie antwortet (Stand vor #24), bleibt beim Standardsatz und wird nicht bei jedem Aufruf neu gefragt.
- **Teil 3, Anmeldung des Helfers hängt:** Liefert `navigator.serviceWorker.register()` nach 6 s weder Ergebnis noch
  Fehler, gilt für den Hinweis „Paula plant als App“ als geklärt, dass keine Version wartet (`helferFest`). Meldet
  sich der Helfer später doch, läuft alles wie bisher (eine wartende Version verdrängt den Hinweis im selben Schritt).
- **Teil 4, Tests:** `test_unterpunkte_und_haken_in_der_leseansicht`, `test_app_haelt_sich_ueber_den_stand_zaehler_aktuell`
  und `test_offene_leseansicht_zieht_nach` warten auf den Zustand (`warte_bis`, großzügige Frist fürs Nachziehen)
  statt sofort oder nach fester Zeit zu prüfen.
- **Änderungsnotiz 4** in beiden Textkatalogen und neuer Eintrag in `tests/notizen_stand.json`:
  - de: Satz „Die Hinweise unten verhalten sich in seltenen Fällen sauberer.“, Punkt 1 „Stellst du die Sprache um,
    wechselt der Hinweis auf eine neue Version sofort mit.“, Punkt 2 „Der Hinweis „Paula plant als App“ erscheint
    auch, wenn dein Gerät beim Start hängt.“
  - en: Satz „The hints at the bottom behave more cleanly in rare cases.“, Punkt 1 „When you change the language, the
    hint about a new version switches right away.“, Punkt 2 „The hint “Paula plant as an app” also appears when your
    device stalls on start.“
- `docs/umsetzung.md`: die Abschnitte zu #24 und #26 nachgezogen (bekannte Grenze „Sprachwechsel“ entfällt,
  Zeitgrenze der Anmeldung, späte Kennung).

## Was darf sich nicht ändern

- Aussehen, Wortlaut und Reihenfolge der zwei Hinweise und des Blocks in den Einstellungen.
- Nie beide Hinweise zugleich; kein Aufblitzen von `#tipp` vor dem Versions-Hinweis, auch bei später Anmeldung (1,5 s).
- Der Inhalt von `#tipp` steht vor dem Einblenden (`role="status"`).
- `sw.js` und die Antworten des Helfers auf `version` und `kennung`.
- Alle bestehenden Tests bleiben grün, unverändert bis auf die drei aus Teil 4.

## Acceptance Criteria

- **AC-01 (Sichtbarer App-Hinweis bleibt unberührt):** GIVEN ein Android-Gerät mit Angebot des Browsers, der Hinweis
  `#tipp` ist sichtbar WHEN ein zweites `beforeinstallprompt` eintrifft und im Schnellfeld zwei Leerzeichen getippt
  werden THEN zählt ein MutationObserver auf `#tipp` (Kinder, Text, Attribute) 0 Änderungen, und der Hinweis steht
  unverändert da. Test: `tests/test_oberflaeche.py::test_sichtbarer_app_hinweis_wird_nicht_neu_gesetzt`.
- **AC-02 (Abweichender Wert wird gesetzt):** GIVEN iPhone-Safari, `#tipp` zeigt den iPhone-Text mit „Verstanden“
  WHEN das Angebot des Browsers eintrifft THEN zeigt der Hinweis den Android-Text mit „Später“ und „Installieren“.
  Test: derselbe Test, zweiter Teil.
- **AC-03 (Sprachwechsel bei wartender Version):** GIVEN eine Version mit drei neuen Notizen wartet, der Hinweis ist
  deutsch WHEN Idas Sprache im Dienst auf Englisch gestellt wird und die App nachzieht (ohne Neuladen) THEN zeigt der
  Hinweis „New version available: Lamm-Lampe“, „3 updates at once:“, die englischen Sätze neueste zuerst und „More
  info“; aufgeklappt stehen die englischen Punkte; in den Einstellungen steht unter `#versionSatz` dieselbe englische
  Zeile mit den englischen Sätzen. Test: `test_notizen_wechseln_mit_der_sprache_ohne_neuladen` (Chromium und WebKit).
- **AC-04 (Späte Kennung):** GIVEN die wartende Version antwortet auf `kennung` erst nach 1,6 s und bringt eine neue
  Notiz WHEN der Hinweis erscheint THEN steht dort spätestens 10 s nach dem Erscheinen des Hinweises der Satz der Notiz
  statt des Standardsatzes, mit „Mehr erfahren“; kein Skriptfehler. Test: `test_spaete_kennung_zeigt_die_notizen_doch_noch`
  (Chromium und WebKit).
- **AC-05 (Stummer Helfer bleibt beim Standardsatz):** GIVEN ein Helfer ohne Antwort auf `kennung` WHEN der Hinweis
  erscheint THEN steht der Standardsatz da (bestehender Test `ohne_kennung` bleibt grün), und der Helfer wird nicht
  bei jedem Zeichnen erneut gefragt: nach drei weiteren Aufrufen von `neueVersionZeigen()` (Eingaben im Schnellfeld)
  hat er weiterhin genau eine Frage nach `kennung` bekommen. Test: in `test_spaete_kennung_zeigt_die_notizen_doch_noch`,
  zweiter Teil.
- **AC-06 (Anmeldung hängt):** GIVEN iPhone-Safari, Ida gewählt, `register()` liefert nie WHEN der Plan gezeichnet ist
  THEN ist `#tipp` nach 2 s noch verborgen und erscheint spätestens nach 12 s mit Titel, Text und „Verstanden“; ohne
  Skriptfehler. Test: `test_hinweis_kommt_auch_wenn_die_anmeldung_des_helfers_haengt`.
- **AC-07 (Kein Aufblitzen bleibt):** GIVEN eine Version wartet und die Anmeldung kommt 1,5 s spät WHEN die Seite lädt
  THEN war `#tipp` nie sichtbar (bestehender Test mit `ANMELDUNG_SPAET` bleibt grün).
- **AC-08 (Tests warten auf den Zustand):** GIVEN der Dienst antwortet künstlich langsam (Antworten auf `/api/` um
  0,7 s, das Nachziehen um 7 s verzögert) WHEN die drei Tests aus Teil 4 laufen THEN sind sie grün; vor der Änderung
  sind sie mit derselben Verzögerung rot. Beleg: `docs/artifacts/fix-35-feinschliff-hinweise/` (Ausgaben vorher und
  nachher).
- **AC-09 (Notiz und Stand):** GIVEN die Auslieferung WHEN die Prüfung der Stand-Tabelle läuft THEN gibt es Notiz 4 in
  beiden Katalogen mit gleichen Schlüsseln und einen Eintrag für den neuen Stand in `tests/notizen_stand.json`
  (bestehende Tests in `tests/test_dienst.py` und `tests/test_auslieferung.py` grün).
- **AC-10 (Ganze Reihe):** GIVEN alle Änderungen WHEN die ganze Testreihe lokal und auf GitHub läuft THEN ist sie grün.
- **AC-11 (Live):** GIVEN die Änderung ist auf `main` und dort auf GitHub grün WHEN sie auf dem Server eingespielt ist
  THEN nennt `/api/gesundheit` der ausgelieferten Seite die neue Kennung, und ihr Textkatalog enthält Notiz 4 auf
  Deutsch und Englisch. Prüfung: Abruf der zwei Adressen nach dem Einspielen (kein Event wird geöffnet).

## Manuelle Test-Schritte

Keine; alles ist automatisch geprüft. Dazu ein echter Durchlauf im Browser gegen den lokalen Dienst (Sprachwechsel bei
wartender Version) vor der Übergabe.

## Inline-Test (wird während Implementierung geschrieben)

- Test für jeden Teil, erst rot, dann grün (siehe Acceptance Criteria).

## Alternativen

- Teil 2a: statt „je Sprache merken“ die gemerkten Notizen beim Sprachwechsel nur verwerfen (Vorschlag der
  Gegenprüfung). Verworfen: Ein gerade laufendes Lesen in der alten Sprache könnte danach noch die alten Notizen
  eintragen.
- Teil 2b: die Zeitgrenze auf 3 s anheben wie in Frieda (`swFrage`). Verworfen: Ein stummer Helfer hielte den Hinweis
  dann 3 s auf, und eine noch spätere Antwort ginge weiter verloren.
- Teil 3: gar nichts tun (die Gegenprüfung wertete es nicht als Defekt). Verworfen, weil das Issue es verlangt und die
  Zeitgrenze den normalen Ablauf nicht berührt.
