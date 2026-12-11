"""A stand-in for SpotSession with no robot: the same E-Stop, heartbeat, command and playback interface,
so the player and its page can be developed with Spot switched off. Every command it is sent is logged
with the time it arrived, and each show window is checked against its deadline: on time means it
arrived before its reference time (show start + window start), as Spot needs it.

Show windows go through the real path up to the network: the envelope, build_window() and
command_problems() with the walking guard, so a plan or a builder change that a real Spot would refuse
fails here first. Its Spot starts a walking show at an awkward vision-frame pose (START), facing nearly
backwards, so a mistake in the frame change or in the angle's wrap shows up here.
"""
import threading
import time

import math

from live import command_problems as velocity_problems, velocity_command
from spot_playback import build_window, command_problems, end_time_s
from spot_session import FREEZE_STOP_S, SpotSession


START = (3.2, -1.7, 3.05)       # the fake Spot's vision-frame pose (x, y, angle) at a walking show's start


class FakeSession:
    fake = True

    def __init__(self, host, log, name="fake", heartbeat="the operator page"):
        self.log = log
        self.heartbeat = heartbeat
        self.host = f"fake Spot (no robot; asked for {host})"
        self.last_beat = time.monotonic()
        self.released = False
        self.motors = False
        self.lease = None
        self.gripper_open = 0.0
        self.stood = False
        self._carry = {}
        self._start = None
        self.sent = []                      # one entry per show window received
        self.pose = [0.0, 0.0, 0.0]         # live mode: x, y (m), yaw (rad) in the fake's odometry frame
        self._vel = (0.0, 0.0, 0.0, 0.0)    # vx, vy, wz (body frame) and the wall time they end
        self._pose_t = time.time()
        self.stop("connected")
        threading.Thread(target=self._watchdog, daemon=True).start()

    def stop(self, why):
        self.released = False
        self.stood = False
        if hasattr(self, "_vel"):
            self._advance(time.time())
            self._vel = (0.0, 0.0, 0.0, 0.0)    # sits: the last velocity command no longer moves it
        if self.motors:
            self.motors = False             # settle_then_cut: sits, then power is cut
            self.log("fake Spot sits and its motors are cut")
        self.log(f"E-STOP: {why}")

    def release(self):
        self.released = True
        self.log(f"E-Stop released by the person at {self.heartbeat}")

    def _watchdog(self):
        while True:
            time.sleep(0.2)
            gap = time.monotonic() - self.last_beat
            if self.released and gap > FREEZE_STOP_S:
                self.stop(f"{self.heartbeat} stopped responding (no heartbeat for {gap:.1f} s: the network, "
                          "or the page was hidden or asleep)")

    def _need_released(self):
        if not self.released:
            raise RuntimeError("refused: the E-Stop is STOPPED; release it first")

    def power_on(self):
        self._need_released()
        self.lease = "fake lease"
        self.motors = True
        return "motors on, lease held (fake)"

    def stand(self):
        self.power_on()
        time.sleep(1.0)
        self.stood = True
        return "standing, motors on, lease held (fake)"

    def gripper(self, fraction):
        self._need_released()
        if not self.motors:
            raise RuntimeError("refused: motors are off; Power on first")
        self.gripper_open = fraction
        return f"gripper to {fraction:.0%} open (fake)"

    def sit(self):
        if self.lease is None:
            return "no lease held: nothing to sit"
        self.motors, self.lease, self.stood = False, None, False
        return "sitting, motors off, lease returned (fake)"

    def is_standing(self):
        return self.motors and self.lease is not None and self.stood

    plan_refusal = staticmethod(SpotSession.plan_refusal)

    def send_window(self, commands, t0_wall):
        self._need_released()
        if not self.motors:
            raise RuntimeError("refused: motors are off")
        now = time.time()
        if commands[0]["window"] == 0:
            self._carry = {}
            self._start = START if any(c["part"] == "BASE" for c in commands) else None
        cmd = build_window(commands, t0_wall, now, self._carry, self._start)
        problems = command_problems(cmd, t0_wall, now, self._start)
        end = end_time_s(cmd)
        if end is not None and end <= now:
            problems.append("BASE: its end time is already past")
        if problems:
            raise RuntimeError("a real Spot would refuse this window: " + "; ".join(problems))
        due = t0_wall + commands[0]["show_start_s"]      # the trajectory's reference time
        margin = due - now
        entry = {"window": commands[0]["window"], "part": "+".join(sorted(c["part"] for c in commands)),
                 "points": sum(len(c["points"]) for c in commands),
                 "show_s": round(now - t0_wall, 3), "margin_s": round(margin, 3), "on_time": margin > 0}
        self.sent.append(entry)
        self.log(f"fake Spot got window {entry['window']} {entry['part']} ({entry['points']} points) at show "
                 f"t={entry['show_s']:+.2f} s, {margin:.2f} s before it starts"
                 + ("" if entry["on_time"] else "  LATE"))
        return entry

    def _advance(self, now):
        """Moves the fake pose by the velocity it was last sent, until that command's end time."""
        vx, vy, wz, end = self._vel
        t0, t1 = self._pose_t, min(now, end)
        self._pose_t = now
        steps = max(1, int((t1 - t0) / 0.01)) if t1 > t0 else 0
        dt = (t1 - t0) / steps if steps else 0.0
        x, y, a = self.pose
        for _ in range(steps):
            x += (vx * math.cos(a) - vy * math.sin(a)) * dt
            y += (vx * math.sin(a) + vy * math.cos(a)) * dt
            a += wz * dt
        self.pose = [x, y, math.atan2(math.sin(a), math.cos(a))]

    def pose_report(self):
        self._advance(time.time())
        x, y, a = self.pose
        return {"x": round(x, 4), "y": round(y, 4), "yaw_deg": round(math.degrees(a), 2)}

    def send_velocity(self, vx, vy, wz, end_wall, padding=None):
        """Live mode: the same checks as a real Spot, then it integrates the velocity into its pose."""
        self._need_released()
        if not self.is_standing():
            raise RuntimeError("refused: Spot isn't standing; Power on + stand first")
        problems = velocity_problems(velocity_command(vx, vy, wz, padding))
        now = time.time()
        if end_wall <= now:
            problems.append("its end time is already past")
        if problems:
            raise RuntimeError("a real Spot would refuse this command: " + "; ".join(problems))
        self._advance(now)
        self._vel = (vx, vy, wz, end_wall)
        return {"pose": self.pose_report()}

    # The guided grasp (grasp.py). The fake builds a scene from the task: OpenDubs' base tag ahead of it,
    # and the prop FK_ERROR away from where Santa's joint angles say it is, as a real arm's error would
    # put it. The base tag alone then misses; only the wrist tag's correction lands the jaw on the shaft.
    FK_ERROR = (0.03, -0.02, 0.015, 6.0)    # metres x, y, z and degrees of yaw, in the base tag's frame
    BASE_TAG_AT = (1.1, 0.2, 0.25, 0.1)     # x, y, z (m) and yaw (rad) of the base tag in the vision frame
    WRIST_TAG_SEEN = True                   # False: the hand camera never finds the wrist tag
    HOLD_WITHIN = (0.008, 5.0)              # the jaw holds the shaft within this many metres and degrees

    def prepare_grasp(self, task):
        from bosdyn.client.math_helpers import Quat, SE3Pose
        from grasp import pose
        x, y, z, yaw = self.BASE_TAG_AT
        # the tag stands upright, its face (+z) toward the fake Spot: +x up, +z along -yaw
        upright = Quat.from_pitch(-math.pi / 2)
        self._base = SE3Pose(x, y, z, Quat.from_yaw(yaw) * upright)
        ex, ey, ez, eyaw = self.FK_ERROR
        err = SE3Pose(ex, ey, ez, Quat.from_yaw(math.radians(eyaw)))
        self._grasp_truth = self._base * err * pose(task["wr1_in_base_tag"])
        self._wrist_tag = self._grasp_truth * pose(task["wr1_in_wrist_tag"]).inverse()
        self._wr1 = None                    # the wrist's last commanded pose
        self.jaw_holding = False
        self.moves = []
        self.signals = []

    def base_tag(self, tag_id, max_age_s=1.0):
        return self._base

    def wrist_tag(self, tag_id, size_m):
        if not self.WRIST_TAG_SEEN or self._wr1 is None:
            return None, 0.0
        d = (self._wr1.inverse() * self._wrist_tag).get_translation()
        dist = float((d ** 2).sum() ** 0.5)
        side = 1100 * size_m / max(dist, 1e-3)        # 1280 x 720 at about 60 deg across
        if dist > 0.9:
            return None, side
        from bosdyn.client.math_helpers import Quat, SE3Pose
        noise = SE3Pose(0.002, -0.001, 0.002, Quat.from_yaw(math.radians(0.5)))
        return self._wrist_tag * noise, side

    def move_wr1(self, points, jaw_open=None):
        self._need_released()
        if not self.motors:
            raise RuntimeError("refused: motors are off")
        self._wr1 = points[-1][1]
        self.moves.append([(round(t, 3), p) for t, p in points])
        if jaw_open is not None:
            self.gripper_open = jaw_open
            self.jaw_holding = False

    def close_jaw(self):
        from grasp import pose_error
        m, deg = pose_error(self._wr1, self._grasp_truth) if self._wr1 is not None else (9.9, 99.0)
        self.jaw_holding = m <= self.HOLD_WITHIN[0] and deg <= self.HOLD_WITHIN[1]
        self.gripper_open = 0.12 if self.jaw_holding else 0.0
        self.jaw_closes = getattr(self, "jaw_closes", 0) + 1
        self.log(f"fake Spot closes its jaw {m * 1000:.1f} mm, {deg:.1f} deg from the shaft: "
                 + ("holding" if self.jaw_holding else "missed"))

    def open_jaw(self):
        self.gripper_open, self.jaw_holding = 1.0, False

    def grip(self):
        return self.jaw_holding, self.gripper_open * 100

    def after_show(self):
        return "arm stowed (fake)"

    def status(self):
        return {"motors": "ON" if self.motors else "OFF", "battery_pct": 100,
                "estop": "RELEASED" if self.released else "STOPPED", "estop_robot": ["fake"],
                "lease": "held" if self.lease else "not held", "faults": [], "fake_pose": self.pose_report()}

    def close(self):
        self.stop("closing")
        self.sit()
