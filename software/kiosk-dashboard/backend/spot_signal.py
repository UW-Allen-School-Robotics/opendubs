"""Signals another robot sends a show: today, Spot's grip on the candy cane (owner's decision 231,
2026-12-11).

In O Christmas Tree, Santa (OpenDubs' left gripper) holds a candy cane out and Spot takes it. Santa
opens only after Spot says it has the cane. Spot's player POSTs that to this dashboard and resends
until it gets a 200; the show runner's waiting cue reads it back here and decides whether to open.

    POST /api/choreo/signal/spot_grip   body {"id": "<one id per hand-off>"} (optional)
         200 {"ok": true, "seq": n}     the acknowledgement Spot's player waits for
         403 code ARM_SPOT_SIGNAL_SOURCE  the request did not come from Spot's address
    GET  /api/choreo/signal/spot_grip   {"seq": n, "age_s": seconds since the last one, or null}

THIS MOVES NOTHING. It only records that the signal arrived. The runner opens the gripper, and only
inside its window (bars 56 to 57, closing at bar 57 beat 4): it notes `seq` when the window opens and
opens the hand only on a higher one. No signal, a late signal, or a dashboard the runner cannot reach
all mean Santa keeps holding the cane.

Only Spot may send it. `OPENDUBS_SPOT_ADDR` (comma separated, in /etc/opendubs/robot.env, because the
address belongs to one robot's network) lists the addresses the Thor sees Spot's requests come from.
Unset, every sender is refused. Resends of one hand-off carry the same `id`, and `seq` counts that
hand-off once.
"""
from __future__ import annotations

import ipaddress
import os
import threading
import time

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from refusals import refuse

SIGNALS = ("spot_grip",)
_IDS_KEPT = 32          # recent hand-off ids, so a resend is acknowledged without counting twice

router = APIRouter()
_lock = threading.Lock()
_state = {name: {"seq": 0, "t": None, "ids": []} for name in SIGNALS}


def allowed_senders(raw: str | None = None) -> set[str]:
    """The addresses Spot's signal may come from, normalised. Empty when nothing is configured."""
    raw = os.environ.get("OPENDUBS_SPOT_ADDR", "") if raw is None else raw
    out = set()
    for a in raw.split(","):
        try:
            out.add(str(ipaddress.ip_address(a.strip())))
        except ValueError:
            pass
    return out


def sender_ok(host: str | None, allowed: set[str]) -> bool:
    try:
        ip = ipaddress.ip_address((host or "").split("%")[0])
    except ValueError:
        return False
    if getattr(ip, "ipv4_mapped", None):           # ::ffff:10.42.2.50 on a dual-stack socket
        ip = ip.ipv4_mapped
    return str(ip) in allowed


def record(name: str, hand_off_id: str | None, now: float | None = None) -> int:
    """Count one signal (a resend of a known id counts nothing) and return the current seq."""
    now = time.monotonic() if now is None else now
    with _lock:
        s = _state[name]
        if hand_off_id is not None and hand_off_id in s["ids"]:
            return s["seq"]
        if hand_off_id is not None:
            s["ids"] = (s["ids"] + [hand_off_id])[-_IDS_KEPT:]
        s["seq"] += 1
        s["t"] = now
        return s["seq"]


def read(name: str, now: float | None = None) -> dict:
    now = time.monotonic() if now is None else now
    with _lock:
        s = _state[name]
        return {"seq": s["seq"], "age_s": None if s["t"] is None else round(now - s["t"], 3)}


@router.post("/api/choreo/signal/{name}")
async def post_signal(name: str, request: Request):
    if name not in SIGNALS:
        return JSONResponse({"error": f"no signal '{name}'; known: {', '.join(SIGNALS)}"}, status_code=404)
    host = request.client.host if request.client else None
    if not sender_ok(host, allowed_senders()):
        return refuse("ARM_SPOT_SIGNAL_SOURCE",
                      f"refused: this signal came from {host or 'an unknown address'}, which is not Spot's "
                      "address in OPENDUBS_SPOT_ADDR", 403)
    hand_off_id = None
    if await request.body():
        try:
            msg = await request.json()
        except ValueError:
            return JSONResponse({"error": "send JSON: {\"id\": \"...\"}, or no body"}, status_code=400)
        if isinstance(msg, dict) and msg.get("id") is not None:
            hand_off_id = str(msg["id"])[:128]
    return JSONResponse({"ok": True, "seq": record(name, hand_off_id)})


@router.get("/api/choreo/signal/{name}")
def get_signal(name: str):
    if name not in SIGNALS:
        return JSONResponse({"error": f"no signal '{name}'; known: {', '.join(SIGNALS)}"}, status_code=404)
    return read(name)
