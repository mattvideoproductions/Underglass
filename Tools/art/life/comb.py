"""C1: broken corner of honeycomb. Slots wax + honey (tileable, box UVs in metres)."""
import numpy as np
from core import *

FLAT = .35
R = FLAT / 3 ** .5
MID, TOP = 1.5, 2.96
OUTLINE = np.array([(0, 0), (9, 0), (9.1, 1.5), (7.4, 2.1), (6.7, 3.4), (5.2, 3.7), (4.4, 5.1), (2.6, 5.2), (1.7, 6.0), (0, 6.0)], float)

OUTLINE = OUTLINE * np.array((.905, .89))

def inside(p, poly):
    x, y = p; c = False
    for (x0, y0), (x1, y1) in zip(poly, np.roll(poly, -1, 0)):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0): c = not c
    return c

# 24 points round a flat-sided hexagon, 4 per edge; corners at 30 + 60k degrees (pointy top, rows along X)
_C = np.array([(np.cos(np.pi / 6 + k * np.pi / 3), np.sin(np.pi / 6 + k * np.pi / 3)) for k in range(7)])
HEX = np.array([_C[k] + (_C[k + 1] - _C[k]) * j / 4 for k in range(6) for j in range(4)])
HEX = np.vstack([HEX, HEX[:1]])

def hex_rings(cx, cy, spec, seed, wob=.012):
    """spec: list of (radius factor, z). World-space wobble so shared borders stay welded."""
    P = np.array([np.stack([cx + HEX[:, 0] * R * f, cy + HEX[:, 1] * R * f, np.full(len(HEX), z, float)], 1) for f, z in spec])
    q = P * 4.1
    P[..., 0] += (fbm(q, seed, 2) - .5) * wob * 3
    P[..., 1] += (fbm(q + 7.7, seed + 1, 2) - .5) * wob * 3
    P[..., 2] += (fbm(P * 2.3, seed + 2, 3) - .5) * .07 + (vnoise(P * 17, seed + 3) - .5) * .012
    P[:, -1] = P[:, 0]
    return P

def surface(P, centre, sheet_kind, slot, **kw):
    """Cap rings with a centre point."""
    c = np.broadcast_to(np.asarray(centre, float), (1, P.shape[1], 3))
    return tag(Sheet(np.concatenate([P, c]), sheet_kind, **kw), slot)

def cell(cx, cy, state, r, sign, floor):
    """sign +1 upper face, -1 lower face. Returns sheets."""
    z = lambda d: MID + sign * (TOP - MID - d)
    crest = [(1.0, z(.022)), (.945, z(0)), (.875, z(-.006)), (.835, z(.018)), (.815, z(.07))]
    out = []
    if state == 'capped':
        dome = r.uniform(.035, .085)
        P = hex_rings(cx, cy, [(1.0, z(.02)), (.93, z(-.012)), (.84, z(-.006)), (.66, z(-dome * .7)), (.42, z(-dome)), (.2, z(-dome * 1.08))], 11)
        P[2:, :, 2] += sign * (fbm(P[2:] * 13, 23, 3) - .5) * .05
        c = (cx, cy, z(-dome * 1.05) + r.uniform(-.008, .008))
        sh = surface(P, c, 'cap', 'wax')
        out.append(sh)
    elif state == 'honey':
        level = r.uniform(.07, .3)
        P = hex_rings(cx, cy, crest + [(.805, z(level)), (.79, z(level + .14))], 11)
        out.append(tag(Sheet(P, 'wall'), 'wax'))
        Q = hex_rings(cx, cy, [(.83, z(level - .035)), (.77, z(level + .005)), (.62, z(level + .022)), (.34, z(level + .026))], 13, wob=.004)
        Q[..., 2] = np.clip(Q[..., 2], min(z(level - .08), z(level + .08)), max(z(level - .08), z(level + .08)))
        bulge = r.uniform(-.015, .05)
        out.append(surface(Q, (cx, cy, z(level + .02 - bulge)), 'honey', 'honey'))
    else:
        d = floor
        spec = crest + [(.805, z(.3)), (.80, z(d * .55)), (.79, z(d - .22)), (.70, z(d - .09)), (.45, z(d - .02))]
        P = hex_rings(cx, cy, spec, 11)
        out.append(surface(P, (cx, cy, z(d + .04)), 'wall', 'wax'))
    if sign < 0:
        for s in out: s.P = s.P[::-1]
    for s in out:
        dep = np.clip(sign * (z(0) - s.P[..., 2]) / 1.4, 0, 1)
        s.cav = dep ** .6
        s.wear = np.clip(1 - sign * (z(0) - s.P[..., 2]) / .02, 0, 1)
    return out

