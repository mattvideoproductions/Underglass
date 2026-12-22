"""Shared mesh assembly, masks, export and manifest for the life lane (copied and adapted from the
creatures and flora lanes). Units: game metres, Z up, +X forward."""
import bpy, bmesh, os, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geo import *

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
EXPORT = f'{ROOT}/Art/Export/life'
SCRATCH = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/life')
ATLAS = 2048
PAD = 4
# slots painted by textures.py from 3D position; every other slot is a tileable surface (box UVs in metres)
PAINTED = {'flora_dandelion', 'flora_mint', 'flora_strawberry', 'flora_sundew', 'flora_puffball', 'creature_ant',
           'creature_ladybird', 'creature_spider', 'creature_moth', 'creature_worm', 'feather', 'watch'}

# ------------------------------------------------------------------ geometry containers
class Soup:
    """Raw triangle/quad mesh on a tileable slot (or with explicit per-corner uv)."""
    def __init__(s, V, F, slot, uv=None, **att):
        s.V = np.asarray(V, float); s.F = F; s.slot = slot; s.uv = uv; s.att = att

class P_:
    def __init__(s, name, items, hulls=(), pivot=(0, 0, 0), collision='complex', notes='', flora=False, recalc=True, ao=True):
        s.name, s.items, s.hulls, s.notes = name, list(items), [np.asarray(h, float) for h in hulls], notes
        s.pivot = np.asarray(pivot, float); s.collision = collision; s.flora = flora; s.recalc = recalc; s.ao = ao

    def scale(s, k):
        """Uniform resize about the origin (before or after localise)."""
        for it in s.items:
            if isinstance(it, Sheet): it.P = it.P * k
            else: it.V = it.V * k
        s.hulls = [h * k for h in s.hulls]; s.pivot = s.pivot * k
        return s

    def localise(s):
        for it in s.items:
            if isinstance(it, Sheet):
                it.P = it.P - s.pivot
                if hasattr(it, 'root'): it.root = np.asarray(it.root, float) - s.pivot
            else:
                it.V = it.V - s.pivot
                if 'root' in it.att: it.att['root'] = np.asarray(it.att['root'], float) - s.pivot
        s.hulls = [h - s.pivot for h in s.hulls]
        return s

def tag(sheets, slot, **kw):
    """Set slot and bend/colour attributes on sheets. kw: phase, root, rnd, dry, thk."""
    for sh in (sheets if isinstance(sheets, (list, tuple)) else [sheets]):
        sh.slot = slot
        for k, v in kw.items():
            setattr(sh, k, v)
    return sheets

