# 1 · Base Frame

!!! info "At a glance"
    | | |
    |---|---|
    | **You'll build** | The 432 × 624 mm goBILDA frame + the four drive pods (motor + timing belt + hub) |
    | **Time** | ~TODO |
    | **Difficulty** | Beginner |
    | **Prerequisites** | None — this is the first build |
    | **Mates to** | Mast, electronics tray, payload deck (later modules) |

<figure markdown="span">
  ![OpenDubs base frame — CAD, wheels shown for context only](../assets/build/base-frame/hero.png)
  <figcaption>Assembly shown with wheels attached for visualization purposes — it is recommended <strong>NOT</strong> to install the wheels until significantly later in the build.</figcaption>
</figure>

The base frame is the goBILDA aluminum chassis every other module mounts to. It
also **defines the robot's coordinate origin** (see
[Coordinate frames & naming](../naming-frames.md)), so get the orientation right
before anything else goes on.

This page describes **build revision B**, in which each wheel is driven by a timing belt.
The first build (rev A, the robot `opendubs2`) drives each wheel through a pair of miter
gears instead. Where rev A differs, a short **Rev A** note says how.

<figure class="amap amap--base-frame" markdown="1">
  <div class="amap-frame" markdown="1">
--8<-- "amap-map.html"
  </div>
  <figcaption>Where the <strong>Base Frame</strong> sits in the lower frame — see the <a href="../lower-frame/">assembly overview</a>.</figcaption>
</figure>

## The goBILDA (ServoCity) system

This robot is built on **goBILDA** structural components (sold through
**ServoCity**). goBILDA is widely used in **FIRST Tech Challenge (FTC)** robotics,
so there's a deep catalog of parts, CAD, and tutorials to lean on.

