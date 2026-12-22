"""Cuts the exported props into pieces in the original frame.
blender -b --factory-startup -P Tools/art/debris/fracture.py -- [PotMedium PotSmall Cloche Pane Jar Teacup]

A crack web is drawn in polar coordinates round one impact point (radial cracks plus curved cross
cracks, neighbours share every vertex), extruded through the wall into one closed cutter per cell,
and intersected with the real prop mesh, so the pieces partition it exactly. The broken faces are
then roughened by a displacement that depends only on position, so both sides of a crack still match."""
import bpy, bmesh, sys, os, json, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import common as C

TAU = 2 * math.pi

# L: metres per unit of rho (sphere mode: roughly the wall distance from the centre)
CFG = {
 'PotMedium': dict(src='SM_PotMedium', out='SM_FracPotMedium', centre=(0, 0, 2.4), impact=(.75, -.65, .25), L=2.7,
                   segs=[2, 3, 2, 2, 2], r0=.34, far=5.6, mid=(1.9, 3.6), kind='clay', step=.065, lev=8),
 'PotSmall':  dict(src='SM_PotSmall', out='SM_FracPotSmall', centre=(0, 0, 1.55), impact=(-.55, -.8, .1), L=1.75,
                   segs=[2, 2, 2, 2, 2], r0=.26, far=3.7, mid=(1.25, 2.4), kind='clay', step=.055, lev=7),
 'Cloche':    dict(src='SM_Cloche', out='SM_FracCloche', centre=(0, 0, 3.8), impact=(.55, -.8, .3), L=5.0,
                   segs=[3, 3, 2, 3, 3, 2, 3, 3, 2], r0=.45, far=11.0, mid=(2.6, 6.2), bend=.07, kind='glass', step=.11, lev=5),
 'Pane':      dict(src='SM_GlassPane', out='SM_FracPane', plane=True, centre=(.5, 0, 4.0), L=1.0,
                   segs=[1, 2, 1, 2, 1, 1, 3, 1, 2, 1, 1], r0=.3, far=20.0, mid=(1.9, 3.4), bend=.13, kind='glass', step=.11, lev=4),
 'Jar':       dict(src='SM_Jar', out='SM_FracJar', centre=(0, 0, 2.7), impact=(.2, -1, -.1), L=2.1,
                   segs=[2, 3, 2, 2, 3, 2], r0=.28, far=4.8, mid=(1.5, 3.1), kind='glass', step=.07, lev=5),
 'Teacup':    dict(src='SM_Teacup', out='SM_FracTeacup', centre=(0, 0, 1.25), impact=(.1, -1, -.15), L=1.3,
                   segs=[2, 2, 2, 2], r0=.2, far=2.75, mid=(1.15, 1.9), kind='china', step=.045, lev=7),
}
# rough: broken-face relief, chip: depth of spalls at the crack edge, lat: big bends of a crack, jag: fine jitter
KIND = {'clay':  dict(rough=.024, grain=.008, chip=.040, lat=.34, jag=.055, concho=.02, bevel=0.0),
        'china': dict(rough=.012, grain=.004, chip=.022, lat=.16, jag=.025, concho=.02, bevel=0.0),
        'glass': dict(rough=.004, grain=.0, chip=.012, lat=.30, jag=.008, concho=.045, bevel=.012)}


# ---------------------------------------------------------------- source
def load(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f'{C.PROPS}/{name}.fbx', colors_type='LINEAR')
    new = set(bpy.data.objects) - before
    ob = [o for o in new if not o.name.startswith('UCX_')][0]
    for o in new - {ob}: bpy.data.objects.remove(o)
    me = ob.data
    me.transform(ob.matrix_world); ob.matrix_world.identity()
    for s in list(me.materials):
        s.name = s.name.split('.')[0]
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me); bm.free()
    return ob

def shells(me):
    """Vertex index sets of connected components."""
    par = np.arange(len(me.vertices))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b: par[a] = b
    lab = np.array([find(i) for i in range(len(par))])
    return [np.flatnonzero(lab == l) for l in np.unique(lab)]

def keep_verts(ob, idx, name):
    o = ob.copy(); o.data = ob.data.copy(); o.name = name
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    k = set(int(i) for i in idx)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in k], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    return o

