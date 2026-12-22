"""The Dark Room's meshes. bash Tools/blender.sh Tools/art/light/build.py [SM_Name ...]
Authored in UE axes (metres = 100 uu) and mirrored in Y just before export."""
import bpy, sys, os, json, math, traceback
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'props'))
import lib
from lib import rbox, lathe, sweep, slab, asset, ur
lib.EXPORT = os.path.join(lib.ROOT, 'Art', 'Export', 'light')
TAU = 2 * math.pi


def box(x0, x1, y0, y1, z0, z1, mat, r=0.03, sp=1.2, grain=2):
    s = (x1 - x0, y1 - y0, z1 - z0)
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return rbox(s, mat, r=r, sp=sp, k=1, grain=grain, center=c), lib.box_hull(*c, *s)


def wall(parts, hulls, axis, at, a0, a1, holes=(), H=10.0, T=0.5):
    """A plank wall along `axis` ('x' or 'y') at the other coordinate `at`; holes are (from,to,zlo,zhi)."""
    def put(u0, u1, z0, z1, mat, t=T, hull=False, r=0.04, grain=2):
        if u1 - u0 < 0.05 or z1 - z0 < 0.05:
            return
        a = (u0, u1, at - t / 2, at + t / 2) if axis == 'x' else (at - t / 2, at + t / 2, u0, u1)
        g = grain if grain == 2 else (0 if axis == 'x' else 1)
        p, h = box(*a, z0, z1, mat, r=r, grain=g)
        parts.append(p)
        if hull:
            hulls.append(h)
    cuts = sorted({a0, a1, *[v for h in holes for v in h[:2]]})
    for u0, u1 in zip(cuts, cuts[1:]):
        spans = [(0.0, H)]
        for h in holes:
            if h[0] <= u0 + 1e-6 and u1 <= h[1] + 1e-6:
                spans = [(0.0, h[2]), (h[3], H)]
        for z0, z1 in spans:
            if z1 - z0 < 0.05:
                continue
            put(u0, u1, z0, z1, 'dark_wood', t=T * 0.7, hull=True)          # backing, so no light leaks between planks
            u = u0
            while u < u1 - 0.05:
                w = min(u1 - u, ur(1.1, 1.9))
                if u1 - (u + w) < 0.5:
                    w = u1 - u
                put(u + 0.015, u + w - 0.015, z0, z1 - ur(0, 0.06), 'aged_wood' if ur(0, 1) < 0.35 else 'dark_wood', t=T + ur(-0.06, 0.04))
                u += w
    for h in holes:                                                         # frame each opening
        for u in (h[0] - 0.22, h[1]):
            put(u, u + 0.22, max(0, h[2] - 0.2), h[3] + 0.2, 'aged_wood', t=T + 0.22, r=0.07)
        put(h[0] - 0.22, h[1] + 0.22, h[3], h[3] + 0.28, 'aged_wood', t=T + 0.26, r=0.07, grain=0)
        if h[2] > 0:
            put(h[0] - 0.3, h[1] + 0.3, h[2] - 0.28, h[2], 'aged_wood', t=T + 0.7, hull=True, r=0.08, grain=0)
    put(a0, a1, H - 0.4, H, 'aged_wood', t=T + 0.2, r=0.06, grain=0)
    put(a0, a1, 0, 0.5, 'brick', t=T + 0.24, r=0.05, grain=0)


@asset('SM_LT_Frame', ground=2.5, wear=(3.0, 16.0))
def frame():
    P, Hs = [], []
    wall(P, Hs, 'x', 0, -0.25, 34.25, [(3.0, 7.5, 0, 4.25)])
    wall(P, Hs, 'x', 28, -0.25, 34.25)
    wall(P, Hs, 'y', 0, 0.25, 27.75, [(17.4, 22.2, 0, 6.0)])
    wall(P, Hs, 'y', 34, 0.25, 27.75)
    wall(P, Hs, 'y', 17, 14.25, 27.75, [(18.0, 22.2, 0, 4.25)])
    wall(P, Hs, 'y', 17, 0.25, 13.75, [(5.0, 9.2, 0, 4.25)])
    wall(P, Hs, 'x', 14, 17.0, 33.75, [(18.0, 22.5, 6.5, 9.4)])
    wall(P, Hs, 'x', 14, 0.25, 17.0)
    return P, Hs, 'cold frame walls'


