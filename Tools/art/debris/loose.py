"""Loose things that roll, slide and rock.
blender -b --factory-startup -P Tools/art/debris/loose.py -- [SM_Name ...]

Every object is built at game size from a few closed solids, long axis along X, then settled so the
pivot is the bottom centre. Elongated wood keeps its grain along U."""
import bpy, bmesh, sys, os, json, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import common as C

TAU = 2 * math.pi
ASSETS = {}
def asset(name):
    def deco(fn):
        ASSETS[name] = fn
        return fn
    return deco


class Part:
    """V (n,3), F list of index tuples, mats: slot name or per-face list."""
    def __init__(p, V, F, mat, uv=None):
        p.V = np.asarray(V, float); p.F = [tuple(f) for f in F]
        p.M = [mat] * len(p.F) if isinstance(mat, str) else list(mat)
        p.uv = uv
    def move(p, t): p.V = p.V + np.array(t, float); return p
    def rot(p, axis, ang): p.V = p.V @ np.array(Matrix.Rotation(ang, 3, axis)).T; return p
    def normals(p):
        ob = C.new_object('n', p.V, p.F, link=False)
        N = np.array([v.normal for v in ob.data.vertices]); me = ob.data
        bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
        return N
    def rough(p, amp, freq, seed, oct=3):
        N = p.normals()
        p.V = p.V + N * ((C.fbm(p.V, freq, seed, oct) - .5) * 2 * amp)[:, None]
        return p
    def pits(p, depth, freq, seed, cover=.12):
        N = p.normals()
        n = C.fbm(p.V, freq, seed, 2)
        thr = np.quantile(n, 1 - cover)
        p.V = p.V - N * (np.clip((n - thr) / max(n.max() - thr, 1e-6), 0, 1) ** .6 * depth)[:, None]
        return p


def orient(V, F):
    t = []
    for f in F:
        for k in range(1, len(f) - 1): t.append((f[0], f[k], f[k + 1]))
    p = V[np.array(t)]
    if np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() < 0:
        F = [tuple(f[::-1]) for f in F]
    return F

def loft(rings, mat, caps=True, closed=False, fmat=None):
    """rings (n, k, 3). closed: last ring joins the first (torus)."""
    R = np.asarray(rings, float); n, k = R.shape[:2]
    V = list(R.reshape(-1, 3)); F, M = [], []
    I = lambda i, j: (i % n) * k + j % k
    for i in range(n if closed else n - 1):
        for j in range(k):
            F.append((I(i, j), I(i, j + 1), I(i + 1, j + 1), I(i + 1, j)))
            M.append(fmat(i, j) if fmat else mat)
    if caps and not closed:
        for end, flip in ((0, True), (n - 1, False)):
            c = len(V); V.append(R[end].mean(0))
            for j in range(k):
                f = (I(end, j), I(end, j + 1), c)
                F.append(f[::-1] if flip else f); M.append(fmat(end, j) if fmat else mat)
    V = np.array(V)
    return Part(V, orient(V, F), M)

def circle(k, r=1.0, phase=0.0):
    a = np.arange(k) / k * TAU + phase
    return np.cos(a) * r, np.sin(a) * r

def xrings(xs, ry, rz, k=32, yoff=None, zoff=None, shape=None):
    """Cross sections along X; ry/rz arrays; shape(theta, i) multiplies the radius."""
    xs = np.asarray(xs, float); n = len(xs)
    a = np.arange(k) / k * TAU
    ry = np.broadcast_to(ry, n); rz = np.broadcast_to(rz, n)
    yoff = np.zeros(n) if yoff is None else np.broadcast_to(yoff, n)
    zoff = np.zeros(n) if zoff is None else np.broadcast_to(zoff, n)
    R = np.zeros((n, k, 3))
    for i in range(n):
        m = np.ones(k) if shape is None else shape(a, i)
        R[i, :, 0] = xs[i]
        R[i, :, 1] = np.cos(a) * ry[i] * m + yoff[i]
        R[i, :, 2] = np.sin(a) * rz[i] * m + zoff[i]
    return R

def tube(path, radius, mat, k=16, closed=False, caps=True):
    P = np.asarray(path, float); n = len(P)
    r = np.broadcast_to(radius, n)
    T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.zeros_like(P); up = np.array([0, 0, 1.0])
    if abs(T[0] @ up) > .9: up = np.array([0, 1.0, 0])
    cur = up
    for i in range(n):
        cur = cur - T[i] * (cur @ T[i]); cur /= np.linalg.norm(cur); N[i] = cur
    B = np.cross(T, N)
    ca, sa = circle(k)
    R = P[:, None, :] + (N[:, None, :] * ca[None, :, None] + B[:, None, :] * sa[None, :, None]) * r[:, None, None]
    return loft(R, mat, caps=caps and not closed, closed=closed)

