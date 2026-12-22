"""Leaf outlines, veins, bites and atlas layout. Shared by textures.py and the mesh builder
so that painted veins and modelled relief sit in the same place. Pure numpy.
Leaf space: x across, y along, unit = blade length (junction at 0,0, tip near y=1)."""
import numpy as np

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

class Shape:
    """Width-curve leaf along a midrib."""
    radial = False
    def __init__(s, wmax, prof, veins=(), teeth=None, lobes=None, back=0.0, notch=0.0, rows=None, bites=()):
        s.wmax, s.prof, s.teeth, s.lobes, s.back, s.notch = wmax, np.array(prof, float), teeth, lobes, back, notch
        s.rows, s.veins, s.bites = rows, list(veins), list(bites)
        pad = 1.12
        s.xmin, s.xmax = -wmax * pad, wmax * pad
        s.ymin, s.ymax = -back - 0.04, 1.04

    def halfw(s, t):
        t = np.clip(t, 0, 1)
        k = np.linspace(0, 1, 401)
        w = np.interp(k, s.prof[:, 0], s.prof[:, 1])
        g = np.exp(-0.5 * (np.arange(-10, 11) / 4.0) ** 2); g /= g.sum()
        w = np.convolve(np.pad(w, 10, mode='edge'), g, mode='valid')
        w = np.interp(t, k, w)
        if s.teeth:
            n, a = s.teeth
            w = w * (1 + a * (((t * n) % 1.0) ** 1.6 - 0.45) * smooth(0.06, 0.2, t) * (1 - smooth(0.9, 1, t)))
        if s.lobes:
            n, a, ph = s.lobes
            w = w * (1 - a + a * np.abs(np.sin(np.pi * (t * n + ph))) ** 0.55)
        return w * s.wmax

    def limit(s, t, sign, variant):
        """Half width after the bites of the damaged variants."""
        w = s.halfw(t)
        if variant >= 2:
            for side, t0, r, depth in s.bites[: (2 if variant == 2 else len(s.bites))]:
                edge = np.abs(t - t0) < r
                cut = np.sqrt(np.maximum(0, 1 - ((t - t0) / r) ** 2)) * depth * s.wmax
                w = np.where(edge & (np.asarray(sign) == side), np.maximum(w - cut, 0.06 * s.wmax), w)
        return w

    def point(s, t, u, variant):
        t = np.asarray(t, float); u = np.asarray(u, float)
        x = u * s.limit(t, np.sign(u), variant)
        y = t - s.back * np.abs(u) ** 1.5 * np.clip(1 - t / 0.18, 0, 1) ** 1.5 - s.notch * (1 - np.abs(u)) ** 2 * smooth(0.72, 1, t)
        return x, y

    def grid(s, rows, cols, variant):
        t = np.array(s.rows, float) if s.rows is not None else np.linspace(0, 1, rows)
        u = np.linspace(-1, 1, cols)
        u = np.sign(u) * np.abs(u) ** 0.9
        U, T = np.meshgrid(u, t)
        x, y = s.point(T, U, variant)
        return x, y, U, T

    def edge(s, X, Y):
        """(relative across -1..1, t) for painting."""
        t = np.clip(Y, 0, 1)
        return X / np.maximum(s.halfw(t), 1e-4), t

class Radial:
    """Palmate leaf around the petiole junction (ivy). theta 0 = tip."""
    radial = True
    def __init__(s, ctrl, veins=(), bites=()):
        s.ctrl = np.array(ctrl, float); s.veins = list(veins); s.bites = list(bites)
        s.xmin, s.xmax, s.ymin, s.ymax = -0.85, 0.85, -0.52, 1.05

    def radius(s, th, variant=0):
        a = np.abs(th)
        r = np.interp(a, s.ctrl[:, 0], s.ctrl[:, 1])
        if variant >= 2:
            for th0, w, depth in s.bites[: (1 if variant == 2 else len(s.bites))]:
                r = r - depth * np.sqrt(np.maximum(0, 1 - ((th - th0) / w) ** 2))
        return np.maximum(r, 0.06)

    def grid(s, rows, cols, variant):
        lob = [0, 55, -55, 125, -125]
        th = np.unique(np.concatenate([np.linspace(-172, 172, cols), lob]))
        rr = np.linspace(0, 1, rows) ** 0.85; rr[0] = 0.006
        TH, RR = np.meshgrid(th, rr)
        R = s.radius(TH, variant) * RR
        x, y = R * np.sin(np.radians(TH)), R * np.cos(np.radians(TH))
        return x, y, TH / 172.0, RR

    def edge(s, X, Y):
        th = np.degrees(np.arctan2(X, Y)); r = np.hypot(X, Y)
        t = r / s.radius(th)
        return t, np.clip(Y, 0, 1)

