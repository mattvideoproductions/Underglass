"""Shared helpers for the debris lane: noise, export (same FBX settings as props), hulls, manifest."""
import bpy, bmesh, json, math, os, time, zlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
PROPS = f'{ROOT}/Art/Export/props'
OUT = f'{ROOT}/Art/Export/debris'
os.makedirs(OUT, exist_ok=True)

def seed_of(s): return zlib.crc32(s.encode()) & 0x7fffffff

# ---------------------------------------------------------------- noise
_H = np.random.default_rng(77).random((64, 64, 64))
def vnoise(p, freq=1.0, seed=0):
    q = np.asarray(p, float) * freq + seed * 7.137 + 101.3
    i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _H[(i[..., 0] + dx) % 64, (i[..., 1] + dy) % 64, (i[..., 2] + dz) % 64]
    return out

def fbm(p, freq=1.0, seed=0, oct=3):
    s, a, t = 0, 1.0, 0
    for o in range(oct):
        s = s + a * vnoise(p, freq * 2.03 ** o, seed + 13 * o); t += a; a *= 0.55
    return s / t

def vec_noise(p, freq, seed, oct=2):
    return np.stack([fbm(p, freq, seed + k * 101, oct) - 0.5 for k in range(3)], -1) * 2

# ---------------------------------------------------------------- mesh access
def coords(me):
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); return v.reshape(-1, 3)

def new_object(name, V, F, link=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    me.update()
    ob = bpy.data.objects.new(name, me)
    if link: bpy.context.scene.collection.objects.link(ob)
    return ob

def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)

def is_closed(me):
    bm = bmesh.new(); bm.from_mesh(me)
    bad = sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
    vol = bm.calc_volume(signed=True); bm.free()
    return bad, vol

def box_uv(P, n):
    """P: (k,3) face points, n: face normal -> metres."""
    a = int(np.argmax(np.abs(n)))
    u, v = [(1, 2), (0, 2), (0, 1)][a]
    return P[:, [u, v]]

