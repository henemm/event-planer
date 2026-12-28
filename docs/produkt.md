# Paula plant: Produktbild

Der Planer heißt „Paula plant“ (Wahl des Product Owners in der Designphase; Arbeitstitel war „Event-Planer“).
Stand: Abstimmung und Designphase mit dem Product Owner vom 5.12.2026. Das Aussehen steht in `docs/design.md`.

## Wozu

Private, mehrtägige Events gemeinsam planen: eine Weihnachtsfeier, die Weihnachtsfeiertage, ein Familienfest.
Alle Beteiligten sehen denselben Plan als Board, in dem jeder Tag eine Spalte ist, und haken ab, was erledigt ist.
Der Planer lässt sich vollständig in der Web-App bedienen und ebenso vollständig im Gespräch über die Claude-App (MCP-Konnektor).
Die Grundmechanik folgt Frieda Reist (Konnektor, Kalender-Abo, Web-App zum Installieren, getrennte Texte je Sprache); der Planer enthält wie Frieda keine eigene KI.

## Grundsätze

- **Einfachheit vor Umfang.** Die Darstellung soll auf einen Blick verständlich sein; wenig Einstellungen, keine Schulung.
- **Wenig Sicherheit, bewusst.** Es geht um private Feiern, nicht um vertrauliche Daten. Wer den Link hat, ist dabei.
- **Zwei gleichwertige Türen.** Alles, was die Web-App kann, kann auch der Konnektor, und umgekehrt.
- **Alle sehen alles.** Jede Person liest auch die Einträge der anderen; Filter machen es persönlich.
- **Handy, Tablet und Desktop.** Die Web-App funktioniert auf allen drei gleichermaßen und in vollem Umfang; auf dem Handy steht ein Tag im Vordergrund, auf großen Bildschirmen der ganze Zeitraum.

## Events und Personen