def seg_field(X, Y, veins):
    """veins: list of (points[(x,y)..], width_start, width_end, rank). Returns mid, side fields 0..1."""
    mid = np.zeros(X.shape); side = np.zeros(X.shape)
    for pts, w0, w1, rank in veins:
        pts = np.array(pts, float)
        seg = np.diff(pts, axis=0); ln = np.hypot(seg[:, 0], seg[:, 1]); cum = np.concatenate([[0], np.cumsum(ln)])
        for i in range(len(seg)):
            ax, ay = pts[i]; dx, dy = seg[i]
            h = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
            d2 = (X - ax - h * dx) ** 2 + (Y - ay - h * dy) ** 2
            w = w0 + (w1 - w0) * (cum[i] + h * ln[i]) / cum[-1]
            v = np.exp(-d2 / (w * w))
            if rank == 0: np.maximum(mid, v, out=mid)
            else: np.maximum(side, v, out=side)
    return mid, side

def pinnate(shape_w, n, start, end, rise, reach, w=0.006, bend=0.35, alt=0.5):
    """Side veins leaving the midrib and curving toward the tip."""
    out = []
    for i in range(n):
        for k, sg in enumerate((-1, 1)):
            t = start + (end - start) * (i + alt * k) / n
            hw = shape_w(min(1, t + rise * 0.8)) * reach
            out.append(([(0, t), (sg * hw * 0.45, t + rise * (0.5 - bend * 0.3)), (sg * hw * 0.8, t + rise * 0.82), (sg * hw, t + rise * 1.05)], w, w * 0.35, 1))
    return out

def midrib(w0, w1, end=0.97):
    return ([(0, -0.02), (0, end)], w0, w1, 0)

def arcuate(shape, fracs, w):
    out = []
    for f in fracs:
        for sg in (-1, 1):
            t = np.linspace(0.0, 0.985, 14)
            x = sg * f * shape.halfw(t) * smooth(0, 0.3 + 0.25 * f, t) ** 0.7
            out.append((list(zip(x, t)), w, w * 0.4, 1))
    return out

