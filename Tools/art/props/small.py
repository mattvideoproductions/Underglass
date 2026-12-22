"""Small dressing: twine, packet, book, crate, label, cork, marble, matchbox, salt, loose brick and tile."""
import math
import numpy as np
import lib
from lib import asset, rbox, lathe, sweep, sheet, slab, box_hull, disc_hull, ur, TAU
from arch import nail, brick, tile_part, tile_uv, clay_sides


@asset('SM_Crate', ground=1.5)
def crate():
    parts, hulls = [], []
    W, D, H = 14.0, 10.0, 6.0

    def plank(size, center, grain, seed, rot=None):
        sp = [0.2, 0.2, 0.2]
        sp[grain] = 0.32
        p = rbox(size, 'aged_wood', r=0.03, sp=sp, grain=grain, center=center)
        p.warp(0.028, 0.45, seed=seed).chips(0.1, freq=1.8, seed=seed, cover=0.22)
        p.pits(0.028, freq=3.0, seed=seed + 1, cover=0.025)
        h = box_hull(*center, *size)
        if rot:
            axis, ang = rot
            p.rot(axis, ang, center)
            M = np.array(lib.Matrix.Rotation(ang, 3, axis))
            h = (h - center) @ M.T + center
        parts.append(p)
        hulls.append(h)

    t = 0.42
    k = 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            plank((0.85, 0.85, H - 0.05), (sx * (W / 2 - t - 0.43), sy * (D / 2 - t - 0.43), H / 2), 2, k)
            k += 1
    for row, (z, hh) in enumerate(((0.85, 1.7), (3.05, 1.66), (5.15, 1.68))):
        for sy in (-1, 1):
            rot = ('Y', 0.022) if (row == 2 and sy < 0) else ('Y', ur(-0.004, 0.004))
            plank((W - ur(0, 0.08), t, hh - ur(0, 0.1)), (ur(-0.04, 0.04), sy * (D / 2 - t / 2), z), 0, 10 + k, rot)
            k += 1
            for sx in (-1, 1):
                for dz in (-0.45, 0.42):
                    parts.append(nail(sx * (W / 2 - t - 0.43) + ur(-0.1, 0.1), sy * (D / 2 - 0.01), z + dz, 0.15, '-Y' if sy < 0 else '+Y'))
        for sx in (-1, 1):
            plank((t, D - 2 * t - 0.04, hh - ur(0, 0.1)), (sx * (W / 2 - t / 2), ur(-0.02, 0.02), z), 1, 30 + k)
            k += 1
            for sy in (-1, 1):
                p = nail(0, 0, 0, 0.15)
                p.rot('Y', sx * math.pi / 2).move(sx * (W / 2 - 0.01), sy * (D / 2 - t - 0.43), z + ur(-0.2, 0.2))
                parts.append(p)
    for i in range(5):
        y = -3.6 + 1.8 * i
        plank((W - 2 * t - 0.06, 1.3 + ur(-0.08, 0.08), 0.4), (ur(-0.03, 0.03), y, 0.2), 0, 60 + i)
    low = min(p.V[:, 2].min() for p in parts)
    for p in parts:
        p.V[:, 2] -= low
    return parts, hulls, 'Slatted wooden crate, open top, 0.5 gaps between slats.'


@asset('SM_PlantLabel', ground=1.2)
def plant_label():
    out = [(0.0, 0.0), (0.2, 0.55), (0.25, 0.9), (0.24, 3.78), (0.2, 3.94), (0.08, 4.0), (-0.1, 3.99), (-0.21, 3.92), (-0.25, 3.76),
           (-0.25, 0.9), (-0.18, 0.5)]
    p = slab(out, 0.12, 'aged_wood', sp=0.055, bevel=0.028)
    p.UV = [u[:, ::-1] for u in p.UV]
    V = p.V
    V[:, 1] += 0.012 * (V[:, 2] - 2) ** 2 - 0.03
    p.warp((0.012, 0.01, 0), 1.1).chips(0.035, freq=3.5, cover=0.2).pits(0.012, freq=6, cover=0.08)
    hulls = [np.array([(x, y, z) for x, z in ((0, 0), (0.25, 0.9), (-0.25, 0.9), (0.25, 2.1), (-0.25, 2.1)) for y in (-0.08, 0.04)]),
             box_hull(0, 0.0, 3.05, 0.5, 0.16, 1.9)]
    return [p], hulls, 'Wooden plant label, pivot at the point: push it into soil.'