@asset('SM_LT_Lid', ground=0.1)
def lid():
    P, Hs = [], []
    for i in range(9):
        p, _ = box(i * 4.25 - 0.14, i * 4.25 + 0.14, -0.3, 28.3, 10.0, 10.3, 'aged_wood', sp=2.0, grain=1)
        P.append(p)
    for y in (0, 7, 14, 21, 28):
        p, _ = box(-0.3, 34.3, y - 0.14, y + 0.14, 10.02, 10.34, 'aged_wood', sp=2.0, grain=0)
        P.append(p)
    for i in range(8):
        for j in range(4):
            p, _ = box(i * 4.25 + 0.1, (i + 1) * 4.25 - 0.1, j * 7 + 0.1, (j + 1) * 7 - 0.1, 10.1, 10.18, 'lt_paint', r=0.01, sp=2.0, grain=0)
            P.append(p)
    Hs.append(lib.box_hull(17, 14, 10.16, 34.6, 28.6, 0.3))
    return P, Hs, 'blacked glass lid'


@asset('SM_LT_Door', ground=1.0)
def door():
    P = []
    for i in range(4):
        P.append(box(-0.15, 0.15, -2.1 + i * 1.05 + 0.01, -2.1 + (i + 1) * 1.05 - 0.01, 0.02, 4.2, 'aged_wood', sp=0.5)[0])
    for z in (0.7, 3.4):
        P.append(box(-0.24, 0.24, -2.05, 2.05, z, z + 0.3, 'dark_wood', sp=0.6, grain=1)[0])
        for y in (-1.7, -0.6, 0.6, 1.7):
            for s in (-1, 1):
                P.append(lathe([(0, 0), (0.09, 0), (0.08, 0.04), (0, 0.06)], 'brass', n=10, sp=0.1).rot('Y', s * math.pi / 2).move(s * 0.24, y, z + 0.15))
    return P, [lib.box_hull(0, 0, 2.1, 0.4, 4.2, 4.2)], 'sash door'


@asset('SM_LT_Candle')
def candle():
    P = [lathe([(0, 0), (0.78, 0), (0.86, 0.1), (0.82, 0.2), (0.62, 0.12), (0, 0.12)], 'brass', n=40, sp=0.12),
         lathe([(0, 0.1), (0.4, 0.1), (0.37, 0.45), (0.34, 0.88), (0.3, 0.96), (0.14, 0.9), (0, 0.88)], 'wax', n=28, sp=0.1).rough(0.025, 5)]
    for a in (0.4, 2.3, 4.1):
        P.append(sweep([(0.32 * math.cos(a), 0.32 * math.sin(a), 0.93), (0.42 * math.cos(a), 0.42 * math.sin(a), 0.7), (0.45 * math.cos(a), 0.45 * math.sin(a), ur(0.2, 0.45))], lambda t: 0.04 + 0.04 * t, 'wax', nseg=8, sp=0.05))
    P.append(sweep([(0, 0, 0.86), (0.01, 0, 1.02), (0.06, 0.01, 1.1)], 0.02, 'twine', nseg=6, sp=0.03))
    return P, [lib.disc_hull(0.86, 0, 0.2, 12), lib.disc_hull(0.38, 0.1, 0.95, 10)], 'candle stub on a button dish'


@asset('SM_LT_Flame', collision='complex')
def flame():
    return [lathe([(0, 0), (0.09, 0.04), (0.12, 0.13), (0.07, 0.28), (0.02, 0.42), (0, 0.46)], 'lt_flame', n=18, sp=0.04)], [], 'flame'


@asset('SM_LT_Drop', collision='complex')
def drop():
    P = [lathe([(0, -0.75), (0.2, -0.5), (0.34, -0.1), (0.2, 0.3), (0.07, 0.42), (0, 0.45)], 'gem', n=8, sp=0.2, do_fillet=False, rad=0.004),
         lathe([(0, 0.45), (0.07, 0.5), (0.07, 0.62), (0, 0.66)], 'brass', n=10, sp=0.06),
         sweep([(0, 0, 0.64), (0.02, 0, 4.0), (0, 0, 8.9)], 0.018, 'twine', nseg=5, sp=0.5)]
    return P, [], 'chandelier drop on a thread'


