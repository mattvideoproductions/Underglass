# Building UNDERGLASS from source

To just play, [download the release](../../releases/latest). This page is for people who want to build it.

**What is here:** all the C++ source, the jelly shader, the scripts that model, paint, compose and assemble the whole glasshouse, the soft-body lab and the scripted tests. It's MIT.

**What is not:** finished art, sound and maps. They are left out because they are not MIT (see [ASSETS_LICENSE.md](ASSETS_LICENSE.md)) and because the scripts make them. So this is not open-and-press-play: the project opens in Unreal, but the level has to be generated first.

**What has been tried:** a fresh clone compiles (step 4) on the author's PC. Generating all the art and the level from a fresh clone has not been tried, and neither has a second computer. Expect to fix things there.

## What you need

| Tool | Version used |
|---|---|
| Windows | 11, 64-bit |
| Unreal Engine | 5.9 |
| Visual Studio | 2026 with the C++ game development tools (MSVC 14.50 / 14.51) |
| Blender | 5.2 |
| Python | 3.10, with `numpy`, `scipy`, `Pillow`; some scripts also use `opencv-python`, `numba`, `matplotlib` |
| ffmpeg | only for rebuilding the slime sound bank and making videos |

Some texture scripts load Windows system fonts (for example Georgia), so run them on Windows.

## 1. Clone

```
git clone <repository-url>
```

## 2. Set the paths

The tools read a few environment variables for Unreal, Blender, Python and scratch folders. They are listed in [Tools/PATHS.md](Tools/PATHS.md), with defaults. The C++ source has no drive paths.

## 3. Generate what is not stored in the repository

Nothing under `Art/`, `Content/Mesh`, `Content/Tex`, `Content/Audio` or `Content/Maps` is in this repository.

1. Meshes. Run every group's Blender script; the script's header lists its arguments:
   `blender -b --factory-startup -P Tools/art/<group>/build.py -- ...`
2. Textures. Surfaces first:
   `python Tools/art/surfaces/build.py`
3. Then the atlases. Several need inputs written by that group's Blender `build.py`, so run that first:
   `props/textures.py`, `flora/textures.py`, `creatures/textures.py`, `life/textures.py`, `foes/textures.py`, `toysa/textures.py`, `village/tex.py`, `tree/paint.py`, `debris/petal_tex.py` (all under `Tools/art/`).
4. Sound: `python Tools/audio/build.py`. The recorded slime grains (`wave2_bank.bin`) can't be passed on, so they are not here. Without them the game still runs and splats are synthesised.

## 4. Compile

Right-click `Underglass.uproject`, generate Visual Studio project files, and build **UnderglassEditor, Win64, Development**. Or:

```
<UE_5.9>\Engine\Build\BatchFiles\Build.bat UnderglassEditor Win64 Development -Project=<path>\Underglass.uproject
```

`Tools/ue.ps1 build` does the same once the paths are set.

## 5. Import and build the world

Run these in the Unreal editor's Python (or with `-run=pythonscript -AllowCommandletRendering`), in this order:

1. `Tools/ue_import.py` (textures and meshes)
2. `Tools/ue_audio.py` (sounds)
3. `Tools/ue_all.py` (materials, extra imports, then the level)

Then open `Content/Maps/Garden` and press Play.

## 6. Package

Use the editor's **Platforms > Windows > Package Project**, or `Tools/ue.ps1 package`.

## Tests

- `bash Tools/solverlab.sh` builds and runs the soft-body tests without Unreal.
- `Tools/bot/*.txt` are scripted runs that drive the game through its input path. `Tools/ue.ps1 game -A <script>` runs one. A passing script is not a playtest.

The bot scripts and the source contain story spoilers.