def ico(sub=1):
    t = (1 + 5 ** .5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(sub):
        mid = {}; nf = []
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                v = V[a] + V[b]; mid[k] = len(V); V.append(v / np.linalg.norm(v))
            return mid[k]
        for a, b, c in F:
            ab, bc, ca = m(a, b), m(b, c), m(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = nf
    return np.array(V), np.array(F)

def cloudpts(V, n=40):
    V = np.asarray(V, float).reshape(-1, 3)
    i = np.arange(n); z = 1 - 2 * (i + .5) / n; phi = i * 2.399963
    D = np.stack([np.sqrt(1 - z * z) * np.cos(phi), np.sqrt(1 - z * z) * np.sin(phi), z], 1)
    return V[np.unique(np.argmax(V @ D.T, axis=0))]

# ------------------------------------------------------------------ atlas packing
def pack(sheets):
    dims = []
    for s in sheets:
        lu, lv = s.size()
        lu, lv = max(lu, .01) * s.dens, max(lv, .01) * s.dens
        rot = lu < lv
        dims.append(((lv, lu) if rot else (lu, lv)) + (rot,))
    order = sorted(range(len(dims)), key=lambda i: -dims[i][1])
    def attempt(k):
        x, y, row, out = PAD, PAD, 0, [None] * len(dims)
        for i in order:
            w = min(max(6, int(dims[i][0] * k)), ATLAS - 2 * PAD); h = min(max(6, int(dims[i][1] * k)), ATLAS - 2 * PAD)
            if x + w + PAD > ATLAS:
                x, y, row = PAD, y + row + PAD, 0
            if y + h + PAD > ATLAS:
                return None
            out[i] = (x, y, w, h, dims[i][2])
            x += w + PAD; row = max(row, h)
        return out
    lo, hi = .5, 8000.0
    for _ in range(34):
        mid = (lo + hi) / 2
        if attempt(mid): lo = mid
        else: hi = mid
    r = attempt(lo)
    assert r, f'atlas overflow with {len(sheets)} regions'
    return r, lo

# ------------------------------------------------------------------ assembly of one part
def _assemble(part):
    V, F, UV, MS, VI = [], [], [], [], []
    att = {k: [] for k in ('wear', 'cav', 'thk', 'rnd', 'dry', 'moss', 'd', 'phase', 'root')}
    slots = []
    base = 0
    def mat(slot):
        if slot not in slots: slots.append(slot)
        return slots.index(slot)
    for it in part.items:
        if isinstance(it, Sheet):
            nu, nv = it.P.shape[:2]; n = nu * nv
            mi = mat(it.slot)
            uv = None
            if hasattr(it, 'uvx'):
                uv = it.uvx.reshape(-1, 2)
            elif it.slot in PAINTED:
                x, y, w, h, rot = it.rect
                uu, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
                a, b = (vv, uu) if rot else (uu, vv)
                uv = np.stack([(x + .5 + a * (w - 1)) / ATLAS, (y + .5 + b * (h - 1)) / ATLAS], -1).reshape(-1, 2)
            cuts = set(getattr(it, 'cuts', []))
            for i in range(nu - 1):
                for j in range(nv - 1):
                    if j in cuts: continue
                    q = [i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1]
                    F.append([base + k for k in q]); UV.append(None if uv is None else uv[q]); MS.append(mi)
            V.append(it.P.reshape(-1, 3))
            fl = lambda k, d: (it.fields[k].ravel() if k in it.fields else np.full(n, float(getattr(it, k, d))))
            att['wear'].append(it.wear.ravel()); att['cav'].append(it.cav.ravel())
            for k, d in (('thk', .3), ('rnd', .5), ('dry', 0), ('moss', 0), ('d', 0), ('phase', 0)):
                att[k].append(fl(k, d))
            att['root'].append(np.broadcast_to(np.asarray(getattr(it, 'root', (0, 0, 0)), float), (n, 3)))
        else:
            n = len(it.V); mi = mat(it.slot)
            for k, f in enumerate(it.F):
                F.append([base + int(c) for c in f]); UV.append(None if it.uv is None else it.uv[k]); MS.append(mi)
            V.append(it.V)
            for k, d in (('wear', 0), ('cav', 0), ('thk', .3), ('rnd', .5), ('dry', 0), ('moss', 0), ('d', 0), ('phase', 0)):
                att[k].append(np.broadcast_to(np.asarray(it.att.get(k, d), float), (n,)))
            att['root'].append(np.broadcast_to(np.asarray(it.att.get('root', (0, 0, 0)), float), (n, 3)))
        base += n
    V = np.concatenate(V)
    att = {k: np.concatenate(v) for k, v in att.items()}
    key = np.round(V / 2e-5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    Vw = V[first]
    faces, uvs, mats, seen = [], [], [], set()
    invl = inv.tolist()
    for f, uv, mi in zip(F, UV, MS):
        g, keep = [], []
        for c, v in enumerate(f):
            w = invl[v]
            if w not in g:
                g.append(w); keep.append(c)
        if len(g) < 3: continue
        k = frozenset(g)
        if k in seen: continue
        seen.add(k)
        faces.append(g); uvs.append(None if uv is None else uv[keep]); mats.append(mi)
    used = np.zeros(len(Vw), bool)
    for f in faces: used[f] = True
    remap = (np.cumsum(used) - 1).tolist()
    faces = [[remap[i] for i in f] for f in faces]
    idx = np.where(used[inv], np.array(remap)[inv], -1)
    Vw = Vw[used]
    wa = {}
    for k, v in att.items():
        out = np.zeros((len(Vw),) + v.shape[1:])
        ok = idx >= 0
        if k in ('wear', 'cav', 'moss'):
            np.maximum.at(out, idx[ok], v[ok])
        else:
            out[idx[ok][::-1]] = v[ok][::-1]
        wa[k] = out
    # box-projected uv in metres for faces without one
    for n, (f, uv) in enumerate(zip(faces, uvs)):
        if uv is None:
            p = Vw[f]
            nr = np.cross(p[1] - p[0], p[2] - p[0]) + (np.cross(p[2] - p[0], p[3] - p[0]) if len(f) == 4 else 0)
            a = int(np.argmax(np.abs(nr)))
            uvs[n] = p[:, [(1, 2), (0, 2), (0, 1)][a]]
    return Vw, faces, uvs, mats, slots, wa, idx

def _hemi(n):
    i = np.arange(n); u = (i + .5) / n; phi = i * 2.399963; r = np.sqrt(u)
    return np.stack([r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - u)], 1)

def ambient_occlusion(V, N, bvh, dist, cell, rays=14):
    key = np.concatenate([np.round(V / cell).astype(np.int64), np.round(N * 1.6).astype(np.int64)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    H = _hemi(rays)
    occ = np.zeros(len(first))
    up = np.array((0.0, 0.0, 1.0)); xa = np.array((1.0, 0.0, 0.0))
    for a, i in enumerate(first):
        n = N[i]
        t = np.cross(n, up if abs(n[2]) < .9 else xa); t /= math.sqrt(t @ t) or 1
        D = H @ np.array((t, np.cross(n, t), n))
        o = Vector(V[i] + n * .004)
        s = 0.0
        for d in D:
            hit = bvh.ray_cast(o, Vector(d), dist)
            if hit[0] is not None: s += 1.0 - .6 * hit[3] / dist
        occ[a] = s / len(H)
    return occ[inv]

def _write_manifest(entry):
    path = f'{EXPORT}/manifest.json'
    man = json.load(open(path)) if os.path.exists(path) else []
    names = [e['name'] for e in man]
    if entry['name'] in names: man[names.index(entry['name'])] = entry
    else: man.append(entry)
    tmp = path + '.tmp'
    json.dump(man, open(tmp, 'w'), indent=1)
    os.replace(tmp, path)

def export_part(part, r):
    name = part.name
    V, F, UV, MS, slots, A, idx = _assemble(part)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    assert len(me.polygons) == len(F), name
    uvl = me.uv_layers.new(name='UVMap')
    uvl.uv.foreach_set('vector', np.concatenate(UV).astype(np.float32).ravel())
    if part.recalc:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.update()
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    N = np.empty(len(me.vertices) * 3); me.vertex_normals.foreach_get('vector', N); N = N.reshape(-1, 3)
    size = V.max(0) - V.min(0)
    if part.ao is True:
        bvh = BVHTree.FromPolygons([tuple(v) for v in V], F, epsilon=0.0)
        occ = ambient_occlusion(V, N, bvh, float(np.clip(size.max() * .12, .04, 1.2)), float(np.clip(size.max() / 260, .004, .09)))
        ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
        for _ in range(2):
            acc, cnt = occ.copy(), np.ones(len(occ))
            np.add.at(acc, ed[:, 0], occ[ed[:, 1]]); np.add.at(cnt, ed[:, 0], 1)
            np.add.at(acc, ed[:, 1], occ[ed[:, 0]]); np.add.at(cnt, ed[:, 1], 1)
            occ = acc / cnt
    else:
        occ = part.ao(V)
    n1 = fbm(V * 3.1, 401, 3); n2 = fbm(V * 11.0, 402, 2)
    G = np.clip(occ * 1.3 + A['cav'] * .8 + smooth(.55, .85, n1) * .12 + smooth(.62, .9, n2) * .08, 0, 1)
    if part.flora:
        col = np.stack([np.clip(A['thk'], 0, 1), G, np.clip(A['rnd'], 0, 1), np.clip(A['dry'], 0, 1)], 1)
    else:
        col = np.stack([np.clip(A['wear'] * (.55 + .9 * n2), 0, 1), G, np.full(len(V), float(r.uniform(.1, .9))), np.clip(A['moss'], 0, 1)], 1)
    ca = me.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='CORNER')
    ca.data.foreach_set('color', col[lv].astype(np.float32).ravel())
    bend = None
    if part.flora:
        d = A['d'] - A['d'].min()
        d = d / max(d.max(), 1e-6)
        bend = (np.stack([d, A['phase']], 1), A['root'][:, :2], np.stack([A['root'][:, 2], np.zeros(len(V))], 1))
        for nm, data in zip(('UV1', 'UV2', 'UV3'), bend):
            layer = me.uv_layers.new(name=nm, do_init=False)
            layer.data.foreach_set('uv', np.ascontiguousarray(data[lv], np.float32).ravel())
    for s in slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    me.polygons.foreach_set('material_index', np.array(MS, np.int32))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    hobs = []
    for i, pts in enumerate(part.hulls):
        bm = bmesh.new()
        vs = [bm.verts.new(tuple(p)) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=vs)
        junk = list({g for g in res.get('geom_interior', []) + res.get('geom_unused', []) if isinstance(g, bmesh.types.BMVert) and g.is_valid})
        if junk: bmesh.ops.delete(bm, geom=junk, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        hm = bpy.data.meshes.new(f'UCX_{name}_{i:02d}'); bm.to_mesh(hm); bm.free()
        o = bpy.data.objects.new(f'UCX_{name}_{i:02d}', hm)
        bpy.context.scene.collection.objects.link(o); hobs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    for h in hobs: h.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=f'{EXPORT}/{name}.fbx', use_selection=True, object_types={'MESH'}, global_scale=1.0,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='OFF', colors_type='LINEAR', use_mesh_modifiers=False, bake_anim=False, add_leaf_bones=False)
    tris = int(sum(len(f) - 2 for f in F))
    collision = part.collision if part.hulls else 'complex'
    entry = dict(name=name, size_m=[round(float(x), 3) for x in size], tris=tris, slots=slots, collision=collision,
                 ucx=len(hobs), bounds_min_m=[round(float(x), 3) for x in V.min(0)], bend_data=part.flora, notes=part.notes)
    custom = [s for s in slots if s in PAINTED or s.startswith('flora_') or s in ('glass', 'wax', 'honey')]
    if custom: entry['custom_slots'] = custom
    _write_manifest(entry)
    for o in [ob] + hobs: bpy.data.objects.remove(o)
    print(f"BUILT {name:24s} tris {tris:7d} ucx {len(hobs):2d} size {entry['size_m']}", flush=True)
    return G, idx

def build_group(group, parts):
    """Pack atlases for painted slots, export every part, write texture paint inputs."""
    r = rng(group)
    by_slot = {}
    for p in parts:
        for it in p.items:
            if isinstance(it, Sheet) and it.slot in PAINTED and not hasattr(it, 'uvx'):
                by_slot.setdefault(it.slot, []).append(it)
    for slot, sheets in by_slot.items():
        rects, k = pack(sheets)
        for s, rc in zip(sheets, rects): s.rect = rc
        print(f'ATLAS {slot}: {len(sheets)} regions, {k:.0f} px per m', flush=True)
    data = {s: {} for s in by_slot}; meta = {s: [] for s in by_slot}
    for p in parts:
        G, idx = export_part(p, r)
        off = 0
        for it in p.items:
            n = it.P.shape[0] * it.P.shape[1] if isinstance(it, Sheet) else len(it.V)
            ids = idx[off:off + n]; off += n
            if not (isinstance(it, Sheet) and it.slot in by_slot and hasattr(it, 'rect') and not hasattr(it, 'uvx')): continue
            i = len(meta[it.slot]); d = data[it.slot]
            d[f'P{i}'] = (it.P + p.pivot).astype(np.float32)
            d[f'G{i}'] = np.where(ids >= 0, G[ids], .3).reshape(it.P.shape[:2]).astype(np.float32)
            d[f'R{i}'] = it.wear.astype(np.float32)
            for fk, fv in it.fields.items(): d[f'F{i}_{fk}'] = fv.astype(np.float32)
            meta[it.slot].append(dict(i=i, part=p.name, kind=it.kind, rect=it.rect, fields=list(it.fields)))
    for slot in by_slot:
        np.savez(f'{SCRATCH}/{slot}.npz', meta=json.dumps(meta[slot]), **data[slot])
