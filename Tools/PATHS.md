# Machine paths

The tools read these environment variables. Defaults are relative to the repository root. Some helper scripts they call (tile.py, briefs/) are not part of this repository.

| Variable | Meaning |
|---|---|
| `UG_ROOT` | the project folder (Tools/ue.ps1 sets it itself) |
| `UG_SCRATCH` | temporary pictures and reports |
| `UG_BUILD` | where the packaged game is written |
| `UG_DDC` | Unreal derived data cache |
| `UG_LANES` | extra worktrees (Tools/lane.ps1) |
| `UG_JELLY` | an older private project used as a sound source; not included |
| `UE_ROOT` | Unreal Engine 5.9 folder |
| `BLENDER` | Blender executable |
| `PYTHON` | Python 3.10 or newer |
| `VCVARS` | vcvars64.bat from Visual Studio |
