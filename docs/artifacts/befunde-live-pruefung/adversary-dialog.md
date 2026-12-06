# Adversary Dialog — befunde-live-pruefung
Spec: docs/specs/bugfix/befunde-live-pruefung.md
Datum: 2026-12-06 06:49

## Checkliste
- [x] **Input:** Bedienung der Oberfläche in Handy-, Tablet-, Desktop-Breite (iOS-Safari, Chromium, Firefox); Betriebsbefehle `schluessel` und `sichern`.
- [x] **Output:** Felder, Karten, Zeitraum und Kopfzeile verhalten sich wie unter Acceptance Criteria; Betriebsbefehle verändern nur, was dort steht.
- [x] **Side effects:** `schluessel` verändert die Einstellungsdatei (nur leere Zeilen); `sichern` ruft bei Erfolg die konfigurierte Überwachungsadresse auf.
- [x] **AC-1 (Befund 1/2):** Given ein Event mit 16 Tagen und ein Event mit 7 Tagen plus vergangenen Tagen in der Zeitraum-Ansicht / When die Seite in 390, 820 und 1440 px Breite geöffnet wird / Then ist jede Tagesspalte mindestens 240 px breit, die Reihe rollt seitlich und jede Spalte rastet ein (`scroll-snap`), auch bei 1440 px.
- [x] **AC-2 (Befund 1/2):** Given ein überlaufendes Event bei mindestens 640 px / When die Kopfzeile gezeichnet ist / Then stehen dort drei Knöpfe „‹“, „Heute“, „›“, je 44 px hoch; Given ein kurzes Event oder eine Breite unter 640 px / Then sind sie nicht sichtbar.
- [x] **AC-3 (Befund 1/2):** Given ein überlaufendes Event / When „›“ gedrückt wird / Then verschiebt sich die Reihe um 80 % der sichtbaren Breite (Toleranz eine Spalte durch Einrasten), „‹“ entsprechend zurück, „Heute“ stellt die heutige Spalte an den linken Rand, und beim Öffnen steht „Heute“ vorn.
- [x] **AC-4 (Befund 1/2):** Given ein kurzes Event (Spalten passen nebeneinander) / When es bei 1440 px geöffnet wird / Then teilen sich die Spalten die Breite wie bisher und die Reihe rollt nicht.
- [x] **AC-5 (Befund 3):** Given das Formular mit `#e-uhr` und „Dauer“ / When die CSS geprüft wird / Then haben `input[type=date]` und `input[type=time]` kein eigenes Systemaussehen (`appearance:none`), `box-sizing:border-box`, `min-width:0`, `max-width:100%` und dieselbe Höhe wie ein Textfeld daneben (`.in`, mindestens 44 px); im Browser überlappt `#e-uhr` „Dauer“ nicht und ist nicht breiter als seine Spalte.
- [x] **AC-6 (Befund 4):** Given die Datumsfelder `#e-frist`, `#ev-a`, `#ev-b` und im Admin `#erster`, `#letzter` / When geöffnet / Then ist keines breiter als sein Eltern-Element (gemessen bei 390 px) und die Regel aus AC-5 gilt für alle.
- [x] **AC-7 (Befund 5):** Given alle Eingabefelder (`#email`, `.quick`, `#neuText`, `#neuName`, `#ev-t`, alle `input`, `select`, `textarea`) / When ihre berechnete Schriftgröße gelesen wird / Then ist sie mindestens 16 px.
- [x] **AC-8 (Befund 6):** Given ein Haken wird gedrückt und zwischen Drücken und Loslassen trifft eine Antwort des Dienstes ein / When losgelassen wird / Then wird der Haken gesetzt und bleibt gesetzt (Karte wurde nicht ausgetauscht); das Neuzeichnen wird danach nachgeholt.
- [x] **AC-9 (Befund 6):** Given ein Tipp ohne `pointerup` / When `pointercancel`, `contextmenu`, `blur` oder `visibilitychange` eintritt, oder 3 s vergehen / Then ist die Sperre gelöst und der Plan zeichnet wieder (je Auslöser ein Fall).
- [x] **AC-10 (Befund 6):** Given eine Antwort mit einem `stand`, der kleiner ist als der Stand nach der letzten eigenen Änderung / When sie eintrifft / Then wird sie verworfen und der Haken bleibt gesetzt.
- [x] **AC-11 (Befund 7):** Given Plan, Tag-Ansicht, vergangene Spalte, erledigte Karte, Frist-Hinweis, Gruppenkopf, Fortschritt / When axe mit der Regel `color-contrast` läuft, einmal hell, einmal dunkel (`prefers-color-scheme`) / Then gibt es keinen Verstoß; betroffene Stellen sind `.tm` in vergangener Spalte, `.done .ct`, `.duehint span`, `.grp`, `.prog`. Der Text steht dabei ohne Opazität (`.col.past`).
- [x] **AC-12 (Befund 8):** Given eine Karte / When axe läuft / Then gibt es keinen Verstoß gegen `nested-interactive`; die Karte enthält genau zwei Knöpfe (`.chk`, `.cb`; `.cb` umfasst den Inhalt, im Rückfall nur den Titel), und der zugängliche Name von `.cb` enthält den sichtbaren Text (WCAG 2.5.3).
- [x] **AC-13 (Befund 8):** Given eine Karte in Firefox / When sie mit der Maus gezogen wird, beginnend auf dem Inhalt / Then startet das Ziehen und ändert die Position. Gelingt das mit `.cb` über dem ganzen Inhalt nicht, wird der Rückfall aus „Implementation Details“ gebaut; der Test zieht dann am Inhalt außerhalb des Titels und muss damit bestehen. AC-12 gilt in beiden Fällen.
- [x] **AC-14 (Befund 9):** Given `#fBtn`, `#meBtn`, `.x`, `.chk`, `#vSpan` / When die Größe der Tippfläche gemessen wird (Element samt Erweiterung) / Then ist sie mindestens 44 px × 44 px.
- [x] **AC-15 (Befund 9):** Given zwei untereinander stehende Karten / When die Tippfläche des Hakens der oberen gemessen wird / Then reicht sie nicht in die Fläche der Nachbarkarte und nicht über die Karte hinaus (oben und unten höchstens der Innenabstand); ein Tipp auf die Mitte der Nachbarkarte trifft deren `.cb`.
- [x] **AC-16 (Befund 10):** Given `app.css` / When geprüft wird / Then steht keine Schriftgröße in `px` (alle `font-size` in `rem` oder `em`; einzige Ausnahme ist die Untergrenze `max(16px,1rem)` der Eingabefelder aus AC-7); bei vergrößerter Grundschrift (200 %) skaliert die sichtbare Schrift mit.
- [x] **AC-17 (Befund 11):** Given die Kopfzeile bei 390 px / When der Titel kurz ist / Then ist er einzeilig und in der bisherigen Größe; When er lang ist, Then umbricht er in höchstens zwei Zeilen, ist etwas kleiner und wird nach der zweiten Zeile gekürzt (`line-clamp:2`).
- [x] **AC-18 (Befund 12):** Given ein sehr langer Name ohne Leerzeichen / When „Wer bist du?“ angezeigt wird / Then läuft er nicht über den Rand (`scrollWidth` der Zeile höchstens `clientWidth`).
- [x] **AC-19 (Befund 13):** Given `#e-tag` bei 375 px Breite / When das Formular offen ist / Then steht das Feld allein in seiner Zeile und nimmt deren volle Breite ein (die Spalte `.fld.breit` bricht um, statt sich die Zeile zu teilen); ab Tablet-Breite steht es wie bisher neben dem Nachbarfeld.
- [x] **AC-20 (Befund 14):** Given das Formular „Spätestens bis“ / When keine Frist eingetragen ist / Then ist das „×“ verborgen; When eine Frist eingetragen ist, Then ist es sichtbar, mindestens 44 px × 44 px groß, hat einen Namen aus dem Textkatalog, und ein Tipp leert das Feld und verbirgt das „×“ wieder.
- [x] **AC-21 (Befund 15):** Given ein Event bis zum 20. eines Monats / When eine Frist nach dem 20. gewählt wird / Then wird sie auf den 20. gesetzt und eine Meldung erscheint; eine Frist am oder vor dem letzten Tag bleibt unverändert und es erscheint keine Meldung.
- [x] **AC-32 (Nachtrag 10):** Given die Einstellungen / When sie geöffnet sind / Then steht unter „Dieses Event“ als letzter Punkt „Event löschen“; als Anleger mit der Zeile „Alle Einträge verschwinden, für alle“, als andere Person mit dem Namen des Anlegers, bei einem Event ohne Anleger mit dem Hinweis auf den Admin. In „Titel und Zeitraum“ gibt es keinen Lösch-Verweis mehr.
- [x] **AC-33 (Nachtrag 10):** Given der Anleger auf der Seite „Event löschen“ / When er den Knopf einmal tippt / Then ist nichts gelöscht und der Knopf fragt nach; When er ein zweites Mal tippt, Then ist das Event gelöscht und die App öffnet das nächste gemerkte Event oder lädt neu. „Zurück“ nach dem ersten Tipp löscht nichts.
- [x] **AC-34 (Nachtrag 10):** Given eine Person, die das Event nicht angelegt hat / When sie die Seite „Event löschen“ öffnet / Then gibt es keinen Lösch-Knopf, sondern den Hinweis mit dem Namen des Anlegers; bei einem Event ohne Anleger (vom Admin angelegt) sieht jede Person den Hinweis auf den Admin und keinen Lösch-Knopf; das Event besteht weiter.
- [x] **AC-35 (Nachtrag 10):** Given ein Handy mit 390 px × 664 px sichtbarer Fläche / When die Seite „Event löschen“ offen ist / Then liegen der Lösch-Knopf und „Zurück“ vollständig im sichtbaren Bereich, ohne zu rollen, und sind mindestens 44 px hoch.
- [x] **AC-36 (Nachtrag 11):** Given die Regel für `emoji` / When ein Wert gesetzt wird / Then werden leer, 🦒, 🏔️, ❤️, 👨‍👩‍👧‍👦, 🇦🇹 und 1️⃣ angenommen und „x“, „ab“, „🎉🎉“ und „🎉x“ mit der Meldung aus dem Katalog abgelehnt; das gilt für Einträge und Arten, über die Web-Schnittstelle und über den Konnektor. Ein vorhandener, nicht regelgerechter Wert bleibt bei einer Änderung anderer Felder erhalten.
- [x] **AC-37 (Nachtrag 11):** Given das Emoji-Fenster im Formular „Eintrag bearbeiten“ und bei den Arten / When im Feld „Eigenes Emoji“ 🦒 eingegeben wird / Then zeigt der Emoji-Knopf 🦒 und nach dem Speichern trägt der Eintrag bzw. die Art dieses Emoji; When „x“ eingegeben wird, Then erscheint die Meldung, und das bisherige Emoji bleibt. Das Feld hat ein Label aus dem Textkatalog, Schrift mindestens 16 px und ist mindestens 44 px hoch.
- [x] **AC-38 (Nachtrag 11):** Given das Emoji-Fenster / When es offen ist / Then bietet es 48 Emojis an (die bisherigen 24 und die 24 neuen aus „Implementation Details“), jedes mit mindestens 44 px Tippfläche; ein gespeichertes Emoji außerhalb der Auswahl wird auf dem Knopf angezeigt und bleibt beim Speichern erhalten.
- [x] **AC-22 (Texte und CSP):** Given die Kataloge `texte_de.py` und `texte_en.py` und das erzeugte HTML / When geprüft wird / Then haben beide Kataloge dieselben Schlüssel (auch die neuen), und im erzeugten HTML und in `index.html` steht kein `style="…"`-Attribut.
- [x] **AC-23 (Betrieb 2):** Given `PAULA_ANTWORT_AN` ist gesetzt / When eine Mail gebaut wird / Then trägt sie den Kopf `Reply-To` mit dieser Adresse; ohne Einstellung gibt es keinen `Reply-To`-Kopf.
- [x] **AC-24 (Betrieb 3):** Given eine Einstellungsdatei mit leeren Zeilen `PAULA_BETREIBER_SCHLUESSEL=` und `PAULA_PUSH_SCHLUESSEL=` / When `schluessel_eintragen(pfad)` läuft / Then sind beide Zeilen gefüllt, die Rechte (600) und der Besitzer der Datei bleiben, die Ausgabe nennt nur die Namen und enthält keinen Wert, bereits gefüllte Zeilen bleiben unverändert (zweiter Lauf ändert nichts). Fehlt die Datei oder eine Zeile, bricht der Befehl ab und die Datei bleibt byte-gleich. Der Befehl `python -m paula schluessel <datei>` ruft diese Funktion auf.
- [x] **AC-25 (Betrieb 7):** Given `PAULA_SICHERUNG_MELDEN` ist gesetzt / When die Sicherung gelingt / Then wird die Adresse einmal aufgerufen; When die Sicherung scheitert (Datei fehlt, Prüfung nicht „ok“), Then wird sie nicht aufgerufen; eine Adresse ohne `https://` bricht mit der Meldung aus dem Katalog ab; ohne Einstellung geschieht nichts.
- [x] **AC-26 (Betrieb 5):** Given die Vorlagen in `betrieb/` / When sie gelesen werden / Then enthält `nginx-paula-zone.conf` beide `limit_req_zone` und `nginx-paula.conf` keine; jedes in `nginx-paula.conf` verwendete `zone=` ist in der Zonendatei definiert; die Anleitung nennt `conf.d/` für die Zonendatei und die Adresse als Namen der Seitendatei.
- [x] **AC-27 (Betrieb 6):** Given `requirements-betrieb.txt` / When gelesen / Then enthält sie `aiohttp` und `cryptography` mit festen Versionen (`==`) und keines der Testwerkzeuge (`playwright`, `pytest`, `axe-playwright-python`); `requirements.txt` bindet sie mit `-r requirements-betrieb.txt` ein und fügt die Testwerkzeuge hinzu.
- [x] **AC-28 (Betrieb 1 bis 9, Doku):** Given `docs/betrieb.md` / When gelesen wird / Then sind alle 9 Korrekturen eingearbeitet: (1) Brevo mit SMTP-Schlüssel, Login und autorisierter IPv4; (2) `PAULA_ANTWORT_AN`; (3) Befehl `schluessel` statt Schlüssel im Klartext; (4) Server-Backup löst `paula-sichern` vorher aus; (5) nginx-Zonendatei in `conf.d/`, Seitendatei nach Adresse; (6) `requirements-betrieb.txt` statt `requirements.txt` beim Einrichten und Aktualisieren; (7) Uptime auf `/api/gesundheit` und `PAULA_SICHERUNG_MELDEN`; (8) Besitzer von `<ORDNER>` und `software/`; (9) Anleger für den Mail-Test. Die Datei enthält keine echte Adresse, keinen echten Schlüssel und keine Pfade außerhalb der Platzhalter. `betrieb/einstellungen.beispiel` führt die zwei neuen Einstellungen.
- [x] **AC-29 (Doku):** Given `docs/umsetzung.md` und `docs/design.md` / When gelesen / Then beschreibt `umsetzung.md` den Stand dieser Runde (Befunde, Nachträge, neue Einstellungen, Befehl `schluessel`, Prüfwerkzeuge axe und Firefox) und `design.md` die Zeitraum-Ansicht am Desktop (Mindestbreite 240 px, Pfeilknöpfe), die angepasste Farbtabelle (Kontrast), die Karte als zwei Knöpfe, den Punkt und die Seite „Event löschen“ und das Emoji-Fenster mit Feld und 48 Emojis.
- [x] **AC-30 (Regression):** Given der gesamte Bestand / When `pytest` läuft / Then sind alle Tests grün, darunter die angepassten Karten-Tests (Enter auf `.cb`, Klicks auf `.cb`).
- [x] **AC-31 (Abnahme außerhalb der Tests):** Given die neue Version / When die Abnahme nach dem folgenden Abschnitt durchgeführt ist / Then ist je Punkt ein Beleg im Pull Request vermerkt.

