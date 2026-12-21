# Work plan — the arms: WebXR teleop, bring-up and authority

The plan of record, **agreed by the project team on 2026-10-07**, in the manner of
[`workplan-tab5-idf.md`](workplan-tab5-idf.md) and
[`workplan-choreography.md`](workplan-choreography.md): work proceeds through these phases, anything
not in a phase, the team requests or the stub register is not being worked on, and finished items
are struck through with a date.

Written to consolidate what had been spread across a month of sessions, three design notes, an
unmerged punch list and a branch-only threads note. **The near-term goal (2026-10-08): a stable, documented baseline that a student builds WebXR teleop on** (DEC-26). The project team's role on teleop becomes support: keep the arm interfaces under that work steady and documented, and fix what blocks it. Building out the remaining teleop items is the student's work; authority, IK and manual control follow.

**The shape of the system.** Two OpenArm **v1** 7-DOF arms on a PEAK CAN-FD adapter, driven by
the upstream ROS 2 impedance controllers inside the `openarm` container on the Thor. An operator in
a Meta Quest opens the upstream **WebXR teleop page** in the Quest Browser (HTTPS :8444, pose
stream over WSS :8766); `opendubs-teleop.service` runs the bridge headless; the tablet's **TELEOP
page** starts and stops it, shows the arms from `/joint_states`, and offers park, hold, activate
and de-energize, all through `openarm-up`. The arms sit on the contactor-switched drive bus, so the
e-stop removes their power.

Companion notes — read before changing anything they cover:
[`design/arm-authority.md`](design/arm-authority.md) (modes, CH5, the arbiter — **the
specification**), [`design/arm-manual-control.md`](design/arm-manual-control.md) (freedrive,
frames, click-to-reach), [`design/arm-telemetry-and-viz.md`](design/arm-telemetry-and-viz.md),
[`design/pinch-guard-consent.md`](design/pinch-guard-consent.md),
[`../docs/openarm-setup.md`](../docs/openarm-setup.md) (bring-up),
[`design/arm-sources.md`](design/arm-sources.md) (where each upstream change is carried), and the choreography plan, which is the arms' largest consumer.

---

## What "WebXR teleop is closed out" means

The bar for Phases 0–2 and 6.1. Each clause is checked on the robot, with a headset, not at a desk.

1. **The robot runs what the repo says** — `openarm-up`, the unit, the sudoers rules, the patches
   and the certificate procedure are installed from the repo, and nothing on the robot is a hand
   edit the repo cannot see.
2. **An operator can start a session from the tablet alone** — activate, start teleop, open the
   printed URL on the Quest, work both arms and both grippers, stop, park, de-energize — with no
   SSH.
3. **Losing the headset stops the arm.** Stale pose data never drives motion, and re-engaging needs
   a fresh grip.
3a. **The arm answers to CH5** (DEC-21). Nothing moves an arm with CH5 OFF; a session engages only
   in `MANUAL`; leaving `MANUAL` holds the arm.
   With the tablet START and the grip clutch, this is the defence in depth of DEC-15 — all three
   layers exist, or teleop is not closed out.
4. **Teleop cannot put the arm into the head**, and cannot command a Cartesian speed nobody chose.
5. **Latency and loop health are measured with a headset connected**, against a number written
   down before the run.
6. **A replicator can set it up from the public docs.**

---

## This is not greenfield. Read this table first.

