"""The player contract's conformance test (ENCORE docs/proposals/player-contract.md), against a fake Spot
player it starts itself on free ports. It checks the core calls a client relies on:
describe, the pairing claim, the heartbeat and its stop, STOP, a viewer that can't release, /api/stop
refusing a website's origin, and a load that passes and one that's refused.

    cd software/spot
    uv run --no-project --python 3.12 --with 'bosdyn-client==5.1.4' --with fastapi --with 'uvicorn[standard]' \
        --with websockets python fake_contract.py
"""
import asyncio
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import websockets

HERE = os.path.dirname(os.path.abspath(__file__))
failed = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what, flush=True)
    if not ok:
        failed.append(what)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def call(base, path, body=None):
    """(HTTP status, JSON body) of a GET, or of a POST when body is given."""
    req = urllib.request.Request(f"http://{base}{path}", None if body is None else json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


async def until(base, pred, within):
    end = time.monotonic() + within
    while time.monotonic() < end:
        st = call(base, "/api/status")[1]
        if pred(st):
            return st
        await asyncio.sleep(0.05)
    return call(base, "/api/status")[1]


async def run(base, code):
    _, d = call(base, "/api/describe")
    check(d.get("robot") == "spot" and d.get("player") and isinstance(d.get("interface"), int) and d.get("fake") is True,
          "describe names the player, robot, interface and fake")
    check(d.get("operator") == "token" and {"beat", "stop", "release", "load", "arm", "start"} <= set(d.get("ops", [])),
          f"describe gives operator and ops ({d.get('operator')}, {d.get('ops')})")
    check(all(k in d for k in ("limits", "speeds_allowed", "model", "calibration", "overrides", "stop", "commit"))
          and d["limits"].get("sourced") is False and 1.0 in d["speeds_allowed"],
          "describe gives limits, speeds_allowed, model, calibration, overrides, stop and commit")
    timeout_s = d.get("beat_timeout_ms", 0) / 1000
    check(0 < timeout_s <= 1.0 and d.get("spec"), f"describe gives beat_timeout_ms {d.get('beat_timeout_ms')} and spec")

    status, _ = call(base, "/api/claim", {"code": "000000" if code != "000000" else "111111"})
    check(status == 403, "a wrong pairing code is refused")
    status, j = call(base, "/api/claim", {"code": code, "client": "conformance-test"})
    check(status == 200 and j.get("token"), "the right pairing code returns the operator's token")
    token = j["token"]

    async with websockets.connect(f"ws://{base}/ws") as viewer, \
            websockets.connect(f"ws://{base}/ws?token={token}") as op:
        beating = True

        async def beat():
            while True:
                if beating:
                    await op.send(json.dumps({"op": "beat"}))
                await asyncio.sleep(0.2)

        async def drain(ws):
            while True:
                await ws.recv()

        tasks = [asyncio.create_task(beat()), asyncio.create_task(drain(op)), asyncio.create_task(drain(viewer))]
        await op.send(json.dumps({"op": "connect"}))
        st = await until(base, lambda s: s["connected"], 5)
        check(st["connected"] and st["estop"] == "STOPPED", "connecting leaves the E-Stop STOPPED")

        await viewer.send(json.dumps({"op": "release"}))
        await asyncio.sleep(0.5)
        check(call(base, "/api/status")[1]["estop"] == "STOPPED", "a viewer without the token can't release")

        await op.send(json.dumps({"op": "release"}))
        st = await until(base, lambda s: s["estop"] == "RELEASED", 2)
        check(st["estop"] == "RELEASED", "the operator releases")

        beating = False
        t = time.monotonic()
        st = await until(base, lambda s: s["estop"] == "STOPPED", timeout_s + 1.0)
        took = time.monotonic() - t
        check(st["estop"] == "STOPPED" and took <= timeout_s + 0.5,
              f"no beat stops Spot ({took:.2f} s against a {timeout_s:.1f} s deadline)")

        beating = True
        await asyncio.sleep(0.3)
        await op.send(json.dumps({"op": "release"}))
        await until(base, lambda s: s["estop"] == "RELEASED", 2)
        await viewer.send(json.dumps({"op": "stop", "why": "conformance test"}))
        st = await until(base, lambda s: s["estop"] == "STOPPED", 1)
        check(st["estop"] == "STOPPED", "STOP from any page stops Spot")
        for t_ in tasks:
            t_.cancel()

    req = urllib.request.Request(f"http://{base}/api/stop", b"{}", {"Content-Type": "application/json",
                                                                    "Origin": "http://example.com"})
    try:
        status = urllib.request.urlopen(req, timeout=5).status
    except urllib.error.HTTPError as e:
        status = e.code
    check(status == 403, f"/api/stop refuses a website's origin ({status})")
    status, _ = call(base, "/api/stop", {"why": "conformance test"})
    check(status == 200, "/api/stop accepts a script with no origin")

    status, j = call(base, "/api/load", {"name": "contract-empty.json", "plan": {"robot": "spot", "commands": []}})
    check(status == 200 and j.get("state") == "LOADED", "a Spot plan loads")
    status, j = call(base, "/api/load", {"name": "contract-yam.json", "plan": {"robot": "yam", "commands": []}})
    check(status == 409 and "refused" in j.get("detail", ""), f"another robot's plan is refused ({status})")


def main():
    port = free_port()
    tmp = tempfile.mkdtemp(prefix="spot-contract-")
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "spot_player.py"), "--fake", "--port", str(port),
                             "--plans", os.path.join(tmp, "plans")], cwd=HERE, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    try:
        code = None
        for line in proc.stdout:
            if line.startswith("ENCORE-PAIRING "):
                code = line.split()[1]
                break
        if not code:
            sys.exit("the fake player did not start")
        asyncio.run(run(f"127.0.0.1:{port}", code))
    finally:
        proc.terminate()
        proc.wait(timeout=10)
    sys.exit(f"{len(failed)} failed" if failed else 0)


if __name__ == "__main__":
    main()
