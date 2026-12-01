"""Walk Spot through live mode from this machine: a steady velocity for a few seconds, then stop sending,
so Spot stands once the last command ends (0.4 s). A stand-in for the students' controller, for trying
live mode at Spot. The player must be running with --live, and the operator must have switched Live on.

    ssh -N -L 18100:127.0.0.1:8100 spot-orin-campus        # in the background: the live port, here
    uv run --no-project --python 3.12 --with websockets python software/spot/live_walk.py [--vx 0.1] [--seconds 10]

It sends 20 requests a second and prints one line a second with what Spot was sent. It stops at once on
Ctrl-C, and it gives up after five refusals in a row (Live off, the E-Stop, Spot not standing).
"""
import argparse
import asyncio
import json
import time

import websockets


async def main(a):
    async with websockets.connect(a.url) as ws:
        seq, refused, counts, last_print = 0, 0, {}, 0.0
        t0 = time.monotonic()
        print(f"walking at vx {a.vx} m/s, vy {a.vy} m/s, wz {a.wz} rad/s for {a.seconds:g} s; Ctrl-C stops", flush=True)
        while time.monotonic() - t0 < a.seconds:
            seq += 1
            await ws.send(json.dumps({"seq": seq, "vx": a.vx, "vy": a.vy, "wz": a.wz}))
            r = json.loads(await ws.recv())
            counts[r["result"]] = counts.get(r["result"], 0) + 1
            if r["result"] == "refused":
                refused += 1
                if refused == 1 or refused >= 5:
                    print(f"refused: {r.get('reason')}", flush=True)
                if refused >= 5:
                    print("five refusals in a row: stopped sending", flush=True)
                    break
            else:
                refused = 0
            now = time.monotonic()
            if now - last_print >= 1.0:
                last_print = now
                print(f"t={now - t0:4.1f} s  {r['result']}  sent {r.get('sent')}"
                      + (f"  fake pose {r['fake_pose']}" if "fake_pose" in r else ""), flush=True)
            await asyncio.sleep(max(0.0, seq / a.hz - (time.monotonic() - t0)))
        print(f"done: {counts}. No more requests, so Spot stands within 0.4 s.", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--url", default="ws://127.0.0.1:18100/live")
    ap.add_argument("--vx", type=float, default=0.1, help="m/s forward")
    ap.add_argument("--vy", type=float, default=0.0, help="m/s to the left")
    ap.add_argument("--wz", type=float, default=0.0, help="rad/s counter-clockwise")
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--hz", type=float, default=20.0)
    try:
        asyncio.run(main(ap.parse_args()))
    except KeyboardInterrupt:
        print("stopped: no more requests, so Spot stands within 0.4 s", flush=True)
