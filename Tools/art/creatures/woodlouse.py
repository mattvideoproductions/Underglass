"""Porcellio scaber, 3.2 m. Plates are built from cross-sections shared at each hinge:
plate i ends (lip, radius +D) where plate i+1 begins (flange, radius -D), and both faces are
arcs about the hinge line, so curling slides one under the other."""
import math
import numpy as np
from geo import *

ZH = 0.45                                  # hinge height
PITCH = 0.29
HX = [1.22 - PITCH * k for k in range(8)]  # hinge x
W = [.740, .775, .795, .800, .800, .775, .700, .560]
H = [.750, .815, .865, .885, .880, .850, .785, .690]
ZL = [.195, .165, .150, .145, .145, .152, .175, .215]
D = 0.020
TH = 0.026
PHI = math.radians(40)
SWEEP = [.000, .015, .020, .040, .090, .150, .215]
CURL = 38.0

# normalised half cross-section: (y/W, (z-zlo)/(H-zlo))
_HALF = catmull([(0, 1.0, 0), (.16, .99, 0), (.34, .945, 0), (.52, .85, 0), (.68, .69, 0), (.80, .49, 0),
                 (.875, .29, 0), (.93, .13, 0), (1.0, .0, 0)], 400)[:, :2]

def section(wd, hg, zl, off, v):
    """(y,z) at v in [-1,1] for a section, offset along its 2D normal by off."""
    p = _HALF * (wd, hg - zl) + (0, zl)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    s /= s[-1]
    d = np.gradient(p, axis=0)
    n = nz(np.stack([-d[:, 1], d[:, 0]], 1))
    a = np.abs(v)
    y = np.interp(a, s, p[:, 0]); z = np.interp(a, s, p[:, 1])
    ny = np.interp(a, s, n[:, 0]); nzz = np.interp(a, s, n[:, 1])
    sg = np.sign(v)
    return (y + ny * off) * sg, z + nzz * off

def vsamples(n=200):
    t = np.linspace(-1, 1, n)
    return np.sign(t) * np.abs(t) ** 0.92

def grid_at(O, u, v, us, vs):
    """Position on a grid at (row parameter u, v)."""
    i = np.interp(u, us, np.arange(len(us))); j = np.interp(v, vs, np.arange(len(vs)))
    i0, j0 = int(min(i, len(us) - 2)), int(min(j, len(vs) - 2))
    fi, fj = i - i0, j - j0
    return (O[i0, j0] * (1 - fi) * (1 - fj) + O[i0 + 1, j0] * fi * (1 - fj) + O[i0, j0 + 1] * (1 - fi) * fj + O[i0 + 1, j0 + 1] * fi * fj)

def tubercle_field(O, N, us, vs, rows, r, spacing=0.092, granules=170, strength=1.0):
    """rows: list of (u, radius, height). Returns displacement, groove, bump mask."""
    cen, rad, hgt = [], [], []
    for u, rr, hh in rows:
        line = np.array([grid_at(O, u, v, us, vs) for v in np.linspace(-1, 1, 300)])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        x = r.uniform(0.02, spacing)
        while x < s[-1]:
            v = np.interp(x, s, np.linspace(-1, 1, 300))
            c = grid_at(O, u + r.normal(0, .045), np.clip(v + r.normal(0, .012), -1, 1), us, vs)
            fade = 1 - 0.65 * smooth(.72, .95, abs(v))
            cen.append(c); rad.append(rr * r.uniform(.65, 1.35)); hgt.append(hh * r.uniform(.55, 1.45) * fade * strength)
            x += spacing * r.uniform(.65, 1.4)
    for _ in range(granules):
        u = r.uniform(rows[0][0] - .1, us[-1] * .97); v = r.uniform(-.95, .95)
        cen.append(grid_at(O, max(u, rows[0][0] - .12), v, us, vs)); rad.append(r.uniform(.009, .019)); hgt.append(r.uniform(.002, .0055) * strength)
    cen, rad, hgt = np.array(cen), np.array(rad), np.array(hgt)
    d, foot = bumps(O, cen, rad, hgt, 0.9)
    return d, foot, np.clip(d / 0.012, 0, 1)

