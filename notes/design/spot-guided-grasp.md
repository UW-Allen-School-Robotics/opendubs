# Spot's guided grasp: taking a prop from OpenDubs' hand inside a show

In O Christmas Tree, Santa (OpenDubs) holds a candy cane out in its left hand, and Spot takes it in its
jaw on the beat. Spot's walking leaves it a few centimetres off its mark, and Santa's arm has its own
error, so a fixed arm move would miss the shaft. Spot steers the last part of its reach by sight. This
note covers the player's side: `software/spot/grasp.py`, `tags.py` and `grip_signal.py`. It runs on the
fake Spot (`fake_grasp.py`) and has not yet run on Spot.

## How a grasp runs

A plan carries `tasks` beside its `commands`. A grasp task owns Spot's arm and jaw from `start_s` to
`end_s`. The plan has no command points in that span, so Spot stands still through it. The player runs
the task at `start_s`:

1. Spot's body cameras find the **base tag** on OpenDubs' base. The task says where Spot's wrist must be
   at the grasp, relative to that tag.
2. The wrist goes to a pre-grasp point `approach_m` behind the grasp, with the jaw open.
3. The hand camera reads the **wrist tag** at Santa's wrist, which says where the cane really is. The
   player refuses a correction over 8 cm or 20°.
4. The wrist slides onto the shaft and arrives at `close_s`. The jaw closes.
5. Spot's own sensing confirms the grip: `is_gripper_holding_item`, and the jaw left open by the shaft's
   width. The player pushes the confirmation to OpenDubs. Spot holds still until the dashboard reports
   Santa's hand open, then carries the cane from `end_s`.

Any step that fails opens the jaw and backs the wrist away along its approach, and Santa keeps the cane.
So does a confirmation that OpenDubs has not acknowledged by `confirm_by_s`, or Santa's hand not
reported open by `confirm_by_s` + `santa_open_s`, or not reported clear of the shaft by `end_s` less
the retreat. Santa's routine lifts its hand off the shaft after the open deadline, whether the hand
opened or not. So Spot must have let go and backed away before the lift starts.
The retreat takes 1.0 s. The jaw opens fully in 0.4 s, so a half-open jaw can't drag the shaft. Then
the wrist backs 0.15 m away in 0.6 s, and the jaw closes, so a cane that Santa still holds and lifts
passes clear of Spot's fingers.

After a task, the player sends the next window only once the task returns at `end_s`. It drops every arm
point less than 0.3 s ahead, so the plan's point at `end_s` never reaches Spot. Spot's arm then moves
from wherever the task left it to the plan's next point. The show carries on either way. A plan with tasks plays only when the player has `--grasp`, which takes the owner's word at Spot.

On the fake Spot, the cane sits 3.6 cm and 6° from where Santa's joint angles put it. The base tag alone
would miss, and the wrist tag's correction lands the jaw within 3 mm.

## The task, as ENCORE writes it

Times are seconds on the show's clock, as the plan's commands have them. Poses are
`{"xyz": [x, y, z], "quat": [w, x, y, z]}`.

```json
{"kind": "grasp", "id": "candy_cane_1",
 "start_s": 81.41, "close_s": 84.776, "confirm_by_s": 86.29, "end_s": 88.15,
 "base_tag": {"id": 1, "size_m": 0.146},
 "wrist_tag": {"id": 2, "size_m": 0.05},
 "wr1_in_base_tag": {"xyz": [...], "quat": [...]},
 "wr1_in_wrist_tag": {"xyz": [...], "quat": [...]},
 "approach_m": 0.10,
 "jaw_holding_pct": [2, 40]}
```

- `wr1_in_base_tag` and `wr1_in_wrist_tag` give Spot's `arm_link_wr1` frame at the grasp, in each
  tag's frame, from ENCORE's scene. The player commands that wrist frame directly.
- Both tag frames use Spot's fiducial convention. The origin is the tag's centre. Looking at the tag,
  +x points up, +y left and +z out of the face.
- The wrist's +x points out through the jaw, and the approach runs along it.
- The player checks the timing. From `start_s` to `close_s` needs at least 2.4 s, and from `close_s`
  to `confirm_by_s` at least 1.5 s. From `confirm_by_s` to `end_s` needs Santa's open time
  (`santa_open_s`, 1.0 s until the bench measures it) plus the 1.0 s retreat.
- ENCORE writes `confirm_by_s` and the end of Santa's waiting cue from the same moment in the show.
- The base tag must be 146 mm, because Spot's detection assumes that size. The wrist tag may be any size
  from 20 to 200 mm.
- `jaw_holding_pct` is the jaw's open percentage when it is closed on the shaft. Bench step 2 measures
  it.
- After `end_s`, the plan's GRIP track must keep the jaw closed while Spot carries the cane.

## The grip confirmation (decision 231)

Spot's player POSTs one JSON message to the OpenDubs dashboard (`/api/choreo/signal/spot_grip`) and sends it again every 0.1 s until a
2xx answer:

```json
{"id": "candy_cane_1@1765480000.123", "from": "spot", "event": "grip", "task": "candy_cane_1", "show": "...", "holding": true,
 "show_s": 85.31, "confirm_by_s": 86.3, "jaw_open_pct": 12.0}
```

- The 2xx answer means only that the dashboard recorded the message. It carries the signal's `seq`.
- Santa opens its hand only on this message, inside its waiting cue. The dashboard's GET then reports
  two steps for that `seq`. `opened_seq` means Santa's hand reached open, but its fingers still trap the
  shaft. `free_seq` means Santa's hand has lifted clear.
- Spot polls the GET every 0.1 s. It keeps holding only once `opened_seq` reaches its `seq`, by
  `confirm_by_s` + `santa_open_s`. It carries the cane away only once `free_seq` reaches it, by `end_s`
  less the 1.0 s retreat.
- Missing any step by its deadline, Spot opens its jaw and backs away. Santa's lift starts only after
  Spot's retreat from the open deadline has ended.
- So neither robot ever pulls on the cane. One case is left: Santa frees the cane, but Spot misses the
  report. Then both let go, and the cane falls.
- The dashboard counts each play's `id` once. A resend of that id gets the same `seq` with
  `"counted": false`, and the answer echoes the id. Spot takes the `seq` only from an answer that counted
  its message or echoes its own id. So a `seq` left from an earlier hand-off can't pass for this one, for
  example when a bench plan is replayed at once.
- The player sends nothing when the grasp fails.
- The dashboard's URL is a per-robot value, so the repo doesn't hold it. It comes from `--grip-url`, or
  else the file `~/.opendubs-spot/grip-url` on the Orin.

## The cameras

The player sets the hand camera to 1280 x 720 at the first grasp, and Spot keeps that mode. It reads the
wrist tag with OpenCV's Tag36h11 detector and the image's own intrinsics. On rendered images, a 50 mm
tag's position reads within 4 mm out to 0.9 m.

The tag's orientation is reliable only up close. When the tag spans fewer than 80 pixels, the player
takes the tag's position and keeps the orientation from Santa's joint angles.

## Bench steps, each on the owner's word at Spot

1. **Spot stands still and only reports the tags.** Show Spot both tags and log their poses.
   - Point the hand camera at the 146 mm base tag. Its reading must match Spot's body cameras, which
     checks the hand camera's frame convention.
   - Check that the player's wrist frame matches `arm_link_wr1` in ENCORE's model.
2. **Spot grasps a cane held in a fixed stand.** Measure `jaw_holding_pct` and check the jaw's torque on
   the prop.
3. **Spot takes the cane from Santa's hand, with Santa's arm held still.**