# ---------------------------------------------------------------- hulls
def hull_data(pts):
    """Convex hull -> (verts (n,3), faces list)."""
    bm = bmesh.new()
    vs = [bm.verts.new(tuple(map(float, p))) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs)
    junk = [g for g in res.get('geom_interior', []) + res.get('geom_unused', []) if isinstance(g, bmesh.types.BMVert) and g.is_valid]
    if junk: bmesh.ops.delete(bm, geom=list(set(junk)), context='VERTS')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    V = np.array([v.co for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return V, F

def decimate_points(pts, n=48):
    """Keep the extreme points in n spread directions so hulls stay light."""
    if len(pts) <= n: return pts
    i = np.arange(n) + .5
    z = 1 - 2 * i / n; r = np.sqrt(1 - z * z); a = i * 2.39996
    D = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
    return pts[np.unique(np.argmax(pts @ D.T, axis=0))]

def shrink_hull(pts, d=0.02):
    V, F = hull_data(pts)
    N = np.zeros_like(V)
    for f in F:
        p = V[f]; n = np.cross(p[1] - p[0], p[2] - p[0]); n /= max(np.linalg.norm(n), 1e-12)
        # one vote per distinct plane direction
        for i in f:
            N[i] += n * (1.0)
    c = V.mean(0)
    # planes pushed in by d: solve for each vertex the offset that satisfies its faces
    out = V.copy()
    for i in range(len(V)):
        ns = []
        for f in F:
            if i in f:
                p = V[f]; n = np.cross(p[1] - p[0], p[2] - p[0]); n /= max(np.linalg.norm(n), 1e-12)
                if not any(np.dot(n, m) > 0.97 for m in ns): ns.append(n)
        A = np.array(ns)
        disp = np.linalg.lstsq(A, -d * np.ones(len(ns)), rcond=0.2)[0]
        L = np.linalg.norm(disp)
        lim = min(3 * d, 0.45 * np.linalg.norm(V[i] - c))
        if L > lim: disp *= lim / L
        out[i] = V[i] + disp
    return out

def sat(a, b):
    """Penetration (depth>0 if overlapping) and axis (from a to b) of two convex hulls (V,F)."""
    (Va, Fa), (Vb, Fb) = a, b
    if np.any(Va.min(0) > Vb.max(0)) or np.any(Vb.min(0) > Va.max(0)): return -1, None
    axes, edges = [], []
    for V, F in (a, b):
        E = []
        for f in F:
            p = V[f]; axes.append(np.cross(p[1] - p[0], p[2] - p[0]))
            E += [p[(k + 1) % len(f)] - p[k] for k in range(len(f))]
        E = np.array(E); E /= np.maximum(np.linalg.norm(E, axis=1), 1e-12)[:, None]
        E *= np.where(E @ np.array([1.0, .7, .3]) < 0, -1, 1)[:, None]
        edges.append(np.unique(np.round(E, 2), axis=0))
    X = np.cross(edges[0][:, None, :], edges[1][None, :, :]).reshape(-1, 3)
    A = np.concatenate([np.array(axes), X])
    L = np.linalg.norm(A, axis=1); A = A[L > 1e-6] / L[L > 1e-6][:, None]
    pa = Va @ A.T; pb = Vb @ A.T
    d1 = pa.max(0) - pb.min(0); d2 = pb.max(0) - pa.min(0)
    d = np.minimum(d1, d2); k = int(np.argmin(d))
    if d[k] <= 0: return float(d[k]), None
    ax = A[k] if d1[k] < d2[k] else -A[k]
    return float(d[k]), ax

def separate(groups, rounds=4, gap=0.005):
    """groups: list (per body) of hull point arrays. Clip hulls of different bodies apart."""
    H = [[hull_data(p) for p in g] for g in groups]
    for r in range(rounds):
        hits = 0
        for i in range(len(H)):
            for j in range(i + 1, len(H)):
                for a in range(len(H[i])):
                    for b in range(len(H[j])):
                        d, ax = sat(H[i][a], H[j][b])
                        if d <= 1e-4: continue
                        hits += 1
                        Va, Vb = H[i][a][0].copy(), H[j][b][0].copy()
                        mid = ((Va @ ax).max() + (Vb @ ax).min()) / 2
                        Va -= np.clip(Va @ ax - (mid - gap), 0, None)[:, None] * ax
                        Vb += np.clip((mid + gap) - Vb @ ax, 0, None)[:, None] * ax
                        for body, k, V in ((i, a, Va), (j, b, Vb)):
                            if np.linalg.matrix_rank(V - V.mean(0), tol=2e-3) == 3:
                                H[body][k] = hull_data(V)
        if not hits: break
    left = 0; worst = 0.0
    for i in range(len(H)):
        for j in range(i + 1, len(H)):
            for a in H[i]:
                for b in H[j]:
                    d, _ = sat(a, b)
                    if d > 0.005: left += 1; worst = max(worst, d)
    return [[h[0] for h in g] for g in H], left, worst

def kmeans(X, k, seed=0, it=20):
    rng = np.random.default_rng(seed)
    C = [X[rng.integers(len(X))]]
    for _ in range(k - 1):
        d = np.min([((X - c) ** 2).sum(1) for c in C], axis=0); C.append(X[np.argmax(d)])
    C = np.array(C)
    for _ in range(it):
        lab = np.argmin(((X[:, None] - C[None]) ** 2).sum(-1), axis=1)
        for j in range(k):
            if (lab == j).any(): C[j] = X[lab == j].mean(0)
    return lab

# ---------------------------------------------------------------- export + manifest
def remove(path, tries=60):
    """An importer may hold an FBX open for a moment; wait for it."""
    for i in range(tries):
        try:
            os.remove(path); return
        except PermissionError:
            time.sleep(2)
    os.remove(path)

def export(name, ob, hulls):
    hobs = []
    for i, h in enumerate(hulls):
        V, F = hull_data(h)
        hobs.append(new_object(f'UCX_{name}_{i:02d}', V, F))
    bpy.ops.object.select_all(action='DESELECT')
    ob.name = name; ob.data.name = name; ob.select_set(True)
    for h in hobs: h.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=f'{OUT}/{name}.fbx', use_selection=True, object_types={'MESH'}, global_scale=1.0,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='FACE', colors_type='LINEAR', use_mesh_modifiers=False, bake_anim=False, add_leaf_bones=False)
    for h in hobs: bpy.data.objects.remove(h)

_PENDING = {}
def record(entry):
    _PENDING[entry['name']] = entry

def entry(name, ob, hulls, notes, custom=(), collision='convex', **extra):
    me = ob.data; me.calc_loop_triangles(); V = coords(me)
    slots = [m.name for m in me.materials]
    e = dict(name=name, size_m=[round(float(x), 3) for x in V.max(0) - V.min(0)], tris=len(me.loop_triangles), slots=slots,
             collision=collision, ucx=len(hulls), bounds_min_m=[round(float(x), 3) for x in V.min(0)], notes=notes, **extra)
    cs = [s for s in slots if s in custom]
    if cs: e['custom_slots'] = cs
    return e

def write_manifest():
    """Merge what this run built into manifest.json; drop entries whose file is gone."""
    path = f'{OUT}/manifest.json'
    man = {a['name']: a for a in json.load(open(path))} if os.path.exists(path) else {}
    man.update(_PENDING)
    man = [man[k] for k in sorted(man) if os.path.exists(f'{OUT}/{k}.fbx')]
    json.dump(man, open(path, 'w'), indent=1)
    return len(man)
