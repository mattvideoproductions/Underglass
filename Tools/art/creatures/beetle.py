"""Lucanus cervus, male, 9 m with mandibles, +X forward, feet on z = 0."""
import math
import numpy as np
from geo import *

Z = np.array((0.0, 0.0, 1.0))

def loft(x0, x1, nx, nseg, w, zb, zt, kind, a0=0.0, a1=2 * math.pi, pw=.8, dens=1.0, cap=(.08, .08), disp=None, **kw):
    """Superellipse loft along X. w/zb/zt: (x,value) keys. Angle 0 = +Y side, pi/2 = top."""
    t = samples_capped(nx, .25)
    x = x0 + (x1 - x0) * t
    e = np.ones(nx)
    if cap[0]: e *= np.sqrt(np.clip(1 - (1 - np.clip(t / cap[0], 0, 1)) ** 2, 0, 1))
    if cap[1]: e *= np.sqrt(np.clip(1 - (1 - np.clip((1 - t) / cap[1], 0, 1)) ** 2, 0, 1))
    wd = curve1(w, x) * e
    zc = (curve1(zb, x) + curve1(zt, x)) / 2
    hh = (curve1(zt, x) - curve1(zb, x)) / 2 * e
    an = np.linspace(a0, a1, nseg)
    c, s = np.cos(an), np.sin(an)
    P = np.zeros((nx, nseg, 3))
    P[..., 0] = x[:, None]
    P[..., 1] = wd[:, None] * np.sign(c) * np.abs(c) ** pw
    P[..., 2] = zc[:, None] + hh[:, None] * np.sign(s) * np.abs(s) ** pw
    if disp is not None:
        ref = np.stack([P[..., 0], 0 * P[..., 1], zc[:, None] * np.ones(nseg)], -1)
        N = Sheet(P, 'x').outward(ref)
        P = P + N * (disp(P, t[:, None] * np.ones(nseg), an[None, :] * np.ones((nx, 1))) * e[:, None])[..., None]
    if abs(a1 - a0 - 2 * math.pi) < 1e-6:
        P[:, -1] = P[:, 0]
    return Sheet(P, kind, dens, **kw)

def cone(a, b, c, r0, kind, nring=14, nseg=12, flat=1.0, dens=.6, **kw):
    """Curved pointed tooth/spine from a through b to c."""
    return tube([a, b, c], lambda s: r0 * np.clip(1 - s ** 1.6, 0, 1) ** .8, lambda s: r0 * flat * np.clip(1 - s ** 1.6, 0, 1) ** .8, kind, nring, nseg, dens=dens, **kw)

# ---------------------------------------------------------------- elytra
EW = [(-4.45, .03), (-4.32, .36), (-3.95, .88), (-3.2, 1.40), (-2.2, 1.68), (-1.3, 1.70), (-.75, 1.62), (-.35, 1.42)]
EH = [(-4.45, 1.34), (-4.2, 1.58), (-3.7, 1.95), (-2.9, 2.28), (-2.0, 2.42), (-1.0, 2.38), (-.35, 2.20)]
EE = [(-4.45, 1.28), (-4.0, 1.14), (-3.0, 1.02), (-2.0, 1.02), (-1.0, 1.10), (-.35, 1.30)]

def sq(x):
    return -.35 + (x + .35) * .925              # rear body drawn in to leave length for the jaws