def boolean(a, b, op):
    m = a.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = b; m.solver = 'MANIFOLD'; m.material_mode = 'TRANSFER'
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(a.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    a.modifiers.remove(m)
    o = bpy.data.objects.new('r', me); bpy.context.scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- crack web
class Web:
    def __init__(w, cfg, src_bvh, rng, seed):
        w.cfg, w.bvh, w.rng, w.seed = cfg, src_bvh, rng, seed
        w.plane = cfg.get('plane', False)
        w.k = KIND[cfg['kind']]
        w.c = np.array(cfg['centre'], float)
        if not w.plane:
            e3 = np.array(cfg['impact'], float); e3 /= np.linalg.norm(e3)
            e1 = np.cross(e3, [0, 0, 1.0]); e1 /= np.linalg.norm(e1)
            w.E = np.stack([e1, np.cross(e3, e1), e3])
        w.Q = []           # domain vertices (rho, psi)
        w.tan = []         # sideways direction of each vertex (3D), zero at junctions
        w.build()

    def dirs(w, rho, psi):
        rho, psi = np.asarray(rho), np.asarray(psi)
        d = np.stack([np.sin(rho) * np.cos(psi), np.sin(rho) * np.sin(psi), np.cos(rho)], -1)
        return d @ w.E

    def flat(w, q):
        rho, psi = q
        return np.array([w.c[0] + rho * math.cos(psi), 0, w.c[2] + rho * math.sin(psi)])

    def vert(w, rho, psi):
        w.Q.append((rho, psi)); w.tan.append(np.zeros(3))
        return len(w.Q) - 1

    def set_tangents(w, ids):
        pos = [w.flat(w.Q[i]) if w.plane else w.dirs(*w.Q[i]) for i in ids]
        for j in range(1, len(ids) - 1):
            t = pos[j + 1] - pos[j - 1]
            n = np.array([0, 1.0, 0]) if w.plane else pos[j]
            s = np.cross(n, t); l = np.linalg.norm(s)
            if l > 1e-9: w.tan[ids[j]] = s / l

    def build(w):
        cfg, rng, k = w.cfg, w.rng, w.k
        L = cfg['L']; n = len(cfg['segs'])
        step = cfg['step'] / L
        r0 = cfg['r0'] / L
        sp = TAU / n
        w.psi0 = rng.uniform(0, TAU) + np.arange(n) * sp + rng.uniform(-.24, .24, n) * sp
        lim = cfg['far'] / L
        w.bend = rng.uniform(.4, 1.0) * np.ones(n) + rng.uniform(-.45, .45, n)
        w.bend *= np.sign(rng.uniform(-1, 1))
        def psi_of(j, rho):
            rho = np.asarray(rho, float)
            x = np.stack([rho * L, np.full(rho.shape, j * 17.3), np.zeros(rho.shape)], -1)
            lat = (C.fbm(x, .55, w.seed + 1, 2) - .5) * 2 * k['lat'] + (C.fbm(x, 4.5, w.seed + 2, 2) - .5) * 2 * k['jag']
            r_eff = (rho if w.plane else np.sin(np.minimum(rho, math.pi - .001))) * L
            d = lat / np.maximum(r_eff, .9)
            d = np.clip(d, -.22 * sp, .22 * sp)
            fade = np.clip((rho - r0) * L / .5, 0, 1)
            bend = cfg.get('bend', 0) * w.bend[j % n] * np.clip(rho * L / 4.0, 0, 1.3) ** 1.5
            return w.psi0[j % n] + (TAU if j >= n else 0) + d * fade + bend
        # ring cracks of each sector: end radii on both radial cracks
        lo, hi = cfg['mid'][0] / L, cfg['mid'][1] / L
        rings = []
        start = r0 * rng.uniform(.55, 1.5, n)
        for j, m in enumerate(cfg['segs']):
            ends = [(float(start[j]), float(start[(j + 1) % n]))]
            if m == 2:
                base = [rng.uniform(lo, hi)]
            elif m == 3:
                base = [lo * rng.uniform(.72, .95), hi * rng.uniform(.95, 1.1)]
            else:
                base = []
            for b in base:
                ends.append((b * rng.uniform(.86, 1.14), b * rng.uniform(.86, 1.14)))
            f = lim * rng.uniform(.93, 1.05) if not w.plane else lim
            ends.append((f, f * rng.uniform(.94, 1.06) if not w.plane else f))
            rings.append(ends)
        # radial cracks, shared by the two sectors beside them
        radial = []
        for j in range(n):
            need = [e[0] for e in rings[j]] + [e[1] for e in rings[(j - 1) % n]]
            top = max(need)
            grid = np.arange(start[j], min(top, 8.0 / L if w.plane else top), step)
            grid = [g for g in grid if min(abs(g - q) for q in need) > step * .35]
            rr = np.array(sorted(set(grid) | set(need)))
            ids = [w.vert(float(r), float(p)) for r, p in zip(rr, psi_of(j, rr))]
            w.set_tangents(ids)
            radial.append((rr, ids))
        def on_radial(j, a, b):
            rr, ids = radial[j % n]
            sel = [ids[i] for i in range(len(rr)) if a - 1e-9 <= rr[i] <= b + 1e-9]
            return sel
        def vid(j, r):
            rr, ids = radial[j % n]
            return ids[int(np.argmin(np.abs(rr - r)))]
        arcs = []
        for j, ends in enumerate(rings):
            arc = []
            for level, (a, b) in enumerate(ends):
                va, vb = vid(j, a), vid(j + 1, b)
                pa, pb = float(psi_of(j, a)), float(psi_of(j + 1, b))
                far = level == len(ends) - 1
                if w.plane and far:
                    m = max(3, int((pb - pa) / .15))
                else:
                    r_eff = (math.sin(min((a + b) / 2, 3.1)) if not w.plane else (a + b) / 2) * L
                    m = max(2, int((pb - pa) * r_eff / cfg['step']))
                t = np.linspace(0, 1, m + 1)[1:-1]
                sag = rng.uniform(-.16, .16) * (a if level else r0) * (0 if (w.plane and far) else 1)
                if level == 0: sag = rng.uniform(-.2, .2) * r0
                x = np.stack([t * (pb - pa) * max(a, .3) * L, np.full(t.shape, level * 9.1 + j * 31.7), np.zeros(t.shape)], -1)
                jit = ((C.fbm(x, 1.1, w.seed + 5, 2) - .5) * k['lat'] * .9 + (C.fbm(x, 5.0, w.seed + 6, 2) - .5) * 2 * k['jag']) / L
                win = np.clip(np.sin(math.pi * t) * 2.2, 0, 1)
                if w.plane and far: jit = jit * 0
                rho = a + (b - a) * t + (sag * np.sin(math.pi * t) + jit * win) * (0.5 if level == 0 else 1)
                ids = [va] + [w.vert(float(r), float(pa + (pb - pa) * u)) for r, u in zip(rho, t)] + [vb]
                if level and not (w.plane and far): w.set_tangents(ids)
                arc.append(ids)
            arcs.append(arc)
        w.cells = []
        for j, ends in enumerate(rings):
            for s in range(len(ends) - 1):
                a0, b0 = ends[s]; a1, b1 = ends[s + 1]
                loop = on_radial(j, a0, a1)
                loop += arcs[j][s + 1][1:]
                loop += on_radial(j + 1, b0, b1)[::-1][1:]
                loop += arcs[j][s][::-1][1:-1]
                w.cells.append((loop, None))
        for level, apex in ((0, 0), (-1, 1)):
            if level == -1 and w.plane: continue
            loop = []
            for j in range(n):
                arc = arcs[j][level]
                loop += arc[:-1]
                # walk down the next radial crack to where the next sector's arc starts
                end, nxt = arc[-1], arcs[(j + 1) % n][level][0]
                if end != nxt:
                    rr, ids = radial[(j + 1) % n]
                    i0, i1 = ids.index(end), ids.index(nxt)
                    d = 1 if i1 > i0 else -1
                    loop += [ids[i] for i in range(i0, i1, d)]
            w.cells.append((loop, apex))

    # ------------------------------------------------------------ cutters
    def depths(w, i, extra):
        """Levels through the wall for vertex i (extra = apex point)."""
        if w.plane:
            return [-1.0] + list(np.linspace(-.13, .13, w.cfg['lev'])) + [1.0]
        d = w.dirs(*extra) if extra is not None else w.dirs(*w.Q[i])
        o = Vector(w.c.tolist()); dv = Vector(d.tolist())
        hits, t = [], 0.0
        while len(hits) < 6:
            h = w.bvh.ray_cast(o + dv * t, dv, 40)
            if h[0] is None: break
            t += h[3]; hits.append(t); t += 1e-3
        if hits:
            lo, hi = hits[0] - .12, hits[-1] + .12
            hi = min(hi, lo + 1.3)
        else:
            lo, hi = w.cfg['L'] * .85, w.cfg['L'] * 1.15
        return [.12] + list(np.linspace(max(lo, .2), hi, w.cfg['lev'])) + [60.0]

    def cutters(w):
        cache = {}
        def column(i):
            if i not in cache:
                ds = w.depths(i, None)
                m = len(ds)
                t = np.clip((np.arange(m) - 1) / max(m - 3, 1), 0, 1)
                phase = C.vnoise(np.array([i * .11, 0, 0]), 1.0, w.seed + 9) * TAU
                off = w.k['concho'] * (np.sin(t * 5.2 + i * .045 + 1.3) * .75 + (t - .5) ** 2 * 1.6 - .2)
                P = []
                for j, dep in enumerate(ds):
                    if w.plane:
                        p = w.flat(w.Q[i]); p[1] = dep
                    else:
                        p = w.c + w.dirs(*w.Q[i]) * dep
                    if 0 < j < m - 1: p = p + w.tan[i] * off[j]
                    P.append(p)
                cache[i] = P
            return cache[i]
        out = []
        for loop, apex in w.cells:
            loop = [v for k, v in enumerate(loop) if v != loop[k - 1]]
            V, idx = [], {}
            def get(i, j):
                if (i, j) not in idx:
                    idx[i, j] = len(V); V.append(column(i)[j])
                return idx[i, j]
            m = len(column(loop[0]))
            F = []
            for a, b in zip(loop, loop[1:] + loop[:1]):
                x, y = min(a, b), max(a, b)
                for j in range(m - 1):
                    t1 = (get(x, j), get(y, j), get(y, j + 1)); t2 = (get(x, j), get(y, j + 1), get(x, j + 1))
                    if (a, b) != (x, y): t1, t2 = t1[::-1], t2[::-1]
                    F += [t1, t2]
            # closing caps, fanned from the middle of the cell
            if w.plane:
                mid = np.mean([w.flat(w.Q[i]) for i in loop], 0)
                if apex == 0: mid = w.flat((0, 0))
                ends = [mid + (0, -1.0, 0), mid + (0, 1.0, 0)]
            else:
                if apex == 0: d = w.E[2]
                elif apex == 1: d = -w.E[2]
                else:
                    d = np.mean([w.dirs(*w.Q[i]) for i in loop], 0); d /= np.linalg.norm(d)
                ends = [w.c + d * .12, w.c + d * 60.0]
            for p, j, flip in ((ends[0], 0, True), (ends[1], m - 1, False)):
                c = len(V); V.append(p)
                for a, b in zip(loop, loop[1:] + loop[:1]):
                    tri = (get(a, j), get(b, j), c)
                    F.append(tri if not flip else tri[::-1])
            V = np.array(V)
            tri = V[np.array(F)]
            vol = np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6
            if vol < 0: F = [f[::-1] for f in F]
            out.append((V, F))
        return out


def vol_of(me):
    me.calc_loop_triangles()
    V = C.coords(me); t = np.array([l.vertices for l in me.loop_triangles])
    if not len(t): return 0.0
    p = V[t]
    return float(np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6)


def cut(src, cfg, seed):
    rng = np.random.default_rng(seed)
    bm = bmesh.new(); bm.from_mesh(src.data)
    bvh = BVHTree.FromBMesh(bm); bm.free()
    web = Web(cfg, bvh, rng, seed % 9973)
    pieces, extra, bad = [], 0, 0
    for n, (V, F) in enumerate(web.cutters()):
        cu = C.new_object('cutter', V, F)
        cu.data.materials.append(C.mat('__cut'))
        nm, v = C.is_closed(cu.data)
        bad += nm > 0
        o = boolean(src, cu, 'INTERSECT')
        bpy.data.objects.remove(cu)
        if not len(o.data.polygons):
            bpy.data.objects.remove(o); continue
        sh = shells(o.data)
        if len(sh) == 1:
            pieces.append(o)
        else:
            parts = [keep_verts(o, s, 'p') for s in sh]
            for q in parts:
                if vol_of(q.data) < 2e-3: bpy.data.objects.remove(q)
                else: pieces.append(q)
            bpy.data.objects.remove(o)
    return pieces, bad, len(web.cells)


# ---------------------------------------------------------------- finishing a piece
def finish(o, cfg, src_bvh, rnd, seed, mainslot):
    k = KIND[cfg['kind']]
    o.data.calc_loop_triangles()
    n = len(o.data.loop_triangles)
    cap = 9000 if cfg['kind'] == 'glass' else 9800
    if n > cap:
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = cap / n
        dg = bpy.context.evaluated_depsgraph_get()
        o.data = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.clear()
    me = o.data
    names = [m.name for m in me.materials]
    ci = names.index('__cut')
    bm = bmesh.new(); bm.from_mesh(me)
    cutf = bm.faces.layers.int.new('cut')
    for f in bm.faces:
        f[cutf] = int(f.material_index == ci)
        if f[cutf]: f.material_index = mainslot
    bm.normal_update()
    verts = [v for v in bm.verts if any(f[cutf] for f in v.link_faces)]
    if verts:
        P = np.array([v.co for v in verts])
        near = [src_bvh.find_nearest(v.co) for v in verts]
        N = np.array([h[1] for h in near]); dist = np.array([h[3] for h in near])
        D = C.vec_noise(P, 4.2, seed + 1) * k['rough'] * 1.9 + C.vec_noise(P, 14.0, seed + 2, 1) * k['grain']
        # at the skin of the object the crack only moves along the skin, plus spalled chips inward
        skin = np.clip(1 - dist / .05, 0, 1)
        out = np.clip((D * N).sum(1), 0, None)
        D -= (out * skin)[:, None] * N
        spall = np.clip((C.fbm(P, 3.3, seed + 3, 2) - .56) / .14, 0, 1) * k['chip']
        D -= (spall * skin)[:, None] * N
        for v, d in zip(verts, D):
            v.co += Vector(d.tolist())
    bm.normal_update()
    bevelled = False
    if k['bevel']:
        backup = bm.copy()
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0][cutf] != e.link_faces[1][cutf]]
        res = bmesh.ops.bevel(bm, geom=edges, offset=k['bevel'], segments=1, profile=.5, affect='EDGES', clamp_overlap=True)
        for f in res['faces']: f[cutf] = 1
        if any(not e.is_manifold for e in bm.edges):
            bm.free(); bm = backup; cutf = bm.faces.layers.int['cut']
        else:
            backup.free(); bevelled = True
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    # triangulating n-gons can leave a flap of two triangles on the same three corners: drop both
    groups = {}
    for f in bm.faces:
        groups.setdefault(frozenset(f.verts), []).append(f)
    flaps = [f for g in groups.values() if len(g) > 1 for f in g]
    if flaps:
        bmesh.ops.delete(bm, geom=flaps, context='FACES_ONLY')
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for tol in (.0015, .004, .008):
        if all(e.is_manifold for e in bm.edges): break
        bad = list({v for e in bm.edges if not e.is_manifold for f in e.link_faces for v in f.verts})
        bmesh.ops.remove_doubles(bm, verts=bad, dist=tol)
        groups = {}
        for f in bm.faces: groups.setdefault(frozenset(f.verts), []).append(f)
        flaps = [f for g in groups.values() if len(g) > 1 for f in g]
        if flaps: bmesh.ops.delete(bm, geom=flaps, context='FACES_ONLY')
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    # dangling triangles: a free edge on a face that also hangs off a three-way edge
    for _ in range(4):
        fins = [f for f in bm.faces if any(e.is_boundary for e in f.edges) and any(len(e.link_faces) > 2 for e in f.edges)]
        if not fins: break
        bmesh.ops.delete(bm, geom=fins, context='FACES_ONLY')
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    holes = [e for e in bm.edges if e.is_boundary]
    if holes: bmesh.ops.holes_fill(bm, edges=holes, sides=0)
    # enough triangles for the gate
    while sum(len(f.verts) - 2 for f in bm.faces) < 1600:
        es = sorted(bm.edges, key=lambda e: -e.calc_length())[:max(60, len(bm.edges) // 4)]
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a, b = e.link_faces
            e.smooth = e.calc_face_angle(0) < math.radians(30 if a[cutf] != b[cutf] else 55)
    bm.faces.ensure_lookup_table()
    flags = np.array([f[cutf] for f in bm.faces], bool)
    bm.faces.layers.int.remove(bm.faces.layers.int['cut'])
    bm.to_mesh(me); bm.free(); me.update()
    while len(me.materials) > 1 and me.materials[-1].name == '__cut':
        me.materials.pop(index=len(me.materials) - 1)
    # uv + colour on the broken faces only; the outside keeps what the whole prop had
    V = C.coords(me)
    uvl = me.uv_layers[0]
    uv = np.empty(len(me.loops) * 2); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    ca = me.color_attributes['Col']
    assert ca.domain == 'CORNER', ca.domain
    col = np.empty(len(me.loops) * 4); ca.data.foreach_get('color', col); col = col.reshape(-1, 4)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    cav = np.clip(.12 + (C.fbm(V, 5.0, seed + 4) - .35) * 1.1, 0, 1)
    off = np.random.default_rng(seed).random(2) * 3
    for p, is_cut in zip(me.polygons, flags):
        if not is_cut: continue
        li = list(p.loop_indices)
        uv[li] = C.box_uv(V[lv[li]], np.array(p.normal)) + off
        col[li, 0] = 1; col[li, 1] = cav[lv[li]]; col[li, 2] = rnd; col[li, 3] = 0
    uvl.data.foreach_set('uv', uv.astype(np.float32).ravel())
    ca.data.foreach_set('color', col.astype(np.float32).ravel())
    nm, _ = C.is_closed(me)
    return flags, nm, bevelled


def hulls_for(o):
    me = o.data
    V = C.coords(me)
    N = np.array([v.normal for v in me.vertices])
    ext = V.max(0) - V.min(0)
    c = V.mean(0)
    area = sum(p.area for p in me.polygons)
    # spread of face normals tells how curved the piece is
    fn = np.array([p.normal for p in me.polygons]); fa = np.array([p.area for p in me.polygons])
    big = fa > 0
    mean_n = (fn[big] * fa[big, None]).sum(0)
    size = float(np.linalg.norm(ext))
    k = int(np.clip(round(size / 1.1), 2, 5))
    if size < .7: k = 1
    X = np.concatenate([V, N * size * .12], 1)
    # cluster on position so that each hull covers one patch of the shell (both faces)
    lab = C.kmeans(V, k, seed=3)
    out = []
    E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
    for j in range(k):
        m = lab == j
        if not m.any(): continue
        grow = m.copy()
        cross = m[E[:, 0]] != m[E[:, 1]]
        grow[E[cross].ravel()] = True
        pts = V[grow]
        if len(pts) < 4 or np.linalg.matrix_rank(pts - pts.mean(0), tol=5e-3) < 3: continue
        out.append(C.shrink_hull(C.decimate_points(pts, 40), .02))
    if not out: out = [C.shrink_hull(C.decimate_points(V, 40), .02)]
    return out


def run(key):
    cfg = CFG[key]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = load(cfg['src'])
    mainslot = 0
    handle = None
    sh = sorted(shells(src.data), key=len, reverse=True)
    if key == 'Jar':
        body, thread = keep_verts(src, sh[0], 'body'), keep_verts(src, sh[1], 'thread')
        bpy.data.objects.remove(src); src = boolean(body, thread, 'UNION')
        bpy.data.objects.remove(body); bpy.data.objects.remove(thread)
    elif key == 'Teacup':
        body, hd = keep_verts(src, sh[0], 'body'), keep_verts(src, sh[1], 'handle')
        hd.data.materials.clear()
        for m in src.data.materials: hd.data.materials.append(m)
        hd.data.polygons.foreach_set('material_index', np.zeros(len(hd.data.polygons), np.int32))
        cu = body.copy(); cu.data = body.data.copy(); bpy.context.scene.collection.objects.link(cu)
        cu.data.materials.clear(); cu.data.materials.append(C.mat('__cut'))
        cu.data.polygons.foreach_set('material_index', np.zeros(len(cu.data.polygons), np.int32))
        handle = boolean(hd, cu, 'DIFFERENCE')
        hs = sorted(shells(handle.data), key=len, reverse=True)
        if len(hs) > 1:
            h2 = keep_verts(handle, hs[0], 'h2'); bpy.data.objects.remove(handle); handle = h2
        bpy.data.objects.remove(src); bpy.data.objects.remove(cu); bpy.data.objects.remove(hd)
        src = body
    total = vol_of(src.data) + (vol_of(handle.data) if handle else 0)
    bm = bmesh.new(); bm.from_mesh(src.data); src_bvh = BVHTree.FromBMesh(bm); bm.free()
    want = sum(cfg['segs']) + (1 if cfg.get('plane') else 2)
    best = None
    for attempt in range(14):
        pieces, bad, ncell = cut(src, cfg, C.seed_of(key) + attempt * 37)
        vols = [vol_of(p.data) for p in pieces]
        cov = sum(vols) / vol_of(src.data)
        closed = sum(C.is_closed(p.data)[0] for p in pieces)
        tiny = sum(v < .12 * np.median(vols) for v in vols)
        score = abs(1 - cov) * 1000 + closed * 100 + abs(len(pieces) - want) * 3 + tiny + bad * 100
        print(f'  try {attempt}: pieces {len(pieces)}/{want} cover {cov:.4f} open {closed} badcutter {bad} tiny {tiny}', flush=True)
        if best is None or score < best[0]:
            if best:
                for p in best[1]: bpy.data.objects.remove(p)
            best = (score, pieces, attempt)
        else:
            for p in pieces: bpy.data.objects.remove(p)
        if score < 2: break
    pieces = best[1]
    if handle: pieces.append(handle)
    raw = sum(vol_of(p.data) for p in pieces)
    # biggest first
    pieces.sort(key=lambda p: -vol_of(p.data))
    rng = np.random.default_rng(C.seed_of(key))
    seed = C.seed_of(key) % 9973
    all_h, info = [], []
    for i, p in enumerate(pieces):
        if p is handle and '__cut' not in [m.name for m in p.data.materials]:
            p.data.materials.append(C.mat('__cut'))
        flags, nm, bev = finish(p, cfg, src_bvh, float(rng.random()), seed, mainslot)
        all_h.append(hulls_for(p))
        info.append((nm, bev))
    after = sum(vol_of(p.data) for p in pieces)
    all_h, left, worst = C.separate(all_h)
    for f in os.listdir(f'{C.OUT}') if os.path.isdir(C.OUT) else []:
        if f.startswith(cfg['out'] + '_'): C.remove(f'{C.OUT}/{f}')
    tris = []
    for i, (p, h) in enumerate(zip(pieces, all_h)):
        name = f"{cfg['out']}_{i:02d}"
        hs = [C.hull_data(x)[0] for x in h]
        C.export(name, p, hs)
        e = C.entry(name, p, hs, f"Piece of {cfg['src']}, same pivot: spawn at the original's transform.",
                    custom=('glass',), source=cfg['src'], closed=info[i][0] == 0, volume_m3=round(vol_of(p.data), 4))
        C.record(e); tris.append(e['tris'])
    rep = dict(object=key, pieces=len(pieces), source_vol=round(total, 3), cut_vol_ratio=round(raw / total, 4),
               rough_vol_ratio=round(after / total, 4), open_pieces=sum(n > 0 for n, b in info), tris_min=min(tris), tris_max=max(tris),
               hulls=sum(len(h) for h in all_h), hull_overlaps_left=left, worst_overlap_m=round(worst, 3),
               bevelled=sum(b for n, b in info), attempt=best[2])
    os.makedirs((__import__('os').environ.get('UG_SCRATCH','_scratch')+'/debris'), exist_ok=True)
    json.dump(rep, open((__import__('os').environ.get('UG_SCRATCH','_scratch')+f'/debris/frac_{key}.json'), 'w'))
    print('FRAC', json.dumps(rep), flush=True)


if __name__ == '__main__':
    for key in ((sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) or CFG):
        run(key)
        C.write_manifest()