def _make():
    S = {}
    bites = [(1, 0.55, 0.075, 0.42), (-1, 0.33, 0.05, 0.3), (-1, 0.72, 0.09, 0.55), (1, 0.8, 0.05, 0.4)]
    host = Shape(0.34, [(0, .5), (.07, .8), (.18, .96), (.34, 1), (.5, .93), (.66, .74), (.79, .5), (.88, .27), (.95, .10), (1, .012)], back=0.085, bites=bites)
    host.veins = [midrib(0.016, 0.004)] + arcuate(host, [0.2, 0.39, 0.57, 0.73, 0.88], 0.0075)
    S['hosta'] = host
    pin = Shape(0.23, [(0, .6), (.1, .82), (.35, 1), (.6, .93), (.8, .72), (.92, .45), (1, .07)], bites=[(1, .55, .14, .55), (-1, .72, .12, .4)],
                rows=[0, .14, .29, .41, .56, .69, .85, 1])
    base = pin.halfw
    tooth = np.array([1, 1.0, 1.13, 0.87, 1.13, 0.87, 1.08, 1])
    pin.halfw = lambda t: base(t) * np.interp(np.clip(t, 0, 1), pin.rows, tooth)
    pin.veins = [midrib(0.022, 0.006)] + pinnate(base, 5, 0.06, 0.76, 0.17, 0.86, 0.012)
    S['pinnule'] = pin
    gr = Shape(0.024, [(0, .7), (.1, .9), (.3, 1), (.6, .86), (.8, .62), (.93, .3), (1, .03)], bites=[(1, .62, .03, .5), (-1, .4, .02, .4)])
    gr.veins = [midrib(0.0035, 0.0012)] + [([(sg * f * gr.halfw(k), k) for k in np.linspace(0, .97, 12)], 0.0011, 0.0006, 1) for f in (.33, .66) for sg in (-1, 1)]
    S['grass'] = gr
    cl = Shape(0.45, [(0, .06), (.14, .3), (.33, .6), (.53, .88), (.7, 1), (.84, .95), (.93, .76), (1, .4)], teeth=(8, .04), notch=0.11,
               bites=[(1, .62, .10, .3), (-1, .8, .08, .35)])
    cl.veins = [midrib(0.02, 0.006, 0.86)] + pinnate(cl.halfw, 8, 0.03, 0.74, 0.17, 0.96, 0.0065, 0.2)
    S['clover'] = cl
    S['petal'] = Shape(0.215, [(0, .25), (.2, .55), (.45, .9), (.63, 1), (.8, .83), (.91, .5), (1, .02)])
    S['petal'].veins = [midrib(0.011, 0.003)] + [([(sg * f * S['petal'].halfw(k), k) for k in np.linspace(0, .93, 12)], 0.004, 0.0015, 1) for f in (.28, .55, .8) for sg in (-1, 1)]
    S['sepal'] = Shape(0.085, [(0, .65), (.3, 1), (.7, .62), (1, .03)])
    S['sepal'].veins = [midrib(0.01, 0.003)]
    mf = Shape(0.43, [(0, .55), (.1, .9), (.25, 1), (.45, .88), (.65, .6), (.8, .33), (.9, .16), (1, .012)], back=0.14,
               bites=[(1, .5, .09, .35), (-1, .3, .07, .3)])
    mf.veins = [midrib(0.014, 0.004)] + pinnate(mf.halfw, 4, 0.02, 0.62, 0.22, 0.93, 0.0075)
    S['mfleaf'] = mf
    oak = Shape(0.32, [(0, .06), (.12, .38), (.35, .8), (.6, 1), (.8, .82), (.93, .48), (1, .06)], lobes=(4.0, .42, .15), bites=[(1, .45, .08, .5)])
    oak.veins = [midrib(0.017, 0.005)] + pinnate(lambda t: oak.wmax * np.interp(t, oak.prof[:, 0], oak.prof[:, 1]), 5, 0.06, 0.75, 0.14, 0.88, 0.008)
    S['oak'] = oak
    be = Shape(0.33, [(0, .08), (.18, .72), (.42, 1), (.68, .8), (.88, .34), (1, .02)], teeth=(11, .10), bites=[(-1, .6, .09, .45)])
    be.veins = [midrib(0.015, 0.004)] + pinnate(be.halfw, 7, 0.05, 0.8, 0.14, 0.95, 0.006, 0.1)
    S['beech'] = be
    wi = Shape(0.13, [(0, .1), (.15, .65), (.4, 1), (.65, .82), (.85, .42), (1, .02)], teeth=(20, .05), bites=[(1, .5, .05, .5)])
    wi.veins = [midrib(0.012, 0.003)] + pinnate(wi.halfw, 10, 0.05, 0.85, 0.08, 0.9, 0.0035)
    S['willow'] = wi
    S['moss'] = Shape(0.15, [(0, .8), (.25, 1), (.65, .62), (1, .03)])
    S['moss'].veins = [midrib(0.03, 0.01)]
    ivy = Radial([(0, 1.0), (9, .83), (20, .63), (31, .52), (43, .64), (55, .80), (67, .66), (82, .50), (95, .47), (110, .51), (125, .55), (142, .45), (158, .32), (172, .13), (180, .07)],
                 bites=[(38, 16, .2), (-92, 13, .15), (10, 8, .2)])
    for th, ln, w in ((0, .93, .019), (55, .74, .014), (-55, .74, .014), (125, .48, .009), (-125, .48, .009)):
        d = np.array([np.sin(np.radians(th)), np.cos(np.radians(th))]); n = np.array([d[1], -d[0]])
        pts = [tuple(d * ln * k + n * 0.012 * np.sin(k * 5 + th)) for k in np.linspace(0, 1, 6)]
        ivy.veins.append((pts, w, w * 0.25, 0 if th == 0 else 1))
        for j, k in enumerate((0.3, 0.5, 0.7)):
            sg = 1 if j % 2 else -1
            a = d * ln * k; b = a + (d * 0.55 + n * sg * 0.8) * ln * 0.3 * (1 - k * 0.4)
            ivy.veins.append(([tuple(a), tuple((a + b) / 2 + d * 0.015), tuple(b)], w * 0.35, w * 0.12, 1))
    S['ivy'] = ivy
    return S

