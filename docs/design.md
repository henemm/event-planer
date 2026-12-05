# Paula plant: Design

Stand: vom Product Owner am 5.12.2026 freigegeben. Was der Planer kann, steht in `docs/produkt.md`; hier steht, wie er aussieht und bedient wird.
Maßgeblich ist der klickbare Entwurf `docs/entwurf/vorschau.html` (erfundene Beispieldaten; nur der Inhalt einer Seite ohne `<html>`-Gerüst, zum Ansehen in ein leeres Gerüst mit Viewport-Angabe einsetzen). Er ist Vorlage für Aufbau, Maße, Farben und deutsche Wortlaute, kein Bauteil. Dieses Dokument erklärt ihn und hält fest, was er nicht zeigt.

## Name und Symbol

- Name: **Paula plant** (Schwester von „Frieda Reist“).
- Symbol: Kalenderblatt mit Haken; abgerundetes Quadrat in der Akzentfarbe, oben ein heller Balken, darunter ein Haken. App-Symbol für den Startbildschirm und Favicon.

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
| Nebentext | `#5E6A65` | `#98A49F` |
| Linien | `#D3D9D0` | `#2B3532` |
| Akzent | `#1F6F5B` | `#62C7AB` |
| Schrift auf Akzent | `#FFFFFF` | `#0F1513` |
| Frist (Hinweis, überschritten) | `#C2412D` | `#F2735F` |

- Hell und dunkel folgen dem Gerät.
- Überschriften, Tageszahlen, Titel in Dialogen: „Bricolage Grotesque“ (fett). Alles andere: „Figtree“. Beide Schriften liefert die App selbst aus (nichts von fremden Servern, auch ohne Netz da); Rückfall auf die Systemschrift.
- Zeiten und Zähler mit gleich breiten Ziffern.
- Rundungen: Spalten 18 px, Karten 14 px, Eingabefelder 12 px, Dialoge 22 px, Auswahl-Pillen ganz rund. Karten tragen einen weichen Schatten statt eines Rahmens.

## Bausteine

### Kopfzeile (bleibt beim Rollen oben)
Symbol, Titel des Events mit Zeitraum klein darunter, Umschalter **Zeitraum | Tag** (Symbole, ab 900 px mit Wort), Filter-Knopf, Kreis mit dem Anfangsbuchstaben der Person.

- **Filter-Knopf** öffnet drei Schalter: „Nur meine“, „Erledigtes ausblenden“, „Vergangene Tage ausblenden“ (voreingestellt an). Ist „Nur meine“ oder „Erledigtes ausblenden“ aktiv, trägt der Knopf einen Punkt und unter der Kopfzeile steht je ein Hinweis-Knopf („Nur meine ✕“) zum schnellen Abschalten.
- **Personen-Kreis** öffnet die Einstellungen: Namen wechseln, Kalender abonnieren (alles oder nur meins, Adresse kopieren), Mit Claude verbinden (persönliche Verbindungsadresse kopieren), Erinnerungen (zwei Schalter: eigener Eintrag steht bald an; Frist rückt näher), Sprache.

### Zeitraum-Ansicht
- Erste Spalte **„Möglichst bald“** (ohne festen Tag), danach je Tag eine Spalte. Kopf: große Tageszahl, Wochentag, bei heute „Heute“; rechts ein kleiner Fortschrittsring mit „1/7“ (erledigt/gesamt). Die heutige Spalte ist in der Akzentfarbe getönt und umrandet.
- Vergangene Tage sind, wenn ausgeblendet, ein schmaler Streifen links („1 vergangener Tag“), ein Tipp blendet sie ein; eingeblendet sind sie blasser und tragen im Kopf „ausblenden“.
- Innerhalb eines Tages gliedern feine Zwischenzeilen: **Früh, Vormittag, Nachmittag, Abend, Irgendwann** (nur, wo es Einträge gibt). Einträge mit Uhrzeit stehen in der passenden Gruppe (vor 12 Uhr Vormittag, vor 18 Uhr Nachmittag, sonst Abend), nach Uhrzeit geordnet. In „Möglichst bald“ zählt die Frist, früheste zuerst, ohne Frist am Ende.
- **Frist-Hinweis:** Am Tag einer Frist steht oben in der Tagesspalte je offenem Eintrag eine rötlich getönte Zeile mit Fähnchen („Spätestens heute: 📌 Geschenke einpacken“); ein Tipp öffnet den Eintrag.
- **Schnelleingabe** unten in jeder Spalte: Titel tippen, Enter, der Eintrag steht in diesem Tag (Art Aufgabe, zuständig die eigene Person, „irgendwann“). Beginnt der Text mit einer Uhrzeit („15:00 Kaffee“), wird sie übernommen, Dauer eine Stunde. Das Feld bleibt für den nächsten Eintrag bereit.
- **Ziehen** einer Karte auf eine andere Spalte verschiebt sie.

### Tag-Ansicht
- **Tagesleiste:** Pillen „mögl. bald“ und je Tag Wochentag und Tageszahl; der gewählte Tag in der Akzentfarbe; ein Punkt unter Tagen, an denen die eigene Person noch etwas Offenes hat; bei ausgeblendeten vergangenen Tagen vorn ein „‹“ zum Einblenden.
- Darunter der Tag als **Ablauf**: Überschrift mit Datum, „Heute“ und Fortschrittsring; links eine schmale Zeitspalte (Uhrzeit, darunter Dauer), rechts die Karten in voller Breite, gegliedert wie oben. Karten zeigen hier auch Ort, Notiz und alle Zusatzfelder.
- **Wischen** nach links oder rechts wechselt den Tag (rastet ein); die Tagesleiste folgt. Pfeiltasten und Pfeilknöpfe tun dasselbe.

