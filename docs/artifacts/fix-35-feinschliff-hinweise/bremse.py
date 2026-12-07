"""Wegwerf-Hilfe (nicht im Repo): bremst jede Antwort des Dienstes auf /api/, um Last nachzustellen."""
import asyncio
import os
import sys

from aiohttp import web


@web.middleware
async def bremse(anfrage, handler):
    if "seit" in anfrage.query:  # das Nachziehen alle 4 s
        await asyncio.sleep(float(os.environ.get("PAULA_BREMSE_SEIT", "0")))
    elif anfrage.path.startswith("/api/"):
        await asyncio.sleep(float(os.environ.get("PAULA_BREMSE", "0")))
    return await handler(anfrage)


def pytest_collection_finish(session):
    modul = sys.modules.get("test_oberflaeche")
    echt = modul.app_bauen

    def gebremst(*a, **k):
        app = echt(*a, **k)
        app.middlewares.insert(0, bremse)
        return app

    modul.app_bauen = gebremst