def elytron(side):
    name = 'SM_SB_ElytronL' if side > 0 else 'SM_SB_ElytronR'
    r = rng(name)
    nu, nv = 190, 100
    u = samples_capped(nu, .45)
    v = np.concatenate([np.linspace(0, .06, 6, endpoint=False), np.linspace(.06, .9, 76, endpoint=False), np.linspace(.9, 1.13, nv - 82)])
    O = np.zeros((nu, nv, 3))
    vc = np.minimum(v, 1.0)
    front = -.37 - .34 * vc ** 4 - .10 * np.exp(-(vc / .12) ** 2)          # shoulder curve and scutellum notch
    for i, t in enumerate(u):
        x0 = front + (-4.45 - front) * t
        W, H, E = curve1(EW, x0), curve1(EH, x0), curve1(EE, x0)
        H = E + (H - E) * .88
        x = sq(x0)
        y = W * np.sin(vc * math.pi / 2) ** .92
        z = E + (H - E) * np.cos(vc * math.pi / 2) ** .62
        over = np.clip((v - 1.0) / .13, 0, 1)                             # epipleuron turns under
        y = y - .13 * over * np.minimum(1, W)
        z = z - .10 * np.sin(over * math.pi / 2)
        y = np.maximum(y, .006) + .006
        y = y + .022 * np.exp(-((v - .96) / .03) ** 2) * np.minimum(1, W)  # side bead
        z = z + .020 * np.exp(-((v - .035) / .022) ** 2)                    # sutural bead
        z = z - .022 * np.exp(-((v - .085) / .022) ** 2) - .018 * np.exp(-((v - .91) / .025) ** 2)
        O[i] = np.stack([x, y * side, z], 1)
    ref = np.stack([O[..., 0], np.zeros(O.shape[:2]), np.full(O.shape[:2], .6)], -1)
    N = Sheet(O, 'x').outward(ref)
    uu = u[:, None] * np.ones(nv); vv = np.ones((nu, 1)) * v
    d = (fbm(O * 1.7, 501 + side, 3) - .5) * .035 + (fbm(O * 6, 511 + side, 2) - .5) * .008
    for _ in range(4):                                                    # old dents
        i, j = int(r.integers(20, nu - 30)), int(r.integers(12, nv - 25))
        d -= r.uniform(.008, .020) * np.exp(-np.sum((O - O[i, j]) ** 2, -1) / r.uniform(.004, .015))
    O = O + N * d[..., None]
    wear = np.clip(smooth(.93, 1.05, vv) * .7 + np.exp(-((vv - .03) / .02) ** 2) * .5 + smooth(.9, 1, uu) * .6, 0, 1)
    cav = np.exp(-((vv - .085) / .02) ** 2) * .5 + np.exp(-((vv - .91) / .022) ** 2) * .5
    th = .055 * (1 - .6 * smooth(.85, 1.0, uu))
    sh = thick_shell(O, N, th, 'sb_elytron', 'sb_abdtop', dens_in=.16, wear=wear, cav=cav, u=uu, v=vv)
    piv = (-.48, .36 * side, 1.98)
    hulls = [cloud([sh[0]], lambda V: V[:, 0] > -2.4, 60), cloud([sh[0]], lambda V: V[:, 0] <= -2.3, 60)]
    return Part(name, sh, hulls, 'wing case; pivot = shoulder hinge, opens up and out about joint_axis', piv)

# ---------------------------------------------------------------- hind wing (folded), canonical left
def wing():
    nu, nv = 170, 56
    u = np.linspace(0, 1, nu); v = np.linspace(0, 1, nv)
    # length path: out along the back, fold, then the tip doubles back on top
    xk = [(0, -.60), (.2, -1.55), (.45, -2.75), (.62, -3.55), (.70, -3.93), (.735, -4.00), (.77, -3.90), (.86, -3.45), (1.0, -2.80)]
    zk = [(0, 1.72), (.2, 1.85), (.45, 1.88), (.62, 1.68), (.70, 1.47), (.735, 1.465), (.77, 1.53), (.86, 1.74), (1.0, 1.91)]
    inner = curve1([(0, .30), (.1, .12), (.4, .05), (.7, .05), (.85, .08), (1, .20)], u)
    outer = curve1([(0, .52), (.12, .82), (.35, .98), (.6, .86), (.735, .62), (.86, .64), (.95, .48), (1, .24)], u)
    x = sq(curve1(xk, u)); z = curve1(zk, u) - .10 * smooth(0, .15, u)
    O = np.zeros((nu, nv, 3))
    for i in range(nu):
        y = inner[i] + (outer[i] - inner[i]) * v
        O[i] = np.stack([x[i] - .12 * (v - .5) * smooth(.9, 1, u[i]), y, z[i] - .16 * v * v + 0 * v], 1)
    uu = u[:, None] * np.ones(nv); vv = np.ones((nu, 1)) * v
    vein = np.zeros((nu, nv))
    for v0, v1, wdt in ((.04, .05, .03), (.20, .12, .025), (.40, .36, .018), (.55, .66, .016), (.70, .88, .014)):
        vein = np.maximum(vein, np.exp(-((vv - (v0 + (v1 - v0) * uu)) / wdt) ** 2) * (1 - smooth(.8, .95, uu)))
    vein = np.maximum(vein, np.exp(-((vv - .96) / .035) ** 2))
    pleat = (np.sin(vv * 26 + uu * 5) * .006 + (fbm(O * 4, 601, 3) - .5) * .030) * smooth(0, .08, uu)
    O[..., 2] += vein * .022 + pleat
    Nn = Sheet(O, 'x').normals()
    if Nn[5:40, :, 2].mean() < 0: Nn = -Nn
    sh = thick_shell(O, Nn, .006 + .012 * vein, 'wing', 'wing', dens_in=.45, wear=smooth(.9, 1, vv), u=uu, v=vv)
    p = Part('SM_SB_Wing', sh, [cloud([sh[0]], None, 60)], 'folded hind wing, canonical left, mirrored for right; pivot = wing base', (-.62, .42, 1.72))
    p.slot = 'wing'
    return p

