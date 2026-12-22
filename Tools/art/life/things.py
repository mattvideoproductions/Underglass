"""C4 web.json, C5 feather, candle, thimble, pocket watch, paper boat, spectacles."""
import numpy as np, json
from core import *
from bits import *
from crawl import Asm

# ================================================================ orb web (simulated by the game)
def web():
    r = rng('web')
    nr, turns = 24, 26
    ang = np.arange(nr) * 2 * np.pi / nr + r.normal(0, .035, nr) + .07
    hub = np.array((.12, .28))                       # an orb web's hub sits above centre (x, z)
    nodes, links = [], []
    def node(p, pinned=False):
        nodes.append(dict(pos_m=[round(float(p[0]), 4), 0.0, round(float(p[1]), 4)], pinned=pinned)); return len(nodes) - 1
    def link(a, b, kind): links.append(dict(a=a, b=b, type=kind))
    h = node(hub)
    d = np.stack([np.cos(ang), np.sin(ang)], 1)
    reach = np.array([min(((4.5 * np.sign(v[k]) - hub[k]) / v[k]) for k in (0, 1) if abs(v[k]) > 1e-9) for v in d])
    end = hub + d * reach[:, None]
    ids = [[h] for _ in range(nr)]
    hd = d @ hub
    rmax = np.minimum(reach - .22, -hd + np.sqrt(hd ** 2 - hub @ hub + (4.15 * (1 + .035 * np.cos(2 * ang + 1))) ** 2))
    for i in range(turns * nr):
        k = i % nr; f = i / (turns * nr - 1)
        rad = .34 + (rmax[k] - .34) * f ** 1.02 + r.normal(0, .012)
        p = hub + d[k] * rad
        p[1] -= .03 * f * r.random()
        ids[k].append(node(p))
        if i: link(prev, ids[k][-1], 'spiral')
        prev = ids[k][-1]
    anchors = []
    for k in range(nr):
        e = node(end[k], True); ids[k].append(e); anchors.append((ang[k], e))
        for a, b in zip(ids[k][:-1], ids[k][1:]): link(a, b, 'radial')
    json.dump(dict(frame_m=[9.0, 9.0], plane='XZ, +Z up, centred on the origin', hub_node=h, radials=nr, spiral_turns=turns,
                   nodes=nodes, links=links), open(f'{EXPORT}/web.json', 'w'))
    print('CHECK web nodes', len(nodes), 'links', len(links), 'pinned', sum(n['pinned'] for n in nodes))

def g_web():
    web()
    return []

# ================================================================ wren feather, 9 m
def feather(name, L, seed, curl=1.0):
    r = rng(name); s = 'feather'; items = []
    q = np.linspace(0, 1, 120)
    spine = np.stack([q * L, .05 * L * np.sin(q * 2.2) * curl, .06 + .11 * L * q ** 1.7 * curl], 1)
    def at(t):
        return np.stack([np.interp(t, q, spine[:, k]) for k in range(3)], -1)
    rad = lambda s_: .012 * L * (1 - .9 * s_ ** .8) + .004
    sh = tube(spine, lambda s_: rad(s_), lambda s_: rad(s_) * .75, kind='rachis', nring=120, nseg=14, smooth_path=False,
              disp=lambda P, s_, a: -.35 * rad(s_) * np.exp(-((a - 1.5 * np.pi) / .35) ** 2), d=q[:, None] * L * np.ones(15))
    items.append(tag(sh, s, root=(0, 0, 0), thk=1.0))
    n = 108
    for side in (-1, 1):
        splits = np.sort(r.uniform(.28, .9, 4))
        for i in range(n):
            t = .2 + .795 * i / n
            down = t < .3
            base = at(t)
            tan = nz(at(min(t + .02, 1)) - at(t - .02))
            sv = nz(np.cross((0, 0, 1.0), tan))
            w = L * .125 * np.interp(t, [0, .2, .35, .55, .75, .9, 1.0], [.4, .62, .95, 1.0, .86, .52, .12]) * (1.0 if side > 0 else .72)
            sweep = np.radians(np.interp(t, [0, .3, .8, 1], [62, 52, 40, 14]))
            # barbs either side of a split lean apart
            gap = 0
            for sp in splits:
                if 0 < t - sp < .045: gap = .16 * (1 - (t - sp) / .045)
                if 0 < sp - t < .03: gap = -.07
            sweep2 = sweep - gap + r.normal(0, .02 if not down else .22)
            d = tan * np.cos(sweep2) + sv * side * np.sin(sweep2)
            ln = w / max(np.sin(sweep), .3) * r.uniform(.96, 1.04)
            m = 14
            u = np.linspace(0, 1, m)
            droop = -.09 * ln * u ** 2 + (.05 if down else .012) * ln * np.sin(u * 3 + i) * u
            path = base[None, :] + d[None, :] * (ln * u)[:, None] + tan[None, :] * (ln * (.16 * u ** 2.4))[:, None] + np.array((0, 0, 1.0))[None, :] * droop[:, None]
            if down:
                path = path + r.normal(0, .02 * ln, (m, 3)) * u[:, None]
                items.append(tag(tube(path, lambda s_: .006 * (1 - .8 * s_) + .001, kind='down', nring=m, nseg=4, smooth_path=False, d=t * L + u[:, None] * ln * np.ones(5)), s, root=(0, 0, 0), thk=.3))
                k = 22
                a = r.uniform(.1, 1.0, k)
                roots = np.stack([np.interp(a, u, path[:, c]) for c in range(3)], 1)
                items.append(tag(hairs(roots, d + r.normal(0, .8, (k, 3)), r.uniform(.12, .35, k) * L / 9, .0035, .0007, kind='down', segs=5, bend=r.normal(0, .45, (k, 3)), d=t * L + a * ln), s, root=(0, 0, 0)))
                continue
            sp = L * .795 / n / .9
            wd = sp * np.sin(sweep) * 1.3 * np.interp(u, [0, .06, .7, .92, 1], [.4, .78, .72, .45, .06]) * 1.0
            across = nz(np.cross((0, 0, 1.0), d))
            if np.dot(across, tan) < 0: across = -across
            V = np.array([-1.0, -.45, 0.0, .45, 1.0])
            O = path[:, None, :] + across[None, None, :] * (wd[:, None] * V[None, :])[..., None]
            O[..., 2] += (-.22 * V + .1 * V ** 2)[None, :] * wd[:, None] + .0016 * np.sin(u * 60 + V[None, :].T * 9).T[:, :] * 0 + (np.abs(V) < .1)[None, :] * .004
            O[..., 2] += .0025 * np.sin((u[:, None] * ln / .035) * 2 * np.pi + np.abs(V)[None, :] * 3) * np.abs(V)[None, :]      # barbules
            N = np.broadcast_to((0, 0, 1.0), O.shape).copy()
            sh = thick_shell(O, N, .0035, 'vane', 'vane', dens_in=.3, u=V[None, :] * np.ones((m, 1)), a=u[:, None] * np.ones((1, 5)),
                             along=np.full((m, 5), t), d=t * L + u[:, None] * ln * np.ones(5), side=np.full((m, 5), float(side)))
            tag(sh, s, root=(0, 0, 0), thk=.15, phase=r.random() * .4, rnd=r.random())
            items += sh
    k = 90
    a = r.uniform(.17, .27, k)
    items.append(tag(hairs(at(a), r.normal(0, 1, (k, 3)) * (.5, 1, .5) + (.4, 0, 0), r.uniform(.3, .8, k) * L / 9, .0045, .0008, kind='down', segs=7, bend=r.normal(0, .5, (k, 3)), d=a * L), s, root=(0, 0, 0)))
    return P_(name, items, flora=True, notes=f'wren flight feather {L} m, separate barbs with splits, downy base; pivot (bend root) at the quill, runs +X').localise()

