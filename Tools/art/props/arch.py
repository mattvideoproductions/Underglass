"""Architecture: bench, shelf, glasshouse wall and roof, brick wall, floor, column."""
import math
import zlib
import numpy as np
from mathutils import Matrix
import lib
from lib import asset, rbox, lathe, sweep, slab, sheet, box_hull, ur, TAU, Part


def dents(p, n, rad, depth, zmin_sel=None):
    """Shallow random dents on the upward faces."""
    V = p.V
    top = V[:, 2] > (V[:, 2].max() - 0.35 if zmin_sel is None else zmin_sel)
    idx = np.nonzero(top)[0]
    for _ in range(n):
        c = V[lib.R().choice(idx)]
        r, d = ur(*rad), ur(*depth)
        q = np.sum((V[idx, :2] - c[:2]) ** 2, 1) / r ** 2
        V[idx, 2] -= d * np.exp(-q * 2.5)


def nail(x, y, z, r=0.22, normal='Z'):
    """Square-ish forged nail head, slightly proud of the wood."""
    p = lathe([(0, -0.3), (r, -0.3), (r, 0.015), (r * 0.62, 0.075), (0, 0.095)], 'iron_paint', n=14, sp=0.07, rad=0.025, k=2)
    p.rot('Z', ur(0, TAU))
    p.rot('X', ur(-0.06, 0.06)).rot('Y', ur(-0.06, 0.06))
    if normal == '-Y':
        p.rot('X', math.pi / 2)
    elif normal == '+Y':
        p.rot('X', -math.pi / 2)
    p.move(x, y, z)
    p.dirt = 0.15
    return p


def split_end(p, x_end, direction, y0, depth=0.12):
    """A drying check running in from an end grain face."""
    V = p.V
    length = ur(2.5, 5.0)
    along = (x_end - V[:, 0]) * direction  # distance in from the end
    t = np.clip(1 - along / length, 0, 1)
    yc = y0 + 0.12 * np.sin(V[:, 0] * 2.3) + 0.05 * np.sin(V[:, 0] * 7.1)
    g = np.exp(-((V[:, 1] - yc) / (0.02 + 0.05 * t)) ** 2) * t
    top = V[:, 2] > 0.4
    V[top, 2] -= (depth * 2.2 * g)[top]


# ------------------------------------------------------------------ bench
PLANK_T = 1.6


def plank_layout():
    g = [ur(0.26, 0.48) for _ in range(8)]
    # plank 6 is the broken one: it spans y 4.5..7.5
    below = np.array([ur(0.88, 1.12) for _ in range(6)])
    below *= (4.5 + 15 - sum(g[:6])) / below.sum()
    above = np.array([ur(0.92, 1.08) for _ in range(2)])
    above *= (15 - 7.5 - sum(g[6:8])) / above.sum()
    widths = list(below) + [3.0] + list(above)
    out, y = [], -15.0
    for i, w in enumerate(widths):
        out.append((y + w / 2, w))
        y += w + (g[i] if i < 8 else 0)
    return out


def sag_fn(amp):
    def f(x):
        x = np.asarray(x, float)
        a = np.clip(np.abs(x) / 30.5, 0, 1)
        return -amp * np.sin(np.pi * a)
    return f


@asset('SM_BenchTop', ground=0.3, moss_freq=0.25)
def bench_top():
    parts, hulls = [], []
    lay = plank_layout()
    for i, (yc, w) in enumerate(lay):
        sag = sag_fn(ur(0.03, 0.09))
        twist, phase = ur(-0.04, 0.04), ur(0, TAU)
        zoff = ur(-0.035, 0.0)

        def bend(V, xs):
            V[:, 2] += sag(xs) + zoff + twist * (V[:, 1] - yc) / w * (xs / 33)
            V[:, 1] += 0.05 * np.sin(xs * 0.11 + phase)

        x0, x1 = -33 + ur(0, 0.35), 33 - ur(0, 0.35)
        pieces = [(x0, x1, None)] if i != 6 else [(x0, 16.5, +1), (19.5, x1, -1)]
        for a, b, broken in pieces:
            L, cx = b - a, (a + b) / 2
            ex = []
            spy = 0.16
            if broken:
                end = L / 2 * broken
                ex = [end - broken * v for v in np.arange(0.05, 2.4, 0.08)]
                spy = 0.09
            checks = []
            if broken != 1 and lib.R().random() < 0.7:
                checks.append((b, 1, yc + ur(-0.25, 0.25) * w))
            if broken != -1 and lib.R().random() < 0.5:
                checks.append((a, -1, yc + ur(-0.25, 0.25) * w))
            exy = []
            for _, _, ycheck in checks:
                exy += [ycheck - yc + d for d in (-0.07, -0.025, 0.025, 0.07)]
            p = rbox((L, w, PLANK_T), 'aged_wood', r=0.03, sp=(0.34, spy, 0.2), grain=0, extra=(ex, exy, ()))
            p.move(cx, yc, PLANK_T / 2)
            for xe, d, ycheck in checks:
                split_end(p, xe, d, ycheck)
            if broken:
                V = p.V
                xe = b if broken > 0 else a
                t = np.clip(1 - np.abs(xe - V[:, 0]) / 2.0, 0, 1)
                u = (V[:, 1] - yc) / w
                teeth = np.zeros(len(V))
                for k in range(9):
                    c, wd, h = ur(-0.5, 0.5), ur(0.04, 0.17), ur(0.25, 1.0)
                    teeth = np.maximum(teeth, h * np.clip(1 - np.abs(u - c) / wd, 0, 1))
                layer = lib.vnoise(np.stack([V[:, 1] * 6.0, V[:, 2] * 0.9, V[:, 0] * 0.3], 1), lib.Ctx.seed + 9)
                jag = np.clip(teeth + 0.28 * layer + 0.1, 0.0, 1.6)
                V[:, 0] -= broken * jag * t ** 1.5
                # the broken end has given way a little
                drop = np.clip(1 - np.abs(xe - V[:, 0]) / 9.0, 0, 1) ** 2
                V[:, 2] -= 0.22 * drop
                p.dirt = 0.05
            dents(p, int(L / 7), (0.2, 0.9), (0.02, 0.07))
            bend(p.V, p.V[:, 0].copy())
            p.warp((0.02, 0.03, 0.012), 0.45, seed=i)
            p.chips(0.13, freq=1.7, seed=30 + i, cover=0.2)
            p.pits(0.035, freq=3.2, seed=60 + i, cover=0.025)
            parts.append(p)
            # collision: boxes that follow the bow
            ha, hb = a, b
            if broken == 1:
                hb = b - 0.45
            if broken == -1:
                ha = a + 0.45
            n = max(2, int((hb - ha) / 7))
            for k in range(n):
                s0, s1 = ha + (hb - ha) * k / n, ha + (hb - ha) * (k + 1) / n
                pts = []
                for s in (s0, s1):
                    dz = float(sag(s)) + zoff
                    if broken:
                        xe = b if broken > 0 else a
                        dz -= 0.22 * max(0, 1 - abs(xe - s) / 9.0) ** 2
                    for yy in (yc - w / 2 + 0.02, yc + w / 2 - 0.02):
                        for zz in (0.02, PLANK_T - 0.01):
                            pts.append((s, yy + 0.05 * math.sin(s * 0.11 + phase), zz + dz))
                hulls.append(np.array(pts))
        for xs in (-30.5, 0.0, 30.5):
            for side in (-1, 1):
                nx, ny = xs + ur(-0.35, 0.35), yc + side * w * ur(0.2, 0.3)
                nz = PLANK_T + float(sag(nx)) + zoff + twist * (ny - yc) / w * (nx / 33)
                parts.append(nail(nx, ny + 0.05 * math.sin(nx * 0.11 + phase), nz - 0.015))
    return parts, hulls, ('9 planks, top surface at local z=1.6; place at (0,0,-1.6). Plank 7 is broken: 3 m clear hole '
                          'centred x=+18, y=+6.')


