"""Wrought iron plant stand, its under-frame, and the stone fountain."""
import math
import numpy as np
import lib
from lib import asset, rbox, lathe, sweep, box_hull, disc_hull, ring_hulls, ur, TAU
from arch import bar, rivet


def rod(path, r=0.2, seg=0.25, w=None, up=(0, 1, 0), mat='iron_paint'):
    """Forged flat bar swept along a path; thickness r in plane, width w across."""
    w = r * 1.5 if w is None else w
    return sweep(path, 1.0, mat, cs=lib.rect_cs(w, r, r * 0.28), sp=seg, up=up, capr=r * 0.45)


def spiral2d(c, R, a_end, turns, r_in, n=40, hand=1):
    """Points from the eye of a scroll outwards, ending at angle a_end."""
    a = a_end + hand * turns * TAU * (1 - np.linspace(0, 1, n))
    r = r_in + (R - r_in) * np.linspace(0, 1, n) ** 0.8
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)


def to3(pts2, y):
    return np.stack([pts2[:, 0], np.full(len(pts2), y), pts2[:, 1]], 1)


def s_scroll(x0, z0, w, h, y, mirror):
    """An S scroll filling a w x h cell, plus two small C scrolls in the free corners."""
    M = np.array((x0 + w / 2, z0 + h / 2))
    R = min(w * 0.245, h * 0.3)
    c1 = np.array((x0 + R + 0.12, z0 + R + 0.12))
    a = spiral2d(c1, R, math.pi * 0.56, 1.45, 0.2, 46)
    b = (2 * M - a)[::-1]
    path = np.concatenate([a[::3], a[-1:], M[None, :], b[:1], b[1::3], b[-1:]])
    keep = [0]
    for i in range(1, len(path)):
        if np.linalg.norm(path[i] - path[keep[-1]]) > 0.12:
            keep.append(i)
    path = path[keep]
    if mirror:
        path[:, 0] = 2 * M[0] - path[:, 0]
    sm = lib.smooth_path([(p[0], p[1], 0) for p in path], 5)[:, :2]
    parts = [rod(to3(sm, y), 0.27, 0.27)]
    hulls = []
    for c in (c1, 2 * M - c1):
        cx = 2 * M[0] - c[0] if mirror else c[0]
        hulls.append(np.array([(cx + R * math.cos(t), yy, c[1] + R * math.sin(t)) for t in np.linspace(0, TAU, 10, endpoint=False) for yy in (y - 0.2, y + 0.2)]))
    mid = sm[np.argmin(np.linalg.norm(sm - M, axis=1))]
    hulls += lib.sweep_hulls([(mid[0] - (-1.2 if mirror else 1.2), y, mid[1] + 0.55), (mid[0] + (-1.2 if mirror else 1.2), y, mid[1] - 0.55)], 0.2, seg=2.6, nc=4)
    # collar where the S crosses its own middle
    parts.append(rbox((0.42, 0.55, 0.55), 'iron_paint', r=0.03, sp=0.14, k=2, center=(mid[0], y, mid[1])))
    r2 = R * 0.56
    for k, c in enumerate(((x0 + r2 + 0.1, z0 + h - r2 - 0.1), (x0 + w - r2 - 0.1, z0 + r2 + 0.1))):
        cc = np.array(c)
        if mirror:
            cc[0] = 2 * M[0] - cc[0]
        a_end = math.pi * (1.25 if k == 0 else 0.25)
        if mirror:
            a_end = math.pi - a_end
        s = spiral2d(cc, r2, a_end, 1.25, 0.13, 34, hand=-1 if mirror else 1)
        parts.append(rod(to3(s, y), 0.2, 0.18))
        hulls.append(np.array([(cc[0] + r2 * math.cos(t), yy, cc[1] + r2 * math.sin(t)) for t in np.linspace(0, TAU, 8, endpoint=False) for yy in (y - 0.17, y + 0.17)]))
    return parts, hulls


def member(parts, hulls, size, center, grain, seed, sp=0.45):
    parts.append(bar(size, center, grain, seed, sp=sp))
    hulls.append(box_hull(*center, *size))