def plate(i):
    r = rng('wl_plate%d' % i)
    vs = vsamples(210)
    a = np.abs(vs)
    rows_f, rows_b, rows_l = 16, 58, 12
    # row parameter: -1..0 flange, 0..1 body, 1..2 lip
    us = np.concatenate([np.linspace(-1, 0, rows_f, endpoint=False), np.linspace(0, 1, rows_b), np.linspace(1, 2, rows_l + 1)[1:]])
    O = np.zeros((len(us), len(vs), 3))
    k0, k1 = i, i + 1
    sweep = SWEEP[i] * smooth(.45, 1.0, a) ** 1.6
    front_lobe = 0.20 * smooth(.62, .93, a) * (1 - 0.35 * smooth(.95, 1, a)) if i == 0 else 0
    wob = (vnoise(np.stack([vs * 7, vs * 0 + i * 3.1, vs * 0], 1), 5) - .5) * .016
    De = D + 0.026 * smooth(.48, .92, a)                    # epimera shingle more than the back does
    cut = 0.125 * smooth(.62, 1.0, a) if i else 0            # rounded-off front corner of each epimeron
    ext = 0.052 + 0.075 * smooth(.55, .95, a)
    for n, u in enumerate(us):
        if u < 0 and i > 0:                                 # flange under the previous lip
            phi = -u * PHI
            y, z = section(W[k0], H[k0], ZL[k0], -De, vs)
            rr = np.maximum(z - ZH, 0)
            x = HX[k0] + rr * np.sin(phi) + 0.035 * -u - cut
            z = np.where(z > ZH, ZH + rr * np.cos(phi), z + 0.0)
        elif u < 0:                                         # plate 0: front edge laps over the head
            y, z = section(W[0], H[0], ZL[0], D * 0.8, vs)
            al = -u
            x = HX[0] + (0.045 + front_lobe + wob) * al
            z = z - 0.012 * al ** 3
        elif u <= 1:
            off = -De + 2 * De * smooth(.14, .72, u)
            if i == 0:
                off = D * 0.8 + 0.2 * D * u
            ya, za = section(W[k0], H[k0], ZL[k0], off, vs)
            yb, zb = section(W[k1], H[k1], ZL[k1], off, vs)
            b = smooth(0, 1, u)
            y, z = ya + (yb - ya) * b, za + (zb - za) * b
            z = z + 0.010 * math.sin(math.pi * u) * (1 - a ** 3)
            x = HX[k0] - PITCH * u - sweep * smooth(.25, 1, u) - cut * (1 - smooth(0, .75, u))
        else:                                               # lip over the next plate
            al = u - 1
            y, z = section(W[k1], H[k1], ZL[k1], De, vs)
            rr = np.maximum(z - ZH, 0)
            al_ang = al * ext / np.maximum(rr, ext)
            x = HX[k1] - sweep - np.where(rr > ext, rr * np.sin(al_ang), ext * al) - wob * al
            z = np.where(z > ZH, ZH + rr * np.cos(al_ang), z) - 0.004 * al ** 2
        O[n] = np.stack([x + 0 * vs, y, z], 1)
    centre = np.stack([O[..., 0], O[..., 1] * 0, np.full(O.shape[:2], ZH - 0.25)], -1)
    base = Sheet(O, 'x')
    N = base.outward(centre)
    d, foot, bmask = tubercle_field(O, N, us, vs,
                                    [(.40, .026, .009), (.63, .029, .012), (.86, .033, .016)] if i else [(.18, .026, .010), (.45, .029, .012), (.72, .030, .012), (.93, .032, .014)],
                                    r)
    exposed = smooth(.18, .34, us if i else us + 0.4)[:, None]
    lip_fade = 1 - 0.65 * smooth(1.0, 1.7, us)[:, None]
    dd = d * exposed * lip_fade
    # lopsided dents and a slight uneven surface, so no two plates are alike
    dd += (fbm(O * 9, 30 + i) - .5) * .010 * exposed
    dent = grid_at(O, r.uniform(.3, .8), r.uniform(-.7, .7), us, vs)
    dd -= 0.012 * np.exp(-np.sum((O - dent) ** 2, -1) / .004) * exposed
    O = O + N * dd[..., None]
    lip = smooth(.82, 1.5, us)[:, None] * np.ones(len(vs))
    edge = smooth(.93, 1.0, a) * np.ones((len(us), 1))
    lip = np.maximum(lip, edge * 0.8)
    wear = np.clip(bmask * exposed * .55 + smooth(1.6, 2.0, us)[:, None] * .8 + edge * .6, 0, 1)
    cav = foot * exposed * .55 + np.exp(-((us - 1.0) / .06) ** 2)[:, None] * .0
    th = TH * (1 - 0.45 * smooth(1.2, 2.0, us))[:, None] * np.ones(len(vs))
    vv = np.ones((len(us), 1)) * vs
    uu = us[:, None] * np.ones(len(vs))
    sheets = thick_shell(O, N, th, 'wl_shell', 'wl_inner', wear=wear, cav=cav, lip=lip, v=vv, u=uu, bump=bmask * exposed, plate=np.full(O.shape[:2], i))
    outer = [sheets[0]]
    hulls = [cloud(outer, lambda V: np.abs(V[:, 1]) <= 0.45, 50), cloud(outer, lambda V: V[:, 1] >= 0.42, 40), cloud(outer, lambda V: V[:, 1] <= -0.42, 40)]
    return Part('SM_WL_Plate_%d' % i, sheets, hulls, 'thorax plate %d; pivot = front hinge' % (i + 1), (HX[i], 0, ZH))