def beam(size, center, grain, mat='aged_wood', sp=0.3, seed=1, chip=0.14, warp=0.04):
    s = [sp, sp, sp]
    s[grain] = sp * 1.4
    p = rbox(size, mat, r=0.03, sp=s, grain=grain, center=center)
    p.warp(warp, 0.22, seed=seed)
    p.chips(chip, freq=1.4, seed=seed + 40, cover=0.22)
    p.pits(0.04, freq=2.6, seed=seed + 80, cover=0.03)
    return p


@asset('SM_BenchFrame', ground=4.0)
def bench_frame():
    parts, hulls = [], []
    H = 26.4
    legs_x, leg_y = (-30.5, 0.0, 30.5), 12.7
    for i, x in enumerate(legs_x):
        for j, y in enumerate((-leg_y, leg_y)):
            p = rbox((3, 3, H), 'aged_wood', r=0.03, sp=(0.28, 0.28, 0.36), grain=2, center=(x, y, H / 2))
            V = p.V
            foot = np.clip(1 - V[:, 2] / 1.6, 0, 1)
            V[:, 0] = x + (V[:, 0] - x) * (1 - 0.12 * foot * (0.5 + lib.fbm(V * 2.0, 5)))
            V[:, 1] = y + (V[:, 1] - y) * (1 - 0.12 * foot * (0.5 + lib.fbm(V * 2.0, 6)))
            p.warp((0.06, 0.06, 0.0), 0.16, seed=i * 2 + j)
            p.chips(0.2, freq=1.2, seed=i * 2 + j, cover=0.2)
            p.pits(0.06, freq=2.0, seed=i * 2 + j + 9, cover=0.04)
            parts.append(p)
            hulls.append(box_hull(x, y, H / 2, 2.95, 2.95, H))
    # aprons under the top, on the outer faces of the legs
    for j, side in enumerate((-1, 1)):
        y = side * (leg_y + 1.5 + 0.34)
        parts.append(beam((64.6, 0.7, 3.0), (ur(-0.1, 0.1), y, H - 1.5), 0, seed=20 + j))
        hulls.append(box_hull(0, y, H - 1.5, 64.6, 0.7, 3.0))
        for x in legs_x:
            for dz in (0.75, 2.25):
                parts.append(nail(x + ur(-0.6, 0.6), y + side * 0.34, H - dz + ur(-0.15, 0.15), 0.24, '-Y' if side < 0 else '+Y'))
    for i, x in enumerate(legs_x):
        parts.append(beam((1.4, 2 * leg_y - 3.0, 2.4), (x, 0, H - 1.22), 1, seed=30 + i))
        hulls.append(box_hull(x, 0, H - 1.22, 1.4, 2 * leg_y - 3.0, 2.4))
        # shelf bearers: top at local 9.0 (layout z=-19)
        parts.append(beam((1.8, 2 * leg_y - 3.0, 1.7), (x, 0, 9.0 - 0.85), 1, seed=40 + i))
        hulls.append(box_hull(x, 0, 8.15, 1.8, 2 * leg_y - 3.0, 1.7))
    # one diagonal brace across the back right bay
    a, b = np.array((1.2, leg_y + 1.75, 10.5)), np.array((29.3, leg_y + 1.75, 22.6))
    d = b - a
    L = float(np.linalg.norm(d))
    ang = math.atan2(d[2], d[0])
    br = beam((L, 0.55, 1.9), (0, 0, 0), 0, seed=55, warp=0.05)
    br.rot('Y', -ang).move(*((a + b) / 2))
    parts.append(br)
    hulls += lib.sweep_hulls([a, b], 0.8, seg=4.0, nc=4)
    for q, s in ((a, 1), (b, -1)):
        q = q + d / L * 0.8 * s
        parts.append(nail(q[0], q[1] + 0.27, q[2], 0.22, '+Y'))
    return parts, hulls, ('Floor to underside of bench top (26.4). Place at (0,0,-28). Six legs x=-30.5,0,30.5 y=+-12.7. '
                          'Shelf bearers top at local z=9.0.')


