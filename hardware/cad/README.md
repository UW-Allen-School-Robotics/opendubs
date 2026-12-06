# CAD

The Fusion 360 source lives in the team's Fusion project **OpenDubs**. Each module has one
design file, and the docs link to that file's public share link. A share link always shows the
file's latest version, and it keeps working when the file moves between folders.

## Fusion project layout

| Folder | What it holds |
|---|---|
| `00 Library` | Bought parts, such as electronics, goBILDA parts and the OpenArm |
| `10 Modules` | One design per build-guide module, plus the parts the modules share |
| `20 Robots` | The top assemblies: `Upper + Lower Integration` is the core robot, the mobile base without the lift, arms or head. `Scissor Lift Payload Integration Assy` adds the lift and arms |
| `80 Concepts` | Work in progress and ideas that aren't on the robot |
| `90 Archive` | Superseded designs. Nothing in `10 Modules` or `20 Robots` may use a file from here |

## Fusion share links

| Build-guide page | Fusion file (`10 Modules` unless noted) | Share link |
|---|---|---|
| — | `Upper + Lower Integration` (`20 Robots`), the core robot | <https://a360.co/4xbWpT3> |
| [Base frame](../../docs/build/base-frame.md) | `Basic Lower Frame` | <https://a360.co/4xbG4gZ> |
| [Lower frame](../../docs/build/lower-frame.md) | `Lower Level Integration` | <https://a360.co/4bRTSVu> |
| [Electronics bay](../../docs/build/electronics-bay.md) | `Electronics Bay` | <https://a360.co/3VjQBct> |
| [Upper right electronics bay](../../docs/build/upper-right-electronics-bay.md) | `Upper Frame Integration` | <https://a360.co/4zEiFGw> |
| [Charger port](../../docs/build/charger-port.md) | `Rear Left Corner Integration` | <https://a360.co/4gNI6hx> |
| [Cooling fan](../../docs/build/cooling-fan.md) | `Rear Right Corner Integration Panel` | <https://a360.co/3U8FHoZ> |
| [LIDAR](../../docs/build/lidar.md) | `RP_LIDAR` | <https://a360.co/4xiw6us> |
| [OTOS](../../docs/build/otos.md) | `Sparfun Otos Mount + Wago Bay` | <https://a360.co/4fkn74T> |
| [Pinpoint](../../docs/build/pinpoint.md), [Rivnuts](../../docs/build/rivnuts.md) | `Pinpoint Odometry Module` | <https://a360.co/4wVo4qs> |

To link a new module, open its file in Fusion's data panel, choose **Share → Public link**, and add
a row here. A page's 3D embed uses the same share as its `/g/shares/SH…?mode=embed` address.

## Exports (per hardware revision)

Recommended tree once populated:

```
cad/
  source/        # native .f3d / .f3z (Git LFS if committed)
  step/          # .step — neutral interchange (opens without Fusion)
  print/         # .3mf / .stl + a printed-parts table (material, layer height, infill, orientation)
  drawings/      # dimensioned .pdf for machined/cut parts
```

All geometry uses the frame in [`../../docs/naming-frames.md`](../../docs/naming-frames.md):
REP-103 (X-forward, Y-left, Z-up), origin at the rear-most 432 mm rail's center hole.