@asset('SM_LT_Prism', collision='complex')
def prism():
    P = [slab([(-0.62, -0.42), (0.62, -0.42), (0, 0.66)], 1.5, 'gem', sp=0.3, bevel=0.04)]
    for y in (-0.55, 0.55):
        P.append(sweep([(0, y, 0.62), (0, y * 0.9, 2.2), (0, y * 0.7, 4.0)], 0.016, 'twine', nseg=5, sp=0.4))
        P.append(sweep([(0.66 * math.cos(t), y, 0.66 * math.sin(t)) for t in [math.pi / 2 + i * TAU / 3 for i in range(4)]], 0.035, 'brass', nseg=6))
    return P, [], 'cut glass prism hung on two threads'


@asset('SM_LT_Wrapper')
def wrapper():
    ring = [(0, 0.74 * math.cos(t), 0.7 + 0.74 * math.sin(t)) for t in np.linspace(-math.pi / 2, 1.5 * math.pi, 33)]
    n, m = 12, 36
    M = np.zeros((n, m, 3))
    for i in range(n):
        r = 0.02 + 0.72 * i / (n - 1)
        for j in range(m):
            a = TAU * j / (m - 1)
            M[i, j] = (0.06 * math.sin(a * 7) * r + lib.fbm(np.array([[r * 6, a * 3, 0.0]]), 3)[0] * 0.07 * min(1, (0.75 - r) * 4), r * math.cos(a), 0.7 + r * math.sin(a))
    P = [sweep(ring, 0.035, 'steel', nseg=8), lib.sheet(M, 0.012, 'gem', rim=1),
         sweep([(0, 0, 0), (0.03, 0, 0.02), (0, 0, 0.1)], 0.035, 'steel', nseg=8),
         lathe([(0, 0), (0.32, 0), (0.3, 0.08), (0, 0.1)], 'cork', n=16, sp=0.1)]
    return P, [lib.box_hull(0, 0, 0.72, 0.12, 1.5, 1.5)], 'sweet wrapper in a wire loop'


@asset('SM_LT_MirrorDisc')
def mdisc():
    ring = [(0, 1.3 * math.cos(t), 1.3 * math.sin(t)) for t in np.linspace(0, TAU, 65)[:-1]]
    P = [sweep(ring, 0.11, 'brass', nseg=12, closed=True),
         lathe([(0, -0.02), (1.27, -0.02), (1.27, 0.03), (1.2, 0.045), (0, 0.045)], 'lt_mirror', n=72, sp=0.4).rot('Y', math.pi / 2),
         lathe([(0, -0.09), (1.2, -0.09), (1.28, -0.02), (0, -0.02)], 'brass', n=72, sp=0.4).rot('Y', math.pi / 2)]
    for s in (-1, 1):
        P.append(lathe([(0, 0), (0.13, 0), (0.12, 0.2), (0.07, 0.26), (0, 0.27)], 'brass', n=12, sp=0.08).rot('X', -s * math.pi / 2).move(0, s * 1.36, 0))
    return P, [lib.box_hull(-0.02, 0, 0, 0.14, 2.6, 2.6)], 'shaving mirror'


