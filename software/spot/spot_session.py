"""Spot's session: the login, the person's E-Stop, the lease and the commands. Shared by the Tk console
(spot_console.py) and the player (spot_player.py); fake_spot.py has the same interface with no robot.

The E-Stop is kept alive by a person's heartbeat, `last_beat`: the console window's tick, or the
operator page's beats over its WebSocket. A stale heartbeat stops Spot (sit, then cut power); a dead
program stops checking in and Spot stops within ESTOP_TIMEOUT_S.
"""
import threading
import time
from dataclasses import dataclass
from typing import Callable

import bosdyn.client
from bosdyn.api import arm_command_pb2
from bosdyn.client.estop import EstopClient, EstopEndpoint, EstopKeepAlive
from bosdyn.client.frame_helpers import GRAV_ALIGNED_BODY_FRAME_NAME, VISION_FRAME_NAME, get_se2_a_tform_b
from bosdyn.client.lease import LeaseClient, LeaseKeepAlive
from bosdyn.client.robot_command import (RobotCommandBuilder, RobotCommandClient, blocking_sit,
                                         blocking_stand)
from bosdyn.client.robot_state import RobotStateClient
from bosdyn.client.token_manager import TokenManager

from spot_credentials import load
from spot_playback import build_window, command_problems, end_time_s, envelope_name, envelope_problems

DEFAULT_HOST = "192.168.50.3"

# What each Spot SDK error means here, and what the person at Spot does about it. Keyed by class name, so
# one table covers the lease, power and command clients.
ADVICE = {
    "KeepaliveMotorsOffError": "an E-Stop or lease stopped checking in, so Spot holds its motors off. Press "
                               "Release again, then power on. If it stays, run keepalive_status.py",
    "EstoppedError": "an E-Stop is stopping Spot. Release it on the operator page, and check the tablet and "
                     "Spot's own E-Stop buttons",
    "ResourceAlreadyClaimedError": "another client holds Spot's lease, usually the tablet. Release control "
                                   "on the tablet, then try again",
    "BehaviorFaultError": "Spot has a behavior fault, for example after a bump. Its status lists the fault. "
                          "Sit + power off, then stand again",
    "FaultedError": "Spot has a system fault. Its status lists the fault",
    "ShorePowerConnectedError": "Spot is on its charger. Unplug it first",
    "NotPoweredOnError": "Spot's motors are off. Power on + stand first",
    "DockedError": "Spot is docked. Undock it first",
    "NoTimeSyncError": "time sync with Spot was lost. Disconnect, then Connect again",
    "ExpiredError": "the command reached Spot after its time. Disconnect, then Connect again to resync clocks",
    "TooDistantError": "the command's end time is too far ahead. Disconnect, then Connect again to resync clocks",
    "InvalidRequestError": "Spot refused the command as built. Tell the Spot lane; check_plan.py should have "
                           "caught it",
    "TimedOutError": "Spot did not answer in time. Check the cable and network. An E-Stop at the same moment "
                     "also does this",
    "CommandTimedOutError": "Spot did not finish in time. An E-Stop at the same moment also does this",
    "LicenseError": "Spot's licence does not allow this",
}


def explain(e):
    """An SDK error with what it means here and what to do; any other error as it is."""
    for cls in type(e).__mro__:
        if cls.__name__ in ADVICE:
            return f"{e} -> {ADVICE[cls.__name__]}"
    return str(e)
ESTOP_TIMEOUT_S = 9.0
JAW_TORQUE_NM = 5.0                     # the guided grasp's close; firm on a prop's shaft (check at bench step 2)
FREEZE_STOP_S = 1.0                     # no heartbeat for this long stops Spot
GRASP = {"on": False}                   # --grasp: plans with grasp tasks may play (the owner's word at Spot)