def ico(sub, mat):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    bm.verts.index_update()
    V = np.array([v.co for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return Part(V, F, mat)

def revolve(profile, mat, n=64):
    """profile [(r,z)] from bottom pole to top pole (r=0 at both ends)."""
    P = np.array(profile, float)
    ca, sa = circle(n)
    V = [(0, 0, P[0, 1])]
    for r, z in P[1:-1]:
        V += list(np.stack([ca * r, sa * r, np.full(n, z)], 1))
    V.append((0, 0, P[-1, 1]))
    m = len(P) - 2
    I = lambda i, j: 1 + i * n + j % n
    F = [(0, I(0, j + 1), I(0, j)) for j in range(n)]
    for i in range(m - 1):
        F += [(I(i, j), I(i, j + 1), I(i + 1, j + 1), I(i + 1, j)) for j in range(n)]
    F += [(len(V) - 1, I(m - 1, j), I(m - 1, j + 1)) for j in range(n)]
    V = np.array(V, float)
    return Part(V, orient(V, F), mat)

def densify(pts, step):
    P = np.array(pts, float)
    out = []
    for a, b in zip(P[:-1], P[1:]):
        m = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * t / m for t in range(m)]
    out.append(P[-1])
    return np.array(out)

def smooth_loop(ctrl, sub=10):
    P = np.array(ctrl, float); n = len(P); out = []
    for i in range(n):
        p0, p1, p2, p3 = (P[(i + k - 1) % n] for k in range(4))
        for t in np.linspace(0, 1, sub, endpoint=False):
            out.append(.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.array(out)


def to_obj(p, name='part'):
    ob = C.new_object(name, p.V, p.F)
    slots = []
    for m in p.M:
        if m not in slots: slots.append(m)
    for s in slots: ob.data.materials.append(C.mat(s))
    ob.data.polygons.foreach_set('material_index', np.array([slots.index(m) for m in p.M], np.int32))
    return ob

def csg(a, others, op='UNION'):
    """Boolean a op others (Parts) -> Part."""
    A = to_obj(a, 'A')
    for q in others:
        B = to_obj(q, 'B')
        m = A.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = B; m.solver = 'MANIFOLD'; m.material_mode = 'TRANSFER'
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(A.evaluated_get(dg), depsgraph=dg)
        assert len(me.polygons), 'boolean produced nothing (open input?)'
        A.modifiers.clear(); A.data = me
        bpy.data.objects.remove(B)
    me = A.data
    V = C.coords(me); F = [tuple(p.vertices) for p in me.polygons]
    names = [m.name.split('.')[0] for m in me.materials]
    M = [names[p.material_index] for p in me.polygons]
    bpy.data.objects.remove(A)
    return Part(V, F, M)


# =================================================================== stones and soil bits
def pebble(seed, size, scale, facets):
    rng = np.random.default_rng(seed)
    p = ico(6, 'stone')
    V = p.V
    V *= 1 + ((C.fbm(V, 1.1, seed, 3) - .5) * .7)[:, None]
    for _ in range(facets):                       # water-worn flats
        n = rng.normal(0, 1, 3); n /= np.linalg.norm(n)
        d = rng.uniform(.68, .86)
        over = np.clip(V @ n - d, 0, None)
        V -= (over * .82)[:, None] * n
    p.V = V * np.array(scale) * size / 2
    p.rough(.012 * size, 4.5 / size, seed + 1)
    p.pits(.022 * size, 7 / size, seed + 2, .07)
    p.rough(.004, 16, seed + 3, 1)
    return [p]

@asset('SM_Pebble_A')
def pebble_a(): return dict(parts=pebble(11, .95, (1.15, .9, .7), 4), tris=8000, note='small river pebble')
@asset('SM_Pebble_B')
def pebble_b(): return dict(parts=pebble(23, 1.45, (1.2, .95, .55), 5), tris=10000, note='flat pebble')
@asset('SM_Pebble_C')
def pebble_c(): return dict(parts=pebble(37, 2.0, (1.0, .85, .82), 7), tris=12000, note='angular grit stone')
@asset('SM_Pebble_D')
def pebble_d(): return dict(parts=pebble(41, 2.8, (1.25, .8, .62), 6), tris=14000, note='large oval pebble')

def bark_chip(seed, L, W, T):
    rng = np.random.default_rng(seed)
    nx, k = 90, 72
    xs = np.linspace(-L / 2, L / 2, nx)
    t = (xs / L) + .5
    # ragged broken ends and wandering sides
    wid = W / 2 * (.55 + .45 * np.sin(np.pi * np.clip(t, .08, .92)) ** .5 + (C.fbm(np.stack([xs, xs * 0, xs * 0], 1), 1.4, seed) - .5) * .9)
    thk = T / 2 * (.7 + .6 * C.fbm(np.stack([xs, xs * 0 + 3, xs * 0], 1), 1.0, seed + 1))
    R = np.zeros((nx, k, 3))
    a = np.arange(k) / k * TAU
    ca, sa = np.cos(a), np.sin(a)
    cy = np.sign(ca) * np.abs(ca) ** .45; cz = np.sign(sa) * np.abs(sa) ** .55    # squarish section
    bow = rng.uniform(.06, .16) * T * 2
    for i in range(nx):
        R[i, :, 0] = xs[i]
        R[i, :, 1] = cy * wid[i] + (C.fbm(np.array([xs[i], 0, 0]), .9, seed + 2) - .5) * W * .3
        R[i, :, 2] = cz * thk[i] + bow * np.sin(np.pi * t[i])
    # jagged ends: push each end ring in and out along the grain, fibre by fibre
    for end, s in ((0, 1), (1, .62), (nx - 1, 1), (nx - 2, .62)):
        j = C.fbm(R[end] * np.array([0, 1, 1]), 4.0, seed + 3 + (end > 1), 2)
        R[end, :, 0] += (j - .5) * L * .26 * s * (1 if end < 2 else -1)
    p = loft(R, 'bark')
    N = p.normals()
    V = p.V
    stretched = V * np.array([.12, 1, 1])
    ridge = np.abs(C.fbm(stretched, 5.0, seed + 5, 3) - .5) * 2
    top = np.clip(N[:, 2], 0, 1)
    p.V = V + N * ((ridge - .35) * (.05 + .13 * top))[:, None]
    # flaking layers on the under side
    under = np.clip(-N[:, 2], 0, 1)
    step = np.floor(C.fbm(p.V * np.array([.35, 1, 1]), 1.8, seed + 6, 2) * 9) / 9
    p.V[:, 2] += (step - .5) * .16 * under
    p.pits(.05, 4.0, seed + 7, .08)
    p.rough(.008, 14, seed + 8, 2)
    return [p]

@asset('SM_BarkChip_A')
def bark_a(): return dict(parts=bark_chip(101, 2.6, 1.3, .5), tris=9000, note='mulch bark chip')
@asset('SM_BarkChip_B')
def bark_b(): return dict(parts=bark_chip(202, 3.7, 1.9, .65), tris=11000, note='mulch bark chip, broad')
@asset('SM_BarkChip_C')
def bark_c(): return dict(parts=bark_chip(303, 5.0, 1.5, .8), tris=13000, note='long bark sliver, rocks on its bow')

def perlite(seed, size, scale):
    p = ico(6, 'stone')
    p.V *= 1 + ((C.fbm(p.V, 1.6, seed, 3) - .5) * .75)[:, None]
    p.V = p.V * np.array(scale) * size / 2
    p.rough(.07 * size, 5 / size, seed + 1, 2)
    p.pits(.10 * size, 8 / size, seed + 2, .22)
    p.pits(.035 * size, 18 / size, seed + 3, .18)
    return [p]

@asset('SM_Perlite_A')
def perlite_a(): return dict(parts=perlite(5, .9, (1.1, .95, .85)), tris=8000, note='white porous perlite granule; very light')
@asset('SM_Perlite_B')
def perlite_b(): return dict(parts=perlite(6, 1.35, (1.2, .9, .75)), tris=9000, note='white porous perlite granule; very light')


# =================================================================== seeds
def seed_body(L, W, T, mat, nx=90, k=80, width=None, fmat=None, shape=None, bend=0.0):
    t = .5 - .5 * np.cos(np.linspace(.035, np.pi - .035, nx))
    w = width(t) if width else np.sin(np.pi * t) ** .6
    xs = (t - .5) * L
    R = xrings(xs, np.maximum(w, .015) * W / 2, np.maximum(w, .02) ** .8 * T / 2, k, yoff=bend * (np.sin(np.pi * t) - .6), shape=shape)
    return loft(R, mat, fmat=fmat)

@asset('SM_SeedSunflower')
def sunflower():
    k = 96
    def width(t):                       # teardrop: pointed base at -X, broad round top
        return np.interp(t, [0, .06, .2, .45, .66, .83, .93, 1], [.03, .2, .5, .84, 1.0, .9, .62, .06])
    def shape(a, i):
        ribs = 1 + .022 * np.cos(a * 22) + .05 * np.exp(-((np.abs(np.cos(a)) - 1) / .012) ** 2)
        return ribs
    stripe_at = [0.62, 1.15, 1.57, 2.0, 2.55, 4.1, 4.55, 4.72, 4.9, 5.35]
    def fmat(i, j):
        a = (j + .5) / k * TAU
        wob = .05 * math.sin(i * .09 + j)
        return 'paper' if any(abs(a - s - wob) < (.075 if 3 < i < 82 else .02) for s in stripe_at) else 'dark_wood'
    p = seed_body(3.8, 2.0, 1.15, 'dark_wood', nx=96, k=k, width=width, fmat=fmat, shape=shape)
    p.rough(.012, 3.5, 3); p.rough(.004, 18, 4, 1)
    return dict(parts=[p], tris=12000, note='striped sunflower seed: dark husk with pale stripes as a second slot', grain=True)

@asset('SM_SeedBean')
def bean():
    def width(t): return (np.sin(np.pi * t) ** .42) * (1 - .06 * np.exp(-((t - .5) / .16) ** 2))
    p = seed_body(4.8, 2.7, 1.8, 'dark_wood', nx=100, k=96, width=width, bend=.62)
    p.rough(.022, 1.7, 8); p.rough(.004, 15, 9, 1)
    V = p.V
    xs = np.linspace(-1.15, 1.15, 40)
    path = []
    for x in xs:
        near = V[(np.abs(V[:, 0] - x) < .12) & (np.abs(V[:, 2]) < .14)]
        path.append((x, near[:, 1].min() + .035, 0.0))
    u = np.linspace(-1, 1, 40)
    rad = .13 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) + .012
    scar = tube(path, rad, 'paper', k=20)
    mid = np.array(path)
    scar.V[:, 1] = np.interp(scar.V[:, 0], mid[:, 0], mid[:, 1]) + (scar.V[:, 1] - np.interp(scar.V[:, 0], mid[:, 0], mid[:, 1])) * .55
    groove = tube(np.array(path) - np.array([0, .065, 0]), .022 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) + .004, 'dark_wood', k=8)
    return dict(parts=[p, scar, groove], tris=14000, note='kidney bean with pale hilum scar', grain=True)

