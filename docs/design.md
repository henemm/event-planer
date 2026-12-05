# Paula plant: Design

Stand: mit dem Product Owner am 5.12.2026 abgestimmt. Was der Planer kann, steht in `docs/produkt.md`; hier steht, wie er aussieht und sich anfühlt.
Der klickbare Entwurf mit erfundenen Beispieldaten liegt in `docs/entwurf/vorschau.html` (nur Inhalt einer Seite, ohne `<html>`-Gerüst; er ist Anschauung, kein Bauteil).

Zwei Punkte hat der Product Owner nach dem letzten Stand des Entwurfs noch entschieden, sie fehlen in der Vorschau und gelten trotzdem:

- Ein Eintrag darf das Emoji seiner Art durch ein eigenes ersetzen (Auswahlfeld neben dem Titel im Formular, mit „Kein eigenes Emoji“).
- Die Vorschau enthält unten noch die drei Namensvorschläge; gewählt ist „Paula plant“.

## Name und Symbol

- Name: **Paula plant** (Schwester von „Frieda Reist“).
- Symbol: ein Kalenderblatt mit Haken; abgerundetes Quadrat in Blau (`#2F6FDB`), oben ein heller Balken als Blattkopf, darunter ein weißer Haken. Es dient als App-Symbol für den Startbildschirm und als Favicon.

## Leitgedanken

- **Wie ein Wandkalender.** Jeder Tag ist eine Spalte mit großer Tageszahl und Wochentag; heute trägt die Tageszahl einen roten Kreis.
- **Ruhig.** Karten sind weiß, Arten haben keine Farbe. Die einzige Signalfarbe im Board ist das Rot für „heute“ und für überschrittene Fristen.
- **Die Art ist ein Emoji** vor dem Titel, auf der Karte, in der Leseansicht und im Kalender.
- **Erst lesen, dann bearbeiten.** Das Formular erscheint nie ungefragt.

## Farben und Schrift

| Zweck | Hell | Dunkel |
|---|---|---|
| Seitengrund | `#EDF0F3` | `#11161C` |
| Fläche (Karten, Dialoge) | `#FFFFFF` | `#1C232B` |
| Spaltengrund | `#F6F8FA` | `#161C23` |
| Schrift | `#18212B` | `#E8EDF2` |
| Nebentext | `#5B6875` | `#96A3B0` |
| Linien | `#D7DDE4` | `#2D3742` |
| Heute, Frist überschritten | `#D43D33` | `#F0655A` |
| Fokusrahmen, Symbol | `#2F6FDB` | `#74A6F7` |

- Helles und dunkles Aussehen folgen dem Gerät.
- Überschriften, Tageszahlen und Titel in Dialogen: „Bricolage Grotesque“ (fett). Alles andere: „Figtree“. Beide werden mit der App ausgeliefert (nicht von fremden Servern geladen), damit sie auch ohne Netz da sind; Rückfall auf die Systemschrift.
- Zahlen in Zeiten und Zählern mit gleich breiten Ziffern.
- Rundungen: Spalten 14 px, Karten und Eingabefelder 10 px, Schalter als Pillen.

## Bausteine

### Kopf
- Titel des Events groß, darunter der Zeitraum in Worten.
- Rechts die Pille mit Anfangsbuchstabe und Name der Person; ein Tipp öffnet die **Einstellungen**: Namen wechseln, Kalender abonnieren (alles oder nur meins, Adresse kopieren), Mit Claude verbinden (persönliche Verbindungsadresse kopieren), Erinnerungen (zwei Schalter: eigener Eintrag steht bald an; Frist rückt näher), Sprache.

### Leiste
- Umschalter **Zeitraum | Tag**.
- Drei Filter als Pillen mit Kästchen: „Nur meine“, „Erledigtes ausblenden“, „Vergangene Tage ausblenden“ (voreingestellt an).
- Pfeile zurück/weiter (blättern in der Tagesansicht den Tag, in der Zeitraum-Ansicht die Spalten, wenn nicht alle auf den Bildschirm passen).
- Knopf „+ Eintrag“ (dunkel gefüllt).
- Darunter eine Zeile mit den Arten des Events: Emoji und Bezeichnung.