!!! tip "goBILDA / ServoCity resources"
    - [gobilda.com](https://www.gobilda.com) — parts, CAD downloads, kits
    - [servocity.com](https://www.servocity.com) — same catalog plus user manuals
    - [Product Insight](https://www.servocity.com/product-insights) — goBILDA's guide to how the system assembles and the design patterns behind it
    - [Strafer Chassis Kit build guide (PDF)](https://www.servocity.com/content/user_manuals/3209-0012-0002_assembly-instructions.min.pdf) — goBILDA's own chassis guide, useful for general goBILDA technique (the rev A drive pods follow it exactly)

**Reading goBILDA part numbers.** Structural parts follow the pattern
`XXXX-YYYY-ZZZZ`:

| Field | Meaning |
|-------|---------|
| `XXXX` | part family — e.g. `1120` = U-channel |
| `YYYY` | for structure, the number of **large holes** |
| `ZZZZ` | length in **mm** |

For example, **`1120-0025-0624`** is a U-channel (`1120`) with **25 large holes**,
**624 mm** long — and this step uses **qty 2** of them for the long sides of the frame.

## CAD & 3D model

- **View in browser (Fusion):** <https://a360.co/4xbG4gZ>

!!! tip "The viewer is interactive — use it"
    The Fusion link isn't just a picture. Drag to orbit/zoom in 3D, and hit
    **Explode Model** (the box icon in the bottom toolbar) to pull the assembly
    apart and see how the pieces fit together — often the fastest way to understand
    a step before you pick up a tool.

<div class="embed-facade" markdown="1" style="--embed-aspect: 52%" data-embed="https://mycs440.autodesk360.com/g/shares/SH90d2dQT28d5b602811afb16efe62183c83?mode=embed" data-title="Basic Lower Frame — Fusion 3D viewer">
![Base frame CAD — click to open the interactive Fusion 3D viewer (orbit, zoom, explode)](../assets/build/base-frame/cad-explode.png)
<span class="embed-facade__play">▶ Open the interactive 3D model</span>
</div>

*Click the model above to load the live Fusion viewer in place — then orbit/zoom, and hit
**Explode Model** (the box icon in the bottom toolbar) to pull the assembly apart.*

- **Download:** export a STEP from the Fusion link into `hardware/` for offline reference. *(TODO: add exported STEP/STL)*

## Bill of materials

!!! note "Generated from `hardware/parts.csv`"
    Part numbers are goBILDA SKUs — order from [servocity.com](https://www.servocity.com)
    (**educational discount** — see the [Hardware BOM](../hardware-bom.md)). Read them with
    the `XXXX-YYYY-ZZZZ` convention above. **This table is generated — edit the CSV, not the
    table.** Quantities are module totals (each drive assembly, ×4, takes 1 hub shaft, 1 belt,
    2 pulleys, and so on — see the per-part notes).

!!! tip "Motor choice"
    We recommend the goBILDA **5303-series, 99.5:1, 24 mm** (8 mm REX, 180 RPM, encoder) — a
    good speed/torque mix for this robot — but **any 5303-series motor fits physically.**

!!! warning "Do not install the wheels yet"
    The mecanum wheels are handed (2 left + 2 right) and go on much later — order them now,
    set them aside.

<!-- BOM-AUTO:build:base-frame -->
**Frame structure**

| Part | SKU | Qty | Notes |
|---|---|---:|---|
| [U-channel, 25-hole, 624 mm](https://www.gobilda.com/1120-series-u-channel-25-hole-624mm-length/) | `1120-0025-0624` | 2 | Frame long side rails |
| [U-channel, 17-hole, 432 mm](https://www.gobilda.com/1120-series-u-channel-17-hole-432mm-length/) | `1120-0017-0432` | 3 | Cross rails (three lower-rail assemblies) |
| [Quad block mount](https://www.servocity.com/1201-series-quad-block-pattern-mount-43-2/) | `1201-0043-0002` | 6 | 6 for the lower rails |
| [1118 Series Open goRAIL, 192 mm](https://www.servocity.com/1118-series-open-gorail-192mm-length/) | `1118-0024-0192` | 4 | 192 mm open goRAIL (T-slot extrusion); 4 per frame |

**Drive assembly (x4)**

| Part | SKU | Qty | Notes |
|---|---|---:|---|
| [Hub shaft](https://www.gobilda.com/shouldered-8mm-rex-hub-shaft-20mm-hub-offset/) | `2110-0608-0002` | 4 | 1 per drive assembly |
| [Bearing, 6 mm ID](https://www.gobilda.com/1611-series-flanged-ball-bearing-6mm-id-x-14mm-od-5mm-thickness-2-pack/) | `1611-0514-0006` | 4 | 1 per drive assembly |
| [Bearing, 8 mm](https://www.gobilda.com/1611-series-flanged-ball-bearing-8mm-id-x-14mm-od-5mm-thickness-2-pack/) | `1611-0514-0008` | 8 | 2 per drive assembly; one sits in the inside channel wall |
| [Shim, 6 mm ID](https://www.gobilda.com/2807-series-stainless-steel-shim-6mm-id-x-9mm-od-0-25mm-thickness-12-pack/) | `2807-0609-0250` | 4 | 1 per drive assembly |
| [Washer, 4 mm](https://www.gobilda.com/2801-series-zinc-plated-steel-washer-4mm-id-x-8mm-od/) | `2801-0004-0008` | 4 | 1 per drive assembly |
| [Timing belt, HTD 5 mm pitch, 9 mm wide, 265 mm (53 T)](https://www.servocity.com/3412-series-5mm-htd-pitch-timing-belt-9mm-width-265mm-pitch-length-53-tooth/) | `3412-0009-0265` | 4 | 1 per drive assembly; links the motor pulley to the hub-shaft pulley (72 mm centres) |
| [Timing belt pulley, HTD 5 mm, 24 T, 8 mm REX bore](https://www.servocity.com/3417-series-5mm-htd-pitch-set-screw-pinion-timing-belt-pulley-8mm-rex-bore-24-tooth/) | `3417-4008-0024` | 8 | 2 per drive assembly: one on the motor shaft, one on the hub shaft; set-screw clamp |
| [Flanged acetal belt idler, 6 mm ID × 12 mm OD](https://www.servocity.com/acetal-timing-belt-idler-6mm-id-x-12mm-od-12mm-width-1-1-2-pack/) | `3413-0001-0001` | 4 | 1 per drive assembly; runs on the back of the belt below its bottom run; sold in 2-packs |
| [M4 standoff, 6 mm OD, 43 mm](https://www.servocity.com/1501-series-m4-x-0-7mm-standoff-6mm-od-43mm-length-4-pack/) | `1501-0006-0430` | 4 | 1 per drive assembly; spans the U-channel's side walls and carries the idler; sold in 4-packs |
| Pulley spacer set (3D-printed) | — | 4 | 1 set per drive assembly: 4 spacers, one each side of each pulley on the hub shaft and the motor shaft; they set each pulley's position on its shaft; STL in hardware/ TBD |

**Drive motors**

| Part | SKU | Qty | Notes |
|---|---|---:|---|
| [goBILDA 5303-series motor, 99.5:1, 24 mm](https://www.servocity.com/5303-series-saturn-planetary-gear-motor-99-5-1-ratio-24mm-length-8mm-rex-shaft-180-rpm-3-3-5v-encoder/) | `5303-series (99.5:1 / 24 mm)` | 4 | RECOMMENDED for this build (good speed/torque mix); ANY 5303-series motor fits physically. 1 per drive assembly; same motor class reused for the mast |

**Wheels**

| Part | SKU | Qty | Notes |
|---|---|---:|---|
| [Mecanum wheel, LEFT slant](https://www.gobilda.com/140mm-mecanum-wheel-set-70a-durometer-bearing-supported-rollers/) | `3213-3606-0003` | 2 | Handed; do NOT install until late in the build |
| [Mecanum wheel, RIGHT slant](https://www.gobilda.com/140mm-mecanum-wheel-set-70a-durometer-bearing-supported-rollers/) | `3213-3606-0003` | 2 | Handed; do NOT install until late in the build |
<!-- /BOM-AUTO:build:base-frame -->

Structural screws are bought in bulk, so the table above does not itemize them. Each
drive assembly uses about one M4 × 10 mm and four M4 × 8 mm socket-head screws. The idler
standoff takes one more M4 screw at each end. See the fasteners on the
[Hardware BOM](../hardware-bom.md#tools-consumables).

!!! note "Rev A (opendubs2)"
    Rev A uses a miter-gear pod at each corner instead of the belt kit. Each rev A corner
    drops the belt, the two pulleys, the idler, its standoff, the printed spacers and the
    second 8 mm bearing. It adds these parts instead:

    | Part | SKU | Per corner |
    |---|---|---:|
    | [Miter gear, 8 mm REX](https://www.gobilda.com/clamping-steel-miter-gear-8mm-rex-bore-24-tooth-mod-1/) | `2320-4008-0024` | 2 |
    | [Quad block mount](https://www.servocity.com/1201-series-quad-block-pattern-mount-43-2/) | `1201-0043-0002` | 1 |
    | [Shim, 8 mm ID](https://www.gobilda.com/2807-series-stainless-steel-shim-8mm-id-x-11mm-od-0-50mm-thickness-12-pack/) | `2807-0811-0500` | 2 |
    | [Spacer, 9 mm](https://www.gobilda.com/1522-series-8mm-id-spacer-10mm-od-9mm-length-4-pack/) | `1522-0010-0090` | 1 |

## Tools

goBILDA hardware is **metric**, and the structural screws take a **3 mm hex**. You can
build the whole frame with a hand wrench; a powered driver just makes it much faster.

<!-- BOM-AUTO:shared:tools -->
| Item | Need | Qty | Source | Notes |
|---|---|---|---|---|
| Safety glasses (PPE) | required | 1 | — | Wear during ALL assembly — cutting, wiring, battery handling |
| Work gloves (PPE) | required | 1 | — | Protect hands during assembly, wiring, and battery handling |
| 3 mm hex wrench (4-pack) | required | 1 | [buy](https://a.co/d/028aG2GM) | Minimum tool; builds the frame by hand (~$7) |
| Rechargeable hex driver (incl. 3 mm bit) | recommended | 1 | [buy](https://a.co/d/06aqx7Jc) | Much faster for the bulk of the screws |
| 2.5 mm hex wrench / bit | recommended | 1 | — | For M4 cap-head screws |
| 7 mm ratcheting wrench | optional | 1 | [buy](https://a.co/d/03lJ5n8P) | For nuts |
| Long 3 mm hex bits | optional | 1 | [buy](https://a.co/d/05i2Vbj9) | Reach screws in tight spots |
<!-- /BOM-AUTO:shared:tools -->

**Consumables**

<!-- BOM-AUTO:shared:consumables -->
| Item | Need | Qty | Source | Notes |
|---|---|---|---|---|
| Blue removable threadlocker | recommended | 1 | [buy](https://a.co/d/0igs0Bmw) | Apply to structural screws; BLUE (removable), not red |
<!-- /BOM-AUTO:shared:consumables -->

!!! tip "Manual vs. powered — your choice"
    The ~$7 hex-wrench set is all you *strictly* need. If you're building more than one
    robot (or value your wrist), the rechargeable driver pays for itself fast — it ships
    with a 3 mm bit, and the long bits above extend its reach into tight corners.

!!! warning "Use BLUE threadlocker, not red"
    Blue is **removable** — you'll want to take things apart later. Red is permanent. A
    small drop on the threads is plenty; it keeps screws from backing out under vibration.

*(Third-party tool links are examples — any equivalent works.)*

## Assembly

!!! note "Photos are from the first build"
    The photos in Steps 1, 4 and 5 come from the team's first base-frame build (rev A), so a
    few show the bench mid-mess or a part not yet final. They are accurate about the
    **order and orientation** of the frame. The drive corners visible in them are the rev A
    miter pods, not the belt drive described here.

!!! warning "Build the loaded rails first, then the rectangle"
    It is tempting to bolt the four U-channels into a rectangle and fit the drive
    afterwards. **Don't.** The motors, pulleys, belts and hub shafts all mount to the
    side rails, and a loose rail is far easier to work on than a closed frame. Load each
    side rail first (Steps 2–3), then join them.

### Step 1 — Lay out the rails and hardware

The frame is four goBILDA U-channels: **2 × 624 mm** long side rails and
**432 mm** cross rails. Check the part numbers before you start — a 25-hole and a
17-hole channel look alike at a glance and are not interchangeable.

<figure markdown="span">
  ![A 624 mm goBILDA U-channel on the bench](../assets/build/base-frame/01-long-rail.webp)
  <figcaption>One of the two <strong>624 mm</strong> long side rails (<code>1120-0025-0624</code>) — 25 large holes. Each of these takes two motors.</figcaption>
</figure>

<figure markdown="span">
  ![A 432 mm cross rail with quad block mounts fitted at both ends](../assets/build/base-frame/02-cross-rail.webp)
  <figcaption>A <strong>432 mm</strong> cross rail (<code>1120-0017-0432</code>) with quad block mounts already fitted at both ends — these are what bolt the corners together.</figcaption>
</figure>

<figure markdown="span">
  ![Rails, goRAIL extrusion, motor leads and hand tools laid out on the bench](../assets/build/base-frame/06-parts-laid-out.webp)
  <figcaption>Everything staged before assembly: rails, a length of 1118-series open goRAIL, pre-tinned motor leads, and the 3 mm hex driver.</figcaption>
</figure>

### Step 2 — Mount the motors on the side rails

Each **624 mm** side rail carries **two** drive motors, one at each end. A motor lies
parallel to its hub shaft, across the rail rather than along it. Its gearbox face sits
flat against the **inside wall** of the U-channel (the wall facing the middle of the
robot), and its output shaft passes through that wall into the channel. The motor body
stays inside the frame rectangle.

All four corners are identical. Build one corner, then build three copies of it: the
copies use the same parts and are turned end for end, not mirrored.

1. Bolt the motor's gearbox face to the inside wall of the side rail.
2. Slide a printed pulley spacer onto the motor shaft inside the channel.
3. Slide on a 24-tooth pulley (`3417-4008-0024`), then a second printed spacer. The
   two spacers set where the pulley sits on the shaft.
4. Tighten the pulley's set screw onto a flat of the 8 mm REX shaft.

*TODO photo: a motor bolted to the inside channel wall, its pulley and both spacers on the shaft inside the channel.*

*TODO photo: a full side rail with both motors mounted.*

!!! tip "Wheel direction is set in firmware"
    Because the corners are turned copies, the motors on the left rail face the opposite
    way from those on the right. You do not have to work out wheel direction while you
    build. Any wheel that turns the wrong way is found during
    [drive bring-up](../drive-bringup.md) and corrected there in firmware. Nothing needs
    rebuilding.

### Step 3 — Fit the hub shaft, belt and idler

The **hub shaft** (`2110-0608-0002`) crosses the channel between its two side walls,
72 mm along the rail from the motor shaft. A 265 mm HTD belt links the motor pulley to
the hub-shaft pulley.

1. Press the second 8 mm bearing (`1611-0514-0008`) into the inside channel wall, in
   line with the hub shaft. The [Fusion model](#cad-3d-model) shows where every bearing
   sits. Use **Explode Model** to see each one.
2. Fit the hub shaft through the channel with its flange on the outside. The mecanum
   wheel bolts to that flange much later. As the shaft passes through the channel,
   thread on a printed spacer, the second 24-tooth pulley and another printed spacer.
3. Line the hub pulley up with the motor pulley and tighten its set screw.
4. Stretch the belt (`3412-0009-0265`) over both pulleys. It needs a firm stretch to go
   on, and that is normal.
5. Slide the flanged idler (`3413-0001-0001`) onto the 43 mm standoff
   (`1501-0006-0430`).
6. Bolt the standoff between the channel's two side walls, below the belt's bottom run,
   through the side-wall hole pair midway between the two shafts. The walls are exactly
   43 mm apart inside, so the standoff fits without shims. The idler runs on the back
   (smooth side) of the belt.
7. Spin the hub shaft by hand. It should turn smoothly and evenly, with no binding.

!!! warning "Always fit the idler"
    Do not run a motor without its idler. Without the idler, the belt skips teeth
    quickly.

!!! warning "Keep the top wall clear over each belt"
    The belt runs only 1.4–1.6 mm below the U-channel's top wall. Bolt nothing through
    the top-wall holes over a belt span, between the hub shaft and the motor at each
    corner. A screw tip there rubs through the belt.

*TODO photo: one finished corner from below, showing the belt, both pulleys and the idler under the bottom run.*

??? note "Rev A (opendubs2): miter-gear pods"
    In rev A, each motor lies inside the channel, along the rail. A pair of miter gears
    (`2320-4008-0024`) turns the drive through 90° into the hub shaft, and shims and a
    9 mm spacer set the mesh depth. These pods are assembled exactly like the goBILDA
    Strafer Kit's, and its
    [assembly instructions (PDF)](https://www.servocity.com/content/user_manuals/3209-0012-0002_assembly-instructions.min.pdf)
    have detailed exploded views. Rev A's left and right pods are mirror images, not
    turned copies.

    ![A rev A motor seated inside the U-channel with its mount bolted to the channel face](../assets/build/base-frame/03-motor-in-channel.webp)

    ![The rev A miter gear on the motor output shaft next to the channel bearing](../assets/build/base-frame/04-motor-miter-gear.webp)

    ![The two rev A miter gears meshed at ninety degrees inside the corner](../assets/build/base-frame/13-gear-mesh-detail.webp)

### Step 4 — Join the rails into the rectangle

Now bolt the loaded side rails to the cross rails through the quad block mounts to
form the **432 × 624 mm** rectangle.

!!! tip "Mark which end is the front"
    The coordinate frame is measured from the **rear-most 432 mm rail**
    ([naming-frames](../naming-frames.md)). Mark the front end before you bolt the
    corners: the frame is symmetric, so once it is closed nothing tells you which end
    was which, and every module above it is positioned relative to that rail.

<figure markdown="span">
  ![A corner joint showing a quad block mount bolted between two rails](../assets/build/base-frame/09-corner-joint.webp)
  <figcaption>A corner: the quad block mount (<code>1201-0043-0002</code>) bridges the two channels, with a length of goRAIL running off it.</figcaption>
</figure>

<figure markdown="span">
  ![Two rails bolted into an L shape on the floor with motor leads loose](../assets/build/base-frame/10-two-rails-joined.webp)
  <figcaption>First corner closed. Working on the floor makes it much easier to keep the assembly flat than working on a bench.</figcaption>
</figure>

<figure markdown="span">
  ![Three sides of the frame joined, motors visible on the right-hand rail](../assets/build/base-frame/11-three-sides.webp)
  <figcaption>Side rails and cross rails bolted together through the quad block mounts.</figcaption>
</figure>

<figure markdown="span">
  ![The partly assembled frame stood on a box with goRAIL uprights attached](../assets/build/base-frame/14-frame-upright.webp)
  <figcaption>Frame propped up to get at the underside. The vertical goRAIL sections are the start of the <a href="upper-frame.md">upper frame</a>, added later.</figcaption>
</figure>

!!! warning "Front uprights: outer screw pair only"
    The two goRAIL uprights (`1118-0024-0192`) that stand on the side channels above the
    front hub shafts take only their outer pair of M4 × 10 mm screws, the pair nearer the
    outside face of the robot. Leave out the inner pair, because those screws go up from
    inside the channel and their heads would sit in the belt's path.

!!! tip "Check the diagonals, then torque"
    The quad block mounts hold each corner at ninety degrees, so the rectangle comes out
    square more or less by construction. Measuring both diagonals before you torque the
    corner screws is a cheap confirmation rather than a critical step — if they match,
    carry on.

### Step 5 — Route the motor leads

Bring each motor's power pair up through a hole in the channel and back toward where
the electronics bay will sit, so nothing is pinched or under tension.

<figure markdown="span">
  ![Motor leads passed up through a hole in the rail, motor part number visible](../assets/build/base-frame/15-leads-through-rail.webp)
  <figcaption>Leads brought up through the rail and routed back toward where the electronics bay will sit.</figcaption>
</figure>


## Verify — done when…

- [ ] Frame is square (equal diagonals) and the front/rear orientation is marked.
- [ ] All four drive pods spin freely by hand, no binding.
- [ ] Every belt has its idler fitted, and no screw passes through the top wall over a
      belt span.
- [ ] Motor leads are routed back along the channel with slack, and the left-side leads
      are run across the frame and zip-tied, ready for the ESCs in the electronics bay.

## Reference — completed frame

The completed base frame, before any wheels or upper modules go on. These photos show
the first build (rev A), so its corners carry miter pods. A rev B frame looks the same
apart from the four drive corners. The vertical
goRAIL stubs are the mast mount; the exposed hub-shaft flanges are where the mecanum
wheels attach much later in the build.

<figure markdown="span">
  ![The completed base frame on a white table, seen from above](../assets/build/base-frame/12a-completed-table.webp)
  <figcaption>Completed frame from above — 432 × 624 mm, all four corners closed.</figcaption>
</figure>

<figure markdown="span">
  ![The completed frame at a low angle showing the channel depth](../assets/build/base-frame/12b-completed-low-angle.webp)
  <figcaption>Low angle: the rev A motors and hub shafts sit entirely inside the channel depth, which is what keeps the underside flat.</figcaption>
</figure>

<figure markdown="span">
  ![The completed frame from a three-quarter angle with motor leads visible](../assets/build/base-frame/12c-completed-three-quarter.webp)
  <figcaption>Three-quarter view. Motor leads gathered toward the centre, ready for the electronics bay.</figcaption>
</figure>

<figure markdown="span">
  ![Top-down view of the finished frame on the floor with goRAIL stubs at the corners](../assets/build/base-frame/16a-completed-top-down.webp)
  <figcaption>Top-down on the floor — the clearest look at the rectangle and the inner cross rail.</figcaption>
</figure>

<figure markdown="span">
  ![Second top-down view of the finished frame](../assets/build/base-frame/16b-completed-top-down-alt.webp)
  <figcaption>Same frame, other end toward camera. Use this one to check your own corner hardware against.</figcaption>
</figure>