def wall_fin(a, b, z0, z1, r, seed):
    """A snapped piece of cell wall between hex corners a,b: thin closed slab with a ragged top."""
    n = 9; m = 6
    t = np.linspace(0, 1, n)
    d = b - a; nrm = nz(np.array((-d[1], d[0])))
    top = z1 - r.uniform(0, .45) * vnoise(np.stack([t * 4 + seed, t * 0, t * 0], 1), seed) - .12 * np.abs(np.sin(t * r.uniform(3, 9) + seed))
    rows = []
    loop = [(-1, k / (m - 1)) for k in range(m)] + [(1, k / (m - 1)) for k in range(m - 1, -1, -1)]
    loop.append(loop[0])
    for side, h in loop:
        th = .026 * (1 - .55 * h ** 3)
        p = a[None, :] + d[None, :] * t[:, None] + nrm[None, :] * side * th
        z = z0 + (top - z0) * h
        p = np.stack([p[:, 0], p[:, 1], z], 1)
        p[:, :2] += nrm[None, :] * ((fbm(p * 3.5, 31, 3) - .5) * .11 * h)[:, None]
        rows.append(p)
    P = np.stack(rows, 0)
    sheets = [tag(Sheet(P, 'broken', wear=.8), 'wax')]
    for i in (0, n - 1):                                   # end caps
        sheets.append(tag(Sheet(np.stack([P[:m, i], P[2 * m - 1:m - 1:-1, i]], 1), 'broken', wear=.8), 'wax'))
    return sheets

def blob(c, rad, seed, slot='honey', squash=1.0, sub=3):
    V, F = ico(sub)
    V = V * np.array(rad, float)
    V = V * (1 + (fbm(V * 3 + seed, seed, 3) - .5) * .35)[:, None]
    V[:, 2] *= squash
    return Soup(V + np.asarray(c), F, slot)