@asset('SM_LowerShelf', ground=0.3)
def lower_shelf():
    parts, hulls = [], []
    n, gap, T = 7, 1.5, 1.0
    wid = (26 - (n - 1) * gap) / n
    leg_x, leg_in = (-30.5, 0.0, 30.5), 11.15
    for i in range(n):
        yc = -13 + wid / 2 + i * (wid + gap)
        w = wid + ur(-0.08, 0.08)
        x0, x1 = -30 + ur(0, 0.25), 30 - ur(0, 0.25)
        cx, L = (x0 + x1) / 2, x1 - x0
        notched = abs(yc) + w / 2 > leg_in
        ex = []
        if notched:
            for xl in leg_x:
                for edge in (xl - 1.6, xl + 1.6):
                    ex += [edge - cx - 0.04, edge - cx + 0.04]
        p = rbox((L, w, T), 'aged_wood', r=0.03, sp=(0.36, 0.2, 0.2), grain=0, extra=(ex, (), ()), center=(cx, yc, T / 2))
        if notched:
            V = p.V
            inleg = np.zeros(len(V), bool)
            for xl in leg_x:
                inleg |= np.abs(V[:, 0] - xl) < 1.6
            s = math.copysign(1, yc)
            over = V[:, 1] * s > leg_in
            sel = inleg & over
            V[sel, 1] = s * (leg_in - 0.001 * (V[sel, 1] * s - leg_in))
        sag = sag_fn(ur(0.04, 0.14))
        p.V[:, 2] += sag(p.V[:, 0])
        p.warp((0.02, 0.035, 0.015), 0.4, seed=i)
        p.chips(0.12, freq=1.8, seed=10 + i, cover=0.2)
        p.pits(0.035, freq=3.0, seed=20 + i, cover=0.025)
        parts.append(p)
        if notched:
            s = math.copysign(1, yc)
            yin = yc - s * w / 2
            narrow_c, narrow_w = (yin + s * leg_in) / 2, abs(s * leg_in - yin)
            for a, b, full in ((x0, -28.9, False), (-28.9, -1.6, True), (-1.6, 1.6, False), (1.6, 28.9, True), (28.9, x1, False)):
                m = (a + b) / 2
                hulls.append(box_hull(m, yc if full else narrow_c, T / 2 + float(sag(m)), b - a, w - 0.05 if full else narrow_w, T - 0.02))
        else:
            for k in range(4):
                a, b = x0 + L * k / 4, x0 + L * (k + 1) / 4
                pts = [(x, y, z + float(sag(x))) for x in (a, b) for y in (yc - w / 2, yc + w / 2) for z in (0.01, T - 0.01)]
                hulls.append(np.array(pts))
        for x in (-29.75, 0.35, 29.75):
            if not notched or x != 0.35:
                xx = x + ur(-0.1, 0.1)
                yy = yc - (math.copysign(w * 0.18, yc) if notched else ur(-0.4, 0.4))
                parts.append(nail(xx, yy, T + float(sag(xx)) - 0.02, 0.18))
    return parts, hulls, ('7 slats, 1.5 m gaps, notched round the legs. Top surface local z=1.0; place at (0,0,-19). '
                          'Slats run along X.')


# ------------------------------------------------------------------ glasshouse
def bar(size, center, grain, seed, mat='iron_paint', sp=0.35, chip=0.04):
    s = [0.14, 0.14, 0.14]
    s[grain] = sp
    p = rbox(size, mat, r=0.03, sp=s, k=2, grain=grain, center=center)
    p.warp(0.018, 0.3, seed=seed)
    p.chips(chip, freq=2.2, seed=seed + 7, cover=0.15)
    return p


def rivet(x, y, z, r=0.14, axis='-Y'):
    p = lathe([(0, -0.1), (r, -0.1), (r, 0.02), (r * 0.7, 0.09), (0, 0.11)], 'iron_paint', n=10, sp=0.08, rad=0.02, k=2)
    p.rot('X', math.pi / 2 if axis == '-Y' else -math.pi / 2).move(x, y, z)
    return p


def spiral(c, r0, r1, a0, a1, n=40, plane='XZ', off=0.0):
    a = np.linspace(a0, a1, n)
    r = np.linspace(r0, r1, n)
    u, v = c[0] + r * np.cos(a), c[1] + r * np.sin(a)
    if plane == 'XZ':
        return np.stack([u, np.full(n, off), v], 1)
    if plane == 'YZ':
        return np.stack([np.full(n, off), u, v], 1)
    return np.stack([u, v, np.full(n, off)], 1)


@asset('SM_GlassWallBay', ground=5.0)
def glass_wall_bay():
    parts, hulls = [], []
    # stone sill with a weathered fall to the outside
    s = rbox((21.98, 2.2, 1.6), 'stone', r=0.03, sp=(0.3, 0.18, 0.2), grain=0, center=(0, 0, 0.8))
    V = s.V
    top = np.clip((V[:, 2] - 0.8) / 0.8, 0, 1)
    V[:, 2] -= top * 0.22 * np.clip((V[:, 1] + 0.3) / 1.4, 0, 1)
    s.rough(0.035, 2.2).chips(0.2, freq=1.3, cover=0.25).pits(0.07, freq=2.6, cover=0.05)
    parts.append(s)
    hulls.append(box_hull(0, 0, 0.75, 22, 2.2, 1.5))

    def add(size, center, grain, seed, **kw):
        parts.append(bar(size, center, grain, seed, **kw))
        hulls.append(box_hull(*center, *size))

    add((21.98, 0.8, 0.9), (0, 0, 2.0), 0, 1)
    add((21.98, 0.9, 1.2), (0, 0, 39.4), 0, 2)
    for i, x in enumerate((-10.5, 10.5)):
        add((0.98, 1.1, 36.4), (x, 0, 20.6), 2, 3 + i, sp=0.5)
        parts.append(bar((0.34, 0.16, 36.4), (x, -0.6, 20.6), 2, 5 + i, sp=0.5))
    zs = [2.4 + 9.1 * k for k in (1, 2, 3)]
    for i, x in enumerate((-3.35, 3.35)):
        add((0.42, 0.18, 36.4), (x, 0.14, 20.6), 2, 9 + i, sp=0.45)
        add((0.16, 0.62, 36.4), (x, -0.24, 20.6), 2, 11 + i, sp=0.45)
    for i, z in enumerate(zs):
        add((20.0, 0.18, 0.34), (0, 0.1, z), 0, 15 + i)
        add((20.0, 0.6, 0.15), (0, -0.25, z - 0.02), 0, 20 + i)
    for z in [2.0] + zs + [39.4]:
        for x in (-10.5, -3.35, 3.35, 10.5):
            yy = -0.52 if abs(x) < 9 and 3 < z < 38 else -0.68
            if abs(x) > 9 and 3 < z < 38:
                yy = -0.68
            if z in (2.0, 39.4) and abs(x) < 9:
                yy = -0.44
            parts.append(rivet(x + ur(-0.03, 0.03), yy, z + ur(-0.03, 0.03), 0.13))
    # cast arched braces with scrolls in the top lights
    for cx in (-6.75, 0.0, 6.75):
        hw = 3.2 if cx == 0 else 3.3
        for side in (-1, 1):
            x0, z0 = cx + side * hw, 38.8
            r = 2.4
            a = np.linspace(0, math.pi / 2, 24)
            arc = np.stack([x0 - side * r * (1 - np.cos(a)) * 1.15, np.full(24, -0.1), z0 - r * (1 - np.sin(a))], 1)
            parts.append(sweep(arc, 0.11, 'iron_paint', nseg=8, sp=0.2, up=(0, 1, 0)))
            hulls += lib.sweep_hulls(arc, 0.12, seg=0.9, nc=4)
            c = (x0 - side * 0.95, z0 - 0.82)
            sp = spiral(c, 0.66, 0.16, math.pi / 2 if side > 0 else math.pi / 2, math.pi / 2 + side * 3.6 * math.pi / 2, 50, off=-0.1)
            parts.append(sweep(sp, 0.085, 'iron_paint', nseg=8, up=(0, 1, 0)))
            hulls.append(np.array([(c[0] + 0.7 * math.cos(t), y, c[1] + 0.7 * math.sin(t)) for t in np.linspace(0, TAU, 8, endpoint=False) for y in (-0.18, -0.02)]))
    return parts, hulls, ('One 22 m bay, stone sill at the bottom; stands in the XZ plane, thickness along Y. Lights: centres '
                          'x=-6.7,0,+6.7, first pane bottom z=2.45, pitch 9.1, four rows; SM_GlassPane fits each light.')


