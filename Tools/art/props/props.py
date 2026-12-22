"""Tools and hardware: watering can, trowel, secateurs, dibber, valve and wheel, pipes, lantern."""
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix
import lib
from lib import asset, rbox, lathe, sweep, sheet, slab, path_lathe, box_hull, disc_hull, ring_hulls, ur, TAU


def align_z(part, direction, origin):
    """Point a part built along +Z down `direction` from `origin`."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(direction).normalized())
    part.V = part.V @ np.array(q.to_matrix()).T + np.array(origin, float)
    return part


def dome(x, y, z, r, mat, direction=(0, 0, 1)):
    p = lathe([(0, -r * 0.5), (r, -r * 0.5), (r, 0.0), (r * 0.68, r * 0.42), (0, r * 0.55)], mat, n=14, sp=r * 0.35, rad=r * 0.18, k=2)
    return align_z(p, direction, (x, y, z))


def strap(path, width, thick, mat, seg=0.14, up=(0, 1, 0)):
    return sweep(path, 1.0, mat, cs=lib.rect_cs(width, thick, thick * 0.4), sp=seg, up=up, capr=thick)


def dent(p, at, radius, depth):
    d = np.linalg.norm(p.V - np.array(at), axis=1)
    n = p.normals()
    p.V -= n * (depth * np.clip(1 - (d / radius) ** 2, 0, 1) ** 2)[:, None]


@asset('SM_WateringCan', custom=(), ground=1.0)
def watering_can():
    parts, hulls = [], []
    cx, sx = -1.55, 1.1
    prof = [(0, 0.3), (2.16, 0.3), (2.34, 0.04), (2.52, 0.0), (2.6, 0.16), (2.49, 0.36), (2.49, 0.72), (2.57, 0.84), (2.49, 0.96),
            (2.49, 3.05), (2.57, 3.17), (2.49, 3.29), (2.49, 5.55), (2.6, 5.74), (2.64, 5.92), (2.53, 6.05), (2.41, 5.96),
            (2.36, 5.72), (2.36, 0.62), (2.2, 0.45), (0, 0.45)]
    body = lathe(prof, 'steel', n=148, sp=0.1, rad=0.06)
    body.V[:, 0] *= sx
    body.move(cx, 0, 0)
    dent(body, (cx + 1.0, -2.45, 2.0), 1.1, 0.14)
    dent(body, (cx - 2.2, 1.6, 4.4), 0.9, 0.12)
    body.warp(0.014, 0.8, seed=1)
    parts.append(body)
    # domed hood over the front half
    a = np.linspace(-math.pi / 2, math.pi / 2, 60)
    outline = [(cx + 2.45 * sx * math.cos(t), 2.45 * math.sin(t)) for t in a]
    hood = slab(outline, 0.12, 'steel', sp=0.17, bevel=0.04)
    hood.rot('X', math.pi / 2)
    rr = ((hood.V[:, 0] - cx) / (2.45 * sx)) ** 2 + (hood.V[:, 1] / 2.45) ** 2
    hood.V[:, 2] += 5.92 + 0.62 * np.clip(1 - rr, 0, 1) ** 0.8
    parts.append(hood)
    parts.append(sweep([(cx + 0.02, -2.42, 5.98), (cx + 0.02, 0, 6.02), (cx + 0.02, 2.42, 5.98)], 0.11, 'steel', nseg=12, sp=0.15))
    # arched top handle and the rear grip
    top = lib.smooth_path([(cx + 1.75, 0, 6.3), (cx + 1.5, 0, 7.75), (cx + 0.1, 0, 8.82), (cx - 1.6, 0, 8.25), (cx - 2.45, 0, 6.0)], 14)
    parts.append(strap(top, 0.95, 0.18, 'steel'))
    rear = lib.smooth_path([(cx - 2.62, 0, 5.0), (cx - 3.05, 0, 4.95), (cx - 3.28, 0, 3.7), (cx - 3.18, 0, 2.3), (cx - 2.66, 0, 1.75)], 14)
    parts.append(strap(rear, 0.8, 0.17, 'steel'))
    hulls += lib.sweep_hulls(top, 0.45, seg=1.1, nc=4) + lib.sweep_hulls(rear, 0.36, seg=1.0, nc=4)
    # spout, stay and rose
    spout = lib.smooth_path([(cx + 2.45, 0, 1.15), (cx + 3.2, 0, 1.95), (cx + 4.4, 0, 3.85), (cx + 5.55, 0, 5.85)], 14)
    L = float(np.sum(np.linalg.norm(np.diff(spout, axis=0), axis=1)))
    parts.append(path_lathe(spout, lambda s: (0.53 - 0.27 * s / L, 0.64 - 0.29 * s / L), 'steel', nseg=40, sp=0.16))
    collar = lathe([(0.55, 0), (0.86, 0), (0.88, 0.14), (0.72, 0.24), (0.66, 0.42), (0.55, 0.42)], 'steel', n=48, sp=0.08, closed=True)
    parts.append(align_z(collar, spout[8] - spout[0], spout[0] - (spout[8] - spout[0]) * 0.05))
    d = spout[-1] - spout[-4]
    d /= np.linalg.norm(d)
    rose = lathe([(0.3, -0.1), (0.4, 0.05), (0.42, 0.15), (0.8, 0.72), (0.86, 0.86), (0.8, 0.95), (0.55, 1.02), (0, 1.07)], 'brass',
                 n=96, sp=0.055, rad=0.04)
    V = rose.V
    holes = [(0, 0)] + [(rr_ * math.cos(TAU * i / n), rr_ * math.sin(TAU * i / n)) for rr_, n in ((0.22, 6), (0.44, 12), (0.63, 16)) for i in range(n)]
    face = V[:, 2] > 0.9
    for hx, hy in holes:
        q = ((V[:, 0] - hx) ** 2 + (V[:, 1] - hy) ** 2) / 0.052 ** 2
        V[:, 2] -= 0.085 * np.clip(1 - q, 0, 1) * face
    parts.append(align_z(rose, d, spout[-1] - d * 0.05))
    stay = [(cx + 2.66, 0, 4.85), spout[len(spout) * 2 // 3] + np.array((-0.2, 0, 0.12))]
    parts.append(sweep(stay, 0.14, 'steel', nseg=12, sp=0.2))
    hulls += lib.sweep_hulls(spout, lambda t: 0.66 - 0.28 * t, seg=1.2, nc=8) + lib.sweep_hulls(stay, 0.16, seg=3, nc=4)
    hulls += lib.sweep_hulls([spout[-1], spout[-1] + d * 1.05], lambda t: 0.45 + 0.42 * t, seg=2, nc=10)
    for z in (5.0, 1.9):
        for y in (-0.22, 0.22):
            parts.append(dome(cx - 2.49 * sx - 0.08 - (0.12 if z > 3 else 0.14), y, z, 0.12, 'steel', (-1, 0, 0)))
    for y in (-0.25, 0.25):
        parts.append(dome(cx + 1.75, y, 6.46, 0.12, 'steel'))
    # folded seam down the back
    parts.append(sweep([(cx - 2.49 * sx - 0.02, 1.0 * 0, z) for z in (0.3, 5.6)], 0.075, 'steel', nseg=8, sp=0.2).rot('Z', 0.55, (cx, 0, 0)))
    parts[-1].V[:, 0] = cx + (parts[-1].V[:, 0] - cx)
    c = np.array((cx, 0, 0))
    for quad in ([(2.34, 0.45), (2.58, 0.05), (2.52, 3.0), (2.36, 3.0)], [(2.36, 3.0), (2.52, 3.0), (2.64, 6.05), (2.38, 6.0)]):
        hulls += ring_hulls(quad, 16, sx=sx, center=c)
    hulls.append(np.array([(cx + 2.45 * sx * math.cos(t), 2.45 * math.sin(t), z) for t in np.linspace(0, TAU, 16, endpoint=False) for z in (0.05, 0.45)]))
    for s in (-1, 1):
        hulls.append(np.array([(cx + 2.45 * sx * math.cos(t) * k, s * 2.45 * math.sin(t) * k, z + 0.6 * (1 - k * k))
                               for t in np.linspace(0, math.pi / 2, 7) for k in (0.0, 0.55, 1.0) for z in (5.9, 6.02)]))
    parts, hulls, _ = lib.pivot_bottom(parts, hulls)
    return parts, hulls, 'Galvanised can (steel slot), brass rose, spout toward +X. Open at the back half of the top: the ball fits inside.'


@asset('SM_Trowel', ground=0.4)
def trowel():
    parts, hulls = [], []
    ns, nt = 90, 44
    xs = 0.05 + (4.5 - 0.05) * np.linspace(0, 1, ns) ** 0.95
    M = np.zeros((ns, nt, 3))
    T = np.zeros((ns, nt))
    for i, x in enumerate(xs):
        start = min(1.0, max(0.0, (x - 0.05) / 0.7)) ** 0.45
        tip = 1 - max(0.0, (x - 2.3) / 2.2) ** 1.9
        w = max(0.05, 1.22 * (0.35 + 0.65 * start) * tip)
        for j, t in enumerate(np.linspace(-1, 1, nt)):
            depth = 0.62 * (w / 1.22) ** 1.2
            M[i, j] = (x, t * w * (1 - 0.06 * t * t), 0.06 + depth * abs(t) ** 2.1 + 0.02 * max(0, x - 3.4))
            T[i, j] = 0.11 - 0.05 * abs(t) ** 3 + 0.07 * math.exp(-(t / 0.14) ** 2) * max(0, 1 - x / 3.0)
    blade = sheet(M, T, 'steel')
    blade.chips(0.035, freq=3.2, cover=0.18).pits(0.012, freq=5, cover=0.08)
    blade.V[:, 2] -= blade.V[:, 2].min()
    parts.append(blade)
    neck = lib.smooth_path([(0.55, 0, 0.14), (0.05, 0, 0.27), (-0.35, 0, 0.68), (-0.75, 0, 0.66), (-1.35, 0, 0.6)], 14)
    parts.append(sweep(neck, lambda t: 0.2 - 0.03 * math.sin(math.pi * t), 'steel', nseg=18, sp=0.09))
    fer = lathe([(0, 0), (0.36, 0), (0.45, 0.06), (0.45, 0.18), (0.4, 0.24), (0.42, 0.62), (0.47, 0.68), (0.45, 0.78), (0, 0.8)], 'brass',
                n=48, sp=0.06, rad=0.03)
    parts.append(align_z(fer, (-1, 0, -0.012), (-0.98, 0, 0.605)))
    grip = lathe([(0, 0), (0.4, 0), (0.43, 0.15), (0.37, 0.75), (0.43, 1.5), (0.52, 2.2), (0.56, 2.75), (0.52, 3.05), (0.36, 3.25), (0, 3.3)],
                 'dark_wood', n=56, sp=0.08, rad=0.09)
    grip.UV = [u[:, ::-1] for u in grip.UV]
    grip.warp(0.015, 1.3).chips(0.04, freq=2.5, cover=0.15, c0=2, c1=8)
    parts.append(align_z(grip, (-1, 0, -0.012), (-1.72, 0, 0.597)))
    a = np.linspace(0, TAU, 40)
    loop = np.stack([-4.98 - 0.42 * np.cos(a) * 1.3 + 0.0, 0.42 * np.sin(a), 0.1 + 0.33 * (1 + np.cos(a))], 1)
    parts.append(sweep(loop, 0.07, 'twine', nseg=8, sp=0.08, cap=False, closed=True))
    hulls = [np.array([(x, y, z) for x, w, zz in ((0.1, 0.6, 0.6), (1.6, 1.22, 0.68), (3.0, 1.05, 0.55), (4.45, 0.08, 0.12))
                       for y in (-w, w) for z in (0.0, zz)])]
    hulls += lib.sweep_hulls(neck, 0.21, seg=0.7)
    hulls += lib.sweep_hulls([(-0.98, 0, 0.6), (-1.75, 0, 0.6)], 0.46, seg=2, nc=10)
    hulls += lib.sweep_hulls([(-1.75, 0, 0.6), (-3.4, 0, 0.58), (-4.95, 0, 0.56)], lambda t: 0.4 + 0.16 * math.sin(math.pi * min(1, t * 1.25)), seg=1.2, nc=10)
    for p in parts:
        p.scale(9.0 / 10.15)
    hulls = [h * (9.0 / 10.15) for h in hulls]
    parts, hulls, _ = lib.pivot_bottom(parts, hulls)
    return parts, hulls, 'Lying on its blade, point toward +X.'


@asset('SM_Secateurs', ground=0.3)
def secateurs():
    parts, hulls = [], []
    for side, z0, ang in ((1, 0.12, 0.13), (-1, 0.34, -0.13)):
        def flat(poly, th, mat):
            p = slab([(x, -y * side) for x, y in poly], th, mat, sp=0.085, bevel=0.05)
            p.rot('X', math.pi / 2)
            return p
        if side > 0:  # cutting blade
            poly = [(-0.55, -0.42), (0.4, -0.5), (1.4, -0.42), (2.3, -0.16), (2.85, 0.2), (2.62, 0.26), (1.8, 0.3), (0.9, 0.42), (-0.2, 0.55), (-0.6, 0.2)]
        else:  # hooked counter blade
            poly = [(-0.55, -0.42), (0.3, -0.55), (1.3, -0.52), (2.1, -0.34), (2.75, 0.02), (2.95, 0.42), (2.55, 0.16), (2.0, -0.02), (1.3, 0.02), (0.55, 0.45), (-0.55, 0.35)]
        blade = flat(poly, 0.2, 'steel')
        blade.pits(0.012, freq=5, seed=side + 3, cover=0.1)
        blade.move(0, 0, z0).rot('Z', ang * side)
        parts.append(blade)
        hulls.append(lib.part_box(blade))
        s = -side  # handle leaves the pivot on the other side, as on real shears
        tang = [(0.1, s * -0.05, z0), (-0.7, s * 0.42, z0), (-1.5, s * 0.66, 0.24)]
        t = lib.smooth_path(tang, 10)
        tp = strap(t, 0.42, 0.2, 'steel', up=(0, 1, 0))
        grip = lib.smooth_path([(-1.3, s * 0.62, 0.25), (-2.3, s * 0.86, 0.25), (-3.3, s * 0.78, 0.25), (-3.95, s * 0.5, 0.25), (-4.2, s * 0.56, 0.25)], 12)
        gp = sweep(grip, lambda u: 1.0 + 0.1 * math.sin(u * 3.0) + (0.14 if u > 0.93 else 0), 'iron_paint', cs=lib.rect_cs(0.55, 0.45, 0.19, 4),
                   sp=0.09, up=(0, 1, 0))
        gp.chips(0.02, freq=4, seed=side + 5, cover=0.2, c0=2, c1=9)
        for q in (tp, gp):
            q.rot('Z', ang * side)
        parts += [tp, gp]
        M = np.array(Matrix.Rotation(ang * side, 3, 'Z'))
        hulls += lib.xform_hulls(lib.sweep_hulls(grip, 0.29, seg=0.9, nc=8), M)
        hulls += lib.xform_hulls(lib.sweep_hulls(t, 0.2, seg=1.0, nc=4), M)
    for zz, r, mat in ((0.48, 0.34, 'brass'), (-0.0, 0.3, 'brass')):
        w = lathe([(0, -0.04), (r, -0.04), (r, 0.05), (r * 0.8, 0.09), (0, 0.1)], mat, n=36, sp=0.06, rad=0.025)
        parts.append(w.move(0, 0, zz))
    nut = lathe([(0, 0), (0.17, 0), (0.17, 0.11), (0.12, 0.15), (0, 0.16)], 'brass', n=48, sp=0.05, rad=0.025)
    th = np.arctan2(nut.V[:, 1], nut.V[:, 0])
    k = math.cos(math.pi / 6) / np.cos(np.mod(th, math.pi / 3) - math.pi / 6)
    nut.V[:, 0] *= k
    nut.V[:, 1] *= k
    parts.append(nut.move(0, 0, 0.56))
    # coil spring between the grips
    u = np.linspace(0, 1, 420)
    a = u * TAU * 11
    y = -0.68 + 1.36 * u
    coil = np.stack([-2.3 + 0.2 * np.cos(a), y, 0.25 + 0.2 * np.sin(a)], 1)
    parts.append(sweep(coil, 0.04, 'steel', nseg=7, up=(0, 1, 0)))
    hulls.append(box_hull(-2.3, 0, 0.25, 0.42, 1.36, 0.42))
    hulls.append(disc_hull(0.34, -0.04, 0.72, 10))
    for p in parts:
        p.scale(7.0 / 7.42)
    hulls = [h * (7.0 / 7.42) for h in hulls]
    parts, hulls, _ = lib.pivot_bottom(parts, hulls)
    return parts, hulls, 'Lying flat, slightly open, blades toward +X.'


@asset('SM_Dibber', ground=0.4)
def dibber():
    prof = [(0, 0), (0.05, 0.0), (0.2, 0.55), (0.33, 1.4), (0.37, 1.55)]
    tip = lathe(prof + [(0, 1.56)], 'brass', n=48, sp=0.08, rad=0.03)
    shaft = lathe([(0, 1.5), (0.4, 1.5), (0.42, 1.64), (0.385, 1.75), (0.45, 3.5), (0.48, 5.2), (0.36, 5.8), (0.3, 6.1), (0.36, 6.45),
                   (0.62, 6.75), (0.72, 7.15), (0.66, 7.6), (0.42, 7.9), (0, 7.98)], 'aged_wood', n=64, sp=0.09, rad=0.12)
    shaft.UV = [u[:, ::-1] for u in shaft.UV]
    for p in (tip, shaft):
        p.V[:, 0] += 0.0012 * (p.V[:, 2] - 4) ** 2
    shaft.chips(0.05, freq=2.2, cover=0.18, c0=1.5, c1=7).pits(0.03, freq=3.5, cover=0.04)
    for p in (tip, shaft):
        p.rot('Y', math.pi / 2)
    ang = math.atan2(0.72 - 0.45, 7.0 - 3.0)
    for p in (tip, shaft):
        p.rot('Y', ang * 0.55, (7.15, 0, 0))
    parts = [tip, shaft]
    z = lambda x: float(shaft.V[np.abs(shaft.V[:, 0] - x) < 0.2][:, 2].mean()) if np.any(np.abs(shaft.V[:, 0] - x) < 0.2) else 0.0
    hulls = lib.sweep_hulls([(0.1, 0, float(tip.V[np.abs(tip.V[:, 0] - 0.1) < 0.2][:, 2].mean())), (1.55, 0, z(1.6))], lambda t: 0.08 + 0.3 * t, seg=2, nc=10)
    hulls += lib.sweep_hulls([(x, 0, z(x)) for x in (1.55, 3.5, 5.2, 6.1)], 0.44, seg=1.6, nc=10)
    hulls += lib.sweep_hulls([(x, 0, z(x)) for x in (6.2, 7.0, 7.9)], lambda t: 0.45 + 0.28 * math.sin(math.pi * t), seg=0.85, nc=10)
    parts, hulls, _ = lib.pivot_bottom(parts, hulls)
    return parts, hulls, 'Wooden planting dibber with brass point toward -X.'


# ------------------------------------------------------------------ valve
def hexify(p, phase=0.0):
    th = np.arctan2(p.V[:, 1], p.V[:, 0]) + phase
    k = math.cos(math.pi / 6) / np.cos(np.mod(th, math.pi / 3) - math.pi / 6)
    p.V[:, 0] *= k
    p.V[:, 1] *= k
    return p


@asset('SM_Valve', ground=0.5)
def valve():
    parts, hulls = [], []
    zc = 0.82
    parts.append(path_lathe([(-1.7, 0, zc), (1.7, 0, zc)], lambda s: (0.38, 0.5), 'brass', nseg=56, sp=0.1))
    for x, d in ((-1.7, 1), (1.7, -1)):
        fl = path_lathe([(x, 0, zc), (x + d * 0.3, 0, zc)], lambda s: (0.4, 0.82), 'brass', nseg=64, sp=0.07, lip=0.05)
        parts.append(fl)
        for k in range(4):
            a = TAU * k / 4 + math.pi / 4
            b = hexify(lathe([(0, 0), (0.11, 0), (0.11, 0.09), (0.08, 0.13), (0, 0.14)], 'iron_paint', n=36, sp=0.05, rad=0.02))
            parts.append(align_z(b, (d, 0, 0), (x + d * 0.29, 0.65 * math.cos(a), zc + 0.65 * math.sin(a))))
        u = hexify(lathe([(0.45, 0), (0.6, 0), (0.6, 0.34), (0.45, 0.34)], 'brass', n=72, sp=0.07, closed=True, rad=0.04))
        parts.append(align_z(u, (d, 0, 0), (x + d * 0.55, 0, zc)))
    bulb = lathe([(0, -0.82), (0.42, -0.8), (0.5, -0.7), (0.5, -0.66), (0.76, -0.3), (0.78, 0.1), (0.7, 0.45), (0.5, 0.66), (0.5, 0.74),
                  (0.62, 0.78), (0.62, 0.96), (0.5, 1.0), (0, 1.02)], 'brass', n=96, sp=0.08, rad=0.1)
    bulb.move(0, 0, zc)
    parts.append(bulb)
    bonnet = hexify(lathe([(0, 0.98), (0.4, 0.98), (0.4, 1.36), (0.33, 1.42), (0, 1.43)], 'brass', n=72, sp=0.07, rad=0.04))
    parts.append(bonnet.move(0, 0, zc))
    stem = lathe([(0, 1.4), (0.24, 1.4), (0.24, 1.6), (0.14, 1.66), (0.14, 2.35), (0.1, 2.36), (0.09, 2.58), (0, 2.59)], 'brass', n=40, sp=0.07, rad=0.025)
    stem.move(0, 0, zc)
    parts.append(stem)
    a = np.linspace(0, TAU * 6, 240)
    th = np.stack([0.15 * np.cos(a), 0.15 * np.sin(a), zc + 1.72 + 0.52 * a / a[-1]], 1)
    parts.append(sweep(th, 0.025, 'brass', nseg=6, up=(0, 0, 1)))
    for p in parts:
        p.pits(0.012, freq=5, cover=0.05)
    hulls += lib.sweep_hulls([(-1.75, 0, zc), (-1.0, 0, zc)], 0.8, seg=2, nc=12) + lib.sweep_hulls([(1.0, 0, zc), (1.75, 0, zc)], 0.8, seg=2, nc=12)
    hulls += lib.sweep_hulls([(-1.0, 0, zc), (1.0, 0, zc)], 0.5, seg=3, nc=12)
    hulls += [disc_hull(0.5, zc - 0.82, zc - 0.3, 14, r1=0.78), disc_hull(0.78, zc - 0.3, zc + 0.5, 14, r1=0.68),
              disc_hull(0.62, zc + 0.5, zc + 1.0, 14), disc_hull(0.42, zc + 1.0, zc + 1.43, 6), disc_hull(0.16, zc + 1.43, zc + 2.59, 8)]
    parts, hulls, t = lib.pivot_bottom(parts, hulls)
    wz = zc + 2.36 + t[2]
    return parts, hulls, f'Pipe stub along X, stem +Z. Put SM_ValveWheel hub centre at local (0,0,{wz:.2f}).'


@asset('SM_ValveWheel', ground=0.01)
def valve_wheel():
    parts, hulls = [], []
    R = 0.965
    a = np.linspace(0, TAU, 241)
    ring = np.stack([R * np.cos(a), R * np.sin(a), np.zeros_like(a)], 1)
    rim = sweep(ring, lambda t: 0.132 + 0.007 * max(0, math.cos(t * TAU * 30)), 'brass', nseg=24, cap=False, closed=True)
    parts.append(rim)
    for k in range(5):
        ang = TAU * k / 5 + 0.31
        pts = []
        for u in np.linspace(0, 1, 9):
            r = 0.16 + (R - 0.16) * u
            a2 = ang + 0.24 * math.sin(math.pi * u)
            pts.append((r * math.cos(a2), r * math.sin(a2), 0.16 * (1 - u) ** 2 - 0.02))
        sp = lib.smooth_path(pts, 5)
        parts.append(sweep(sp, lambda t: 1.0 + 0.5 * (2 * t - 1) ** 4, 'brass', cs=lib.rect_cs(0.22, 0.12, 0.05, 3), sp=0.06, up=(0, 0, 1)))
        hulls += lib.sweep_hulls(pts, 0.08, seg=0.45, nc=4)
    hub = lathe([(0, -0.08), (0.2, -0.08), (0.26, 0.0), (0.27, 0.16), (0.22, 0.24), (0.15, 0.25), (0, 0.25)], 'brass', n=48, sp=0.06, rad=0.035)
    nut = lathe([(0, 0.23), (0.14, 0.23), (0.14, 0.32), (0.1, 0.36), (0, 0.37)], 'iron_paint', n=48, sp=0.045, rad=0.025)
    hexify(nut)
    parts += [hub, nut]
    for p in parts:
        p.pits(0.01, freq=6, cover=0.05)
    hulls += lib.sweep_hulls(ring, 0.155, seg=2 * math.pi * R / 16, nc=6)
    hulls.append(disc_hull(0.27, -0.08, 0.37, 10))
    return parts, hulls, 'Pivot at the hub centre, spin axis +Z.'


# ------------------------------------------------------------------ pipes
def tube_wedges(path, ri, ro, n=12, nseg=1, keep=None):
    P = np.array(path, float)
    T, N, B = lib.frames(P)
    out = []
    for i in range(len(P) - 1):
        for j in range(n):
            a0, a1 = TAU * j / n, TAU * (j + 1) / n
            am = (a0 + a1) / 2
            d = N[i] * math.cos(am) + B[i] * math.sin(am)
            if keep is not None and not keep(d):
                continue
            pts = [P[k] + (N[k] * math.cos(a) + B[k] * math.sin(a)) * r for k in (i, i + 1) for a in (a0, a1) for r in (ri, ro)]
            out.append(np.array(pts))
    return out


def patina(p, seed):
    p.warp(0.012, 0.9, seed=seed)
    p.pits(0.014, freq=4.5, seed=seed + 1, cover=0.06)
    p.rough(0.004, 7, seed=seed + 2)
    return p


def bead(centre, axis, r, tube, mat='copper', seed=0):
    a = np.linspace(0, TAU, 80)
    ring = np.stack([r * np.cos(a), r * np.sin(a), np.zeros_like(a)], 1)
    p = sweep(ring, tube, mat, nseg=10, cap=False, closed=True)
    p.warp(0.02, 3.0, seed=seed)
    return align_z(p, axis, centre)


@asset('SM_PipeStraight', ground=0.4)
def pipe_straight():
    zc, L = 0.86, 10.0
    prof = lambda s: (0.63, 0.86 if (s < 0.72 or s > L - 0.72) else 0.75)
    p = path_lathe([(-5, 0, zc), (5, 0, zc)], prof, 'copper', nseg=64, sp=0.09)
    dent(p, (1.3, -0.6, zc + 0.45), 0.9, 0.07)
    patina(p, 2)
    parts = [p] + [bead((x, 0, zc), (1, 0, 0), 0.76, 0.05, seed=i) for i, x in enumerate((-4.25, 4.25))]
    hulls = []
    for a, b, ro in ((-5, -4.28, 0.86), (-4.28, 4.28, 0.75), (4.28, 5, 0.86)):
        hulls += tube_wedges([(a, 0, zc), (b, 0, zc)], 0.63, ro, 12)
    return parts, hulls, 'Hollow copper pipe along X, bore 1.26: the ball rolls through.'


@asset('SM_PipeElbow', ground=0.4)
def pipe_elbow():
    zc, br, s = 0.86, 2.2, 1.0
    pts = [(-s - br, 0, zc), (-br, 0, zc)]
    pts += [(-br + br * math.sin(t), br - br * math.cos(t), zc) for t in np.linspace(0, math.pi / 2, 24)[1:]]
    pts += [(0, br + s, zc)]
    path = lib.resample_path(pts, 0.1)
    L = float(np.sum(np.linalg.norm(np.diff(path, axis=0), axis=1)))
    p = path_lathe(path, lambda d: (0.63, 0.86 if (d < 0.72 or d > L - 0.72) else 0.75), 'copper', nseg=64, sp=0.09)
    patina(p, 7)
    parts = [p, bead((-br - s + 0.74, 0, zc), (1, 0, 0), 0.76, 0.05, seed=3), bead((0, br + s - 0.74, zc), (0, 1, 0), 0.76, 0.05, seed=4)]
    hulls = tube_wedges([(-br - s, 0, zc), (-br - s + 0.72, 0, zc)], 0.63, 0.86, 12)
    hulls += tube_wedges([(-br - s + 0.72, 0, zc), (-br, 0, zc)], 0.63, 0.75, 12)
    hulls += tube_wedges([(-br + br * math.sin(t), br - br * math.cos(t), zc) for t in np.linspace(0, math.pi / 2, 7)], 0.63, 0.75, 12)
    hulls += tube_wedges([(0, br, zc), (0, br + s - 0.72, zc)], 0.63, 0.75, 12)
    hulls += tube_wedges([(0, br + s - 0.72, zc), (0, br + s, zc)], 0.63, 0.86, 12)
    parts, hulls, _ = lib.pivot_bottom(parts, hulls)
    return parts, hulls, 'Hollow 90 degree bend, ends face -X and +Y, bore 1.26.'


def _cyl(r, a, b, n=64):
    import bmesh
    a, b = Vector(a), Vector(b)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=(b - a).length)
    me = bpy.data.meshes.new('c')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('c', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (a + b) / 2
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(b - a)
    return ob


def _bool(target, other, op):
    m = target.modifiers.new('b', 'BOOLEAN')
    m.operation = op
    m.solver = 'EXACT'
    m.object = other
    other.hide_set(True)


@asset('SM_PipeTee', ground=0.4)
def pipe_tee():
    zc, half, br = 0.86, 3.0, 3.0
    base = _cyl(0.75, (-half, 0, zc), (half, 0, zc))
    for c in (_cyl(0.75, (0, 0, zc), (0, br, zc)), _cyl(0.86, (-half, 0, zc), (-half + 0.72, 0, zc)),
              _cyl(0.86, (half - 0.72, 0, zc), (half, 0, zc)), _cyl(0.86, (0, br - 0.72, zc), (0, br, zc)),
              _cyl(0.86, (-1.0, 0, zc), (1.0, 0, zc))):
        _bool(base, c, 'UNION')
    for c in (_cyl(0.63, (-half - 0.5, 0, zc), (half + 0.5, 0, zc)), _cyl(0.63, (0, 0, zc), (0, br + 0.5, zc))):
        _bool(base, c, 'DIFFERENCE')
    m = base.modifiers.new('r', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = 0.048
    offs = (ur(0, 9), ur(0, 9))

    def uvfn(p, n):
        c = p.mean(0)
        branch = c[1] > 0.55 and abs(c[0]) < 1.05 and c[1] > abs(c[0]) - 0.05
        ax = 1 if branch else 0
        o = 0 if branch else 1
        if abs(n[ax]) > 0.8:
            return np.stack([p[:, o], p[:, 2]], 1) + offs
        ang = np.arctan2(p[:, 2] - zc, p[:, o])
        mid = math.atan2(c[2] - zc, c[o])
        ang = mid + np.angle(np.exp(1j * (ang - mid)))
        return np.stack([p[:, ax], ang * 0.72], 1) + offs

    p = lib.from_object(base, 'copper', uvfn)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    patina(p, 11)
    parts = [p, bead((-half + 0.74, 0, zc), (1, 0, 0), 0.76, 0.05, seed=5), bead((half - 0.74, 0, zc), (1, 0, 0), 0.76, 0.05, seed=6),
             bead((0, br - 0.74, zc), (0, 1, 0), 0.76, 0.05, seed=8)]
    hulls = []
    for a, b, ro in ((-half, -half + 0.72, 0.86), (-half + 0.72, -0.86, 0.75), (0.86, half - 0.72, 0.75), (half - 0.72, half, 0.86)):
        hulls += tube_wedges([(a, 0, zc), (b, 0, zc)], 0.63, ro, 12)
    hulls += tube_wedges([(-0.86, 0, zc), (0.86, 0, zc)], 0.63, 0.86, 12, keep=lambda d: d[1] < 0.45)
    hulls += tube_wedges([(0, 0.8, zc), (0, br - 0.72, zc)], 0.63, 0.75, 12)
    hulls += tube_wedges([(0, br - 0.72, zc), (0, br, zc)], 0.63, 0.86, 12)
    parts, hulls, _ = lib.pivot_bottom(parts, hulls)
    return parts, hulls, 'Hollow tee: run along X, branch toward +Y, bore 1.26.'


# ------------------------------------------------------------------ lantern
def squareify(p, power=14):
    th = np.arctan2(p.V[:, 1], p.V[:, 0])
    k = (np.abs(np.cos(th)) ** power + np.abs(np.sin(th)) ** power) ** (-1 / power)
    p.V[:, 0] *= k
    p.V[:, 1] *= k
    return p


@asset('SM_Lantern', custom=('glass',), ground=1.0)
def lantern():
    parts, hulls = [], []
    base = lathe([(0, 0), (1.82, 0), (1.95, 0.12), (1.95, 0.32), (1.78, 0.4), (1.78, 0.58), (1.92, 0.64), (1.92, 0.78), (1.75, 0.8),
                  (1.6, 0.66), (0, 0.66)], 'iron_paint', n=160, sp=0.1, rad=0.035)
    parts.append(squareify(base))
    hulls.append(box_hull(0, 0, 0.4, 3.9, 3.9, 0.8))
    for i, (x, y) in enumerate(((-1.62, -1.62), (1.62, -1.62), (1.62, 1.62), (-1.62, 1.62))):
        parts.append(rbox((0.34, 0.34, 4.5), 'iron_paint', r=0.03, sp=(0.11, 0.11, 0.2), k=2, grain=2, center=(x, y, 3.02)).warp(0.012, 0.6, seed=i))
        hulls.append(box_hull(x, y, 3.02, 0.34, 0.34, 4.5))
    roof = lathe([(1.5, 5.2), (1.98, 5.2), (2.0, 5.36), (1.86, 5.44), (1.25, 5.95), (0.72, 6.5), (0.66, 6.6), (0.5, 6.6), (0.5, 6.5),
                  (1.5, 5.4)], 'iron_paint', n=176, sp=0.1, rad=0.035, closed=True)
    parts.append(squareify(roof))
    hulls.append(np.array([(x * s, y * s, z) for s, z in ((1.98, 5.2), (0.7, 6.6)) for x in (-1, 1) for y in (-1, 1)]))
    vent = lathe([(0, 6.5), (0.4, 6.5), (0.4, 6.85), (0.72, 6.9), (0.74, 7.02), (0.3, 7.32), (0.14, 7.36), (0.14, 7.45), (0, 7.46)],
                 'iron_paint', n=64, sp=0.07, rad=0.03)
    parts.append(vent)
    hulls.append(disc_hull(0.74, 6.5, 7.45, 10, r1=0.2))
    a = np.linspace(0, TAU, 60)
    ring = np.stack([0.32 * np.cos(a), np.zeros_like(a), 7.62 + 0.3 * np.sin(a)], 1)
    parts.append(sweep(ring, 0.075, 'brass', nseg=10, cap=False, closed=True, up=(0, 1, 0)))
    hulls.append(box_hull(0, 0, 7.7, 0.8, 0.16, 0.56))

    def frame(width=2.9):
        out = []
        for z in (0.93, 5.06):
            out.append(rbox((width, 0.14, 0.2), 'iron_paint', r=0.025, sp=(0.18, 0.07, 0.07), k=2, grain=0, center=(0, 0, z)))
        for x in (-width / 2 + 0.08, width / 2 - 0.08):
            out.append(rbox((0.16, 0.13, 4.1), 'iron_paint', r=0.025, sp=(0.07, 0.07, 0.2), k=2, grain=2, center=(x, 0, 3.0)))
        out.append(rbox((0.07, 0.11, 4.0), 'iron_paint', r=0.02, sp=(0.05, 0.05, 0.22), k=2, grain=2, center=(0, -0.03, 3.0)))
        glass = rbox((width - 0.18, 0.05, 4.02), 'glass', r=0.012, sp=(0.18, 0.1, 0.18), k=2, grain=0, center=(0, 0.02, 3.0))
        out.append(glass)
        return out

    for ang in (math.pi / 2, math.pi, -math.pi / 2):  # +X, +Y, -X sides glazed
        for p in frame():
            p.move(0, -1.66, 0).rot('Z', ang)
            parts.append(p)
        hulls.append(lib.box_hull(0, -1.66, 3.0, 2.95, 0.16, 4.3) @ np.array(lib.Matrix.Rotation(ang, 3, 'Z')).T)
    door = frame(2.86)
    hinge = (-1.44, -1.8, 0)
    swing = -math.radians(112)
    for p in door:
        p.move(0, -1.8, 0).rot('Z', swing, hinge)
        parts.append(p)
    M = np.array(lib.Matrix.Rotation(swing, 3, 'Z'))
    hulls.append((lib.box_hull(0, -1.8, 3.0, 2.86, 0.16, 4.3) - np.array(hinge)) @ M.T + np.array(hinge))
    for z in (1.4, 4.4):
        parts.append(sweep([(-1.5, -1.82, z), (-1.5, -1.82, z + 0.45)], 0.09, 'brass', nseg=10, sp=0.09))
    holder = lathe([(0, 0.62), (0.75, 0.62), (0.8, 0.82), (0.68, 0.86), (0.6, 0.72), (0.4, 0.74), (0.4, 0.95), (0, 0.96)], 'brass', n=48, sp=0.08, rad=0.03)
    candle = lathe([(0, 0.9), (0.36, 0.9), (0.36, 2.25), (0.3, 2.34), (0.1, 2.22), (0, 2.22)], 'ceramic', n=56, sp=0.07, rad=0.05)
    candle.warp(0.04, 2.2, seed=8).chips(0.08, freq=3, cover=0.3, c0=1.5, c1=6)
    wick = sweep([(0, 0, 2.2), (0.02, 0, 2.42), (0.1, 0.02, 2.55)], 0.035, 'soil', nseg=7, sp=0.05)
    parts += [holder, candle, wick]
    hulls.append(disc_hull(0.78, 0.66, 0.96, 10))
    hulls.append(disc_hull(0.37, 0.96, 2.3, 10))
    return parts, hulls, ('Iron lantern with candle stub; front (-Y) door stands open so the ball can get in. Pivot at the '
                          'bottom centre of the cage footprint (the open door overhangs).')
