"""Gemeinsame Bausteine der Tests. Alle Daten sind erfunden."""
import pytest

from paula.speicher import Planer


@pytest.fixture
def planer():
    p = Planer(":memory:")
    yield p
    p.schliessen()


@pytest.fixture
def fest(planer):
    """Ein Beispiel-Event über fünf Tage mit vier Personen: (Planer, Event, Personen nach Namen)."""
    event = planer.event_anlegen({
        "titel": "Weihnachten bei Ida", "erster_tag": "2026-12-23", "letzter_tag": "2026-12-27",
        "personen": ["Ida", "Karl", "Tom", "Lea"],
    })
    personen = {p["name"]: p["id"] for p in planer.personen(event["id"])}
    return planer, event, personen