@asset('SM_GlassPane', custom=('glass',), ground=2.5)
def glass_pane():
    p = rbox((6, 0.12, 9), 'glass', r=0.03, sp=(0.14, 0.1, 0.14), k=2, grain=0, center=(0, 0, 4.5))
    n = lib.fbm(p.V * np.array((0.6, 0, 0.22)), lib.Ctx.seed + 3, 3)
    p.V[:, 1] += 0.035 * n  # old cylinder glass is never flat
    p.chips(0.04, freq=2.5, cover=0.1)
    return [p], [box_hull(0, 0, 4.5, 6, 0.14, 9)], 'Plain old glass, slightly wavy. Fits one light of SM_GlassWallBay.'


@asset('SM_GlassPaneBroken', custom=('glass',), ground=2.5)
def glass_pane_broken():
    W, H = 3.0, 9.0
    C = np.array((0.35, 4.3))
    angs = [0.15]
    for d in (0.75, 0.55, 1.1, 0.7, 0.9, 0.6, 0.95):
        angs.append(angs[-1] + d * ur(0.9, 1.1))
    angs = [0.15 + (a - 0.15) * TAU / (angs[-1] - 0.15 + 0.73) for a in angs]
    angs.append(angs[0] + TAU)
    corners = [np.array(c, float) for c in ((W, H), (-W, H), (-W, 0), (W, 0))]

    def ray(o, a):
        d = np.array((math.cos(a), math.sin(a)))
        best = 1e9
        for axis, val in ((0, W), (0, -W), (1, H), (1, 0.0)):
            if abs(d[axis]) > 1e-9:
                t = (val - o[axis]) / d[axis]
                if t > 0:
                    best = min(best, t)
        return o + d * best, best, d

    parts, hulls = [], []
    for i in range(len(angs) - 1):
        a0, a1 = angs[i], angs[i + 1]
        o0 = C + np.array((-math.sin(a0), math.cos(a0))) * 0.022
        o1 = C - np.array((-math.sin(a1), math.cos(a1))) * 0.022
        b0, l0, d0 = ray(o0, a0)
        b1, l1, d1 = ray(o1, a1)
        cs = []
        for c in corners:
            v = c - C
            a = math.atan2(v[1], v[0])
            while a < a0:
                a += TAU
            if a < a1:
                cs.append((a, c))
        cs.sort(key=lambda t: t[0])
        missing = i == 2
        rin = lambda l: min(ur(1.5, 2.3), 0.62 * l) if not missing else 0.78 * l
        r0, r1 = rin(l0), rin(l1)
        inner = []
        m = 5
        for k in range(1, m):
            t = k / m
            a = a0 + (a1 - a0) * t
            _, lm, dm = ray(C, a)
            rr = (r0 * (1 - t) + r1 * t) * ur(0.68, 1.3)
            rr = min(max(rr, 1.25), 0.85 * lm)
            inner.append(C + dm * rr)
        poly = [o0 + d0 * r0, b0] + [c for _, c in cs] + [b1, o1 + d1 * r1] + inner[::-1]
        p = slab([tuple(q) for q in poly], 0.12, 'glass', sp=0.22, bevel=0.025)
        p.V[:, 1] += 0.035 * lib.fbm(p.V * np.array((0.6, 0, 0.22)), lib.Ctx.seed + 3, 3)
        parts.append(p)
        half = len(inner) // 2
        outer = [b0] + [c for _, c in cs] + [b1]
        k = len(outer) // 2
        groups = [[o0 + d0 * r0] + inner[:half + 1] + outer[:k + 1],
                  [o1 + d1 * r1] + inner[half:] + outer[k:]]
        for g in groups:
            if len(g) >= 3:
                hulls.append(np.array([(q[0], y, q[1]) for q in g for y in (-0.07, 0.07)]))
    return parts, hulls, ('Impact hole with radial cracks, one large piece missing; the 1 m ball passes through the hole. '
                          'Same 6x9 footprint as SM_GlassPane.')


