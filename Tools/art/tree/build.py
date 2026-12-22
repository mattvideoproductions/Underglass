"""Lemon tree meshes. bash Tools/blender.sh Tools/art/tree/build.py [SM_Name ...]  -> Art/Export/tree/*.fbx + manifest.json"""
import bpy, bmesh, sys, os, json
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, f'{ROOT}/Tools/art/flora'); sys.path.insert(0, HERE)
import numpy as np
import mesh as FM
import lemon
import species as SP
from mathutils import noise, Vector
OUT = f'{ROOT}/Art/Export/tree'; os.makedirs(OUT, exist_ok=True)
FB = {'__file__': f'{ROOT}/Tools/art/flora/build.py', '__name__': 'florabuild'}
exec(compile(open(FB['__file__']).read().replace('\nmain()', '\n'), FB['__file__'], 'exec'), FB)
RNG = np.random.default_rng(17)
def fbm(p, s=1.0, o=4):
    return noise.fractal(Vector((p[0] * s, p[1] * s, p[2] * s)), 1.0, 2.0, o)

class M:
    """Plain mesh: faces with per-corner uv and material, per-vertex colour."""
    def __init__(s, slots): s.slots, s.V, s.C, s.F, s.UV, s.Mi, s.ucx, s.flat = slots, [], [], [], [], [], [], set()
    def v(s, p, col=(0, 0, .5, 0)): s.V.append(tuple(p)); s.C.append(col); return len(s.V) - 1
    def f(s, ids, uv, mat=0): s.F.append(ids); s.UV.append(uv); s.Mi.append(mat)
    def grid(s, P, UV, mat=0, col=None, flip=False):
        R, C = P.shape[:2]; base = len(s.V)
        for r in range(R):
            for c in range(C): s.v(P[r, c], col[r][c] if col is not None else (0, 0, .5, 0))
        for r in range(R - 1):
            for c in range(C - 1):
                ids = [base + r * C + c, base + r * C + c + 1, base + (r + 1) * C + c + 1, base + (r + 1) * C + c]
                uv = [UV[r, c], UV[r, c + 1], UV[r + 1, c + 1], UV[r + 1, c]]
                if flip: ids, uv = ids[::-1], uv[::-1]
                s.f(ids, uv, mat)
    def tube(s, pts, radii, sides=8, mat=0, col=(0, 0, .5, 0), caps=True):
        pts = np.asarray(pts, float); n = len(pts); radii = np.broadcast_to(np.asarray(radii, float), (n,))
        T = FM.nz(np.gradient(pts, axis=0)); N = FM.up_for(T[0])
        P = np.zeros((n, sides + 1, 3)); UV = np.zeros((n, sides + 1, 2)); arc = 0
        for i in range(n):
            if i: arc += np.linalg.norm(pts[i] - pts[i - 1])
            N = FM.up_for(T[i], N); B = np.cross(T[i], N)
            for c in range(sides + 1):
                a = c / sides * 2 * np.pi
                P[i, c] = pts[i] + (N * np.cos(a) + B * np.sin(a)) * radii[i]
                UV[i, c] = (c / sides * 2 * np.pi * radii.max(), arc)
        base = len(s.V); s.grid(P, UV, mat, [[col] * (sides + 1)] * n)
        if caps:
            for i, sg in ((0, -1), (n - 1, 1)):
                ci = s.v(pts[i] + T[i] * sg * radii[i] * .5, col)
                for c in range(sides):
                    a, b = base + i * (sides + 1) + c, base + i * (sides + 1) + c + 1
                    s.f([ci, a, b] if sg < 0 else [ci, b, a], [(0, 0), (.1, 0), (0, .1)], mat)

def export(name, ob, ucx):
    bpy.ops.export_scene.fbx(filepath=f'{OUT}/{name}.fbx', use_selection=False, object_types={'MESH'}, global_scale=1.0,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='OFF', colors_type='LINEAR', add_leaf_bones=False, bake_anim=False)

