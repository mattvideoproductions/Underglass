"""Build creature meshes, manifest, assembly.json and the texture-paint inputs.
"<BLENDER>" -b --factory-startup -t 8 -P Tools/art/creatures/build.py -- [woodlouse beetle snail]
then: python Tools/art/creatures/textures.py ; then preview.py (--pivots --curl-report for the checks).

assembly.json convention (Blender space: metres, Z up, +X forward, +Y left; all values in animal space at rest):
  part transform = Translate(joint_position_m) * Rz*Ry*Rx(rest_rotation_deg) * Scale(1, mirror ? -1 : 1, 1)
  animation: rotate by a positive angle about joint_axis through the joint; children inherit (parent chain).
  mirrored pairs already have mirrored axes, so the same angle gives symmetric motion.
  woodlouse curl: add curl_deg * f about joint_axis (f 0..1) and blend rest_rotation_deg to curled_rotation_deg by f.
"""
import bpy, bmesh, sys, os, json, math, time, importlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geo import *

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
EXPORT = f'{ROOT}/Art/Export/creatures'
SCRATCH = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/creatures')
ATLAS = 2048
PAD = 6
ORDER = ['woodlouse', 'beetle', 'snail']
SLOT = {'woodlouse': 'creature_woodlouse', 'beetle': 'creature_beetle', 'snail': 'creature_snail', 'wing': 'creature_wing'}

# ---------------------------------------------------------------- atlas packing
def pack(sheets):
    """Shelf-pack one rectangle per sheet; returns texel rects (x, y, w, h, rotated), y up."""
    dims = []
    for s in sheets:
        lu, lv = s.size()
        lu, lv = max(lu, .02) * s.dens, max(lv, .02) * s.dens
        rot = lu < lv
        dims.append(((lv, lu) if rot else (lu, lv)) + (rot,))
    order = sorted(range(len(dims)), key=lambda i: -dims[i][1])
    def attempt(k):
        x, y, row, out = PAD, PAD, 0, [None] * len(dims)
        for i in order:
            w = min(max(8, int(dims[i][0] * k)), ATLAS - 2 * PAD); h = max(8, int(dims[i][1] * k))
            if x + w + PAD > ATLAS:
                x, y, row = PAD, y + row + PAD, 0
            if y + h + PAD > ATLAS:
                return None
            out[i] = (x, y, w, h, dims[i][2])
            x += w + PAD; row = max(row, h)
        return out
    lo, hi = 1.0, 6000.0
    for _ in range(30):
        mid = (lo + hi) / 2
        if attempt(mid): lo = mid
        else: hi = mid
    return attempt(lo), lo

# ---------------------------------------------------------------- mesh
def mesh_of(part):
    V, F, UV, VI = [], [], [], []
    base = 0
    for sh in part.sheets:
        nu, nv = sh.P.shape[:2]
        x, y, w, h, rot = sh.rect
        uu, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
        a, b = (vv, uu) if rot else (uu, vv)
        uv = np.stack([(x + .5 + a * (w - 1)) / ATLAS, (y + .5 + b * (h - 1)) / ATLAS], -1).reshape(-1, 2)
        cuts = set(getattr(sh, 'cuts', []))
        for i in range(nu - 1):
            for j in range(nv - 1):
                if j in cuts:
                    continue
                q = [i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1]
                F.append([base + k for k in q]); UV.append(uv[q])
        V.append(sh.P.reshape(-1, 3)); VI.append(np.arange(nu * nv) + base)
        base += nu * nv
    V = np.concatenate(V)
    key = np.round(V / 2e-5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    Vw = V[first]
    faces, uvs, seen = [], [], set()
    for f, uv in zip(F, UV):
        g, keep = [], []
        for c, v in enumerate(f):
            w = int(inv[v])
            if w not in g:
                g.append(w); keep.append(c)
        if len(g) < 3:
            continue
        k = frozenset(g)
        if k in seen:
            continue
        seen.add(k)
        faces.append(g); uvs.append(uv[keep])
    used = np.zeros(len(Vw), bool)
    for f in faces: used[f] = True
    remap = np.cumsum(used) - 1
    faces = [[int(remap[i]) for i in f] for f in faces]
    return Vw[used], faces, uvs, np.where(used[inv], remap[inv], -1)

def hemi(n=20):
    i = np.arange(n); u = (i + .5) / n; phi = i * 2.399963; r = np.sqrt(u)
    return np.stack([r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - u)], 1)

