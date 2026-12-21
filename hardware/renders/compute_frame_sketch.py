"""Compute frame figure for build step 3 (rev B): printed collars on the four compute-bay uprights at the lower
level, two full-width 432 mm low-side channels there (they also clamp the Thor), and four printed posts carrying
two 288 mm channels at the router level.

Run from the repo root:  python3 hardware/renders/compute_frame_sketch.py
Writes docs/assets/build/thor-install/compute-frame-rev-b.svg, which docs/build/thor-install.md shows.
Three views of the same boxes, mm, in the frame's coordinates (x forward, y to robot left, z up from the frame
top). Frame, Thor, corner, battery and router positions come from the Fusion assemblies Lower Level Integration
and Upper + Lower Integration (read 2026-12-06). The collars, channels, posts, plate and hub are the rev B
layout; the printed parts' final shapes live in CAD.
  Rear view: from behind looking forward (image left = robot left +y, up = +z)
  Side view: from the robot's right (-y), forward +x to the right
  Plan view: looking down, standing behind the robot (image left = +y, image up = forward +x)
"""
from pathlib import Path

S = 1.45
INK, MUTED, GHOST, BLUE, ORANGE, GREEN, RED, PURPLE, YELS, STEEL, TEAL = (
    "#343a40", "#6c757d", "#ced4da", "#1971c2", "#e8590c", "#2f9e44", "#c92a2a", "#7048e8", "#e67700", "#4263eb", "#0c8599")
FONT = "Helvetica, Arial, sans-serif"
YMAX, YMIN, XMIN, XMAX, ZMIN, ZMAX = 285, -285, -40, 165, -50, 250

REAR = dict(ox=30, oy=90)
SIDE = dict(ox=30 + (YMAX - YMIN) * S + 50, oy=90)
PLAN = dict(ox=30, oy=90 + (ZMAX - ZMIN) * S + 70)

def proj(view, x, y, z):
    if view is REAR:
        return view['ox'] + (YMAX - y) * S, view['oy'] + (ZMAX - z) * S
    if view is SIDE:
        return view['ox'] + (x - XMIN) * S, view['oy'] + (ZMAX - z) * S
    return view['ox'] + (YMAX - y) * S, view['oy'] + (XMAX - x) * S

out = []
def box(b, stroke=INK, fill="none", w=1.3, dash=None, op=1.0, views=(REAR, SIDE, PLAN), hatch=False):
    x0, x1, y0, y1, z0, z1 = b
    x0, x1 = max(x0, XMIN), min(x1, XMAX)
    for v in views:
        ax, ay = proj(v, x0, y0, z0); bx, by = proj(v, x1, y1, z1)
        xa, xb = sorted((ax, bx)); ya, yb = sorted((ay, by))
        d = f' stroke-dasharray="{dash}"' if dash else ""
        f = "url(#hatch)" if hatch else fill
        out.append(f'<rect x="{xa:.1f}" y="{ya:.1f}" width="{xb-xa:.1f}" height="{yb-ya:.1f}" fill="{f}" fill-opacity="{op}" '
                   f'stroke="{stroke}" stroke-width="{w}"{d}/>')

def label(view, x, y, z, s, size=10, fill=INK, anchor="middle", weight="normal"):
    px, py = proj(view, x, y, z)
    out.append(f'<text x="{px:.1f}" y="{py:.1f}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
               f'text-anchor="{anchor}" font-weight="{weight}">{s}</text>')

def arrow(view, a, b, stroke=ORANGE, w=1.6):
    p1 = proj(view, *a); p2 = proj(view, *b)
    out.append(f'<line x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" stroke="{stroke}" '
               f'stroke-width="{w}" marker-end="url(#arr)"/>')

# ---------------- frame and surroundings ----------------
for s in (1, -1):
    box((-28, 600, *sorted((s * 216, s * 264)), -48, 0), MUTED, "#e9ecef", 1)               # side channels
