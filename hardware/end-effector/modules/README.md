# OpenDubs' end-effector modules

These are OpenDubs' own modules for the end-effector configurator. The configurator's composer lives in the
ElectroClaude repository (`geometry/compose.py`), and so do its schemas and generic modules. An arm file under
`robots/<robot>/` finds the modules here through `opendubs:hardware/end-effector/modules` in its `[stack]` table.

Each module is one folder with a `module.toml` in the format of `geometry/schemas/module.schema.json`.

| Module | What it is |
|---|---|
| `tag_plate_50` | The 50 mm tag plate on Santa's left wrist for O Christmas Tree. It is a stand-in until the CAD drawing replaces it. |