# ---------------------------------------------------------------- body underside
def abdomen():
    r = rng('sb_abdomen')
    w = [(-4.28, .25), (-3.95, .72), (-3.2, 1.22), (-2.2, 1.45), (-1.4, 1.40), (-.75, 1.20), (-.35, .92), (.05, 1.05), (.7, 1.02), (1.3, .70)]
    zb = [(-4.28, 1.10), (-3.6, .84), (-2.6, .66), (-1.4, .60), (-.4, .72), (.1, .68), (.8, .76), (1.3, 1.05)]
    zt = [(-4.28, 1.28), (-3.9, 1.40), (-3.0, 1.62), (-2.0, 1.72), (-1.0, 1.70), (-.35, 1.55), (.1, 1.62), (1.3, 1.50)]
    sutures = [-3.72, -3.30, -2.86, -2.40, -1.93]

    def under(P, t, a):
        x, y = P[..., 0], P[..., 1]
        d = 0
        for s in sutures:
            xs = x - (s + .12 * (y / 1.4) ** 2)
            d = d - .045 * np.exp(-(xs / .030) ** 2) + .022 * np.exp(-((xs - .09) / .07) ** 2)
        for s in (-1.42, -.36):
            d = d - .05 * np.exp(-((x - s - .2 * np.abs(y)) / .035) ** 2)
        d = d - .035 * np.exp(-(y / .035) ** 2) * ((x > -1.45) & (x < 1.0))
        return d + (fbm(P * 3.5, 610, 3) - .5) * .03

    def top(P, t, a):
        x = P[..., 0]
        return -.028 * np.exp(-((((x + .1) / .33) % 1 - .5) / .09) ** 2) + (fbm(P * 5, 611, 3) - .5) * .04 - .05 * np.exp(-(P[..., 1] / .09) ** 2)

    lo = loft(-4.30, 1.30, 200, 90, w, zb, zt, 'sb_under', math.pi, 2 * math.pi, .72, dens=.6, disp=under)
    hi = loft(-4.30, 1.30, 130, 60, w, zb, zt, 'sb_abdtop', 0, math.pi, .72, dens=.3, disp=top)
    for sh, fn in ((lo, lo), (hi, hi)):
        sh.cav = np.zeros(sh.P.shape[:2])
    for s in sutures:
        lo.cav = np.maximum(lo.cav, np.exp(-((lo.P[..., 0] - s - .12 * (lo.P[..., 1] / 1.4) ** 2) / .045) ** 2) * .8)
    for sh in (lo, hi):
        sh.P[..., 0] = np.where(sh.P[..., 0] < -.35, sq(sh.P[..., 0]), sh.P[..., 0])
    sheets = [lo, hi]
    for hx, hy, hz in ((.75, .60, .84), (-.75, .66, .77), (-1.75, .62, .76)):
        for s in (-1, 1):
            sheets.append(ellipsoid((hx, s * hy, hz), (.30, .34, .21), 'sb_under', 28, 36, disp=lambda P: (fbm(P * 8, 612) - .5) * .02))
            sheets.append(ellipsoid((hx, s * (hy + .28), hz + .01), (.14, .17, .13), 'sb_leg', 18, 22))
    sheets.append(ellipsoid((-.55, 0, 1.55), (.5, .62, .24), 'sb_abdtop', 30, 40, dens=.4))           # mesoscutum
    sheets.append(ellipsoid((1.10, 0, 1.50), (.34, .66, .42), 'sb_under', 30, 40, dens=.5))           # neck
    hair = bristles(lo, 650, .15, .0075, r, 'sb_hair', lean=(-1, 0, -.15), lift=.45, mask=lambda p, n: -1.5 < p[0] < 1.0 and abs(p[1]) < 1.0)
    hair += bristles(lo, 180, .09, .005, r, 'sb_hair', lean=(-1, 0, 0), lift=.45, mask=lambda p, n: p[0] < -1.6)
    sheets += merge_grids(hair, 'sb_hair', .15)
    hulls = [cloud([lo, hi], lambda V, a=a, b=b: (V[:, 0] >= a) & (V[:, 0] <= b), 50) for a, b in ((-4.3, -2.6), (-2.65, -1.3), (-1.35, .1), (.05, 1.3))]
    return Part('SM_SB_Abdomen', sheets, hulls, 'body and underside (root part); soft back visible when elytra open', (0, 0, 1.2))