@asset('SM_SeedPumpkin')
def pumpkin():
    nx, k = 100, 96
    def width(t):
        return np.interp(t, [0, .03, .1, .25, .45, .65, .82, .93, 1], [.04, .16, .38, .72, .97, 1.0, .82, .52, .05])
    p = seed_body(4.9, 2.9, .72, 'paper', nx=nx, k=k, width=width)
    V = p.V
    t = V[:, 0] / 4.9 + .5
    hw = np.maximum(width(t) * 1.45, .05)
    u = np.abs(V[:, 1]) / hw
    rim = np.exp(-((u - .9) / .055) ** 2)
    groove = np.exp(-((u - .77) / .05) ** 2)
    V[:, 2] *= 1 + .55 * rim * (np.abs(V[:, 2]) > 0) - .28 * groove
    V[:, 2] += np.sign(V[:, 2]) * (.035 * rim - .015 * groove)
    p.rough(.016, 2.2, 12); p.rough(.004, 14, 13, 1)
    return dict(parts=[p], tris=12000, note='flat pumpkin seed with raised rim')

@asset('SM_Acorn')
def acorn():
    # nut along X: tip at +X, cup at -X
    def nut_r(t): return np.interp(t, [0, .08, .22, .45, .65, .8, .9, .955, .985, 1], [.55, .84, .97, 1.0, .95, .8, .58, .3, .09, .06])
    t = np.linspace(0, 1, 90); xs = -2.2 + t * 6.2
    r = nut_r(t) * 2.05
    nut = loft(xrings(xs, r, r, 96, shape=lambda a, i: 1 + .006 * np.cos(a * 34) + (.02 * np.cos(a * 3) if i < 80 else 0)), 'dark_wood')
    nut.rough(.02, 1.2, 21); nut.rough(.004, 12, 22, 1)
    spike = tube(densify([(3.9, 0, 0), (4.18, 0, .02)], .03), np.linspace(.13, .035, 11), 'bark', k=12)
    # cup: thick bowl with overlapping scales
    nx, k = 70, 144
    u = np.linspace(0, 1, nx)
    cx = -3.35 + u * 3.0
    outer = np.interp(u, [0, .05, .2, .45, .7, .9, 1], [.3, .9, 1.65, 2.14, 2.28, 2.24, 2.12])
    a = np.arange(k) / k * TAU
    rows_ = []
    for i in range(nx):
        s = u[i] * 9.0
        ph = (a / TAU * 20 + .5 * (np.floor(s) % 2)) % 1
        scale = (1 - np.abs(ph - .5) * 2) ** .7 * (s % 1) ** .8
        rr = outer[i] + .2 * scale * min(1, u[i] * 5) * (1 if u[i] < .97 else .4)
        rows_.append(np.stack([np.full(k, cx[i]) + .06 * scale, np.cos(a) * rr, np.sin(a) * rr], 1))
    lipx = cx[-1]
    for x, rr in ((lipx + .09, 2.04), (lipx + .05, 1.9), (lipx - .2, 1.82), (lipx - .9, 1.72), (-2.25, 1.35), (-2.55, .7)):
        rows_.append(np.stack([np.full(k, x), np.cos(a) * rr, np.sin(a) * rr], 1))
    cup = loft(np.array(rows_), 'bark')
    cup.rough(.022, 6, 23, 2)
    stalk = tube(densify([(-3.25, 0, 0), (-3.75, .03, .08), (-4.15, .12, .28)], .07), np.linspace(.3, .24, 16), 'bark', k=14)
    stalk.rough(.03, 5, 24)
    for p in (nut, spike, cup, stalk): p.rot('Y', math.radians(-6))
    return dict(parts=[nut, spike, cup, stalk], tris=26000, note='acorn in its scaled cup with stalk stub', grain=True)


# =================================================================== metal
@asset('SM_Nail')
def nail():
    xs = np.concatenate([densify([(-1.5, 0, 0), (1.18, 0, 0)], .03)[:, 0], np.linspace(1.2, 1.5, 9)])
    r = np.full(len(xs), .13)
    tip = xs > 1.18
    r[tip] = .13 * np.clip((1.5 - xs[tip]) / .32, .06, 1)
    grip = (xs > -1.3) & (xs < -.75)
    r[grip] += .007 * np.sign(np.sin(xs[grip] * 75))
    def sq(a, i):
        if xs[i] <= 1.18: return np.ones_like(a)
        return 1 / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))) * .92
    bend = .09 * np.clip((xs + .2) / 1.7, 0, 1) ** 2
    shaft = loft(xrings(xs, r, r, 40, yoff=bend, shape=sq), 'steel')
    head = revolve([(0, -.1), (.2, -.1), (.335, -.055), (.355, -.015), (.345, .03), (.28, .065), (.15, .085), (0, .09)], 'steel', n=48)
    head.rot('Y', math.radians(-90)).rot('X', .3).rot('Z', .07).move((-1.5, 0, 0))
    p = csg(shaft, [head])
    p.pits(.018, 6.5, 31, .16); p.rough(.006, 4, 32); p.rough(.003, 22, 33, 1)
    # rust in patches over scratched steel (there is no rust surface: terracotta, darkened, stands in)
    cen = np.array([p.V[list(f)].mean(0) for f in p.F])
    n = C.fbm(cen * np.array([1.0, 2.2, 2.2]), 3.2, 34, 3)
    p.M = ['steel' if v > np.quantile(n, .78) else 'terracotta' for v in n]
    return dict(parts=[p], tris=60000, note='rusty wire nail, slightly bent, 3 m', dirt=.55)

@asset('SM_Screw')
def screw():
    k = 72
    n = 330
    xs = np.linspace(-1.45, 2.0, n)
    a = np.arange(k) / k * TAU
    R = np.zeros((n, k, 3))
    pitch = .34
    for i, x in enumerate(xs):
        taper = np.clip((2.02 - x) / 1.0, .05, 1)
        core = .27 * taper
        if x < -.55: core, amp = .36, 0.0
        else: amp = .17 * min(1, (x + .55) * 3) * np.clip((2.0 - x) / .6, 0, 1)
        ph = (x / pitch - a / TAU) % 1
        rr = core + amp * np.clip(1 - np.abs(ph - .5) * 2.3, 0, 1) ** 1.25
        R[i] = np.stack([np.full(k, x), np.cos(a) * rr, np.sin(a) * rr], 1)
    shaft = loft(R, 'brass')
    head = revolve([(0, -.45), (.34, -.45), (.45, -.4), (.93, 0.0), (.95, .06), (.91, .12), (.7, .2), (.4, .25), (0, .27)], 'brass', n=72)
    head.rot('Y', math.radians(-90)).move((-1.78, 0, 0))
    box = loft(xrings([-2.4, -1.84], 1.2, .11, 4, shape=lambda a, i: np.full_like(a, 1.0)), 'brass')
    # square slot section from a four sided ring
    bx = np.array([[[x, y, z] for y, z in ((-1.2, -.11), (1.2, -.11), (1.2, .11), (-1.2, .11))] for x in (-2.4, -1.86)])
    box = loft(bx, 'brass'); box.rot('X', .5)
    head = csg(head, [box], 'DIFFERENCE')
    p = csg(shaft, [head])
    p.pits(.01, 7, 41, .08); p.rough(.003, 9, 42)
    return dict(parts=[p], tris=16000, note='slotted countersunk brass wood screw')

