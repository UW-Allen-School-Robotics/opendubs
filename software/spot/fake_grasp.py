"""Checks the guided grasp (grasp.py) on the fake Spot, with no robot. Runs in about 40 s:

    cd software/spot
    uv run --no-project --python 3.12 --with 'bosdyn-client==5.1.4' --with opencv-python-headless \
        python fake_grasp.py

The fake's prop sits 3.6 cm and 6 deg from where Santa's joint angles say, so the base tag alone misses;
only the wrist tag's correction lands the jaw on the shaft. A local stand-in for the OpenDubs dashboard
answers 503 twice, then 200, so the confirmation must be sent again until acknowledged; Spot then waits
for its report that Santa's hand opened.
"""
import http.server
import json
import sys
import threading
import time

import numpy as np

import grasp
import spot_session
import tags
from bosdyn.client.math_helpers import Quat, SE3Pose
from fake_spot import FakeSession
from player import Playback

FAILS = []


def check(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILS.append(what)


class Dashboard(http.server.BaseHTTPRequestHandler):
    """The OpenDubs dashboard's grip signal, as the Arms lane's spot_signal.py answers it. POST answers
    503 to the first `refuse` sends, then 200 with the seq (refuse=None: never 2xx). GET reports
    opened_seq once Santa's hand has opened, OPEN_S after the 200 (santa_opens=False: never)."""
    refuse, got, santa_opens, OPEN_S, santa_frees, FREE_S = 2, [], True, 0.4, True, 0.8
    seq, recorded_at, echo_id = 0, None, False

    def _json(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        Dashboard.got.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
        if Dashboard.refuse is None or len(Dashboard.got) <= Dashboard.refuse:
            return self._json(503, {"error": "busy"})
        counted = Dashboard.recorded_at is None
        if counted:
            Dashboard.seq += 1
            Dashboard.recorded_at = time.time()
        ans = {"ok": True, "seq": Dashboard.seq, "counted": counted}
        if Dashboard.echo_id:
            ans["id"] = Dashboard.got[-1]["id"]
        self._json(200, ans)

    def do_GET(self):
        since = None if Dashboard.recorded_at is None else time.time() - Dashboard.recorded_at
        opened = Dashboard.santa_opens and since is not None and since > Dashboard.OPEN_S
        free = opened and Dashboard.santa_frees and since > Dashboard.FREE_S
        self._json(200, {"seq": Dashboard.seq, "opened_seq": Dashboard.seq if opened else None,
                         "free_seq": Dashboard.seq if free else None})

    def log_message(self, *a):
        pass


def dashboard():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Dashboard)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/grip"


def task(start=4.5):
    """A grasp task as ENCORE would give it: the wrist 0.5 m out from the base tag's face, the jaw
    across a vertical shaft, and the wrist tag 0.12 m beyond the grasp, facing Spot."""
    face_tag = Quat.from_pitch(np.pi / 2)            # the wrist's +x into the tag (against its +z)
    wr1_in_base = SE3Pose(0.15, 0.0, 0.5, face_tag)
    wr1_in_wrist = SE3Pose(0.0, -0.02, 0.12, face_tag)
    as_d = lambda p: {"xyz": [p.x, p.y, p.z], "quat": [p.rot.w, p.rot.x, p.rot.y, p.rot.z]}
    return {"kind": "grasp", "id": "candy_cane_1", "start_s": start, "close_s": start + 3.0,
            "confirm_by_s": start + 4.5, "end_s": start + 6.6, "base_tag": {"id": 1, "size_m": 0.146},
            "wrist_tag": {"id": 2, "size_m": 0.05}, "wr1_in_base_tag": as_d(wr1_in_base),
            "wr1_in_wrist_tag": as_d(wr1_in_wrist), "approach_m": 0.10}


def still(window, start):
    body = {"time_since_reference": 0.0, "pose": {"position": {"x": 0.0, "y": 0.0, "z": 0.0},
                                                  "rotation": {"w": 1.0, "x": 0.0, "y": 0.0, "z": 0.0}}}
    return [{"window": window, "part": "BODY", "show_start_s": start,
             "points": [body, dict(body, time_since_reference=4.0)]},
            {"window": window, "part": "GRIP", "show_start_s": start,
             "points": [{"time_since_reference": 0.0, "open_fraction": 0.0},
                        {"time_since_reference": 4.0, "open_fraction": 0.0}]}]


def plan(t):
    return {"robot": "spot", "windows": 2, "window_s": 5.0, "lead_s": 1.0, "problems": [],
            "commands": still(0, 0.0) + still(1, 11.5), "tasks": [t]}


def standing(log):
    s = FakeSession("fake", log)
    s.last_beat = time.monotonic()
    s.release()
    s.stand()
    threading.Thread(target=lambda: [setattr(s, "last_beat", time.monotonic()) or time.sleep(0.1)
                                     for _ in range(600)], daemon=True).start()
    return s


def run_alone(s, t, url, log):
    """One grasp task straight away, outside a show."""
    t0 = time.time() - t["start_s"] + 0.05
    return grasp.Grasp(s, t, t0, log, lambda: s.released, url, "check").run()


def main():
    lines = []
    log = lines.append

    # 1. The detector reads a rendered 50 mm tag's position to a few millimetres out to 0.9 m.
    K = tags.camera_matrix(900, 900, 640, 360)
    face = Quat.from_matrix(np.array([[0, -1, 0], [-1, 0, 0], [0, 0, -1]], float))
    worst = 0.0
    for d, yaw, pitch in [(0.3, 0.2, 0.1), (0.6, -0.3, 0.25), (0.9, 0.0, -0.2)]:
        truth = SE3Pose(0.03, -0.02, d, face * Quat.from_yaw(yaw) * Quat.from_pitch(pitch))
        got, _ = tags.detect(tags.render(2, 0.05, K, truth), 2, 0.05, K)
        worst = max(worst, 9.9 if got is None else grasp.pose_error(got, truth)[0])
    check(worst < 0.005, f"a rendered 50 mm tag reads within 5 mm out to 0.9 m (worst {worst * 1000:.1f} mm)")

    # 2. The plan's checks.
    spot_session.GRASP["on"] = False
    check("without --grasp" in (FakeSession.plan_refusal(plan(task())) or ""), "refused without --grasp")
    spot_session.GRASP["on"] = True
    check(FakeSession.plan_refusal(plan(task())) is None, "a well-formed grasp plan is accepted with --grasp")
    bad = plan(task())
    bad["commands"] += [dict(still(2, 6.0)[0], window=2)]
    bad["tasks"][0]["base_tag"]["size_m"] = 0.1
    r = FakeSession.plan_refusal(bad) or ""
    check("inside the task" in r and "146 mm" in r, "refused: a point inside the task, and a base tag not 146 mm")

    # 3. A whole show: window, grasp, window. The base tag alone would miss by 3.6 cm.
    url = dashboard()
    s = standing(log)
    pb = Playback(log)
    pb.grip_url = url
    pb.load("grasp-check.json", plan(task()))
    pb.arm(s)
    pb.start(s)
    while pb.state == "PLAYING":
        time.sleep(0.1)
    res = pb.tasks[0] if pb.tasks else {}
    check(pb.state == "DONE" and res.get("result") == "holding", f"the show plays through and the grasp holds "
          f"({pb.state}, {res.get('result')}: {res.get('why')})")
    check(len(Dashboard.got) == 3 and len({m["id"] for m in Dashboard.got}) == 1 and "seq 1" in res.get("why", "")
          and Dashboard.got[-1]["confirm_by_s"] == task()["confirm_by_s"],
          f"the confirmation was sent until acknowledged ({len(Dashboard.got)} POSTs, the third answered 200)")
    check(all(w["on_time"] for w in s.sent) and len(s.sent) == 2,
          f"both windows reached Spot before they started ({[w['margin_s'] for w in s.sent]} s to spare)")

    # 4. The dashboard records the grip, but Santa's hand never opens: Spot lets go rather than pull.
    Dashboard.got, Dashboard.recorded_at, Dashboard.santa_opens, Dashboard.refuse = [], None, False, 0
    s = standing(log)
    res = run_alone(s, task(), url, log)
    lift = task()["confirm_by_s"] + grasp.SANTA_OPEN_S
    back_m = grasp.pose_error(s.moves[-1][-1][1], s._grasp_truth)[0]
    check(res["result"] == "gave up" and "open in time" in res["why"] and s.gripper_open == 0.0
          and s.jaw_closes == 2 and back_m >= 0.14 and res["at_s"] <= lift + 0.15,
          f"Santa never opens: Spot lets go at {res['at_s']:.2f} s (deadline {lift:.2f} s), backs off "
          f"{back_m * 100:.0f} cm and closes its jaw")
    Dashboard.santa_opens = True

    # 4b. Santa opens but its hand never lifts clear of the shaft: Spot lets go by end_s less its retreat.
    Dashboard.got, Dashboard.recorded_at, Dashboard.santa_frees = [], None, False
    s = standing(log)
    res = run_alone(s, task(), url, log)
    check(res["result"] == "gave up" and "clear of the shaft" in res["why"] and s.gripper_open == 0.0
          and res["at_s"] <= task()["end_s"] - grasp.RETREAT_S + 0.15,
          f"Santa's hand never lifts clear: Spot lets go at {res['at_s']:.2f} s and is back by end_s")
    Dashboard.santa_frees = True

    # 5. A grip replayed within the dashboard's 20 s gets the earlier seq, which Santa has already opened
    # for. Spot must not take that as Santa opening now.
    Dashboard.got, Dashboard.refuse = [], 0
    Dashboard.recorded_at = time.time() - 5.0           # an earlier hand-off, counted, and Santa opened
    s = standing(log)
    res = run_alone(s, task(), url, log)
    check(res["result"] == "gave up" and "earlier hand-off" in res["why"] and s.gripper_open == 0.0,
          f"a seq left from an earlier hand-off: Spot lets go ({res['why']})")

    # 6. The counted answer was lost: a resend gets "counted": false with this play's own id echoed back,
    # so its seq is this play's, and Spot carries on.
    Dashboard.got, Dashboard.refuse, Dashboard.echo_id = [], 0, True
    Dashboard.seq += 1
    Dashboard.recorded_at = time.time()                 # counted already; its answer never reached Spot
    s = standing(log)
    res = run_alone(s, task(), url, log)
    check(res["result"] == "holding", f"a lost counted answer: the echoed id still holds ({res['why']})")
    Dashboard.echo_id = False

    # 7. Without the wrist tag Spot never reaches in: it gives up at the pre-grasp point, sending nothing.
    Dashboard.got = []
    s = standing(log)
    s.WRIST_TAG_SEEN = False
    res = run_alone(s, task(), url, log)
    check(res["result"] == "gave up" and "wrist tag" in res["why"] and s.gripper_open == 0.0
          and not Dashboard.got and len(s.moves) == 2,
          f"no wrist tag: gives up, backs away, closes its jaw, nothing sent ({res['why']})")

    # 8. OpenDubs never acknowledges: at confirm_by Spot lets go and backs away, and Santa keeps the cane.
    Dashboard.got, Dashboard.recorded_at, Dashboard.refuse = [], None, None
    s = standing(log)
    res = run_alone(s, task(), url, log)
    check(res["result"] == "gave up" and "acknowledge" in res["why"] and s.gripper_open == 0.0
          and len(Dashboard.got) >= 3, f"no acknowledgement: lets go at confirm_by ({len(Dashboard.got)} POSTs)")

    if FAILS:
        print("\n".join(lines[-30:]))
        sys.exit(f"{len(FAILS)} failed")
    print("all passed")


if __name__ == "__main__":
    main()