# ---------------------------------------------------------------- pronotum
def pronotum():
    r = rng('sb_pronotum')
    nu, nv = 120, 190
    u = samples_capped(nu, .5); v = np.linspace(-1.13, 1.13, nv)
    a = np.abs(v); vc = np.minimum(a, 1)
    front = 1.30 - .14 * np.exp(-((vc - .55) / .22) ** 2) + .03 * np.exp(-(vc / .2) ** 2) - .10 * vc ** 6
    back = -.34 + .03 * np.exp(-(vc / .2) ** 2) + .14 * vc ** 4
    W = [(-.45, 1.34), (-.1, 1.55), (.35, 1.68), (.55, 1.62), (.75, 1.45), (1.05, 1.38), (1.3, 1.16)]
    H = [(-.45, 2.22), (-.1, 2.42), (.35, 2.55), (.85, 2.50), (1.1, 2.38), (1.3, 2.10)]
    E = [(-.45, 1.45), (0, 1.32), (.5, 1.26), (1.0, 1.32), (1.3, 1.45)]
    O = np.zeros((nu, nv, 3))
    for i, t in enumerate(u):
        x = back + (front - back) * t
        wd, hg, ed = curve1(W, x), curve1(H, x), curve1(E, x)
        y = wd * np.sin(vc * math.pi / 2) ** .9
        z = ed + (hg - ed) * np.cos(vc * math.pi / 2) ** .68
        over = np.clip((a - 1) / .13, 0, 1)
        y = y - .17 * over
        z = z - .12 * np.sin(over * math.pi / 2)
        # margin bead all round, gutter inside it, median line
        z = z + .045 * np.exp(-((a - .93) / .030) ** 2) - .03 * np.exp(-((a - .855) / .035) ** 2)
        z = z + .040 * np.exp(-((t - .975) / .018) ** 2) - .030 * np.exp(-((t - .93) / .02) ** 2)
        z = z + .040 * np.exp(-((t - .025) / .018) ** 2) - .030 * np.exp(-((t - .07) / .02) ** 2)
        z = z - .022 * np.exp(-(v / .025) ** 2) * math.sin(math.pi * t)
        z = z - .06 * np.exp(-((a - .5) / .12) ** 2 - ((t - .35) / .18) ** 2)      # shallow side hollows
        O[i] = np.stack([x, y * np.sign(v), z], 1)
    ref = np.stack([O[..., 0], np.zeros((nu, nv)), np.full((nu, nv), 1.1)], -1)
    N = Sheet(O, 'x').outward(ref)
    d = (fbm(O * 2.1, 620, 3) - .5) * .035
    for _ in range(5):
        i, j = int(r.integers(15, nu - 15)), int(r.integers(30, nv - 30))
        d -= r.uniform(.008, .018) * np.exp(-np.sum((O - O[i, j]) ** 2, -1) / r.uniform(.003, .012))
    O = O + N * d[..., None]
    vv = np.ones((nu, 1)) * a; tt = u[:, None] * np.ones(nv)
    edge = np.maximum(smooth(.9, .96, vv), np.maximum(smooth(.95, 1, tt), smooth(.05, 0, tt)))
    sh = thick_shell(O, N, .075, 'sb_black', 'sb_under', wear=edge * .75, cav=np.exp(-((vv - .855) / .03) ** 2) * .5)
    front_fringe = bristles(sh[0], 120, .09, .005, r, 'sb_hair', lean=(1, 0, -.6), lift=.2, mask=lambda p, n: p[0] > 1.08 and abs(p[1]) < 1.0 and p[2] < 2.2)
    sh += merge_grids(front_fringe, 'sb_hair', .15)
    hulls = [cloud([sh[0]], lambda V: V[:, 1] >= -.1, 60), cloud([sh[0]], lambda V: V[:, 1] <= .1, 60)]
    return Part('SM_SB_Pronotum', sh, hulls, 'thorax shield', (.15, 0, 1.75))