## Dialog

### Runde 1
**Adversary:** Volle Suite selbst gelaufen (`.venv/bin/python -m pytest tests/ -q`): 222 passed, 0 failed, 0 uebersprungen; Ausgabe in docs/artifacts/befunde-live-pruefung/test-run-adversary.txt. Je Punkt Code- und Testbeleg:

Confirmation:
  AC: AC-23
  Code reference: paula/mail.py:75
  Evidence: Reply-To nur gesetzt, wenn einstellungen.antwort_an gefuellt ist; sonst kein Kopf.
  Status: CONFIRMED

Confirmation:
  AC: AC-23
  Code reference: paula/einstellungen.py:23
  Evidence: antwort_an und sicherung_melden werden aus PAULA_ANTWORT_AN / PAULA_SICHERUNG_MELDEN geladen (Zeile 23-24, 48-49).
  Status: CONFIRMED

Confirmation:
  AC: AC-24
  Code reference: paula/einrichten.py:22
  Evidence: Nur leere Zeilen `NAME=[ \t]*$` werden gefuellt; fehlende Datei/Zeile bricht vor jedem Schreiben ab; Schreiben ueber .neu mit 0600 und anschliessendem chmod/chown auf Altwerte; Ausgabe nennt nur Namen. Eigener Lauf: e1 (Modus 640) blieb 640, zweiter Lauf "nichts geaendert", fehlende Datei rc=1, Zeile in Kommentar zaehlt als fehlend (rc=1).
  Status: CONFIRMED

