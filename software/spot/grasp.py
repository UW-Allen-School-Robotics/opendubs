"""A guided grasp inside a show: Spot takes a prop from OpenDubs' hand by sight, on the show's clock.

A plan may carry "tasks" beside its commands. A grasp task owns the arm and the jaw from start_s to
end_s; the plan has no command points in that span, and Spot stands still through it. The player runs it
at start_s:

1. Spot's body cameras find the base tag (146 mm, on OpenDubs' base). ENCORE's scene gives where Spot's
   wrist (arm_link_wr1) must be at the grasp, relative to that tag, from Santa's joint angles.
2. The wrist goes to a pre-grasp point approach_m behind the grasp, with the jaw open.
3. The hand camera reads the wrist tag (50 mm, on a plate at Santa's wrist), which says where the prop
   really is. The correction is refused if it is implausibly large.
4. The wrist slides forward onto the prop and arrives at close_s; the jaw closes on it.
5. Spot's own sensing confirms the grip (is_gripper_holding_item, and the jaw open by the amount the
   prop's shaft leaves). The player pushes the confirmation to OpenDubs (grip_signal.py), holds still
   until the dashboard reports Santa's hand open, and carries the prop from end_s.

Any step that fails opens the jaw and backs the wrist away along its approach, and Santa keeps the prop.
So does a confirmation that OpenDubs has not acknowledged by confirm_by_s, or Santa's hand not reported
open by confirm_by_s + santa_open_s: Santa's own routine lifts its hand off the shaft after that, open or
not, so Spot must have let go and backed away (RETREAT_S) before the lift starts. And so does Santa's
hand not reported clear of the shaft by end_s - RETREAT_S. The show carries on either
way; only the E-Stop stops it.

Poses are Spot's vision frame; tag frames are Spot's fiducial convention (tags.py). The wrist is
commanded directly (wrist_tform_tool is the identity), so the plan's poses are arm_link_wr1's, as
ENCORE's model has it.

A plan with tasks plays only when the player has --grasp, which takes the owner's word at Spot.
"""
import math
import time

from bosdyn.client.math_helpers import Quat, SE3Pose

import grip_signal

BASE_TAG_M = 0.146              # Spot's fiducial detection assumes this size
LOOK_S = 0.6                    # time to read the wrist tag at the pre-grasp point
APPROACH_SPEED = 0.10           # m/s along the approach, onto the prop
CONFIRM_AFTER_CLOSE_S = 0.5     # the jaw's close time before its sensing is read
CONFIRM_SEND_S = 1.0            # at least this long for the confirmation to reach OpenDubs and be answered
MIN_REACH_S = 0.8
MAX_CORRECTION_M = 0.08         # the wrist tag may move the grasp this far from the base tag's estimate
MAX_CORRECTION_DEG = 20.0
FULL_POSE_SIDE_PX = 80          # a nearer wrist tag gives orientation too; a farther one gives position only
JAW_OPEN_S = 0.4                # the jaw opens fully before the wrist moves, so it cannot drag the shaft
RETREAT_MOVE_S = 0.6
RETREAT_M = 0.15                # the wrist backs off at least this far, then the jaw closes, so a cane
                                # Santa still holds and lifts passes clear of Spot's fingers
RETREAT_S = JAW_OPEN_S + RETREAT_MOVE_S
SANTA_OPEN_S = 1.0              # Santa's hand opening (the Arms lane's budget until the bench measures it), unless the task gives santa_open_s
JAW_HOLDING_PCT = (2.0, 40.0)   # the jaw's open percentage when closed on the shaft (measure at bench step 2)


def pose_error(a, b):
    """(metres, degrees) between two SE3Poses."""
    d = a.inverse() * b
    angle = 2 * math.degrees(math.acos(min(1.0, abs(d.rotation.w))))
    return math.sqrt(d.x ** 2 + d.y ** 2 + d.z ** 2), angle


def pose(d):
    """{"xyz": [x, y, z], "quat": [w, x, y, z]} -> SE3Pose."""
    x, y, z = d["xyz"]
    w, qx, qy, qz = d["quat"]
    return SE3Pose(x, y, z, Quat(w, qx, qy, qz).normalize())


def back(m):
    """A pose m metres back along the wrist's +x, which points out through the jaw."""
    return SE3Pose(-m, 0, 0, Quat())


def approach_s(task):
    return max(1.0, task.get("approach_m", 0.10) / APPROACH_SPEED)