@asset('SM_LT_MirrorStand')
def mstand():
    P = [lathe([(0, 0), (0.85, 0), (0.9, 0.12), (0.55, 0.3), (0.22, 0.42), (0, 0.44)], 'brass', n=40, sp=0.15),
         sweep([(0, 0, 0.35), (0, 0, 2.35)], 0.11, 'brass', nseg=10, sp=0.4)]
    U = [(-0.02, -1.5, 4.0), (-0.1, -1.55, 3.2), (-0.15, -1.1, 2.55), (-0.1, 0, 2.3), (-0.15, 1.1, 2.55), (-0.1, 1.55, 3.2), (-0.02, 1.5, 4.0)]
    P.append(sweep(lib.smooth_path(U, 8), 0.085, 'brass', nseg=10))
    P.append(box(0.3, 3.2, -0.24, 0.24, 0.32, 0.46, 'aged_wood', r=0.06, sp=0.3, grain=0)[0])
    P.append(lathe([(0, 0.0), (0.24, 0.0), (0.22, 0.75), (0, 0.8)], 'cork', n=18, sp=0.12).move(3.0, 0, 0))
    for x in (0.7, 0.95):
        P.append(sweep([(x, 0.27 * math.cos(t), 0.39 + 0.12 * math.sin(t)) for t in np.linspace(0, TAU, 17)[:-1]], 0.025, 'twine', nseg=5, closed=True))
    H = [lib.disc_hull(0.88, 0, 0.3, 14), lib.box_hull(0, 0, 1.35, 0.24, 0.24, 2.1), lib.box_hull(1.75, 0, 0.39, 2.9, 0.46, 0.16), lib.disc_hull(0.25, 0, 0.8, 10, center=(3.0, 0, 0))]
    return P, H, 'mirror clip with a lolly-stick lever'


def petal(a, z, r0, r1, w, mat, droop):
    n, m = 8, 5
    M = np.zeros((n, m, 3))
    for i in range(n):
        t = i / (n - 1)
        r = r0 + (r1 - r0) * t
        hw = w * math.sin(math.pi * min(0.95, t * 0.85 + 0.08))
        for j in range(m):
            s = j / (m - 1) * 2 - 1
            M[i, j] = (r * math.cos(a) - s * hw * math.sin(a), r * math.sin(a) + s * hw * math.cos(a), z + 0.12 * s * s * hw - droop * t * t)
    return lib.sheet(M, 0.025, mat, rim=1)


@asset('SM_LT_Bud')
def bud():
    P = [sweep(lib.smooth_path([(0, 0, 0), (0.1, 0.05, 0.4), (0, 0, 0.78)], 8), 0.09, 'lt_leaf', nseg=8),
         lathe([(0, 0.72), (0.34, 0.76), (0.4, 0.9), (0.33, 0.96), (0, 0.94)], 'brass', n=30, sp=0.1),
         box(-0.02, 0.28, -0.02, 0.02, 0.95, 1.16, 'brass', r=0.008, sp=0.1)[0]]
    for i in range(13):
        P.append(petal(i * TAU / 13, 0.86, 0.32, 0.86 + ur(-0.06, 0.06), 0.17, 'lt_petal', ur(0.02, 0.14)))
    for a in (0.5, 2.6, 4.4):
        P.append(petal(a, 0.3, 0.05, 0.95, 0.27, 'lt_leaf', 0.2))
    return P, [lib.disc_hull(0.42, 0, 0.95, 12)], 'sundial flower'


@asset('SM_LT_Pad')
def pad():
    n, m = 12, 49
    M = np.zeros((n, m, 3))
    for i in range(n):
        t = i / (n - 1)
        for j in range(m):
            a = TAU * j / (m - 1)
            r = (0.01 + 1.7 * t) * (1 + 0.05 * math.sin(a * 9) * t * t + 0.03 * math.sin(a * 4 + 1) * t)
            M[i, j] = (r * math.cos(a), r * math.sin(a), -0.16 + 0.2 * t ** 3 + 0.012 * math.sin(a * 9 + 1.6) * t)
    P = [lib.sheet(M, 0.09, 'lt_leaf', rim=2)]
    for k in range(9):
        a = k * TAU / 9 + 0.15
        P.append(sweep([(r * math.cos(a + 0.03 * r), r * math.sin(a + 0.03 * r), -0.11 + 0.2 * (r / 1.7) ** 3) for r in np.linspace(0.02, 1.55, 9)], lambda t: 0.04 * (1 - t) + 0.008, 'lt_vein', nseg=5))
    return P, [lib.disc_hull(1.62, -0.22, -0.02, 14)], 'round nasturtium leaf'


@asset('SM_LT_Stem', collision='complex')
def stem():
    return [sweep([(0, 0, 0), (0.05, 0.02, 0.35), (-0.03, 0, 0.7), (0, 0, 0.95)], lambda t: 0.11 - 0.04 * t, 'lt_vein', nseg=8, sp=0.08)], [], 'stem'