# ---------------------------------------------------------------- head
def head():
    r = rng('sb_head')
    w = [(1.10, .94), (1.40, 1.30), (1.70, 1.50), (2.05, 1.54), (2.32, 1.40), (2.50, .90)]
    zb = [(1.10, 1.14), (1.7, 1.18), (2.2, 1.34), (2.5, 1.52)]
    zt = [(1.10, 1.96), (1.5, 2.14), (1.9, 2.16), (2.25, 2.04), (2.5, 1.82)]

    def sculpt(P, t, a):
        x, y = P[..., 0], P[..., 1]
        up = smooth(.2, .7, np.sin(a))
        arch = np.sqrt((y / 1.16) ** 2 + (np.minimum(x - 1.66, 0) / .34) ** 2 + (np.maximum(x - 1.66, 0) / .85) ** 2)
        d = .12 * np.exp(-((arch - 1.0) / .13) ** 2) * (x > 1.35)              # raised U-shaped ridge
        d = d - .07 * np.exp(-((x - 2.0) / .24) ** 2 - (y / .52) ** 2)         # hollow between the jaw roots
        d = d + .07 * np.exp(-((x - 2.30) / .12) ** 2 - ((np.abs(y) - .72) / .22) ** 2)
        d = d - .05 * np.exp(-((x - 1.28) / .045) ** 2)                        # neck groove
        return d * up + (fbm(P * 2.4, 630, 3) - .5) * .045

    sk = loft(1.00, 2.50, 130, 150, w, zb, zt, 'sb_black', pw=.62, cap=(.04, .10), disp=sculpt)
    sheets = [sk]
    sheets.append(cone((2.40, 0, 1.70), (2.56, 0, 1.64), (2.64, 0, 1.54), .24, 'sb_black', 18, 30, .35, dens=1))   # clypeus
    for s in (-1, 1):
        sheets.append(ellipsoid((1.90, s * 1.47, 1.66), (.27, .23, .26), 'sb_eye', 44, 56))
        # canthus: a chitin bar that cuts into the eye from the front
        sheets.append(tube([(2.24, s * 1.29, 1.72), (2.10, s * 1.57, 1.72), (1.93, s * 1.68, 1.70)], lambda t: .085 * (1 - t ** 3), lambda t: .045 * (1 - t ** 3), 'sb_black', 22, 14))
        sheets.append(ellipsoid((2.36, s * 1.07, 1.70), (.16, .17, .14), 'sb_black', 18, 24))           # antennal socket
        sheets.append(ellipsoid((2.30, s * .72, 1.66), (.27, .30, .21), 'sb_mand', 24, 30, tip=0.0))    # jaw socket
        palp = [(2.20, s * .42, 1.28), (2.52, s * .58, 1.22), (2.74, s * .66, 1.20), (2.96, s * .62, 1.08)]
        sheets.append(tube(palp, lambda t: (.062 + .02 * np.sin(t * math.pi * 3) ** 2) * np.sqrt(np.clip((1 - t) / .06, 0, 1)) * (1 - .3 * np.exp(-((t - .36) / .03) ** 2) - .3 * np.exp(-((t - .68) / .03) ** 2)), kind='sb_leg', nring=60, nseg=14))
        br = ellipsoid((2.38, s * .16, 1.33), (.22, .11, .09), 'sb_under', 16, 20)                      # ligula brush
        sheets.append(br)
        h = bristles(br, 240, .26, .0065, r, 'sb_hair', lean=(1, s * .12, -.2), lift=.35, mask=lambda p, n: p[0] > 2.34)
        sheets += merge_grids(h, 'sb_hair', .2)
    sheets.append(ellipsoid((2.10, 0, 1.28), (.30, .56, .14), 'sb_under', 24, 36))                      # mentum
    h = bristles(sk, 260, .085, .0045, r, 'sb_hair', lean=(1, 0, -.4), lift=.4, mask=lambda p, n: n[2] < -.3 and p[0] > 1.6)
    sheets += merge_grids(h, 'sb_hair', .15)
    hulls = [cloud([sk], None, 70), cloud(sheets[1:2], None, 30)]
    return Part('SM_SB_Head', sheets, hulls, 'broad male head with eyes, palps and mouth brush; pivot = neck', (1.18, 0, 1.6))

