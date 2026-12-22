"""Meshes for the friends lane: bumblebee parts, ant marks, crumbs, the ant island.
bash Tools/blender.sh Tools/art/friends/build.py [only names...]
Blender space: game metres (1 = 100 uu), Z up, +X forward, +Y the animal's left (UE -Y).
Vertex colour RGB is the real colour, A is roughness. Fur UV0 = (strand random, 0 root .. 1 tip)."""
import bpy, bmesh, sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'art', 'life'))
from geo import Sheet, tube, ellipsoid, capr, fbm, vnoise, worley, nz, smooth

OUT = f'{ROOT}/Art/Export/friends'
os.makedirs(OUT, exist_ok=True)
R = np.random.default_rng(7)

# linear colours
BLACK = (.016, .012, .010); GOLD = (.80, .43, .025); WHITE = (.82, .74, .55); DARK = (.030, .018, .012)


def mix(a, b, m):
    m = np.clip(m, 0, 1)[..., None]
    return np.asarray(a) * (1 - m) + np.asarray(b) * m


class Part:
    def __init__(s, name, collision='none'):
        s.name, s.collision = name, collision
        s.V, s.N, s.C, s.U, s.F, s.M, s.slots = [], [], [], [], [], [], []
        s.n = 0

    def slot(s, k):
        if k not in s.slots:
            s.slots.append(k)
        return s.slots.index(k)

    def add(s, V, N, C, U, F, slot):
        k = s.slot(slot)
        s.V.append(V); s.N.append(N); s.C.append(C); s.U.append(U)
        s.F += [[s.n + i for i in f] for f in F]
        s.M += [k] * len(F)
        s.n += len(V)

    def sheet(s, sh, col, slot='shell', rough=.45, uvk=1.0, flip=False):
        """col: rgb tuple or callable(P)->(...,3); rough: float or callable(P)."""
        P = sh.P; nu, nv = P.shape[:2]
        N = sh.outward(P.reshape(-1, 3).mean(0))
        C = col(P) if callable(col) else np.broadcast_to(np.asarray(col, float), (nu, nv, 3))
        A = rough(P) if callable(rough) else np.full((nu, nv), rough)
        lu = np.concatenate([np.zeros((1, nv)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), axis=0)])
        lv = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), axis=1)], 1)
        U = np.stack([lu * uvk, lv * uvk], -1)
        F = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                F.append([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1])
        # wind the faces so they face the way the normals do
        mid = (nu // 2) * (nv - 1) + nv // 3
        f = F[min(mid, len(F) - 1)]
        p = P.reshape(-1, 3)[f]
        fn = np.cross(p[1] - p[0], p[2] - p[0])
        if np.dot(fn, N.reshape(-1, 3)[f].mean(0)) < 0:
            F = [q[::-1] for q in F]
        s.add(P.reshape(-1, 3), N.reshape(-1, 3), np.concatenate([C, A[..., None]], -1).reshape(-1, 4), U.reshape(-1, 2), F, slot)

    def fur(s, roots, normals, lengths, width, cols, lean=(-.5, 0, -.15), lift=.75, slot='fur', curl=.35, segs=4):
        """Thin tapered ribbons standing out of a body; shaded with the body's own normal so the coat reads as a soft volume."""
        n = len(roots)
        if not n:
            return
        nr = nz(normals)
        d = nz(nr * lift + np.asarray(lean) * (1 - lift) + R.normal(0, .26, (n, 3)))
        bend = np.asarray(lean) * curl + R.normal(0, .16, (n, 3))
        L = np.broadcast_to(lengths, (n,))
        side = nz(np.cross(d, R.normal(0, 1, (n, 3))))
        t = np.linspace(0, 1, segs)
        rnd = R.random(n)
        pts = roots[:, None, :] - d[:, None, :] * .002 + d[:, None, :] * (L[:, None] * t)[..., None] + bend[:, None, :] * (L[:, None] * t ** 2)[..., None]
        w = width * (1 - .82 * t ** 1.5)
        a = pts - side[:, None, :] * (w[None, :, None] / 2)
        b = pts + side[:, None, :] * (w[None, :, None] / 2)
        V = np.stack([a, b], 2).reshape(n * segs * 2, 3)
        N = np.repeat(nz(nr * .8 + d * .35), segs * 2, 0)
        shade = 1 + .22 * (rnd - .5) * 2
        C = np.concatenate([np.clip(cols * shade[:, None], 0, 1), np.full((n, 1), .75)], 1)
        C = np.repeat(C, segs * 2, 0)
        U = np.stack([np.repeat(rnd, segs * 2), np.tile(np.repeat(t, 2), n)], 1)
        F = []
        for k in range(n):
            o = k * segs * 2
            for i in range(segs - 1):
                F.append([o + i * 2, o + i * 2 + 1, o + i * 2 + 3, o + i * 2 + 2])
        s.add(V, N, C, U, F, slot)

    def export(s):
        V = np.concatenate(s.V); N = nz(np.concatenate(s.N)); C = np.concatenate(s.C); U = np.concatenate(s.U)
        me = bpy.data.meshes.new(s.name)
        me.from_pydata(V.tolist(), [], s.F)
        lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
        uvl = me.uv_layers.new(name='UVMap')
        uvl.uv.foreach_set('vector', U[lv].astype(np.float32).ravel())
        ca = me.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='CORNER')
        ca.data.foreach_set('color', C[lv].astype(np.float32).ravel())
        for k in s.slots:
            me.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
        me.polygons.foreach_set('material_index', np.array(s.M, np.int32))
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices(N.tolist())
        me.update()
        assert len(me.polygons) == len(s.F), (s.name, len(me.polygons), len(s.F))
        ob = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=f'{OUT}/{s.name}.fbx', use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='OFF', colors_type='LINEAR', use_mesh_modifiers=False, bake_anim=False, add_leaf_bones=False)
        size = V.max(0) - V.min(0)
        tris = sum(len(f) - 2 for f in s.F)
        print(f'BUILT {s.name:22s} tris {tris:7d} size {np.round(size, 3).tolist()} slots {s.slots}', flush=True)
        bpy.data.objects.remove(ob)
        return dict(name=s.name, size_m=[round(float(x), 4) for x in size], slots=s.slots, collision=s.collision)