def task_problems(plan):
    """Why a plan's tasks can't play; empty when they can (or there are none)."""
    out = []
    tasks = plan.get("tasks") or []
    spans = []
    for k, t in enumerate(tasks):
        name = f"task {t.get('id', k)}"
        if t.get("kind") != "grasp":
            out.append(f"{name}: kind {t.get('kind')!r} is not one this player knows (grasp)")
            continue
        need = ["start_s", "close_s", "confirm_by_s", "end_s", "base_tag", "wrist_tag", "wr1_in_base_tag",
                "wr1_in_wrist_tag"]
        missing = [f for f in need if f not in t]
        if missing:
            out.append(f"{name}: missing {', '.join(missing)}")
            continue
        s, c, b, e = t["start_s"], t["close_s"], t["confirm_by_s"], t["end_s"]
        before_close = LOOK_S + approach_s(t) + MIN_REACH_S
        if not s < c < b < e:
            out.append(f"{name}: times must run start < close < confirm_by < end")
        elif c - s < before_close:
            out.append(f"{name}: {c - s:.2f} s from start to close; the reach, look and approach need "
                       f"{before_close:.1f} s")
        elif b - c < CONFIRM_AFTER_CLOSE_S + CONFIRM_SEND_S:
            out.append(f"{name}: confirm_by is {b - c:.2f} s after close; needs at least "
                       f"{CONFIRM_AFTER_CLOSE_S + CONFIRM_SEND_S:.1f} s")
        elif e - b < t.get("santa_open_s", SANTA_OPEN_S) + RETREAT_S:
            out.append(f"{name}: end is {e - b:.2f} s after confirm_by; Santa's open and a retreat need "
                       f"{t.get('santa_open_s', SANTA_OPEN_S) + RETREAT_S:.1f} s")
        if abs(t["base_tag"].get("size_m", 0) - BASE_TAG_M) > 1e-3:
            out.append(f"{name}: the base tag must be {BASE_TAG_M * 1000:.0f} mm, the size Spot's detection "
                       "assumes")
        if not 0.02 <= t["wrist_tag"].get("size_m", 0) <= 0.2:
            out.append(f"{name}: wrist tag size {t['wrist_tag'].get('size_m')} m is outside 0.02-0.2")
        if not 0.05 <= t.get("approach_m", 0.10) <= 0.2:
            out.append(f"{name}: approach_m must be 0.05-0.2")
        spans.append((s, e, name))
        for cmd in plan.get("commands", []):
            for pt in cmd.get("points", []):
                at = cmd["show_start_s"] + pt["time_since_reference"]
                if s < at < e:
                    out.append(f"{name}: the plan moves {cmd['part']} at {at:.2f} s, inside the task "
                               f"({s:.2f}-{e:.2f} s); the task owns Spot then")
                    break
            else:
                continue
            break
    spans.sort()
    for (s1, e1, n1), (s2, e2, n2) in zip(spans, spans[1:]):
        if s2 < e1:
            out.append(f"{n1} and {n2} overlap")
    return out


def unlink_across_tasks(plan):
    """link_windows() joins each window's curve to its neighbours'. Across a task Spot stands still, so a
    window that ends at a task, or starts after one, must not aim its curve at the far side."""
    spans = [(t["start_s"], t["end_s"]) for t in plan.get("tasks") or []]
    if not spans:
        return plan
    for c in plan.get("commands", []):
        t0 = c["show_start_s"]
        first, last = t0 + c["points"][0]["time_since_reference"], t0 + c["points"][-1]["time_since_reference"]
        if "_after" in c and any(last <= s < t0 + c["_after"]["time_since_reference"] for s, _ in spans):
            del c["_after"]
        if "_before" in c and any(t0 + c["_before"]["time_since_reference"] < e <= first for _, e in spans):
            del c["_before"]
    return plan


def scale(task, speed):
    """The task at a show speed: its times divided by it, as at_speed does to the plan."""
    t = dict(task)
    for k in ("start_s", "close_s", "confirm_by_s", "end_s"):
        t[k] = task[k] / speed
    return t