@asset('SM_HexNut')
def hexnut():
    k, nz_ = 192, 56
    a = np.arange(k) / k * TAU
    hexr = .55 * math.cos(math.pi / 6) / np.cos((a % (math.pi / 3)) - math.pi / 6)
    H = .46
    rows_ = []
    for z in np.linspace(0, H, nz_):              # outside, going up, with 30 degree chamfers
        cham = .50 + min(z, H - z) * 1.75
        r = np.minimum(hexr, cham)
        rows_.append(np.stack([np.cos(a) * r, np.sin(a) * r, np.full(k, z)], 1))
    def inner(z, grow):
        ph = (z / .085 - a / TAU) % 1
        r = .268 + .034 * np.clip(1.25 - np.abs(ph - .5) * 3, 0, 1) + grow
        return np.stack([np.cos(a) * r, np.sin(a) * r, np.full(k, z)], 1)
    rows_.append(np.stack([np.cos(a) * .36, np.sin(a) * .36, np.full(k, H)], 1))
    for z in np.linspace(H - .045, .045, nz_):
        rows_.append(inner(z, 0))
    rows_.append(np.stack([np.cos(a) * .36, np.sin(a) * .36, np.zeros(k)], 1))
    p = loft(np.array(rows_), 'steel', closed=True)
    p.pits(.012, 8, 51, .1); p.rough(.003, 11, 52)
    return dict(parts=[p], tris=16000, note='threaded hex nut, 1.1 m; the jelly cannot fit through', hulls='ring', dirt=.1)