# ---------------------------------------------------------------- mandibles (local frame, pivot at origin)
def mandible(side):
    name = 'SM_SB_MandibleL' if side > 0 else 'SM_SB_MandibleR'
    r = rng(name)
    k = 1.0 if side > 0 else .975
    M = lambda p: np.array((p[0] * k, p[1] * side, p[2]))
    path = [M(p) for p in ((-.12, -.02, 0), (.34, .20, .11), (.93, .50, .34), (1.62, .56, .43), (2.25, .30, .31), (2.62, -.12, .11), (2.78, -.50, -.05))]
    C = catmull(path, 200)

    def rad(vals):
        ks, vs = zip(*vals)
        return lambda s: np.interp(s, ks, vs)

    def disp(P, s, a):
        lumps = (fbm(P * 6, 640 + side, 3) - .5) * .022
        keel = .016 * np.cos(a * 4) * smooth(.05, .2, s) * (1 - smooth(.8, .95, s))
        return lumps + keel

    main = tube(path, rad([(0, .26), (.08, .22), (.22, .175), (.40, .215), (.50, .175), (.75, .145), (.90, .105), (1, 0)]),
                rad([(0, .20), (.1, .16), (.5, .125), (.85, .08), (.93, .06), (1, 0)]), 'sb_mand', 170, 40, disp=disp)
    s = main.fields['s']
    main.fields['tip'] = smooth(.84, .99, s)
    main.wear = smooth(.9, 1, s) * .6
    sheets = [main]

    def at(t):
        i = int(t * 199)
        T = nz(C[min(i + 3, 199)] - C[max(i - 3, 0)])
        inw = nz(np.cross(Z, T)) * -side                 # toward the midline
        return C[i], T, inw

    def tooth(t, length, rad0, fwd=.35, lift=0.0):
        p, T, inw = at(t)
        d = nz(inw + T * fwd + Z * lift)
        a = p + inw * .02
        sh = cone(a, a + d * length * .58 + T * length * .03, a + d * length + T * length * .16, rad0, 'sb_mand', 26, 16, .72, dens=.8, tip=0.0)
        q = sh.fields['s']
        sh.fields['tip'] = smooth(.45, .95, q)
        sh.wear = smooth(.7, 1, q) * .5
        sheets.append(sh)

    tooth(.455, .78 if side > 0 else .70, .14, .28)          # the great median tooth
    tooth(.855, .50, .082, .55, .1)                           # second prong of the forked tip
    for t, L, rr in ((.24, .17, .065), (.57, .18, .058), (.645, .12, .046), (.715, .17, .055), (.78, .11, .042)):
        tooth(t + r.uniform(-.012, .012), L * r.uniform(.8, 1.2), rr, .2 + r.uniform(0, .25))
    piv = (0, 0, 0)
    p = Part(name, sheets, [cloud([Sheet(main.P[:100], 'x')] + sheets[1:2], None, 50), cloud([Sheet(main.P[99:], 'x')] + sheets[2:3], None, 40)],
             'antler mandible; pivot = jaw joint', piv)
    return p

# ---------------------------------------------------------------- generic legs, canonical +Y from the pivot
LF, LT, LS = 1.30, 1.42, 1.05

def femur():
    r = rng('sb_femur')
    path = [(0, -.04, 0), (0, LF * .25, .035), (0, LF * .6, .04), (0, LF + .02, 0)]
    def ra(s): return np.interp(s, [0, .06, .13, .5, .8, .93, 1], [.09, .12, .10, .205, .165, .125, .07]) * np.sqrt(np.clip((1 - s) / .04, 0, 1)) * np.sqrt(np.clip(s / .03, 0, 1))
    main = tube(path, ra, lambda s: ra(s) * .66, 'sb_leg', 110, 44,
                disp=lambda P, s, a: -.022 * np.exp(-((np.cos(a - 4.2) - 1) / .02) ** 2) * (s > .2) + (fbm(P * 8, 650) - .5) * .014)
    s = main.fields['s']; main.wear = smooth(.9, .98, s) * .5
    knee = ellipsoid((0, LF - .02, 0), (.085, .085, .085), 'sb_spine', 18, 22)
    h = bristles(main, 110, .085, .0048, r, 'sb_hair', lean=(0, 1, -.3), lift=.45, mask=lambda p, n: n[2] < -.55)
    sheets = [main, knee] + merge_grids(h, 'sb_hair', .15)
    return Part('SM_SB_Femur', sheets, [cloud([main], None, 50)], 'thigh, canonical left side along +Y; pivot = upper joint; length %.2f' % LF)

def tibia():
    r = rng('sb_tibia')
    path = [(0, -.03, 0), (0, LT * .35, .02), (0, LT * .7, .015), (0, LT, 0)]
    def ra(s): return np.interp(s, [0, .05, .12, .5, .9, .96, 1], [.075, .092, .08, .10, .15, .14, .09]) * np.sqrt(np.clip((1 - s) / .03, 0, 1)) * np.sqrt(np.clip(s / .03, 0, 1))
    main = tube(path, ra, lambda s: ra(s) * .62, 'sb_leg', 120, 40,
                disp=lambda P, s, a: -.014 * np.exp(-((np.sin(a) - 1) / .05) ** 2) - .012 * np.exp(-((np.abs(np.cos(a)) - .7) / .09) ** 2) + (fbm(P * 8, 660) - .5) * .012)
    sheets = [main]
    for i, t in enumerate((.36, .53, .68, .80, .93)):               # outer teeth on the leading edge
        y = LT * t; x = float(ra(np.array(t)))
        L = .09 + .10 * t + (.05 if t > .9 else 0)
        sheets.append(cone((x * .7, y - .02, 0), (x + L * .6, y + L * .25, -.01), (x + L * .9, y + L * .75, -.02), .040 + .014 * t, 'sb_spine', 14, 12, .65, dens=.8))
    for x, z in ((.055, -.06), (-.05, -.07)):                        # apical spurs
        sheets.append(cone((x, LT - .06, z), (x * 1.5, LT + .14, z - .05), (x * 1.5, LT + .25, z - .11), .036, 'sb_spine', 16, 10))
    h = bristles(main, 90, .095, .0045, r, 'sb_hair', lean=(0, 1, -.2), lift=.45, mask=lambda p, n: n[2] < -.3 or n[0] < -.7)
    sheets += merge_grids(h, 'sb_hair', .15)
    return Part('SM_SB_Tibia', sheets, [cloud([main] + sheets[1:6], None, 60)], 'shin with teeth and spurs, canonical left; pivot = knee; length %.2f' % LT)