@asset('SM_LT_Eye')
def eye():
    ring = [(0, 0.55 * math.cos(t), 0.7 + 0.55 * math.sin(t)) for t in np.linspace(0, TAU, 33)[:-1]]
    P = [lathe([(0, 0), (0.42, 0), (0.4, 0.12), (0.12, 0.18), (0, 0.18)], 'dark_wood', n=24, sp=0.1), sweep([(0, 0, 0.1), (0, 0, 0.2)], 0.09, 'brass', nseg=8),
         sweep(ring, 0.085, 'brass', nseg=10, closed=True),
         lathe([(0, -0.06), (0.5, -0.02), (0.5, 0.02), (0, 0.1)], 'gem', n=32, sp=0.12).rot('Y', math.pi / 2).move(0, 0, 0.7)]
    return P, [lib.box_hull(0, 0, 0.7, 0.2, 1.2, 1.2), lib.disc_hull(0.42, 0, 0.15, 10)], 'glass eye on a cotton reel foot'


@asset('SM_LT_ShutterRing', collision='complex')
def sring():
    ring = [(0, 1.12 * math.cos(t), 1.12 * math.sin(t)) for t in np.linspace(0, TAU, 49)[:-1]]
    P = [sweep(ring, 0.16, 'iron_paint', nseg=12, closed=True), sweep([(0.12, 0.98 * math.cos(t), 0.98 * math.sin(t)) for t in np.linspace(0, TAU, 49)[:-1]], 0.04, 'brass', nseg=8, closed=True),
         sweep([(0, 0.9, 0.7), (0.1, 1.35, 1.0), (0.15, 1.5, 1.3)], 0.07, 'brass', nseg=8, sp=0.1),
         lathe([(0, 0), (0.16, 0), (0.15, 0.1), (0, 0.13)], 'brass', n=14, sp=0.06).rot('Y', math.pi / 2).move(0.15, 1.52, 1.34)]
    return P, [], 'camera shutter ring'


@asset('SM_LT_Blade', collision='complex')
def blade():
    out = [(0.02, -0.12)] + [(1.05 * math.sin(a), 1.05 * math.cos(a)) for a in np.linspace(-0.55, 0.75, 10)] + [(0.28, 0.05)]
    return [slab(out, 0.025, 'steel', sp=0.15, bevel=0.008).rot('Z', math.pi / 2)], [], 'shutter blade'


@asset('SM_LT_Crack')
def crack():
    P, H = [], []
    for y0, y1 in ((-1.15, -0.7), (0.7, 1.15)):
        x = 0.25
        while x < 3.3:
            P.append(box(x, x + 0.72, y0, y1, 0, 0.36, 'brick', r=0.05, sp=0.2, grain=0)[0])
            P.append(box(x + 0.36, min(3.45, x + 1.08), y0 + 0.02, y1 - 0.02, 0.38, 0.74, 'brick', r=0.05, sp=0.2, grain=0)[0])
            x += 0.75
        H.append(lib.box_hull(1.85, (y0 + y1) / 2, 0.37, 3.2, y1 - y0, 0.74))
    for i in range(4):
        p, _ = box(0.25 + i * 0.8, 0.25 + i * 0.8 + 0.77, -1.25, 1.25 + ur(-0.1, 0.1), 0.76, 0.96, 'aged_wood', r=0.05, sp=0.3, grain=1)
        P.append(p)
    H.append(lib.box_hull(1.85, 0, 0.86, 3.2, 2.5, 0.2))
    P.append(sweep([(0.5, 0, 0.0), (0.62, 0, 0.2), (0.95, 0, 0.46)], 0.07, 'brass', nseg=8, sp=0.1))
    P.append(lathe([(0, 0), (0.15, 0), (0.13, 0.16), (0, 0.18)], 'brass', n=14, sp=0.05).move(0.98, 0, 0.44))
    P.append(sweep([(0.5, 0.25, 0.94), (0.55, 0.22, 1.35), (0.9, 0.05, 1.45)], 0.05, 'steel', nseg=8, sp=0.1))
    return P, H, 'the crack under the shutter, with a lever in it'