State on `main` at `7aa80d8` (PR #50), plus branches. *Desk-verified* means it was tested without
the arms and has not run on the robot.

| Thing | State | Where |
|---|---|---|
| CAN driver (DKMS `peak_usb`), udev names `arm_left`/`arm_right`, CAN-FD link units | **built, on robot** | `software/openarm/provision-openarm.sh`, `70-openarm-can.rules`, `openarm-can@.service` |
| Container + ROS 2 impedance controllers | **built by hand** — recipe in the docs, image not reproducible from this repo, upstream clones unpinned | `docs/openarm-setup.md` |
| Host and container RMW matched (FastDDS, shared memory off) | **built, on robot** | `openarm-up` |
| `openarm-up` start / activate / park / down / status | **built, on robot** | `software/openarm/openarm-up` |
| `openarm-up hold`, gripper-controller activation (#49) | **built, desk-verified only** — the robot's copy predates both | `openarm-up` |
| Stow poses (both arms at zero on opendubs2) | **built, on robot**; per-robot file `/etc/opendubs/openarm-stow.conf` | `arm-authority.md` |
| WebXR teleop bridge | **upstream code, run once on real arms** (2026-10-02) | `openarm.demos.real_teleop_demo` in the container |
| Headless-viewer patch (viewer was 67 % of the loop) | **built, on robot** | the org copy of the teleop, `1f0f8f1` |
| `opendubs-teleop.service` | **built, never installed** | `software/openarm/` |
| Dashboard TELEOP page: v1 arm view, readiness, loop health, arm ops | **built, merged, never pressed against the arms** | `frontend/teleop.js`, `armview.js`, `backend/openarm.py` |
| HTTPS certificate for the Quest Browser | **upstream mechanism only** — not provisioned, located or documented here | — |
| Analog gripper | **designed** (mapping agreed); binary at every upstream layer today | punch list 0e |
| Freedrive (`FREE`) | **designed**; controller capability unchecked | `arm-manual-control.md` |
| Arm-authority wrapper (lease expiry, `[AUTH]` precondition) | **designed, not built** | `arm-authority.md` |
| `[AUTH]` line from the StamPLC | **built, on robot — no consumer on the Thor** | `rc_serial_probe/src/main.cpp` |
| Head clearance | **show-time only** (`cue.py`, J2 ≤ 157°). **Teleop has no guard; the controller has no self-collision checking** | `cue.py`, `sim/clearance.py` |
| Native IK (`ssik`) | **missing** — the only prebuilt is for OpenArm **v2** | threads note D (branch only) |
| Data recording | **not found** | — |
| Unity / ros-sharp Quest app | **parked** — see P1 | `software/teleop/` |

---

## Standing rules

1. **Desk-verified is not verified.** The robot is behind the repo. Nothing is reported done until
   it has run on the arms, and a result from a desk, a sim or a run with no headset is labelled as
   such.
2. **The arms are v1.** "Supports OpenArm" means v2 unless it says otherwise. That confusion has
   cost two rounds already: the dashboard view first rendered v2 geometry, and the `ssik` prebuilt
   is for v2. Every new artifact states which version it is for.
3. **[`design/arm-authority.md`](design/arm-authority.md) is the specification.** This plan does
   not amend it; where they disagree, fix this plan or argue the change there.
4. **The e-stop cuts arm power, physically. That is settled and not negotiable.** Effort goes into
   authority and mode clarity in normal operation, not into e-stop behaviour. Do not over-rotate on
   crush hazard.
5. **Upstream code is changed on our fork, never in the container** (DEC-18). The teleop stack
   runs from an org fork pinned by the image build; every change is a commit there, never a hand
   edit in a running container. Changes are verified by **liveness** (process alive and ports
   listening 20 s after launch), not by compiling. Generic fixes are offered upstream as PRs from
   the fork; OpenDubs-specific ones (the CH5 gate, the J2 cap) stay on it.
6. **Activation is always deliberate, and the motors never time out.** Activating moves the arm to
   zero. A dead stack leaves an energized arm frozen at its last command indefinitely. Any change
   to bring-up, shutdown or session end is reviewed against both facts.
7. **Per-robot values stay on the robot**: CAN wiring, stow poses, gripper zeros. Never overwrite
   an on-robot file with a repo file, and install single files rather than `deploy-all.sh` where
   `deploy-all` would `rsync --delete` over them.
8. **Every experiment states its question and its kill criterion before it starts.**
9. **A test that needs a human at the bench is not a test**, where it can be avoided. Headset
   dropout, slow clients and stale data can be produced by a scripted WebSocket client. Only
   physical events — an e-stop, a person in a headset judging latency — need a person, and then
   **confirm they are there first**.
10. **No arm motion unless CH5 permits it, verified — not assumed** (DEC-21). Until 0.8–0.9 and
    1.9 enforce it, the procedure is: read `[AUTH]` off the wire (below), and do not activate, park,
    engage or run a motion test unless it shows the mode DEC-21 requires. Re-check immediately before
    each motion step. A person saying the switch is set is not the check; the line is.
11. **Security is LAN-first and not a blocker** (P7).

---

## Decisions of record

Decisions already made and recorded in the companion notes or the sessions; each drives an item
below. Dates are when the decision was made.

| # | Decision | Source | Drives |
|---|---|---|---|
| DEC-1 | **WebXR is the baseline teleop** (2026-10-02). It has issues, mostly latency, but it has demonstrated it works; the Unity app never carried real headset data. | sessions | this plan; P1 |
| DEC-2 | **CH5 is the arm authority.** WebXR teleop is `MANUAL`; a learned policy or a planned motion is `AUTO`. The arms are not on CH7. | `arm-authority.md` | 1.9 |
| DEC-3 | **CH5 off is HOLD, not de-energize.** | `arm-authority.md` | 1.9 |
| DEC-4 | **The teleop session's engagement is the deadman** — the grip clutch plus tracking expiry. CH6 is not required for arm motion. "Teleop heartbeat is the deadman, and include FREE." | `arm-authority.md`, sessions | 1.1, 4.2 |
| DEC-5 | **Modes are OFF / HOLD / TELEOP / AUTO / FREE, and everything falls back to HOLD.** Mode and source are separate; arbitration is select-one with hand-off, never a blend. | `arm-authority.md` | Phase 3 |
| DEC-6 | **The upstream `OwnershipRegistry` is the arbiter, wrapped, not forked.** A thin node of ours adds lease expiry and the `[AUTH]` precondition, and releases leases itself on abort rather than relying on upstream recovery. | `arm-authority.md` | 3.2 |
| DEC-7 | **Arms start inactive; activation is explicit; park is separate from down.** `down` refuses unless the arm is within 5° of stow or `--drop` is given. | `openarm-setup.md` | 0.1 |
| DEC-8 | **Teleop runs as a systemd unit with `Restart=no`**, not as a dashboard child process. Dashboard arm buttons shell out to `openarm-up`, so the rules live in one place. | `opendubs-teleop.service`, `openarm.py` | 0.2 |
| DEC-9 | **The tablet shows the arms from `/joint_states` over rosbridge, not from the viewer**, and the teleop bridge runs headless. | `arm-telemetry-and-viz.md` | 0.4 |
| DEC-10 | **Analog gripper:** trigger 0 → 0.9 opens the jaw proportionally; the top 10 % is full close at grip effort; the command is a normalised `t` so the left/right inversion stays absorbed. Consistent with the choreography plan's 0–1 grippers (its DEC-4). | sessions, punch list 0e | 4.1 |
| DEC-11 | **Freedrive is per arm, needs CH5 `MANUAL`, is latched, auto-exits** (lease end, ~60 s idle, any arm command) **and holds where the arm is** by ramping stiffness back up. Started from an on-screen button. | `arm-manual-control.md` | 4.2 |
| DEC-12 | **The measured J2 182° head contact outranks the simulator**, which is 6° optimistic. | `cue.py`, `sim/clearance.py` | 1.3 |
| DEC-13 | **TELEOP page:** landscape, controls on top, visual rather than text, separate activate and de-energize controls, real v1 geometry. | sessions | built |
| DEC-14 | **The IK solver is swappable at the adapter boundary** — streaming for teleop, trajectory for planned motion, a safe stop, and the modes it honours. | `arm-authority.md` | 5.3 |
| DEC-15 | **Teleop is low-friction, with three layers of defence: an affirmative START on the tablet, the CH5 mode on the RC, and the grip clutch as the deadman** (DEC-4 stands; CH6 is not required). The unit keeps its `[Install]` section and is installed but not enabled (Q1, 2026-10-07). | Q1 | 0.2, 0.8, 1.9 — **tablet START superseded by DEC-24 once Phase A lands** |
| DEC-16 | **Teleop's Cartesian speed limit stays at 1.0 m/s, verified and named, with a lower demo setting for events.** Interim: **revisit once teleop is working better** (after Phase 2's latency and rate work) — not a forever setting. | Q2 | 1.2, 2.6 |
| DEC-17 | **The head guard is a J2 cap at 157° now**, checked by hand for other ways in; **the head goes into the collision model with the native IK** rather than a bridge keep-out zone, unless the hand check finds a way in. | Q3 | 1.3, 5.5 |
| DEC-18 | **The upstream teleop stack is copied into the org as a PRIVATE repo**, not a public GitHub fork, because its first commit publishes the upstream author's unreleased drift (2026-10-07). `UW-Allen-School-Robotics/openarm`: `main` mirrors upstream; **`opendubs`** (default) is what the robots run, starting from the as-found commit `1f0f8f1`. Our changes are ordinary commits on `opendubs`; the image build pins it; `software/openarm/patches/` is retired. Generic fixes go upstream as PRs once DEC-20 is answered. **`openarm_impedance_control` is not copied yet**: the container's checkout is clean at upstream HEAD, and the inactive-start setting was upstreamed (`b517999`); it is copied only if 1.3's J2 cap lands in it. ~~`mj_manipulator`, `mj_manipulator_ros`, `openarm_robot-code` and `ssik` are copied when their phase needs them (3, 4.1, 6.3, 5.1).~~ **Narrowed by DEC-27 (2026-10-09): `openarm` is the only repository copied into the org.** Everything else is consumed from its upstream. | Q4 | 0.5, 6.3, rule 5 |
| DEC-19 | **`feat/openarm-integration` is salvaged and closed, together with its author.** It predates the October hardening, so merging it would revert `main` (teleop unit, patches, ~346 lines of `openarm-up`, ~250 of the setup doc). Kept: the submodule pinning (repointed at the fork), `openarm_bringup.sh` (its `bake-image.sh` / `bake_image.sh` call fixed, and any step `openarm-up` lacks folded in), and the `ws_state` exclude in `deploy-all.sh`. The sibling checkout `opendubs-openarm` is retired afterwards. | Q5 | 6.3 |
| DEC-20 | **Ask the upstream author whether the private copy may go public** (as a fork, enabling upstream PRs). Until they answer, it stays private and nothing of theirs is published. | 2026-10-07 | 0.5 |
| DEC-21 | **CH5 gates every arm motion.** OFF: hold and status only — de-energize only from stow; **nothing that moves an arm** (activate drives to zero, so it counts). MANUAL: activate, park, teleop engage, freedrive, bench tests. AUTO: activate, park, shows and planners — not teleop engage. **A missing or stale `[AUTH]` is OFF.** Enforced where it cannot be bypassed: the Thor's view of CH5 (0.8), `openarm-up` (0.9) and the teleop bridge (1.9). Raised 2026-10-07 when a bench test was about to activate the arms with CH5 off and nothing would have stopped it. **Amended by DEC-28, IN EFFECT 2026-10-09: activation is off this list** — A1 was verified on the robot that day (a joint 42° off zero moved 0.017°), so activating no longer moves an arm. Everything else here stands: nothing that moves an arm in OFF. | 2026-10-07 | 0.8, 0.9, 1.9, rule 10 |
| DEC-22 | **Target design: the Quest headset mounted on the robot, the operator unhooded.** The headset only tracks the controllers and gives the operator nothing back, so it rides on the robot's upper back facing rearward, rigid with the arm bases; the operator stands **behind the robot facing the way it faces**, within its view. Controller poses are taken **relative to the headset** and mapped through one fixed mount calibration, so the session's starting orientation stops mattering. **Pending M1** — if a stationary headset cannot track the controllers steadily at operator distance, this is dropped. A worn headset returns only if telepresence (camera video to the operator) is wanted. | 2026-10-07 | Phase M |
| DEC-23 | **Q6 decided: release and dropout stop the arm where it is** (measured joints). **Q7 deferred** — the corrected session felt right. **Home is hold-to-run on X (left) / A (right)**, one straight line in joint space to the robot's stow pose at 15 deg/s, CH5 MANUAL only. | 2026-10-07 | 4.3 |
| DEC-24 | **The arms follow the base's model.** The base arms its ESCs at power-on with CH5 OFF and drives only in MANUAL with the deadman held. The arms do the same: **power-on → energized and holding; motion only in MANUAL, and for teleop only with the clutch held.** Bring-up leaves routine operation; PARK, HOLD and DE-ENERGIZE become maintenance actions. **Prerequisite: activation that does not move the arm** (Phase A) — today activation drives every joint to zero. Consistent with DEC-3 (OFF is HOLD). Once A1–A3 hold, the teleop bridge runs always, which **supersedes DEC-15's tablet START**. | 2026-10-07 | Phase A |
| DEC-25 | **Dashboard arm actions must answer at once, or say what they are doing.** Measure where the time goes, stream progress to the page now, then replace per-step command-line calls with a long-running arm service. | 2026-10-07 | 0.10–0.12 |
| DEC-26 | **Teleop is handed to a student to build; the project team supports it.** The deliverable from this plan is a stable, documented baseline: [`docs/teleop-setup.md`](../docs/teleop-setup.md) (setting up and operating teleop) and [`docs/arm-dashboard.md`](../docs/arm-dashboard.md) (every tablet arm button and message, each under its registry code). **The interfaces under the student's work stay steady** — `openarm-up`'s commands and messages, the two arm controllers' names, `/joint_states`, the bridge's ports (8444, 8766) and service, and the tablet's arm buttons; a change to any of them is announced and documented in the same PR. | 2026-10-08 | 6.1, 6.2 |
| DEC-27 | **The arm stack's canonical setup: upstream-first with a manifest, forking only `openarm`** ([`design/arm-sources.md`](design/arm-sources.md), option B). Every component we only consume comes from its maintainer **at a recorded commit — a release where it is current, else main** (amended 2026-10-09: the lab's releases are months behind what the teleop was built on; the pins are the lab's main as of 2026-09-21), pinned by full commit in #107's `repos.lock`: enactic's `openarm_ros2`, `openarm_description` and `openarm_can`; the lab's (personalrobotics) `mj_manipulator`, `mj_environment`, `mj_manipulator_ros`, `asset_manager`, `mj_viser`, `prl_assets`, and `ssik`, `sstsr`, `sscbirrt` from PyPI. **The student forks of the lab's libraries are dropped**; their generic changes (ArmGroup, the hardware context, the environment fix, the SSIK fix if still needed) go to the lab as PRs credited to their author, carried meanwhile as `.patch` files in the manifest's overlay against the pinned upstream commit. A1 goes to enactic the same way. **`openarm` stays in the org** (DEC-18, narrowed): `main` tracks the author's repository, `opendubs` is rebased onto it, the student works on feature branches with PRs into `opendubs` (DEC-26 unchanged). SSIK is used as its authors intend: from PyPI, with our V1 solvers generated by `ssik build` from a pinned enactic V1 URDF and committed with the command and version that made them. `setup.sh`'s clone-at-tips is replaced by the manifest. **No upstream PR is opened until the author consents** (the message is with the user). | 2026-10-09 | 6.3, Q9, 5.1 |
| DEC-28 | **The arms heal themselves, and only movement is gated** ([`design/arm-authority.md` § Amendment, 2026-10-09](design/arm-authority.md#amendment-2026-10-09--adopted-self-healing-arms-motion-gated-like-the-base-leases)). An arm is either **HOLDING** (energized at its measured pose) or **moving under a live lease**; motion needs CH5 permitting the source's kind, that source's lease, and its presence signal (clutch, deadman, hold-to-run), and losing any of them returns the arm to HOLD at its measured pose — a dropped lease never causes motion. **Activation stops being a safety layer once A1 is verified on the robot.** **Self-heal after an e-stop with no second human act**: clearing the e-stop is the one act, as for the base. **Tablet ownership controls**: the holder per arm, RELEASE to HOLD, TAKE OVER = RELEASE plus the new source's own acquire; the tablet is never a motion source. Phase 1 (A1 + A7) started 2026-10-09. The maintenance lock is **Q10, open**. **Confirmed 2026-10-09: self-heal undoes disruptions, never a person's deliberate choice.** An arm someone de-energized stays limp, through e-stops and power returns, until someone presses ACTIVATE. | 2026-10-09 | A1, A7–A10, DEC-21, DEC-24 |
| DEC-29 | **Two clearance numbers from the driver migration (#474) are approved, with conditions** (2026-10-22). **The J2 hard cap at 157°** is a backstop, not a clearance guarantee. **The ready pose, 78 mm from the head,** is a working pose, not a resting one. Conditions: (1) the head, neck and lift go into the collision model before either number is relied on near a moving head; (2) the arms are never left in ready: park first, and the docs say so. #474 is reviewed against these. | the user, via the orchestrator | 1.3, 5.5 |
| DEC-30 | **The bigger head lowers the J2 cap to 155 degrees, for now** (2026-10-23). The 182-degree contact was measured against the old head. With the new head (#521's model), the simulator puts contact at 180.4 degrees with the neck neutral, and as low as 167.7 degrees with the neck anywhere in its modelled range. It matches the hand measurement on the old head (181.6 against 182). So the contact constant becomes 180 and the cap 155, the same 25-degree margin, and arm motion near the head is done with the neck centred. The ready pose's clearance is 59 mm with the neck neutral (78 with the old head). **A hand re-measurement with the new head, neck neutral, replaces the simulated figure.** | the user, 2026-10-23 | 1.3, 5.5 |

---

## Decisions needed

Raised by this consolidation and **all decided by the project team on 2026-10-07** (DEC-15 to DEC-19). Kept here so the reasoning stays next to the answer.

| # | Question | Recommendation |
|---|---|---|
| Q1 | ~~Should `opendubs-teleop.service` ever start at boot?~~ | **DECIDED, 2026-10-07: keep `[Install]`, do not enable; start from the tablet.** The arms should work without excessive friction. The defence in depth is **an affirmative START on the tablet, the CH5 mode on the RC, and the grip clutch as the deadman** — not extra mechanism in the unit. Recorded as DEC-15. |
| Q2 | ~~What Cartesian speed may teleop command?~~ | **DECIDED, 2026-10-07: keep 1.0 m/s, verify it is enforced, and add a lower demo setting.** An interim value, to be **revisited once teleop is working better** (after Phase 2) — not a permanent limit. Recorded as DEC-16. |
| Q3 | ~~How is the head kept out of reach during teleop?~~ | **DECIDED, 2026-10-07: a J2 cap now, plus a hand check for other ways in; the head joins the collision model in Phase 5.** Recorded as DEC-17. |
| Q4 | ~~Carry patches, or fork upstream under the org?~~ | **DECIDED, 2026-10-07: copy into the org now, privately (see DEC-18, DEC-20)**, before the Phase 1 changes, so they land as reviewable commits. Counting showed close-out alone brings ~7 upstream changes, past any sensible patch-script threshold. Recorded as DEC-18. |
| Q5 | ~~`feat/openarm-integration`~~ | **DECIDED, 2026-10-07: salvage, then close — with the branch's author.** Recorded as DEC-19. |
| Q6 | ~~Release holds the last target~~ | **DECIDED (DEC-23): stop where it is**, built in `4530665`/`5ffb96a`, robot retest pending. |
| Q7 | ~~World-frame wrist rotation~~ | **DEFERRED (DEC-23)** — after the fixes the wrist felt right; revisit only if it recurs. |
| Q8 | **Should a dashboard restart drop arm power?** The supervisor treats stale telemetry during a restart as a fault and asserts a software e-stop, which opens the contactor (F17). Fail-safe, but it costs an arm recovery every time the dashboard is redeployed. | Decide with Phase A: once A2 makes recovery automatic and motion-free, a brief e-stop on restart costs nothing; until then, consider a grace period for a restart the supervisor itself initiated. |
| Q9 | ~~Mirror the upstream repositories into the org?~~ | **RETIRED, 2026-10-09 (DEC-27):** only `openarm` is copied; every other repository is pinned at its maintainer's release. The risk Q9 addressed — a pin breaking if an owner deletes or rewrites a repository — is covered by archiving each built image with its source (the backup, on the project team's machine, at the next robot session). |
| Q10 | **A maintenance lock for the arms?** A tablet toggle keeping both arms limp, with no self-healing, while someone works on them, surviving power cycles (A9). | **OPEN, 2026-10-09** — not selected, not rejected. Until decided, the self-heal-near-hands risk is covered as stated in the amendment's *Residual risks*: a deliberate DE-ENERGIZE is not a disruption, so the keeper leaves it alone until ACTIVATE; otherwise the risk is accepted, and clearing the e-stop is the act that re-energizes the arms, as it does the drive. Decide before phase 2's robot check. |
| Q11 | **`openarm_description`: enactic's repository plus an overlay, or the student's fork?** opendubs2 runs the teleop author's fork, which is enactic's `14ff67b` plus one commit letting the v2.0 xacro take the CAN interface names as arguments. | **DECIDED, 2026-10-09: enactic's `14ff67b` plus the fork's one commit as an overlay** (DEC-27's pattern, as #154 built it); offered to enactic only after the author consents. **Found 2026-10-10** ([`design/arm-kinematic-models.md`](design/arm-kinematic-models.md)): the ROS side launches the **V1** description, not v2.0, and the V1 xacro already takes the CAN interface names, so that commit is not used by anything the robot runs — the overlay is harmless and could equally be dropped. The kinematic check: the arm chains agree exactly in all three models; the tool frames do not (V1 URDF at the flange, MuJoCo site 180 mm out, ROS `hand_tcp` 186 mm out), which the teleop's IK adapter already handles. |

---

## Team requests

Asks made across the sessions, tracked so none is lost. Status is updated in place.

| # | Request | Status | Item |
|---|---|---|---|
| R1 | **Teleop setup docs** | **done, 2026-10-08** — `docs/teleop-setup.md` | 6.1 |
| R2 | **Day-to-day bring-up docs** | **done for the tablet, 2026-10-08** — `docs/arm-dashboard.md`, with `docs/openarm-setup.md` for the shell | 6.2 |
| R3 | **UI and mode selection for the arms**, including which teleop source they answer to | open | 3.3, 3.5 |
| R4 | **Contracts and modularity, so the IK solver can be swapped** (e.g. for NVIDIA's stack) | designed | 5.3 |
| R5 | **Arm visualisation on the tablet, with efficient telemetry** | built, unverified on robot | 0.4 |
| R6 | **Run the WebXR teleop first-hand and investigate the latency** | run once | Phase 2 |
| R7 | **Analog gripper** | designed | 4.1 |
| R8 | **Freedrive with gravity compensation** for setting poses | designed | 4.2 |
| R9 | **Automatic stowing for long-range navigation** | park built; nothing automatic | 4.3 |
| R10 | **Pendant ideas from UR and xArm** for a bimanual layout | partly in the page | 3.5 |
| R11 | **Teach choreography poses from teleop** (choreography DEC-3) | depends on 0.4 | choreography 6.3 |
| R12 | **Arm-vendor portability** (xArm 5 or YAM on robot 1) | its own conversation | P2 |
| R13 | **Arm buttons are slow and silent** — park and activate take a long time to start moving, with nothing shown meanwhile. Speed up if possible; otherwise annunciate the in-progress state. | **silent: fixed 2026-10-08 (#84)** — buttons show progress and refusals; **slow: open** | 0.10–0.12 |
| R14 | **Arms behave like the base**: armed at power-on with CH5 OFF, moving only in MANUAL and, for teleop, with the clutch held. | adopted (DEC-24) | Phase A |

---

## Phase 0 — make the robot match the repo

*Install what is already built, then verify it on the arms. Nothing new is designed here.*

| # | Item | Done when |
|---|---|---|
| 0.1 | ~~Install the current `openarm-up`~~ **DONE, 2026-10-07/08.** Installed by single-file copy, then updated with #59, #73 and #84; robot and `main` match. Verified on the robot: the gripper controllers come up on activate (2026-10-07), activate starts a stopped stack (2026-10-08, first used 12:43), and activate recovers an arm after an e-stop (2026-10-08, F19). **Still open:** the `hold` no-motion check. | `hold` on a stationary, energized arm produces **no visible motion and < 0.5° on any joint** in `/joint_states`. |
| 0.2 | **Sudoers, then the unit, then the page — in that order.** Install `opendubs-sudoers` and `opendubs-teleop.service` (installed, not enabled — DEC-15), and add the dashboard user to `systemd-journal` so loop health can read the journal. Then press every TELEOP-page button against the arms. | Every button does what its label says on the robot, and the 409-when-busy path is seen once. |
| 0.3 | **The certificate, made reproducible.** The cert lives in the container at `/openarm_ws/src/openarm/certs/{cert,key}.pem` (git-ignored; last generated 2026-10-02) — found 2026-10-07.  make generation part of provisioning with a SAN that includes the address the bridge prints, and document accepting it on **both** :8444 and :8766 — a refused WSS handshake fails silently, it does not warn. | A fresh certificate is generated by a repo script; a browser that has never seen the robot gets from the printed URL to a live session by following the docs. |
| 0.4 | **`/joint_states` reaches the tablet** through the host's rosbridge at the throttled rate. | The arm view moves with the arm and goes STALE within 2 s of `openarm-up down`. Measured rate recorded. **Re-investigate (F15):** on the tablet itself, in OFF and MANUAL, record the ROSBRIDGE badge, LIDAR, and the arm-view badge after a reload; if the page is at fault, make it say *which* — no connection, no view, or no messages — instead of one "no joint data". |
| 0.5 | **The org copy, and the drift captured** (DEC-18). ~~Snapshot the container's tree~~ **DONE, 2026-10-07:** the container's checkout *does* have a `.git` now (the retired patches README said it did not), sitting at upstream `85b46ce` with 8 uncommitted files, +574/−111. That diff is `1f0f8f1` on `opendubs` in the private org repo. It contains the headless viewer, the 8766/8444 ports and `target_hz` 150 — and **TCP_NODELAY survived**. ~~Repoint the container's checkout~~ **DONE, 2026-10-07:** moved to `opendubs` by refs only (fetched from a git bundle, `symbolic-ref` + `reset`; no file written), `git status` clean; remote `origin` is now the org repo and `upstream` the original. The container holds no GitHub credentials, so updates arrive the same way — a bundle, or a fetch on the Thor host — until 6.3 builds the image from the repo. `/openarm_ws/src` is a **host mount** of the Thor's `openarm/openarm_robot-code` workspace directory (verified with `docker inspect`), so the checkout survives recreating the container. Bench scripts are in the org repo's `bench/`. **Remaining:** record each port's reason (8766 presumably avoids Foxglove's 8765 — confirm); ~~retire `software/openarm/patches/`~~ **done 2026-10-22**: removed; the change is the org copy's `1f0f8f1`. | The container's `git status` is clean on `opendubs`, and liveness (rule 5) is unchanged. **Prerequisite of every Phase 1 change to upstream code.** |
| 0.6 | **Notes that disagree with the code.** Punch-list goals 5 and 7 say unbuilt; `arm-telemetry-and-viz.md` lists the RMW issue as open (fixed in `openarm-up`); `capability-backlog.md` #7, `software/teleop/README.md` and `state-machine-review.md` describe Unity-only teleop and a `TELEOP_CONTROL` state that contradicts DEC-2/DEC-4; `arm-authority.md` says the deadman is already implemented (see 1.1); `docs/openarm-setup.md` never says v1; `docs/hardware-bom.md` lists the arms as planned; `cue.py`'s gripper range disagrees with punch-list 0e; `assets/arm/README.md` gives two mesh sizes. | Each says what the code does. Public docs follow the replicator voice. |
| 0.7 | **Land the threads note's teleop content.** `notes/threads-2026-10.md` exists only on `notes/threads-and-ssik`. Fold threads D (ssik) and F (compliance) into Phase 5 here; route the rest to its own home. | Nothing this plan depends on lives only on an unmerged branch. |
| 0.8 | **CH5 visible on the Thor** — *the teleop bridge now reads `[AUTH]` itself (`authority.py`, fail-closed, `4530665`); the dashboard and ROS bridge still do not. The interim check script was in `/tmp` on the Thor and **was lost at the 2026-10-08 reboot** — install `bench/ch5_check.py` somewhere persistent until this lands.* (DEC-21; was 1.8). The StamPLC broadcasts `[AUTH] ch5=… deadman=… estop_sw=… estop_btn=… contactor=… rc_live=… rc_ok=…` about every 110 ms over UDP 5005, but **nothing on the Thor keeps it**: the dashboard parses the drive state and drops `[AUTH]`, and the StamPLC ROS bridge publishes e-stop, motion-enabled and power but not the mode. Parse it into the dashboard's `/api/stamplc` and publish it from the bridge. *Interim, verified 2026-10-07:* a raw-socket read of UDP 5005 on the Thor (`AF_PACKET`, stdlib only, no listener on the dashboard's port) shows the line; that read is rule 10's check until this lands. | `/api/stamplc` and a ROS topic carry `ch5` with its age; stale beyond ~0.5 s reads OFF. |
| 0.9 | **`openarm-up` refuses motion CH5 does not permit** (DEC-21): `activate` and `park` need MANUAL or AUTO. Every arm path — the TELEOP page included — goes through `openarm-up`, so one gate covers them. `down` from stow, `hold` and `status` are always allowed. | With CH5 OFF, `openarm-up activate right` refuses and says why, from the shell and from the tablet. |
| 0.10 | **Measure the button-to-motion time** (DEC-25) of every dashboard arm action — activate, park, hold, de-energize — split by step. Every step of `openarm-up` today is a separate `ros2` command-line call through `docker exec`, each starting a Python process and rediscovering the ROS graph; activate makes about ten. | A table of where the seconds go, per action, before anything is changed. |
| 0.11 | **Annunciate in-progress actions** (DEC-25, R13). **PARTLY DONE, 2026-10-08 (#84):** the arm buttons follow the backend's op — the pressed one reads "ACTIVATING… 12 s" until it ends, then DONE or FAILED; the others are disabled meanwhile with a line saying what is running; a refused press reads "BUSY — WAIT" with the reason; failures show the whole message. Verified against a mock arm API. **Remaining:** stream `openarm-up`'s step lines ("energizing… loading gripper…") as they happen. The backend collects `openarm-up`'s output only when it exits, so the page shows nothing until the end. Stream its progress lines to the page as they happen, with the step and elapsed time ("LEFT: energizing… loading gripper… 12 s"); a failure shows its reason on the button. | No arm action leaves the page silent for more than a second. |
| 0.12 | **A long-running arm service** (DEC-25): one process on the robot that keeps its controller-manager and action clients open, so a step costs milliseconds, not seconds. The teleop bridge already holds those connections and is the natural host; `openarm-up` and the dashboard call it. | Activate and park start moving within ~1 s of the press, measured with 0.10's method. |
| 0.13 | **The bridge's refusals reach the tablet.** Found writing the teleop docs: a refused grip (CH5 not MANUAL), a lost hand, a refused home and an unreachable target appear only in `journalctl -u opendubs-teleop` — a student gripping with CH5 OFF sees nothing happen and no reason. Surface the bridge's latest refusal per hand on the TELEOP page. **DESK WORK DONE, 2026-10-09:** the bridge reports each hand's *current* condition (not its last log line: a refused grip is logged once but holds for as long as CH5 is out of MANUAL) with its registry code, as JSON to the dashboard over localhost UDP 5011, every 0.25 s and at once on a change (`status.py`, org fork PR); the dashboard serves it at `/api/arms/teleop` with no CAN traffic, and the TELEOP page polls it every 0.4 s while the bridge runs — hand tiles, the notice with its **?**, the last cleared one for 15 s. A gripper timeout, which ends the bridge before it can report, comes from the journal. Tested: 60 fork tests (10 new, each new guard mutation-checked), a backend check of the listener, and every scene against a mock API in a browser. Fixed in passing: a held home button with no `/joint_states` logged its refusal on every tick (150/s). **Remaining:** deploy the fork commit and the dashboard, then see each message on the tablet with CH5 and the headset. | Every message under `docs/arm-dashboard.md` § Teleop messages is visible on the tablet within a second of it happening. |
| 0.14 | **Tests and CI on the arm guard path** (hygiene Q6). `openarm-up` is the one place the arm guards live — every dashboard button runs it — and neither it nor `backend/openarm.py` has a test or a CI job. Add a path-filtered CI job: ShellCheck on `software/openarm/`, a no-hardware mode for `openarm-up` that exercises its refusals against fake `docker` / `openarm-motors` output (as the motor-count parser was tested in #73), and unit tests for `openarm.py`'s refusals and error extraction. | A change that breaks a refusal fails CI, with no robot. |
| 0.15 | **Verify the CAN driver source before building it as root** (hygiene S11). `provision-openarm.sh` fetches the `peak_usb` source files by kernel tag (`v${KVER}`) and builds them into a kernel module as root, with no check of what arrived. Commit SHA-256 sums per kernel version and refuse a mismatch, or a kernel version with no recorded sums. | Provisioning refuses a tampered or unexpected file, and a new kernel needs its sums added deliberately. |
| 0.16 | **SSIK 8.1.0 and the planner: goals within 0.05 rad of a joint limit.** With 8.1.0, three of `openarm`'s kinematic-safety tests (right arm, small Cartesian moves) plan a path that comes within the tests' 0.05 rad margin of a joint limit, and overshoot a velocity limit by ~0.4%; with the fork they pass. The solutions are the same set (desk test: same mean count, 1000/1000 recovered), so the likely cause is their **order**, which the planner takes its goal from. The teleop is unaffected: it takes the solution nearest the current joints. | The planner prefers goals away from the limits whatever order SSIK returns them in, and the three tests pass. |
| 0.17 | **`openarm`'s own test suite is not green.** In the manifest's environment, 27 tests fail with the student's SSIK as well (velocity overshoot of ~0.4% in `toppra` 0.6.3's retiming, planner tests returning no path, two tests naming a config attribute that does not exist). They have never run in CI. | Each failing test is fixed, or marked with the reason it is expected to fail, and the suite runs in CI (with 0.14). |
| 0.18 | **Rebase the overlay for upstream.** The ArmGroup patch applies to `mj_manipulator` at `b5ade5d`; offering it to the lab (after its author consents, DEC-27) means rebasing it onto main, past `a156d28`'s change to `create_planner`. The same for the other two patches when the lab's main moves. | Each patch is a PR on the lab's repository, and deleted from `overlay/` when merged. |
| 0.19 | **The fingers read 0.000 in `/joint_states` until their arm is active.** Seen in A1's robot check: at the instant the hardware activates, each finger steps in one sample to its real value (left 1.2 mm, right 0.5 mm) while the gripper motor, read over CAN, does not move. So an inactive arm's gripper is drawn wrong on the tablet's arm view, and a recording that starts before activation shows a move that never happened. Likely cause: the gripper's state is not parsed until `on_activate` sets the callback mode. | The finger's reported value matches the gripper motor's in every state, active or not. |
| 0.20 | **One name for the arm's tool frame.** `hand_tcp` is the flange in the V1 URDF the IK solvers are built from and 186 mm past it in the ROS description; the teleop's targets use MuJoCo's `openarm_<side>_ee_site` (180 mm out) through `mj_manipulator`'s SSIK adapter, which is exact. Anything new — a show's "point at a named frame", a planner, a test — that hands the solver a TCP pose without the adapter would be ~18 cm off. Document `ee_site` as the shared tool frame, and route every IK call through the adapter. | New IK callers take `ee_site` poses through the adapter, and a test fails if a caller passes a raw `hand_tcp` pose to an IK module. |
| 0.21 | **One gripper calibration, on the robot.** **Measured 2026-10-12** on opendubs2 and installed as `/etc/opendubs/grippers.yaml` (`grippers.py check` passes, half-open look-test passed): left open +0.0008 / closed −0.0496, right closed −0.0008 / open +0.0489 m. The onboard PD settles 1–3 mm short of every target, and with `goal_tolerance` 0.01 a close onto a stop reports SUCCEEDED, so contact shows in the reading, not the status. What remains is the teleop half. The two grippers were zeroed in different physical states (left ~0 open / ~−0.050 closed; right ~0 closed / ~+0.040 open, measured on opendubs2), so each side needs its own mapping. The teleop carries one **committed** in `openarm/config.py` (left 0.0 / −0.044, right 0.044 / 0.0) — per-robot values in the repo, and not the measured ones — while the show runner reads `/etc/opendubs/grippers.yaml` through the Choreography lane's `grippers.py` (their 6.2). Move the teleop onto that file and drop the committed values, once the file's format is settled. Also: a GripperCommand's `max_effort` does nothing at the motor (the hardware sends the gripper a position through its onboard PD, `kp_hand` 5.0), so effort is bounded only by how far a target sits past contact. | The teleop and the runner read the same file; `openarm` holds no per-robot gripper values; `open: 0.5` looks half open on both sides from either. |
| 0.22 | **DONE 2026-10-12 (#210) — `openarm-motors` called a held motor missing.** The reply parser skipped any frame whose byte 2 was 0x33 or 0x55, meaning to skip register replies; in a status frame byte 2 is the position's low byte. On opendubs2 right J1 held at +1.13° (0x8033) read `no reply` while a passive listen showed it answering 1601 frames in 2 s, ENABLED. `openarm-up`'s 8/8 check, the dashboard summary and the show runner's gate all read this tool, so the right arm came up energized with no controller and the runner refused "arms inactive". About 1 pose in 128 per motor trips it, and holding still makes it persistent. **Right J4 "silent" on 2026-10-09 fits the same bug and is no longer evidence of a wiring fault:** the same signature (J4 `no reply`, J1–J3 and J5–J8 ENABLED under an active arm, a middle motor dropping out of a series chain), and a reseat moves the joint, which would clear it either way. Its pose while silent was not recorded, so this is consistent, not proven. **Lesson:** a motor reported missing while the motors after it in the chain answer is software until the raw bus says otherwise — listen before reseating. | A status frame at any position parses (`tests/test_motors_parse.py`, frames captured on the robot). |
| 0.23 | **The tablet's readiness rows called a half-up arm green.** `teleop.js` `paintStatus` colours "motors N enabled, F faults" by faults alone and "arms energized" green when any motor is enabled; it ignores `missing` and whether each arm's controllers run. On 2026-10-12 it showed green while the runner's gate (`missing == 0`) refused, and `openarm-up`'s own refusal ("1 of 8 motors do not answer") was not on the tablet. Show missing and per-arm controller state; red unless 16 answer with no faults and both controllers are active; an arm whose hardware is active with no controller is its own not-ready state; keep the last ACTIVATE's failure text on screen. The Operate page's ARMS tile is the Tablet lane's, same rule. | The tablet and the runner's gate agree in every state `openarm-up` can leave an arm in. |
| 0.24 | **Power saving: an idle power-down, and a re-arm fast enough to make it acceptable.** **PROPOSED 2026-10-15, waiting on the user's decision; no code until then.** (a) Measure the idle draw: pack current, 2 min still in each of: energized at stow, limp with the stack running, energized holding a raised pose (the motors' own torque readings cross-check it). DISABLE removes only the holding current; the motor drivers stay powered behind the contactor. (b) An idle timer in the keeper (A8), not the dashboard: no accepted goal, teleop off, no show, no op in flight, no lease, joints still, for a per-robot T (default 20 min, 0 = never); warn on the face and dashboard 60 s ahead with a keep-on; then limp with the stack left running. Only when the pitch joints (2, 4, 6) are within ~5° of stow, where going limp moves nothing (verified 2026-10-02); otherwise keep holding and say "park to allow power saving". No unattended auto-park: that is commanded motion without CH5. A deliberate de-energize under DEC-28, so it stays limp until re-armed. (c) Re-arm: fix the three labels that still say activation drives to zero (`backend/openarm.py`'s op text, `teleop.js`'s "MOVES TO ZERO", `openarm-up`'s header; A1 made activation hold the pose); activate both arms in parallel; one ARMS ON control; then a show or teleop start re-arms idle-limp arms itself (activation is not motion since A1). Order: labels and parallel activate; the measurement; the keeper's timer; auto re-arm (a runner hook, Choreography). | The user has decided; then each step's own criterion, e.g. re-arm from limp in seconds, and an idle power-down that never fires during a show, teleop or lease and never moves an arm. |
| 0.25 | **One file for the controllers' limits, generated, for the studio.** Agreed with Choreography 2026-10-14: `software/openarm/limits/controllers.yaml`, written by `software/openarm/limits/export.py` from the image's pinned inputs plus `image/overlay/` (`openarm_impedance_control` for each side's `joint_position_margin_rad` and `hand_box` in frame `world`; the expanded V1 `openarm_description` for `tcp` = link7 → hand_tcp and each joint's `joint_limits_rad`). `--check` runs in a path-filtered `.github/workflows/arms.yml`; `--against-robot` diffs the live parameters on the Thor. Choreography's `tcp.py` then reads it instead of its constants. After 0.21 and 0.23. | `--check` fails CI when an overlay or pin changes the values without the file; `--against-robot` is clean on opendubs2. |
| 0.26 | **The DM8009 shoulders answer late or not at all, and flag ESI (F23). OPEN; a hardware or bus question, not a parser bug.** **Before anything else:** look in the openarm-driver author's home directory on opendubs2 for their CAN dump, next to `~/torque_probe-20261023-*.csv`. **Capture (passive: listen only, nothing sent, with the user at the robot):** `candump -td -e -x` on `arm_left` and `arm_right` together, 30 s each, in three states. (1) Stack up, arms inactive, motors disabled: only the 2.2 s status poll is on the bus. (2) Arms active and holding. (3) Holding while a show or teleop moves the other arm. Record `ip -details -statistics link show` before and after each capture (state, TEC and REC, bitrate, data bitrate, sample points, drops). Per motor, read off: replies per request, reply latency, which replies carry ESI, and error frames by kind. **Hypotheses, each with what would show it:** (a) termination missing or doubled: about 60 ohms between CAN-H and CAN-L at the adapter, measured with the arms powered off; (b) the cable or connector at the shoulder, the first motors on the chain, with the left reseated on 2026-10-21: losses that follow a cable when it is swapped, or move with flexing; (c) bitrate or sample point: the adapter's nominal and data sample points against the DM8009's (CAN FD with bit-rate switch), errors in the fast data phase only, and whether classic CAN replies cleanly; (d) the DM8009's firmware: late replies while disabled, on both arms and both drivers, with no bus errors at all, point at the motor rather than the bus (compare its firmware version with the other motors'); (e) ESI as a symptom: the motor's own node going error-passive from bus errors it sees (then it tracks TEC and REC and error frames), as opposed to its replies being late. Change one variable at a time. | A recorded answer naming the cause, or the next measurement that would. Any fix (termination, cable, bitrate or sample point, firmware) re-captured clean: no ESI, under 1 % lost replies per motor in all three states. |

## Phase 1 — a session is safe to hand to someone

*Correctness of the teleop session itself. 1.1 is the most important item in the plan.*

| # | Item | Kill criterion / done when |
|---|---|---|
| 1.1 | **Stale headset data can drive the arm.** **FIXED AND ROBOT-VERIFIED (scripted), 2026-10-07 — `99f671e`.** Scripted client on opendubs2: followed 2.23°, held 0.20° on loss, **0.00° on resume with the grip held** (the bug case), 0.00° on re-engage — PASS. The real-headset half could not be judged (F10); turning off the Quest's Wi-Fi mid-grip is not physically possible, so the headset method is the Meta button, which empties the page's input sources. In upstream HEAD, `bridge.is_tracked()` (`bridge.py:269`, 0.5 s) is defined and **never called**; `poll_and_update_clutches()` (`webxr_teleop.py:219`) feeds the clutch from `get_state()`, which returns the last payload for ever. The page's 400 ms timeout only greys a card. So a headset that drops out with the grip held leaves the clutch engaged; when the stream resumes, the arm jumps toward the new pose at up to the step clamp. **CONFIRMED in the robot's copy, 2026-10-07 — and worse:** its drift also sets `ping_interval=None`, disabling the WebSocket keepalive, with a comment that `is_tracked()` "already detects a stale/dead connection". Nothing calls it, so a dead headset connection is detected at **neither** level. Then patch: untracked ⇒ disengage ⇒ HOLD; re-engage needs a grip edge on fresh data. | Tested by a **scripted client** that streams poses with grip held and then stops, and later resumes from a distant pose: the arm holds within 0.5 s of the stop and does not move on resume until a new grip press. Then once with the real headset (Wi-Fi off mid-grip). |
| 1.2 | **The speed limit we have is real** (DEC-16). Upstream's `max_cartesian_speed = 1.0` m/s is the working limit — the 5 cm/tick step clamp (7.5 m/s at 150 Hz) only bites on target jumps, which 1.1 removes — but whether the real-arm path enforces it is unmeasured. Make it a named, logged setting, and add a **demo setting** (~0.5 m/s; ISO 10218's 250 mm/s manual reduced speed is the reference point) selectable for events with crowds. | A step input from the scripted client never drives the TCP, measured from `/joint_states`, above the active setting — for both 1.0 and the demo value. |
| 1.3 | **Teleop cannot reach the head** (DEC-12, DEC-17). (a) **Cap J2 at 157°** — the measured 182° contact less `cue.py`'s 25° margin — in the arm's joint limits, mirrored left/right, as a commit on the fork (DEC-18). It costs only the 157–182° band with the elbow folded, which is the contact region; extended, the 1.2 m box already stops J2 near 140°. (b) **The hand check:** the 182° figure was measured one joint at a time, so with the arm de-energized and supported, move it by hand through combined poses (elbow up, forearm folded inward) to find whether anything other than J2 brings the arm to the head. `sim/clearance.py` can pre-screen candidates first; it is 6° optimistic, so it narrows the search and does not replace it. | (a) A teleop session driving J2 toward the head stops at 157° on both arms, with the elbow folded. (b) A recorded answer, with a person present: if no other pose reaches the head, the cap is the whole guard until 5.5; if one does, a keep-out zone for the TCP in the bridge is added to close-out. |
| 1.4 | **One slow client cannot wedge the session.** A non-draining second client filled its socket to 64 KB on 2026-09-24. Bounded send queue with drop-oldest, and a stated policy for a second client (refuse, or observe-only). | The scripted client connects as a second, non-reading client for 60 s: the first client's loop health and latency are unchanged. |
| 1.5 | **The software abort is not an e-stop.** It logs "E-Stop activated". | Renamed; nothing in the stack calls a software stop an e-stop. |
| 1.6 | **What happens across a real e-stop**, observed rather than inferred. Contactor opens mid-session: the arms fall limp; what does the bridge do, and what happens on contactor restore — does a stale target or the activate-to-zero sweep fire? Never observed. | A recorded observation, with a person present (rule 9), and a written recovery procedure. If restore can move an arm unasked, that is a Phase 1 bug. |
| 1.8 | ~~Thor-side `[AUTH]` consumer~~ **moved to 0.8** (DEC-21 — needed before routine arm work, not after close-out). | — |
| 1.9 | ~~Teleop answers to CH5~~ **DONE in the bridge, 2026-10-07 — `7fcd3f9` (F14); hands-on check pending.** **Teleop answers to CH5** (moved from Phase 3; DEC-2, DEC-3, DEC-15). Outside `MANUAL` a session cannot engage; CH5 leaving `MANUAL` ⇒ HOLD. Does **not** need the lease node (3.2) — a gate in the bridge, as a commit on the fork (DEC-18), is enough for close-out. | Flipping CH5 mid-grip holds the arm, every time, from the RC alone; re-engaging needs `MANUAL` and a fresh grip. |
| 1.10 | **A tilted reference frame cannot pass silently** (F7). WebXR fixes `local-floor` at session start; if its up is not gravity's up, every hand motion is rotated. The page checks it on entering AR and asks for a recenter beyond a few degrees. | Entering AR with a deliberately tilted frame is refused or warned on the page, and the bridge logs the measured tilt. |
| 1.7 | **Loop health cannot say "good" when it does not know.** No warning currently reads as 0 % over budget, a multi-line warning would not match, and the 60-line window can show an old one. | No data reads as *no data*; a stale reading carries its age. |

## Phase 2 — latency and rate (R6)

*The thing DEC-1 named as WebXR's weakness. Measure first; every figure so far was taken with no
headset connected.*

| # | Item | Kill criterion / done when |
|---|---|---|
| 2.1 | **A latency number, with a method.** Timestamp the pose in the browser, on receipt at the bridge, on command publish, and on the `/joint_states` sample that first reflects it. Write the acceptable figure down **before** the run. | Per-stage latency, headset connected, both arms, reported as median and p95. If the bridge-to-command stage dominates, Phase 5 is pulled forward. |
| 2.2 | **`target_hz` 250 with the viewer off.** The container runs 150 against upstream's 250; the lower rate was a workaround for the viewer cost. | < 1 % of ticks over budget for 5 minutes with a headset connected, or 150 stays and the reason is recorded. |
| 2.3 | **`jetson_clocks` policy.** It cut tick drops roughly threefold on 2026-09-24 (the CPU had been parked at its 972 MHz floor) and does not persist. | A decision — on for teleop sessions, always, or never — and the mechanism that applies it. |
| 2.4 | **Sleep overshoot.** At 250 Hz the residual overruns were `time.sleep()` waking late, not compute. Options: spin-wait the last 0.5 ms, `SCHED_FIFO` for the loop, or raise the warning threshold. | Choose by 2.2's numbers, not ahead of them. |
| 2.5 | **Controller-manager deadlines under teleop load.** 400 Hz in Docker with no real-time scheduling; two late cycles in ~8,000 at idle on 2026-09-21. | Measured during a 2.2 run. Acceptable or not is stated against the controller's own tolerance. |
| 2.6 | **Revisit the speed limit** (DEC-16) once 2.1–2.4 have made teleop work better. | A new default chosen from operator experience at the improved latency, or 1.0 m/s kept with the reason recorded. |

## Phase 3 — authority and modes (R3)

*After close-out. Specified in `arm-authority.md`; this is the build.*

| # | Item | Kill criterion / done when |
|---|---|---|
| 3.1 | ~~Thor-side `[AUTH]` consumer~~ **moved to 0.8** (DEC-15, DEC-21). | — |
| 3.2 | **The arm-authority node** (DEC-6): lease expiry, the `[AUTH]` precondition, release on abort. Absorbs 1.9's bridge gate and 0.9's `openarm-up` gate. | A lease holder that dies loses the lease within its expiry; nothing needs upstream recovery. |
| 3.3 | ~~Teleop answers to CH5~~ **moved to 1.9** (DEC-15); 3.2 later replaces the gate with the lease. | — |
| 3.4 | **One CH5 vocabulary**, owned by the choreography plan's 0.6 (`STANDBY / MANUAL / AUTO`). Note the conflict it records: `robot_state.py`'s `ENABLE` matrix forbids the arms in the middle position. | Closed there; this plan consumes it. |
| 3.5 | **The tablet says who has each arm**: mode, lease holder, source. | Readable at arm's length on the 10″ tablet. |
| 3.6 | **Report the abort-recovery gap upstream**: `abort_all()` keeps ownership, so a re-engage can neither acquire nor preempt. | Issue filed; our node does not depend on the fix. |

## Phase 4 — grippers and manual control

| # | Item | Kill criterion / done when |
|---|---|---|
| 4.1 | **Analog gripper** (DEC-10). Needs a new API through the upstream manipulator library's three gripper implementations and its ROS client, which is in a repo we do not have. Per-side calibration stays on the robot. | Same trigger, same jaw opening on both sides; no calibration value committed. |
| 4.2 | **Freedrive** (DEC-11). First question: **can the impedance controller do it** — stiffness to near zero with gravity compensation? Its hazard is unique: a stack that dies in FREE leaves near-zero torque, so the arm falls. | If the controller cannot, the design is re-scoped before any UI is built. If it can, the heartbeat (DEC-4) covers FREE. |
| 4.3 | **Stow, properly.** The page's "° from stow" is measured from zero, not from `openarm-stow.conf` — right on opendubs2, wrong for any robot whose stow is not zero. Then define what triggers **automatic stow** before long-range driving (R9). | The readout uses the stow file; the trigger is a written rule. |
| 4.4 | **Click-to-reach vs jogging** — prototype one against the other. | Per `arm-manual-control.md`. |

## Phase 5 — IK and the adapter boundary (R4)

| # | Item | Kill criterion / done when |
|---|---|---|
| 5.1 | **Build `ssik` against the v1 URDF.** The native backend solves in 0.195 ms against a 6.7 ms budget, but its only prebuilt is v2; v1 has different joint origins and axes, a −90° mount, different link names (`openarm_*_link0`, `openarm_*_hand_tcp`) and a gripper past the flange. | Agrees with the current Python IK within a stated tolerance on a stated pose set, both arms. |
| 5.2 | **Move teleop onto `ssik.teleop`.** It brings a world/tool clutch (the frame selector `arm-manual-control.md` wanted), OK / LIMITED / HELD status with reasons (better than loop health: it says *why* the arm stopped following), and 7-DOF redundancy control. | The TELEOP page shows the status reason; our local clutch and IK code is deleted. |
| 5.3 | **Write the adapter contract down** (DEC-14) — streaming, trajectory, safe stop, honoured modes — so a vendor or solver swap is one implementation. | A second implementation could be written from the document alone. |
| 5.4 | **Force-triggered compliance** (threads F), after 5.2. | Argued from the ~1–2° steady-state error the impedance controller already shows. |
| 5.5 | **The head in the collision model** (DEC-17, DEC-29: the neck and lift too). Upstream's collision shadow has no head, lift or chassis, and its teleop `safety_mode` is `allow`. Give it the head from `sim/` and turn checking on, alongside 5.2. | A teleop target that would put any link into the head is held, in any pose — and the J2 cap can then be relaxed or kept as a backstop, by decision. |

## Phase A — the arms behave like the base (DEC-24)

*A1 is the prerequisite for everything after it: until activation stops moving the arm, activating at power-on is unattended motion.*

*ADOPTED 2026-10-09 (DEC-28): [arm-authority.md § Amendment, 2026-10-09](design/arm-authority.md#amendment-2026-10-09--adopted-self-healing-arms-motion-gated-like-the-base-leases) — self-healing to HOLD, motion gated by CH5 plus presence, ownership as leases. It adds A7–A10 below and orders the phase: **1** A1 + A7, **started 2026-10-09** · **2** A2, A3, A8 (the keeper; A9 only if Q10 says so) · **3** A10 (leases) · **4** A4.*

| # | Item | Kill criterion / done when |
|---|---|---|
| A1 | **VERIFIED ON THE ROBOT 2026-10-09 (opendubs2, user present).** Activating both arms with left J5 at −42.0° and J3 at +20.5° by hand: the largest move of any of the 14 arm joints in `/joint_states` (~390 Hz, 23,858 messages) was **0.043°**; left J5 0.017°, J3 0.000°; the hardware's own log said "holding the measured pose", 0.00° / 0.02°; the gripper motors over CAN read the same before and after (+1.67°, −0.64°). Repeated during A7's test: the left pose identical within 0.02°. `colcon build --packages-select openarm_hardware` on the robot: rc 0. (`/joint_states` shows a one-sample finger step at activation — the finger reads 0.000 until the hardware is active — a reporting artifact, not motion; 0.19.) **Activation that holds where the arm is.** Upstream's hardware interface (Enactic `openarm_ros2`) on activate enables every motor, steps to 0 rad at production gains, ramps both arms to zero over ~2 s and snaps the grippers. Change it to command each joint's **measured** position, grippers included. Carried as a copy in the org, like `openarm` (DEC-18) — check the container's checkout for drift first. **Built** as `software/openarm/image/overlay/openarm_ros2/0001-activation-holds-measured-pose.patch` against `c15982d` (what opendubs2 runs): two reads a refresh apart, refused with the motors still disabled unless every motor answered, none is in error and the reads agree within ~1°; then the pose is held while the stiffness ramps from zero over 0.5 s; `pos_commands_` is seeded with it, because `write()` would otherwise command zero before a controller writes. The impedance controller already seeds its target from the measured state. Checks and ramp: `activation_hold.hpp`, 15 unit tests without ROS. **Not yet compiled against ROS** — the robot's (or the non-robot Thor's) colcon build is the first. | Activating an arm left at a non-zero pose (e.g. a wrist 40° off) moves no joint more than 0.5°, both arms, grippers included. |
| A2 | **Power loss and return.** **PARTLY DONE, 2026-10-08 (#84):** one press of ACTIVATE now recovers an arm after an e-stop — it recognises "all motors answering, none enabled, under an arm the stack thinks is active", resets that arm and activates it; verified on opendubs2 after a real e-stop. **Remaining:** recovery with no press at all, when power returns. The arms are on the contactor-switched drive bus, so an e-stop removes their power. Establish what the hardware interface does when motor power goes and when it returns; then make the return re-activate **automatically and motion-free**. | E-stop, restore: the arms are energized and holding with no command from anyone and no motion. Observed with a person present. |
| A3 | **Bring-up at boot.** A unit chains CAN links → stack → motion-free activation (A1) after power-on. PR #59's activate-starts-the-stack is the manual-path version of the same idea. | Power-on to "both arms holding" with no human action, ten boots in a row. |
| A4 | **Teleop bridge always running** (supersedes DEC-15's tablet START). Motion stays gated by CH5 MANUAL and the clutch (1.9, DEC-4). | The bridge comes up at boot; a grip in OFF is refused; a grip in MANUAL moves. |
| A5 | **Holding cost over a day.** Arms energized and idle for a working day: rotor temperature and current per arm. | Logged numbers; a decision on whether long idle periods should drop to a lower-gain hold. |
| A6 | **The dashboard shows state, not bring-up.** Per arm: energized / holding / commanded-by, CH5 mode, faults. PARK, HOLD, DE-ENERGIZE move to a maintenance section with their purpose stated. | An operator never needs a bring-up button in normal use. |
| A7 | **VERIFIED ON THE ROBOT 2026-10-09 (phase 1) — `openarm-up activate` restarts a link that is not `ERROR-ACTIVE`** before starting, when the contactor is closed. Seen 2026-10-09: `arm_left` BUS-OFF after an e-stop and loose connectors; only a shell `systemctl restart openarm-can@…` cleared it. Ships with A1 (phase 1). Built: a link that is up but not `ERROR-ACTIVE` gets one `systemctl restart` per ACTIVATE, on both the start path and the stack-running path; one that still won't come back stops with the fix named (power, contactor, connectors). `software/openarm/tests/test_heal_links.sh`: 4 cases off the robot, mutation-checked. **Robot check, opendubs2, 2026-10-09:** with the arms down and `arm_left` set administratively down ("NOT READY (state STOPPED)"), ACTIVATE L on the tablet finished rc 0 in 27.6 s with no shell — the log reads "STOPPED -- restarting the link (motion-free)", then `ERROR-ACTIVE`, the stack start, 8/8 enabled — and with A1 installed the left arm's pose was unchanged within 0.02° (J5 at −42°). | With a link forced to BUS-OFF (`ip link set … down`, or a connector pulled and reseated), ACTIVATE succeeds with no shell. |
| A8 | **APPROVED (phase 2) — the keeper**: one long-running service (0.12) reconciling each arm every 0.5 s to `HOLD`, motion-free: restart a bus-off link, restart a dead stack, activate with A1; `FAULT` naming its one action for a latched motor fault, a missing motor, or repeated failure. Never acts with the contactor open. | E-stop, restore: both arms holding again with no human action and **no joint moving more than 0.5°**, ten cycles in a row, sampled from `/joint_states`, a person watching. |
| A9 | **OPEN (Q10) — the maintenance lock**: a tablet toggle that keeps both arms `OFF` (no self-healing) while someone works on them; survives power cycles. | With the lock set, an e-stop/restore leaves the arms limp; releasing it heals them to `HOLD`. |
| A10 | **APPROVED (phase 3) — leases**: our wrapper around `OwnershipRegistry` with expiry and the `[AUTH]` precondition, the only path to `acquire`/`release`; teleop, the show runner, `park` and homing go through it; tablet RELEASE / TAKE OVER per arm. Expiry, release and CH5 changes go to `HOLD` at the measured pose. | GAZE-style motion check on the robot: ownership never flaps while renewed; after expiry every joint stays within 0.5° for the whole wait; a second writer is refused naming the holder. |

## Phase M — the headset on the robot (DEC-22)

*Experiments first; nothing is mounted until M1 passes.*

| # | Item | Kill criterion / done when |
|---|---|---|
| M1 | **Can a stationary headset track the controllers?** Headset on a tripod or the robot's back, rear-facing, kept awake (developer-mode proximity override), session started remotely. Operator behind it at 0.5 / 1 / 1.5 / 2 m. Log dropouts per minute and pose noise with head-relative poses (the page sends the head pose since `5ffb96a`). | Write the acceptable dropout rate and noise **before** the run. If no distance meets them, DEC-22 is dropped. |
| M2 | **Head-relative mapping in the bridge**: controller pose in the headset's frame × a fixed mount calibration → the arms' world frame, ignoring the session origin. One-time calibration procedure. | The same hand motion produces the same arm motion across sessions started with the headset rotated differently on the bench. |
| M3 | **Unattended start.** WebXR needs a user gesture to enter a session: try an adb-driven tap (Wi-Fi or USB). If that is not reliable across reboots and OS updates, a native app (launched by adb at boot) replaces the page — the parked Unity work (P1) becomes relevant. | Robot power-on to tracking-ready with no hands on the headset, ten times in a row. |
| M4 | **USB tether to the Thor** instead of Wi-Fi (`adb reverse` for 8444/8766). | Dropouts (F10) and latency compared against Wi-Fi with the same bench script. |
| M5 | **The mount**: rigid with the arm bases, out of the arms' sweep, USB-C power, heat over an hour. | Calibration from M2 holds after an hour of driving; headset temperature logged. |

## Phase 6 — documentation and reproducibility (R1, R2)

| # | Item | Done when |
|---|---|---|
| 6.1 | ~~A public teleop page~~ **DONE, 2026-10-08** — `docs/teleop-setup.md` (DEC-26). **A public teleop page**: network, certificate (0.3), Quest Browser steps, control mapping (grip = clutch, trigger = gripper), what the tablet shows, troubleshooting (silent WSS refusal, stale arm view, loop health). | An outside replicator gets to a live session from it. |
| 6.2 | ~~Finish the bring-up doc~~ **DONE for the tablet, 2026-10-08** — `docs/arm-dashboard.md`: every button, the daily sequences, and every message under a stable name (registry codes such as `ARM_OP_RUNNING`, `ARM_POWER_RESTORED`, `ARM_TELEOP_GRIP_REFUSED_MODE`, anchored as the code lower-cased) for the troubleshooting registry, whose `docs/reference/registry/arms.yaml` this lane owns. **Finish the bring-up doc** — v1 stated, the daily sequence (up → activate → teleop → park → down), and the hazards of rule 6. | Matches the tablet's buttons one to one. |
| 6.3 | **A reproducible container image** — **DESK WORK DONE, 2026-10-08:** design in [`design/arm-image.md`](design/arm-image.md); `software/openarm/image/` has the Dockerfile, `build.sh` (refuses any unpinned input), `capture-pins.sh` (records a robot's commits read-only, and refuses uncommitted changes), `run.sh` and the tracked FastDDS profile. Base settled with the Thor stack lane: a pinned `ros:jazzy-ros-base` (`ROS_BASE_IMAGE` in its `software/stack/versions.env`), not the Isaac base, so the JetPack line does not matter. **DEC-27's manifest filled, 2026-10-09** (`arm-image.md` § The manifest, filled): every repository pinned by full commit at its maintainer, our workspace root with a committed `uv.lock`, the student's library changes as an overlay that reproduces the forks file for file, SSIK non-editable from its tag (native on aarch64), `pins.env` filled, `capture-pins.sh` now compares a robot with the manifest; desk-tested from tarballs on the Mac. **Corrected from opendubs2's capture and backup, 2026-10-10:** the manifest rebuilds the robot's arm source tree file for file (11 of 14 identical; the other three differ only by the `openarm` update, the A1 patch, and one unused robot-only launch file); the lock is at the robot's versions (135 of 136; SSIK the one change); `ros2controlcli` added. **Remaining:** build and test on the non-robot Thor (never opendubs2), the `vcan` test for running unprivileged, and Q11.: the org fork pinned (DEC-18), the other upstream clones pinned, gripper-controller config included. Salvage `feat/openarm-integration` with its author (DEC-19), close it, retire the sibling checkout. | A second robot builds the image from the repo; no unmerged branch carries arm work `main` lacks. |

---

## On-robot findings, 2026-10-07

Raised at the robot, with the project team present. Each points at the item that owns it.

| # | Finding | State | Item |
|---|---|---|---|
| F1 | **A bench test was about to activate the arms with CH5 OFF**, and nothing would have stopped it: no part of the Thor keeps `[AUTH]`. | Rule 10 + DEC-21 adopted; `bench/ch5_check.py` (org repo) is the interim check | 0.8, 0.9, 1.9 |
| F2 | **The dropout fix holds on the robot** (scripted). | done | 1.1 |
| F3 | **The arm keeps moving after the clutch is released** — it finishes to the last target. | decision | Q6 |
| F4 | **From the zero/stow pose, forward and up are "unreachable"**: the arm is straight with the elbow (J4, 0–140°) on its stop. Only backward worked. Teleop should start from a **ready pose** with the elbow bent, not from stow. | open | 4.3 |
| F5 | **"The wrist feels mirrored" is the world-frame clutch, not a sign error.** Quest pitch measured receive-only and correct (level ≈ +46°, tipped down ≈ +0.5°, tipped up ≈ +74°, unchanged by the bridge's axis mapping); a scripted tip-down tilted the hanging hand backward about a fixed fingertip, as predicted. | decision | Q7 |
| F6 | **J7 is a bending joint on V1** (axis y; J6 axis x — a two-axis wrist). An earlier session's "J3/J5/J7 are roll joints" is wrong for this arm — V1/V2 again (rule 2). | corrected | — |
| F7 | **The "keep-out in front" was the IK finding no solution**, not a configured zone: the 1.2 m box never rejected a point (the controller validates each and logs `Rejected:`), and collision checking runs in `ALLOW` and never fired. After the headset was restarted — its window had been tilted — **zero unreachable events** in a full session. Likely a tilted WebXR reference frame at session start rotating every hand motion into unreachable poses. One good session against one bad; `470ff3c` now logs the cause of every unreachable event, so a recurrence explains itself. | instrumented; reference-frame check open | 1.10 |
| F8 | **The trigger moved a gripper with that hand's clutch released** (both sides). Gated on the clutch in `2c18fef`; host-tested (the two cases fail without it), **not yet tested on the robot**. | fixed, robot test pending | DEC-4 |
| F9 | **`systemctl stop opendubs-teleop` returns before the bridge has exited** — the unit wraps `docker exec`, so the process inside lives on through its cleanup, unlogged. A park started ~2 s later may have overlapped it. `openarm-up park` must refuse while a bridge runs, and the unit's stop must wait for the process to be gone. | open | 0.2, 0.9 |
| F10 | **The Quest's stream drops out for > 0.5 s, repeatedly**, in the first session (left side ~8 times in 26 s, unused). Latency felt much better after the headset restart; "some lagging movement" remains. INFO logs are hidden, so re-arm events cannot be seen in the journal. | open | Phase 2, 1.7 |
| F11 | ~~The robot's `openarm-up` predates the gripper-controller fix~~ **FIXED, 2026-10-07** — installed, gripper controllers verified (0.1). Default park is still 4 s, too fast for large sweeps (122° of elbow); 10 s was used. | park speed open | 0.1 |
| F12 | **The arm's model was never synced to the real arm.** On hardware the arm object reads a MuJoCo shadow that only commands move, starting at zero on every bridge start — measured 35.2 deg (right J4) off at startup. Teleop took the grip-time pose, IK seed and speed clamps from it, so the first grip after a restart drove the real arm toward the model, and the IK solved from a straight hanging arm: **the likely real cause of "resisting forward"**, and of A reporting "at stow" with the arm raised. Fixed in `aa79db1` (sync at start, at grip, at homing, after stops, 10 Hz idle); verified 35.2 → 0.0 deg at startup with no arm motion. Hands-on retest pending. | fixed, retest pending | 1.1, 4.3 |
| F13 | **The homing first built moved each joint independently** (bent path, confusing next to `openarm-up park`); now one straight joint-space line, all joints arriving together (`5ffb96a`). | fixed, retest pending | DEC-23 |
| F14 | **The arms moved under teleop with CH5 in OFF** — the bridge read CH5 but only homing used it. Gated in `7fcd3f9`: no grip engages outside MANUAL, leaving MANUAL mid-grip stops the arm where it is and needs a fresh grip, the reader fails closed. 50 host tests; with the gate removed the OFF/AUTO and mid-grip cases fail. **Hands-on check pending** (grip in OFF must log `grip refused`). | fixed, robot check pending | 1.9 |
| F15 | **The tablet showed "no joint data" in OFF and live data in MANUAL.** The robot side is proven ungated: with CH5 OFF on the wire, `/joint_states` ran at 400 Hz at the source and 41 messages / 4 s through both rosbridge paths (direct :9090 and the dashboard's HTTPS `/rosbridge` proxy). Nothing in the page or the proxy reads the mode. The page drops joint messages until its arm view has loaded, and its rosbridge path changed today (HTTPS proxy, not yet on `main`), so a stale page or a dropped connection is the leading suspect — **unproven**. The desktop browser pane could not stand in for the tablet (its `ws://:9090` fails though the same handshake succeeds from the shell; the HTTPS page needs the self-signed cert accepted). | open | 0.4 |
| F16 | **Power loss left the arm stack "active" over disabled motors** (2026-10-08). After a Thor reboot and a later activation, an e-stop dropped the contactor; the motors came back DISABLED, the arm stack still reported both arms and controllers active, and every ACTIVATE from the dashboard failed. Which e-stop did it is not established (F17). Recovery was manual: `down`, then ACTIVATE. **A2 is not hypothetical.** | **FIXED for the press, 2026-10-08:** one ACTIVATE recovers (F19, #84); automatic recovery open | A2 |
| F17 | **The dashboard's supervisor fires brief software e-stops** (`E-STOP ASSERT source=STALE TELEMETRY`) — on 2026-10-08 at 11:32:27 (held **7 s**), 12:19, 12:36 and 12:56 (each released within a second), around dashboard restarts; **not every restart fires one** (none for four deploys between 12:58 and 13:11). Which event disabled the motors in F16 is **not established**: the 12:56 one fired with both arms active and left all 16 motors ENABLED, so a sub-second e-stop may not drop them; the 7 s one at 11:32 is the likelier cause. A deploy restart at 13:20:24 fired another sub-second e-stop with both arms active, and again all 16 motors stayed ENABLED. Whether restarting a UI process should be able to drop arm power at all is a design question. | decision; cause to confirm | Q8, A2 |
| F18 | **ACTIVATE's failure message was wrong and truncated.** It blamed CAN wiring for motors that were answering, and the dashboard showed only its last line ("is last in the chain…"). Now `activate` reads the motors once and names the case and its fix — answering but disabled after a power loss (DE-ENERGIZE, then ACTIVATE), silent (e-stop, contactor, then which ids), faulted (power-cycle with the e-stop) — the dashboard shows the whole message, and `down` no longer refuses an arm with no motor energized, since it is already limp. | fixed (#73), then **superseded by F19** — its "DE-ENERGIZE, then ACTIVATE" advice is what left the operator unsure what to de-energize | 0.11 |
| F19 | **After a real e-stop (2026-10-08, a power-rail fix), the recovery advice failed.** The message said "DE-ENERGIZE, then ACTIVATE"; the operator could not tell what to de-energize, and DE-ENERGIZE needs a second, confirming tap ("CONFIRM DROP") that nothing mentioned — the dashboard log shows three ACTIVATE requests and no de-energize ever reached the robot. **Fixed in #84:** ACTIVATE resets an arm whose motors all answer but none is enabled, then activates it — **verified on the robot**: one press each recovered both arms, the right in 27 s ("power was lost and restored… resetting this arm" → 8/8 enabled → both controllers active). Every remaining fallback names the exact buttons. | fixed, robot-verified | A2, 0.1 |
| F20 | **Arm buttons hid what was running and swallowed refusals.** The shared confirm button discarded the server's reply and restored its label after 1.2 s, so a 27 s ACTIVATE looked finished, and ACTIVATE R pressed while ACTIVATE L ran was refused (409) without any sign — it had to be pressed again. **Fixed in #84** (0.11). | fixed; tablet check pending | 0.11 |
| F21 | **Arm actions are slow** — a successful ACTIVATE took 27 s; failing ones took 123–144 s before reporting. | open | 0.10, 0.12 |
| F22 | **The first measured arm dynamics** (2026-10-08, the choreography speed test, opendubs2's right arm; log `/var/log/opendubs-runner/speed-test-20261008-161349.jsonl`). One joint at a time, ±20° about J2 30 / J4 60, on the show path (FollowJointTrajectory). Steady speeds passed / failed, in deg/s: J1 60/120, J2 60/120 (off the path), J3 180/240 (252 measured, over 80% of its 312 trip), J4 120/180, J5–J7 120/180 (5–8° behind). **Lag 40–75 ms throughout; torque under 60% of each joint's limit everywhere**, so speed is limited by tracking, not torque. **Coming out of a reversal the joints overrun the commanded speed by 1.5–1.6×** (J2 120 → 193). Nothing in the arm stack clamps velocity; only trips stop it (velocity, torque, wrench; the tip-speed trip is off). For teleop: the lag is a floor under Phase 2's latency budget, and the overrun argues for blended corners there too. The show caps set from this are the choreography plan's (#90); the left arm is assumed to mirror the right until it gets its own run. | measured | Phase 2, 1.2 |
| F23 | **The DM8009 shoulders (J1 and J2) answer late or not at all, and carry ESI (error state indicator, error-passive) in their replies.** Seen on BOTH arms of opendubs2, while disabled (the openarm-driver author, 2026-10-23, personalrobotics/openarm-driver 4ecfa83, which added per-joint reply-loss diagnostics). Seen before and set aside: on 2026-10-21, a passive listen with the arms active lost 20 % of left J1's replies and 9 % of left J2's, about 0 on every other motor, with `arm_left` ERROR-PASSIVE. The one-shot status reads behind "left J1, J2 no reply" were made robust by asking three times (#465), which hid the symptom without explaining it. With the ROS driver, left J1 and J2's status replies also appear to be ignored. The arms activate and hold, because the controller asks 400 times a second, but a marginal bus on the first motors of the chain is a reliability risk. **2026-10-27, a passive capture under the gafro service:** the right arm was enabled and driven at 250 Hz, with every command answered (median latency 0.44–0.54 ms, max 0.71 ms), no ESI on any frame, and `arm_right` ERROR-ACTIVE (lifetime: error-warn 5, error-pass 84). `arm_left` was BUS-OFF, NO-CARRIER, `restart-ms 0` (lifetime: error-pass 285, bus-off 1), with nothing commanding it. The disabled-state symptom could not be seen: the right arm was enabled and the left link was down. So far it points at the left bus rather than the DM8009s as such; the disabled-state capture is still to do. **2026-10-27, the disabled-state capture under OUR stack** (both arms inactive, 30 s of `candump -L` with the error mask on both buses, and `openarm-motors summary` every 0.5 s: 12,070 refresh queries per motor):
- `arm_right` is clean: 12,070 replies from every motor, no ESI, no error frames, median latency 0.17–0.44 ms, max under 1 ms.
- `arm_left`:
  - J1 lost 37.6% of its replies and J2 26.5%; 62% of the replies they did send carry ESI. J1's latency has a tail (p99 2.2 ms, 118 replies over 2 ms), which looks like the motor retransmitting.
  - J3 lost 1.3% with no ESI, J4 lost 5 replies, and J5–J8 are clean.
  - The loss is steady across all 30 s in 2 s bins, not bursty.
  - The host link cycled ERROR-ACTIVE, WARNING and PASSIVE (19 controller-state error frames; error-pass counter 286 to 291).
- So the symptom reported under the gafro driver also appears under ours.
- **Termination, measured by hand:** each arm's harness reads 116 Ω, pin 7 to pin 2, unplugged from the adapter. That one terminator is a jumper at the host end, and nothing sits past the gripper. That is wrong on both arms, and it is to be corrected as the next single change (one 120 Ω at each end). It cannot explain the left alone, since the right is built the same way.
- **What the pattern rules out:** J4–J8 on the same left bus reply cleanly through the same adapter channel, trunk and shoulder connectors. So the adapter, the trunk and the bus line through J1 and J2 are fine, and a cable swap at the adapter would tell us nothing. The right arm's DM8009s are clean, so the model is not the cause.
- **What is left:** the left J1 and J2 nodes themselves (their CAN transceivers, or the CAN pair or supply in their XT30(2+2) power-and-CAN connectors) or their firmware.
- **No motor-side terminator exists to check:** the Damiao register map (openarm_can's `RID`) has no termination register, and the DM-J4310 manual describes none. The register map does carry `hw_ver`, `sw_ver` and `sub_ver`, which are read-only to compare left J1/J2 against right.

**Later on 2026-10-27, the fault follows the two left DM8009 motors:**
- **Moving left J2 to another position on the shoulder distribution PCB** (the board carrying J1–J3 on a common bus, power and CAN to each motor's lead) changed nothing: J1 lost 40%, J2 35%.
- **Swapping the J1 and J3 positions** left the loss with the J1 motor: 42% lost and 63% ESI in J3's old socket, while J3 lost 1.0% in J1's.
- **A read-only register read** (0x7FF, 0x33) of J1 and J2 on both arms found all four identical: `hw_ver` "V003", `sw_ver` "6417", `sub_ver` "4" (OpenArm's tested `APP_DM8009(V3)_V6417_04`), `can_br` 9 (5M) and `TIMEOUT` 0.

So it is not the board, the firmware or the bit-rate setting. It is the left J1 and J2 units, or each one's own lead. J3's lead does not fit J1 or J2, so the split was made by swapping the J1 leads between the arms instead. Reseating J1 and J2 changed nothing (40% and 35% lost).

**It is the left J1 motor, which disturbs the bus for J2:**
- **The left J1 motor on the right arm's known-good J1 lead:** the left J1 lost 97.5% and J2 98%.
- **The left J1 detached** (the leads back in place, after an e-stop): the whole left bus is clean, J2 included, with 0 lost, no ESI and no error frames, and the link ERROR-ACTIVE throughout. The right arm is clean, all 8 motors.

So J2 was a victim, not a second fault. **Fix:** replace the left J1 DM8009. Until then the left arm cannot run, because a joint is never excluded (`arm-degraded-mode.md`). | open | 0.26 |

## Phase E — end-effector configurations (DECIDE 46, 2026-11-20)

The end-effector configurator composes each arm's wrist from modules. It writes the arm's URDF macro, MJCF body
tree, payload, parts list and hashes. The ElectroClaude board geometry lane owns the composer, the `[stack]` table
and the generic modules. The 2CAN firmware lane owns the arm file's format (`arm-can-node`,
`docs/arm-description.md`). This lane owns the OpenDubs side:

- E1. One arm file per arm sits under `robots/<robot>/`, beside `robot.yaml`, for example
  `robots/opendubs2/openarm-v1-left.toml` (owner's decision 61y, 2026-11-20).
- E2. OpenDubs' own modules sit under `hardware/end-effector/modules/`: the calibration paddle and the tag plate
  (E5). An arm file names this folder as `opendubs:hardware/end-effector/modules`.
- E3. This lane takes the composer's outputs into `description/`, the twin and the payload limit, with the
  input-hash check.
- E4. Phase 1 (OpenArm V1 1A, 1B and 1C, with and without the paddle) starts when the owner's Fusion STEP exports
  and the board geometry lane's first real modules arrive.
- E5. `tag_plate_50` is the 50 mm tag plate on Santa's left wrist for O Christmas Tree (owner's decision 232,
  2026-12-11). Version 1 is a stand-in. The owner's Fusion drawing replaces its boxes, tag frame and mass. The
  plate clamps round J8's body, so it takes the `cam_mount` slot: the arm file says `[stack].cam = "tag_plate_50"`.
  The composer accepts an add-on with no wires there from ElectroClaude `ba68838` on, so arm files pin that
  commit or later. A slot holds one module, so Santa's left arm carries no wrist camera while it wears the plate.
  The board geometry lane composed the stand-in on both arms, and it lands on the slot as a clamp round the ø57
  body. One piece is missing: the arm interface module this lane writes for E1 offers `slots.cam_mount` with
  `type = "dm4310_body_57"` at J8's clamp position.

**The tool frames disagree, and the composer settles it.** `description/openarm/urdf/v1.urdf` puts
`openarm_left_hand_tcp_joint` at link7 with no offset. The MJCFs (`gafro/openarm_bimanual.xml`,
`mjcf/openarm_bimanual_decorated.xml`) put `hand_tcp` 0.08 m out in the hand body, about 180 mm from link7.
`software/choreo/tcp.py` uses 186 mm (`TCP_EXT_M`). Nobody changes these by hand. The composer writes `tool_point`
and `hand_tcp` (link7 plus 186 mm) as separate frames, and E3 replaces all three.

## Phase S — shows with another robot

- S1. **Spot's grip signal** (owner's decision 231, 2026-12-11). In O Christmas Tree, Santa's left gripper holds
  the candy cane and opens only after Spot reports that it holds the cane. Spot's player POSTs its grip message
  (Spot lane's spec, `notes/design/spot-guided-grasp.md`) to `/api/choreo/signal/spot_grip` every 0.1 s until it
  gets a 2xx. `backend/spot_signal.py` accepts it only from `OPENDUBS_SPOT_ADDR` (in `/etc/opendubs/robot.env`,
  10.42.2.30 once decision 233 is approved). It counts a message only with `"holding": true`, and it counts
  Spot's resends of one show and task once. It moves nothing.
- S1a. The Choreography lane's waiting cue notes `seq` when its window opens, so a grip sent before then
  does not count. The cue opens the hand on a higher `seq` while its show clock is at or before the message's
  `confirm_by_s`. The show file sets the window and that one deadline for both robots, and the owner's decision
  234 may move them. Nothing in the Arms code names a bar.
- S1b. **Closing handshake, in two reports.** A 2xx only says the dashboard heard Spot. When the open goal
  reaches open (status 4 with `reached_goal`), the runner POSTs `/opened` with that `seq`. The open fingers still
  surround the shaft (S3), so Spot only keeps holding on `opened_seq`. Without it by `confirm_by_s` plus Santa's
  open time, Spot lets go and backs away before the lift starts, and Santa lifts the cane in its closed hand.
  When the lift is done and the arm is within 3 degrees of the routine's pose, the runner POSTs `/free`, which
  the dashboard accepts only for the grip the hand opened for. Spot carries the cane away only on `free_seq`.
  Without it by its later deadline, Spot lets go, and the cane stays in Santa's open hand or falls. The two
  robots never pull on the cane together, and a dashboard restart in the window can only keep the hand closed.
- S2. **The cane's grip.** Before the first bench session, this lane checks that the gripper's 5.0 effort holds
  the 18 mm shaft against Spot's pull. It also measures how long the open goal takes to succeed from holding the
  shaft. ENCORE sets the gap from `confirm_by_s` to `end_s` from that figure, and uses 1.0 s until then. The
  first bench step moves Santa's arm, so it needs the owner's word in this lane's chat.
- S3. **The lift-off.** Santa lets go by opening and then backing 69 mm out along its approach, from ENCORE's
  HAND pose to LIFT_OFF. The open fingers still surround the shaft until that lift ends. Both poses sit inside
  the left arm's limits with the 5 degree margin, and the hand turns 6.6 degrees between them (forward
  kinematics on `description/openarm/urdf/v1.urdf`, hand_tcp at link7 plus 186 mm). A joint-linear move between
  the two poses strays up to 14 mm along the finger axis. Fully open fingers (44 mm of travel each, from the URDF) leave about 35 mm on each side of
  the 18 mm shaft, so the lift needs a full open (`do: open`) first. A keyframe MID at the Cartesian midpoint,
  {j1 83.6, j2 21.8, j3 −67.5, j4 38.2, j5 −55.1, j6 −32.1, j7 84.7} in the show's outward sense, cuts the
  drift to 5.6 mm, 5.1 mm of it along the finger axis. MID is inside the limits with the margin, and its time is
  halfway through the lift.
- S4. **The show's end pose.** With no signal, Santa keeps the cane to the end of the show. At rest the level cane
  comes within 4 mm of the chassis, so the tree ends with the left arm at rest plus j7 −45°, which gives 75 mm
  (this lane's decision, 2026-12-11). The next motion of the left arm turns J7 back toward rest, so the operator
  takes the cane out of Santa's hand before the left arm moves again: before PARK, another show or a routine.

## Stub register

Everything that pretends, so nothing is forgotten at robot time.

| Stub | Where | Replaced by |
|---|---|---|
| `[AUTH]` broadcast with no consumer | StamPLC firmware | 3.1 |
| Loop health reads 0 % when it has no data | `backend/openarm.py` | 1.7 |
| Hand-tracking dots never updated | `index.html` `tpHandL` / `tpHandR` | remove, or 5.2 |
| "° from stow" measured from zero | `frontend/teleop.js` | 4.3 |
| Teach's fake joint source | choreography composer | choreography 6.3, after 0.4 |
| `ssik` prebuilt pinned for v2 | `feat/openarm-integration`, sibling checkout | 5.1 |
| The tag plate's boxes, tag frame and mass | `hardware/end-effector/modules/tag_plate_50` | the owner's Fusion drawing (E5) |
| Spot's grip signal has no reader | `backend/spot_signal.py` | Choreography's waiting cue (S1) |

## Parked

Recorded so they stop recurring as surprises, and not being worked on.

- **P1 — The Unity / ros-sharp Quest app.** A later nice-to-have. State as found: a Unity Version
  Control workspace, not git (its two scripts are mirrored in `software/teleop/unity/`); five
  `/quest/*` topics reached rosbridge at ~50 Hz in editor Play mode on 2026-06-12 with zero poses;
  an APK was built and installed but never connected; it publishes input only and receives
  nothing; its rosbridge URL is hard-coded to a retired address. Revisit only with a reason WebXR
  cannot meet.
- **P2 — Arm-vendor portability** (xArm 5 or YAM on robot 1). Its own conversation; 5.3 is the
  hook.
- **P3 — Data recording** (rosbag, LeRobot). Nothing exists. Add when a policy or a study needs it.
- **P4 — Quest teleop into Isaac Sim** for data collection.
- **P5 — A full-body planner.** The arms are planned alone today; the lift cannot be reached by
  them.
- **P6 — Physical freedrive buttons**, on the arm or the robot. On-screen first (DEC-11).
- **P7 — Robot security.** LAN and Wi-Fi first, Thor login second; one parked discussion, shared
  with the choreography plan.
