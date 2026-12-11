"""Signals another robot sends a show: today, Spot's grip on the candy cane (owner's decision 231,
2026-12-11).

In O Christmas Tree, Santa (OpenDubs' left gripper) holds a candy cane out and Spot takes it. Santa
opens only after Spot says it holds the cane, and Spot carries the cane away only after Santa says it
let go. The two robots meet here:

    POST /api/choreo/signal/spot_grip            from Spot's address only, every 0.1 s until a 2xx:
         {"id": "candy_cane_1@1765480000.123", "from": "spot", "event": "grip", "task": "candy_cane_1",
          "show": "<plan name>", "holding": true, "show_s": 85.31, "confirm_by_s": 86.3, "jaw_open_pct": 12.0}
         200 {"ok": true, "seq": n or null, "counted": bool, "id": the message's id}   Spot's acknowledgement;
             seq is always this id's own, and null when this id was never counted
         403 code ARM_SPOT_SIGNAL_SOURCE                not from Spot's address
         400                                            not that message
    POST /api/choreo/signal/spot_grip/opened     from this machine only (the show runner): {"seq": n}
         when the gripper's open goal reaches open, for grip n
    POST /api/choreo/signal/spot_grip/free       from this machine only (the show runner): {"seq": n}
         when the lift-off after that open is done and the cane is clear of Santa's fingers
    GET  /api/choreo/signal/spot_grip
         {"seq", "age_s", "last": the last counted message,
          "opened_seq", "opened_age_s", "free_seq", "free_age_s"}  (each *_seq null until it happens)

THIS MOVES NOTHING. It only records what each robot said. The show runner's waiting cue opens the
gripper: it notes `seq` when its window opens and opens only on a higher one, and only while its own
show clock is at or before that message's `confirm_by_s`. When the open goal reaches open, the runner
posts /opened with that seq. The open fingers still surround the shaft, so Spot keeps holding while
Santa lifts its hand off. When that lift is done, the runner posts /free. Spot carries the cane away
only once `free_seq` reaches the seq it was given.

Spot decides before the lift starts. With no `opened_seq` by its deadline, it opens its jaw and backs
away, and Santa keeps the cane, lifting it with the closed hand. With no `free_seq` by its later
deadline, it lets go too, and the cane stays in Santa's open hand or falls. Either way the two robots
never pull on the cane together. No signal, a late signal, or a dashboard the runner cannot reach all
leave the cane with Santa.

A message counts only with `"holding": true`. Its `id` is unique to each play of the hand-off. Spot
resends one grip until it hears back, so a message whose `id` was counted already gets that id's own
seq again with `"counted": false`. Every answer echoes the message's `id`, so Spot can tell its own
play's seq from any other when the first, counted answer was lost. A
replay of the same show and task carries a new id, so it always starts a fresh seq: an opened_seq left
from the last play never reads as Santa opening now.

Only Spot may send the grip. `OPENDUBS_SPOT_ADDR` (comma separated, in /etc/opendubs/robot.env,
because the address belongs to one robot's network) lists the addresses the Thor sees Spot's requests
come from. Unset, every sender is refused.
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
IDS_KEPT = 64           # recent plays' ids, so a late resend of one is still recognised
KEPT = ("id", "task", "show", "show_s", "confirm_by_s", "jaw_open_pct")

router = APIRouter()
_lock = threading.Lock()


def _blank() -> dict:
    return {"seq": 0, "t": None, "last": None, "ids": {}, "opened_seq": None, "opened_t": None, "free_seq": None, "free_t": None}


_state = {name: _blank() for name in SIGNALS}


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


def _ip(host: str | None):
    try:
        ip = ipaddress.ip_address((host or "").split("%")[0])
    except ValueError:
        return None
    return ip.ipv4_mapped if getattr(ip, "ipv4_mapped", None) else ip   # ::ffff:10.42.2.30 on a dual-stack socket


def sender_ok(host: str | None, allowed: set[str]) -> bool:
    ip = _ip(host)
    return ip is not None and str(ip) in allowed


def grip_problem(msg) -> str | None:
    """Why `msg` is not Spot's grip message, or None."""
    if not isinstance(msg, dict):
        return "send Spot's grip message as a JSON object"
    if msg.get("from") != "spot" or msg.get("event") != "grip":
        return 'this signal takes {"from": "spot", "event": "grip", ...}'
    if not isinstance(msg.get("holding"), bool):
        return '"holding" must be true or false'
    if not msg.get("id") or not isinstance(msg["id"], str):
        return '"id" names this play of the hand-off, and every resend repeats it'
    if not msg.get("task") or not msg.get("show"):
        return '"task" and "show" name the hand-off'
    return None