def plain(name, m, collision):
    me = bpy.data.meshes.new(name); me.from_pydata(m.V, [], m.F); me.update()
    assert len(me.polygons) == len(m.F)
    uv = me.uv_layers.new(name='UVMap', do_init=False)
    uv.data.foreach_set('uv', np.array([u for f in m.UV for u in f], np.float32).ravel())
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    ca.data.foreach_set('color', np.array(m.C, np.float32)[lv].ravel())
    for s in m.slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    me.polygons.foreach_set('material_index', np.array(m.Mi, np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if name in ('SM_BoughSeg',) else None
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for i, cloud in enumerate(m.ucx):
        bm = bmesh.new()
        for p in cloud: bm.verts.new(tuple(p))
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[g for g in res.get('geom_interior', []) if isinstance(g, bmesh.types.BMVert)], context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        hm = bpy.data.meshes.new(f'UCX_{name}_{i:02d}'); bm.to_mesh(hm); bm.free()
        o = bpy.data.objects.new(f'UCX_{name}_{i:02d}', hm); bpy.context.scene.collection.objects.link(o)
    export(name, ob, [])
    V = np.array(m.V); me.calc_loop_triangles()
    return dict(name=name, size_m=[round(float(x), 3) for x in V.max(0) - V.min(0)], tris=len(me.loop_triangles), slots=m.slots, collision=collision)

# ---------------------------------------------------------------- leaves (flora builder: bend data and all)
def flora(name, m, info):
    ob, ucx, P = FB['make_object'](name, m, info)
    export(name, ob, ucx); ob.data.calc_loop_triangles()
    return dict(name=name, size_m=[round(float(x), 3) for x in P.max(0) - P.min(0)], tris=len(ob.data.loop_triangles), slots=m.slots, collision='none')

def leaf(name, variant, seed, **kw):
    m = FM.Mesh(['flora_lemon'])
    m.tube([(0, 0, 0), (.18, 0, .05), (.36, 0, .06)], [.035, .026, .022], sides=6, rect=SP.ATLAS['lemon']['stem'], cap=(False, False))
    FM.blade(m, 'lemon', 'lemon', 2.1, 17, 9, base=(.34, 0, .06), T=(1, 0, kw.get('lift', .02)), variant=variant, d0=.3, seed=seed,
             fold=.20, cup=.10, droop=kw.get('droop', .22), wave=(.018, 4.0, seed), twist=kw.get('twist', .2), relief=(.014, .008), th=(.022, .011))
    return flora(name, m, dict(hang=True, note='lemon leaf, stalk at origin pointing +x'))

def ivyleaf():
    m = FM.Mesh(['flora_ivy'])
    m.tube([(0, 0, 0), (.2, 0, .09), (.42, 0, .1)], [.028, .02, .018], sides=5, rect=SP.ATLAS['ivy']['stem'], cap=(False, False))
    FM.blade(m, 'ivy', 'ivy', .85, 15, 11, base=(.42, 0, .1), T=(1, 0, 0), variant=0, d0=.4, cup=.14, droop=.5, th=(.02, .01), seed=4)
    return flora('SM_IvyLeaf', m, dict(hang=True, note='ivy leaf'))

def blossom():
    m = FM.Mesh(['flora_moonflower'])
    for i in range(5):
        a = i / 5 * 2 * np.pi + RNG.uniform(-.1, .1)
        FM.blade(m, 'moonflower', 'petal', .55, 8, 7, base=(.04 * np.cos(a), .04 * np.sin(a), .1), T=(np.cos(a), np.sin(a), .55), N=(-np.cos(a), -np.sin(a), 1.2),
                 cells=(('petal', 'f', i % 2), ('petal', 'b', i % 2)), curl=-1.3, cup=.25, d0=.2, seed=i, th=(.022, .012), wscale=.75)
    for i in range(8):
        a = i * 2.4; r = .10 + .05 * (i % 3) / 2
        tip = (r * np.cos(a), r * np.sin(a), .34 + .03 * (i % 4))
        m.tube([(0, 0, .1), (tip[0] * .5, tip[1] * .5, .25), tip], [.012, .01, .009], sides=4, rect=SP.ATLAS['moonflower']['filament'])
        m.tube([tip, (tip[0] * 1.1, tip[1] * 1.1, tip[2] + .055)], [.022, .018], sides=6, rect=SP.ATLAS['moonflower']['anther'])
    m.tube([(0, 0, -.14), (0, 0, .02), (0, 0, .12)], [.035, .07, .05], sides=8, rect=SP.ATLAS['moonflower']['stem'])
    return flora('SM_LemonBlossom', m, dict(hang=True, note='lemon blossom'))

# ---------------------------------------------------------------- fruit. Origin at the top of the dry stalk, the fruit hangs below.
def body(m, half_len, rad, centre, rows, cols, mat=0, nipple=1.0, cut=None, seed=0, up=1.0):
    P = np.zeros((rows, cols + 1, 3)); UV = np.zeros((rows, cols + 1, 2)); C = []
    for r in range(rows):
        t = r / (rows - 1); th = t * np.pi if cut is None else np.pi * (.5 + .5 * t)
        line = []
        for c in range(cols + 1):
            ph = c / cols * 2 * np.pi
            z = np.cos(th); q = np.sin(th) ** .92
            q *= 1 + .035 * np.sin(3 * ph + 1) * np.sin(th) + .03 * fbm((np.cos(ph) * q, np.sin(ph) * q, z), 2.1)
            zz = z * half_len + nipple * half_len * .17 * (np.exp(-((th - np.pi) / .2) ** 2) * -1 + .55 * np.exp(-(th / .22) ** 2))
            p = np.array([np.cos(ph) * q * rad, np.sin(ph) * q * rad, zz * up]) + centre
            p += FM.nz(p - centre) * (fbm(p, 14, 3) * .012 + fbm(p + 5, 5, 2) * .02) * rad / .65
            P[r, c] = p; UV[r, c] = (c / cols * 2.0, t * (1.0 if cut is None else .5))
            line.append((np.exp(-(th / .3) ** 2) * .3, .12 * np.exp(-(th / .25) ** 2) + max(0, fbm(p, 3)) * .15, .5 + .3 * fbm(p, 2), 0))
        C.append(line)
    m.grid(P, UV, mat, C, flip=up > 0)

def stalk(m, top, mat, r=.055):
    bend = [(0, 0, 0), (.03, 0, -top * .35), (-.02, .02, -top * .7), (0, 0, -top)]
    m.tube(bend, [r * 1.3, r, r * .9, r * 1.5], sides=8, mat=mat, col=(.5, .3, .5, 0))
    for i in range(5):                                             # the calyx star, dry at the tips
        a = i * 1.257 + .3; d = np.array([np.cos(a), np.sin(a), 0])
        m.tube([np.array([0, 0, -top]) + d * .03, np.array([0, 0, -top - .03]) + d * r * 3.2, np.array([0, 0, -top - .11]) + d * r * 4.6], [r * .9, r * .65, .008], sides=5, mat=mat, col=(.8, .2, .5, 0))

def fruit(name, half_len, rad, rind, rows, cols, stem=.42):
    m = M([rind, 'tree_stalk'])
    stalk(m, stem, 1, .055 if rad > .3 else .03)
    c = np.array([0, 0, -stem - half_len * 1.02])
    body(m, half_len, rad, c, rows, cols, 0, up=1.0)
    pts = []
    for t in (.04, .2, .4, .6, .8, .96):
        th = t * np.pi
        for k in range(10):
            a = k / 10 * 2 * np.pi
            pts.append((np.cos(a) * np.sin(th) * rad, np.sin(a) * np.sin(th) * rad, c[2] + np.cos(th) * half_len))
    m.ucx.append(np.array(pts))
    return plain(name, m, 'hull')

def lemonhalf():
    m = M(['tree_rind', 'tree_pulp'])
    body(m, .84, .65, np.zeros(3), 40, 72, 0, cut=True)
    n = 72; ring = []
    ci = m.v((0, 0, -.015))
    for k in range(n + 1):
        a = k / n * 2 * np.pi; q = .655 * (1 + .03 * np.sin(3 * a + 1))
        ring.append(m.v((np.cos(a) * q, np.sin(a) * q, 0)))
    for k in range(n):
        uv = lambda a, s=1.0: (.5 + .5 * s * np.cos(a), .5 + .5 * s * np.sin(a))
        a0, a1 = k / n * 2 * np.pi, (k + 1) / n * 2 * np.pi
        m.f([ci, ring[k], ring[k + 1]], [(.5, .5), uv(a0), uv(a1)], 1)
    pts = [(np.cos(a) * r, np.sin(a) * r, z) for r, z in ((.64, 0), (.56, -.42), (.3, -.74)) for a in np.linspace(0, 6.28, 11)] + [(0, 0, -.9)]
    m.ucx.append(np.array(pts))
    return plain('SM_LemonHalf', m, 'hull')

# ---------------------------------------------------------------- collision rod, wire, pot, nest, labels
def boughseg():
    m = M(['tree_wire'])
    rings = ((0, .72), (7, .93), (18, 1.0), (82, 1.0), (93, .93), (100, .72))
    P = np.zeros((len(rings), 13, 3)); UV = np.zeros((len(rings), 13, 2)); cloud = []
    for r, (x, k) in enumerate(rings):
        for c in range(13):
            a = c / 12 * 2 * np.pi
            y, z = np.cos(a) * .5 * k, min(np.sin(a), .86) * .5 * k
            P[r, c] = (x / 100, y, z); cloud.append((x / 100, y, z))
    m.grid(P, UV); m.ucx.append(np.array(cloud))
    return plain('SM_BoughSeg', m, 'hull')

def wirelabel():
    m = M(['tree_wire', 'tree_tag'])
    a = np.linspace(0, 2 * np.pi, 64)
    for off, ph in ((0, 0.0), (.09, 1.3)):
        m.tube(np.stack([off + .025 * np.sin(a * 3 + ph), np.cos(a) * .60 * 1.32, np.minimum(np.sin(a), .86) * .60 + .012 * np.sin(a * 7)], -1), .034, sides=8, col=(.3, .6, .5, 0), caps=False)
    m.tube([(.02, -.3, -.55), (.12, -.55, -.75), (.05, -.66, -1.05), (0, -.62, -1.2)], .022, sides=6, col=(.3, .6, .5, 0))
    W, H = 1.5, .75; o = np.array([0, -.62, -1.2])
    for side, mat in ((1, 1), (-1, 1)):
        ids = [m.v(o + (side * .02, x, z)) for x, z in ((-W / 2, -H), (W / 2, -H), (W / 2, 0), (-W / 2, 0))]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if side < 0: ids = [ids[1], ids[0], ids[3], ids[2]]
        m.f(ids, uv, mat)
    return plain('SM_WireLabel', m, 'none')

def tub():
    m = M(['terracotta', 'soil'])
    prof = [(3.3, 0), (3.55, .06), (3.7, .3), (4.55, 7.4), (4.6, 7.7), (5.05, 7.8), (5.12, 8.2), (5.1, 8.9), (4.92, 9.05), (4.6, 9.0), (4.5, 8.7), (4.35, 7.4), (4.3, 6.9)]
    fine = []
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        n = max(2, int(np.hypot(r1 - r0, z1 - z0) / .14))
        fine += [(r0 + (r1 - r0) * i / n, z0 + (z1 - z0) * i / n) for i in range(n)]
    fine.append(prof[-1]); cols = 260
    P = np.zeros((len(fine), cols + 1, 3)); UV = np.zeros((len(fine), cols + 1, 2)); C = []; arc = 0
    crack_a = 4.0                                                   # the crack faces the bench side
    for i, (r, z) in enumerate(fine):
        if i: arc += np.hypot(r - fine[i - 1][0], z - fine[i - 1][1])
        line = []
        for c in range(cols + 1):
            a = c / cols * 2 * np.pi
            ca = crack_a + .16 * fbm((z, 0, 0), .8) + .05 * fbm((z, 3, 0), 3.5) + (z - 5) * .02
            d = (((a - ca + np.pi) % (2 * np.pi)) - np.pi) * r
            depth = np.clip((z - 1.2) / 3, 0, 1); groove = np.exp(-(d / (.035 + .05 * depth)) ** 2) * depth
            d2 = (((a - ca - .22 - (z - 6) * .12 + np.pi) % (2 * np.pi)) - np.pi) * r
            groove = max(groove, np.exp(-(d2 / .03) ** 2) * np.clip(1 - abs(z - 6.2) / 1.1, 0, 1))
            chip = np.clip(1 - ((d / .9) ** 2 + ((z - 9.0) / .8) ** 2), 0, 1) * (1 + fbm((a * 9, z * 4, 0), 1))
            throwing = .018 * np.sin(z * 11 + fbm((z, a, 0), 1) * 3)
            rr = r + throwing + .03 * fbm((np.cos(a) * r, np.sin(a) * r, z), .7) - groove * .22 - chip * .35
            zz = z - chip * .7
            P[i, c] = (np.cos(a) * rr, np.sin(a) * rr, zz); UV[i, c] = (c / cols * 29.0, arc)
            damp = max(0, 1 - z / 2.2)
            line.append((np.clip(groove * 1.2 + chip * 1.5 + (.5 if abs(z - 9) < .15 else 0), 0, 1), np.clip(groove * .9 + damp * .6 + max(0, fbm((a * 3, z, 0), 1)) * .3, 0, 1),
                         .5 + .4 * fbm((a * 4, z, 2), .6), np.clip(damp * 1.1 + fbm((np.cos(a) * 5, np.sin(a) * 5, z), .5) * .9 - .25, 0, 1) if a > 1.0 and a < 3.6 else damp * .7))
        C.append(line)
    m.grid(P, UV, 0, C)
    R, n = 30, 120
    S = np.zeros((R, n + 1, 3)); SU = np.zeros((R, n + 1, 2)); SC = []
    for i in range(R):
        r = 4.45 * (1 - i / (R - 1)) + .02
        line = []
        for c in range(n + 1):
            a = c / n * 2 * np.pi; x, y = np.cos(a) * r, np.sin(a) * r
            z = 7.55 + .5 * (1 - r / 4.45) + .22 * fbm((x, y, 0), .9) + .07 * fbm((x, y, 4), 4)
            S[i, c] = (x, y, z); SU[i, c] = (x, y); line.append((0, max(0, -fbm((x, y, 0), .9)) * .5, .5 + .4 * fbm((x, y, 1), 1.3), max(0, fbm((x, y, 7), .45) * 1.6 - .2)))
        SC.append(line)
    m.grid(S, SU, 1, SC)
    return plain('SM_LemonTub', m, 'complex')

def nest():
    m = M(['tree_twig', 'tree_down'])
    r = np.random.default_rng(3)
    for i in range(520):
        a0 = r.uniform(0, 6.283); z = r.uniform(0, 1) ** 1.3 * .95; R = 1.75 + z * .7 + r.uniform(-.32, .3)
        if z < .2: R = r.uniform(.2, 1.9)
        L = r.uniform(.6, 1.5); pts = []
        for k in range(6):
            a = a0 + (k / 5 - .5) * L
            pts.append((np.cos(a) * (R + .1 * np.sin(k * 2.1 + i)), np.sin(a) * (R + .1 * np.sin(k * 2.1 + i)), .08 + z + .07 * np.sin(k * 1.7 + i * .7) + (k / 5 - .5) * r.uniform(-.25, .25)))
        m.tube(pts, np.linspace(.05, .028, 6) * r.uniform(.7, 1.5), sides=5, mat=0, col=(r.uniform(0, .5), r.uniform(0, .5), r.uniform(0, 1), 0))
    for i in range(420):                                            # soft lining: dry fibres and fluff
        a = r.uniform(0, 6.283); R = np.sqrt(r.uniform(0, 1)) * 1.65
        p = np.array([np.cos(a) * R, np.sin(a) * R, .12 + .35 * (R / 1.65) ** 3 + r.uniform(0, .1)])
        d = FM.nz(r.normal(0, 1, 3) * (1, 1, .25)) * r.uniform(.15, .5)
        m.tube([p, p + d * .5 + (0, 0, .05), p + d], [.014, .012, .004], sides=4, mat=1, col=(.2, 0, r.uniform(0, 1), 0), caps=False)
    m.ucx.append(np.array([(np.cos(a) * rr, np.sin(a) * rr, z) for rr, z in ((2.0, 0), (1.9, .2)) for a in np.linspace(0, 6.28, 14)]))
    for k in range(14):
        a0, a1 = k / 14 * 6.283, (k + 1) / 14 * 6.283
        m.ucx.append(np.array([(np.cos(a) * rr, np.sin(a) * rr, z) for a in (a0, a1) for rr, z in ((1.85, .1), (2.6, .1), (2.55, .95), (2.3, .95))]))
    return plain('SM_Nest', m, 'hull')

def board(name, slot, W, H, stick):
    m = M([slot, 'aged_wood'])
    nx, nz = 40, 20
    for side in (1, -1):
        P = np.zeros((nz, nx, 3)); UV = np.zeros((nz, nx, 2))
        for i in range(nz):
            for j in range(nx):
                u, v = j / (nx - 1), i / (nz - 1)
                P[i, j] = ((u - .5) * W * (1 + .012 * fbm((v * 4, side, 0), 1)), -side * .07 - .1 * np.sin(u * 3.14) * .3, stick + v * H + .02 * fbm((u * 8, v, 0), 1))
                UV[i, j] = (u if side > 0 else 1 - u, v)
        m.grid(P, UV, 0, None, flip=side < 0)
    for x0, x1, z0, z1 in ((-W / 2, W / 2, stick + H - .02, stick + H + .02), (-W / 2, W / 2, stick - .02, stick + .02)):
        m.tube([(x0, 0, (z0 + z1) / 2), (0, -.03, (z0 + z1) / 2), (x1, 0, (z0 + z1) / 2)], .085, sides=8, mat=1)
    for x in (-W / 2, W / 2): m.tube([(x, 0, stick), (x, 0, stick + H)], .085, sides=8, mat=1)
    m.tube([(0, .1, 0), (0, .12, stick * .6), (0, .1, stick + H * .4)], [.05, .16, .14], sides=8, mat=1)
    return plain(name, m, 'complex')

ASSETS = {
    'SM_LemonLeafA': lambda: leaf('SM_LemonLeafA', 0, 2), 'SM_LemonLeafB': lambda: leaf('SM_LemonLeafB', 1, 5, droop=.5, twist=-.45, lift=.14),
    'SM_IvyLeaf': ivyleaf, 'SM_LemonBlossom': blossom,
    'SM_Lemon': lambda: fruit('SM_Lemon', .84, .65, 'tree_rind', 90, 140), 'SM_Fruitlet': lambda: fruit('SM_Fruitlet', .24, .19, 'tree_rindg', 40, 56, .22),
    'SM_LemonHalf': lemonhalf, 'SM_BoughSeg': boughseg, 'SM_WireLabel': wirelabel, 'SM_LemonTub': tub, 'SM_Nest': nest,
    'SM_TubLabel': lambda: board('SM_TubLabel', 'tree_label', 4.2, 2.1, 1.9),
}
def main():
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    want = want or list(ASSETS)
    path = f'{OUT}/manifest.json'; man = {a['name']: a for a in json.load(open(path))} if os.path.exists(path) else {}
    for n in want:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        man[n] = ASSETS[n](); print('BUILT', n, man[n]['tris'], man[n]['size_m'], flush=True)
        json.dump(list(man.values()), open(path, 'w'), indent=1)
main()
