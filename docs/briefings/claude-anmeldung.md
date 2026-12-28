---
spec_file: docs/specs/feature/claude-anmeldung.md
spec_sha256: 2caccd1135c91ca3244481fcd9df56cccd48f5a2fac731040c2b00d59ef42374
spec_frozen_sha256: c689d81f4af57d2e32d2ea2018a2afcf26000a386016eba9a06485c8183614e1
---

# PO-Briefing: claude-anmeldung

- **Spec:** docs/specs/feature/claude-anmeldung.md
- **Issue:** #78
- **Erstellt:** 2026-12-28

## Was gebaut wird

Claude meldet sich mit einem kurzen Code bei Paula an, und jede Verbindung lässt sich in der App trennen.

## Sichtbare Änderung

- **Heute:** Unter „Mit Claude verbinden“ steht nur eine geheime Adresse, die für immer gilt und sich nicht gezielt zurücknehmen lässt.
- **Danach:** Die Person erzeugt einen 8-stelligen Code, der 10 Minuten gilt, und gibt ihn in Claude ein. Darunter stehen die Verbindungen, etwa „Claude, verbunden seit 28.12.“, jede mit „Trennen“ und Rückfrage.
- **Was wegfällt oder schlechter wird:** Nichts. Die Adresse bleibt für alte Verbindungen und weitere Events, erscheint als Eintrag „Über Adresse“ und lässt sich ebenfalls trennen.

## Definition of Done

Der Live-Beleg mit dem MCP-Programm und mit claude.ai gelingt, Trennen sperrt sofort, und die Anmeldung ist erst danach eingeschaltet.

## Wie geprüft wird

Automatische Tests samt echtem Browser belegen Anmeldung, Trennen und Sperre; claude.ai selbst wird nur live, nicht automatisch geprüft.

## Kritische Anmerkungen

- Die Anmeldung bleibt aus, bis der Live-Beleg mit claude.ai gelingt; sonst bleibt das Ticket offen und der Leitstand erfährt es.
- Der Browser-Test zählt als nicht belegt, wenn er übersprungen wird; er muss vor Teil B laufen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