def record(name: str, msg: dict, now: float | None = None) -> tuple[int | None, bool]:
    """Count Spot's grip if it holds the cane and is not a resend. Returns (seq, counted)."""
    now = time.monotonic() if now is None else now
    with _lock:
        s = _state[name]
        play = msg["id"][:128]
        if msg.get("holding") is not True:     # this play's own seq if it was counted, else none: never another play's
            return s["ids"].get(play), False
        if play in s["ids"]:
            return s["ids"][play], False
        s["seq"] += 1
        s["t"] = now
        s["ids"][play] = s["seq"]
        while len(s["ids"]) > IDS_KEPT:
            s["ids"].pop(next(iter(s["ids"])))
        s["last"] = {k: msg.get(k) for k in KEPT}
        return s["seq"], True


REPORTS = ("opened", "free")


def report(name: str, what: str, seq: int, now: float | None = None) -> str | None:
    """Record the runner's report `what` for grip `seq`; None, or why it is refused. A hand is free
    only after it opened for that same grip."""
    now = time.monotonic() if now is None else now
    with _lock:
        s = _state[name]
        if not 0 < seq <= s["seq"]:
            return f"no grip {seq}"
        if what == "free" and s["opened_seq"] != seq:
            return f"the hand has not opened for grip {seq}"
        if seq > (s[f"{what}_seq"] or 0):
            s[f"{what}_seq"], s[f"{what}_t"] = seq, now
        return None


def read(name: str, now: float | None = None) -> dict:
    now = time.monotonic() if now is None else now
    age = lambda t: None if t is None else round(now - t, 3)  # noqa: E731
    with _lock:
        s = _state[name]
        return {"seq": s["seq"], "age_s": age(s["t"]), "last": s["last"],
                "opened_seq": s["opened_seq"], "opened_age_s": age(s["opened_t"]),
                "free_seq": s["free_seq"], "free_age_s": age(s["free_t"])}


def _unknown(name: str) -> JSONResponse:
    return JSONResponse({"error": f"no signal '{name}'; known: {', '.join(SIGNALS)}"}, status_code=404)


@router.post("/api/choreo/signal/{name}")
async def post_signal(name: str, request: Request):
    if name not in SIGNALS:
        return _unknown(name)
    host = request.client.host if request.client else None
    if not sender_ok(host, allowed_senders()):
        return refuse("ARM_SPOT_SIGNAL_SOURCE",
                      f"refused: this signal came from {host or 'an unknown address'}, which is not Spot's "
                      "address in OPENDUBS_SPOT_ADDR", 403)
    try:
        msg = await request.json()
    except ValueError:
        msg = None
    why = grip_problem(msg)
    if why:
        return JSONResponse({"ok": False, "error": why}, status_code=400)
    seq, counted = record(name, msg)
    return JSONResponse({"ok": True, "seq": seq, "counted": counted, "id": msg["id"][:128]})


@router.post("/api/choreo/signal/{name}/{what}")
async def post_report(name: str, what: str, request: Request):
    if name not in SIGNALS or what not in REPORTS:
        return _unknown(f"{name}/{what}")
    ip = _ip(request.client.host if request.client else None)
    if ip is None or not ip.is_loopback:
        return JSONResponse({"ok": False, "error": f"only the show runner on this machine reports '{what}'"},
                            status_code=403)
    try:
        seq = int((await request.json()).get("seq"))
    except (ValueError, TypeError, AttributeError):
        return JSONResponse({"ok": False, "error": 'send {"seq": n}, the grip this report is for'},
                            status_code=400)
    why = report(name, what, seq)
    if why:
        return JSONResponse({"ok": False, "error": why}, status_code=409)
    return JSONResponse({"ok": True, f"{what}_seq": read(name)[f"{what}_seq"]})


@router.get("/api/choreo/signal/{name}")
def get_signal(name: str):
    if name not in SIGNALS:
        return _unknown(name)
    return read(name)