def tarsus():
    r = rng('sb_tarsus')
    sheets, hair = [], []
    y = -.02
    for i, (L, rr) in enumerate(((.22, .082), (.15, .073), (.14, .070), (.13, .068), (.40, .060))):
        z0 = .0 if i < 4 else -.005
        seg = tube([(0, y, z0), (0, y + L * .55, z0 + .012), (0, y + L + .012, z0)],
                   lambda s, rr=rr, last=(i == 4): np.interp(s, [0, .12, .65, .92, 1], [rr * .55, rr * .66, rr * (1.1 if not last else 1.0), rr, 0]) * np.sqrt(np.clip(s / .04, 0, 1)),
                   lambda s, rr=rr: np.interp(s, [0, .12, .65, .92, 1], [rr * .45, rr * .52, rr * .85, rr * .7, 0]) * np.sqrt(np.clip(s / .04, 0, 1)),
                   'sb_leg', 30, 22, dens=1.0)
        sheets.append(seg)
        hair += bristles(seg, 70 if i < 4 else 30, .058, .0042, r, 'sb_hair', lean=(0, 1, -.55), lift=.55, mask=lambda p, n: n[2] < -.45)
        hair += bristles(seg, 12, .07, .0035, r, 'sb_hair', lean=(0, 1, 0), lift=.45, mask=lambda p, n: n[2] > -.2)
        y += L
    for x in (-1, 1):
        sheets.append(cone((x * .025, y - .03, 0), (x * .10, y + .13, .015), (x * .135, y + .17, -.095), .033, 'sb_spine', 24, 12))
        sheets.append(cone((x * .075, y + .07, .005), (x * .08, y + .13, -.02), (x * .085, y + .15, -.07), .012, 'sb_spine', 10, 8))
    sheets += merge_grids(hair, 'sb_hair', .15)
    return Part('SM_SB_Tarsus', sheets, [cloud(sheets[:5], None, 50)], 'five-jointed foot with twin claws, canonical left; pivot = ankle; length %.2f' % LS)

def antenna():
    r = rng('sb_antenna')
    base = [(-.03, -.03, 0), (.22, .32, .09), (.46, .66, .14), (.55, .80, .14)]
    scape = tube(base, lambda s: np.interp(s, [0, .08, .6, .93, 1], [.055, .062, .055, .078, 0]) * np.sqrt(np.clip(s / .04, 0, 1)), kind='sb_leg', nring=60, nseg=18)
    fun = [(.53, .78, .14), (.72, .84, .12), (.92, .83, .085), (1.10, .76, .05)]
    def fr(s):
        bead = .034 + .016 * np.abs(np.sin(s * math.pi * 6)) ** .5
        return bead * (1 + .35 * smooth(.75, 1, s)) * np.sqrt(np.clip((1 - s) / .03, 0, 1)) * np.sqrt(np.clip(s / .03, 0, 1))
    funicle = tube(fun, fr, kind='sb_leg', nring=110, nseg=16)
    sheets = [scape, funicle]
    C = catmull(fun, 100)
    for i, (t, L) in enumerate(((.62, .24), (.75, .29), (.87, .30), (.985, .25))):     # four lamellae, the club
        p = C[int(t * 99)]
        T = nz(C[min(99, int(t * 99) + 3)] - C[int(t * 99) - 3])
        d = nz(np.array((T[1], -T[0], 0.0)) + T * (.15 + .12 * i))
        if d[0] < 0: d = -d
        sheets.append(tube([p - d * .01, p + d * L * .5 + T * .01, p + d * L + T * .045],
                           lambda s: np.interp(s, [0, .25, .7, .92, 1], [.022, .040, .062, .045, 0]), lambda s: np.interp(s, [0, .3, .9, 1], [.022, .022, .018, 0]),
                           'sb_club', 30, 16, up=(0, 0, 1)))
    h = bristles(scape, 30, .05, .003, r, 'sb_hair', lift=.6) + bristles(funicle, 40, .045, .0028, r, 'sb_hair', lift=.6)
    for sh in sheets[2:]:
        h += bristles(sh, 45, .018, .0025, r, 'sb_hair', lift=.8)
    sheets += merge_grids(h, 'sb_hair', .15)
    return Part('SM_SB_Antenna', sheets, [cloud(sheets[:6], None, 60)], 'elbowed antenna with four-leaf club, canonical left; pivot = base')