@asset('SM_RoofBay', ground=3.0)
def roof_bay():
    parts, hulls = [], []
    u = np.array((0, 58.0, 38.0))
    Ls = float(np.linalg.norm(u))
    u /= Ls
    nrm = np.array((0, -u[2], u[1]))
    O = np.array((0, -29.0, 0))
    M = np.stack([(1, 0, 0), u, nrm], 1)

    def place(p):
        p.V = p.V @ M.T + O
        return p

    def member(size, center, grain, seed, hull=True, sp=0.6):
        parts.append(place(bar(size, center, grain, seed, sp=sp)))
        if hull:
            hulls.append(lib.box_hull(*center, *size) @ M.T + O)

    for i, x in enumerate((-10.55, 10.55)):
        member((0.88, Ls, 1.3), (x, Ls / 2, -0.4), 1, 1 + i)
        member((0.4, Ls, 0.18), (x, Ls / 2, 0.33), 1, 3 + i, hull=False)
    for i, x in enumerate((-3.35, 3.35)):
        member((0.44, Ls, 0.18), (x, Ls / 2, 0.14), 1, 5 + i)
        member((0.16, Ls, 0.62), (x, Ls / 2, -0.24), 1, 7 + i)
    for i, s in enumerate((0.45, 23.2, 46.1, Ls - 0.45)):
        member((22.0, 0.75, 0.22), (0, s, -0.62), 0, 11 + i, sp=0.35)
        member((22.0, 0.22, 0.8), (0, s, -1.1), 0, 15 + i, sp=0.35)
        member((22.0, 0.75, 0.22), (0, s, -1.58), 0, 19 + i, hull=False, sp=0.35)
        for x in (-10.55, -3.35, 3.35, 10.55):
            r = lathe([(0, -0.08), (0.17, -0.08), (0.17, 0.03), (0.11, 0.1), (0, 0.12)], 'iron_paint', n=10, sp=0.09, rad=0.02, k=2)
            r.rot('X', math.pi).move(x, s, -1.69)
            parts.append(place(r))
    # half-round gutter at the eave
    th = np.linspace(math.pi, TAU, 18)
    xs = np.linspace(-11, 11, 90)
    grid = np.array([[(x, -29.6 + 0.75 * math.cos(t), 0.0 + 0.75 * math.sin(t)) for x in xs] for t in th])
    g = sheet(grid[:, ::-1], 0.12, 'iron_paint')
    g.warp(0.04, 0.35, seed=31)
    parts.append(g)
    hulls += lib.sweep_hulls([(-11, -29.6, -0.35), (11, -29.6, -0.35)], 0.55, seg=11)
    for t in (th[0], th[-1]):
        lip = sweep([(x, -29.6 + 0.75 * math.cos(t), 0.75 * math.sin(t)) for x in (-11, 11)], 0.13, 'iron_paint', nseg=8, sp=0.6)
        parts.append(lip.warp(0.04, 0.35, seed=31))
    # ridge board and cast cresting
    top = O + u * Ls
    rb = bar((22, 0.7, 1.9), (0, top[1] - 0.1, top[2] - 0.2), 0, 41, sp=0.4)
    parts.append(rb)
    hulls.append(box_hull(0, top[1] - 0.1, top[2] - 0.2, 22, 0.7, 1.9))
    pitch = 22 / 8
    y = top[1] - 0.1
    for k in range(8):
        x = -11 + pitch * (k + 0.5)
        zb = top[2] + 0.72
        fin = lathe([(0, -0.1), (0.3, -0.1), (0.3, 0.2), (0.12, 0.35), (0.12, 1.3), (0.3, 1.55), (0.14, 1.8), (0.07, 2.1), (0, 2.45)],
                    'iron_paint', n=14, sp=0.12, rad=0.06)
        parts.append(fin.move(x, y, zb))
        hulls.append(lib.disc_hull(0.3, zb - 0.1, zb + 2.45, 6, center=(x, y, 0), r1=0.14))
        for side in (-1, 1):
            sp_ = spiral((x + side * 0.72, zb + 0.56), 0.62, 0.14, -math.pi / 2, -math.pi / 2 + side * 3.3 * math.pi, 46, off=y)
            parts.append(sweep(sp_, 0.085, 'iron_paint', nseg=7, up=(0, 1, 0)))
            hulls.append(np.array([(x + side * 0.72 + 0.66 * math.cos(t), yy, zb + 0.56 + 0.66 * math.sin(t)) for t in np.linspace(0, TAU, 8, endpoint=False) for yy in (y - 0.09, y + 0.09)]))
    # curved braces under the principal rafters at the eave and below each purlin
    for x in (-10.55, 10.55):
        for s0, size in ((0.9, 9.0), (23.7, 5.0), (46.6, 5.0)):
            a = np.linspace(0, 1, 40)
            path = np.stack([np.full(40, x), s0 + size * a, -1.0 - size * 0.34 * np.sin(math.pi * a) - 0.3], 1)
            parts.append(place(sweep(path, 1.0, 'iron_paint', cs=lib.rect_cs(0.34, 0.34, 0.07), sp=0.25, up=(1, 0, 0))))
            hulls += [h @ M.T + O for h in lib.sweep_hulls(path, 0.22, seg=2.2, nc=4)]
            c = (s0 + size * 0.5, -1.0 - size * 0.17 - 0.1)
            sp_ = spiral(c, size * 0.15, 0.12, -math.pi / 2, 2.6 * math.pi, 44, plane='YZ', off=x)
            parts.append(place(sweep(sp_, 0.11, 'iron_paint', nseg=7, up=(1, 0, 0))))
            r_ = size * 0.15 + 0.1
            hulls.append(np.array([(xx, c[0] + r_ * math.cos(t), c[1] + r_ * math.sin(t)) for t in np.linspace(0, TAU, 8, endpoint=False) for xx in (x - 0.12, x + 0.12)]) @ M.T + O)
    return parts, hulls, ('Half-span roof bay: eave at y=-29,z=local low point, ridge at y=+29, +38. Rotate 180 about Z for the '
                          'other side. No glass. Lights line up with SM_GlassWallBay bars at x=+-3.35. Origin is the bounding box '
                          'bottom centre; see bounds_min_m.')


# ------------------------------------------------------------------ brick
# Layout of Tools/art/surfaces/recipes/brick.py: 8 m tile, 2 x 6 bricks of 3.76 x 1.11 m on a 4 x 1.333 pitch.
# Each modelled brick samples one texture brick, so no painted mortar line crosses it.
BW, CH, JOINT = 4.0, 8.0 / 6, 0.23
_rowoff = np.random.default_rng([zlib.crc32(b'brick'), 1]).uniform(-18, 18, 6)
_yjit = np.random.default_rng([zlib.crc32(b'brick'), 7]).uniform(-2.5, 2.5, 12)


def texel_centre(row, col):
    """UV (metres) of the centre of texture brick (row, col)."""
    off = (row % 2) * BW * 50 + _rowoff[row] + BW * 21
    u = (off + (col + 0.5) * BW * 100) / 100
    y = (CH * 100 * 0.43 + (row + 0.5) * CH * 100 - _yjit[row * 2 + col]) / 100
    return u, 8.0 - y