def head():
    r = rng('wl_head')
    vs = vsamples(170)
    a = np.abs(vs)
    us = np.concatenate([np.linspace(-1, 0, 18, endpoint=False), np.linspace(0, 1, 46)])
    O = np.zeros((len(us), len(vs), 3))
    lobes = 0.085 * np.exp(-((a - .60) / .13) ** 2) + 0.055 * np.exp(-(a / .14) ** 2)
    for n, u in enumerate(us):
        if u < 0:
            phi = -u * PHI
            y, z = section(.665, .728, .215, -D * 0.6, vs)
            rr = np.maximum(z - ZH, 0)
            x = HX[0] - rr * np.sin(phi) - 0.03 * -u
            z = np.where(z > ZH, ZH + rr * np.cos(phi), z)
        else:
            wd = curve1([(0, .665), (.35, .575), (.7, .455), (1, .345)], u)
            hg = curve1([(0, .725), (.35, .700), (.7, .610), (1, .485)], u)
            zl = curve1([(0, .215), (1, .320)], u)
            y, z = section(wd, hg, zl, 0.0, vs)
            x = HX[0] + 0.285 * u + lobes * smooth(.55, 1, u)
            z = z - 0.025 * np.exp(-((u - .55) / .12) ** 2) * (1 - a ** 2)          # groove across the frons
        O[n] = np.stack([x + 0 * vs, y, z], 1)
    centre = np.stack([O[..., 0], O[..., 1] * 0, np.full(O.shape[:2], ZH - 0.2)], -1)
    N = Sheet(O, 'x').outward(centre)
    d, foot, bmask = tubercle_field(O, N, us, vs, [(.12, .022, .010), (.38, .026, .012), (.72, .022, .009)], r, .075, 130)
    exposed = smooth(-.08, .06, us)[:, None]
    O = O + N * (d * exposed)[..., None]
    lip = smooth(.82, 1.0, us)[:, None] * np.ones(len(vs))
    uu = us[:, None] * np.ones(len(vs)); vv = np.ones((len(us), 1)) * vs
    sheets = thick_shell(O, N, 0.022, 'wl_shell', 'wl_inner', wear=np.clip(bmask * .5 + lip * .3, 0, 1) * exposed, cav=foot * exposed * .5, lip=lip * .6, v=vv, u=uu, bump=bmask * exposed, plate=np.full(O.shape[:2], -1))
    # face closing the front, antennal bases, mouthparts
    face = ellipsoid((1.475, 0, .400), (.075, .285, .085), 'wl_face', 24, 48, disp=lambda P: (vnoise(P * 28, 3) - .5) * .012)
    under = ellipsoid((1.36, 0, .335), (.15, .30, .075), 'wl_inner', 18, 32)
    sheets += [face, under]
    for s in (-1, 1):
        sheets.append(ellipsoid((1.488, s * .215, .420), (.050, .058, .052), 'wl_leg', 14, 18))
        sheets.append(tube([(1.46, s * .07, .34), (1.53, s * .09, .29), (1.55, s * .04, .25)], lambda t: .034 * (1 - .6 * t), lambda t: .02 * (1 - .6 * t), 'wl_leg', 10, 10, dens=.4))
        sheets.append(tube([(1.38, s * .11, .30), (1.48, s * .14, .25), (1.54, s * .09, .22)], lambda t: .022 * (1 - .7 * t), kind='wl_leg', nring=10, nseg=8, dens=.4))
        # compound eye: a low dome crowded with ocelli
        u_e, v_e = .34, s * .76
        c = grid_at(O, u_e, v_e, us, vs)
        out = nz(c - np.array((c[0], 0, ZH - .12)))
        ax1 = nz(np.cross(out, (1, 0, 0))); ax2 = np.cross(out, ax1)
        axes = np.stack([out, ax1, ax2])
        sheets.append(ellipsoid(c + out * .002, (.040, .074, .092), 'wl_eye', 18, 26, axes=axes))
        lenses = []
        for ring, count, rad in ((0, 1, 0), (1, 6, .030), (2, 12, .058), (3, 15, .078)):
            for k in range(count):
                an = 2 * math.pi * (k + .5 * ring) / count
                e1, e2 = math.cos(an) * rad * .80, math.sin(an) * rad
                lift = .040 * math.sqrt(max(0, 1 - (e1 / .074) ** 2 - (e2 / .092) ** 2))
                lenses.append(ellipsoid(c + ax1 * e1 + ax2 * e2 + out * (lift + .001), (.0145, .0145, .0145), 'wl_eye', 7, 9, axes=axes))
        sheets += merge_grids(lenses, 'wl_eye', .5)
    hulls = [cloud([sheets[0]], None, 60), cloud([face, under], None, 30)]
    return Part('SM_WL_Head', sheets, hulls, 'cephalon with compound eyes; pivot = hinge under plate 1', (HX[0], 0, ZH))