### Karte
- Links der runde Haken (Tipp hakt ab, ohne zu öffnen; großzügige Tippfläche).
- Bei fester Uhrzeit darüber klein in der Akzentfarbe „14:00 · 1,5 Std.“ (in der Tag-Ansicht steht die Zeit stattdessen in der Zeitspalte); eine grobe Tageszeit zeigt nur die Gruppe. In „Möglichst bald“: „spätestens 24.12.“, rot, wenn überschritten.
- Titel mit Emoji davor (eigenes Emoji des Eintrags, sonst das der Art).
- Fußzeile: Zuständige als Kreise mit Anfangsbuchstaben (eigene Person in der Akzentfarbe) oder Pille „Alle“; Zähler der Unterpunkte „2/4“; Zusatzfelder, die für die Karte freigegeben sind („Kosten 45 €“).
- **Erledigt** schrumpft die Karte auf eine blasse Zeile: Haken gefüllt, Titel durchgestrichen, sonst nichts.

### Eintrag geöffnet: Leseansicht
- Getönter Kopf mit großem Haken, Art in kleiner Schrift, Titel mit Emoji.
- Darunter nur, was ausgefüllt ist, je Zeile mit Linien-Symbol: Tag und Zeit (mit Ende: „14:00 bis 15:30 Uhr · 1,5 Std.“) bzw. „Möglichst bald“ mit Frist; Zuständige mit Namen; Ort; Notiz; Unterpunkte (hier direkt abhakbar); Zusatzfelder.
- **„Verschieben auf“**: eine Reihe Pillen mit allen Tagen und „Möglichst bald“; ein Tipp verschiebt sofort. Das ist der Weg zum Verschieben auf dem Handy.
- Unten „Bearbeiten“ und „Fertig“.

### Eintrag bearbeiten
- Reihenfolge: Titel mit Emoji-Knopf davor (zeigt blass das Emoji der Art; Auswahl öffnet ein Raster, erste Möglichkeit „Kein eigenes Emoji“), Art (Pillen mit Emoji), Tag, „Spätestens bis“ (freiwillig, nur bei „Möglichst bald“), Zeit (Tageszeit | Uhrzeit; bei Uhrzeit Beginn und Dauer, Vorgabe eine Stunde; entfällt bei „Möglichst bald“), Zuständig („Alle“ und die Personen).
- **„Weitere Angaben“** klappt Ort, Notiz, Unterpunkte und Zusatzfelder auf; von selbst offen, wenn etwas davon ausgefüllt ist.
- Unten „Speichern“, „Abbrechen“, rechts unauffällig „Löschen“. Nach dem Speichern erscheint wieder die Leseansicht.

### Erstes Öffnen
Dialog „Wer bist du?“: die Personen als große Knöpfe, darunter „Nicht dabei?“ mit Feld für einen neuen Namen. Derselbe Dialog dient zum Namenswechsel.

## Verhalten je Bildschirmgröße

| | Handy (unter 640 px) | Tablet (640 bis 1099 px) | Desktop (ab 1100 px) |
|---|---|---|---|
| Ansicht beim Start | Tag (heute) | Zeitraum | Zeitraum |
| Zeitraum | Spalten zum Wischen, je 86 % der Breite, rasten ein | Spalten mindestens 240 px, seitlich wischbar, rasten ein | alle Spalten nebeneinander, gleich breit |
| Tag | Ablauf in voller Breite, Wischen wechselt den Tag | Ablauf höchstens 720 px breit, mittig; Pfeile neben der Tagesleiste | wie Tablet |
| Neuer Eintrag | runder Plus-Knopf unten rechts (öffnet das Formular für den gezeigten Tag) und Schnelleingabe am Ende des Tages | Schnelleingabe in jeder Spalte | Schnelleingabe in jeder Spalte |
| Eintrag öffnen | Blatt von unten über die volle Breite | Dialog mittig, höchstens 520 px | Seitenleiste rechts (440 px), das Board bleibt sichtbar |
| Filter, Einstellungen | Blatt von unten | Dialog mittig | Dialog mittig |
| Verschieben | „Verschieben auf“ in der Leseansicht | dazu Ziehen | dazu Ziehen mit der Maus |
| Kopfzeile | ohne Symbol, Titel gekürzt mit „…“ | vollständig | vollständig, Umschalter mit Worten |

Die Seite selbst rollt nie seitwärts; seitlich bewegen sich nur Spalten, Tagesablauf und Tagesleiste. Alles ist mit der Tastatur bedienbar und hat einen sichtbaren Fokusrahmen; Bewegung nimmt Rücksicht auf die Geräte-Einstellung „weniger Bewegung“.

## Was der Entwurf nicht zeigt

- Englische Texte (kommen aus dem Textkatalog; die deutschen Wortlaute des Entwurfs sind die Vorlage).
- Verwaltung von Personen, Arten (Bezeichnung, Emoji, „im Kalender zeigen“) und Zusatzfeldern eines Events: als weitere Punkte in den Einstellungen, im selben Stil wie die übrigen Dialoge.
- Zustände ohne Netz: eine unaufdringliche Zeile unter der Kopfzeile („Ohne Netz, Haken werden nachgetragen“).
- Leeres Event: jede Spalte zeigt „Noch nichts geplant.“ und die Schnelleingabe.