def surface_points(sh, n, mask=None):
    """n points spread by area over a sheet, with outward normals."""
    P = sh.P; N = sh.outward(P.reshape(-1, 3).mean(0))
    a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    area = .5 * np.linalg.norm(np.cross(c - a, d - b), axis=-1).ravel()
    i = R.choice(len(area), n, p=area / area.sum())
    u, v = R.random(n)[:, None], R.random(n)[:, None]
    nu, nv = a.shape[:2]
    ii, jj = i // nv, i % nv
    def lerp(Q):
        return (Q[ii, jj] * (1 - u) + Q[ii + 1, jj] * u) * (1 - v) + (Q[ii, jj + 1] * (1 - u) + Q[ii + 1, jj + 1] * u) * v
    pts, nrm = lerp(P), nz(lerp(N))
    if mask is not None:
        m = mask(pts, nrm); pts, nrm = pts[m], nrm[m]
    return pts, nrm


# ================================================================ the bumblebee, 0.8 m long (80 uu)
def thorax_colour(P):
    x = P[..., 0] + (fbm(P * 40, 2, 2) - .5) * .045
    c = mix(BLACK, GOLD, smooth(.135, .160, x))                  # the gold collar
    return mix(c, GOLD, (1 - smooth(-.012, .006, x)) * .55)      # a thinner rear fringe


def abdomen_colour(P):
    x = P[..., 0] + (fbm(P * 34, 3, 2) - .5) * .05
    c = mix(BLACK, GOLD, smooth(-.135, -.115, x) * (1 - smooth(-.06, -.04, x)) * 0 + (1 - smooth(-.175, -.155, x)) * smooth(-.275, -.255, x))
    return mix(c, WHITE, 1 - smooth(-.385, -.362, x))