def brick(L, D, Hh, seed, r=0.06, fine=True, row=None, col=None):
    sp = (0.2, 0.42, 0.165) if fine else (0.3, 0.45, 0.25)
    p = rbox((L, D, Hh), 'brick', r=r, sp=sp, k=2, grain=0, uvoff=(0, 0))
    row = int(lib.R().integers(6)) if row is None else row
    col = int(lib.R().integers(2)) if col is None else col
    uc, vc = texel_centre(row, col)
    uvs = []
    for f in p.F:
        q = p.V[f]
        n = np.abs(np.cross(q[2] - q[0], q[3] - q[1] if len(f) == 4 else q[1] - q[0]))
        a = int(np.argmax(n))
        # stretcher faces 1:1; bed and end faces are squeezed to stay inside the same texture brick
        if a == 1:
            uv = np.stack([q[:, 0] + uc, q[:, 2] + vc], 1)
        elif a == 2:
            uv = np.stack([q[:, 0] + uc, q[:, 1] * min(1, Hh / D) + vc], 1)
        else:
            uv = np.stack([q[:, 1] * 0.85 + uc, q[:, 2] + vc], 1)
        uvs.append(uv)
    p.UV = uvs
    V = p.V
    # hand-thrown: faces belly out or hollow a little, arrises wander
    V[:, 1] *= 1 + 0.03 * np.cos(V[:, 0] / L * 2.6) * np.cos(V[:, 2] / Hh * 2.2)
    V[:, 2] *= 1 + ur(-0.03, 0.03) * V[:, 0] / L * 2
    p.warp(0.035, 0.9, seed=seed)
    p.rough(0.018, 3.2, seed=seed + 1)
    p.chips(0.13, freq=2.2, seed=seed + 2, cover=0.24, c0=2.0, c1=9.0)
    p.pits(0.05, freq=3.8, seed=seed + 3, cover=0.05)
    return p


def brick_courses(courses, z_base, seed0=100):
    parts = []
    k = seed0
    for c in range(courses):
        z = z_base + c * CH + CH / 2
        for wy, yc in enumerate((-1.2, 1.2)):
            offset = 0.0 if (c + wy) % 2 == 0 else BW / 2
            edges = [-11.0] + [x for x in (-11 + offset + i * BW for i in range(7)) if -10.9 < x < 10.9] + [11.0]
            for a, b in zip(edges[:-1], edges[1:]):
                L = b - a - JOINT * ur(0.85, 1.1)
                k += 1
                p = brick(L, 2.1, (CH - JOINT) * ur(0.97, 1.02), k)
                p.rot('Y', ur(-0.005, 0.005)).rot('Z', ur(-0.014, 0.014))
                p.move((a + b) / 2, yc + ur(-0.06, 0.06), z + ur(-0.025, 0.025))
                parts.append(p)
    core = rbox((21.96, 4.04, courses * CH - 0.04), 'stone', r=0.03, sp=(0.3, 0.5, 0.11), k=2, grain=0,
                center=(0, 0, z_base + courses * CH / 2))
    core.rough(0.05, 2.8, seed=seed0)
    core.dirt = 0.12
    parts.append(core)
    return parts


def dressed_stone(size, center, seed):
    s = rbox(size, 'stone', r=0.09, sp=(0.22, 0.18, 0.16), k=3, grain=0, center=center)
    s.warp(0.035, 0.3, seed=seed).rough(0.035, 2.0, seed=seed).chips(0.28, freq=1.1, seed=seed, cover=0.25, c0=1.5, c1=7)
    s.pits(0.09, freq=2.0, seed=seed + 4, cover=0.06)
    return s


@asset('SM_BrickWall', ground=3.0, wear=(1.5, 10.0))
def brick_wall():
    parts = brick_courses(9, 0.0)
    hulls = [box_hull(0, 0, 6.0, 22, 4.5, 12.0)]
    for i, x in enumerate((-5.5, 5.5)):
        s = dressed_stone((10.9, 5.0, 2.0), (x, 0, 13.0), i)
        V = s.V
        top = np.clip((V[:, 2] - 13.0) / 1.0, 0, 1)
        V[:, 2] -= top * 0.45 * (np.abs(V[:, 1]) / 2.5) ** 2
        parts.append(s)
        hulls.append(box_hull(x, 0, 12.9, 10.9, 4.9, 1.8))
    return parts, hulls, ('Nine brick courses and a stone coping, 14 high; tiles side by side in X. Stack on '
                          'SM_BrickWallBase: base at z=-28, this at z=-14, glass bay at z=0.')


@asset('SM_BrickWallBase', ground=4.0, wear=(1.5, 10.0))
def brick_wall_base():
    z0 = 14.0 - 10 * CH
    parts = brick_courses(10, z0, seed0=300)
    for i, x in enumerate((-7.33, 0.0, 7.33)):
        parts.append(dressed_stone((7.25, 4.75, z0), (x, 0, z0 / 2), 20 + i))
    return parts, [box_hull(0, 0, 7.0, 22, 4.6, 14.0)], 'Lower brickwork on a stone footing, 14 high, goes under SM_BrickWall.'


# ------------------------------------------------------------------ floor
# Layout of recipes/floor_tile.py: 12 m tile, 4 x 4 encaustic tiles of 3 m, centres on multiples of 3 m.
TS, TGAP = 3.0, 0.08


def split_by_face(p, keep_fn, other):
    """Faces passing keep_fn(normal) stay in p's slot, the rest become a second part in slot `other`."""
    N = []
    for f in p.F:
        q = p.V[f]
        n = np.cross(q[2] - q[0], (q[3] if len(f) == 4 else q[0]) - q[1])
        N.append(n / max(np.linalg.norm(n), 1e-12))
    out = []
    for mat, want in ((p.M, True), (other, False)):
        ids = [i for i, n in enumerate(N) if bool(keep_fn(n, p.V[p.F[i]].mean(0))) == want]
        q = Part(p.V, [p.F[i] for i in ids], [p.UV[i] for i in ids], mat)
        q.tag, q.dirt = p.tag, p.dirt
        out.append(q)
    return out


def tile_uv(p, centre, i, j):
    """Face pattern from the plan position inside the tile, so it lands on one texture tile."""
    p.UV = [np.stack([p.V[f, 0] - centre[0] + TS * (i % 4), p.V[f, 1] - centre[1] + TS * (j % 4)], 1) if np.ptp(p.V[f, 2]) < 0.6 * max(np.ptp(p.V[f, 0]), np.ptp(p.V[f, 1]))
            else uv for f, uv in zip(p.F, p.UV)]


def clay_sides(p):
    """Glazed face on top, unglazed clay body round the sides."""
    return split_by_face(p, lambda n, c: n[2] > 0.6, 'terracotta')


def tile_part(seed, sx=TS - TGAP, sy=TS - TGAP):
    h = (sx / 2 - 0.13, sy / 2 - 0.13)
    p = rbox((sx + ur(-0.02, 0.01), sy + ur(-0.02, 0.01), 0.62), 'floor_tile', r=0.035, sp=(0.3, 0.3, 0.2), k=2, grain=0,
             extra=((-h[0], h[0]), (-h[1], h[1]), ()))
    p.warp((0.008, 0.008, 0.016), 0.7, seed=seed)
    p.chips(0.12, freq=2.0, seed=seed, cover=0.18, c0=2.0, c1=9.0)
    p.pits(0.022, freq=3.4, seed=seed + 1, cover=0.02)
    return p