def honeycomb():
    r = rng('honeycomb')
    dy = FLAT * 3 ** .5 / 2
    cells = {}
    for j in range(-1, 24):
        for i in range(-1, 30):
            c = np.array((i * FLAT + (j % 2) * FLAT / 2 + .2, j * dy + .2))
            wob = (vnoise(np.array((c[0] * 1.7, c[1] * 1.7, 0.)), 5) - .5) * .5
            if inside(c + wob * np.array((1, 1)), OUTLINE): cells[(i, j)] = c
    keys = list(cells)
    lo = np.array([cells[k] for k in keys])
    items = []
    state = {}
    for k in keys:
        c = cells[k]
        n = float(fbm(np.array((c[0] * .55, c[1] * .55, 0.)), 41, 2))
        q = r.random()
        if c[1] > 3.3 - .25 * c[0] + (n - .5) * 3 and c[0] < 5.5: s = 'capped' if q < .9 else 'honey'
        elif n > .5: s = 'honey' if q < .82 else 'empty'
        else: s = 'empty' if q < .72 else ('honey' if q < .92 else 'capped')
        state[k] = s
    for k in keys:
        c = cells[k]
        items += cell(c[0], c[1], state[k], r, 1, r.uniform(1.15, 1.36))
        under = 'capped' if r.random() < .3 else 'empty'
        sh = cell(c[0], c[1], under, r, -1, r.uniform(.9, 1.3))
        for s in sh:                                       # the unseen face at lower density
            s.P = s.P[:, ::2] if s.P.shape[1] == 25 else s.P
            for a in ('wear', 'cav'): setattr(s, a, getattr(s, a)[:, ::2])
            s.fields = {f: v[:, ::2] for f, v in s.fields.items()}
        items += sh
    # outer skirt on every border edge, and snapped neighbour walls on the broken side
    def neighbours(i, j):
        o = j % 2
        return [(i + 1, j), (i + o, j + 1), (i - 1 + o, j + 1), (i - 1, j), (i - 1 + o, j - 1), (i + o, j - 1)]
    fins = 0
    for k in keys:
        c = cells[k]
        nb = neighbours(*k)
        for e in range(6):
            # edge e spans corners at (30+60e)..(90+60e) degrees; its neighbour sits at 60+60e
            ang = np.pi / 3 * (e + 1)
            want = c + FLAT * np.array((np.cos(ang), np.sin(ang)))
            if any(q in cells and np.linalg.norm(cells[q] - want) < .1 for q in nb): continue
            seg = HEX[e * 4:e * 4 + 5] * R + c
            m = 24
            zz = np.linspace(.022, 2 * (TOP - MID) - .022, m)
            P = np.stack([np.stack([seg[:, 0], seg[:, 1], np.full(5, TOP - z)], 1) for z in zz])
            q = P * 4.1
            P[..., 0] += (fbm(q, 11, 2) - .5) * .036; P[..., 1] += (fbm(q + 7.7, 12, 2) - .5) * .036
            P[..., 2] += (fbm(P * 2.3, 13, 3) - .5) * .07 + (vnoise(P * 17, 14) - .5) * .012
            out = np.array((np.cos(ang), np.sin(ang), 0))
            f = np.sin(np.linspace(0, np.pi, m)) ** .35
            # a torn face: big lumps, stepped ledges, the midwall standing proud
            q2 = P * np.array((1.0, 1.0, .5))
            bulge = .05 + (fbm(q2 * 1.25, 51, 3) - .5) * .75 + (vnoise(P * 4.5, 52) - .5) * .16
            step = P[..., 2] * 2.4 + fbm(P * 1.4, 53) * 3.0
            bulge += .13 * (np.abs((step % 1.0) - .5) * 2 - .5)
            bulge += .14 * np.exp(-((P[..., 2] - MID) / .14) ** 2)
            bulge = np.maximum(bulge, -.035)
            P += out * (bulge * f[:, None])[..., None]
            P[..., 2] += (fbm(P * 2.0, 54) - .5) * .22 * f[:, None]
            items.append(tag(Sheet(P, 'broken', wear=.6, cav=np.clip(.5 - bulge * 2, 0, 1)), 'wax'))
            natural = c[0] < .55 or c[1] < .55 or (c[1] > 5.6 and c[0] < 1.7)
            if not natural and r.random() < .5:
                n2 = want
                for ee in r.choice(6, size=int(r.integers(1, 4)), replace=False):
                    a = n2 + _C[ee] * R * .98; b = n2 + _C[ee + 1] * R * .98
                    if np.dot((a + b) / 2 - n2, out[:2]) < -.12: continue      # shared with the whole cell
                    z0 = r.choice([MID - .25, 1.9, .25])
                    items += wall_fin(a, b, z0, z0 + r.uniform(.45, 1.1), r, int(r.integers(1000)))
                    fins += 1
    # honey that has run out of the break: drips, beads and a pool
    edge = [cells[k] for k in keys if state[k] == 'honey' and any(q not in cells for q in neighbours(*k)) and cells[k][0] > 2 and cells[k][1] > 1]
    r.shuffle(edge)
    for c in edge[:9]:
        out = nz(np.array((c[0] - 3.0, c[1] - 1.5, 0)))
        p0 = np.array((c[0], c[1], TOP - .12))
        path = [p0, p0 + out * .2 + (0, 0, .02), p0 + out * .36 + (0, 0, -.35), p0 + out * .40 + (0, 0, -r.uniform(.8, 1.6))]
        items.append(tag(tube(path, lambda s: .085 - .06 * np.sin(np.pi * np.clip(s * 1.05, 0, 1)) ** .7 + .03 * np.exp(-((s - .93) / .06) ** 2), kind='honey', nring=26, nseg=14), 'honey'))
        items.append(blob(path[-1], (.085, .085, .12), int(r.integers(99))))
    for c, rad in (((7.6, 2.75), (.95, .6, .09)), ((8.0, 2.45), (.45, .5, .07)), ((3.6, 5.6), (.55, .42, .08))):
        items.append(blob((c[0], c[1], .03), rad, int(r.integers(99)), sub=4))
    for c in ((8.7, 3.0), (6.0, 4.5), (8.9, 2.3), (7.2, 3.6)):          # wax crumbs
        items.append(blob((c[0], c[1], .07), r.uniform(.07, .17, 3), int(r.integers(99)), 'wax', .6, 2))
    # recentre to the footprint, rest on z = 0
    V = np.concatenate([(i.P if isinstance(i, Sheet) else i.V).reshape(-1, 3) for i in items])
    lo, hi = V.min(0), V.max(0)
    ctr = np.array(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, max(lo[2], -.02)))
    hulls = []
    z0, z1 = 0, TOP - .08
    for poly in ([(0, 0), (9, 0), (9, 1.6), (5.2, 3.3), (0, 3.3)], [(0, 3.3), (5.2, 3.3), (4.2, 5.1), (1.8, 5.8), (0, 5.8)]):
        hulls.append(np.array([(x, y, z) for x, y in poly for z in (z0, z1)], float))
    print('honeycomb cells', len(keys), 'fins', fins, {s: list(state.values()).count(s) for s in ('empty', 'honey', 'capped')})
    p = P_('SM_Honeycomb', items, hulls, pivot=ctr, collision='convex', recalc=True,
           notes='source of HONEY; pivot bottom centre; slots wax + honey, box UVs in metres (suggested tile 2 m); empty cells 1.2-1.35 m deep')
    return p.localise()

def g_wax():
    return [honeycomb()]
