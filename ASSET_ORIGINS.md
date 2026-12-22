# Asset origins

Where the things in UNDERGLASS came from. "Script" means a generator that is part of this project's source. This is a record of origins, not a legal clearance. Audited 22 December 2026.

## Summary

- Models, textures, maps, music, ambience and sound files were made for this project by scripts.
- One exception: **16 short recorded slime effects from Pixabay**, processed into `wave2_bank.bin`. They ship inside the game and are **not** in the source repository.
- No Fab, Quixel Megascans, Marketplace or Epic sample-project art was found in the project.

## By group

| Group | Origin | How it was checked |
|---|---|---|
| Models (static meshes) | Blender Python scripts, `Tools/art/<group>/`: creatures, debris, flora, foes, friends, life, light, machine, props, toysa, tree, village | Each group has its build script; Unreal import paths point to the project's own export and texture folders |
| Jelly simulation mesh | `Tools/make_gel_mesh.py` | Script |
| Surface textures (wood, brass, copper, steel, stone, brick, terracotta, soil, moss and so on) | NumPy and SciPy recipes, `Tools/art/surfaces/` | Scripts |
| Plant, creature, prop and label textures | Painting scripts in `Tools/art/` | Scripts; label and atlas sheets viewed |
| Materials | Built in Unreal by `Tools/ue_*.py` and the lane import scripts; shader in `Shaders/Jelly.hlsl` | Scripts |
| Maps | `Tools/ue_world.py`, `Tools/ue_lab.py`, `Tools/world/` | Scripts |
| Music, ambience, one-shot effects | Synthesised by `Tools/audio/` | Scripts; they read no outside audio |
| Live contact sounds | `Source/Underglass/Voice/` | Source |
| Recorded slime grains (`wave2_bank.bin`) | Pixabay, see below | Source record kept with the original files |
| Menu and HUD type | Roboto, as shipped with Unreal Engine; not copied into this repository | Source |
| Basic shapes and default textures | Unreal Engine content, referenced by path; not copied into this repository | Scripts |
| Story and in-game writing | Written for this project | |

## Recorded effects

Trimmed, filtered and packed by `Tools/audio/wave2_bank.py`. All were obtained from [Pixabay](https://pixabay.com/sound-effects/) and are used under the Pixabay Content License, which does not permit passing the files on by themselves. That is why neither the recordings nor the packed bank is in this repository. Without the bank the game still runs and uses synthesis only.

| Pixabay contributor | Items (Pixabay ID) |
|---|---|
| floraphonic | goopy slime 219777, 219783, 219786, 219788, 219789; slime squish 218566, 218569; slime splat 219250; slime splatter 220262, 220263, 220264, 220266; thick slime 229584 |
| Universfield | slime impact 352473; cartoon wet splat 352447 |
| freesound_community | slime jump 6913 |

## Lettering and names

- Lettering in textures was drawn into images with Windows system fonts (Georgia, Times New Roman, and a handwriting face chosen from Segoe Print, Ink Free or Comic Sans). No font files are included. Lettering on the coin uses Blender's built-in font.
- Names on labels, tins, matchboxes, seed packets, stamps and travel labels were invented for the game. No real brand or logo was seen on the texture sheets. No trademark search was made.
- The coin is a freshly modelled likeness of an 1873 British farthing, not a scan.

## Engine

UNDERGLASS uses Unreal Engine. Unreal Engine content and third-party libraries in the packaged game remain under their own licences.