class SpotSession:
    """Spot's login, the person's E-Stop and the lease, for one session."""

    fake = False

    def __init__(self, host, log, name="opendubs-console-estop", heartbeat="the console window"):
        self.log = log
        self.heartbeat = heartbeat
        self.robot = bosdyn.client.create_standard_sdk("opendubs-spot-console").create_robot(host)
        user, password = load()
        self.robot.authenticate(user, password)
        del password
        self.tokens = TokenManager(self.robot)
        self.robot.time_sync.wait_for_sync()
        self.state_client = self.robot.ensure_client(RobotStateClient.default_service_name)
        self.cmd = self.robot.ensure_client(RobotCommandClient.default_service_name)
        self.lease_client = self.robot.ensure_client(LeaseClient.default_service_name)
        self.lease = None
        self.stood = False              # set by stand(); a show needs Spot standing, not just powered
        self._carry = {}
        self._start = None              # Spot's vision-frame pose when a walking show started
        self.last_beat = time.monotonic()
        self.released = False
        estop_client = self.robot.ensure_client(EstopClient.default_service_name)
        self._refuse_live_estop(estop_client)
        endpoint = EstopEndpoint(estop_client, name=name, estop_timeout=ESTOP_TIMEOUT_S)
        endpoint.force_simple_setup()   # this session becomes Spot's only E-Stop
        self._endpoint = endpoint
        self.estop = EstopKeepAlive(endpoint, keep_running_cb=self._person_alive)
        self.stop("connected")
        self._watch = threading.Thread(target=self._watchdog, daemon=True)
        self._watch.start()

    @staticmethod
    def _refuse_live_estop(client):
        """force_simple_setup would replace a live E-Stop, leaving its STOP connected to nothing: a second
        console, the tablet or estop.py. Refuse while any endpoint is still checking in."""
        for e in client.get_status().endpoints:
            if e.time_since_valid_response.ToTimedelta().total_seconds() < ESTOP_TIMEOUT_S:
                raise RuntimeError(f"refused: another E-Stop is live on Spot ({e.endpoint.name or 'unnamed'}); "
                                   "close it (or release control on the tablet) and connect again")

    # The E-Stop. stop() returns at once; the check-in goes on its own thread.
    def stop(self, why):
        self.released = False
        self.stood = False              # settle_then_cut sits Spot, then cuts power
        threading.Thread(target=self.estop.settle_then_cut, daemon=True).start()
        self.log(f"E-STOP: {why}")

    def release(self):
        # A stale heartbeat ends the SDK's check-in thread for good (keep_running_cb), so Spot cuts even if
        # the stop RPC is lost. Releasing again needs a new one, or the endpoint goes stale and Spot's
        # E-Stop autopolicy holds the motors off (KeepaliveMotorsOffError on every power-on).
        if not self.estop._thread.is_alive():
            self.estop = EstopKeepAlive(self._endpoint, keep_running_cb=self._person_alive)
        self.estop.allow()
        self.released = True
        self.log(f"E-Stop released by the person at {self.heartbeat}")

    def _person_alive(self):
        return time.monotonic() - self.last_beat < 3 * FREEZE_STOP_S

    def _watchdog(self):
        while True:
            time.sleep(0.2)
            gap = time.monotonic() - self.last_beat
            if self.released and gap > FREEZE_STOP_S:
                self.stop(f"{self.heartbeat} stopped responding (no heartbeat for {gap:.1f} s: the network, "
                          "or the page was hidden or asleep)")

    # Commands: blocking, so they run on one command thread. Each one is listed in COMMANDS.
    def _need_released(self):
        if not self.released:
            raise RuntimeError("refused: the E-Stop is STOPPED; release it first")

    def _need_powered(self):
        if not self.robot.is_powered_on():
            raise RuntimeError("refused: motors are off; Power on first")

    def _ensure_lease(self):
        if self.lease is None:
            self.lease = LeaseKeepAlive(self.lease_client, must_acquire=True, return_at_exit=True)

    def power_on(self):
        self._need_released()
        self._ensure_lease()
        if not self.robot.is_powered_on():
            self.stood = False
        self.robot.power_on(timeout_sec=20)
        return "motors on, lease held (Spot stays where it is)"

    def stand(self):
        self.power_on()
        blocking_stand(self.cmd, timeout_sec=10)
        self.stood = True
        return "standing, motors on, lease held"

    def gripper(self, fraction):
        self._need_released()
        self._need_powered()
        self._ensure_lease()
        self.cmd.robot_command(RobotCommandBuilder.claw_gripper_open_fraction_command(fraction))
        return f"gripper to {fraction:.0%} open"

    def sit(self):
        self.stood = False
        if self.lease is None:
            return "no lease held: nothing to sit"
        try:
            if self.robot.is_powered_on():
                blocking_sit(self.cmd, timeout_sec=10)
                self.robot.power_off(cut_immediately=False, timeout_sec=20)
        finally:
            self.lease.shutdown()           # returns the lease (return_at_exit)
            self.lease = None
        return "sitting, motors off, lease returned"

    def is_standing(self):
        """From what this session did, with no call to Spot: the operator page asks it four times a second,
        on the same loop that takes the heartbeat. send_window asks Spot itself."""
        return self.lease is not None and self.stood

    # Playback (player.py, spot_playback.py). ENCORE's limits for Spot are placeholders, so a real Spot plays
    # only plans inside the player's own envelope: first-run (feet planted, small body offsets, slow
    # joints), or walking (the same, plus BASE under its own caps) when the player has --walking.
    @staticmethod
    def plan_refusal(plan):
        from grasp import task_problems
        problems = envelope_problems(plan) + task_problems(plan)
        if plan.get("tasks") and not GRASP["on"]:
            problems.append("the plan has grasp tasks, and this player was started without --grasp")
        if problems:
            return f"outside the {envelope_name()} envelope: " + "; ".join(problems[:4]) + \
                (f"; and {len(problems) - 4} more" if len(problems) > 4 else "")
        return None

    def start_pose(self):
        """Where Spot stands now, in the vision frame: (x, y, angle) of its gravity-aligned body. A show's
        BASE track is laid out from here. Start a walking show with the body's yaw offset at zero."""
        snap = self.state_client.get_robot_state().kinematic_state.transforms_snapshot
        p = get_se2_a_tform_b(snap, VISION_FRAME_NAME, GRAV_ALIGNED_BODY_FRAME_NAME)
        return (p.x, p.y, p.angle)

    def send_window(self, commands, t0_wall):
        """One window's commands (BASE, BODY, ARM, GRIP) as one synchronized command, sent ahead of its
        start. The first window of a walking show takes Spot's pose then as the show's starting frame."""
        self._need_released()
        self._need_powered()
        if self.lease is None:
            raise RuntimeError("refused: no lease held; Power on + stand first")
        if commands[0]["window"] == 0:
            self._carry = {}
            self._start = self.start_pose() if any(c["part"] == "BASE" for c in commands) else None
        now = time.time()
        cmd = build_window(commands, t0_wall, now, self._carry, self._start)
        problems = command_problems(cmd, t0_wall, now, self._start)
        if problems:
            raise RuntimeError("refused before sending: " + "; ".join(problems))
        cmd_id = self.cmd.robot_command(cmd, end_time_secs=end_time_s(cmd),  # Spot's clock, both
                                        timesync_endpoint=self.robot.time_sync.endpoint)
        threading.Thread(target=self._arm_planner, args=(cmd_id, commands[0]["window"]), daemon=True).start()

    def send_velocity(self, vx, vy, wz, end_wall, padding=None):
        """Live mode (live.py): one velocity request, in the body frame, ending at end_wall (this machine's
        clock; the SDK converts it to Spot's). Checked on the built message before it goes."""
        from live import command_problems as velocity_problems, velocity_command
        self._need_released()
        self._need_powered()
        if not self.is_standing():
            raise RuntimeError("refused: Spot isn't standing; Power on + stand first")
        cmd = velocity_command(vx, vy, wz, padding)
        problems = velocity_problems(cmd)
        if problems:
            raise RuntimeError("refused before sending: " + "; ".join(problems))
        self.cmd.robot_command(cmd, end_time_secs=end_wall, timesync_endpoint=self.robot.time_sync.endpoint)

    def _arm_planner(self, cmd_id, window):
        """Say when Spot's arm planner could not follow a window: it then keeps within its own speed and
        acceleration limits (MODIFIED) and the arm lags the beat, or it goes to the first point (FAILED)."""
        time.sleep(0.3)
        try:
            fb = self.cmd.robot_command_feedback(cmd_id).feedback
            ps = fb.synchronized_feedback.arm_command_feedback.arm_joint_move_feedback.planner_status
        except Exception as e:
            self.log(f"window {window}: arm feedback unavailable: {explain(e)}")
            return
        name = arm_command_pb2.ArmJointMoveCommand.Feedback.PlannerStatus.Name(ps)
        if name == "PLANNER_STATUS_MODIFIED":
            self.log(f"window {window}: the arm cannot keep up, so it lags the beat (planner MODIFIED). "
                     "Play it at a lower speed")
        elif name == "PLANNER_STATUS_FAILED":
            self.log(f"window {window}: the arm planner FAILED and goes to the window's first point")

    # The guided grasp's moves (grasp.py). Each sends at once and returns; grasp.py keeps the time.
    def prepare_grasp(self, task):
        """The clients a grasp needs, and the hand camera at 1280 x 720 (twice the default's pixels on a
        tag). Spot keeps that camera mode until it is changed again."""
        from bosdyn.api import gripper_camera_param_pb2
        from bosdyn.client.gripper_camera_param import GripperCameraParamClient
        from bosdyn.client.image import ImageClient
        from bosdyn.client.world_object import WorldObjectClient
        self._need_released()
        if not hasattr(self, "_images"):
            self._images = self.robot.ensure_client(ImageClient.default_service_name)
            self._world = self.robot.ensure_client(WorldObjectClient.default_service_name)
            cam = self.robot.ensure_client(GripperCameraParamClient.default_service_name)
            mode = gripper_camera_param_pb2.GripperCameraParams.MODE_1280_720
            cam.set_camera_params(gripper_camera_param_pb2.GripperCameraParamRequest(
                params=gripper_camera_param_pb2.GripperCameraParams(camera_mode=mode)))

    def base_tag(self, tag_id, max_age_s=1.0):
        """vision_T_tag of AprilTag tag_id as Spot's body cameras last saw it, or None if older than
        max_age_s. Spot's filtered pose when it has one."""
        from bosdyn.api import world_object_pb2
        from bosdyn.client.frame_helpers import get_a_tform_b
        objs = self._world.list_world_objects(object_type=[world_object_pb2.WORLD_OBJECT_APRILTAG]).world_objects
        now = self.robot.time_sync.robot_timestamp_from_local_secs(time.time())
        for wo in objs:
            p = wo.apriltag_properties
            if p.tag_id != tag_id:
                continue
            age = (now.seconds + now.nanos * 1e-9) - (wo.acquisition_time.seconds + wo.acquisition_time.nanos * 1e-9)
            if age > max_age_s:
                self.log(f"base tag {tag_id}: last seen {age:.1f} s ago, too old")
                return None
            ok = p.fiducial_filtered_pose_status == world_object_pb2.AprilTagProperties.STATUS_OK
            frame = p.frame_name_fiducial_filtered if ok else p.frame_name_fiducial
            return get_a_tform_b(wo.transforms_snapshot, VISION_FRAME_NAME, frame)
        return None

    def wrist_tag(self, tag_id, size_m):
        """(vision_T_tag, shortest side in px) of tag tag_id in one hand-camera image; (None, px) if not seen."""
        import cv2
        import numpy as np
        from bosdyn.api import image_pb2
        from bosdyn.client.frame_helpers import get_a_tform_b
        from bosdyn.client.image import build_image_request
        import tags
        r = self._images.get_image([build_image_request("hand_color_image", quality_percent=90,
                                                        image_format=image_pb2.Image.FORMAT_JPEG)])[0]
        img = r.shot.image
        if img.format == image_pb2.Image.FORMAT_JPEG:
            gray = cv2.imdecode(np.frombuffer(img.data, np.uint8), cv2.IMREAD_GRAYSCALE)
        else:
            arr = np.frombuffer(img.data, np.uint8).reshape(img.rows, img.cols, -1)
            gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY) if arr.shape[2] == 3 else arr[:, :, 0]
        i = r.source.pinhole.intrinsics
        K = tags.camera_matrix(i.focal_length.x, i.focal_length.y, i.principal_point.x, i.principal_point.y)
        cam_T_tag, side = tags.detect(gray, tag_id, size_m, K)
        if cam_T_tag is None:
            return None, side
        vision_T_cam = get_a_tform_b(r.shot.transforms_snapshot, VISION_FRAME_NAME, r.shot.frame_name_image_sensor)
        return vision_T_cam * cam_T_tag, side

    def move_wr1(self, points, jaw_open=None):
        """The wrist (arm_link_wr1) through [(seconds from now, vision_T_wr1)], capped at 0.3 m/s and
        1 rad/s; with jaw_open, the jaw to that fraction open in the same command."""
        from bosdyn.api import arm_command_pb2, robot_command_pb2, synchronized_command_pb2
        from bosdyn.client.math_helpers import SE3Pose
        from bosdyn.util import seconds_to_duration
        self._need_released()
        self._need_powered()
        req = arm_command_pb2.ArmCartesianCommand.Request(root_frame_name=VISION_FRAME_NAME)
        req.wrist_tform_tool.CopyFrom(SE3Pose.from_identity().to_proto())
        req.root_tform_task.CopyFrom(SE3Pose.from_identity().to_proto())
        req.max_linear_velocity.value = 0.3
        req.max_angular_velocity.value = 1.0
        for t, p in points:
            pt = req.pose_trajectory_in_task.points.add()
            pt.pose.CopyFrom(p.to_proto())
            pt.time_since_reference.CopyFrom(seconds_to_duration(t))
        sync = synchronized_command_pb2.SynchronizedCommand.Request(
            arm_command=arm_command_pb2.ArmCommand.Request(arm_cartesian_command=req))
        if jaw_open is not None:
            g = RobotCommandBuilder.claw_gripper_open_fraction_command(jaw_open)
            sync.gripper_command.CopyFrom(g.synchronized_command.gripper_command)
        self.cmd.robot_command(robot_command_pb2.RobotCommand(synchronized_command=sync))

    def close_jaw(self):
        self.cmd.robot_command(RobotCommandBuilder.claw_gripper_open_fraction_command(0.0, max_torque=JAW_TORQUE_NM))

    def open_jaw(self):
        self.cmd.robot_command(RobotCommandBuilder.claw_gripper_open_fraction_command(1.0))

    def grip(self):
        """(is_gripper_holding_item, gripper_open_percentage) from Spot's manipulator state."""
        m = self.state_client.get_robot_state().manipulator_state
        return m.is_gripper_holding_item, m.gripper_open_percentage

    def after_show(self):
        """The show's over: stow the arm (the show ends there already) so Sit and walking work as usual."""
        self.cmd.robot_command(RobotCommandBuilder.arm_stow_command())
        return "arm stowed"

    def status(self):
        s = self.state_client.get_robot_state()
        ps = s.power_state
        return {
            "motors": ps.MotorPowerState.Name(ps.motor_power_state).removeprefix("STATE_"),
            "battery_pct": round(s.battery_states[0].charge_percentage.value) if s.battery_states else None,
            "estop": "RELEASED" if self.released else "STOPPED",
            "estop_robot": [f"{e.name}:{e.State.Name(e.state).removeprefix('STATE_')}" for e in s.estop_states],
            "lease": "held" if self.lease else "not held",
            "faults": [f.name for f in s.system_fault_state.faults]
                      + [f.Cause.Name(f.cause) for f in s.behavior_fault_state.faults],
        }

    def close(self):
        self.stop("closing")
        try:
            self.sit()
        except Exception as e:
            self.log(f"sit on close failed: {e}")
        time.sleep(0.5)
        self.estop.shutdown()
        self.tokens.stop()


