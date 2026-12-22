# Credits

**Direction:** Matt (MattVidPro).

**Built with Claude Code:** Claude Opus 5.6 (lead) and Claude Sonnet 5.6 (helpers).

**Engine:** UNDERGLASS uses Unreal&reg; Engine. Unreal&reg; is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal&reg; Engine, Copyright 1998 - 2026, Epic Games, Inc. All rights reserved.

Portions of this software are copyright &copy; The FreeType Project (www.freetype.org). All rights reserved.

## Where things came from

"Checked" means the generating script or source file is in this repository. It does not mean a legal clearance.

| Item | Origin | Status |
|---|---|---|
| Game code, soft-body solver, liquid, sound synthesiser, shader | Written for this project (`Source/`, `Shaders/`) | Checked |
| Models | Built by Blender Python scripts (`Tools/art/*/build.py`) | Scripts present; file-by-file match to be confirmed |
| Jelly simulation mesh | `Tools/make_gel_mesh.py` | Checked |
| Surface textures and atlases | Painted by Python scripts (`Tools/art/`) | Scripts present; file-by-file match to be confirmed |
| Lettering baked into some textures | Rendered with Windows system fonts (Georgia, Times New Roman, Segoe Print, Ink Free, Comic Sans as fallbacks) | Font licence terms to be confirmed |
| Music, ambience and most effects | Synthesised by `Tools/audio/` and `Source/Underglass/Voice/` | Checked |
| Sixteen slime grains in `wave2_bank.bin` | Sound effects from [Pixabay](https://pixabay.com/sound-effects/) (floraphonic, Universfield, freesound_community), processed by `Tools/audio/wave2_bank.py` | Pixabay Content License. Used inside the game; the files are not in this repository. See ASSET_ORIGINS.md |
| Menu and HUD font | Fonts shipped with Unreal Engine (Roboto) | Distributed with the engine |
| Basic sphere, cube and cylinder shapes, default engine textures | Unreal Engine content, referenced and not copied into this repository | Under the Unreal Engine EULA |
| Story and in-game writing | Written for this project | Checked |

## Methods

- Macklin and Muller, *A Constraint-based Formulation of Stable Neo-Hookean Materials* (2021), with XPBD.
- Double-density relaxation for the liquid particles.
- Loop subdivision for the jelly's skin.

## Tools

Unreal Engine 5.9, Blender, Python with NumPy, SciPy, Pillow and others, ffmpeg, Visual Studio.

Third-party libraries inside the packaged game come with Unreal Engine and remain under their own licences.