@asset('SM_FloorPatch', collision='complex', ground=0.9, moss_freq=0.16)
def floor_patch():
    parts = []
    bed = rbox((39.98, 39.98, 0.98), 'soil', r=0.03, sp=(0.34, 0.34, 0.3), k=2, grain=0, center=(0, 0, 0.49))
    bed.rough(0.05, 1.9, seed=2)
    bed = split_by_face(bed, lambda n, c: n[2] > -0.9, 'soil')[0]  # nothing sees the underside
    bed.weld()
    bed.dirt = 0.3
    parts.append(bed)
    lifted = {(2, 9): 1, (9, 3): 2, (11, 11): 3, (6, 6): 4}
    cells = [(-20 + TS * i, min(-20 + TS * (i + 1), 20.0)) for i in range(14)]
    k = 0
    for i, (xa, xb) in enumerate(cells):
        for j, (ya, yb) in enumerate(cells):
            k += 1
            x, y = xa + TS / 2, ya + TS / 2
            sx, sy = min(TS, xb - xa) - TGAP, min(TS, yb - ya) - TGAP
            cx, cy = xa + sx / 2 + TGAP / 2, ya + sy / 2 + TGAP / 2
            z = 1.14 + ur(-0.03, 0.03)
            mode = lifted.get((i, j))
            if mode == 4:  # cracked into three, pieces settled unevenly
                h = (TS - TGAP) / 2
                crack = [(-h, ur(-0.2, 0.3)), (-0.5, 0.06), (0.12, -0.27), (0.66, -0.12), (h, -0.54)]
                lower = [(-h, -h), (h, -h)] + [(a, b - 0.025) for a, b in crack[::-1]]
                up1 = [(a, b + 0.025) for a, b in crack[:3]] + [(0.33, 0.3), (0.18, 0.85), (0.42, h), (-h, h)]
                up2 = [(0.16, -0.24)] + [(a, b + 0.025) for a, b in crack[3:]] + [(h, h), (0.47, h), (0.23, 0.85), (0.38, 0.3)]
                for poly, tz, tx, ty in ((lower, 0.0, 0.0, 0.0), (up1, 0.05, 0.05, 0.025), (up2, -0.08, -0.03, 0.06)):
                    p = slab(poly, 0.62, 'floor_tile', sp=0.2, bevel=0.035)
                    p.rot('X', math.pi / 2)
                    tile_uv(p, (0, 0), i, j)
                    p.rot('X', tx).rot('Y', ty)
                    p.rough(0.01, 2.5, seed=k).chips(0.1, freq=2.0, seed=k, cover=0.2)
                    p.move(x, y, z + tz)
                    parts += clay_sides(p)
                continue
            p = tile_part(k, sx, sy)
            tile_uv(p, (0, 0), i, j)
            a, b = clay_sides(p)
            for q in (a, b):
                if mode:
                    axis = 'X' if mode != 2 else 'Y'
                    ang = math.radians({1: 9.0, 2: -12.0, 3: 6.0}[mode])
                    q.rot(axis, ang)
                    q.move(0, 0, 1.46 * abs(math.sin(ang)) * 0.85)
                    q.rot('Z', 0.05)
                else:
                    q.rot('Z', 0.004 * math.sin(k * 7.3))
                q.move(cx, cy, z)
            if not mode:
                tilt_x, tilt_y = ur(-0.006, 0.006), ur(-0.006, 0.006)
                for q in (a, b):
                    q.rot('X', tilt_x, (cx, cy, z)).rot('Y', tilt_y, (cx, cy, z))
            parts += [a, b]
    # crumbs of grout and grit round the lifted tiles
    for n in range(72):
        i, j = list(lifted)[n % 4]
        c = lib.rbox((ur(0.08, 0.3), ur(0.08, 0.3), ur(0.05, 0.14)), 'stone', r=0.035, sp=0.09, k=2)
        c.rough(0.025, 5.0, seed=n).rot('Z', ur(0, TAU)).rot('X', ur(-0.4, 0.4))
        side = ur(-1.8, 1.8)
        dx, dy = (side, 1.52 * (1 if n % 2 else -1)) if n % 3 else (1.52 * (1 if n % 2 else -1), side)
        c.move(-20 + TS * i + 1.5 + dx + ur(-0.1, 0.1), -20 + TS * j + 1.5 + dy + ur(-0.1, 0.1), 1.0)
        parts.append(c)
    return parts, [], ('40x40 encaustic tile floor on a soil bed; 3 m tiles to match the floor_tile texture, a cut row at +X and +Y; '
                       'three tiles lifted, one cracked. collision: complex. Tile tops about z=1.45.')


