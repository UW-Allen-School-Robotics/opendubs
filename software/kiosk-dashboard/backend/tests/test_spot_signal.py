"""Spot's grip signal opens Santa's hand, so only Spot's address may send it, and a resend of one
hand-off must not count as a second one."""
import os
import sys

from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import spot_signal  # noqa: E402


def _client(host, monkeypatch, allowed="10.42.2.50"):
    monkeypatch.setenv("OPENDUBS_SPOT_ADDR", allowed)
    app = FastAPI()
    app.include_router(spot_signal.router)
    return TestClient(app, client=(host, 40000))


def test_only_spots_address_is_counted(monkeypatch):
    before = spot_signal.read("spot_grip")["seq"]
    r = _client("10.42.2.99", monkeypatch).post("/api/choreo/signal/spot_grip", json={"id": "a"})
    assert r.status_code == 403 and r.json()["code"] == "ARM_SPOT_SIGNAL_SOURCE"
    r = _client("10.42.2.50", monkeypatch, allowed="").post("/api/choreo/signal/spot_grip")
    assert r.status_code == 403                       # nothing configured: nobody may send it
    assert spot_signal.read("spot_grip")["seq"] == before

    spot = _client("::ffff:10.42.2.50", monkeypatch)
    assert spot.post("/api/choreo/signal/spot_grip", json={"id": "handoff-1"}).json() == {"ok": True, "seq": before + 1}
    assert spot.post("/api/choreo/signal/spot_grip", json={"id": "handoff-1"}).json()["seq"] == before + 1
    got = spot.get("/api/choreo/signal/spot_grip").json()
    assert got["seq"] == before + 1 and got["age_s"] >= 0