box((-28, 28, -216, 216, -48, 0), MUTED, "#f1f3f5", 1, views=(SIDE, PLAN))                  # rear cross rail
box((92, 148, -216, 216, -48, 0), MUTED, "#f1f3f5", 1, views=(SIDE, PLAN))                  # rail 2
box((118, 544, -241, 241, 0, 133), GHOST, "none", 1, "6 4")                                 # battery (model box)
box((-28, -24, -241, 241, 10, 187), "#495057", "#dee2e6", 1, views=(SIDE, PLAN))            # rear rack plate
for s in (1, -1):
    box((-6, 127, *sorted((s * 236, s * 246)), 0, 192), MUTED, "#f1f3f5", 1, op=0.7)        # corner panels
    for x0 in (-12, 108):
        box((x0, x0 + 24, *sorted((s * 228, s * 252)), 0, 192), INK, "#adb5bd", 1.4)        # goRAIL uprights
box((-24, 600, -264, 264, 192, 240), GHOST, "none", 1, "5 4", views=(REAR, SIDE))           # upper frame rails (ghost)

# keep-outs: charger block + its forward wires, fan
box((18, 102, 206, 236, 79, 181), RED, "none", 1.4, hatch=True)
box((102, 118, 206, 236, 79, 181), RED, "none", 1.2, "3 2")
box((20, 100, -269, -244, 87, 167), RED, "none", 1.2, "3 2")

# ---------------- the compute frame ----------------
box((-5, 108, -217, 25, 0, 56), BLUE, "#dbe4ff", 1.6, op=0.8)                               # Thor
for x0, x1 in ((-24, 24), (60, 108)):
    box((x0, x1, -216, 216, 57, 69), STEEL, "#bac8ff", 1.8)                                 # lower 432 channels
    box((x0, x1, -144, 144, 133, 145), STEEL, "#bac8ff", 1.8)                               # upper 288 channels
for s in (1, -1):
    box((-24, 24, *sorted((s * 216, s * 236)), 50, 76), GREEN, "#d3f9d8", 1.8)              # rear collars
    box((60, 118, *sorted((s * 216, s * 236)), 50, 76), GREEN, "#d3f9d8", 1.8)              # bay collars (L, behind x 118)
    for x0 in (-12, 72):
        box((x0, x0 + 24, *sorted((s * 121, s * 145)), 69, 133), TEAL, "#c5f6fa", 1.6)      # posts
box((0, 108, -125, 70, 69, 73), PURPLE, "none", 1, "4 2")                                   # hub plate
box((30, 90, -115, 63, 73, 99), PURPLE, "#e5dbff", 1.8)                                     # CoolGear hub, flat
box((-14, 123, -129, 129, 145, 149), YELS, "#ffe8a1", 1.2)                                  # cradle
box((-14, 123, -125, 125, 149, 188), YELS, "#fff3bf", 2, op=0.35)                           # hAP ac3

# ---------------- labels ----------------
label(REAR, 0, 0, 165, "hAP ac³ on a cradle", 11, YELS, weight="bold")
label(REAR, 0, 0, 136, "upper 288 mm channels", 9, STEEL)
label(REAR, -96, -96, 24, "Thor", 12, BLUE, weight="bold")
label(REAR, 0, 120, 60, "lower 432 channels clamp the Thor", 9, STEEL)
label(REAR, 0, -26, 82, "hub, flat", 9, PURPLE, weight="bold")
label(REAR, 0, 133, 102, "post", 9, TEAL); label(REAR, 0, -133, 102, "post", 9, TEAL)
label(REAR, 0, 226, 40, "collar", 9, GREEN); label(REAR, 0, -226, 40, "collar", 9, GREEN)
label(REAR, 0, 221, 186, "charger", 9, RED); label(REAR, 0, -256, 172, "fan", 9, RED)
label(REAR, 0, 0, 205, "upper frame rails", 9, MUTED)
arrow(REAR, (0, 165, 40), (0, 165, 125))
label(REAR, 0, 165, 128, "riser", 9, ORANGE)