@asset('SM_Marble', custom=('glass',), ground=0.15)
def marble():
    r = 0.275
    p = lathe([(r * math.sin(a), r - r * math.cos(a)) for a in np.linspace(0, math.pi, 36)], 'glass', n=64, sp=0, do_fillet=False)
    parts = [p]
    ns, nt = 40, 9
    for k in range(3):
        M = np.zeros((ns, nt, 3))
        for i, u in enumerate(np.linspace(-1, 1, ns)):
            w = 0.085 * max(0.06, 1 - u * u) ** 0.6
            tw = u * 3.4 + TAU * k / 3
            for j, v in enumerate(np.linspace(-1, 1, nt)):
                rr = w * (v + 1) * 0.95 + 0.012
                M[i, j] = (rr * math.cos(tw), rr * math.sin(tw), r + u * r * 0.72)
        rib = sheet(M, 0.012, 'ceramic', rim=2)
        rib.tag = 0.2 + 0.3 * k
        parts.append(rib)
    hulls = [np.array([(r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r - r * math.cos(a))
                       for a in np.linspace(0, math.pi, 7) for b in np.linspace(0, TAU, 10, endpoint=False)])]
    return parts, hulls, 'Glass marble with a three-vane swirl inside (ceramic slot).'


@asset('SM_SaltShaker', ground=0.4)
def salt_shaker():
    body = lathe([(0, 0.08), (0.45, 0.08), (0.52, 0.0), (0.64, 0.0), (0.7, 0.1), (0.7, 0.45), (0.56, 1.75), (0.54, 1.98), (0.58, 2.04),
                  (0, 2.06)], 'ceramic', n=96, sp=0.055, rad=0.06)
    th = np.arctan2(body.V[:, 1], body.V[:, 0])
    facet = math.cos(math.pi / 8) / np.cos(np.mod(th, math.pi / 4) - math.pi / 8)
    w = lib.smooth01(0.3, 0.6, body.V[:, 2]) * (1 - lib.smooth01(1.65, 1.9, body.V[:, 2]))
    k = 1 + (facet * 1.02 - 1) * w
    body.V[:, 0] *= k
    body.V[:, 1] *= k
    body.chips(0.025, freq=4, cover=0.12)
    cap = lathe([(0, 2.0), (0.6, 2.0), (0.63, 2.06), (0.63, 2.3), (0.58, 2.36), (0.55, 2.4), (0.4, 2.54), (0.2, 2.6), (0, 2.61)],
                'steel', n=96, sp=0.028, rad=0.025)
    V = cap.V
    holes = [(0, 0)] + [(0.24 * math.cos(TAU * i / 7), 0.24 * math.sin(TAU * i / 7)) for i in range(7)]
    for hx, hy in holes:
        q = ((V[:, 0] - hx) ** 2 + (V[:, 1] - hy) ** 2) / 0.052 ** 2
        V[:, 2] -= 0.075 * np.clip(1 - q, 0, 1) * (V[:, 2] > 2.45)
    a = np.linspace(0, TAU * 2.0, 100)
    ridge = sweep(np.stack([0.625 * np.cos(a), 0.625 * np.sin(a), 2.08 + 0.17 * a / a[-1]], 1), 0.016, 'steel', nseg=6)
    hulls = [disc_hull(0.7, 0, 0.45, 12), disc_hull(0.7, 0.45, 2.04, 12, r1=0.56), disc_hull(0.63, 2.0, 2.61, 12, r1=0.4)]
    return [body, cap, ridge], hulls, 'Salt shaker (hazard). The spilled salt is SM_SaltSpill.'


@asset('SM_Brick', ground=0.6, wear=(1.5, 10.0))
def loose_brick():
    p = brick(3.76, 1.8, 1.11, 11, r=0.07, row=4, col=0)
    p.chips(0.18, freq=1.3, seed=77, cover=0.14, c0=1.5, c1=8)
    p.move(0, 0, -p.V[:, 2].min())
    parts = [p]
    return parts, [box_hull(0, 0, 0.555, 3.74, 1.78, 1.11)], 'One loose brick, same size as the wall bricks.'


@asset('SM_FloorTile', ground=0.4)
def loose_tile():
    p = tile_part(5)
    tile_uv(p, (0, 0), 1, 2)
    p.chips(0.2, freq=1.2, seed=99, cover=0.12, c0=2, c1=9)
    parts = clay_sides(p)
    low = min(q.V[:, 2].min() for q in parts)
    for q in parts:
        q.V[:, 2] -= low
    return parts, [box_hull(0, 0, 0.31, 2.9, 2.9, 0.62)], 'One loose encaustic floor tile.'