@dataclass(frozen=True)
class Command:
    """One of Spot's functions: a widget on each surface and a name on each interface. Add new ones
    (standing height, body pose, ...) to COMMANDS. `widget` says how a surface shows it: "button" today;
    a "slider" kind (one value between bounds, e.g. a standing height) is the planned next one."""
    name: str
    label: str
    group: str
    run: Callable
    widget: str = "button"


COMMANDS = [
    Command("power_on", "Power on (stays sitting)", "Power", lambda s: s.power_on()),
    Command("stand", "Power on + stand", "Power", lambda s: s.stand()),
    Command("sit", "Sit + power off", "Power", lambda s: s.sit()),
    Command("gripper_open", "Open gripper", "Gripper", lambda s: s.gripper(1.0)),
    Command("gripper_close", "Close gripper", "Gripper", lambda s: s.gripper(0.0)),
]
BY_NAME = {c.name: c for c in COMMANDS}


def plan_length_s(plan):
    return max((c["show_start_s"] + c["points"][-1]["time_since_reference"]
                for c in plan.get("commands", []) if c.get("points")), default=0.0)


def summarize_plan(plan):
    """A few lines about an ENCORE spot_driver.plan() output."""
    parts = {}
    for c in plan.get("commands", []):
        parts[c["part"]] = parts.get(c["part"], 0) + 1
    lines = [f"robot {plan.get('robot')}, driver {plan.get('driver')}",
             f"{plan.get('windows')} windows of {plan.get('window_s')} s, lead {plan.get('lead_s')} s, "
             f"about {plan_length_s(plan):.1f} s long",
             "commands: " + (", ".join(f"{p} {n}" for p, n in sorted(parts.items())) or "none")]
    for p in plan.get("problems", [])[:8]:
        lines.append(f"problem: {p}")
    return "\n".join(lines)