def seg_dir(az, el):
    a, e = math.radians(az), math.radians(el)        # az: from +Y toward +X
    return np.array((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))

def build():
    parts = [abdomen(), elytron(1), elytron(-1), wing(), pronotum(), head(), mandible(1), mandible(-1), femur(), tibia(), tarsus(), antenna()]
    piv = {p.name: p.pivot.copy() for p in parts}
    for p in parts:
        p.localise()
    ins = []
    def add(part, mesh, parent, pos, axis, rot=(0, 0, 0), mirror=False):
        a = nz(np.array(axis, float))
        ins.append(dict(part=part, mesh=mesh, parent=parent, joint_position_m=[round(float(x), 4) for x in pos], joint_axis=[round(float(x), 4) for x in a],
                        rest_rotation_deg=[round(float(x), 2) for x in rot], mirror=mirror))
    add('abdomen', 'SM_SB_Abdomen', None, piv['SM_SB_Abdomen'], (0, 1, 0))
    add('pronotum', 'SM_SB_Pronotum', 'abdomen', piv['SM_SB_Pronotum'], (0, 1, 0))
    add('head', 'SM_SB_Head', 'pronotum', piv['SM_SB_Head'], (0, 1, 0))
    for s, side in ((1, 'L'), (-1, 'R')):
        p = piv['SM_SB_Elytron' + side]
        add('elytron_' + side, 'SM_SB_Elytron' + side, 'abdomen', p, (.25 * s, 1.0, -.55 * s))
        w = piv['SM_SB_Wing'] * (1, s, 1)
        add('wing_' + side, 'SM_SB_Wing', 'abdomen', w, (-.15 * s, .35, -1.0 * s), mirror=s < 0)
        add('mandible_' + side, 'SM_SB_Mandible' + side, 'head', (2.27, .78 * s, 1.66), (0, 0, s), (0, 0, 0 if s > 0 else 1.5))
        add('antenna_' + side, 'SM_SB_Antenna', 'head', (2.40, 1.14 * s, 1.73), (0, 0, s), (0, 0, 4.0 if s > 0 else -7.0), mirror=s < 0)
        # legs: (azimuth, elevation) for femur, tibia, foot; uneven left and right
        legs = (((.72, .84, .84), (48, 24), (44, -48), (58, -6)),
                ((-.72, .92, .78), (2, 26), (-8, -50), (-20, -6)),
                ((-1.72, .88, .78), (-46, 25), (-60, -48), (-48, -6)))
        for i, (hip, f, t, ft) in enumerate(legs):
            jit = [(0, 0, 0), (0, 0, 0), (0, 0, 0)] if s > 0 else [(-7, 1, 6), (5, -2, -8), (4, 1, 7)][i:i + 1] * 3
            hip = np.array(hip) * (1, s, 1)
            pos = hip
            parent = 'abdomen'
            for j, (nm, mesh, ang, L) in enumerate((('femur', 'SM_SB_Femur', f, LF), ('tibia', 'SM_SB_Tibia', t, LT), ('tarsus', 'SM_SB_Tarsus', ft, LS))):
                az = ang[0] + (jit[0][j] if s < 0 else 0); el = ang[1]
                if nm == 'tibia':                       # solve so the ankle sits just above the ground
                    el = math.degrees(math.asin(max(-.98, min(.98, (.19 - pos[2]) / L))))
                if nm == 'tarsus':
                    el = math.degrees(math.asin((.085 - pos[2]) / L))
                d = seg_dir(az, el)                     # for the left side
                rz = math.degrees(math.atan2(-d[0], d[1])); rx = el
                dw = d * (1, s, 1)
                rot = (rx, 0, rz) if s > 0 else (-rx, 0, -rz)
                axis = (0, 0, s) if nm == 'femur' else np.cross(dw, Z)
                name = f'{nm}_{side}{i}'
                add(name, mesh, parent, pos, axis, rot, s < 0)
                pos = pos + dw * L
                parent = name
    return parts, ins