### Spalte
- Kopf: Tageszahl im Kreis (heute rot gefüllt), daneben Wochentag ausgeschrieben, darunter klein „Heute · 5 offen“ bzw. „3 offen“ oder „alles erledigt“.
- Erste Spalte **„Möglichst bald“** mit der Zahl der offenen Einträge. Sie bleibt immer sichtbar, auch wenn vergangene Tage ausgeblendet sind.
- Vergangene Tage, wenn eingeblendet: Kopf abgeschwächt.
- Hinweis auf Fristen: Am Tag einer Frist steht oben in der Tagesspalte je offenem Eintrag eine schmale, gestrichelt umrandete Zeile mit Fähnchen: „Spätestens heute: 📌 Geschenke einpacken“ (an anderen Tagen „Spätestens an diesem Tag: …“). Ein Tipp öffnet den Eintrag.
- Unten in jeder Spalte „+ Eintrag“ (gestrichelt), legt einen Eintrag für diesen Tag an.

### Karte
- Links der runde Haken (ein Tipp hakt ab, ohne die Karte zu öffnen).
- Titel mit Emoji davor (eigenes Emoji, sonst das der Art).
- Darunter die Zeit: „14:00 · 1,5 Std.“ oder die Tageszeit („vormittags“); in „Möglichst bald“ stattdessen „spätestens 24.12.“ (rot, wenn überschritten und offen).
- Fußzeile: Zuständige als Kreise mit Anfangsbuchstaben (die eigene Person dunkel gefüllt) oder die Pille „Alle“; Zähler der Unterpunkte „2/4“ mit Kästchen-Symbol; Zusatzfelder, die für die Karte freigegeben sind („Kosten 45 €“).
- Erledigt: Haken gefüllt, Titel durchgestrichen, Karte blasser.
- In der Tagesansicht ist die Karte breiter und zeigt zusätzlich Ort, Notiz und alle Zusatzfelder.

### Karte geöffnet: Leseansicht
- Kopf: großer Haken, darüber klein die Art, darunter der Titel mit Emoji.
- Darunter nur, was ausgefüllt ist, je Zeile mit einem schlichten Linien-Symbol: Tag und Zeit (mit Ende: „14:00 bis 15:30 Uhr · 1,5 Std.“) bzw. „Möglichst bald“ mit Frist, Zuständige mit Namen, Ort, Notiz, Unterpunkte (hier direkt abhakbar), Zusatzfelder.
- Unten links „Bearbeiten“, rechts „Fertig“.

### Karte geöffnet: Bearbeiten
- Felder in dieser Reihenfolge: Titel (mit Emoji-Auswahl davor), Art (Pillen mit Emoji), Tag (Auswahl, erste Möglichkeit „Möglichst bald (ohne festen Tag)“), „Spätestens bis“ (nur bei „Möglichst bald“), Zeit (Umschalter Tageszeit | Uhrzeit; bei Uhrzeit Beginn und Dauer, Vorgabe eine Stunde; entfällt bei „Möglichst bald“), Zuständig (Pillen „Alle“ und die Personen), Ort, Notiz, Unterpunkte (abhaken, hinzufügen), Zusatzfelder des Events.
- Unten „Speichern“, „Abbrechen“ und rechts unauffällig „Löschen“. Nach dem Speichern erscheint wieder die Leseansicht.

### Erstes Öffnen
- Dialog „Wer bist du?“: die Personen als große Knöpfe, darunter „Nicht dabei?“ mit Feld für einen neuen Namen. Derselbe Dialog dient zum Wechseln des Namens.

## Verhalten je Bildschirmgröße

| | Handy (unter 640 px) | Tablet (640 bis 1099 px) | Desktop (ab 1100 px) |
|---|---|---|---|
| Ansicht beim Start | Tag (heute) | Zeitraum | Zeitraum |
| Zeitraum-Ansicht | Spalten zum Wischen, je eine fast bildschirmbreit, rastet ein | Spalten mindestens 230 px breit, seitlich wischbar, rastet ein, Pfeile | alle Spalten nebeneinander, gleich breit |
| Tagesansicht | Tagesleiste (Pillen mit Wochentag und Tageszahl, davor „mögl. bald“), darunter die Karten des Tages in voller Breite | wie Handy, Karten höchstens 680 px breit | wie Tablet |
| Filter | eine Zeile, seitlich wischbar | umbrechend | in einer Zeile mit dem Umschalter |
| Dialoge | von unten als Blatt über die volle Breite | mittig, höchstens 560 px breit | mittig, höchstens 560 px breit |
| Verschieben | über „Bearbeiten“ → Tag; langes Drücken und Ziehen, wo es zuverlässig geht | Ziehen | Ziehen mit der Maus |

Die Seite selbst rollt nie seitwärts; seitlich bewegt sich nur das Board. Alle Schalter sind mit der Tastatur bedienbar und haben einen sichtbaren Fokusrahmen.

## Texte

Alle sichtbaren Texte stehen im Textkatalog (Deutsch und Englisch). Die deutschen Wortlaute der Vorschau gelten als Vorlage.
