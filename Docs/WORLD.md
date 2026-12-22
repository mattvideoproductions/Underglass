# World and asset rules (lead's design)
**Scale.** 33 game cm = 1 real cm. Model in Blender at GAME size, 1 Blender unit = 1 m game = 100 Unreal cm, Z up, +X forward. The jelly is a 1.0 m ball (3 cm in reality). A real 16 cm terracotta pot is 5.3 m across.
**Place.** Victorian glasshouse, abandoned about ten years, late golden sun low through dirty glass. Warm light, cool shade, dust, dew, moss in every damp crack. Man-made things are worn and handled; nothing is new, nothing is broken for no reason.
**Layout (game metres, origin = centre of the potting bench top, z=0 at the bench surface).**
- Glasshouse interior 198 x 116, floor at z=-28, ridge at z=+78. Long axis X. Sun comes from +Y -X, 24 degrees up.
- Potting Bench (zone 1, HONEY): top 66 x 30 at z=0, 1.6 thick planks, legs to the floor.
- Fern Terrace (zone 2, FROST): stepped iron plant stand from x=+45 to x=+80, y=-20..+20, five steps from z=-6 up to z=+22.
- Underworks (zone 3, GLOW): below the bench, z=-28..-1.6, slatted lower shelf at z=-18, copper pipes, roots, mushrooms.
- Finale: dry stone fountain on the floor at x=-62, y=0, bowl rim at z=-8, 26 across.
**Asset contract.** One FBX per asset in Art/Export/<lane>/SM_Name.fbx, applied transforms, pivot at the natural resting point (bottom centre; hinge or root for things that hang or bend). Dense real geometry is welcome (Nanite): 20K to 400K triangles; model bevels, dents, chips and grain relief, never rely on flat shading.
- Material slot names are the surface names in Docs/SURFACES.md, e.g. `aged_wood`, `terracotta`. One slot per surface.
- UV0 in game metres (1 UV unit = 1 m), box-projected or strip-unwrapped along the grain, no stretching.
- Vertex colour `Col`: R = edge wear (1 on exposed convex edges), G = cavity/dirt (1 in crevices and near the ground), B = random per separate part, A = moss/damp mask (up-facing sheltered areas).
- Collision: convex hulls named UCX_SM_Name_00.. for solid shapes. Hollow things (pots, cups, jars, pipes) need walls made of several convex pieces so a 1 m ball can go inside. Skip UCX and write "collision: complex" in the manifest for terrain-like meshes.
- Manifest: Art/Export/<lane>/manifest.json, list of {name, size_m:[x,y,z], tris, slots, collision, notes}.