TAILX = [-.810, -.915, -1.012, -1.105, -1.195, -1.285]

def _tail_sec(x, off, vs):
    xs = [-1.36, -1.285, -1.195, -1.105, -1.012, -.915, -.810]
    wd = np.interp(x, xs, [.150, .205, .285, .360, .435, .505, W[7]])
    hg = np.interp(x, xs, [.385, .420, .470, .530, .595, .648, H[7]])
    zl = np.interp(x, xs, [.300, .295, .285, .275, .265, .252, ZL[7]])
    return section(wd, hg, zl, off, vs)

def tail():
    r = rng('wl_tail')
    vs = vsamples(150)
    a = np.abs(vs)
    O, us, ridge = [], [], []
    for n in range(14, 0, -1):                                  # flange
        u = n / 14
        y, z = _tail_sec(TAILX[0], -D, vs)
        rr = np.maximum(z - ZH, 0)
        x = TAILX[0] + rr * np.sin(u * PHI) + .035 * u
        O.append(np.stack([x + 0 * vs, y, np.where(z > ZH, ZH + rr * np.cos(u * PHI), z)], 1)); us.append(-u); ridge.append(0)
    for k in range(5):
        x0, x1 = TAILX[k], TAILX[k + 1]
        for t in np.linspace(0, 1, 16):
            off = -.013 + .030 * smooth(0, .9, t) - (.007 if t == 0 else 0)
            xx = x0 + (x1 - x0) * t * 1.04
            y, z = _tail_sec(xx, off, vs)
            x = xx - (.030 + .022 * min(k, 3)) * smooth(.55, 1, a) * t
            O.append(np.stack([x + 0 * vs, y, z], 1)); us.append(k + t); ridge.append(smooth(.6, 1, t))
    O = np.array(O); us = np.array(us); ridge = np.array(ridge)
    centre = np.stack([O[..., 0], O[..., 1] * 0, np.full(O.shape[:2], ZH - .2)], -1)
    N = Sheet(O, 'x').outward(centre)
    N[..., 0] *= 0.25; N = nz(N)
    cen = []
    for k in range(5):
        for v in np.linspace(-.8, .8, 11 - k):
            x = TAILX[k] + (TAILX[k + 1] - TAILX[k]) * r.uniform(.55, .85)
            y, z = _tail_sec(x, .014, np.array([v + r.normal(0, .02)]))
            cen.append((x, y[0], z[0]))
    cen = np.array(cen)
    d, foot = bumps(O, cen, r.uniform(.014, .026, len(cen)), r.uniform(.004, .010, len(cen)), .9)
    d += (fbm(O * 11, 71) - .5) * .008
    O = O + N * d[..., None]
    lip = ridge[:, None] * np.ones(len(vs)) * .6
    lip = np.maximum(lip, smooth(.93, 1, a))
    uu = us[:, None] * np.ones(len(vs)); vv = np.ones((len(us), 1)) * vs
    sheets = thick_shell(O, N, .022, 'wl_shell', 'wl_inner', wear=np.clip(ridge[:, None] * .5 + d / .02, 0, 1), cav=foot * .5, lip=lip, v=vv, u=uu * .2, bump=np.clip(d / .009, 0, 1), plate=np.full(O.shape[:2], 7))
    # telson: a pointed, slightly keeled triangle
    tl = np.linspace(0, 1, 26); tv = np.linspace(-1, 1, 40)
    T = np.zeros((26, 40, 3))
    for i, t in enumerate(tl):
        hw = .150 * (1 - t) ** 1.15 + .012 * (1 - t ** 8)
        T[i] = np.stack([-1.262 - .222 * t + 0 * tv, tv * hw, .405 - .075 * t + .030 * (1 - np.abs(tv)) ** 1.5 * (1 - .7 * t) - .030 * tv * tv], 1)
    Tn = Sheet(T, 'x').outward(np.array((-1.36, 0, -1.0)))
    ts = thick_shell(T, Tn, .020, 'wl_shell', 'wl_inner', wear=smooth(.8, 1, tl)[:, None] * np.ones(40), lip=np.abs(tv) ** 3 * np.ones((26, 1)), v=np.ones((26, 1)) * tv * .5, u=tl[:, None] * np.ones(40), bump=np.zeros((26, 40)), plate=np.full((26, 40), 7))
    sheets += ts
    for s in (-1, 1):                                           # uropods: broad base, spear-like exopod, short endopod
        sheets.append(ellipsoid((-1.265, s * .155, .345), (.085, .062, .040), 'wl_leg', 16, 20))
        sheets.append(tube([(-1.27, s * .165, .348), (-1.39, s * .193, .322), (-1.50, s * .185, .285), (-1.60 if s > 0 else -1.585, s * .150, .258)],
                           lambda t: np.interp(t, [0, .25, .6, .9, 1], [.040, .047, .034, .010, 0]), lambda t: np.interp(t, [0, .5, 1], [.024, .019, 0]), 'wl_uro', 30, 14))
        sheets.append(tube([(-1.26, s * .10, .315), (-1.37, s * .075, .295), (-1.45, s * .058, .280)],
                           lambda t: .021 * (1 - t ** 2.5), kind='wl_leg', nring=14, nseg=10, dens=.5))
        h = []
        for sh in (sheets[-2], sheets[-1]):
            h += bristles(sh, 16, .030, .0028, r, 'wl_hair', lean=(-1, 0, 0), lift=.55)
        sheets += merge_grids(h, 'wl_hair', .2)
    hulls = [cloud([sheets[0]], None, 60), cloud(ts[:1], None, 30), cloud([s for s in sheets if s.kind == 'wl_uro'], lambda V: V[:, 1] > 0, 24), cloud([s for s in sheets if s.kind == 'wl_uro'], lambda V: V[:, 1] < 0, 24)]
    return Part('SM_WL_Tail', sheets, hulls, 'pleon (5 segments), telson, uropods; pivot = hinge under plate 7', (HX[7], 0, ZH))