@asset('SM_PlantStand', ground=4.0, wear=(2.0, 14.0))
def plant_stand():
    parts, hulls = [], []
    frames_y = (-19.55, 0.0, 19.55)
    for i in range(5):
        x0 = -17.5 + 7 * i
        zt = 5.6 * (i + 1)
        for k in range(5):
            x = x0 + 0.66 + k * 1.42
            yo = ur(-0.04, 0.04)
            p = rbox((1.16, 39.96, 0.5), 'iron_paint', r=0.03, sp=(0.26, 0.62, 0.24), k=2, grain=1, center=(x, yo, zt - 0.25))
            sag = ur(0.02, 0.12)
            p.V[:, 2] -= sag * np.abs(np.sin(math.pi * p.V[:, 1] / 19.5))
            p.warp((0.025, 0, 0.012), 0.35, seed=10 * i + k).chips(0.05, freq=2.0, seed=k, cover=0.14)
            parts.append(p)
            for y in frames_y:
                parts.append(rivet(x, 0, 0, 0.17).rot('X', -math.pi / 2).move(0, y * 0.995 + 0.0, zt - 0.02))
        for side in (-1, 1):  # one tread hull per half step, slat thickness only
            hulls.append(box_hull(x0 + 3.5, side * 10.0, zt - 0.3, 6.9, 19.98, 0.5))
        for j, y in enumerate(frames_y):
            member(parts, hulls, (6.95, 0.55, 0.65), (x0 + 3.5, y, zt - 0.82), 0, 100 + i * 3 + j, sp=0.35)
            member(parts, [], (7.0, 0.45, 0.45), (x0 + 3.5, y, 0.75), 0, 130 + i * 3 + j, sp=0.4)
    hulls += [box_hull(0, y, 0.75, 35.0, 0.45, 0.45) for y in frames_y]
    posts = [-17.12, -10.5, -3.5, 3.5, 10.5, 17.08]
    for j, y in enumerate(frames_y):
        for n, x in enumerate(posts):
            top = 5.6 * min(n + 1, 5) - 0.5
            member(parts, hulls, (0.76, 0.76, top - 0.3), (x, y, (top + 0.3) / 2), 2, 160 + j * 8 + n, sp=0.4)
            parts.append(lathe([(0, 0), (0.72, 0), (0.75, 0.18), (0.55, 0.32), (0.42, 0.5), (0, 0.52)], 'iron_paint', n=24, sp=0.12).move(x, y, 0))
    # scrollwork in the two outer side frames
    for j, y in enumerate((frames_y[0], frames_y[2])):
        for i in range(5):
            x0 = posts[i] + 0.38
            w = posts[i + 1] - posts[i] - 0.76
            zt = 5.6 * (i + 1) - 1.15
            zb = 0.98
            cells = max(1, int(round((zt - zb) / 5.4)))
            h = (zt - zb) / cells
            for c in range(cells):
                ps, hs = s_scroll(x0, zb + c * h, w, h, y, bool((c + i) % 2))
                parts += ps
                # two hulls a cell: each big scroll with the small one above or below it
                hulls += [np.concatenate([hs[0], hs[-2]]), np.concatenate([hs[1], hs[-1]])]
                if c:
                    rail = []
                    member(parts, rail, (w + 0.2, 0.36, 0.26), (x0 + w / 2, y, zb + c * h), 0, 200 + i * 7 + c)
                    hulls[-2] = np.concatenate([hulls[-2], rail[0]])  # the rail rides with this cell's lower hull
    # cross bracing across the tall back and under step three
    for x, top in ((17.08, 26.9), (3.5, 16.0)):
        for a, b in ((-19.55, 0.0), (0.0, 19.55)):
            for s in (1, -1):
                z0, z1 = (1.0, top) if s > 0 else (top, 1.0)
                path = [(x + s * 0.12, a + 0.4, z0), (x + s * 0.12, b - 0.4, z1)]
                parts.append(rod(path, 0.2, 0.5, w=0.42, up=(1, 0, 0)))
                hulls += lib.sweep_hulls(path, 0.2, seg=40, nc=4)
            parts.append(lathe([(0, -0.14), (0.55, -0.14), (0.6, 0), (0.55, 0.14), (0, 0.14)], 'iron_paint', n=24, sp=0.12)
                         .rot('Y', math.pi / 2).move(x, (a + b) / 2, (1.0 + top) / 2))
    return parts, hulls, ('Five steps rising toward +X, 7 deep x 40 wide, tops at local z=5.6,11.2,16.8,22.4,28.0. Place at '
                          '(62.5,0,-6) on SM_PlantStandBase.')