def ambient_occlusion(V, N, bvh, dist, cell):
    key = np.concatenate([np.round(V / cell).astype(np.int64), np.round(N * 1.6).astype(np.int64)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    H = hemi()
    occ = np.zeros(len(first))
    for a, i in enumerate(first):
        n = N[i]
        t = np.cross(n, (0.0, 0.0, 1.0) if abs(n[2]) < .9 else (1.0, 0.0, 0.0))
        t /= np.linalg.norm(t)
        D = H @ np.stack([t, np.cross(n, t), n])
        o = Vector(V[i] + n * .004)
        s = 0.0
        for d in D:
            hit = bvh.ray_cast(o, Vector(d), dist)
            if hit[0] is not None:
                s += 1.0 - .6 * hit[3] / dist
        occ[a] = s / len(H)
    return occ[inv]

def export_part(part, slot, r):
    name = part.name
    V, F, UV, idx = mesh_of(part)
    bm = bmesh.new()
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    assert len(me.polygons) == len(F), name
    uvl = me.uv_layers.new(name='UVMap')
    uvl.uv.foreach_set('vector', np.concatenate(UV).astype(np.float32).ravel())
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.update()
    N = np.empty(len(me.vertices) * 3); me.vertex_normals.foreach_get('vector', N); N = N.reshape(-1, 3)
    bvh = BVHTree.FromPolygons([tuple(v) for v in V], F, epsilon=0.0)
    size = V.max(0) - V.min(0)
    occ = ambient_occlusion(V, N, bvh, float(np.clip(size.max() * .12, .06, .35)), float(np.clip(size.max() / 220, .006, .04)))
    ed = np.empty(len(me.edges) * 2, np.int64 if False else np.int32); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    for _ in range(2):
        acc, cnt = occ.copy(), np.ones(len(occ))
        np.add.at(acc, ed[:, 0], occ[ed[:, 1]]); np.add.at(cnt, ed[:, 0], 1)
        np.add.at(acc, ed[:, 1], occ[ed[:, 0]]); np.add.at(cnt, ed[:, 1], 1)
        occ = acc / cnt
    # per-vertex masks from the sheets
    wear = np.zeros(len(V)); cav = np.zeros(len(V)); moss = np.zeros(len(V))
    off = 0
    for sh in part.sheets:
        n = sh.P.shape[0] * sh.P.shape[1]
        ids = idx[off:off + n]; off += n
        ok = ids >= 0
        np.maximum.at(wear, ids[ok], sh.wear.ravel()[ok])
        np.maximum.at(cav, ids[ok], sh.cav.ravel()[ok])
        if 'moss' in sh.fields:
            np.maximum.at(moss, ids[ok], sh.fields['moss'].ravel()[ok])
    n1 = fbm(V * 3.1, 401, 3); n2 = fbm(V * 11.0, 402, 2)
    G = np.clip(occ * 1.35 + cav * .8 + smooth(.55, .85, n1) * .12 + smooth(.62, .9, n2) * .08, 0, 1)
    R = np.clip(wear * (.55 + .9 * n2), 0, 1)
    B = float(r.uniform(.1, .9))
    A = np.clip(moss, 0, 1)
    # hand the same masks back to the sheets for the texture painter
    off = 0
    for sh in part.sheets:
        n = sh.P.shape[0] * sh.P.shape[1]
        ids = idx[off:off + n]; off += n
        sh.G = np.where(ids >= 0, G[ids], 0.3).reshape(sh.P.shape[:2])
        sh.R = np.where(ids >= 0, R[ids], 0).reshape(sh.P.shape[:2])
    col = np.stack([R, G, np.full(len(V), B), A], 1)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    ca = me.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='CORNER')
    ca.data.foreach_set('color', col[lv].astype(np.float32).ravel())
    mat = bpy.data.materials.get(slot) or bpy.data.materials.new(slot)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    hobs = []
    for i, pts in enumerate(part.hulls):
        bm = bmesh.new()
        vs = [bm.verts.new(tuple(p)) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=vs)
        junk = list({g for g in res.get('geom_interior', []) + res.get('geom_unused', []) if isinstance(g, bmesh.types.BMVert) and g.is_valid})
        if junk:
            bmesh.ops.delete(bm, geom=junk, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        hm = bpy.data.meshes.new(f'UCX_{name}_{i:02d}'); bm.to_mesh(hm); bm.free()
        o = bpy.data.objects.new(f'UCX_{name}_{i:02d}', hm)
        bpy.context.scene.collection.objects.link(o); hobs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    for h in hobs: h.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=f'{EXPORT}/{name}.fbx', use_selection=True, object_types={'MESH'}, global_scale=1.0,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='FACE', colors_type='LINEAR', use_mesh_modifiers=False, bake_anim=False, add_leaf_bones=False)
    tris = int(sum(len(f) - 2 for f in F))
    entry = dict(name=name, size_m=[round(float(x), 3) for x in size], tris=tris, slots=[slot], custom_slots=[slot], collision='convex',
                 ucx=len(hobs), bounds_min_m=[round(float(x), 3) for x in V.min(0)], notes=part.notes)
    for o in [ob] + hobs:
        bpy.data.objects.remove(o)
    return entry

def main():
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    want = want or [a for a in ORDER if os.path.exists(f'{HERE}/{a}.py')]
    os.makedirs(EXPORT, exist_ok=True); os.makedirs(SCRATCH, exist_ok=True)
    mp, ap = f'{EXPORT}/manifest.json', f'{EXPORT}/assembly.json'
    man = {e['name']: e for e in json.load(open(mp))} if os.path.exists(mp) else {}
    asm = json.load(open(ap)) if os.path.exists(ap) else {}
    for animal in want:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mod = importlib.import_module(animal)
        parts, ins = mod.build()
        r = rng(animal)
        # one atlas per slot
        for slot_key in sorted({p.slot if hasattr(p, 'slot') else animal for p in parts}):
            group = [p for p in parts if getattr(p, 'slot', animal) == slot_key]
            sheets = [s for p in group for s in p.sheets]
            rects, k = pack(sheets)
            for s, rc in zip(sheets, rects):
                s.rect = rc
            print(f'ATLAS {slot_key}: {len(sheets)} regions, {k:.0f} px per m at full density', flush=True)
        for p in parts:
            slot_key = getattr(p, 'slot', animal)
            e = export_part(p, SLOT[slot_key], r)
            man[p.name] = e
            print(f"BUILT {p.name:22s} tris {e['tris']:7d} ucx {e['ucx']} size {e['size_m']}", flush=True)
        # texture inputs
        data, meta = {}, []
        i = 0
        for p in parts:
            for s in p.sheets:
                data[f'P{i}'] = (s.P + p.pivot).astype(np.float32)
                data[f'G{i}'] = s.G.astype(np.float32); data[f'R{i}'] = s.R.astype(np.float32)
                for fk, fv in s.fields.items():
                    data[f'F{i}_{fk}'] = fv.astype(np.float32)
                meta.append(dict(i=i, part=p.name, kind=s.kind, rect=s.rect, slot=SLOT[getattr(p, 'slot', animal)], fields=list(s.fields), cuts=getattr(s, 'cuts', [])))
                i += 1
        np.savez(f'{SCRATCH}/{animal}.npz', meta=json.dumps(meta), **data)
        asm[animal] = ins
        print(f'{animal} built in {time.time() - t0:.0f}s', flush=True)
    names = [e['mesh'] for a in ORDER for e in asm.get(a, [])]
    ordered = sorted(man, key=lambda n: (names.index(n) if n in names else 999))
    json.dump([man[n] for n in ordered], open(mp, 'w'), indent=1)
    asm_out = {a: asm[a] for a in ORDER if a in asm}
    json.dump(asm_out, open(ap, 'w'), indent=1)
    print('BUILD DONE', len(man), 'meshes')

main()