def segmented(path, radii_keys, flat, kind, nring, nseg, joints, r, groove=.12, up=(0, 0, 1), bend=False):
    """One tube with pinched joints and a raised collar before each."""
    def rad(s):
        out = np.interp(s, [k for k, _ in radii_keys], [v for _, v in radii_keys])
        for j in joints:
            out = out * (1 - .30 * np.exp(-((s - j) / .010) ** 2)) * (1 + .10 * np.exp(-((s - j + .030) / .018) ** 2))
        return out * np.sqrt(np.clip((1 - s) / .03, 0, 1))
    sh = tube(path, rad, lambda s: rad(s) * flat, kind, nring, nseg, up,
              disp=lambda P, s, a: (vnoise(P * 45, 9) - .5) * .006 + (vnoise(P * 110, 10) - .5) * .003)
    sj = sh.fields['s']
    sh.cav = sum(np.exp(-((sj - j) / .012) ** 2) for j in joints) * .8
    sh.wear = sum(np.exp(-((sj - j + .030) / .018) ** 2) for j in joints) * .6
    return sh

def leg():
    r = rng('wl_leg')
    path = [(0, -.045, .005), (.0, .105, -.040), (.012, .280, -.012), (.005, .450, -.066), (-.004, .560, -.190), (0, .630, -.300), (0, .690, -.350)]
    joints = [.16, .34, .50, .70, .86]
    main = segmented(path, [(0, .050), (.08, .064), (.26, .052), (.42, .047), (.60, .040), (.78, .029), (.9, .024), (1, .016)], .82, 'wl_leg', 150, 22, joints, r)
    claw = tube([(0, .675, -.340), (.002, .725, -.353), (.004, .752, -.361), (.004, .768, -.376)], lambda s: .015 * (1 - s ** 1.3), kind='wl_claw', nring=16, nseg=10)
    claw2 = tube([(.0, .665, -.343), (.02, .705, -.362), (.026, .730, -.374)], lambda s: .008 * (1 - s ** 1.3), kind='wl_claw', nring=10, nseg=8, dens=.5)
    hairs = bristles(main, 130, .040, .0036, r, 'wl_hair', lean=(0, 1, -.4), lift=.60, mask=lambda p, n: n[2] < .35)
    hairs += bristles(main, 40, .026, .0026, r, 'wl_hair', lean=(0, 1, 0), lift=.55, mask=lambda p, n: n[2] >= .35)
    spines = []
    for j in (.34, .50, .70, .86):
        i = int(j * 149) - 3
        for k in (4, 9, 15, 19):
            p = main.P[i, k]; n = nz(p - main.P[i].mean(0))
            spines.append(tube([p - n * .006, p + n * .022 + (0, .014, 0), p + n * .036 + (0, .040, 0)], lambda s: .0065 * (1 - s), kind='wl_claw', nring=5, nseg=5, smooth_path=False))
    sheets = [main, claw, claw2] + merge_grids(hairs, 'wl_hair', .2) + merge_grids(spines, 'wl_claw', .25)
    return Part('SM_WL_Leg', sheets, [cloud([main, claw], None, 50)], 'walking leg, canonical left side (+Y); mirrored for right; pivot = hip')