@asset('SM_LT_Seal')
def seal():
    P = [lathe([(0, 0), (1.25, 0), (1.3, 0.14), (0.95, 0.3), (0.82, 0.95), (0.9, 1.45), (0.66, 1.66), (0.3, 1.6), (0, 1.58)], 'wax', n=44, sp=0.12).rough(0.05, 2.2)]
    for i in range(9):
        a = i * TAU / 9 + ur(-0.2, 0.2)
        P.append(sweep([(0.82 * math.cos(a), 0.82 * math.sin(a), 1.5), (0.95 * math.cos(a), 0.95 * math.sin(a), ur(0.7, 1.1)), (1.02 * math.cos(a), 1.02 * math.sin(a), ur(0.25, 0.6))], lambda t: 0.06 + 0.09 * t * t, 'wax', nseg=8, sp=0.08))
    P.append(sweep([(0, 0, 1.5), (0.02, 0, 4.0), (0, 0, 8.6)], 0.05, 'twine', nseg=6, sp=0.5))
    P.append(sweep([(0.42 * math.cos(t), 0.42 * math.sin(t), 1.66) for t in np.linspace(0, TAU, 25)[:-1]], 0.055, 'twine', nseg=6, closed=True))
    return P, [lib.disc_hull(1.05, 0, 1.6, 14, r1=0.85)], 'sealing-wax plug holding a thread'


@asset('SM_LT_Drip', collision='complex')
def drip():
    P = [sweep(lib.smooth_path([(-0.9, 0, 9.9), (-0.9, 0, 7.0), (-0.75, 0, 6.3), (-0.3, 0, 6.05), (0, 0, 5.75), (0, 0, 5.45)], 8), 0.22, 'copper', nseg=16)]
    for z in (9.3, 7.4):
        P.append(lathe([(0, 0), (0.31, 0), (0.31, 0.35), (0, 0.35)], 'brass', n=18, sp=0.1).move(-0.9, 0, z))
    P.append(lathe([(0.2, 0), (0.3, 0), (0.31, 0.22), (0.2, 0.22)], 'brass', n=18, sp=0.08, do_fillet=False).move(0, 0, 5.35))
    P.append(sweep([(-0.25, -0.5, 6.2), (-0.25, 0.5, 6.2)], 0.06, 'brass', nseg=8, sp=0.2))
    return P, [], 'weeping pipe'


@asset('SM_LT_Chink', collision='complex')
def chink():
    P = [lathe([(0, 0), (0.3, 0), (0.0, 0.01)], 'lt_sky', n=11, sp=0.3, do_fillet=False).rot('Y', math.pi / 2).rough(0.05, 7)]
    for i in range(12):
        a = i * TAU / 12 + ur(-0.15, 0.15)
        r0, r1 = ur(0.26, 0.34), ur(0.45, 0.8)
        P.append(sweep([(0.03, r0 * math.cos(a), r0 * math.sin(a)), (ur(0.0, 0.14), r1 * math.cos(a + ur(-0.1, 0.1)), r1 * math.sin(a))], lambda t: 0.08 * (1 - t) + 0.005, 'dark_wood', nseg=4, sp=0.1))
    return P, [], 'a flake gone from the paint'


@asset('SM_LT_Mote', collision='complex')
def mote():
    return [lathe([(0, -0.016), (0.016, 0), (0, 0.016)], 'lt_mote', n=5, sp=0.1, do_fillet=False, rad=0.0005)], [], 'mote'


@asset('SM_LT_Chip', collision='complex')
def chip():
    out = [(r * math.cos(a), r * math.sin(a)) for a, r in ((i * TAU / 7, ur(0.09, 0.24)) for i in range(7))]
    return [slab(out, 0.014, 'lt_paint', sp=0.2, bevel=0.004).rot('X', math.pi / 2)], [], 'flake of black paint'


