"""Builds the flora FBX files and manifest.
blender -b --factory-startup -P Tools/art/flora/build.py -- [SM_Name ...]"""
import bpy, bmesh, sys, os, json, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import plants
from mesh import compact

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = f'{ROOT}/Art/Export/flora'
os.makedirs(OUT, exist_ok=True)

def finalize(m, info):
    compact(m)
    P = np.concatenate(m.P); root = np.concatenate(m.root).copy()
    hulls = [h.copy() for h in m.ucx]
    def apply(fn):
        nonlocal P, root, hulls
        P = fn(P); root = fn(root); hulls = [fn(h) for h in hulls]
    if info.get('tilt'):
        a = info['tilt']; R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
        apply(lambda q: q @ R.T)
    if info.get('rest') or info.get('ground'):
        lo, hi = P.min(0), P.max(0)
        shift = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
        apply(lambda q: q - shift)
    if not info.get('hang'):
        floor = 0.035                                             # nothing pokes through the ground
        def soft(q):
            q = q.copy(); low = q[..., 2] < floor
            q[..., 2] = np.where(low, floor * np.exp(np.minimum(q[..., 2] - floor, 0) / floor * 0.35), q[..., 2])
            return q
        if not info.get('rest') and not info.get('ground'): apply(soft)
    size = lambda: P.max(0) - P.min(0)
    s = size()
    if 'fit' in info:
        k = info['fit'][1] / max(s[0], s[1]); apply(lambda q: q * k)
    if 'fitx' in info:
        k = info['fitx'] / s[0]; apply(lambda q: q * k)
    if 'fitxy8' in info:
        k = info['fitxy8'] / max(s[0], s[1]); apply(lambda q: q * k)
    if 'fitxy' in info:
        k = np.array([info['fitxy'][0] / s[0], info['fitxy'][1] / s[1], info['fitxy'][0] / s[0]]); apply(lambda q: q * k)
    if 'fitz' in info:
        k = info['fitz'] / s[2]; apply(lambda q: q * k)
    if 'fitsize' in info:
        k = np.array([1.0 if t is None else t / s[i] for i, t in enumerate(info['fitsize'])]); apply(lambda q: q * k)
    d = np.concatenate(m.d); d = np.clip(d / d.max(), 0, 1)
    rad = np.linalg.norm(P - (P.mean(0) if info.get('rest') or info.get('ground') else 0), axis=1)
    if info.get('hang'): rad = np.hypot(P[:, 0], P[:, 1]) * 4
    if 'fitsize' in info and info['fitsize'][0] is None: rad = np.maximum(P[:, 0], 0) * 6
    close = np.clip(1 - rad / (np.percentile(rad, 92) + 1e-6), 0, 1)
    G = np.clip(np.concatenate(m.cav) + 0.75 * close, 0, 1)
    col = np.stack([np.concatenate(m.R), G, np.concatenate(m.B), np.concatenate(m.A)], 1)
    uv1 = np.stack([d, np.concatenate(m.phase)], 1)
    uv2 = root[:, :2]; uv3 = np.stack([root[:, 2], np.zeros(len(P))], 1)
    return P, col, uv1, uv2, uv3, hulls

def make_object(name, m, info):
    P, col, uv1, uv2, uv3, hulls = finalize(m, info)
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], [list(f) for f in m.F])
    me.update()
    assert len(me.polygons) == len(m.F)
    loops = len(me.loops)
    lv = np.empty(loops, np.int32); me.loops.foreach_get('vertex_index', lv)
    uv0 = np.array([u for f in m.UV for u in f], np.float32)
    for nm, data in (('UVMap', uv0), ('UV1', uv1[lv]), ('UV2', uv2[lv]), ('UV3', uv3[lv])):
        layer = me.uv_layers.new(name=nm, do_init=False)
        layer.data.foreach_set('uv', np.ascontiguousarray(data, np.float32).ravel())
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    ca.data.foreach_set('color', np.ascontiguousarray(col[lv], np.float32).ravel())
    for s in m.slots:
        mat = bpy.data.materials.get(s) or bpy.data.materials.new(s)
        me.materials.append(mat)
    me.polygons.foreach_set('material_index', np.array(m.M, np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if m.sharp:
        ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
        flags = np.array([(min(a, b), max(a, b)) in m.sharp for a, b in ev.tolist()])
        attr = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
        attr.data.foreach_set('value', flags)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ucx = []
    for i, cloud in enumerate(hulls):
        bm = bmesh.new()
        for p in cloud: bm.verts.new(p)
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[g for g in res.get('geom_interior', []) if isinstance(g, bmesh.types.BMVert)], context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        hm = bpy.data.meshes.new(f'UCX_{name}_{i:02d}'); bm.to_mesh(hm); bm.free()
        o = bpy.data.objects.new(f'UCX_{name}_{i:02d}', hm)
        bpy.context.scene.collection.objects.link(o); ucx.append(o)
    return ob, ucx, P

def main():
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    want = want or list(plants.ASSETS)
    path = f'{OUT}/manifest.json'
    man = {a['name']: a for a in json.load(open(path))} if os.path.exists(path) else {}
    for name in want:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        m, info = plants.ASSETS[name]()
        ob, ucx, P = make_object(name, m, info)
        ob.data.calc_loop_triangles(); tris = len(ob.data.loop_triangles)
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/{name}.fbx', use_selection=False, object_types={'MESH'}, global_scale=1.0,
                                 apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='OFF', colors_type='LINEAR', add_leaf_bones=False, bake_anim=False)
        sz = [round(float(x), 3) for x in P.max(0) - P.min(0)]
        custom = [s for s in m.slots if s.startswith('flora_')]
        entry = dict(name=name, size_m=sz, tris=tris, slots=m.slots, collision=info.get('collision', 'complex'), notes=info['note'])
        if custom: entry['custom_slots'] = custom
        man[name] = entry
        print(f'BUILT {name:22s} tris {tris:7d} size {sz} minz {P.min(0)[2]:.2f} ucx {len(ucx)} {time.time() - t0:.1f}s', flush=True)
        json.dump([man[k] for k in plants.ASSETS if k in man], open(path, 'w'), indent=1)

main()