@asset('SM_PlantStandBase', ground=5.0)
def plant_stand_base():
    parts, hulls = [], []
    xs, ys, H = (-17.12, 0.0, 17.08), (-19.55, 0.0, 19.55), 22.0
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            member(parts, hulls, (0.95, 0.95, H - 0.5), (x, y, (H - 0.5) / 2 + 0.3), 2, i * 3 + j, sp=0.5)
            parts.append(lathe([(0, 0), (1.0, 0), (1.05, 0.25), (0.75, 0.45), (0.6, 0.75), (0, 0.78)], 'iron_paint', n=28, sp=0.14).move(x, y, 0))
            hulls.append(disc_hull(1.02, 0, 0.45, 10, center=(x, y, 0)))
    for j, y in enumerate(ys):
        member(parts, hulls, (35.0, 0.7, 0.9), (0, y, H - 0.45), 0, 30 + j)
        member(parts, hulls, (35.0, 0.45, 0.5), (0, y, 6.0), 0, 33 + j)
    for i, x in enumerate(xs):
        member(parts, hulls, (0.7, 39.8, 0.9), (x, 0, H - 0.46), 1, 40 + i)
    for y in (ys[0], ys[2]):
        for a, b in ((xs[0], xs[1]), (xs[1], xs[2])):
            for s in (1, -1):
                z0, z1 = (6.3, H - 1.0) if s > 0 else (H - 1.0, 6.3)
                path = [(a + 0.5, y + s * 0.12, z0), (b - 0.5, y + s * 0.12, z1)]
                parts.append(rod(path, 0.22, 0.6, w=0.45))
                hulls += lib.sweep_hulls(path, 0.22, seg=7, nc=4)
            # curved brackets with a scroll under the top rail
            for x0, d in ((a + 0.5, 1), (b - 0.5, -1)):
                s = spiral2d((x0 + d * 1.9, H - 2.9), 1.7, math.pi * (0.5 if d > 0 else 0.5), 1.35, 0.25, 44, hand=d)
                parts.append(rod(to3(s, y), 0.28, 0.2))
                hulls.append(np.array([(x0 + d * 1.9 + 1.7 * math.cos(t), yy, H - 2.9 + 1.7 * math.sin(t))
                                       for t in np.linspace(0, TAU, 10, endpoint=False) for yy in (y - 0.2, y + 0.2)]))
    return parts, hulls, 'Iron under-frame, 22 high. Place at (62.5,0,-28); SM_PlantStand sits on it.'