def antenna():
    r = rng('wl_antenna')
    path = [(-.02, -.012, -.005), (.11, .075, .060), (.255, .195, .125), (.400, .335, .150), (.435, .530, .110), (.425, .735, .025), (.405, .915, -.095), (.400, 1.02, -.175)]
    joints = [.08, .19, .32, .47, .70, .86]
    main = segmented(path, [(0, .044), (.08, .050), (.19, .040), (.32, .040), (.47, .036), (.70, .027), (.72, .020), (.86, .016), (1, .009)], .92, 'wl_ant', 170, 18, joints, r)
    hairs = bristles(main, 150, .024, .0022, r, 'wl_hair', lift=.50)
    sheets = [main] + merge_grids(hairs, 'wl_hair', .2)
    h = [cloud([Sheet(main.P[:80], 'x')], None, 30), cloud([Sheet(main.P[79:], 'x')], None, 30)]
    return Part('SM_WL_Antenna', sheets, h[:1] and [cloud([main], None, 60)], 'elbowed second antenna, canonical left; mirrored for right; pivot = base')

def build():
    parts = [head()] + [plate(i) for i in range(7)] + [tail(), leg(), antenna()]
    for p in parts:
        p.localise()
    ins = []
    def add(part, mesh, parent, pos, axis, rot=(0, 0, 0), mirror=False, curl=0.0, **kw):
        ins.append(dict(part=part, mesh=mesh, parent=parent, joint_position_m=[round(float(x), 4) for x in pos], joint_axis=list(axis),
                        rest_rotation_deg=[round(float(x), 2) for x in rot], mirror=mirror, curl_deg=curl, **kw))
    add('plate_0', 'SM_WL_Plate_0', None, (HX[0], 0, ZH), (0, -1, 0))
    for i in range(1, 7):
        add('plate_%d' % i, 'SM_WL_Plate_%d' % i, 'plate_%d' % (i - 1), (HX[i], 0, ZH), (0, -1, 0), curl=CURL)
    add('head', 'SM_WL_Head', 'plate_0', (HX[0], 0, ZH), (0, 1, 0), curl=CURL)
    add('tail', 'SM_WL_Tail', 'plate_6', (HX[7], 0, ZH), (0, -1, 0), curl=24.0)
    yaws = [-34, -22, -9, 4, 17, 30, 44]
    for i in range(7):
        x = HX[i] - PITCH * .55
        for side, m in (('L', False), ('R', True)):
            s = -1 if m else 1
            roll = [3, -2, 0, 2, -3, 1, 0][i]                      # tiny unevenness
            yaw = yaws[i] + ((i * 7 + (3 if m else 0)) % 5 - 2) * 2.2
            rot = (-roll if m else roll, 0, -yaw if m else yaw)
            add('leg_%s%d' % (side, i), 'SM_WL_Leg', 'plate_%d' % i, (x, s * .205, .360), (0, 0, -1 if m else 1), rot, m,
                curled_rotation_deg=[34 if m else -34, 0, rot[2] * 0.3])
    for side, m in (('L', False), ('R', True)):
        s = -1 if m else 1
        add('antenna_%s' % side, 'SM_WL_Antenna', 'head', (1.488, s * .235, .420), (0, 0, -1 if m else 1), (0, 0, 0), m,
            curled_rotation_deg=[35 if m else -35, 0, -110 if m else 110])
    return parts, ins