def bee_parts():
    out = []
    # ---- thorax
    th = ellipsoid((.075, 0, .0), (.155, .148, .140), 'thorax', 40, 48, disp=lambda P, *a: (fbm(P * 60, 5, 2) - .5) * .004)
    p = Part('SM_FB_Thorax')
    p.sheet(th, lambda P: thorax_colour(P) * .45, rough=.5, uvk=1)
    pts, nr = surface_points(th, 4200)
    p.fur(pts, nr, R.uniform(.035, .068, len(pts)), .0062, thorax_colour(pts))
    pts, nr = surface_points(th, 130)
    p.fur(pts, nr, R.uniform(.07, .10, len(pts)), .0032, thorax_colour(pts), lift=.9)
    out.append(p)
    # ---- abdomen, its own part so it can pump; pivot at the waist (-.07)
    ab = tube([(-.055, 0, -.005), (-.13, 0, -.012), (-.25, 0, -.035), (-.37, 0, -.072), (-.445, 0, -.108)],
              capr([(0, .045), (.14, .135), (.42, .185), (.72, .160), (.90, .100), (1, .020)], .02, .06),
              capr([(0, .045), (.14, .122), (.42, .165), (.72, .143), (.90, .090), (1, .018)], .02, .06), kind='abdomen', nring=60, nseg=56,
              disp=lambda P, s, a: -.010 * np.exp(-(((s * 5.2) % 1 - .5) / .09) ** 2) * (s > .12) * (s < .86))
    p = Part('SM_FB_Abdomen')
    p.sheet(ab, lambda P: abdomen_colour(P) * .4, rough=.42)
    pts, nr = surface_points(ab, 6800)
    belly = nr[:, 2] < -.6
    ln = R.uniform(.032, .062, len(pts)) * np.where(belly, .55, 1)
    p.fur(pts, nr, ln, .0060, abdomen_colour(pts), lean=(-1, 0, -.1), lift=.68)
    pts, nr = surface_points(ab, 140)
    p.fur(pts, nr, R.uniform(.065, .095, len(pts)), .0030, abdomen_colour(pts), lean=(-1, 0, 0), lift=.8)
    p.sheet(tube([(-.44, 0, -.107), (-.475, 0, -.128)], lambda q: .009 * (1 - q), kind='sting', nring=5, nseg=8), DARK, rough=.2)
    p.V = [v - np.array((-.07, 0, 0)) for v in p.V]
    out.append(p)
    # ---- head: pivot at the neck (.215,0,0)
    head = ellipsoid((.268, 0, -.012), (.072, .100, .098), 'head', 32, 44, disp=lambda P, *a: (fbm(P * 90, 8, 2) - .5) * .004)
    p = Part('SM_FB_Head')
    p.sheet(head, DARK, rough=.36)
    pts, nr = surface_points(head, 1500, lambda P, N: (np.abs(P[:, 1]) < .052) | (P[:, 2] > .045))
    p.fur(pts, nr, R.uniform(.018, .038, len(pts)), .0040, np.where((pts[:, 2] > .05)[:, None], GOLD, BLACK), lean=(.2, 0, .5), lift=.75)
    for sg in (-1, 1):
        ax = np.array([[.80, sg * .55, 0], [-sg * .55, .80, 0], [0, 0, 1]], float)
        eye = ellipsoid((.292, sg * .074, .0), (.036, .032, .064), 'eye', 30, 34, axes=None,
                        disp=lambda P, *a: np.clip(1 - worley(P * 210, 4)[0] * 1.7, 0, 1) * .0016)
        p.sheet(eye, lambda P: mix((.012, .007, .006), (.055, .028, .016), fbm(P * 30, 2, 2) - .2), rough=.06)
        jaw = [(.318, sg * .040, -.072), (.350, sg * .050, -.100), (.362, sg * .026, -.116), (.358, sg * .006, -.116)]
        p.sheet(tube(jaw, lambda q: .020 * (1 - .6 * q), lambda q: .010 * (1 - .5 * q), kind='jaw', nring=20, nseg=12), DARK, rough=.25)
    for dx, dy in ((.30, 0), (.288, .020), (.288, -.020)):
        p.sheet(ellipsoid((dx, dy, .082), (.009, .009, .008), 'ocellus', 8, 10), (.05, .02, .01), rough=.05)
    p.V = [v - np.array((.215, 0, 0)) for v in p.V]
    out.append(p)
    # ---- legs: unit 0.1 m long along +X from the joint
    def seg(name, ra, rb, hair, hlen, col=DARK, claw=False, flat=1.0, basket=False):
        p = Part(name)
        t = tube([(0, 0, 0), (.05, 0, .004 if not claw else .0), (.1, 0, 0)],
                 capr([(0, ra * .8), (.15, ra), (.55, rb * .92), (.88, rb * 1.12), (1, rb * .8)], .12, .12),
                 capr([(0, ra * .8 * flat), (.15, ra * flat), (.55, rb * .92 * flat), (.88, rb * 1.1 * flat), (1, rb * .8 * flat)], .12, .12),
                 kind='leg', nring=22, nseg=14, up=(0, 1, 0) if basket else (0, 0, 1))
        p.sheet(t, col, rough=.3)
        p.sheet(ellipsoid((0, 0, 0), (ra * 1.05,) * 3, 'knee', 10, 12), col, rough=.3)
        if hair:
            pts, nr = surface_points(t, hair, (lambda P, N: np.abs(N[:, 1]) < .75) if basket else None)
            p.fur(pts, nr, R.uniform(.5, 1.2, len(pts)) * hlen, .0026 if not basket else .0024, np.tile(np.array(BLACK) * 1.6, (len(pts), 1)),
                  lean=(1, 0, 0), lift=.6 if not basket else .72, slot='fur', curl=.25, segs=3)
        if claw:
            for k, x in enumerate((.035, .062, .085)):
                p.sheet(ellipsoid((x, 0, 0), (.011, rb * 1.25, rb * 1.25), 'joint', 8, 10), col, rough=.3)
            for sg in (-1, 1):
                p.sheet(tube([(.098, 0, 0), (.114, sg * .010, .002), (.118, sg * .016, -.014)], lambda q: .0038 * (1 - .85 * q), kind='claw', nring=10, nseg=6), (.05, .022, .01), rough=.15)
        out.append(p)
    seg('SM_FB_Femur', .026, .019, 170, .030)
    seg('SM_FB_Tibia', .018, .020, 150, .026)
    seg('SM_FB_TibiaH', .020, .040, 190, .046, flat=.34, basket=True)
    seg('SM_FB_Tarsus', .011, .007, 70, .012, claw=True)
    # ---- antenna: elbowed; pivot at the socket
    p = Part('SM_FB_Scape')
    p.sheet(tube([(0, 0, 0), (.05, 0, .006), (.1, 0, 0)], capr([(0, .010), (.5, .0085), (1, .0105)], .2, .2), kind='scape', nring=16, nseg=12), DARK, rough=.22)
    out.append(p)
    p = Part('SM_FB_Flagellum')
    a = np.array((0., 0, 0))
    for i in range(10):
        b = a + np.array((.0145, 0, -.0007 * i))
        p.sheet(tube([a, (a + b) / 2, b], capr([(0, .0065), (.5, .0092), (1, .0068)], .25, .25), kind='flag', nring=8, nseg=10), DARK, rough=.3)
        a = b
    pts = np.stack([R.uniform(0, .14, 160), np.zeros(160), -R.uniform(0, .003, 160)], 1)
    ang = R.uniform(0, 6.283, 160)
    nr = np.stack([np.zeros(160), np.cos(ang), np.sin(ang)], 1)
    p.fur(pts + nr * .007, nr, .007, .0011, np.tile((.10, .08, .06), (160, 1)), lean=(1, 0, 0), segs=2)
    out.append(p)
    # ---- proboscis segment: unit 0.1 m
    p = Part('SM_FB_Tongue')
    t = tube([(0, 0, 0), (.05, 0, 0), (.1, 0, 0)], capr([(0, .013), (.5, .009), (1, .0065)], .08, .15), kind='tongue', nring=20, nseg=12,
             disp=lambda P, s, a: .0013 * np.sin(s * 70))
    p.sheet(t, (.16, .050, .012), rough=.16)
    pts, nr = surface_points(t, 130, lambda P, N: P[:, 0] > .045)
    p.fur(pts, nr, .009, .0012, np.tile((.45, .22, .06), (len(pts), 1)), lean=(1, 0, 0), segs=2)
    out.append(p)
    # ---- pollen load
    p = Part('SM_FB_Pollen')
    b = ellipsoid((0, 0, 0), (.046, .030, .034), 'pollen', 40, 44, disp=lambda P, *a: (np.clip(1 - worley(P * 150, 6)[0] * 1.5, 0, 1) - .4) * .010 + (fbm(P * 40, 3, 2) - .5) * .012)
    p.sheet(b, lambda P: mix((.75, .24, .004), (.95, .55, .02), fbm(P * 90, 5, 2) * 1.8 - .4), rough=.7)
    pts, nr = surface_points(b, 260)
    p.fur(pts, nr, .006, .0024, np.tile((.92, .50, .02), (len(pts), 1)), lift=1, segs=2)
    out.append(p)
    # ---- wings: flat, root at origin, running out to +Y (left), chord along X
    def wing(name, L, W, sweep, veins_uv):
        nu, nv = 40, 16
        u = np.linspace(0, 1, nu)
        v = np.linspace(0, 1, nv)
        lead = np.interp(u, [0, .15, .5, .8, .93, 1], [.012, .022, .042, .036, .018, -.012]) * W / .15
        trail = np.interp(u, [0, .15, .35, .6, .82, .93, 1], [-.012, -.045, -.092, -.105, -.082, -.052, -.012]) * W / .15
        X = lead[:, None] * (1 - v) + trail[:, None] * v - sweep * u[:, None] ** 2
        Y = u[:, None] * L * np.ones(nv)
        Z = .004 * np.sin(v * 7 + u[:, None] * 9) * u[:, None]
        P = np.stack([X, Y, Z * np.ones_like(X)], -1)
        sh = Sheet(P, 'wing')
        p = Part(name)
        N = np.tile((0., 0, 1), (nu * nv, 1))
        U = np.stack([u[:, None] * np.ones(nv), v[None, :] * np.ones((nu, 1))], -1).reshape(-1, 2)
        F = [[i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j] for i in range(nu - 1) for j in range(nv - 1)]
        p.add(P.reshape(-1, 3), N, np.tile((1, 1, 1, .3), (nu * nv, 1)), U, F, 'wing')
        return p
    out.append(wing('SM_FB_WingF', .50, .17, .02, None))
    out.append(wing('SM_FB_WingH', .34, .12, .03, None))
    # ---- the blur of a beating wing: a fan from the root
    p = Part('SM_FB_Blur')
    nu, nv = 10, 30
    r = np.linspace(.04, .52, nu); a = np.linspace(-1.05, 1.05, nv)
    P = np.stack([-.04 + np.zeros((nu, nv)), r[:, None] * np.cos(a), r[:, None] * np.sin(a) * .85], -1)
    U = np.stack([np.linspace(0, 1, nu)[:, None] * np.ones(nv), np.linspace(0, 1, nv)[None, :] * np.ones((nu, 1))], -1)
    F = [[i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j] for i in range(nu - 1) for j in range(nv - 1)]
    p.add(P.reshape(-1, 3), np.tile((1., 0, 0), (nu * nv, 1)), np.tile((1, 1, 1, .3), (nu * nv, 1)), U.reshape(-1, 2), F, 'blur')
    out.append(p)
    return out