@asset('SM_Column', ground=8.0)
def column():
    prof = [(0, 0), (1.5, 0), (1.5, 1.3), (1.3, 1.5), (1.3, 1.9), (1.46, 2.2), (1.46, 2.6), (1.16, 3.0), (1.16, 3.6), (1.02, 4.0),
            (1.0, 25.2), (1.18, 25.5), (1.24, 25.9), (1.18, 26.3), (1.0, 26.6),
            (0.96, 51.2), (1.14, 51.5), (1.2, 51.9), (1.14, 52.3), (0.96, 52.6),
            (0.9, 70.0), (1.1, 70.4), (1.1, 70.9), (0.92, 71.3), (0.94, 73.0), (1.05, 74.6), (1.3, 75.8), (1.5, 76.4), (1.5, 77.0),
            (1.38, 77.2), (1.38, 78.0), (0, 78.0)]
    p = lathe(prof, 'iron_paint', n=96, sp=0.34, rad=0.09)
    V = p.V
    r = np.hypot(V[:, 0], V[:, 1])
    th = np.arctan2(V[:, 1], V[:, 0])
    z = V[:, 2]
    band = lib.smooth01(4.6, 5.6, z) * (1 - lib.smooth01(24, 25, z)) + lib.smooth01(27, 28, z) * (1 - lib.smooth01(50, 51, z)) \
        + lib.smooth01(53, 54, z) * (1 - lib.smooth01(68, 69, z))
    flute = np.clip(np.cos(12 * th) * 1.7, 0, 1)
    k = 1 - 0.1 * band * flute / np.maximum(r, 0.3)
    V[:, 0] *= k
    V[:, 1] *= k
    p.warp((0.02, 0.02, 0), 0.12).chips(0.05, freq=1.6, cover=0.15, c0=2, c1=8)
    parts = [p]
    for i in range(8):
        a = TAU * i / 8
        # acanthus-like curled leaves round the capital
        path = lib.smooth_path([(0.92, 0, 72.6), (1.0, 0, 74.2), (1.28, 0, 75.5), (1.52, 0, 75.75), (1.6, 0, 75.45), (1.46, 0, 75.3)], 10)
        leaf = sweep(path, lambda t: 1.0 - 0.45 * t, 'iron_paint', cs=lib.rect_cs(0.14, 0.5, 0.06), sp=0.12, up=(0, 1, 0))
        parts.append(leaf.rot('Z', a))
        for zz in (2.95, 71.0):
            b = lathe([(0, -0.06), (0.11, -0.06), (0.11, 0.02), (0.07, 0.08), (0, 0.09)], 'iron_paint', n=8, sp=0.08, rad=0.02, k=2)
            b.rot('Y', math.pi / 2).move(1.14 if zz < 10 else 1.08, 0, zz).rot('Z', a + 0.39)
            parts.append(b)
    # base flange with holding-down bolts
    parts.append(lathe([(0, 0), (2.2, 0), (2.25, 0.08), (2.25, 0.34), (2.12, 0.46), (1.75, 0.52), (1.55, 0.75), (0, 0.76)], 'iron_paint', n=64, sp=0.16, rad=0.05))
    for i in range(6):
        a = TAU * i / 6 + 0.2
        for prof, zb in (([(0, 0), (0.24, 0), (0.24, 0.05), (0, 0.06)], 0.46), ([(0, 0), (0.15, 0), (0.15, 0.16), (0.1, 0.2), (0, 0.21)], 0.5)):
            parts.append(lathe(prof, 'iron_paint', n=6 if zb > 0.48 else 20, sp=0, rad=0.02, k=2).move(1.92 * math.cos(a), 1.92 * math.sin(a), zb))
    # collar rings
    for zz, r0 in ((8.0, 1.0), (16.5, 1.0), (38.0, 0.97), (60.0, 0.93), (68.6, 0.91)):
        parts.append(lathe([(r0 - 0.12, zz - 0.34), (r0 + 0.1, zz - 0.3), (r0 + 0.11, zz - 0.14), (r0 + 0.26, zz - 0.07), (r0 + 0.27, zz + 0.07),
                            (r0 + 0.11, zz + 0.14), (r0 + 0.1, zz + 0.3), (r0 - 0.12, zz + 0.34)], 'iron_paint', n=72, sp=0.1, rad=0.035, k=2))
    # four cast brackets carrying the roof members, each a scroll with leaves
    br_hulls = []
    for k in range(4):
        ang = TAU * k / 4
        curve_ = lib.smooth_path([(1.0, 0, 69.4), (1.25, 0, 72.4), (1.9, 0, 74.9), (3.0, 0, 76.7), (3.55, 0, 77.55)], 14)
        parts.append(sweep(curve_, 1.0, 'iron_paint', cs=lib.rect_cs(0.3, 0.34, 0.07), sp=0.14, up=(0, 1, 0)).rot('Z', ang))
        parts.append(sweep([(0.9, 0, 77.6), (3.7, 0, 77.6)], 1.0, 'iron_paint', cs=lib.rect_cs(0.42, 0.4, 0.07), sp=0.16, up=(0, 1, 0)).rot('Z', ang))
        for cx, cz, R, hand in ((2.05, 76.4, 0.82, 1), (1.62, 73.3, 0.42, -1), (3.05, 77.1, 0.3, 1)):
            t = np.linspace(0, 1, 60)
            q = math.pi * 0.2 + hand * 1.6 * TAU * (1 - t)
            rr = 0.1 + (R - 0.1) * t ** 0.8
            path = np.stack([cx + rr * np.cos(q), np.zeros(60), cz + rr * np.sin(q)], 1)
            parts.append(sweep(path, 1.0, 'iron_paint', cs=lib.rect_cs(0.14, 0.2, 0.04), sp=0.09, up=(0, 1, 0)).rot('Z', ang))
        for at, ln, tilt in ((18, 1.0, 0.7), (30, 0.85, 0.35), (41, 0.65, 0.1)):
            p0 = curve_[min(at, len(curve_) - 2)]
            path = lib.smooth_path([p0, p0 + (ln * 0.3, 0, ln * 0.62), p0 + (ln * (0.75 + tilt * 0.2), 0, ln * 0.6), p0 + (ln * 0.85, 0, ln * 0.3)], 10)
            leaf = sweep(path, lambda q_: max(0.08, math.sin(math.pi * (0.12 + 0.88 * q_))) * (1 + 0.12 * math.sin(q_ * 40)), 'iron_paint',
                         cs=lib.rect_cs(0.07, 0.62, 0.03), sp=0.07, up=(0, 1, 0))
            parts.append(leaf.rot('Z', ang))
        Rm = np.array(lib.Matrix.Rotation(ang, 3, 'Z'))
        for seg in ([(1.0, 69.4), (1.9, 74.9)], [(1.9, 74.9), (3.5, 77.55)]):
            pts = np.array([(x + dx, y, z) for x, z in seg for dx in (-0.2, 0.2) for y in (-0.2, 0.2)])
            br_hulls.append(pts @ Rm.T)
        br_hulls.append(np.array([(x, y, z) for x in (0.9, 3.7) for y in (-0.22, 0.22) for z in (77.4, 77.82)]) @ Rm.T)
    hulls = [lib.disc_hull(1.5, 0, 2.7, 16), lib.disc_hull(1.08, 2.7, 25.3, 16, r1=1.04), lib.disc_hull(1.24, 25.3, 26.5, 16),
             lib.disc_hull(1.02, 26.5, 51.3, 16, r1=0.98), lib.disc_hull(1.2, 51.3, 52.5, 16),
             lib.disc_hull(0.98, 52.5, 72.5, 16, r1=0.94), lib.disc_hull(0.95, 72.5, 76.0, 16, r1=1.45), lib.disc_hull(1.5, 76.0, 78.0, 16)]
    hulls += br_hulls + [lib.disc_hull(2.25, 0, 0.5, 16)]
    return parts, hulls, 'Cast iron column: bolted base flange, fluted shaft, collar rings, leaf capital with four brackets toward +-X and +-Y.'