label(SIDE, 52, 0, 24, "Thor", 11, BLUE, weight="bold")
label(SIDE, 54, 0, 165, "hAP ac³", 11, YELS, weight="bold")
arrow(SIDE, (123, 0, 168), (160, 0, 168)); label(SIDE, 126, 0, 176, "plugs", 9, ORANGE, "start")
arrow(SIDE, (30, 0, 86), (-4, 0, 86), PURPLE, 1.3); label(SIDE, 60, 0, 102, "hub ports →rear", 8, PURPLE)
label(SIDE, 140, 0, 60, "battery", 9, MUTED); label(SIDE, 140, 0, 48, "out the front →", 9, MUTED)
label(SIDE, 60, 0, 184, "charger block", 8, RED)
label(SIDE, 0, 0, -12, "rear upright", 8); label(SIDE, 120, 0, -12, "bay upright", 8)

label(PLAN, 0, 0, 0, "", 1)
label(PLAN, 40, -60, 0, "hAP ac³ (top layer)", 10, YELS, weight="bold")
label(PLAN, 60, -24, 0, "hub", 9, PURPLE, weight="bold")
label(PLAN, 120, 221, 0, "", 1)
label(PLAN, 60, 221, 0, "charger", 8, RED)
label(PLAN, 110, 221, 0, "wires", 8, RED)
label(PLAN, 60, -256, 0, "fan", 8, RED)
label(PLAN, 140, 0, 0, "battery", 9, MUTED)
label(PLAN, -36, 0, 0, "rear rack plate", 9, MUTED)
label(PLAN, 38, 120, 0, "riser", 9, ORANGE)

# ---------------- page ----------------
W = int(SIDE['ox'] + (XMAX - XMIN) * S + 40)
H = int(PLAN['oy'] + (XMAX - XMIN) * S + 70)
def title(view, s):
    out.append(f'<text x="{view["ox"]:.0f}" y="{view["oy"] - 10:.0f}" font-family="{FONT}" font-size="13" font-weight="bold" fill="{INK}">{s}</text>')
title(REAR, "Rear view (from behind, robot left on the left)")
title(SIDE, "Side view (from the robot's right)")
title(PLAN, "Plan view (from above, forward is up)")
legend = (f'<text x="30" y="{H - 40}" font-family="{FONT}" font-size="11" fill="{INK}">'
          'Green: collars, lower level only (z 50–76), C/L-shaped: inboard + rear faces, open where the corner panel enters, bay collars stop at x 118. '
          'Blue-violet: 432 mm low-side channels. Teal: posts (64 mm).</text>'
          f'<text x="30" y="{H - 22}" font-family="{FONT}" font-size="11" fill="{INK}">'
          'Red: keep-outs (charger block and its forward wires, fan). Purple: CoolGear hub flat on a printed plate across the lower channels. '
          'Yellow: hAP ac³ on its cradle. Dashed grey: battery and upper frame.</text>')
head = (f'<text x="30" y="30" font-family="{FONT}" font-size="18" font-weight="bold" fill="{INK}">'
        'Compute frame (rev B): lower collars + posts</text>'
        f'<text x="30" y="52" font-family="{FONT}" font-size="12" fill="{MUTED}">'
        'Four collars at one height carry two 432 mm channels that clamp the Thor; four posts carry two 288 mm channels under the router. mm.</text>')
defs = ('<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<line x1="0" y1="0" x2="0" y2="7" stroke="{RED}" stroke-width="0.8" opacity="0.45"/></pattern>'
        f'<marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="{ORANGE}"/></marker></defs>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<rect width="{W}" height="{H}" fill="white"/>{defs}{head}' + "".join(out) + legend + '</svg>')
OUT = Path(__file__).resolve().parents[2] / 'docs' / 'assets' / 'build' / 'thor-install' / 'compute-frame-rev-b.svg'
OUT.write_text(svg)
print('wrote', OUT.relative_to(Path.cwd()) if OUT.is_relative_to(Path.cwd()) else OUT, W, H)