Confirmation:
  AC: AC-24
  Code reference: paula/__main__.py:20
  Evidence: `schluessel <datei>` ruft einrichten.schluessel_eintragen auf, vor laden() (kein Einstellungszwang); `sichern` ruft danach sichern.melden (Zeile 26).
  Status: CONFIRMED

Confirmation:
  AC: AC-25
  Code reference: paula/sichern.py:43
  Evidence: melden() tut ohne Adresse nichts, bricht bei Adresse ohne https:// mit Katalogtext ab, ruft sonst einmal auf; sichern() wirft vor melden bei Fehlern, also kein Aufruf bei Misserfolg.
  Status: CONFIRMED

Confirmation:
  AC: AC-36
  Code reference: paula/regeln.py:75
  Evidence: emoji_lesen laesst leer und ein Graphem zu; eigener Lauf mit 55 Grenzfaellen (Hautton allein, ZWJ am Ende, zwei Flaggen, einzelne Flagge, VS16 allein, Leerzeichen, Ziffer ohne Tastenzeichen) lieferte nur erwartete Ablehnungen.
  Status: CONFIRMED

Confirmation:
  AC: AC-36
  Code reference: paula/speicher.py:562
  Evidence: Art anlegen prueft; art_aendern (574) und eintrag-Lesen (675) pruefen nur bei geaendertem Wert, ein alter regelwidriger Wert bleibt bei Aenderung anderer Felder erhalten. Alle Wege (Web, Konnektor, Eintrag, Art) laufen ueber speicher.py; konnektor.py reicht nur durch (grep emoji: keine zweite Schreibstelle).
  Status: CONFIRMED

Confirmation:
  AC: AC-22
  Code reference: paula/texte_de.py:54
  Evidence: fehler.emoji und die neuen betrieb.schluessel.*-Schluessel (509) stehen in beiden Katalogen (texte_en.py:54, 509); Paritaets- und style-Attribut-Tests gruen; keine fest verdrahteten sichtbaren Texte im neuen JS gefunden.
  Status: CONFIRMED

Confirmation:
  AC: AC-37
  Code reference: paula/texte_en.py:54
  Evidence: englische Meldung vorhanden und von der deutschen verschieden (test_regeln.py:76).
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: paula/web/app.js:349
  Evidence: zeichnen() merkt sich bei gedrueckter Taste/Zug nur zeichnenOffen und holt nach (losgelassen, Zeile 1051-1056); Notausstieg 3 s plus pointercancel, dragend, contextmenu, blur, visibilitychange (Zeile 1047, 1058-1059).
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: paula/web/app.js:219
  Evidence: laden() verwirft Antworten mit stand < max(mindestStand, plan.stand); mindestStand wird bei jeder Schreib-Antwort angehoben (Zeile 210).
  Status: CONFIRMED

Confirmation:
  AC: AC-37
  Code reference: paula/web/app.js:323
  Evidence: einEmoji = ein Graphem (Intl.Segmenter) und EMOJI_FORM; Feld mit Label aus Katalog, Fehlermeldung bei "x" (Zeile 326-334).
  Status: CONFIRMED

Beleg je Punkt (Lauf `pytest tests/ -v`, alle genannten Tests PASSED in docs/artifacts/befunde-live-pruefung/test-run-adversary-v.txt (222 passed)); Code: Datei:Zeile. Jeden Test gelesen und gegen das Then gehalten:

- Input: Bedienung in Handy/Tablet/Desktop: tests/test_oberflaeche.py::test_zeitraum_spalten_mindestens_240px_auf_allen_breiten[3 Breiten], test_tablet, test_handy_startet_im_tag_und_wischt; Betriebsbefehle: tests/test_auslieferung.py::test_schluessel_befehl_in_main, test_sicherung_meldet_nur_bei_erfolg; Code paula/__main__.py:20-26. Firefox: test_karte_ziehen_in_firefox. Safari nicht automatisch pruefbar (siehe AC-31).
- Output: Felder/Karten/Zeitraum/Kopfzeile wie AC-1 bis AC-21 (siehe dort); Betriebsbefehle veraendern nur das Genannte: tests/test_auslieferung.py::test_schluessel_eintragen_ohne_ausgabe_der_werte (Rest der Datei byte-gleich ausser den Werten), paula/einrichten.py:22-50.
- Side effects: schluessel aendert nur leere Zeilen (test_schluessel_eintragen_ohne_ausgabe_der_werte, Teil "nur eine leere Zeile"); sichern ruft bei Erfolg die Adresse auf: tests/test_auslieferung.py::test_sicherung_meldet_nur_bei_erfolg, paula/__main__.py:26, paula/sichern.py:43-54.
- AC-1: tests/test_oberflaeche.py::test_zeitraum_spalten_mindestens_240px_auf_allen_breiten (390/820/1440, Events mit 17 und 8 Spalten inkl. vergangener; min Breite >=240, overflow-x auto/scroll, scroll-snap-type x, scroll-snap-align start je Spalte). Voll abgedeckt.
- AC-2: tests/test_oberflaeche.py::test_zeitraum_knoepfe_nur_bei_ueberlauf_und_ab_640px: alle drei Knoepfe mit Text und Hoehe >=44 bei 820 und 1440; verborgen bei kurzem Event (1440, 820), bei 390 px und in der Tag-Ansicht. Voll abgedeckt.
- AC-3: tests/test_oberflaeche.py::test_zeitraum_pfeile_blaettern_und_heute_steht_vorn: Heute vorn beim Oeffnen (trotz vergangener Tage), Weiter = 80 % +- eine Spalte, Zurueck, Heute stellt heutige Spalte links. Voll abgedeckt.
- AC-4: tests/test_oberflaeche.py::test_zeitraum_kurzes_event_teilt_die_breite (1440: kein Rollen, gleiche Breiten ueber 300, buendig); zusaetzlich test_zeitraum_am_desktop. Abgedeckt.
- AC-5: tests/test_oberflaeche.py::test_datum_und_uhrzeitfelder_regeln_in_der_gestaltung (CSS: appearance none, box-sizing, min-width 0, max-width 100 %) und test_datum_und_uhrzeitfelder_regeln_und_breite (appearance none, border-box, #e-uhr >=44 px und gleich hoch wie #e-dauer, ueberlappt nicht, nicht breiter als Spalte). Voll abgedeckt.
- AC-6: tests/test_oberflaeche.py::test_datumsfelder_nicht_breiter_als_eltern: #e-frist, #ev-a, #ev-b, Admin Erster/Letzter Tag bei 390 px; IN_DER_SPALTE prueft Breite <= Eltern, appearance none, border-box, Hoehe >=44. Voll abgedeckt.
- AC-7: tests/test_oberflaeche.py::test_eingabefelder_mindestens_16px: Link-Seite (E-Mail), .quick, #neuName, #neuText, #ev-t, alle input/select/textarea der Formulare und Verwaltungsseiten >=16 px; CSS paula/web/app.css:33. Abgedeckt.
- AC-8: tests/test_oberflaeche.py::test_haken_tipp_geht_bei_antwort_dazwischen_nicht_verloren (Maus unten, Dienst-Antwort mit Aenderung, Karte nicht ausgetauscht, nach Loslassen Haken gesetzt und bleibt, Neuzeichnen nachgeholt); Code paula/web/app.js:349, 1051-1056.
- AC-9: tests/test_oberflaeche.py::test_tipp_sperre_loest_sich_bei_notausstieg[pointercancel, contextmenu, blur, visibilitychange, drei_sekunden]: alle fuenf Ausloeser als eigene Faelle, danach zeichnet der Plan neu; Code paula/web/app.js:1048-1060.
- AC-10: tests/test_oberflaeche.py::test_veraltete_antwort_nimmt_haken_nicht_zurueck (Route liefert Plan mit aelterem Stand, Haken bleibt gesetzt, aria-pressed true); Code paula/web/app.js:210, 219.
- AC-11: tests/test_oberflaeche.py::test_kontrast_hell_und_dunkel_mit_axe[False, True]: axe color-contrast ohne Verstoss in Zeitraum (vergangene Spalte, erledigte Karte, Frist-Hinweis sichtbar), Tag-Ansicht (Gruppenkopf sichtbar) und vergangenem Tag; vergangene Spalte opacity 1. Siehe F005 (Fortschritt nicht ausdruecklich als sichtbar geprueft).
- AC-12: tests/test_oberflaeche.py::test_karte_zwei_knoepfe_ohne_verschachtelung_mit_axe: axe nested-interactive leer; je Karte (mehr als 10) genau chk und cb, keine Rolle/tabindex an der Karte; Titel steckt im Namen von .cb; Enter auf .cb oeffnet. Siehe F004 (nur der Titel, nicht der ganze sichtbare Inhalt wird gegen den Namen geprueft).
- AC-13: tests/test_oberflaeche.py::test_karte_ziehen_in_firefox (echtes Firefox, Ziehen am Inhalt .cf auf die naechste Spalte, Position aendert sich, Ziehen oeffnet nicht, Klick oeffnet weiter). Abgedeckt, Rueckfall nicht noetig.
- AC-14: tests/test_oberflaeche.py::test_tippziele_mindestens_44px[Handy, Desktop]: #fBtn, #meBtn, #vSpan, #vDay, .chk offen/erledigt, .x, #vDone per TIPP-Probe. Code paula/web/app.css:323,327 (.chk 24 px plus 2 mal 11 = 46 px). Siehe F006 (Probe +-21 px).
- AC-15: tests/test_oberflaeche.py::test_haken_tippflaeche_bleibt_auf_der_karte[Handy, Desktop]: Karten >=44 hoch, 2 px ueber/unter jeder Karte trifft nicht ihren Haken, Tipp neben dem Haken der unteren Karte oeffnet deren Inhalt. Abgedeckt; Innenabstand nur mit 2 px Toleranz geprueft.
- AC-16: tests/test_oberflaeche.py::test_schriftgroessen_in_rem_in_der_gestaltung (kein px ausser max(16px,...); app.css:33 einzige Fundstelle, selbst gegrept) und test_schriftgroessen_in_rem (200 % Grundschrift, alle 8 Messstellen Faktor 2).
- AC-17: tests/test_oberflaeche.py::test_titel_im_kopf_am_handy_ein_oder_zwei_zeilen: kurz 1 Zeile 19 px; lang 2 Zeilen, Schrift 15 bis unter 19, line-clamp 2, gekuerzt; mittel 2 Zeilen ungekuerzt; Knoepfe im Bild. Voll abgedeckt.
- AC-18: tests/test_oberflaeche.py::test_langer_name_laeuft_nicht_ueber (scrollWidth <= clientWidth fuer Zeile, Knopf, Fenster). Abgedeckt.
- AC-19: tests/test_oberflaeche.py::test_e_tag_volle_breite_am_kleinen_handy (375 px: #e-tag fuellt die Zeile, Frist darunter; Tablet: nebeneinander). Voll abgedeckt.
- AC-20: tests/test_oberflaeche.py::test_frist_x_sichtbar_nur_mit_frist_und_leert (verborgen ohne Frist, sichtbar mit Frist, Text x, Name "Frist entfernen", Tippflaeche, leert das Feld, verbirgt sich, gespeichert ohne Frist, sichtbar beim Oeffnen mit Frist). Katalogherkunft des Namens: AC-22.
- AC-21: tests/test_oberflaeche.py::test_frist_nach_letztem_tag_wird_begrenzt (Event bis 27.: 26. und 27. bleiben ohne Meldung, 30. wird 27. mit Meldung, gespeichert 27.). Das Spec-Beispiel mit dem 20. sinngemaess mit dem 27. getestet.
- AC-22: tests/test_regeln.py::test_kataloge_haben_dieselben_schluessel (gleiche Schluessel de/en; paula/texte_de.py:509, paula/texte_en.py:509), tests/test_auslieferung.py::test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte (kein style= im HTML), tests/test_oberflaeche.py::test_einstellungen_menue_und_zurueck u. a. (kein style= in #dlg); selbst gegrept: kein style= in paula/web/index.html und app.js.
- AC-23: tests/test_auslieferung.py::test_mail_reply_to_aus_einstellung (mit und ohne Reply-To, From unveraendert); paula/mail.py:75.
- AC-24: tests/test_auslieferung.py::test_schluessel_eintragen_ohne_ausgabe_der_werte (beide Zeilen gefuellt, Rechte 600 und Besitzer, keine Nachbardatei uebrig, Ausgabe nur Namen, zweiter Lauf byte-gleich), test_schluessel_eintragen_bricht_bei_fehlender_datei_oder_zeile_ab (Abbruch, Datei byte-gleich), test_schluessel_befehl_in_main. Eigene Angriffe: F001, F002.
- AC-25: tests/test_auslieferung.py::test_sicherung_meldet_nur_bei_erfolg (ohne Einstellung nichts, http:// bricht mit Katalogtext ab, Erfolg genau 1 Aufruf, fehlende Datei und gescheiterte Pruefung kein Aufruf). Pruefung nicht ok wird durch ein ersetztes sichern simuliert; Code paula/sichern.py:43-54 und paula/__main__.py:25-26 ist eindeutig (melden nur nach Rueckkehr von sichern).
- AC-26: tests/test_auslieferung.py::test_nginx_vorlagen_zone_getrennt (beide limit_req_zone nur in der Zonendatei, keine in der Seitendatei, jede benutzte Zone definiert, Anleitung nennt conf.d/ und sites-available/ADRESSE). Voll abgedeckt.
- AC-27: tests/test_auslieferung.py::test_schlanke_abhaengigkeitsliste (== bei allen, aiohttp und cryptography, keine Testwerkzeuge, requirements.txt mit -r requirements-betrieb.txt und Testwerkzeugen, Firefox im Workflow); requirements-betrieb.txt selbst gelesen. Voll abgedeckt.
- AC-28: tests/test_auslieferung.py::test_betriebsanleitung_nennt_alle_korrekturen: Stichworte fuer alle 9 Korrekturen (1 SMTP-Schluessel, userName, Autorisierte IPs, IPv4, 525; 2 PAULA_ANTWORT_AN; 3 Befehl schluessel, kein token_urlsafe; 4 Server-Backup und systemctl start paula-sichern; 5 Zonendatei, conf.d/, Seitendatei nach Adresse; 6 requirements-betrieb.txt; 7 /api/gesundheit und PAULA_SICHERUNG_MELDEN; 8 chown und software-Ordner; 9 event_aendern und Anleger), Platzhalterpruefung auf echte Hosts, IPs und Pfade, Vorlage mit beiden Einstellungen. Selbst gelesen: docs/betrieb.md:23, 26, 27, 28 und der Anleger-Schritt. Grenze: Stichwortpruefung; Inhalt von mir gelesen und stimmig.
- AC-29: tests/test_auslieferung.py::test_doku_nachgezogen (umsetzung.md: Live-Pruefung, beide Einstellungen, Befehl schluessel, axe, Firefox, Event loeschen, Eigenes Emoji; design.md: 240 px, Heute, Kontrast, zwei Knoepfe, Event loeschen, Eigenes Emoji, 48). Selbst gelesen: git diff docs/design.md zeigt Farbtabelle, Karte als zwei Knoepfe, Abschnitte Emoji-Fenster und Event loeschen; docs/umsetzung.md:127 Pruefwerkzeuge.
- AC-30: Gesamtlauf 222 passed, 0 failed, 0 uebersprungen; die angepassten Tests (tests/test_oberflaeche.py::test_unterpunkte_und_haken_in_der_leseansicht, test_einstellungen_menue_und_zurueck, test_sprache_wechseln_gilt_fuer_die_person, test_zeitraum_am_desktop) PASSED; Pruefschaerfe nach Vergleich mit 564a8db nicht verringert.
- AC-31: Handabnahme, nicht automatisch belegbar. Belegt ist nur, dass der Abschnitt existiert: docs/specs/bugfix/befunde-live-pruefung.md:272 (Abnahme ausserhalb der Tests, Punkte 1 bis 3, Beleg im Pull Request) und Verweis docs/umsetzung.md:127. Die Abnahme selbst (iOS-Simulator, laufende Instanz) folgt laut Spec nach der Auslieferung und ist hier NICHT geprueft.
- AC-32: tests/test_oberflaeche.py::test_einstellungen_zeigen_event_loeschen_als_eigenen_punkt (letzter Punkt unter Dieses Event, rot; Anleger "Alle Eintraege verschwinden, fuer alle", andere "Das kann nur Ida", ohne Anleger "Das kann nur der Admin"; in Titel und Zeitraum kein Lösch-Verweis); test_einstellungen_menue_und_zurueck. Voll abgedeckt.
- AC-33: tests/test_oberflaeche.py::test_event_loeschen_erst_beim_zweiten_tipp (erster Tipp fragt nach, Zurueck loescht nichts, Events und Eintraege bleiben; zweiter Tipp loescht, Geraet vergisst es) und test_event_loeschen_oeffnet_das_naechste_gemerkte_event. Voll abgedeckt.
- AC-34: tests/test_oberflaeche.py::test_event_loeschen_fuer_andere_nur_hinweis (Karl: Hinweis nur Ida, einziger Knopf Zurueck; Event ohne Anleger: Hinweis auf Admin, nur Zurueck, Event besteht). Voll abgedeckt.
- AC-35: tests/test_oberflaeche.py::test_event_loeschen_knoepfe_im_sichtbaren_bereich (390 mal 664, beide Knoepfe vollstaendig im Bild, >=44 hoch, scrollTop 0, auch nach dem ersten Tipp). Voll abgedeckt.
- AC-36: tests/test_regeln.py::test_emoji_genau_eines (gut: leer, 🦒, 🏔️, ❤️, Familie, 🇦🇹, 1️⃣ u. a.; schlecht: x, ab, 🎉🎉, 🎉x u. a.), tests/test_dienst.py::test_emoji_wird_geprueft (Eintraege und Arten, anlegen und aendern, 400 mit Katalogmeldung, alter Wert bleibt bei Aenderung anderer Felder), tests/test_konnektor.py::test_emoji_wird_geprueft (eintrag_anlegen, eintrag_aendern, art_anlegen, art_aendern). Code paula/regeln.py:75, paula/speicher.py:562, 574, 675. Siehe F007.
- AC-37: tests/test_oberflaeche.py::test_eigenes_emoji_eingeben_im_eintrag_und_bei_arten (Label Eigenes Emoji, Schrift >=16, Hoehe >=44, Feld ueber der Auswahl; x und 🎉🎉, bei Arten ab zeigen die Meldung und lassen den Wert; 🦒 erscheint auf dem Knopf und wird bei Eintrag und Art gespeichert). Code paula/web/app.js:323-335.
- AC-38: tests/test_oberflaeche.py::test_emoji_auswahl_hat_48_und_behaelt_freies_emoji (genau 48 Knoepfe in erwarteter Reihenfolge, jeder >=44, freies 🦒 auf dem Knopf und nach dem Speichern erhalten; Arten ebenfalls 48). Siehe F008.

Weitere neue Befunde aus dieser Pruefung (alle LOW, keine Spec-Verletzung, Pruefluecken der Tests):

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:323
  Description: Der Test zu AC-12 vergleicht nur den Titel mit dem zugaenglichen Namen von .cb, nicht den ganzen sichtbaren Inhalt.
  Spec requirement: AC-12 — Name von .cb enthaelt den sichtbaren Text (WCAG 2.5.3)
  Conflict: Pruefluecke im Test, kein nachgewiesener Fehler.
  Remediation: Test um Zeit und Zusatzfelder erweitern.

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.css:103
  Description: Der Kontrast-Test stellt nicht ausdruecklich sicher, dass .prog im Plan sichtbar ist.
  Spec requirement: AC-11 — Fortschritt ohne Kontrastverstoss
  Conflict: Pruefluecke im Test.
  Remediation: Sichtbarkeit von .prog vor dem axe-Lauf erwarten.

Finding:
  ID: F006
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.css:323
  Description: Die TIPP-Probe testet +-21 px (42 px) statt 44 px; die CSS-Erweiterung liefert fuer .chk 46 px (Zeile 122-123, 327).
  Spec requirement: AC-14 — Tippflaeche mindestens 44 mal 44 px
  Conflict: Test koennte schaerfer sein.
  Remediation: Probe auf +-22 setzen.

Finding:
  ID: F007
  Severity: LOW
  Category: edge_case
  Code reference: paula/speicher.py:675
  Description: Erhalt eines alten regelwidrigen Emojis ist nur ueber die Web-Schnittstelle getestet, nicht ueber den Konnektor.
  Spec requirement: AC-36 — vorhandener Wert bleibt erhalten
  Conflict: Pruefluecke; der Code ist fuer alle Wege derselbe.
  Remediation: Konnektor-Fall ergaenzen.

Finding:
  ID: F008
  Severity: LOW
  Category: edge_case
  Code reference: paula/speicher.py:574
  Description: Ein freies Emoji ausserhalb der Auswahl wird bei Arten im Browser-Test nicht geprueft.
  Spec requirement: AC-38 — freies Emoji bleibt erhalten
  Conflict: Pruefluecke.
  Remediation: Test fuer Arten ergaenzen.
**Implementierer:** (nicht beteiligt, Kontextisolierung)

### Runde 2
**Adversary:** Eigene Angriffe.

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: paula/einrichten.py:44
  Description: os.replace(neu, datei) ersetzt eine Einstellungsdatei, die ein Symlink ist, durch eine regulaere Datei; das Ziel des Links bleibt mit leeren Schluesselzeilen unveraendert. Reproduktion: Datei `real` mit leeren Zeilen, `link -> real`, `python -m paula schluessel link`: danach ist `link` eine normale Datei mit Schluesseln, `real` unveraendert.
  Spec requirement: AC-24 — Rechte und Besitzer bleiben, nur leere Zeilen werden gefuellt (Symlink nicht erwaehnt)
  Conflict: Bei verlinkter Einstellungsdatei bricht die Verknuepfung unbemerkt; kein Spec-Verstoss im Wortlaut.
  Remediation: datei = Path(os.path.realpath(pfad)) vor dem Schreiben verwenden.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: paula/einrichten.py:30
  Description: read_text/write wandelt CRLF in LF um (Datei mit Windows-Zeilenenden wird in allen Zeilen veraendert); Zeile `NAME=""` gilt als gefuellt und wird nie befuellt, ohne Hinweis.
  Spec requirement: AC-24 — nur leere Zeilen aendern
  Conflict: Randfall, Spec spricht nur von leeren Zeilen `NAME=`.
  Remediation: newline="" beim Lesen/Schreiben; bei Zeilen mit Anfuehrungszeichen Hinweis.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: paula/regeln.py:58
  Description: Dienst (Regex) und Browser (einEmoji, app.js:323) weichen ab. Dienst nimmt an, Browser lehnt ab: "→", "🈀" (U+1F200), Pfeile/Symbole in den breiten Bereichen ←-⇿, ■-◿, ☀-➿ ohne Emoji-Eigenschaft. Browser nimmt an, Dienst lehnt ab: Flagge mit Kennzeichen ohne Abschlusszeichen (🏴+Tags ohne U+E007F) und doppeltes U+FE0F. Zudem: maxlength=16 am Eingabefeld (app.js:326) zaehlt UTF-16-Einheiten, eine Familie mit vier Hauttoenen hat 19 und wird beim Einfuegen gekappt.
  Spec requirement: AC-36/AC-37 — Browser und Dienst pruefen gleich (Fall-Liste der Spec ist abgedeckt)
  Conflict: Keine der in der Spec genannten Faelle ist betroffen; nur Randzeichen.
  Remediation: Dienst-Bereiche enger an Extended_Pictographic fassen; maxlength anheben oder weglassen (Dienst begrenzt ohnehin).

Dialog-Ergebnis: Keine Spec-Verletzung gefunden. Tipp-Sperre: Aufloeser pointerup/cancel/dragend/contextmenu/blur/visibilitychange plus 3-s-Timer; kein Pfad gefunden, in dem sie haengen bleibt oder ein Haken verloren geht (mindestStand-Filter schuetzt vor aelteren Antworten). `schluessel`: keine Werte in der Ausgabe, Modus bleibt (640 getestet), Abbruch laesst Datei unveraendert (fehlende Zeile geprueft vor Schreiben).
**Implementierer:** (nicht beteiligt)

### Runde 3 (Nachrunde nach BROKEN aus der Validierung)
**Adversary:** Befund aus der Validierung (Phase 7): In WebKit (Safari-Technik) meldete `#e-frist.checkValidity()` nach `value = ''` weiter `false` (Feld hat `max`), „Speichern“ löste kein `submit` aus, das Formular blieb stumm offen (AC-20). Fix (noch nicht committet): paula/web/app.js:594 (jetzt 596) leert mit `f.value = ''; f.valueAsDate = null;`; neuer Test `test_frist_leeren_und_speichern_in_webkit` (tests/test_oberflaeche.py:1670-1696, roter Beleg docs/artifacts/befunde-live-pruefung/test-red-webkit.txt), Fixture `webkit`, WebKit-Installation in .github/workflows/tests.yml und Prüfung in tests/test_auslieferung.py.

Angriffe (temporäre Testdatei, je in Chromium, Firefox und WebKit, danach gelöscht):
- A1 neuer Eintrag: Frist setzen, „×“, Speichern: Frist weg, `checkValidity()` true, Formular zu, kein pageerror. Alle drei Browser bestanden.
- A2 Frist 30.12. (nach letztem Tag) rückt auf 27.12. zurück, danach „×“: Feld leer, „×“ verborgen, `checkValidity()` true, Speichern ohne Frist, kein pageerror. Alle drei Browser bestanden.
- A3 `valueAsDate = null` wirft in keinem der drei Browser (kein pageerror in A1 bis A3).
- A4 BESTEHENDER Eintrag mit gespeicherter Frist bearbeiten, „×“, Speichern: Chromium und Firefox bestanden (Frist danach None). WebKit DURCHGEFALLEN: nach dem Tipp bleibt das Feld bei `2026-12-25`, das „×“ bleibt sichtbar, gespeichert wird `frist == '2026-12-25'`.
- A5 Ursache eingegrenzt (WebKit 27.2, Playwright): `f.value = ''` leert das Feld, der folgende Aufruf `f.valueAsDate = null` stellt bei einem Feld, dessen Wert aus dem `value`-Attribut stammt, den Wert `2026-12-25` wieder her. Beim neuen Eintrag (Attribut leer) fällt das nicht auf; deshalb ist der neue Test grün. Umgekehrte Reihenfolge (`valueAsDate = null`, dann `value = ''`) leert, lässt aber `checkValidity()` auf false (der ursprüngliche Fehler). Wirksam in allen drei Browsern: `f.defaultValue = ''; f.value = ''` (Wert leer, `checkValidity()` true).
- A6 Höhe der Uhrzeit: Chromium 44,8 px und Firefox 44 px (Dauer 44), WebKit/Linux 46 px (Dauer 51); siehe Einordnung unten.

Finding:
  ID: F009
  Severity: HIGH
  Category: spec_violation
  Code reference: paula/web/app.js:596
  Description: `f.value = ''; f.valueAsDate = null;` leert in WebKit nur Felder, die ohne Attributwert gerendert wurden. Bei einem bestehenden Eintrag mit Frist (Attribut `value="${e.frist}"`, app.js:551) setzt `valueAsDate = null` den Attributwert wieder ein; das „×“ bleibt sichtbar, Speichern schickt die alte Frist (Reproduktion: Eintrag mit Frist anlegen, in Safari bearbeiten, „×“, Speichern; Playwright-WebKit: `frist` bleibt `2026-12-25`).
  Spec requirement: AC-20 — das „×“ leert die Frist, gespeichert wird ohne Frist, auch in Safari
  Conflict: Der Fix deckt nur den Fall „neuer Eintrag, Frist eingetippt“ ab; der häufigere Fall „Frist eines bestehenden Eintrags entfernen“ bleibt in WebKit kaputt (stille Fehlfunktion, ohne Meldung). Der WebKit-Test prüft nur den neuen Eintrag.
  Remediation: `f.defaultValue = ''; f.value = '';` (und `valueAsDate = null` weglassen oder danach); Test `test_frist_leeren_und_speichern_in_webkit` um den Fall „bestehender Eintrag mit Frist“ ergänzen (Eintrag mit `frist` anlegen, über Karte und „Bearbeiten“ öffnen, „×“, Speichern, `frist is None` prüfen), wie A4.

Einordnung der Zusatzbeobachtung (46 px Uhrzeit gegen 51 px Dauer in Playwright-WebKit/Linux): kein Verstoss gegen AC-5/Befund 3 belegbar. Die Spec verlangt Mindesthöhe 44 px und Gleichstand mit dem Nachbarfeld bei erscheinungslosem Feld (`appearance:none`, Regel app.css:36); beides ist in Chromium und Firefox belegt. Die 51 px stammen vom `<select>` (Linux-WebKit zeichnet das Auswahlfeld mit eigener Mindesthöhe, unabhängig von `min-height:44px`), die 46 px vom Datum/Uhrzeit-Innenfeld (`::-webkit-date-and-time-value`, app.css:37, 1,25em plus Polster). Das ist eine Eigenheit der Linux-Ausgabe von WebKit (GTK-Zeichnung); iOS-Safari verhält sich bei `appearance:none` anders, und genau das prüft die Handabnahme AC-31. Als Tatsache belegt ist nur der Messwert, nicht, dass es am iPhone gleich aussieht; Restrisiko bleibt für AC-31.

Dialog-Ergebnis: Fix hält nicht in allen Fällen; AC-20 ist in WebKit nur für den neuen Eintrag belegt, für bestehende Einträge DISPROVEN.
**Implementierer:** (nicht beteiligt)

### Runde 4 (Nachrunde nach dem nachgebesserten Fix zu F009)
**Adversary:** Nachgebesserter Fix (noch nicht committet): paula/web/app.js:596 setzt im „×“-Knopf `f.defaultValue = ''; f.value = ''; f.valueAsDate = null; fristX();`. `defaultValue = ''` entfernt das Attribut `value`, damit `valueAsDate = null` es nicht wieder einsetzt; `valueAsDate = null` bleibt, weil WebKit ein eben eingetipptes und geleertes Feld mit `max` sonst für ungültig hält. Der Test `test_frist_leeren_und_speichern_in_jedem_browser` (tests/test_oberflaeche.py:1690-1738, Fixture `jeder_browser` mit Chromium, Firefox, WebKit; roter Beleg vor dem Fix docs/artifacts/befunde-live-pruefung/test-red-webkit-2.txt) deckt drei Fälle ab: (a) bestehender Eintrag mit Frist, „×“, speichern, Frist None; (b) danach neue Frist, „×“, neue Frist, speichern; (c) neuer Eintrag, Frist, „×“, speichern. Er prüft Feldwert, `checkValidity()`, Sichtbarkeit des „×“, den gespeicherten Wert im Planer und fehlende pageerror, also das Ergebnis und nicht nur den Klick. Lauf `-k frist`: 6 passed.

Angriffe (temporäre Testdatei, je in Chromium, Firefox und WebKit, danach gelöscht):
- B1 bestehender Eintrag mit Frist: „×“, Abbrechen, Eintrag erneut öffnen: Frist 2026-12-25 unverändert, Planer unverändert, kein pageerror. 3 von 3 bestanden.
- B2 „×“ (das „×“ verschwindet), neue Frist 24.12. setzen („×“ erscheint wieder), „×“ nochmals, `checkValidity()` von Feld und Formular `#f` wahr, speichern: Frist None, kein pageerror. 3 von 3 bestanden.
- B3 Frist 30.12. (nach letztem Tag) bei bestehendem Eintrag rückt auf 27.12. zurück, Meldung „Die Frist kann höchstens …“ erscheint, danach „×“, Formular gültig, speichern: Frist None, kein pageerror. 3 von 3 bestanden.
- B4 „×“, `#e-tag` auf einen festen Tag und zurück auf „Möglichst bald“, speichern: Frist None, Tag None, Formular gültig, kein pageerror. 3 von 3 bestanden.
- Ein erster Lauf von B1 scheiterte an meinem Skript (nach Abbrechen steht die Leseansicht offen, ich klickte die Karte statt „Bearbeiten“); nach Korrektur bestanden alle drei Browser. Kein Fehler im Prüfling.

| Angriff | Chromium | Firefox | WebKit |
|---|---|---|---|
| B1 Abbrechen lässt Frist stehen | bestanden | bestanden | bestanden |
| B2 „×“, neue Frist, „×“, speichern | bestanden | bestanden | bestanden |
| B3 Frist zu spät, zurückgerückt, „×“, speichern | bestanden | bestanden | bestanden |
| B4 Tagwechsel nach „×“, speichern | bestanden | bestanden | bestanden |

Finding F009 ist behoben: Code reference paula/web/app.js:596; der Fall „bestehender Eintrag mit Frist“ wird jetzt in allen drei Browsern vom Test und von B2 bis B4 belegt. Weitere Zitate der Runde 1 bis 2 bleiben gültig (die Verschiebung betrifft nur Zeilen ab 590; Zitate 210, 219, 323, 326, 349 liegen davor).

Confirmation:
  AC: AC-20
  Code reference: paula/web/app.js:596
  Evidence: „×“ leert Attribut und Wert und setzt valueAsDate zurück; in Chromium, Firefox und WebKit bleibt die Frist nach Speichern weg (Test und B1 bis B4), Abbrechen ändert nichts.
  Status: CONFIRMED

Dialog-Ergebnis: Fix hält in allen Angriffen; F009 behoben. Keine neue Spec-Verletzung.
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Finding F009 (Runde 3) ist mit dem nachgebesserten Fix behoben: paula/web/app.js:596, Beleg tests/test_oberflaeche.py::test_frist_leeren_und_speichern_in_jedem_browser in Chromium, Firefox und WebKit sowie Angriffe B1 bis B4.

Tests: 225 passed, 0 failed, 0 uebersprungen (Volllauf mit -v: docs/artifacts/befunde-live-pruefung/test-run-adversary-v.txt)
Edge cases: B1 bis B4 in allen drei Browsern gehalten; Höhenunterschied in Linux-WebKit als Plattformartefakt eingeordnet (Runde 3)
Regressions: keine gefunden
Checklist: 40/41 durch Tests und Code belegt; AC-31 (Handabnahme am iPhone und an der laufenden Instanz) bleibt bis nach der Auslieferung offen

## Geprüfte Dateien

- sha256:831cfe7a0e9deaaeb1f87cf35269e4d1d5b8051825f06cb0424799cee618a5d3  paula/__main__.py
- sha256:0cb8b16f85afe7a075d7d517569789eb91f590acac6f63ccb915aab48a29a838  paula/einrichten.py
- sha256:f2d019a4221a4e712a6641a211f128d90028bfb20c7122da5f79d4607d9e4347  paula/einstellungen.py
- sha256:2c48400f9303e970e650aaf8ae0d2331b5a95547429ed64a5d9db3d171650e84  paula/mail.py
- sha256:31dc0a32d913b3736f1316d0f1c1b0dd9050ade7b6420ec79d1eefaeefee706b  paula/regeln.py
- sha256:c2139f03d996bab519d2c2e24b80c71a2fc859f8c5dc72363cdaadfa0b41f31a  paula/sichern.py
- sha256:a7c85bbc131c6076c91fd22dac4aeaa50756a0e179b8e6b11286ffc0654da8d2  paula/speicher.py
- sha256:5d975593da5a1f6144b1e5dcc27b841407f74a74cb65582b98b1f5b437421627  paula/texte_de.py
- sha256:9efba08f39a9aa355983af3e47319eec017f9f9c5bf2e4e1ef989ae7823883c6  paula/texte_en.py
- sha256:119d9edf09fa0273f46b664f493c49861303b17f668fbdcdceb597ad289e472f  paula/web/app.css
- sha256:4d10e77a47fff122a2da0cec4f3749db634981003a02bb3537259e6da2325f94  paula/web/app.js

## Prüfbasis

- base: bed0111635f078585755e28185cdd669562f6e2e
- blob:8cbd32b5d1f448b4c0b7253ad1152437e48faa86  paula/__main__.py
- blob:6ebb18917e5481b2efd0084ccaf0ad866f0c3b8c  paula/einrichten.py
- blob:37864c4331e6e5f2611a568cd04673bcd8b8a473  paula/einstellungen.py
- blob:2f478a8a01b7b41b7db03920cd9ad1c185c05a4b  paula/mail.py
- blob:7ed9864a8249899f425279a5d8d15f6f987c9ce5  paula/regeln.py
- blob:90ac0f08fb256814811d802c44aee44050f4ce79  paula/sichern.py
- blob:70cf90f6353172b8ed2208bf4c0f175eb4d19a87  paula/speicher.py
- blob:b49480eb557d3d6accd6cd0e0c8b5cd4fcfb8ef0  paula/texte_de.py
- blob:70a0ccc4b18bcf868c57792dd5698c24d4509075  paula/texte_en.py
- blob:136aa67020447974bd5f020df9f2046aca02aa53  paula/web/app.css
- blob:7aeb532d801d6b07fce13a32539a95eaeaada556  paula/web/app.js
- fp:febe8b7acf931f745365b1488ced52c6e377436b68dd979b4b707178cba35c2c  paula/__main__.py
- fp:ed7237286fa398d1b872a81469a31f5fb64a612586b784e9377a571f5e0cb3a7  paula/einrichten.py
- fp:5fdbb999bfe980a4825ab5da92edf60a7a3ef5ad396dc7ff418637d1268146ba  paula/einstellungen.py
- fp:596f6d72a0acaeb529f4d6e5667bd1d4c20cb6e1182ce72687c1c6b2d577f0d1  paula/mail.py
- fp:c581333bd38915f5a441cde8ef614a0040edf477977d93863e1e3fd1ad15d832  paula/regeln.py
- fp:316664ba495d5a9f3a7751b9a72ea9731be270b6451258231a57d4ad4c2b0a10  paula/sichern.py
- fp:fb95d58a3a751953ad7d3d58e0bfb13cb55b18ba2eb3d12a200bcd0b02dd891f  paula/speicher.py
- fp:5e659573294013104cb0de045a9746f1f4e48389c3a096557f9a868f6c7c7cd5  paula/texte_de.py
- fp:bc96314b0aa4d1a944d373659c6c51c25b1d9a3e19c0d673ef906287c608420f  paula/texte_en.py
- fp:30d5aef8b16b6069fd5cf9eb67ca5502ad4465e369b4a66184a109f64fb975a5  paula/web/app.css
- fp:f6a5b6fc21167b068a73352f5726049dbfe60ed2fbfe3c0cfa72a792ceddef60  paula/web/app.js

## Geprüfte Dateien

- sha256:831cfe7a0e9deaaeb1f87cf35269e4d1d5b8051825f06cb0424799cee618a5d3  paula/__main__.py
- sha256:0cb8b16f85afe7a075d7d517569789eb91f590acac6f63ccb915aab48a29a838  paula/einrichten.py
- sha256:f2d019a4221a4e712a6641a211f128d90028bfb20c7122da5f79d4607d9e4347  paula/einstellungen.py
- sha256:2c48400f9303e970e650aaf8ae0d2331b5a95547429ed64a5d9db3d171650e84  paula/mail.py
- sha256:31dc0a32d913b3736f1316d0f1c1b0dd9050ade7b6420ec79d1eefaeefee706b  paula/regeln.py
- sha256:c2139f03d996bab519d2c2e24b80c71a2fc859f8c5dc72363cdaadfa0b41f31a  paula/sichern.py
- sha256:a7c85bbc131c6076c91fd22dac4aeaa50756a0e179b8e6b11286ffc0654da8d2  paula/speicher.py
- sha256:5d975593da5a1f6144b1e5dcc27b841407f74a74cb65582b98b1f5b437421627  paula/texte_de.py
- sha256:9efba08f39a9aa355983af3e47319eec017f9f9c5bf2e4e1ef989ae7823883c6  paula/texte_en.py
- sha256:119d9edf09fa0273f46b664f493c49861303b17f668fbdcdceb597ad289e472f  paula/web/app.css
- sha256:75fb6beea37d500f55727696163836fdb945f97be99b700d1dc3d85017e422c0  paula/web/app.js

## Prüfbasis

- base: bed0111635f078585755e28185cdd669562f6e2e
- blob:8cbd32b5d1f448b4c0b7253ad1152437e48faa86  paula/__main__.py
- blob:6ebb18917e5481b2efd0084ccaf0ad866f0c3b8c  paula/einrichten.py
- blob:37864c4331e6e5f2611a568cd04673bcd8b8a473  paula/einstellungen.py
- blob:2f478a8a01b7b41b7db03920cd9ad1c185c05a4b  paula/mail.py
- blob:7ed9864a8249899f425279a5d8d15f6f987c9ce5  paula/regeln.py
- blob:90ac0f08fb256814811d802c44aee44050f4ce79  paula/sichern.py
- blob:70cf90f6353172b8ed2208bf4c0f175eb4d19a87  paula/speicher.py
- blob:b49480eb557d3d6accd6cd0e0c8b5cd4fcfb8ef0  paula/texte_de.py
- blob:70a0ccc4b18bcf868c57792dd5698c24d4509075  paula/texte_en.py
- blob:136aa67020447974bd5f020df9f2046aca02aa53  paula/web/app.css
- blob:469ec324717a467a7e370fb1c3a100adf3fcf72d  paula/web/app.js
- fp:febe8b7acf931f745365b1488ced52c6e377436b68dd979b4b707178cba35c2c  paula/__main__.py
- fp:ed7237286fa398d1b872a81469a31f5fb64a612586b784e9377a571f5e0cb3a7  paula/einrichten.py
- fp:5fdbb999bfe980a4825ab5da92edf60a7a3ef5ad396dc7ff418637d1268146ba  paula/einstellungen.py
- fp:596f6d72a0acaeb529f4d6e5667bd1d4c20cb6e1182ce72687c1c6b2d577f0d1  paula/mail.py
- fp:c581333bd38915f5a441cde8ef614a0040edf477977d93863e1e3fd1ad15d832  paula/regeln.py
- fp:316664ba495d5a9f3a7751b9a72ea9731be270b6451258231a57d4ad4c2b0a10  paula/sichern.py
- fp:fb95d58a3a751953ad7d3d58e0bfb13cb55b18ba2eb3d12a200bcd0b02dd891f  paula/speicher.py
- fp:5e659573294013104cb0de045a9746f1f4e48389c3a096557f9a868f6c7c7cd5  paula/texte_de.py
- fp:bc96314b0aa4d1a944d373659c6c51c25b1d9a3e19c0d673ef906287c608420f  paula/texte_en.py
- fp:30d5aef8b16b6069fd5cf9eb67ca5502ad4465e369b4a66184a109f64fb975a5  paula/web/app.css
- fp:538df7b7677e34d117dd404c317281f53385c294a54abc1fd526e76ced848a80  paula/web/app.js
