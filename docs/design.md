# Paula plant: Design

Stand: vom Product Owner am 5.12.2026 freigegeben. Was der Planer kann, steht in `docs/produkt.md`; hier steht, wie er aussieht und bedient wird.
Maßgeblich ist der klickbare Entwurf `docs/entwurf/vorschau.html` (erfundene Beispieldaten; nur der Inhalt einer Seite ohne `<html>`-Gerüst, zum Ansehen in ein leeres Gerüst mit Viewport-Angabe einsetzen). Er ist Vorlage für Aufbau, Maße, Farben und deutsche Wortlaute, kein Bauteil. Dieses Dokument erklärt ihn und hält fest, was er nicht zeigt.

## Name und Symbol

- Name: **Paula plant** (Schwester von „Frieda Reist“).
- Symbol: Kalenderblatt mit Haken; abgerundetes Quadrat in der Akzentfarbe, oben ein heller Balken, darunter ein Haken. App-Symbol für den Startbildschirm und Favicon.
- **Symbol je Event (Issue #60, Entscheidung des Product Owners vom 16.12.2026):** Hat ein Event ein Emoji, steht dieses auf der Akzentfarbe `#1F6F5B` statt des Kalenderblatts, im Browser-Tab und auf dem Startbildschirm; in „Meine Events“ steht es vor dem Titel, in der Kopfzeile ab 640 px anstelle des Symbols. Ohne Wahl bleibt überall der Haken. Seiten ohne Event behalten das Paula-Symbol.

## Leitgedanken

- **Inhalt zuerst.** Eine schmale Kopfzeile, darunter sofort der Plan. Filter und Einstellungen liegen hinter je einem Knopf.
- **Wie ein Kalender.** Tage als Spalten mit großer Tageszahl; der Tag als Ablauf mit Uhrzeiten. Heute ist hervorgehoben.
- **Ruhig.** Karten sind weiß, Arten haben keine Farbe, sondern ein Emoji vor dem Titel. Eine einzige Akzentfarbe (Heute, Haken, Hauptknöpfe); Rot nur für Fristen.
- **Erst lesen, dann bearbeiten.** Antippen zeigt die Angaben; das Formular kommt erst über „Bearbeiten“.
- **Bekannte Muster** aus heutigen Kalender- und Aufgaben-Apps statt eigener Erfindungen: Wochenleiste, Tagesablauf zum Wischen, Blatt von unten, Seitenleiste, Plus-Knopf, Schnelleingabe.

## Farben und Schrift

| Zweck | Hell | Dunkel |
|---|---|---|
| Seitengrund | `#F2F4F0` | `#111614` |
| Fläche (Karten, Dialoge) | `#FFFFFF` | `#1D2523` |
| Spaltengrund, stille Knöpfe | `#E8EBE5` | `#171D1B` |
| Schrift | `#1A2521` | `#E9EEEB` |
| Nebentext | `#4C5752` | `#98A49F` |
| Linien | `#D3D9D0` | `#2B3532` |
| Akzent | `#1F6F5B` | `#62C7AB` |
| Schrift auf Akzent | `#FFFFFF` | `#0F1513` |
| Frist (Hinweis, überschritten) | `#C2412D` | `#F2735F` |

- Hell und dunkel folgen dem Gerät.
- **Kontrast (Live-Prüfung, Befund 7):** Nebentext erreicht in beiden Farbschemata auf Fläche, Seitengrund und Spaltengrund mindestens 4,5:1 (WCAG AA); die Werte der Tabelle gelten in `app.css` (`--muted`). Vergangene Spalten dämpfen den Hintergrund, nicht den Text (keine Durchsichtigkeit auf Schrift); dasselbe gilt für erledigte Karten, Frist-Hinweis, Gruppenköpfe und den Fortschritt. Geprüft mit axe, hell und dunkel.
- Schriftgrößen stehen in rem, damit die Textvergrößerung des Browsers greift; Eingabefelder haben mindestens 16 px (sonst zoomt iOS-Safari beim Antippen hinein).
- Überschriften, Tageszahlen, Titel in Dialogen: „Bricolage Grotesque“ (fett). Alles andere: „Figtree“. Beide Schriften liefert die App selbst aus (nichts von fremden Servern, auch ohne Netz da); Rückfall auf die Systemschrift.
- Zeiten und Zähler mit gleich breiten Ziffern.
- Rundungen: Spalten 18 px, Karten 14 px, Eingabefelder 12 px, Dialoge 22 px, Auswahl-Pillen ganz rund. Karten tragen einen weichen Schatten statt eines Rahmens.

## Bausteine

### Kopfzeile (bleibt beim Rollen oben)
Symbol (das des Events, sonst der Paula-Haken), Titel des Events mit Zeitraum klein darunter, Umschalter **Zeitraum | Tag** (Symbole, ab 900 px mit Wort; jeder Knopf mindestens 44 px breit), Filter-Knopf, Kreis der Person (38 px, siehe „Personen-Kreise“).

- **Filter-Knopf** öffnet drei Schalter: „Nur meine“, „Erledigtes ausblenden“, „Vergangene Tage ausblenden“ (voreingestellt an). Ist „Nur meine“ oder „Erledigtes ausblenden“ aktiv, trägt der Knopf einen Punkt und unter der Kopfzeile steht je ein Hinweis-Knopf („Nur meine ✕“) zum schnellen Abschalten.
- **Personen-Kreis** öffnet die Einstellungen: Namen wechseln, Kalender abonnieren (alles oder nur meins, Adresse kopieren), Mit Claude verbinden (persönliche Verbindungsadresse kopieren), Erinnerungen (zwei Schalter: eigener Eintrag steht bald an; Frist rückt näher), Sprache.

### Zeitraum-Ansicht
- Erste Spalte **„Möglichst bald“** (ohne festen Tag), danach je Tag eine Spalte. Kopf: große Tageszahl, Wochentag, bei heute „Heute“; rechts ein kleiner Fortschrittsring mit „1/7“ (erledigt/gesamt). Die heutige Spalte ist in der Akzentfarbe getönt und umrandet.
- Vergangene Tage sind, wenn ausgeblendet, ein schmaler Streifen links („1 vergangener Tag“), ein Tipp blendet sie ein; eingeblendet ist ihr Spaltengrund gedämpft (die Schrift bleibt voll deckend) und sie tragen im Kopf „ausblenden“.
- Innerhalb eines Tages gliedern feine Zwischenzeilen: **Früh, Vormittag, Nachmittag, Abend, Irgendwann** (nur, wo es Einträge gibt). Einträge mit Uhrzeit stehen in der passenden Gruppe (vor 12 Uhr Vormittag, vor 18 Uhr Nachmittag, sonst Abend), nach Uhrzeit geordnet. In „Möglichst bald“ zählt die Frist, früheste zuerst, ohne Frist am Ende.
- **Frist-Hinweis:** Am Tag einer Frist steht oben in der Tagesspalte je offenem Eintrag eine rötlich getönte Zeile mit Fähnchen („Spätestens heute: 📌 Geschenke einpacken“); ein Tipp öffnet den Eintrag.
- **Schnelleingabe** unten in jeder Spalte: Titel tippen, Enter, der Eintrag steht in diesem Tag (Art Aufgabe, zuständig die eigene Person, „irgendwann“). Beginnt der Text mit einer Uhrzeit („15:00 Kaffee“), wird sie übernommen, Dauer eine Stunde. Das Feld bleibt für den nächsten Eintrag bereit.
- **Ziehen** einer Karte auf eine andere Spalte verschiebt sie.
- **Breite (Entscheidung des Product Owners nach der Live-Prüfung):** Jede Tagesspalte ist auf allen Breiten mindestens 240 px breit. Passen nicht alle nebeneinander, rollt die Reihe seitlich und rastet ein; kurze Events sehen aus wie bisher, die Spalten teilen sich die Breite. Ab 640 px stehen dann in der Kopfzeile drei Knöpfe „‹“, „Heute“, „›“ (je 44 px hoch, nur sichtbar, wenn die Reihe überläuft): Die Pfeile blättern um rund 80 % der sichtbaren Breite, „Heute“ stellt die heutige Spalte nach vorn. Beim Öffnen steht „Heute“ vorn. Verworfen: Umbruch der Tage in Zeilen.

### Tag-Ansicht
- **Tagesleiste:** Pillen „mögl. bald“ und je Tag Wochentag und Tageszahl; der gewählte Tag in der Akzentfarbe; ein Punkt unter Tagen, an denen die eigene Person noch etwas Offenes hat; bei ausgeblendeten vergangenen Tagen vorn ein „‹“ zum Einblenden.
- Darunter der Tag als **Ablauf**: Überschrift mit Datum, „Heute“ und Fortschrittsring; links eine schmale Zeitspalte (Uhrzeit, darunter Dauer), rechts die Karten in voller Breite, gegliedert wie oben. Karten zeigen hier auch Ort, Notiz und alle Zusatzfelder.
- **Wischen** nach links oder rechts wechselt den Tag (rastet ein); die Tagesleiste folgt. Pfeiltasten und Pfeilknöpfe tun dasselbe.

### Karte
- Links der runde Haken (Tipp hakt ab, ohne zu öffnen; großzügige Tippfläche).
- Bei fester Uhrzeit darüber klein in der Akzentfarbe „14:00 · 1,5 Std.“ (in der Tag-Ansicht steht die Zeit stattdessen in der Zeitspalte); eine grobe Tageszeit zeigt nur die Gruppe. In „Möglichst bald“: „spätestens 24.12.“, rot, wenn überschritten.
- Titel mit Emoji davor (eigenes Emoji des Eintrags, sonst das der Art).
- Fußzeile: Zuständige als Kreise (siehe „Personen-Kreise“, eigene Person mit Ring) oder Pille „Alle“; Zähler der Unterpunkte „2/4“; Zusatzfelder, die für die Karte freigegeben sind („Kosten 45 €“).
- **Erledigt** schrumpft die Karte auf eine gedämpfte Zeile (halb durchsichtiger Grund, Titel in Nebentext-Farbe): Haken gefüllt, Titel durchgestrichen, sonst nichts.
- **Eben abgehakt** (Issue #68): Der Haken federt und zeichnet sich, der Titel wird durchgestrichen. Sind erledigte Einträge ausgeblendet, bleibt die Karte rund 4 Sekunden in voller Höhe stehen (Zeit und Fußzeile blasser) und klappt dann zu; bis dahin nimmt ein zweiter Tipp auf den Haken das Abhaken zurück. Jeder weitere Tipp startet die Frist für alle neu, damit nichts unter dem Finger verrutscht. Der Frist-Hinweis in der Tagesspalte wartet genauso. Bei „weniger Bewegung“ gilt dieselbe Frist ohne Animation.
- **Bedienung (Live-Prüfung, Befund 8 und 9):** Die Karte besteht aus zwei Knöpfen nebeneinander, dem Haken und dem Inhalt (öffnet den Eintrag), ohne verschachtelte Bedienelemente; der Name des Inhalt-Knopfs enthält den sichtbaren Text. Jede Karte ist mindestens 44 px hoch; die Tippfläche des Hakens ist mindestens 44 px × 44 px und bleibt auf der eigenen Karte.

### Eintrag geöffnet: Leseansicht
- Getönter Kopf mit großem Haken, Art in kleiner Schrift, Titel mit Emoji.
- Darunter nur, was ausgefüllt ist, je Zeile mit Linien-Symbol: Tag und Zeit (mit Ende: „14:00 bis 15:30 Uhr · 1,5 Std.“) bzw. „Möglichst bald“ mit Frist; Zuständige mit Namen; Ort; Notiz; Unterpunkte (hier direkt abhakbar); Zusatzfelder.
- **„Verschieben auf“**: eine Reihe Pillen mit allen Tagen und „Möglichst bald“; ein Tipp verschiebt sofort. Das ist der Weg zum Verschieben auf dem Handy.
- Unten „Bearbeiten“ und „Fertig“.
- **Verlauf (Issue #11):** unter den Knöpfen, unauffällig (Nebentext, 0,8125 rem, Linie oben) die Zeile „Zuletzt geändert von Omi, gestern 18:30“, bei Claude mit „· über Claude“; der Zeitpunkt nach der Uhr des Geräts (heute, gestern, sonst Datum). Rechts „›“, kein Standardmarker; ein Tipp oder die Tastatur klappt die Liste auf: je Änderung Kreis, Name, „über Claude“, Zeitpunkt und was sich geändert hat (Titel alt → neu, Verschoben, Abgehakt, Notiz geändert ohne Wortlaut …), neueste zuerst, „Angelegt“ am Ende. Höchstens 50 Änderungen je Eintrag. Einträge von vor dem Verlauf zeigen nur „Angelegt am …“, nicht aufklappbar.

### Eintrag bearbeiten
- Reihenfolge: Titel mit Emoji-Knopf davor (zeigt blass das Emoji der Art; Auswahl öffnet das Emoji-Fenster, siehe unten), Art (Pillen mit Emoji), Tag, „Spätestens bis“ (freiwillig, nur bei „Möglichst bald“), Zeit (Tageszeit | Uhrzeit; bei Uhrzeit Beginn und Dauer, Vorgabe eine Stunde; entfällt bei „Möglichst bald“), Zuständig („Alle“ und die Personen).
- **„Weitere Angaben“** klappt Ort, Notiz, Unterpunkte und Zusatzfelder auf; von selbst offen, wenn etwas davon ausgefüllt ist.
- Unten „Speichern“, „Abbrechen“, rechts unauffällig „Löschen“. Nach dem Speichern erscheint wieder die Leseansicht.
- **„Spätestens bis“:** Ein „×“ daneben (Tippfläche 44 px), nur sichtbar mit eingetragener Frist, leert sie. Eine Frist nach dem letzten Tag des Events wird auf den letzten Tag gesetzt, mit der Meldung „Die Frist kann höchstens am letzten Tag des Events liegen (…)“.

### Personen-Kreise (Issue #10)
- Jede Person hat eine feste Farbe aus acht, im Event nach Seltenheit vergeben; sie ändert sich nie. Variante „gedämpft“: Fläche 16 % Farbe auf der Fläche, Schrift 62 % Farbe in der Schriftfarbe; Kontrast in hell und dunkel mindestens 4,5:1 (gerechnet und mit axe geprüft).

| Farbe | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Hell | `#2B5FB3` | `#B4501A` | `#7A3FA8` | `#0F6E7C` | `#B0306A` | `#5F6B12` | `#7B5230` | `#4A5568` |
| Dunkel | `#8FB4F5` | `#F2A36E` | `#C9A2EE` | `#6FCBD9` | `#F28DB8` | `#C3CF6A` | `#D4AD88` | `#AEB9CC` |

- Im Kreis steht das Kürzel: ein Buchstabe, wenn niemand sonst im Event so beginnt („S“, „J“, „M“); sonst zwei Zeichen („Om“, „Op“, „Ol“), etwas kleiner gesetzt. Ein eigenes Emoji steht statt des Kürzels, in derselben Tönung.
- Der eigene Kreis trägt einen Ring in Schriftfarbe mit schmalem Abstand (statt der früheren gefüllten Akzentfläche), hell und dunkel sichtbar.
- Größen: 24 px auf Karten, in der Leseansicht, in den Zuständig-Pillen und im Verlauf; 38 px im Kopf, in „Wer bist du?“ und auf der Personen-Seite. Überall dieselbe Farbe und dasselbe Kürzel.
- **Personen-Seite:** Hinweis „Namen lassen sich direkt ändern. Ein Tipp auf den Kreis wählt ein Emoji. Wer entfernt wird, verliert nur die Zuständigkeit; die Einträge bleiben.“ Der Kreis ist ein Knopf und öffnet das Emoji-Fenster mit der Überschrift „Emoji für Omi wählen“ und „Kein Emoji (Kürzel „Om“ zeigen)“.

### Emoji-Fenster (Eintrag bearbeiten, Arten, Personen und Event)
- Oben das Feld **„Eigenes Emoji“** mit dem Hinweis „Hier tippen und auf der Emoji-Tastatur eins aussuchen.“ (gewöhnliches Textfeld, Schrift mindestens 16 px, 44 px hoch). Übernommen wird genau ein Emoji; bei Text oder mehreren Emojis erscheint „Bitte genau ein Emoji eingeben, keinen Text.“, und das bisherige bleibt.
- Darunter die feste Auswahl mit 48 Emojis (die bisherigen 24 und 🎈 🎆 🍰 🍕 🍝 🥘 🍷 🍺 🧃 🧊 🔥 🏕️ 🏖️ 🏔️ 🚲 ✈️ 🚌 🧳 🛏️ 🧺 🐕 👶 💶 📞), jedes mit mindestens 44 px Tippfläche; beim Eintrag zuerst „Kein eigenes Emoji“. Ein frei gesetztes Emoji außerhalb der Auswahl bleibt erhalten und steht auf dem Knopf.
- **Symbol des Events (Issue #60):** Im Fenster „Titel und Zeitraum“ steht links vom Titel ein Emoji-Knopf, bedienbar für alle im Event, auch wenn Titel und Zeitraum für sie nur als Text erscheinen. Das Fenster darunter trägt die Überschrift „Symbol des Events“ und bietet „Kein eigenes Symbol (Paula-Haken)“. Ein Tipp gilt sofort für alle, ohne „Speichern“; angefangene Eingaben bleiben stehen.

### Einstellungen: „Event löschen“
- Unter „Dieses Event“ als letzter Punkt (nach „Zusatzfelder“) ein eigener Punkt **„Event löschen“**, rot abgesetzt. Kleine Zeile darunter: für den Anleger „Alle Einträge verschwinden, für alle“, für alle anderen „Das kann nur {Name}“ bzw. „Das kann nur der Admin“.
- Ein Tipp öffnet die Seite „Event löschen“: Titel und Zeitraum, für den Anleger dazu Zahl der Personen und Einträge, der Hinweis, dass alle Einträge, der Link und das Kalender-Abo verschwinden und sich das nicht rückgängig machen lässt; direkt darunter (oben im Fenster, nicht unter der Safari-Leiste) „Event löschen“ und „Zurück“. Gelöscht wird erst beim zweiten Tipp („Wirklich löschen? Noch einmal tippen“). Wer das Event nicht angelegt hat, sieht statt des Knopfs, wer es löschen kann. Der Verweis am Ende von „Titel und Zeitraum“ entfällt.

### Erstes Öffnen
Dialog „Wer bist du?“: die Personen als große Knöpfe, darunter „Nicht dabei?“ mit Feld für einen neuen Namen. Derselbe Dialog dient zum Namenswechsel.

## Verhalten je Bildschirmgröße

| | Handy (unter 640 px) | Tablet (640 bis 1099 px) | Desktop (ab 1100 px) |
|---|---|---|---|
| Ansicht beim Start | Tag (heute) | Zeitraum | Zeitraum |
| Zeitraum | Spalten zum Wischen, je 86 % der Breite, rasten ein | Spalten mindestens 240 px, seitlich wischbar, rasten ein; Knöpfe „‹“, „Heute“, „›“ bei Überlauf | Spalten mindestens 240 px; passen alle, teilen sie sich die Breite, sonst seitlich rollend mit Knöpfen „‹“, „Heute“, „›“ |
| Tag | Ablauf in voller Breite, Wischen wechselt den Tag | Ablauf höchstens 720 px breit, mittig; Pfeile neben der Tagesleiste | wie Tablet |
| Neuer Eintrag | runder Plus-Knopf unten rechts (öffnet das Formular für den gezeigten Tag) und Schnelleingabe am Ende des Tages | Schnelleingabe in jeder Spalte | Schnelleingabe in jeder Spalte |
| Eintrag öffnen | Blatt von unten über die volle Breite | Dialog mittig, höchstens 520 px | Seitenleiste rechts (440 px), das Board bleibt sichtbar |
| Filter, Einstellungen | Blatt von unten | Dialog mittig | Dialog mittig |
| Verschieben | „Verschieben auf“ in der Leseansicht | dazu Ziehen | dazu Ziehen mit der Maus |
| Kopfzeile | ohne Symbol, Titel bis zu zwei Zeilen (umbrechend etwas kleiner), danach gekürzt mit „…“ | vollständig | vollständig, Umschalter mit Worten |

Die Seite selbst rollt nie seitwärts; seitlich bewegen sich nur Spalten, Tagesablauf und Tagesleiste. Alles ist mit der Tastatur bedienbar und hat einen sichtbaren Fokusrahmen; Bewegung nimmt Rücksicht auf die Geräte-Einstellung „weniger Bewegung“.

## Was der Entwurf nicht zeigt

- Englische Texte (kommen aus dem Textkatalog; die deutschen Wortlaute des Entwurfs sind die Vorlage).
- Verwaltung von Personen, Arten (Bezeichnung, Emoji, „im Kalender zeigen“) und Zusatzfeldern eines Events: als weitere Punkte in den Einstellungen, im selben Stil wie die übrigen Dialoge.
- Zustände ohne Netz: eine unaufdringliche Zeile unter der Kopfzeile („Ohne Netz, Haken werden nachgetragen“).
- Leeres Event: jede Spalte zeigt „Noch nichts geplant.“ und die Schnelleingabe.