@asset('SM_Fountain', ground=5.0, wear=(1.2, 9.0), moss_freq=0.22)
def fountain():
    prof = [(0, 0), (8.3, 0), (8.3, 1.0), (7.7, 1.2), (7.7, 1.9), (6.4, 2.3), (4.6, 3.4), (3.9, 5.0), (4.3, 6.4), (5.4, 6.9),
            (5.4, 7.5), (8.0, 8.0), (10.8, 9.0), (12.3, 10.0), (12.75, 10.25), (13.0, 10.45), (13.0, 11.15), (12.6, 11.45),
            (11.75, 11.45), (11.35, 11.05), (10.2, 9.95), (8.0, 9.15), (5.0, 8.75), (2.8, 8.7),
            (2.55, 9.1), (1.9, 9.6), (1.65, 10.8), (2.0, 12.2), (2.55, 12.8), (2.2, 13.25),
            (3.8, 13.7), (5.4, 14.6), (6.15, 15.45), (6.5, 15.6), (6.5, 16.15), (6.2, 16.35), (5.75, 16.3), (5.4, 15.9),
            (4.0, 15.1), (1.5, 14.8), (1.05, 15.2), (0.8, 16.2), (0.95, 16.8), (1.5, 17.3), (1.65, 18.0), (1.3, 18.7),
            (0.55, 19.1), (0.45, 19.35), (0.7, 19.62), (0.45, 19.93), (0, 20.0)]
    p = lathe(prof, 'stone', n=288, sp=0.24, rad=0.16, k=3)
    V = p.V
    r = np.hypot(V[:, 0], V[:, 1])
    th = np.arctan2(V[:, 1], V[:, 0])
    z = V[:, 2]
    k = np.ones(len(V))
    # octagonal plinth
    base = (z < 2.05) & (r > 3)
    seg = math.pi / 4
    oct_ = math.cos(seg / 2) / np.cos(np.mod(th, seg) - seg / 2)
    k[base] = oct_[base] * 1.035
    # gadrooned bowl undersides
    lob = np.abs(np.sin(12 * th)) ** 0.55 - 0.62
    low = lib.smooth01(7.6, 8.1, z) * (1 - lib.smooth01(9.6, 10.1, z)) * lib.smooth01(5.6, 6.6, r)
    under_low = z < 7.2 + (r - 5) * 0.42
    k += 0.045 * lob * low * under_low
    up = lib.smooth01(13.7, 14.0, z) * (1 - lib.smooth01(15.0, 15.35, z)) * lib.smooth01(3.2, 4.0, r)
    under_up = z < 13.2 + (r - 3) * 0.72
    k += 0.055 * lob * up * under_up
    V[:, 0] *= k
    V[:, 1] *= k
    V[:, 2] -= 0.1 * lob * (low * under_low + up * under_up)
    # two hairline cracks running down through the rim
    for a0, z0, z1 in ((0.9, 8.6, 11.6), (3.9, 9.4, 11.6)):
        path = a0 + 0.05 * np.sin(z * 2.7) + 0.02 * np.sin(z * 8.3) + (11.5 - z) * 0.04
        d = np.angle(np.exp(1j * (th - path))) * r
        g = np.exp(-(d / 0.12) ** 2) * lib.smooth01(z0, z0 + 0.6, z) * (1 - lib.smooth01(z1, z1 + 0.1, z)) * lib.smooth01(8, 9, r)
        nrm = p.normals()
        p.V -= nrm * (0.14 * g)[:, None]
    p.warp(0.045, 0.22, seed=3)
    p.rough(0.035, 1.8, seed=4)
    p.chips(0.3, freq=0.95, seed=5, cover=0.2, c0=1.2, c1=6.0)
    p.pits(0.11, freq=1.8, seed=6, cover=0.05)
    hulls = [disc_hull(8.3, 0, 1.9, 8), disc_hull(7.0, 1.9, 3.5, 16, r1=4.6), disc_hull(4.3, 3.5, 6.9, 16, r1=5.3),
             disc_hull(5.3, 6.9, 8.7, 16)]
    hulls += ring_hulls([(5.3, 6.9), (8.0, 7.9), (8.0, 9.15), (5.0, 8.75)], 13)
    hulls += ring_hulls([(8.0, 7.9), (10.8, 8.9), (10.2, 9.95), (8.0, 9.15)], 13)
    hulls += ring_hulls([(10.8, 8.9), (12.9, 10.4), (11.35, 11.0), (10.2, 9.95)], 13)
    hulls += ring_hulls([(11.35, 11.0), (13.0, 10.45), (13.0, 11.3), (11.7, 11.45)], 13)
    hulls += [disc_hull(2.6, 8.7, 9.6, 16, r1=1.8), disc_hull(1.8, 9.6, 12.2, 12, r1=2.1), disc_hull(2.5, 12.2, 13.7, 16)]
    hulls += ring_hulls([(1.4, 13.5), (3.8, 13.7), (4.0, 15.1), (1.4, 14.8)], 9)
    hulls += ring_hulls([(3.8, 13.7), (6.15, 15.45), (5.4, 15.9), (4.0, 15.1)], 9)
    hulls += ring_hulls([(5.4, 15.9), (6.3, 15.45), (6.5, 16.2), (5.75, 16.3)], 9)
    hulls += [disc_hull(1.05, 14.8, 16.8, 10), disc_hull(1.5, 16.8, 18.7, 12, r1=1.4), disc_hull(0.7, 18.7, 20.0, 8)]
    return [p], hulls, ('Dry two-bowl fountain, 26 across, 20 high overall; lower basin rim is at local z=11.45 (not the '
                        'z=-8 in Docs/WORLD.md, see report). Place at (-62,0,-28).')