class Grasp:
    """One grasp task, run on the playback thread. `going()` is False once the E-Stop has stopped Spot."""

    def __init__(self, session, task, t0, log, going, grip_url=None, show=None):
        self.s, self.t, self.t0, self.log, self.going = session, task, t0, log, going
        self.grip_url, self.show = grip_url, show
        self.result = {"id": task.get("id"), "result": "running", "why": ""}

    def _until(self, show_s):
        """Waits until show time show_s; False if the E-Stop stops Spot first."""
        end = self.t0 + show_s
        while self.going() and time.time() < end:
            time.sleep(min(0.02, max(0.0, end - time.time())))
        return self.going()

    def _now_s(self):
        return time.time() - self.t0

    def _give_up(self, why, wrist=None):
        """Open the jaw and back the wrist away along its approach; Santa keeps the prop."""
        self.result.update(result="gave up", why=why, at_s=round(self._now_s(), 3))
        self.log(f"grasp {self.t.get('id')}: gave up ({why}); Spot opens its jaw and backs away, Santa keeps it")
        if not self.going():
            return self.result
        try:
            self.s.open_jaw()
            if wrist is not None:
                self._until(self._now_s() + JAW_OPEN_S)
                if self.going():
                    away = max(RETREAT_M, self.t.get("approach_m", 0.10))
                    self.s.move_wr1([(RETREAT_MOVE_S, wrist * back(away))])
                    self._until(self._now_s() + RETREAT_MOVE_S)
                    if self.going():
                        self.s.close_jaw()
        except Exception as e:
            self.log(f"grasp {self.t.get('id')}: backing away failed: {e}")
        self._until(self.t["end_s"])
        return self.result

    def run(self):
        t, tid = self.t, self.t.get("id")
        approach_m = t.get("approach_m", 0.10)
        if not self._until(t["start_s"]):
            return self.result
        self.s.prepare_grasp(t)
        base = self.s.base_tag(t["base_tag"]["id"])
        if base is None:
            return self._give_up("Spot's body cameras do not see the base tag")
        target = base * pose(t["wr1_in_base_tag"])
        pre = target * back(approach_m)
        look_at = t["close_s"] - approach_s(t) - LOOK_S
        reach = look_at - self._now_s()
        if reach < MIN_REACH_S:
            return self._give_up(f"only {reach:.2f} s left to reach; the task started late")
        self.s.move_wr1([(reach, pre)], jaw_open=1.0)
        self.log(f"grasp {tid}: base tag seen; reaching to the pre-grasp point in {reach:.2f} s")
        if not self._until(look_at):
            return self.result

        seen, side = None, 0.0
        while self.going() and self._now_s() < look_at + LOOK_S and seen is None:
            seen, side = self.s.wrist_tag(t["wrist_tag"]["id"], t["wrist_tag"]["size_m"])
        if seen is None:
            return self._give_up(f"the hand camera does not see the wrist tag (side {side:.0f} px)", pre)
        grasp = seen * pose(t["wr1_in_wrist_tag"])
        if side < FULL_POSE_SIDE_PX:
            grasp = SE3Pose(grasp.x, grasp.y, grasp.z, target.rotation)
        moved_m, moved_deg = pose_error(target, grasp)
        if moved_m > MAX_CORRECTION_M or moved_deg > MAX_CORRECTION_DEG:
            return self._give_up(f"the wrist tag puts the prop {moved_m * 100:.1f} cm and {moved_deg:.0f} deg "
                                 f"from the base tag's estimate; over {MAX_CORRECTION_M * 100:.0f} cm or "
                                 f"{MAX_CORRECTION_DEG:.0f} deg", pre)
        self.log(f"grasp {tid}: wrist tag seen ({side:.0f} px); the prop is {moved_m * 100:.1f} cm, "
                 f"{moved_deg:.1f} deg from the estimate")

        left = t["close_s"] - self._now_s()
        if left < 0.5:
            return self._give_up(f"only {left:.2f} s left before the close", pre)
        pre2 = grasp * back(approach_m)
        self.s.move_wr1([(min(0.3, left / 3), pre2), (left, grasp)])
        if not self._until(t["close_s"]):
            return self.result
        self.s.close_jaw()
        if not self._until(t["close_s"] + CONFIRM_AFTER_CLOSE_S):
            return self.result
        holding, open_pct = self.s.grip()
        lo, hi = t.get("jaw_holding_pct", JAW_HOLDING_PCT)
        if not (holding and lo <= open_pct <= hi):
            return self._give_up(f"the jaw closed on nothing (holding {holding}, open {open_pct:.1f} %, "
                                 f"expected {lo}-{hi} %)", grasp)

        sig = grip_signal.GripSignal(self.grip_url, self.log)
        deadline = self.t0 + t["confirm_by_s"]
        sig.send(grip_signal.message(f"{tid}@{self.t0:.3f}", tid, self.show, self._now_s(), t["confirm_by_s"],
                                     open_pct), deadline)
        if not sig.wait(deadline):
            return self._give_up("OpenDubs did not acknowledge the grip in time", grasp)
        if not sig.counted:
            return self._give_up(f"the dashboard answered with seq {sig.seq} but did not count this grip; "
                                 "that seq belongs to an earlier hand-off", grasp)
        # Santa's routine lifts its hand at confirm_by_s + santa_open_s whether or not it opened, so with no
        # report of the open by then Spot lets go and is clear before the lift (Choreography's rule).
        if not sig.wait_for("opened_seq", self.t0 + t["confirm_by_s"] + t.get("santa_open_s", SANTA_OPEN_S)):
            return self._give_up(f"OpenDubs recorded the grip (seq {sig.seq}) but did not report Santa's "
                                 "hand open in time", grasp)
        # Santa's open fingers still trap the shaft until its hand has lifted clear (free_seq). The retreat
        # must end by end_s, where the plan takes the arm again and closes the jaw.
        if not sig.wait_for("free_seq", self.t0 + t["end_s"] - RETREAT_S):
            return self._give_up(f"Santa's hand opened (seq {sig.seq}) but OpenDubs did not report it clear "
                                 "of the shaft in time", grasp)
        self.result.update(result="holding", why=f"jaw open {open_pct:.1f} %; Santa's hand opened and lifted "
                                                 f"clear (seq {sig.seq})")
        self.log(f"grasp {tid}: holding, and Santa's hand is clear; Spot carries the cane from {t['end_s']:.2f} s")
        self._until(t["end_s"])
        return self.result