# ================================================================ ant marks, crumbs, drops
def small_parts():
    out = []
    p = Part('SM_FB_Scar')                  # a healed gouge across the head, pale
    p.sheet(tube([(0, -.028, -.006), (.012, -.008, .006), (.028, .014, .005), (.040, .028, -.008)], lambda q: .0085 * np.sin(np.pi * (q * .9 + .05)), kind='scar', nring=20, nseg=8), (.55, .36, .20), rough=.5)
    out.append(p)
    p = Part('SM_FB_Dust')                  # pollen all over a gaster
    pts = []
    while len(pts) < 70:
        v = nz(R.normal(0, 1, 3))
        if v[2] > -.1:
            pts.append(v * (.095, .066, .060))
    for q in pts:
        p.sheet(ellipsoid(tuple(q), (R.uniform(.006, .012),) * 3, 'speck', 6, 8), (.95, .55, .02), rough=.75)
    out.append(p)
    p = Part('SM_FB_Drop')                  # one drop, 0.2 m across
    p.sheet(ellipsoid((0, 0, 0), (.1, .1, .09), 'drop', 28, 36), (1, 1, 1), slot='drop', rough=.02)
    out.append(p)
    for k in range(3):
        p = Part(f'SM_FB_Crumb{"ABC"[k]}', 'convex')
        sh = ellipsoid((0, 0, .11), (.17 - .02 * k, .13, .11), 'crumb', 56, 64,
                       disp=lambda P, *a, k=k: (fbm(P * 11, 10 + k, 3) - .5) * .10 - np.clip(1 - worley(P * 26, 20 + k)[0] * 2.0, 0, 1) * .028 + (fbm(P * 70, 30, 2) - .5) * .010)
        P = sh.P
        P[..., 2] = np.maximum(P[..., 2], .012 + (fbm(P * 30, 4, 2) - .5) * .012)
        p.sheet(sh, lambda P: mix(mix((.66, .43, .17), (.86, .68, .36), fbm(P * 24, 1, 3) * 2 - .5), (.24, .09, .02), smooth(.55, .75, fbm(P * 8, 40 + k, 2)) * smooth(.08, .18, P[..., 2])),
                rough=lambda P: .62 + .25 * fbm(P * 40, 3, 2))
        out.append(p)
    return out


parts = bee_parts() + small_parts()
want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
man = [p.export() for p in parts if not want or p.name in want]
if not want:
    json.dump(man, open(f'{OUT}/manifest.json', 'w'), indent=1)