@asset('SM_Key')
def key():
    mat = 'brass'
    parts = []
    def ring(cx, cy, rx, ry, rad, n=72):
        a = np.linspace(0, TAU, n, endpoint=False)
        return tube(np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a), np.zeros(n)], 1), rad, mat, k=16, closed=True)
    # trefoil bow with a small ring at its heart and curled bridges
    bow = [ring(-1.62, 0, .34, .36, .105), ring(-1.12, .42, .36, .33, .105), ring(-1.12, -.42, .36, .33, .105), ring(-1.13, 0, .16, .16, .075, 48)]
    knobs = []
    for c, r in (((-2.02, 0, 0), .14), ((-1.14, .8, 0), .12), ((-1.14, -.8, 0), .12)):
        s = ico(4, mat); s.V = s.V * r + np.array(c); knobs.append(s)
    def turned(prof, nm=48):
        p = revolve([(0, prof[0][0])] + [(r, x) for x, r in prof] + [(0, prof[-1][0])], mat, n=nm)
        x, y, z = p.V[:, 2].copy(), p.V[:, 1].copy(), -p.V[:, 0]
        p.V = np.stack([x, y, z], 1); p.F = orient(p.V, p.F)
        return p
    shank = turned([(-.92, .17), (-.84, .27), (-.72, .27), (-.66, .17), (-.55, .16), (-.5, .235), (-.4, .235), (-.34, .14), (-.2, .135),
                    (1.55, .135), (1.6, .19), (1.7, .19), (1.74, .14), (1.9, .14), (1.93, .09), (1.99, .085)])
    # the bit: stepped blade below the shank end
    out = [(.82, -.02), (1.55, -.02), (1.55, -.34), (1.66, -.34), (1.66, -.78), (1.44, -.78), (1.44, -.56), (1.3, -.56), (1.3, -.72),
           (1.12, -.72), (1.12, -.52), (1.0, -.52), (1.0, -.78), (.82, -.78)]
    n = len(out)
    rows_ = []
    for z, s in ((-.085, -.022), (-.063, 0), (.063, 0), (.085, -.022)):
        ctr = np.mean(out, 0)
        rows_.append([[x + np.sign(x - ctr[0]) * s, y + np.sign(y - ctr[1]) * s, z] for x, y in out])
    V = np.array(rows_).reshape(-1, 3)
    F = [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))]
    for i in range(3):
        F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    bit = Part(V, orient(V, F), mat)
    p = csg(shank, bow + knobs + [bit])
    ob = to_obj(p, 'rm'); bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for _ in range(3):
        es = [e for e in bm.edges if e.calc_length() > .09]
        if not es: break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.verts.index_update()
    p = Part(np.array([v.co for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces], mat)
    bm.free(); bpy.data.objects.remove(ob)
    p.pits(.009, 9, 61, .08); p.rough(.004, 6, 62)
    return dict(parts=[p], tris=22000, note='ornate padlock key, trefoil bow, stepped bit, 4 m', hulls='key')

@asset('SM_Button')
def button():
    prof = [(0, -.155), (.45, -.17), (.66, -.155), (.77, -.09), (.8, 0), (.775, .085), (.71, .14), (.62, .15), (.55, .105), (.5, .065),
            (.3, .05), (0, .048)]
    p = revolve(prof, 'ceramic', n=128)
    holes = []
    for dx, dy in ((.17, .17), (-.17, .17), (-.17, -.17), (.17, -.17)):
        h = revolve([(0, -.4), (.1, -.4), (.092, -.1), (.09, .02), (.115, .07), (.13, .4), (0, .4)], 'ceramic', n=40)
        holes.append(h.move((dx, dy, 0)))
    p = csg(p, holes, 'DIFFERENCE')
    return dict(parts=[p], tris=9000, note='four hole porcelain button, 1.6 m', hulls='disc')


# ------------------------------------------------------------------- coin
def text_triangles(txt, size):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.calc_loop_triangles()
    V = C.coords(me)[:, :2]; T = np.array([t.vertices for t in me.loop_triangles])
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return V[T] if len(T) else np.zeros((0, 3, 2))

def seg_dist(P, a, b):
    a, b = np.array(a, float), np.array(b, float); d = b - a
    h = np.clip(((P - a) @ d) / max(d @ d, 1e-12), 0, 1)
    return np.linalg.norm(P - a - h[:, None] * d, axis=1)

def tri_mask_dist(P, tris, soft=.025):
    """0..1 coverage of points by triangles with a soft shoulder."""
    out = np.zeros(len(P))
    for t in tris:
        lo, hi = t.min(0) - soft, t.max(0) + soft
        sel = np.flatnonzero(np.all((P >= lo) & (P <= hi), axis=1))
        if not len(sel): continue
        q = P[sel]
        s = []
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            s.append((b[0] - a[0]) * (q[:, 1] - a[1]) - (b[1] - a[1]) * (q[:, 0] - a[0]))
        s = np.array(s)
        inside = np.all(s >= 0, 0) | np.all(s <= 0, 0)
        d = np.minimum(np.minimum(seg_dist(q, t[0], t[1]), seg_dist(q, t[1], t[2])), seg_dist(q, t[2], t[0]))
        v = np.where(inside, 1.0, np.clip(1 - d / soft, 0, 1))
        out[sel] = np.maximum(out[sel], v)
    return out

def legend(P, txt, radius, a0, a1, size, bottom=False):
    out = np.zeros(len(P))
    n = len(txt)
    for i, ch in enumerate(txt):
        if ch == ' ': continue
        a = a0 + (a1 - a0) * (i + .5) / n
        rot = a - math.pi / 2 if not bottom else a + math.pi / 2
        t = text_triangles(ch, size)
        c, s = math.cos(rot), math.sin(rot)
        t = t @ np.array([[c, s], [-s, c]]) + np.array([math.cos(a), math.sin(a)]) * radius
        out = np.maximum(out, tri_mask_dist(P, t, .03))
    return out

def poly_inside_dist(P, poly):
    poly = np.array(poly, float)
    inside = np.zeros(len(P), bool); d = np.full(len(P), 1e9)
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        d = np.minimum(d, seg_dist(P, a, b))
        cond = (a[1] > P[:, 1]) != (b[1] > P[:, 1])
        x = a[0] + (P[:, 1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1] + 1e-12)
        inside ^= cond & (P[:, 0] < x)
    return np.where(inside, d, -d)

def relief_obverse(P, R):
    u = P / R
    h = np.zeros(len(P))
    # young-to-middle head of Victoria, facing left: face, neck, bust and the hair gathered in a bun
    face = [(-.10, .50), (-.20, .42), (-.255, .31), (-.26, .23), (-.285, .17), (-.345, .06), (-.335, .035), (-.29, .025), (-.30, -.01),
            (-.265, -.035), (-.29, -.065), (-.255, -.085), (-.27, -.14), (-.235, -.185), (-.16, -.195), (-.09, -.21), (-.085, -.34),
            (-.14, -.43), (-.30, -.50), (-.27, -.60), (-.05, -.645), (.22, -.62), (.40, -.52), (.27, -.44), (.17, -.34), (.19, -.19),
            (.30, -.10), (.36, .05), (.37, .21), (.30, .38), (.18, .49), (.04, .535)]
    d = poly_inside_dist(u, face)
    body = np.clip(d / .13, 0, 1)
    h += np.sqrt(np.clip(1 - (1 - body) ** 2, 0, 1)) * .62
    bun = np.hypot((u[:, 0] - .37) / .17, (u[:, 1] - .07) / .19)
    h = np.maximum(h, np.sqrt(np.clip(1 - bun ** 2, 0, 1)) * .72)
    # hair: combed strands above the ear and coils in the bun
    hair = (poly_inside_dist(u, [(-.2, .42), (-.1, .5), (.04, .535), (.18, .49), (.3, .38), (.37, .21), (.36, .05), (.25, -.02), (.12, .06), (.07, .2), (-.05, .33)]) > 0)
    flow = np.hypot(u[:, 0] + .02, u[:, 1] - .04)
    h += hair * (.075 * np.sin(flow * 130 + np.arctan2(u[:, 1], u[:, 0]) * 9) + .07)
    h += (bun < 1) * .08 * np.sin(np.arctan2(u[:, 1] - .07, u[:, 0] - .37) * 7 + bun * 14)
    band = np.abs(np.hypot(u[:, 0] + .03, u[:, 1] - .01) - .43)
    h += np.where((d > 0) & (u[:, 1] > .2), np.clip(1 - band / .022, 0, 1) * .14, 0)
    for c, rx, ry, amp in (((-.205, .165), .045, .022, -.13), ((-.205, .2), .07, .016, .08), ((.06, .03), .05, .075, .12), ((.06, .03), .022, .04, -.11),
                           ((-.245, -.062), .04, .012, -.08), ((-.14, -.02), .09, .10, .07), ((-.29, .03), .03, .02, .06)):
        q = np.hypot((u[:, 0] - c[0]) / rx, (u[:, 1] - c[1]) / ry)
        h += np.where(d > 0, amp * np.clip(1 - q ** 2, 0, 1), 0)
    h += np.where((d > 0) & (u[:, 1] < -.43), .07 * np.sin((u[:, 0] * .7 + u[:, 1]) * 75), 0)
    letters = legend(P, 'VICTORIA D G', R * .775, math.radians(215), math.radians(95), R * .125)
    letters = np.maximum(letters, legend(P, 'BRITT REG F D', R * .775, math.radians(85), math.radians(-35), R * .125))
    h = np.maximum(h, letters * .45)
    date = legend(P, '1873', R * .77, math.radians(250), math.radians(290), R * .12, bottom=True)
    return np.maximum(h, date * .45)

def relief_reverse(P, R):
    u = P / R
    h = np.zeros(len(P))
    # Britannia seated with shield and trident, simplified by the wear
    for c, rx, ry, amp in (((0, .24), .075, .09, .6), ((0, .34), .09, .05, .45), ((.0, .02), .12, .2, .55), ((-.03, -.17), .27, .13, .55),
                           ((.2, -.14), .17, .24, .7), ((-.16, -.3), .1, .13, .4), ((0, -.36), .38, .045, .35)):
        q = np.hypot((u[:, 0] - c[0]) / rx, (u[:, 1] - c[1]) / ry)
        h = np.maximum(h, amp * np.sqrt(np.clip(1 - q ** 2, 0, 1)))
    q = np.hypot((u[:, 0] - .2) / .15, (u[:, 1] + .14) / .22)
    h += np.clip(1 - np.abs(q - .82) / .12, 0, 1) * .2
    for a, b in (((-.34, -.36), (-.16, .46)), ((-.22, .33), (-.11, .36)), ((-.215, .35), (-.2, .45)), ((-.11, .37), (-.09, .47)), ((-.04, .1), (-.22, .12))):
        h = np.maximum(h, .45 * np.clip(1 - seg_dist(u, a, b) / .022, 0, 1) ** .5)
    h = np.maximum(h, .45 * legend(P, 'FARTHING', R * .745, math.radians(145), math.radians(35), R * .15))
    return h

@asset('SM_Coin')
def coin():
    R, T = 3.35, .34
    K = 120
    pts = [(0.0, 0.0)]; start = [0]
    for k in range(1, K + 1):
        start.append(len(pts))
        a = np.arange(6 * k) / (6 * k) * TAU
        pts += list(np.stack([np.cos(a) * R * k / K, np.sin(a) * R * k / K], 1))
    P = np.array(pts); n = len(P)
    F = []
    for k in range(K):
        na, nb = max(1, 6 * k), 6 * (k + 1)
        ia = lambda i: start[k] + (i % (6 * k) if k else 0)
        ib = lambda j: start[k + 1] + j % nb
        if k == 0:
            F += [(0, ib(j), ib(j + 1)) for j in range(nb)]
            continue
        i = j = 0
        while i < na or j < nb:
            if j < nb and (i >= na or (j + 1) / nb <= (i + 1) / na):
                F.append((ia(i), ib(j), ib(j + 1))); j += 1
            else:
                F.append((ia(i), ib(j), ia(i + 1))); i += 1
    r = np.linalg.norm(P, axis=1) / R
    a = np.arctan2(P[:, 1], P[:, 0])
    rim = np.clip(1 - np.abs(r - .955) / .042, 0, 1) ** .4
    beads = np.clip(1 - np.hypot((r - .88) * R / .07, (((a / TAU * 110) % 1) - .5) * TAU * R * .88 / 110 / .07), 0, 1) ** .5
    wear = .75 + .5 * C.fbm(np.concatenate([P, np.zeros((n, 1))], 1), .7, 71)
    top = np.maximum(np.maximum(relief_obverse(P, R) * wear * .24, rim * .11), beads * .065)
    bot = np.maximum(np.maximum(relief_reverse(P, R) * wear * .17, rim * .11), beads * .055)
    round_off = np.clip((r - .97) / .03, 0, 1) ** 2 * .05
    Vt = np.concatenate([P, (T / 2 - .07 + top - round_off)[:, None]], 1)
    Vb = np.concatenate([P, (-T / 2 + .07 - bot + round_off)[:, None]], 1)
    Vb[:, 0] *= -1                      # the reverse reads correctly when flipped
    V = np.concatenate([Vt, Vb])
    Fa = [tuple(f) for f in F]
    mirror = start[K]
    # match each bottom rim vertex with the mirrored top one
    m = 6 * K
    Fb = [(f[0] + n, f[1] + n, f[2] + n) for f in Fa]      # mirroring in x already flips the winding
    edge = []
    for i in range(m):
        t0, t1 = mirror + i, mirror + (i + 1) % m
        b0 = n + mirror + (m // 2 - i) % m; b1 = n + mirror + (m // 2 - i - 1) % m
        edge.append((t0, b0, b1, t1))
    F_all = Fa + Fb + edge
    p = Part(V, orient(V, F_all), 'brass')
    p.rough(.004, 2.5, 72); p.pits(.012, 3.0, 73, .06)
    return dict(parts=[p], tris=38000, note='worn Victorian farthing, 6.7 m; head side up, Britannia under', hulls='disc', relief=True)


# =================================================================== shell
@asset('SM_ShellSmall')
def shell():
    turns, nth, k = 4.3, 520, 72
    b = math.log(1.85) / TAU
    th = np.linspace(0, turns * TAU, nth)
    R = np.exp(b * (th - th[-1]))               # 1 at the mouth
    a = np.arange(k) / k * TAU
    def station(i, shrink):
        t = th[i]
        rad = np.array([math.cos(t), math.sin(t), 0.0]); up = np.array([0, 0, 1.0])
        rr = R[i] * .56 * shrink
        grow = 1 + .011 * math.sin(t * 23) + .007 * math.sin(t * 57 + 1.3)
        flare = 1 + .10 * max(0, (i - nth + 14) / 14) ** 2
        c = rad * R[i] * .66 + up * (1.05 * (1 - R[i]))
        return c + (rad[None] * np.cos(a)[:, None] + up[None] * (np.sin(a)[:, None] * .9)) * rr * grow * flare
    outer = [station(i, 1.0) for i in range(nth)]
    wall = lambda i: max(.035, R[i] * .075)
    inner = [station(i, 1 - wall(i) / (R[i] * .56)) for i in range(nth - 1, int(nth * .35), -1)]
    lip = []
    mouth_o, mouth_i = station(nth - 1, 1.0), station(nth - 1, 1 - wall(nth - 1) / (R[-1] * .56))
    tang = np.array([-math.sin(th[-1]), math.cos(th[-1]), 0])
    lip = [mouth_o * .7 + mouth_i * .3 + tang * .03, mouth_o * .3 + mouth_i * .7 + tang * .03]
    rows_ = np.array(outer + lip + inner)
    def fmat(i, j):
        if i >= nth - 1: return 'ceramic'
        ang = (j + .5) / k * TAU
        wob = .03 * math.sin(i * .21) + .02 * math.sin(i * .057 + 2)
        for c, w in ((1.55, .10), (.92, .17), (.28, .09), (5.35, .2)):
            if abs(ang - c - wob) < w * (.55 + .45 * min(1, i / 250)): return 'dark_wood'
        return 'ceramic'
    p = loft(rows_, 'ceramic', fmat=fmat)
    p.V *= 1.02
    p.rough(.004, 9, 81, 2)
    p.rot('Z', math.radians(-55)).rot('X', math.radians(24)).rot('Y', math.radians(-16))
    ext = p.V.max(0) - p.V.min(0)
    p.V *= 2.4 / max(ext[0], ext[1])
    return dict(parts=[p], tris=30000, note='empty banded snail shell, open mouth, 2.4 m across')


# =================================================================== wood
def splinter(seed, L, W, T):
    rng = np.random.default_rng(seed)
    def fibre(x0, x1, cy, cz, ry, rz, lift0, lift1, sd, tip0=.02, tip1=.02):
        n, k = 46, 6
        t = np.linspace(0, 1, n)
        xs = x0 + (x1 - x0) * t
        env = np.minimum(np.clip(t / .3, 0, 1) ** .8 * (1 - tip0) + tip0, np.clip((1 - t) / .36, 0, 1) ** .9 * (1 - tip1) + tip1)
        a = np.arange(k) / k * TAU + rng.uniform(0, 1)
        corner = rng.uniform(.65, 1.3, k)
        R = np.zeros((n, k, 3))
        for i in range(n):
            wob = (C.fbm(np.array([xs[i], sd, 0]), 1.3, seed) - .5)
            peel = lift0 * max(0, 1 - t[i] / .45) ** 2 + lift1 * max(0, (t[i] - .55) / .45) ** 2
            R[i, :, 0] = xs[i]
            R[i, :, 1] = cy + wob * ry * 1.2 + np.cos(a) * ry * corner * env[i] * (1 + (C.fbm(np.array([xs[i] * 2, sd, 1]), 1.5, seed) - .5) * .7)
            R[i, :, 2] = cz + peel + np.sin(a) * rz * corner * env[i]
        return loft(R, 'aged_wood')
    h = L / 2
    core = fibre(-h * .82, h * .72, 0, 0, W * .34, T * .34, 0, 0, 1, .25, .12)
    others = [fibre(-h, h * rng.uniform(.25, .5), W * .2, T * .08, W * .2, T * .24, rng.uniform(0, .15), 0, 2),
              fibre(-h * rng.uniform(.5, .7), h, -W * .12, T * .04, W * .2, T * .22, 0, rng.uniform(.02, .1), 3),
              fibre(-h * .55, h * rng.uniform(.6, .85), W * .12, -T * .12, W * .22, T * .2, 0, 0, 4),
              fibre(-h * rng.uniform(.88, .97), -h * .05, -W * .24, -T * .06, W * .13, T * .17, -T * .45, 0, 5),
              fibre(h * .02, h * rng.uniform(.82, .93), W * .26, T * .1, W * .1, T * .14, 0, T * .7, 6),
              fibre(-h * .25, h * .42, -W * .02, T * .24, W * .12, T * .14, 0, T * .25, 7)]
    p = csg(core, others)
    ob = to_obj(p, 'rs'); bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for _ in range(4):
        es = [e for e in bm.edges if e.calc_length() > .075]
        if not es: break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.verts.index_update()
    p = Part(np.array([v.co for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces], 'aged_wood')
    bm.free(); bpy.data.objects.remove(ob)
    # grain grooves running along the length
    N = p.normals()
    g = np.abs(C.fbm(p.V * np.array([.1, 1, 1]), 13, seed + 4, 2) - .5)
    p.V -= N * (np.clip(1 - g / .06, 0, 1) * .022)[:, None]
    p.rough(.006, 11, seed + 5, 1)
    return [p]

@asset('SM_Splinter_A')
def splinter_a(): return dict(parts=splinter(91, 3.2, .62, .36), tris=7000, note='torn wood splinter', grain=True)
@asset('SM_Splinter_B')
def splinter_b(): return dict(parts=splinter(97, 5.1, .8, .5), tris=9000, note='long torn wood splinter', grain=True)

@asset('SM_Match')
def match():
    k = 64
    def square(a, i): return (np.abs(np.cos(a)) ** 7 + np.abs(np.sin(a)) ** 7) ** (-1 / 7)
    xs = np.linspace(-1.75, 1.3, 120)
    t = (xs + 1.75) / 3.05
    h = np.full(len(xs), .16); h[0] = .12; h[1] = .15
    burnt = np.clip((t - .62) / .38, 0, 1)
    h = h * (1 - .3 * burnt ** 1.5)
    curl = .34 * burnt ** 2
    R = xrings(xs, h, h, k, zoff=curl, shape=square)
    stick = loft(R, 'aged_wood', fmat=lambda i, j: 'soil' if t[min(i, 119)] + .05 * math.sin(j * .7) + .03 * math.sin(j * 1.9) > .72 else ('dark_wood' if t[min(i, 119)] + .03 * math.sin(j * 1.3) > .62 else 'aged_wood'))
    V = stick.V
    b = np.clip((V[:, 0] - .3) / 1.0, 0, 1)
    crack = np.abs(C.fbm(V * np.array([3.5, 1, 1]), 4, 111, 2) - .5)
    stick.V[:, 2] -= np.where(crack < .05, .02 * b, 0)
    stick.rough(.006, 8, 112, 2)
    # what is left of the head: a charred, shrunken bulb
    head = ico(5, 'soil')
    head.V *= 1 + ((C.fbm(head.V, 2.6, 113, 3) - .5) * .7)[:, None]
    head.V = head.V * np.array([.3, .17, .17]) + np.array([1.45, 0, .34])
    head.pits(.05, 9, 114, .25)
    return dict(parts=[stick, head], tris=14000, note='spent match, charred and curled at the head end, 3.5 m', grain=True)

@asset('SM_Pencil')
def pencil():
    k = 144
    a = np.arange(k) / k * TAU
    ap = 1.12
    hexr = ap / np.cos((a % (math.pi / 3)) - math.pi / 6)
    hexr = np.minimum(hexr, ap * 1.115)          # rounded corners
    lead = .36
    rows_, kinds = [], []
    def row(x, r, kind):
        rows_.append(np.stack([np.broadcast_to(x, k), np.cos(a) * r, np.sin(a) * r], 1)); kinds.append(kind)
    x0, x1 = -5.0, 5.0
    row(x0 - .0, lead * .95, 'steel'); row(x0, lead, 'aged_wood'); row(x0 - .02, ap * .7, 'aged_wood'); row(x0 + .03, hexr * .96, 'ceramic')
    cone_len = 2.3
    # scalloped edge where the knife cut through the paint
    def cone_r(x):
        u = np.clip((x - (x1 - cone_len - .35)) / (cone_len + .35), 0, 1)
        return ap * 1.19 * (1 - u) + .06 * u
    xs = np.linspace(x0 + .12, x1 - cone_len - .5, 90)
    for x in xs: row(x, hexr, 'ceramic')
    for x in np.linspace(x1 - cone_len - .45, x1 - .02, 60):
        cr = cone_r(x)
        facet = cr * np.cos(math.pi / 9) / np.cos(((a + .2) % (TAU / 9)) - math.pi / 9)
        r = np.minimum(hexr, facet)
        core = x > x1 - .85
        kind = 'steel' if core else ('aged_wood' if x > x1 - cone_len - .45 else 'ceramic')
        row(x, np.minimum(r, facet) if not core else np.minimum(facet, np.interp(x, [x1 - .85, x1], [lead * .92, .05])), kind)
    R = np.array(rows_)
    V = R.reshape(-1, 3)
    def fmat(i, j):
        i = min(i, len(kinds) - 2)
        k0 = kinds[i + 1]
        if k0 == 'ceramic':
            rr = math.hypot(R[i + 1, j, 1], R[i + 1, j, 2])
            if R[i + 1, j, 0] > x1 - cone_len - .5 and rr < hexr[j] - .015: return 'aged_wood'
        return k0
    p = loft(R, 'ceramic', fmat=fmat)
    # chewed and dented paint
    for cx, ang in ((-2.9, 1.4), (-2.5, 1.55), (-2.1, 1.35), (.6, 4.3)):
        c = np.array([cx, math.cos(ang) * ap, math.sin(ang) * ap])
        d = np.linalg.norm((p.V - c) * np.array([1.6, 1, 1]), axis=1)
        n = c * np.array([0, 1, 1]) / ap
        p.V -= n * (np.clip(1 - d / .42, 0, 1) ** .7 * .09)[:, None]
    p.rough(.008, 2.5, 121, 2); p.rough(.003, 16, 122, 1)
    p.rot('X', math.radians(30) - math.radians(30))
    return dict(parts=[p], tris=28000, note='cream lacquered, knife sharpened pencil stub, 10 m, lies on a hex face', grain=True, hulls='long', graphite=True)


# =================================================================== moss
@asset('SM_MossClump')
def moss():
    rng = np.random.default_rng(131)
    base = ico(5, 'moss')
    base.V *= 1 + ((C.fbm(base.V, 1.5, 132, 3) - .5) * .8)[:, None]
    base.V = base.V * np.array([1.05, .9, .55])
    base.V[:, 2] = np.where(base.V[:, 2] < -.18, -.18 + (base.V[:, 2] + .18) * .2, base.V[:, 2])
    base.rough(.07, 4.5, 133, 2)
    N = base.normals()
    parts = [base]
    cand = np.flatnonzero(N[:, 2] > -.1)
    pick = [cand[0]]
    dmin = np.linalg.norm(base.V[cand] - base.V[cand[0]], axis=1)
    for _ in range(330):                                     # farthest point sampling of shoot positions
        i = int(np.argmax(dmin * (.8 + .4 * rng.random(len(cand))))); pick.append(cand[i])
        dmin = np.minimum(dmin, np.linalg.norm(base.V[cand] - base.V[cand[i]], axis=1))
    V, F = [], []
    for i in pick:
        o = base.V[i] - N[i] * .03
        axis = N[i] * .8 + np.array([0, 0, .55]) + rng.normal(0, .18, 3); axis /= np.linalg.norm(axis)
        e1 = np.cross(axis, [0.3, .9, .1]); e1 /= np.linalg.norm(e1); e2 = np.cross(axis, e1)
        h = rng.uniform(.12, .27)
        for j in range(6):                                   # a star of pointed leaflets
            ang = j * 2.4 + rng.random()
            out = e1 * math.cos(ang) + e2 * math.sin(ang)
            side = np.cross(axis, out)
            lift = .35 + j * .11
            l = h * rng.uniform(.75, 1.1)
            p0 = o + axis * h * j * .09
            mid = p0 + (axis * lift + out * (1 - lift * .5)) * l * .55
            tip = p0 + (axis * (lift + .25) + out * (1 - lift * .6)) * l
            b = len(V)
            w = l * .17
            V += [p0, mid + side * w, mid - axis * w * .5, mid - side * w, tip]
            F += [(b, b + 1, b + 2), (b, b + 2, b + 3), (b, b + 3, b + 1), (b + 4, b + 2, b + 1), (b + 4, b + 3, b + 2), (b + 4, b + 1, b + 3)]
    parts.append(Part(np.array(V), F, 'moss'))
    for p in parts: p.V *= 1.05
    return dict(parts=parts, tris=40000, note='torn clump of cushion moss with shoots', hulls='disc', soft=True)


# =================================================================== finishing
def vertex_data(V, N, F, part_of, rng_b, info):
    bvh = BVHTree.FromPolygons([tuple(v) for v in V], F, epsilon=0.0)
    size = V.max(0) - V.min(0)
    dist = .12 * float(size.max()) ** .5 + .08
    cell = max(float(size.max()) / 200, .012)
    key = np.concatenate([np.round(V / cell).astype(np.int64), np.round(N * 1.6).astype(np.int64)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    H = []
    for i in range(20):
        u = (i + .5) / 20; phi = i * 2.399963; r = math.sqrt(u)
        H.append((r * math.cos(phi), r * math.sin(phi), math.sqrt(1 - u)))
    H = np.array(H)
    occ = np.zeros(len(first))
    for a, i in enumerate(first):
        n = N[i]; t = np.cross(n, (0, 0, 1.0) if abs(n[2]) < .9 else (1.0, 0, 0)); t /= max(np.linalg.norm(t), 1e-9); b = np.cross(n, t)
        o = Vector((V[i] + n * .004).tolist()); s = 0.0
        for d in H @ np.stack([t, b, n]):
            hit = bvh.ray_cast(o, Vector(d.tolist()), dist)
            if hit[0] is not None: s += 1 - .6 * hit[3] / dist
        occ[a] = s / 20
    occ = occ[inv]
    E = np.array(sorted({(min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])}))
    nb = np.zeros_like(V); cnt = np.zeros(len(V)); ln = np.zeros(len(V))
    d = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
    for a, b in ((0, 1), (1, 0)):
        np.add.at(nb, E[:, a], V[E[:, b]]); np.add.at(cnt, E[:, a], 1); np.add.at(ln, E[:, a], d)
    cnt = np.maximum(cnt, 1)
    conv = ((V - nb / cnt[:, None]) * N).sum(1) / np.maximum(ln / cnt, 1e-6)
    for _ in range(2):
        acc = conv.copy(); c2 = np.ones(len(V))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(acc, E[:, a], conv[E[:, b]]); np.add.at(c2, E[:, a], 1)
        conv = acc / c2
    wear = np.clip((conv - .03) / .22, 0, 1) * np.clip(.5 + C.fbm(V, 2.0, 7), 0, 1)
    low = np.clip(1 - (V[:, 2] - V[:, 2].min()) / max(.35 * size[2], 1e-3), 0, 1)
    grime = np.clip((C.fbm(V, 2.4, 8) - .45) * 1.6, 0, 1) * .4 + np.clip((C.fbm(V, 6.0, 10) - .5) * 2.2, 0, 1) * .25
    grime = grime + np.clip(-(conv - .02) / .12, 0, 1) * .55          # dirt sits in pits and grooves
    if info.get('relief'):                      # dirt packed round the raised design, highs rubbed bright
        lv_ = np.abs(V[:, 2] - (V[:, 2].max() + V[:, 2].min()) / 2)
        zt = np.quantile(lv_, .35)
        raised = np.clip((lv_ - zt - .015) / .06, 0, 1)
        wear = np.maximum(wear, raised * .9)
        low = low * 0
        occ = np.maximum(occ, (1 - raised) * .42)
    G = np.clip(occ * 1.3 + low * .28 + grime + info.get('dirt', 0), 0, 1)
    A = np.clip((N[:, 2] - .35) * 2, 0, 1) * np.clip((G - .15) * 2.5, 0, 1) * np.clip((C.fbm(V, .9, 9) - .5) * 5, 0, 1)
    B = rng_b[part_of]
    return np.stack([wear, G, B, A], 1)


def make_hulls(V, mode, name):
    """One to six tight convex pieces, each pulled 2 cm inside."""
    lo, hi = V.min(0), V.max(0); size = hi - lo
    if mode == 'ring':       # hex nut: six wedges keep the hole open
        out = []
        a = np.arctan2(V[:, 1] - (lo[1] + hi[1]) / 2, V[:, 0] - (lo[0] + hi[0]) / 2)
        for j in range(6):
            m = ((a % TAU) >= j * TAU / 6 - .02) & ((a % TAU) <= (j + 1) * TAU / 6 + .02)
            out.append(V[m])
    elif mode == 'key':
        x, y = V[:, 0] - (lo[0] + hi[0]) / 2, V[:, 1]
        bow = V[:, 0] < lo[0] + size[0] * .34
        bit = (~bow) & (V[:, 1] < -.2)
        shank = (~bow) & (V[:, 1] >= -.21)
        mid = lo[0] + size[0] * .66
        out = [V[bow & (V[:, 0] < lo[0] + size[0] * .16)], V[bow & (V[:, 0] >= lo[0] + size[0] * .155)],
               V[shank & (V[:, 0] <= mid + .05)], V[shank & (V[:, 0] >= mid - .05)], V[bit]]
    elif mode == 'long':
        out = [V[V[:, 0] <= hi[0] - 2.6], V[V[:, 0] >= hi[0] - 2.75]]
    elif mode == 'disc':
        out = [V]
    else:
        ax = int(np.argmax(size)); srt = np.sort(size)
        k = 1
        if srt[2] > 1.7 * srt[1]: k = 3 if srt[2] > 3.0 else 2
        if k == 1: out = [V]
        else:
            edges = np.linspace(lo[ax], hi[ax], k + 1); w = size[ax] * .02
            out = [V[(V[:, ax] >= edges[i] - w) & (V[:, ax] <= edges[i + 1] + w)] for i in range(k)]
    return [C.shrink_hull(C.decimate_points(p, 64), .02) for p in out if len(p) > 3]


def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    info = ASSETS[name]()
    parts = info['parts']
    rng = np.random.default_rng(C.seed_of(name))
    V, F, M, part_of = [], [], [], []
    base = 0
    open_parts = 0
    for i, p in enumerate(parts):
        ob = to_obj(p)
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        open_parts += any(not e.is_manifold for e in bm.edges)
        bm.to_mesh(ob.data); bm.free()
        me = ob.data
        names = [m.name.split('.')[0] for m in me.materials]
        v = C.coords(me); V.append(v)
        F += [tuple(base + j for j in q.vertices) for q in me.polygons]
        M += [names[q.material_index] for q in me.polygons]
        part_of += [i] * len(v); base += len(v)
        bpy.data.objects.remove(ob)
    V = np.concatenate(V); part_of = np.array(part_of)
    lo, hi = V.min(0), V.max(0)
    V -= np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    ob = C.new_object(name, V, F)
    me = ob.data
    slots = []
    for m in M:
        if m not in slots: slots.append(m)
    for s in slots: me.materials.append(C.mat(s))
    me.polygons.foreach_set('material_index', np.array([slots.index(m) for m in M], np.int32))
    # triangulate, and thin out to the triangle budget
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    n = len(me.polygons)
    tag = me.attributes.new('part', 'INT', 'POINT'); tag.data.foreach_set('value', part_of.astype(np.int32))
    if n > info['tris']:
        m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = info['tris'] / n
        dg = bpy.context.evaluated_depsgraph_get()
        me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        ob.modifiers.clear(); ob.data = me2; me = me2
    me.update()
    V = C.coords(me)
    F = [tuple(q.vertices) for q in me.polygons]
    part_of = np.empty(len(me.vertices), np.int32); me.attributes['part'].data.foreach_get('value', part_of)
    me.attributes.remove(me.attributes['part'])
    N = np.array([v.normal for v in me.vertices])
    col = vertex_data(V, N, F, part_of, rng.random(len(parts)), info)
    if info.get('graphite'):
        for q in me.polygons:
            if slots[q.material_index] == 'steel':
                col[list(q.vertices), 1] = 1.0; col[list(q.vertices), 0] = 0
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    uv = np.zeros((len(me.loops), 2))
    off = rng.random(2) * 4
    for q in me.polygons:
        li = list(q.loop_indices)
        n_ = np.array(q.normal)
        if info.get('grain'):
            # U always runs along the length; V wraps round it
            P = V[lv[li]]
            v = P[:, 1] if abs(n_[2]) >= abs(n_[1]) else P[:, 2]
            u = P[:, 0]
            if abs(n_[0]) > .8: u, v = P[:, 1], P[:, 2]
            uv[li] = np.stack([u, v], 1) + off
        else:
            uv[li] = C.box_uv(V[lv[li]], n_) + off
    layer = me.uv_layers.new(name='UVMap', do_init=False)
    layer.data.foreach_set('uv', uv.astype(np.float32).ravel())
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    ca.data.foreach_set('color', col[lv].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges:
        if len(e.link_faces) == 2: e.smooth = e.calc_face_angle(0) < math.radians(48)
    bm.to_mesh(me); bm.free()
    hulls = make_hulls(V, info.get('hulls'), name)
    C.export(name, ob, hulls)
    bad, _ = C.is_closed(me)
    e = C.entry(name, ob, hulls, info['note'], open_solids=int(open_parts), nonmanifold_edges=int(bad))
    C.record(e)
    print(f"LOOSE {name:20s} tris {e['tris']:6d} size {e['size_m']} ucx {len(hulls)} open {open_parts} nm {bad} slots {e['slots']}", flush=True)


if __name__ == '__main__':
    for name in ((sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) or ASSETS):
        build(name)
        C.write_manifest()