@asset('SM_LT_Paper', ground=0.05)
def paper():
    P = [box(-1.6, 1.6, -1.6, 1.6, 0.0, 0.06, 'paper', r=0.01, sp=0.2, grain=0)[0]]
    for x in (-1.42, 1.42):
        for y in (-1.42, 1.42):
            P.append(lathe([(0, 0.05), (0.13, 0.06), (0.11, 0.11), (0, 0.13)], 'brass', n=14, sp=0.05).move(x, y, 0))
    return P, [lib.box_hull(0, 0, 0.03, 3.2, 3.2, 0.06)], 'pinned printing-out paper'


# pegs and two shelf ends on the north wall of room one: a way up that solves nothing
@asset('SM_LT_Shelf', ground=0.5)
def shelf():
    P, Hs = [], []
    for x0, x1, top in ((2.3, 3.8, 1.8), (4.7, 6.2, 3.4), (7.0, 8.7, 4.8), (13.4, 16.3, 4.8)):
        p, h = box(x0, x1, 26.3, 27.8, top - 0.22, top, 'aged_wood', r=0.07, sp=0.4, grain=0)
        P.append(p); Hs.append(h)
        for x in (x0 + 0.25, x1 - 0.25):                     # a wooden peg under each end
            P.append(sweep([(x, 27.8, top - 0.75), (x, 26.6, top - 0.26)], 0.09, 'dark_wood', nseg=8, sp=0.3))
    # the smallest door in the house, shut, with a light under it. Nothing opens it.
    p, _ = box(14.6, 15.5, 27.55, 27.75, 4.8, 6.25, 'dark_wood', r=0.05, sp=0.2); P.append(p)
    p, _ = box(14.68, 15.42, 27.5, 27.56, 4.82, 4.87, 'lt_glow', r=0.005); P.append(p)
    P.append(lathe([(0, 0), (0.06, 0.01), (0.05, 0.08), (0, 0.1)], 'brass', n=12).move(15.3, 27.5, 5.5))
    return P, Hs, 'peg shelf with a tiny door'


@asset('SM_LT_Slat', ground=0.0)
def slat():
    p, h = box(-0.19, 0.19, -0.65, 0.65, -0.07, 0.0, 'brass', r=0.02, sp=0.2, grain=1)
    P = [p]
    for i in range(5):                                       # the ticks of an old rule
        q, _ = box(-0.012, 0.012, -0.65, -0.65 + (0.42 if i == 2 else 0.24), -0.001, 0.004, 'dark_wood', r=0.002)
        P.append(q.move(-0.15 + i * 0.075, 0, 0))
    return P, [h], 'one inch of tape bridge'


@asset('SM_LT_Spool', ground=0.0)
def spool():
    P = [lathe([(0, -0.55), (0.95, -0.55), (1.0, -0.42), (0.55, -0.34), (0.55, 0.34), (1.0, 0.42), (0.95, 0.55), (0, 0.55)], 'aged_wood', n=40, sp=0.2)]
    for i in range(11):
        z = -0.3 + i * 0.06
        P.append(sweep([(0.6 * math.cos(t), 0.6 * math.sin(t), z) for t in np.linspace(0, TAU, 29)[:-1]], 0.033, 'twine', nseg=5, closed=True))
    return P, [lib.box_hull(0, 0, 0, 1.6, 1.6, 1.1)], 'thread spool swing'


args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
names = args or list(lib.ASSETS)
os.makedirs(lib.EXPORT, exist_ok=True)
mp = os.path.join(lib.EXPORT, 'manifest.json')
man = {e['name']: e for e in json.load(open(mp))} if os.path.exists(mp) else {}
for name in names:
    fn, collision, custom, opts = lib.ASSETS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib.Ctx.start(name)
    try:
        parts, hulls, notes = fn()
        for p in parts:                                   # UE axes -> Blender
            p.V = p.V * np.array((1, -1, 1))
            p.F = [list(f)[::-1] for f in p.F]
            p.UV = [np.asarray(u)[::-1] for u in p.UV]
        hulls = [h * np.array((1, -1, 1)) for h in hulls]
        e = lib.export_asset(name, parts, hulls, collision, custom, notes, opts)
        man[name] = e
        print('BUILT', name, e['tris'], e['size_m'], flush=True)
    except Exception:
        traceback.print_exc()
    json.dump(list(man.values()), open(mp, 'w'), indent=1)
print('LT BUILD DONE', len(man))
