"""Spot's grip signal opens Santa's hand, so only Spot's address may send it, only a grip that holds
the cane counts, and Spot's resends of one grip count once. Only this machine reports that the hand opened."""
import os
import sys

from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import spot_signal  # noqa: E402

URL = "/api/choreo/signal/spot_grip"


def _grip(**kw):
    return {"id": "candy_cane_1@1", "from": "spot", "event": "grip", "task": "candy_cane_1", "show": "o_christmas_tree",
            "holding": True, "show_s": 85.31, "confirm_by_s": 86.3, "jaw_open_pct": 12.0, **kw}


def _client(host, monkeypatch, allowed="10.42.2.30"):
    monkeypatch.setenv("OPENDUBS_SPOT_ADDR", allowed)
    app = FastAPI()
    app.include_router(spot_signal.router)
    return TestClient(app, client=(host, 40000))


def test_only_spots_holding_grip_counts_once(monkeypatch):
    spot_signal._state["spot_grip"] = spot_signal._blank()
    r = _client("10.42.2.99", monkeypatch).post(URL, json=_grip())
    assert r.status_code == 403 and r.json()["code"] == "ARM_SPOT_SIGNAL_SOURCE"
    assert _client("10.42.2.30", monkeypatch, allowed="").post(URL, json=_grip()).status_code == 403

    spot = _client("::ffff:10.42.2.30", monkeypatch)
    assert spot.post(URL, json=_grip(holding=False)).json() == {"ok": True, "seq": None, "counted": False, "id": "candy_cane_1@1"}
    assert spot.post(URL, json=_grip()).json() == {"ok": True, "seq": 1, "counted": True, "id": "candy_cane_1@1"}
    assert spot.post(URL, json=_grip(show_s=85.41)).json() == {"ok": True, "seq": 1, "counted": False, "id": "candy_cane_1@1"}
    # A replay of the same show and task is a new play with a new id: a fresh seq, never the old one.
    assert spot.post(URL, json=_grip(id="candy_cane_1@2")).json() == {"ok": True, "seq": 2, "counted": True, "id": "candy_cane_1@2"}
    assert spot.post(URL, json=_grip()).json() == {"ok": True, "seq": 1, "counted": False, "id": "candy_cane_1@1"}   # a late resend of play 1
    assert spot.post(URL, json={k: v for k, v in _grip().items() if k != "id"}).status_code == 400
    got = spot.get(URL).json()
    assert got["seq"] == 2 and got["last"]["confirm_by_s"] == 86.3 and got["opened_seq"] is None


def test_only_this_machine_reports_the_hand_opened(monkeypatch):
    spot_signal._state["spot_grip"] = spot_signal._blank()
    _client("10.42.2.30", monkeypatch).post(URL, json=_grip())
    assert _client("10.42.2.30", monkeypatch).post(URL + "/opened", json={"seq": 1}).status_code == 403
    runner = _client("127.0.0.1", monkeypatch)
    assert runner.post(URL + "/opened", json={"seq": 2}).status_code == 409     # no such grip yet
    assert runner.post(URL + "/opened", json={"seq": 1}).json() == {"ok": True, "opened_seq": 1}
    assert runner.get(URL).json()["opened_seq"] == 1

    # Free comes from this machine too, and only after the hand opened for that same grip.
    assert _client("10.42.2.30", monkeypatch).post(URL + "/free", json={"seq": 1}).status_code == 403
    _client("10.42.2.30", monkeypatch).post(URL, json=_grip(id="candy_cane_1@2"))
    assert runner.post(URL + "/free", json={"seq": 2}).status_code == 409        # grip 2 never opened
    assert runner.get(URL).json()["free_seq"] is None
    assert runner.post(URL + "/free", json={"seq": 1}).json() == {"ok": True, "free_seq": 1}
    assert runner.get(URL).json()["free_seq"] < 2                                 # play 2's Spot keeps waiting

