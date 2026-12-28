#!/usr/bin/env bash
#
# Fehler und Hänger der Geräte als Zeitleiste (PWA-25, Issue #81), auch aus Stunden ohne Netz: Das Gerät schreibt sie
# auf und schickt sie später (paula/web/spur.js). Es steht nie ein Name, Eintrag oder Link darin (paula/geraetelog.py).
#
#   betrieb/geraetelog.sh            die letzten 2 Tage
#   betrieb/geraetelog.sh 7          die letzten 7
#   betrieb/geraetelog.sh 2026-12-28 nur dieser Tag
#   TZ_NAME=Europe/London betrieb/geraetelog.sh
#
# Die Datenbank ist PAULA_DATEN (Vorgabe: /srv/paula/daten/paula.sqlite). Nur lesend.

set -uo pipefail

DB=${PAULA_DATEN:-/srv/paula/daten/paula.sqlite}
[[ -r $DB ]] || { echo "keine Datenbank unter $DB" >&2; exit 1; }

python3 - "$DB" "${1-2}" "${TZ_NAME:-Europe/Berlin}" <<'PY'
import json, sqlite3, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

db_pfad, spanne, zone = sys.argv[1:4]
tz = ZoneInfo(zone)
db = sqlite3.connect(f"file:{db_pfad}?mode=ro", uri=True)
if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'geraetelog'").fetchone():
    print("geraetelog: noch nicht eingespielt (Schema-Stufe 9)")
    sys.exit(0)
if "-" in spanne:
    tag = datetime.fromisoformat(spanne).replace(tzinfo=tz)
    von, bis = tag, tag + timedelta(days=1)
else:
    bis = datetime.now(tz)
    von = bis - timedelta(days=int(spanne))
ms = lambda d: int(d.timestamp() * 1000)
zeilen = db.execute("SELECT geraet, seq, am, art, daten, empfangen FROM geraetelog WHERE am >= ? AND am < ? ORDER BY am, geraet, seq",
                    (ms(von), ms(bis))).fetchall()
uhr = lambda t: datetime.fromtimestamp(t / 1000, tz)
print(f"Geräte, {uhr(ms(von)):%d.%m. %H:%M} – {uhr(ms(bis)):%d.%m. %H:%M} ({zone})")
if not zeilen:
    zuletzt = db.execute("SELECT max(empfangen) FROM geraetelog").fetchone()[0]
    print("  nichts in diesem Zeitraum" + (f"; zuletzt empfangen {uhr(zuletzt):%d.%m. %H:%M}" if zuletzt else "; noch nie etwas empfangen"))
    sys.exit(0)
geraete = sorted({z[0] for z in zeilen})
namen = {g: f"G{i + 1}" for i, g in enumerate(geraete)}
zaehl = {}
for z in zeilen:
    zaehl[z[3]] = zaehl.get(z[3], 0) + 1
schlecht = sum(1 for z in zeilen if z[3] == "req" and json.loads(z[4] or "{}").get("r") != "ok")
print(f"  {len(zeilen)} Zeilen von {len(geraete)} Gerät(en): " + ", ".join(f"{namen[g]}={g[:8]}" for g in geraete))
print(f"  hängen geblieben {zaehl.get('stuck', 0)}×, Anfragen ohne Erfolg {schlecht}, Fehler {zaehl.get('error', 0) + zaehl.get('rejection', 0)}")
print()
vorher = None
for geraet, seq, am, art, daten, empfangen in zeilen:
    if vorher and am - vorher > 10 * 60 * 1000:
        print(f"        … {round((am - vorher) / 60000)} min nichts …")
    vorher = am
    d = json.loads(daten) if daten else {}
    einzelheiten = " ".join(f"{k}={json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v}" for k, v in d.items())
    spaet = f"  (gesendet {uhr(empfangen):%H:%M})" if empfangen - am > 5 * 60 * 1000 else ""
    marke = "!!" if art in ("stuck", "error", "rejection") or (art == "req" and d.get("r") != "ok") else "  "
    print(f"{marke} {uhr(am):%d.%m. %H:%M:%S} {namen[geraet]} {art:<9} {einzelheiten}{spaet}")
PY