SHAPES = _make()

# ---------------------------------------------------------------- debris lane: sheddable petals
def _petals():
    rows = list(np.unique(np.concatenate([np.linspace(0, .08, 5), np.linspace(.08, .97, 64), np.linspace(.97, 1, 5)])))
    prof = [(0, .2), (.12, .36), (.3, .66), (.48, .92), (.63, 1), (.77, .88), (.88, .62), (.95, .40), (.985, .2), (1, .04)]
    # tears: (side, position along the petal, half width of the slit, depth as a share of half width)
    tears = {'pA': [(1, .73, .016, .30), (-1, .91, .012, .12)], 'pB': [(-1, .64, .010, .16), (1, .87, .03, .07)],
             'pC': [(1, .82, .02, .08)], 'pL1': [(-1, .58, .045, .55), (1, .8, .06, .4)], 'pL2': [(1, .48, .03, .45), (-1, .86, .08, .45)]}
    for k, (name, bites) in enumerate(tears.items()):
        sh = Shape(0.215, prof, rows=rows, bites=bites)
        ruffle = lambda t, f=sh.halfw, p=k * 2.1: f(t) * (1 + .012 * np.sin(np.asarray(t) * 37 + p) * smooth(.3, .6, np.asarray(t)) + .006 * np.sin(np.asarray(t) * 89 + p * 3))
        sh.halfw = ruffle
        sh.veins = [midrib(0.009, 0.0025)] + [([(sg * f * sh.halfw(q), q) for q in np.linspace(0, .95, 14)], 0.0036, 0.0012, 1)
                                             for f in (.27, .53, .78) for sg in (-1, 1)]
        SHAPES[name] = sh
    ATLAS['petal'] = {(n, s): (i * .2, 0.5 if s == 'f' else 0.0, .2, .5) for i, n in enumerate(tears) for s in 'fb'}

# atlas layouts: name -> {key: (u0, v0, w, h)}  (v = 0 at the bottom of the image)
def leaf_cells(extra=None):
    c = {}
    for k in range(4):
        c[('f', k)] = (k * .25, .55, .25, .45)
        c[('b', k)] = (k * .25, .10, .25, .45)
    c['stem'] = (0, 0, .75, .10)
    c['extra'] = (.75, 0, .25, .10)
    return c

ATLAS = {
    'fern': leaf_cells(), 'broadleaf': leaf_cells(), 'ivy': leaf_cells(), 'grass': leaf_cells(),
    'clover': leaf_cells(), 'moss': leaf_cells(),
    'mushroom': {'captop': (0, .5, .5, .5), 'capunder': (.5, .5, .5, .5), 'gill': (0, .1, .5, .4), 'stem': (.5, .1, .5, .4), 'young': (0, 0, 1, .1)},
    'moonflower': {('petal', 'f', 0): (0, .5, .2, .5), ('petal', 'b', 0): (.2, .5, .2, .5), ('petal', 'f', 1): (.4, .5, .2, .5), ('petal', 'b', 1): (.6, .5, .2, .5),
                   ('sepal', 'f', 0): (.8, .5, .1, .5), ('sepal', 'b', 0): (.9, .5, .1, .5),
                   ('leaf', 'f', 0): (0, .08, .25, .42), ('leaf', 'b', 0): (.25, .08, .25, .42), ('leaf', 'f', 2): (.5, .08, .25, .42), ('leaf', 'b', 2): (.75, .08, .25, .42),
                   'stem': (0, 0, .5, .08), 'anther': (.5, 0, .25, .08), 'filament': (.75, 0, .25, .08)},
    'deadleaf': {('oak', 'f'): (0, .55, .333, .45), ('oak', 'b'): (0, .10, .333, .45), ('beech', 'f'): (.333, .55, .333, .45), ('beech', 'b'): (.333, .10, .333, .45),
                 ('willow', 'f'): (.667, .55, .333, .45), ('willow', 'b'): (.667, .10, .333, .45), 'stem': (0, 0, 1, .10)},
}

def cell_uv(shape, rect, x, y):
    u0, v0, w, h = rect
    return np.stack([u0 + (x - shape.xmin) / (shape.xmax - shape.xmin) * w, v0 + (y - shape.ymin) / (shape.ymax - shape.ymin) * h], -1)

_petals()