- Eine Installation trägt mehrere Events. Ein Event hat Titel, Zeitraum (erster bis letzter Tag) und eine Liste von Personen.
- **Jede Person, die schon bei einem Event dabei ist, kann eigene Events anlegen** (Entscheidung des Product Owners vom 5.12.2026), in der Web-App und im Gespräch mit Claude. Ihr erstes Event legt jede Person selbst über die offene Seite `/neu` („Dein eigenes Event“) an und ist danach dessen Anleger, ohne den Betreiber (Entscheidung des Product Owners vom 8.12.2026, Issue #39). Der Betreiber kann weiterhin Events anlegen (über Claude oder eine geschützte Seite); in der Oberfläche heißt er „Admin“ (Entscheidung des Product Owners vom 5.12.2026). Das System ist von Anfang an darauf ausgelegt, dass eine Person bei mehreren Events mitmacht.
- **Titel und Zeitraum eines Events ändern und das Event löschen darf nur, wer es angelegt hat,** dazu der Betreiber. Bei einem Event, das der Betreiber angelegt hat, ist das zunächst nur er; er kann die Rolle an eine Person des Events abgeben.
- **Link ersetzen (Issue #84):** Wer das Event angelegt hat, kann den Link in der Web-App durch einen neuen ersetzen (nicht über Claude, abweichend von „Zwei gleichwertige Türen“). Der alte öffnet danach nichts mehr, alle Einträge bleiben, und das eigene Gerät läuft ohne Neuanmeldung weiter. Kalender-Abo und Verbindung zu Claude richten alle Beteiligten neu ein; die hinterlegte E-Mail-Adresse wird entfernt.
- **E-Mail-Adresse beim Anlegen, freiwillig** (Entscheidung des Product Owners vom 5.12.2026): Wer ein Event anlegt, kann eine E-Mail-Adresse hinterlegen, um sich den Link später erneut schicken zu lassen (Seite „Link verloren?“ unter `/link`; wer nur die Adresse des Planers aufruft, sieht die Infoseite „Was ist Paula?“, die oben und unten darauf verweist). Niemand sonst sieht sie.
- **Zwischen eigenen Events wechseln:** Die Web-App zeigt die Events, die das Gerät schon geöffnet hat.
- **Anmeldung für Claude (Issue #78, in Arbeit):** Auf der Seite „Mit Claude verbinden“ erzeugt die Person einen Einmal-Code (10 Minuten gültig); damit meldet sich Claude an, ohne Konto und ohne Adresse mit Schlüssel. Die Seite listet die verbundenen Zugänge (Name, seit wann, zuletzt benutzt) und den Zugang über die Adresse; jeden kann die Person nach Rückfrage trennen. Die Anmeldung gilt für alle Events der Person.
- **Eigenes Symbol je Event (Issue #60, Entscheidungen des Product Owners vom 16.12.2026):** Jede Person im Event kann ein Emoji als Symbol des Events wählen oder zurücknehmen, in der Web-App und über Claude. Es erscheint im Browser-Tab, auf dem Startbildschirm, in „Meine Events“ und auf breiten Bildschirmen in der Kopfzeile; ohne Wahl bleibt der Paula-Haken. Ein schon auf dem Startbildschirm abgelegtes Symbol ändert sich nicht.
- **Personen erkennen (Issue #10):** Jede Person hat im Event eine feste Farbe und ein eindeutiges Kürzel („Om“, „Op“, „Ol“, wenn mehrere mit „O“ beginnen); auf Wunsch zeigt ihr Kreis ein eigenes Emoji, gewählt auf der Personen-Seite oder über Claude. Die Kreise sehen überall gleich aus; der eigene trägt einen Ring.
- **Innerhalb eines Events dürfen alle alles:** Einträge anlegen, ändern, verschieben, abhaken, Personen, Arten und Zusatzfelder ergänzen. Einzige Ausnahme: Titel, Zeitraum, Löschen des Events und Ersetzen des Links (siehe oben).
- **Anmeldung in der Web-App:** ein gemeinsamer Link je Event. Beim ersten Öffnen tippt man seinen Namen in der Personenliste an (oder trägt sich neu ein); das Gerät merkt ihn sich. Der Name lässt sich später wechseln.
- **Anmeldung in der Claude-App:** Jede Person kann den Planer mit ihrem eigenen Claude verbinden. Dafür gibt es je Person eine eigene Verbindungsadresse, die die Web-App anzeigt; der Planer weiß dadurch, wer spricht („meine Aufgaben“). **Eine Verbindung für alles:** Man verbindet Claude einmal und hat darin alle eigenen Events; Claude weiß oder fragt, um welches es geht. Ein selbst angelegtes Event ist sofort mit drin; ein Event, zu dem man später dazukommt, lässt sich in dieselbe Verbindung aufnehmen. Bewusst in Kauf genommen: Weil in der Web-App jeder jeden Namen wählen kann, führt die Verbindungsadresse einer Person auch zu ihren anderen Events.

## Das Board

- **Jeder Tag des Events ist eine Spalte**, mit Wochentag und Datum im Kopf; es soll wie ein Kalender wirken.
- **Spalte „Möglichst bald“** vor dem ersten Tag: alles ohne festen Tag, das so früh wie möglich erledigt sein soll, auf Wunsch mit einer Frist („spätestens bis“). Die Frist darf vor dem Event oder an einem Tag des Events liegen. Am Tag der Frist zeigt die Tagesspalte oben einen Hinweis auf den noch offenen Eintrag.
- **Ansichten:** gesamter Zeitraum (die Spalten nebeneinander, die Reihe rollt seitlich) oder ein einzelner Tag.
- **Filter:** nur meine Einträge; Erledigtes ausblenden; vergangene Tage ausblenden (so voreingestellt).
- **Verschieben** eines Eintrags auf einen anderen Tag durch Ziehen oder über „Verschieben auf“ im geöffneten Eintrag.
- **Schnelleingabe** in jeder Spalte: Titel tippen und bestätigen; eine vorangestellte Uhrzeit („15:00 Kaffee“) wird übernommen.
- **Abhaken** mit einem Tipp direkt auf der Karte.
- Innerhalb einer Tagesspalte stehen die Einträge in der Reihenfolge des Tages: möglichst früh, vormittags, feste Uhrzeiten an ihrer Stelle, nachmittags, abends; ohne Zeitangabe („irgendwann“) am Ende. In „Möglichst bald“ zählt die Frist: die früheste zuerst, Einträge ohne Frist am Ende.
- **Antippen einer Karte** zeigt zuerst eine ruhige Leseansicht nur mit den ausgefüllten Angaben; das Formular mit allen Feldern öffnet sich erst über „Bearbeiten“.

## Der Eintrag

Jeder Eintrag hat dieselben festen Felder, dazu die Zusatzfelder des Events.

| Feld | Auf der Karte | Bemerkung |
|---|---|---|
| Titel | ja | Pflicht |
| Tag | Spalte | ein Tag des Events oder „Möglichst bald“ |
| Zeit | ja | entweder Uhrzeit mit Dauer oder eine grobe Tageszeit: möglichst früh, vormittags, nachmittags, abends, irgendwann; entfällt in „Möglichst bald“ |
| Zuständige | ja | keine, eine oder mehrere Personen; „alle“ ist möglich |
| Art | Emoji vor dem Titel | z. B. Programm, Essen, Einkauf, Aufgabe; je Event frei benennbar |
| Emoji | vor dem Titel | freiwillig; ersetzt bei diesem Eintrag das Emoji der Art, auch im Kalender |
| Erledigt | Haken | jeder Eintrag ist abhakbar, auch Termine |
| Ort | nein | |
| Notiz | nein | |
| Unterpunkte | Zähler (2/5) | kleine Liste zum Abhaken, z. B. Einkaufsliste |
| Frist | ja, in „Möglichst bald“ | freiwillig, nur für Einträge in der Spalte „Möglichst bald“ („spätestens bis“) |
| Zusatzfelder | einstellbar | je Event eigene Felder (z. B. „Kosten“, „Wer bringt mit“); je Feld ist festgelegt, ob es auf der Karte steht |

Eine Uhrzeit hat immer eine Dauer (Vorgabe eine Stunde), weil der Kalendereintrag sie braucht.

**Verlauf (Issue #11):** Paula merkt sich je Eintrag, wer ihn wann geändert hat und ob in der App oder über Claude. Im geöffneten Eintrag steht unten unauffällig „Zuletzt geändert von …“; ein Tipp zeigt die Änderungen (was vorher, was nachher; bei der Notiz nur, dass sie geändert wurde). Je Eintrag bleiben höchstens 50 Änderungen, die Anlage geht nie verloren. Nicht festgehalten werden Löschen (der Verlauf verschwindet mit dem Eintrag), das Entfernen einer Person (ihr Name bleibt im Verlauf stehen) und das Löschen einer Art oder eines Zusatzfelds. Im Kalender-Abo erscheint der Verlauf nicht.

## Arten

Eine Art gehört zum Event und legt fest: Bezeichnung, Emoji und ob ihre Einträge im Kalender erscheinen („Im Kalender zeigen (Vorgabe für alle)“). Das ist die Vorgabe des Events; jede Person kann für ihr eigenes Kalender-Abo davon abweichen (siehe „Kalender“). Arten haben keine Farbe (Entscheidung des Product Owners: das Board soll ruhig bleiben).
Ein neues Event bringt einen kleinen Satz üblicher Arten mit, der sich ändern lässt.

## Kalender

- Jede Person kann den Kalender des Events in ihrer Kalender-App abonnieren und wählt dabei: alles oder nur meins (Einträge, für die sie zuständig ist, und Einträge für alle).
- Wer bei mehreren Events dabei ist, kann statt je Event auch einmal „Alle meine Events“ abonnieren; neue Events kommen dort von selbst dazu (Entscheidung des Product Owners, 5.12.2026).
- Welche Arten im Abo stehen, wählt jede Person für sich (Issue #22): auf der Seite „Kalender abonnieren“ je Art ein Haken, dazu „Einträge ohne Art“, oder über Claude („Meine Einstellungen“). Vorgabe ist die Einstellung des Events je Art; Einträge ohne Art erscheinen erst, wenn die Person sie einschaltet. Wer nichts ändert, bekommt denselben Kalender wie bisher.
- Die Wahl gilt nur für diese Person und dieses Event, auch im Abo „Alle meine Events“. Die Abo-Adresse bleibt dabei gleich, niemand muss neu abonnieren; die Kalender-App übernimmt die Änderung beim nächsten Abgleich.
- Ändert das Event später seine Vorgabe oder kommt eine neue Art dazu, folgt dem, wer bei dieser Art nichts Eigenes gewählt hat; eine eigene Wahl bleibt, bis die Person sie zurücknimmt.
- Einträge mit Uhrzeit stehen mit Beginn und Dauer im Kalender, Einträge mit grober Tageszeit als ganztägige Termine mit der Angabe im Titel („irgendwann“ ohne Zusatz).
- Das Emoji des Eintrags (das eigene, sonst das der Art) steht im Kalender vor dem Titel.
- Einträge aus „Möglichst bald“ erscheinen im Kalender nur, wenn sie eine Frist haben: als ganztägiger Termin am Tag der Frist.
- Abgehakte Einträge bleiben im Kalender stehen, mit einem Haken vor dem Titel.
- Uhrzeiten gelten als Zeit am Ort des Events: 17:00 steht in jeder Kalender-App als 17:00.
- Änderungen im Planer ersetzen den Kalendereintrag, statt ihn zu verdoppeln.

## Erste Version: Umfang

Dabei:

- Board mit Tages-Spalten, Spalte „Möglichst bald“, Ansichten, Filter, Ziehen, Abhaken
- Einträge mit allen Feldern oben, Unterpunkten und Zusatzfeldern
- Konnektor für die Claude-App mit vollem Umfang (lesen, anlegen, ändern, abhaken, Events, Personen, Arten, Zusatzfelder)
- Kalender-Abo je Person
- **Erinnerungen** auf dem Handy, wenn ein eigener Eintrag bald ansteht oder eine Frist näherrückt. Paula erinnert selbst, mit festen Zeiten und ohne Einstellung (Entscheidung des Product Owners vom 5.12.2026): mit Uhrzeit 30 Minuten vorher; ohne Uhrzeit und bei Fristen am Morgen des Tages um 8. Jedes Gerät schaltet die Mitteilungen einmal ein
- **Ohne Netz nutzbar:** letzter Stand bleibt sichtbar, Haken werden nachgetragen, sobald wieder Netz da ist
- Web-App zum Installieren auf dem Startbildschirm (Progressive Web App); wer seinen Namen gewählt hat, bekommt auf dem Handy einmal je Gerät einen kleinen Hinweis dazu (Entscheidung des Product Owners vom 6.12.2026)
- Deutsch und Englisch, je Person wählbar

Bewusst nicht in der ersten Version:

- Kommentare an Einträgen
- Rollen innerhalb eines Events (außer: wer das Event angelegt hat, siehe „Events und Personen“)
- Anmeldung mit E-Mail und Code

## Betrieb

Der Planer läuft neben Frieda auf demselben Server unter einer eigenen Unteradresse; eingerichtet von einer Claude-Sitzung auf dem Server. Mails verschickt er über den Mail-Dienst Brevo (Entscheidungen des Product Owners vom 5.12.2026). Nichts Instanzspezifisches steht in diesem Repo; die Anleitung steht in `docs/betrieb.md`.

## Ablauf des Vorhabens

1. Abstimmung (dieses Dokument)
2. Designphase: Entwurf des Boards und der Karte als Vorschau mit erfundenen Beispieldaten, dazu Namensvorschläge; gebaut wird erst nach Zustimmung des Product Owners
3. Umsetzung durch Claude, eigenständig bis zum laufenden Dienst