def g_feather():
    return [feather('SM_Feather', 9.0, 1), feather('SM_Feather_Small', 5.0, 2, 1.7)]

# ================================================================ pocket watch
ZD = 1.62                              # dial face height

def ring_tube(c, R, rr, kind, n=160, nseg=16, axis='z', arc=(0, 2 * np.pi), disp=None):
    a = np.linspace(arc[0], arc[1], n)
    if axis == 'z': path = np.stack([c[0] + R * np.cos(a), c[1] + R * np.sin(a), np.full(n, c[2])], 1); up = (0, 0, 1)
    elif axis == 'x': path = np.stack([np.full(n, c[0]), c[1] + R * np.cos(a), c[2] + R * np.sin(a)], 1); up = (1, 0, 0)
    else: path = np.stack([c[0] + R * np.cos(a), np.full(n, c[1]), c[2] + R * np.sin(a)], 1); up = (0, 1, 0)
    return tube(path, rr, kind=kind, nring=n, nseg=nseg, up=up, smooth_path=False, disp=disp)

def lathe(profile, kind, nv=220, nu=None, dens=1.0, disp=None):
    pts = np.array([(r_, 0, z) for r_, z in profile], float)
    C_ = catmull(pts, nu or len(profile) * 7)
    a = np.linspace(0, 2 * np.pi, nv + 1)
    P = np.stack([C_[:, 0:1] * np.cos(a), C_[:, 0:1] * np.sin(a), C_[:, 2:3] * np.ones(nv + 1)], -1)
    if disp is not None:
        N = nz(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        P = P + N * disp(P, a[None, :] * np.ones((len(C_), 1)))[..., None]
    P[:, -1] = P[:, 0]
    return Sheet(P, kind, dens)

GLYPHS = {'I': [((0, -.5), (0, .5))], 'V': [((-.3, .5), (0, -.5)), ((0, -.5), (.3, .5))], 'X': [((-.3, -.5), (.3, .5)), ((-.3, .5), (.3, -.5))]}
ROMAN = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']

def watch():
    r = rng('watch'); s = 'watch'; items = []
    add = lambda sh: items.append(tag(sh, s))
    # case body: back, band, rolled bezel; knurled flanks
    add(lathe([(0.001, .0), (2.5, .04), (4.4, .2), (5.6, .48), (6.15, .85), (6.28, 1.15), (6.3, 1.5), (6.24, 1.72), (6.1, 1.84)], 'case', 260, 90))
    add(ring_tube((0, 0, 1.88), 5.86, .27, 'bezel', 300, 20))
    add(lathe([(5.64, 1.9), (5.56, 1.8), (5.52, ZD + .05), (5.5, ZD)], 'case_in', 260, 16, .5))
    for z in (.95, 1.45):
        add(ring_tube((0, 0, z), 6.29, .045, 'bead', 300, 8))
    add(ring_tube((0, 0, 1.2), 6.3, .07, 'knurl', 1200, 8, disp=lambda P, s_, a: .035 * np.sin(s_ * 2 * np.pi * 200)))
    # enamel dial: slight dome, sunk seconds dial
    sub = np.array((0, -2.45))
    nr_, na = 110, 240
    rr = np.linspace(.001, 5.52, nr_); a = np.linspace(0, 2 * np.pi, na + 1)
    P = np.stack([rr[:, None] * np.cos(a), rr[:, None] * np.sin(a), np.zeros((nr_, na + 1))], -1)
    ds = np.linalg.norm(P[..., :2] - sub, axis=-1)
    P[..., 2] = ZD + .06 * (1 - (rr[:, None] / 5.52) ** 2) - .07 * smooth(1.26, 1.14, ds) + (fbm(P * .7, 3, 3) - .5) * .012
    P[:, -1] = P[:, 0]
    add(Sheet(P[::-1], 'dial', 3.0))
    zat = lambda x, y: ZD + .06 * (1 - (x * x + y * y) / 5.52 ** 2)
    def bar(p0, p1, w, h, kind):
        p0 = np.array(p0); p1 = np.array(p1)
        path = [(p0[0], p0[1], zat(*p0) + h * .5), (p1[0], p1[1], zat(*p1) + h * .5)]
        add(tube(path, capr([(0, w), (1, w)], .08, .08), capr([(0, h), (1, h)], .08, .08), kind=kind, nring=14, nseg=10, smooth_path=False))
    for h, word in enumerate(ROMAN):
        th = np.pi / 2 - h * np.pi / 6
        radial = np.array((np.cos(th), np.sin(th))); tang = np.array((radial[1], -radial[0]))
        widths = [.19 if ch == 'I' else .52 for ch in word]
        total = sum(widths) + .06 * (len(word) - 1)
        x = -total / 2
        for ch, w in zip(word, widths):
            cx = x + w / 2
            for k, (p0, p1) in enumerate(GLYPHS[ch]):
                pts = [radial * (4.22 + q[1] * .95) + tang * (cx + q[0] * (.72 if ch != 'I' else 0)) for q in (p0, p1)]
                thick = .062 if (ch == 'I' or k == 0) else .034
                bar(pts[0], pts[1], thick, .03, 'numeral')
            for yy in (-.5, .5):                                   # serifs
                pts = [radial * (4.22 + yy * .95) + tang * (cx + dx) for dx in (-w * .55, w * .55)]
                bar(pts[0], pts[1], .022, .018, 'numeral')
            x += w + .06
    for i in range(60):
        th = i * np.pi / 30
        rad = np.array((np.cos(th), np.sin(th)))
        bar(rad * 4.98, rad * (5.3 if i % 5 == 0 else 5.18), .045 if i % 5 == 0 else .02, .016, 'numeral')
    for rc in (4.98, 5.3):
        add(ring_tube((0, 0, zat(rc, 0) + .004), rc, .014, 'numeral', 240, 6))
    add(ring_tube((sub[0], sub[1], ZD + .045), 1.2, .025, 'bead', 120, 8))
    for i in range(60):
        th = i * np.pi / 30
        rad = np.array((np.cos(th), np.sin(th)))
        L0 = .82 if i % 5 == 0 else .95
        p0, p1 = sub + rad * L0, sub + rad * 1.08
        add(tube([(p0[0], p0[1], ZD - .015), (p1[0], p1[1], ZD - .015)], .012, kind='numeral', nring=3, nseg=5, smooth_path=False))
    add(tube([(sub[0], sub[1] - .2, ZD + .03), (sub[0] + .03, sub[1] + 1.0, ZD + .03)], lambda q: .03 * (1 - q) + .006, kind='blued', nring=16, nseg=8))
    add(ellipsoid((sub[0], sub[1], ZD + .03), (.09, .09, .06), 'blued', 10, 16))
    add(tube([(0, 0, ZD), (0, 0, ZD + .46)], capr([(0, .14), (.8, .11), (1, .13)], .02, .15), kind='bead', nring=14, nseg=16, up=(0, 1, 0)))
    # pendant, knurled crown and bow at 12 o'clock (+Y)
    add(tube([(0, 6.2, 1.1), (0, 7.05, 1.1)], capr([(0, .42), (.3, .3), (.7, .34), (1, .5)], .02, .02), kind='bead', nring=20, nseg=28))
    add(tube([(0, 7.02, 1.1), (0, 7.72, 1.1)], capr([(0, .5), (.15, .68), (.85, .64), (1, .3)], .08, .14), kind='knurl', nring=40, nseg=144, disp=lambda P, s_, a: .05 * np.sin(a * 36) * np.sin(np.pi * s_)))
    add(ring_tube((0, 8.1, 1.1), 1.05, .17, 'bezel', 140, 16, arc=(-1.15, np.pi + 1.15)))
    for sg in (-1, 1):
        add(ellipsoid((sg * .43, 7.15, 1.1), (.19, .19, .19), 'bead', 12, 18))
    # hinge at 6 o'clock and the lid standing open
    hinge = np.array((0, -6.22, 1.86))
    for i, (x0, x1) in enumerate(((-1.25, -.75), (-.72, -.02), (.02, .72), (.75, 1.25))):
        add(tube([(x0, hinge[1], hinge[2]), (x1, hinge[1], hinge[2])], capr([(0, .19), (1, .19)], .1, .1), kind='bead' if i % 2 else 'case', nring=10, nseg=20, smooth_path=False))
    outer = lathe([(.001, .92), (2.2, .86), (4.3, .62), (5.6, .28), (6.12, .1), (6.2, .0)], 'lid', 260, 70, disp=None)
    inner = lathe([(6.2, .0), (6.05, -.04), (5.75, .06), (4.3, .46), (2.2, .68), (.001, .73)], 'lid_in', 260, 60, disp=None)
    rings = [ring_tube((0, 0, z), R_, .03, 'bead', 260, 6) for R_, z in ((5.25, .39), (3.0, .79), (2.8, .80))]
    rays = []
    for i in range(48):                                       # engine-turned rays on the outer face
        th = i * np.pi / 24
        pts = [(np.cos(th) * rr_, np.sin(th) * rr_, np.interp(rr_, [3.0, 4.3, 5.25], [.8, .63, .4]) + .012) for rr_ in (3.1, 3.7, 4.3, 4.8, 5.15)]
        rays.append(tube(pts, lambda q: .022 * np.sin(np.pi * np.clip(q * .9 + .05, 0, 1)), kind='bead', nring=12, nseg=5))
    lift = np.radians(112)
    Rx = np.array([[1, 0, 0], [0, np.cos(lift), -np.sin(lift)], [0, np.sin(lift), np.cos(lift)]])
    for sh in [outer, inner] + rings + rays:
        P = sh.P - np.array((0, -6.2, 0))
        sh.P = P @ Rx.T + hinge
        add(sh)
    # one foot of chain: three links at the bow
    for i, (c, ax) in enumerate((((0, 9.45, .95), 'z'), ((.35, 10.25, .55), 'x'), ((.9, 10.95, .2), 'z'))):
        add(ring_tube(c, .55, .14, 'bezel', 80, 14, axis=ax))
    V = np.concatenate([i.P.reshape(-1, 3) for i in items])
    z0 = V[:, 2].min()
    a_ = np.linspace(0, 2 * np.pi, 25)[:-1]
    body = np.array([(6.3 * np.cos(t), 6.3 * np.sin(t), z) for t in a_ for z in (0, 1.9)])
    lidp = items[-4 - len(rays) - len(rings) - 1].P.reshape(-1, 3)
    hulls = [body, cloudpts(lidp, 40), np.array([(x, y, z) for x in (-.7, .7) for y in (6.2, 9.0) for z in (.8, 1.4)])]
    parts = [P_('SM_PocketWatch', items, hulls, pivot=(0, 0, z0), collision='convex',
                notes=f'open lid, enamel dial 11 m, dial face z = {ZD + .06:.2f}; 12 o clock is +Y; arbor at x=0,y=0').localise()]
    # hands, pivot at the arbor, pointing +X
    def hand(name, L, tail, kind_spade, z):
        it = []
        def tb(path, ra, rb, n=30):
            it.append(tag(tube(path, ra, rb, kind='blued', nring=n, nseg=12, smooth_path=False) if len(path) == 2 else tube(path, ra, rb, kind='blued', nring=n, nseg=12), s))
        tb([(-tail, 0, 0), (0, 0, 0)], capr([(0, .11), (1, .07)], .2, .02), capr([(0, .035), (1, .045)], .2, .02))
        tb([(0, 0, 0), (L, 0, -.02)], capr([(0, .13), (.55, .085), (.92, .045), (1, .004)], .02, .02), capr([(0, .05), (1, .012)], .02, .04), 60)
        it.append(tag(ring_tube((0, 0, 0), .2, .065, 'blued', 60, 10), s))
        if kind_spade:
            c = L * .68
            for sg in (-1, 1):
                tb([(c - .35, 0, 0), (c - .42, sg * .3, 0), (c - .08, sg * .42, 0), (c + .25, sg * .2, 0), (c + .62, 0, 0)], lambda q: .07 * (1 - .4 * q), lambda q: .035 + 0 * q)
        it.append(tag(ring_tube((-tail - .12, 0, 0), .15, .05, 'blued', 40, 8), s))
        return P_(name, it, [np.array([(x, y, zz) for x in (-tail - .25, L) for y in (-.2, .2) for zz in (-.06, .06)])], collision='convex',
                  notes=f'{L} m hand, pivot at the arbor, points +X')
    parts += [hand('SM_WatchHourHand', 3.15, .8, True, 0), hand('SM_WatchMinuteHand', 4.85, 1.25, False, 0)]
    A = Asm(); A.add('watch', 'SM_PocketWatch', None, (0, 0, 0), (0, 0, 1))
    A.add('hour_hand', 'SM_WatchHourHand', 'watch', (0, 0, ZD + .2 - z0), (0, 0, -1), rot=(0, 0, 147))
    A.add('minute_hand', 'SM_WatchMinuteHand', 'watch', (0, 0, ZD + .34 - z0), (0, 0, -1), rot=(0, 0, 42))
    A.save('watch')
    return parts

def g_watch():
    return watch()

# ================================================================ candle, thimble, boat, spectacles
def candle():
    r = rng('candle'); items = []
    H, R = 3.1, 1.05
    nu, nv = 150, 160
    a = np.linspace(0, 2 * np.pi, nv + 1)
    prof = np.array([(0.001, 0), (.8, 0), (1.05, .03), (1.07, .25), (1.04, 1.4), (1.02, 2.6), (1.06, 2.98), (1.0, 3.1), (.86, 3.07), (.7, 2.86), (.4, 2.72), (.15, 2.74), (.001, 2.76)])
    C_ = catmull(np.c_[prof[:, 0], prof[:, 1] * 0, prof[:, 1]], nu)
    P = np.stack([C_[:, 0:1] * np.cos(a), C_[:, 0:1] * np.sin(a), C_[:, 2:3] * np.ones(nv + 1)], -1)
    melt = np.clip((P[..., 2] - 2.2) / .9, 0, 1)
    slump = .75 * np.exp(-(np.angle(np.exp(1j * (a - 1.0))) / .5) ** 2) + .3 * np.exp(-(np.angle(np.exp(1j * (a - 4.0))) / .35) ** 2)
    P[..., 2] -= melt ** 2 * slump[None, :] * np.clip(np.hypot(P[..., 0], P[..., 1]) / 1.0, 0, 1) ** 2
    wob = 1 + (fbm(P * 1.3, 5, 3) - .5) * .1
    P[..., 0] *= wob; P[..., 1] *= wob
    P[..., 2] = np.maximum(P[..., 2] + (fbm(P * 4, 6, 3) - .5) * .05 * (P[..., 2] > .1), 0)
    P[:, -1] = P[:, 0]
    items.append(tag(Sheet(P, 'body'), 'wax'))
    top_at = lambda th: 3.02 - .75 * np.exp(-(np.angle(np.exp(1j * (th - 1.0))) / .5) ** 2) - .3 * np.exp(-(np.angle(np.exp(1j * (th - 4.0))) / .35) ** 2)
    drips = [(1.0, 1.9, .17), (1.22, 1.2, .1), (.8, .9, .09), (4.0, 2.3, .14), (2.6, 1.1, .08), (5.3, .65, .1), (3.2, .5, .07), (5.9, 1.6, .075), (1.6, .55, .08)]
    for th, ln, w in drips:
        z1 = top_at(th); z0 = max(z1 - ln, .05)
        zs = np.linspace(z1 + .02, z0, 9)
        ths = th + np.cumsum(r.normal(0, .016, 9))
        rad = 1.075 + .02 * np.sin(zs * 4)
        path = np.stack([rad * np.cos(ths), rad * np.sin(ths), zs], 1)
        items.append(tag(tube(path, lambda q, w=w: 1.35 * w * (.72 + .12 * np.sin(q * 9) + .75 * np.exp(-((q - .9) / .08) ** 2)), lambda q, w=w: 1.3 * w * (.6 + .7 * np.exp(-((q - .9) / .08) ** 2)),
                              kind='drip', nring=50, nseg=18, up=(np.cos(th), np.sin(th), 0)), 'wax'))
    # the pool it stands in
    nr_ = 40
    rr = np.linspace(.001, 1.0, nr_)
    edge = 1.45 + 1.0 * (fbm(np.stack([np.cos(a) * 1.7, np.sin(a) * 1.7, a * 0], -1), 8, 3) - .45) + .7 * np.exp(-(np.angle(np.exp(1j * (a - 1.1))) / .45) ** 2)
    R_ = rr[:, None] * edge[None, :]
    Q = np.stack([R_ * np.cos(a), R_ * np.sin(a), .17 * np.sqrt(np.clip(1 - rr ** 6, 0, 1))[:, None] * (1 - .4 * rr[:, None]) * np.ones(nv + 1)], -1)
    Q[..., 2] *= 1 + (fbm(Q * 3, 9, 3) - .5) * .5
    Q[:, -1] = Q[:, 0]
    items.append(tag(Sheet(Q[::-1], 'pool'), 'wax'))
    wick = [(0, 0, 2.6), (.01, 0, 3.0), (.08, .02, 3.32), (.24, .05, 3.46), (.34, .07, 3.38)]
    for k in range(3):
        C2 = catmull(wick, 60); t = np.linspace(0, 1, 60)
        off = np.stack([np.cos(t * 16 + k * 2.09), np.sin(t * 16 + k * 2.09), np.zeros(60)], 1) * .03 * (1 - .5 * t)[:, None]
        items.append(tag(tube(C2 + off, lambda q: .036 * (1 - .45 * q), kind='wick', nring=60, nseg=8, smooth_path=False), 'soil' if True else 'twine'))
    for i in range(16):
        V, F = ico(1)
        c = np.array((.34, .07, 3.38)) + r.normal(0, .035, 3)
        items.append(Soup(V * r.uniform(.018, .04) + c, F, 'soil'))
    a_ = np.linspace(0, 2 * np.pi, 17)[:-1]
    hulls = [np.array([(1.05 * np.cos(t), 1.05 * np.sin(t), z) for t in a_ for z in (0, 2.8)])]
    return P_('SM_Candle', items, hulls, collision='convex', notes='beeswax stub with runs, pool and charred wick; pivot bottom centre')

def thimble():
    items = []
    prof = [(1.72, 0.06), (1.9, 0.0), (2.08, .05), (2.13, .2), (2.05, .34), (1.96, .42), (2.0, .5), (1.98, .62), (1.92, .72), (1.88, 1.0), (1.8, 2.0), (1.7, 3.2), (1.63, 3.9),
            (1.55, 4.2), (1.36, 4.42), (1.0, 4.55), (.5, 4.6), (.001, 4.6)]
    inner = [(.001, 4.36), (.5, 4.35), (1.1, 4.24), (1.34, 4.0), (1.42, 3.4), (1.55, 2.0), (1.66, .8), (1.7, .3), (1.72, .06)]
    out = lathe(prof, 'thimble', 300, 260)
    P = out.P
    cen = []
    z = 1.05; row = 0
    while z < 3.95:
        rr = np.interp(z, [p[1] for p in prof[9:14]], [p[0] for p in prof[9:14]])
        n = int(2 * np.pi * rr / .3)
        for i in range(n):
            a = (i + .5 * (row % 2)) / n * 2 * np.pi
            cen.append((rr * np.cos(a), rr * np.sin(a), z))
        z += .26; row += 1
    for k in range(1, 260):
        q = np.sqrt(k / 260.0) * 1.42; a = k * 2.39996
        cen.append((q * np.cos(a), q * np.sin(a), float(np.interp(q, [0, .5, 1.0, 1.36, 1.55], [4.6, 4.6, 4.55, 4.42, 4.2]))))
    cen = np.array(cen)
    d, foot = bumps(P, cen, np.full(len(cen), .135), np.full(len(cen), 1.0), .7)
    N = nz(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    if np.sum((N * P * (1, 1, 0))[30:200]) < 0: N = -N
    P = P + N * (-.062 * d + .012 * foot + (fbm(P * 2.5, 4, 3) - .5) * .012)[..., None]
    P[:, -1] = P[:, 0]
    out.P = P; out.cav = np.clip(d, 0, 1) * np.ones(out.cav.shape); out.wear = np.clip(foot, 0, 1) * .6
    items.append(tag(out, 'steel'))
    items.append(tag(lathe(inner, 'thimble_in', 120, 80), 'steel'))
    for zz, rr_ in ((.5, 2.01), (.82, 1.915)):
        items.append(tag(ring_tube((0, 0, zz), rr_, .035, 'bead', 300, 8), 'steel'))
    for i in range(90):
        a = i / 90 * 2 * np.pi
        items.append(tag(ellipsoid((2.0 * np.cos(a), 2.0 * np.sin(a), .66), (.05, .05, .05), 'bead', 8, 10), 'steel'))
    hulls = []
    for i in range(12):
        a0, a1 = i * np.pi / 6, (i + 1) * np.pi / 6
        for z0, z1, ro0, ro1, ri0, ri1 in ((0, 2.2, 2.08, 1.8, 1.72, 1.55), (2.2, 4.2, 1.8, 1.55, 1.55, 1.36)):
            hulls.append(np.array([(rr_ * np.cos(a), rr_ * np.sin(a), zz) for a in (a0, a1) for rr_, zz in ((ro0, z0), (ri0, z0), (ro1, z1), (ri1, z1))]))
    a_ = np.linspace(0, 2 * np.pi, 17)[:-1]
    hulls.append(np.array([(q * np.cos(t), q * np.sin(t), z) for t in a_ for q, z in ((1.55, 4.3), (.9, 4.6))]))
    return P_('SM_Thimble', items, hulls, collision='convex', notes='dimpled steel, open at the bottom, hollow collision of convex wall pieces; lay it on its side for the ball to enter')

def paper_boat():
    r = rng('boat'); items = []
    def crumple(P, seed, amp):
        return (fbm(P * .9, seed, 3) - .5) * amp + (fbm(P * 3.5, seed + 1, 3) - .5) * amp * .35 - np.abs(vnoise(P * 1.7, seed + 2) - .5) * amp * .5
    def panel(c00, c10, c01, c11, nu=110, nv=44, th=.035, seed=1, amp=.09, curve=0.0):
        s = np.linspace(0, 1, nu)[:, None, None]; t = np.linspace(0, 1, nv)[None, :, None]
        P = (np.array(c00) * (1 - s) + np.array(c10) * s) * (1 - t) + (np.array(c01) * (1 - s) + np.array(c11) * s) * t
        N = nz(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        e = np.minimum(np.minimum(s[..., 0], 1 - s[..., 0]) * 8, 1) * np.ones((1, nv))
        P = P + N * (crumple(P, seed, amp) * (.25 + .75 * e) + curve * np.sin(np.pi * s[..., 0]) * np.sin(np.pi * t[..., 0]))[..., None]
        sh = thick_shell(P, N, th, 'paper', 'paper', dens_in=1.0)
        tag(sh, 'paper'); items.extend(sh)
        return P
    # keel line and gunwales
    k0, k1 = (-3.6, 0, .02), (3.6, 0, .02)
    for sg in (-1, 1):
        bow, stern, mid = (6.0, 0, 3.0), (-6.0, 0, 3.0), (0, sg * 2.2, 2.35)
        for a0, a1, g0, g1, sd in (((-3.6, sg * .04, .02), (0, sg * .08, .02), stern, mid, 3 + sg), ((0, sg * .08, .02), (3.6, sg * .04, .02), mid, bow, 7 + sg)):
            P = panel(a0, a1, g0, g1, 70, 50, seed=sd, amp=.13, curve=.12 * -sg)
            # the folded brim band along the gunwale
            top, low = P[:, -1], P[:, -11]
            O = np.stack([low + (0, sg * .07, 0), (low + top) / 2 + (0, sg * .08, .0), top + (0, sg * .06, .035)], 1)
            N = np.broadcast_to((0, sg * 1.0, .2), O.shape).copy()
            O = O + (crumple(O, sd + 20, .05))[..., None] * np.array((0, sg, 0))
            sh = thick_shell(O, N, .03, 'brim', 'brim', dens_in=1.0); tag(sh, 'paper'); items.extend(sh)
            items.append(tag(tube(top + (0, sg * .02, .03), .035, kind='fold', nring=70, nseg=8, smooth_path=False), 'paper'))
        items.append(tag(tube([(-6, 0, 3.0), (-3.6, sg * .03, .03), (3.6, sg * .03, .03), (6, 0, 3.0)], .032, kind='fold', nring=90, nseg=8, smooth_path=False), 'paper'))
        # the middle peak
        panel((-3.1, sg * .5, .9), (3.1, sg * .5, .9), (-.02, sg * .06, 5.9), (.02, sg * .06, 5.9), 80, 64, seed=11 + sg, amp=.11, curve=.16 * sg)
        panel((-3.6, sg * .05, .05), (3.6, sg * .05, .05), (-3.1, sg * .5, .9), (3.1, sg * .5, .9), 60, 12, seed=15 + sg, amp=.07)
    for sg in (-1, 1):
        items.append(tag(tube([(sg * 3.1, 0, .9), (0, 0, 5.9)], .045, kind='fold', nring=40, nseg=8, smooth_path=False), 'paper'))
    hulls = []
    for x0, x1 in ((-6, -3), (-3, 0), (0, 3), (3, 6)):
        w = lambda x: 2.2 * (1 - abs(x) / 6)
        hulls.append(np.array([(x, sg * q, z) for x in (x0, x1) for sg in (-1, 1) for q, z in ((.1, max(0, (abs(x) - 3.6) * 1.25)), (w(x) + .05, 3.0 - .65 * (1 - abs(x) / 6)))]))
    hulls.append(np.array([(x, y, z) for x, z in ((-3, 2.5), (3, 2.5), (0, 5.9)) for y in (-.3, .3)]))
    return P_('SM_PaperBoat', items, hulls, collision='convex', notes='folded paper boat 12 m, creased and soft; pivot keel centre; waterline about z = 0.9')

def spectacles():
    r = rng('specs'); items = []
    add = lambda sh, slot='steel': items.append(tag(sh, slot))
    R, cy, cz = 4.45, 5.6, 4.62
    def wire(pts, rad, kind='wire', n=80, nseg=14):
        add(tube(pts, rad if callable(rad) else (lambda q: rad + 0 * q), kind=kind, nring=n, nseg=nseg))
    hulls = []
    for sg in (-1, 1):
        add(ring_tube((0, sg * cy, cz), R, .17, 'rim', 260, 18, axis='x'))
        add(ring_tube((.14, sg * cy, cz), R - .09, .05, 'rim_lip', 260, 8, axis='x'))
        a_ = np.linspace(0, 2 * np.pi, 13)
        for i in range(12):
            hulls.append(np.array([(x, sg * cy + q * np.cos(t), cz + q * np.sin(t)) for x in (-.17, .17) for q in (R - .17, R + .17) for t in (a_[i], a_[i + 1])]))
        end = sg * (cy + R)
        add(ellipsoid((-.1, end + sg * .15, cz + 1.0), (.32, .36, .3), 'hinge', 16, 22))
        for dz in (-.18, .18):
            add(tube([(-.42, end + sg * .25, cz + 1.0 + dz - .13), (-.42, end + sg * .25, cz + 1.0 + dz + .13)], .2, kind='hinge', nring=6, nseg=16, smooth_path=False))
        add(ellipsoid((-.42, end + sg * .25, cz + 1.38), (.22, .22, .09), 'screw', 8, 18))
        add(tube([(-.6, end + sg * .25, cz + 1.46), (-.24, end + sg * .25, cz + 1.46)], .03, kind='screwslot', nring=4, nseg=6, smooth_path=False))
        # temple with its ear hook coming to rest on the ground
        pts = [(-.4, end + sg * .25, cz + 1.0), (-2.5, end + sg * .7, cz + 1.12), (-7.0, end + sg * .9, cz + .55), (-9.6, end + sg * .75, cz - .7), (-10.7, end + sg * .35, 1.6),
               (-11.3, end - sg * .1, .42), (-12.0, end - sg * .45, .22)]
        wire(pts, lambda q: .2 - .075 * np.clip(q * 2, 0, 1) + .06 * smooth(.75, .9, q), 'temple', 200, 16)
        C_ = catmull(pts, 200)
        for i in range(132, 196, 2):                       # wound wire sleeve on the hook
            t = nz(C_[i + 1] - C_[i - 1]); u = nz(np.cross(t, (0, 1.0, 0))); v = np.cross(t, u)
            a_ = np.linspace(0, 2 * np.pi, 20)
            rr_ = .2
            add(tube(C_[i] + (u * np.cos(a_)[:, None] + v * np.sin(a_)[:, None]) * rr_, .04, kind='sleeve', nring=20, nseg=6, smooth_path=False))
        for p0, p1 in zip(pts[:-1], pts[1:]):
            p0, p1 = np.array(p0), np.array(p1)
            hulls.append(np.array([p + d for p in (p0, p1) for d in ((0, .2, 0), (0, -.2, 0), (0, 0, .2), (0, 0, -.2))]))
        # nose pad on its curled arm
        wire([(0, sg * (cy - R + .12), cz - 1.0), (-.6, sg * (cy - R + .5), cz - 1.0), (-1.1, sg * (cy - R + .2), cz - 1.5), (-.95, sg * (cy - R + .35), cz - 2.0)], .07, 'wire', 40, 8)
        add(ellipsoid((-.98, sg * (cy - R + .38), cz - 2.1), (.28, .13, .62), 'pad', 20, 26))
    bx = cy - R + .05
    wire([(0, -bx, cz + 1.6), (.35, -bx * .55, cz + 2.55), (.5, 0, cz + 2.85), (.35, bx * .55, cz + 2.55), (0, bx, cz + 1.6)], .18, 'bridge', 90, 18)
    # lenses: thin domed discs; the +Y one is cracked into shards around a strike point
    def lens(cy_, seed, cracked):
        nr_, na = 46, 200
        rr = np.linspace(0, 1, nr_); a = np.linspace(0, 2 * np.pi, na + 1)
        Y = rr[:, None] * np.cos(a) * (R - .1); Z = rr[:, None] * np.sin(a) * (R - .1)
        dome_ = lambda y, z: .34 * (1 - (y * y + z * z) / (R - .1) ** 2)
        def disc(Yp, Zp, shift, tilt):
            th = .09 + .05 * np.clip((Yp ** 2 + Zp ** 2) / R ** 2, 0, 1)
            F_ = np.stack([dome_(Yp, Zp) + th / 2 + shift + tilt[0] * Yp + tilt[1] * Zp, cy_ + Yp, cz + Zp], -1)
            N = np.broadcast_to((1.0, 0, 0), F_.shape).copy()
            sh = thick_shell(F_, N, th, 'lens', 'lens', dens_in=.5)
            tag(sh, 'glass'); items.extend(sh)
        if not cracked:
            disc(Y, Z, 0, (0, 0)); return
        hit = np.array((1.4, -1.1))
        angs = np.sort(r.uniform(0, 2 * np.pi, 9))
        def rim_dist(th):
            d = np.array((np.cos(th), np.sin(th))); b = hit @ d
            return -b + np.sqrt(b * b - hit @ hit + (R - .1) ** 2)
        def ray(th, q):
            jag = .1 * np.sin(q * 9 + th * 7) * q * (1 - q) * 3 + .06 * np.sin(q * 23 + th * 3) * (1 - q) * q * 2
            return th + jag / np.maximum(q * 3, .4)
        for i in range(len(angs)):
            a0 = angs[i]; a1 = angs[(i + 1) % len(angs)] + (2 * np.pi if i == len(angs) - 1 else 0)
            split = r.uniform(.35, .6)
            for q0, q1 in ((0, split), (split, 1.0)):
                q = np.linspace(q0, q1, 20)[:, None]; v = np.linspace(0, 1, 26)[None, :]
                th = ray(a0, q) * (1 - v) + ray(a1, q) * v
                dist = np.vectorize(rim_dist)(th)
                qq = q * np.ones((1, 26))
                yy = hit[0] + np.cos(th) * dist * qq; zz = hit[1] + np.sin(th) * dist * qq
                # inner breaks run as straight chords, only the rim is round
                wr = smooth(split, 1.0, qq)
                yy = yy * wr + (yy[:, :1] * (1 - v) + yy[:, -1:] * v) * (1 - wr); zz = zz * wr + (zz[:, :1] * (1 - v) + zz[:, -1:] * v) * (1 - wr)
                cyy, czz = yy.mean(), zz.mean()
                yy = cyy + (yy - cyy) * .985; zz = czz + (zz - czz) * .985          # the crack gap
                t_ = r.normal(0, .006 if q0 else .012, 2)
                disc(yy, zz, float(r.normal(0, .012) - t_[0] * cyy - t_[1] * czz), t_)
    lens(-cy, 1, False); lens(cy, 2, True)
    a_ = np.linspace(0, 2 * np.pi, 17)[:-1]
    for sg in (-1, 1):
        hulls.append(np.array([(x, sg * cy + (R - .2) * np.cos(t), cz + (R - .2) * np.sin(t)) for x in (0, .42) for t in a_]))
    V = np.concatenate([i.P.reshape(-1, 3) for i in items]); z0 = V[:, 2].min()
    p = P_('SM_Spectacles', items, hulls, pivot=(-5.9, 0, z0), collision='convex', notes='22 m across, +Y lens cracked (separate shards in one mesh); slots steel + glass; lenses face +X, temples open toward -X')
    return p.localise()

def g_oddments():
    return [candle(), thimble(), paper_boat(), spectacles()]
