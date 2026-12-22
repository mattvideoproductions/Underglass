"""C2 soil heaps and pot fills, C3 garden ground and hedge."""
import numpy as np
from core import *
import fspecies as SP

def rotm(r):
    q = r.normal(0, 1, 4); q /= np.linalg.norm(q)
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def clod_variants(r, sub, n, rough, cuts, flat=(1, .85, .7), ridge=0.0, boxy=1.0):
    V0, F = ico(sub)
    out = []
    for k in range(n):
        V = np.sign(V0) * np.abs(V0) ** boxy
        V *= (1 + (fbm(V0 * 1.7 + k * 3.1, 61 + k, 3) - .5) * rough * 2 + (vnoise(V0 * 6 + k, 62) - .5) * rough * .55)[:, None]
        for _ in range(cuts):
            a = nz(r.normal(0, 1, 3)); h = r.uniform(.5, .85)
            d = np.maximum(V @ a - h, 0)
            V -= np.outer(d * .92, a)
        V *= np.array(flat) * r.uniform(.85, 1.15, 3)
        if ridge:
            V *= (1 + ridge * np.sin(V[:, 1] * 19 + vnoise(V0 * 2 + k, 63) * 5) * np.abs(V0[:, 2]))[:, None]
        out.append(V)
    return out, F

def soil_mesh(name, rx, ry, h, counts, seed, mound_pow=1.4, loose=1.0, notes='', grid=(170, 120)):
    r = rng(name)
    def outline(x, y):
        a = np.arctan2(y / ry, x / rx)
        k = 1 + .10 * (fbm(np.stack([np.cos(a) * 2.2 + seed, np.sin(a) * 2.2, np.zeros_like(a)], -1), seed, 3) - .5) * 2 * loose
        return np.sqrt((x / rx) ** 2 + (y / ry) ** 2) / k
    def height(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float)
        q = np.stack([x, y, np.zeros_like(x)], -1)
        e = outline(x, y)
        base = h * np.clip(1 - e ** 2, 0, 1) ** mound_pow
        lumps = (fbm(q * .55, seed + 1, 3) - .5) * min(h * .5, .8) + (fbm(q * 2.1, seed + 2, 3) - .5) * .3 + (vnoise(q * 7, seed + 3) - .5) * .09
        return np.maximum(base + lumps * np.clip((1 - e) * 3, 0, 1), .004)
    nu, nv = grid
    x = np.linspace(-rx * 1.12, rx * 1.12, nu); y = np.linspace(-ry * 1.12, ry * 1.12, nv)
    X, Y = np.meshgrid(x, y, indexing='ij')
    Z = height(X, Y)
    e = outline(X, Y)
    fringe = np.clip((e - .86) / .14, 0, 1)
    Z = np.where(e > .97, -.01, Z * (1 - fringe * .6))
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    idx = np.arange(nu * nv).reshape(nu, nv)
    keep = e < 1.0
    quads = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    k4 = keep[:-1, :-1] & keep[1:, :-1] & keep[1:, 1:] & keep[:-1, 1:]
    F = quads[k4].tolist()
    used = np.unique(np.array(F)); re_ = -np.ones(nu * nv, int); re_[used] = np.arange(len(used))
    F = [[int(re_[i]) for i in f] for f in F]
    items = [Soup(P[used], F, 'soil', cav=.25, moss=(fbm(P[used] * .4, seed + 9) > .68) * .7)]
    area = np.pi * rx * ry
    def scatter(n, rmin, rmax, variants, slot, spread=1.0, lift=.35, power=2.2, loose_frac=.0, flatten=False):
        V_, F_ = variants
        for i in range(n):
            out = r.random() < loose_frac
            a = r.uniform(0, 2 * np.pi)
            rad = r.uniform(.94, 1.0 + .2 * loose) if out else np.sqrt(r.random()) * spread
            px, py = np.cos(a) * rad * rx, np.sin(a) * rad * ry
            s = rmin + (rmax - rmin) * r.random() ** power
            if out: s *= .55
            z = float(height(px, py)) if outline(np.float64(px), np.float64(py)) < .97 else 0.0
            M = rotm(r)
            if flatten:                                   # chips lie nearly flat
                t = r.uniform(0, 2 * np.pi); tilt = r.normal(0, .25)
                M = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(tilt), -np.sin(tilt)], [0, np.sin(tilt), np.cos(tilt)]])
            V = (V_[int(r.integers(len(V_)))] * s) @ M.T
            zmin = V[:, 2].min()
            cz = max(z + s * lift * .5, -zmin - .012) if not out else -zmin - .008
            V = V + (px, py, cz)
            V[:, 2] = np.maximum(V[:, 2], -.015)
            items.append(Soup(V, F_, slot, cav=np.clip(.55 - (V[:, 2] - cz) / max(s, .03) * .5, 0, 1), wear=0,
                              moss=float(r.random() < .05)))
    big = clod_variants(r, 3, 14, .22, 6)
    mid = clod_variants(r, 2, 30, .30, 5)
    sml = clod_variants(r, 1, 30, .32, 3)
    bark = clod_variants(r, 2, 12, .24, 4, flat=(1.0, .46, .2), ridge=.13, boxy=.45)
    per = clod_variants(r, 2, 10, .34, 1, flat=(1, .9, .8))
    nbig, nmid, nsml, nbark, nper = counts
    scatter(nbig, .24, min(.62, h * .4 + .12), big, 'soil', .9, .5)
    scatter(nmid, .10, .26, mid, 'soil', 1.0, .5, loose_frac=.06)
    scatter(nsml, .045, .12, sml, 'soil', 1.02, .6, loose_frac=.16)
    scatter(nbark, .2, .6, bark, 'bark', .95, .7, flatten=True, loose_frac=.05)
    scatter(nper, .07, .19, per, 'stone', .97, 1.1, loose_frac=.05)
    # fine dry roots threading the surface
    for i in range(int(8 + area * .12)):
        a = r.uniform(0, 2 * np.pi); rad = np.sqrt(r.random()) * .9
        p = np.array((np.cos(a) * rad * rx, np.sin(a) * rad * ry))
        d = r.uniform(0, 2 * np.pi); pts = []
        for j in range(6):
            d += r.normal(0, .5); p = p + np.array((np.cos(d), np.sin(d))) * min(rx, ry) * .05
            pts.append((p[0], p[1], float(height(p[0], p[1])) + .05 + r.normal(0, .05)))
        items.append(tag(tube(pts, lambda s: .028 * (1 - s * .8), kind='root', nring=16, nseg=5), 'bark'))
    return P_(name, items, collision='complex', notes=notes)

def g_soil():
    return [soil_mesh('SM_SoilHeap_A', 6.7, 4.6, 2.12, (50, 380, 1550, 70, 90), 3, loose=1.0, notes='potting compost spill; complex collision; pivot bottom centre; slots soil + bark + stone(perlite)'),
            soil_mesh('SM_SoilHeap_B', 3.75, 2.95, .95, (30, 300, 1500, 40, 55), 7, notes='small compost spill; complex collision'),
            soil_mesh('SM_SoilPot', 2.22, 2.22, .42, (6, 190, 1100, 18, 34), 11, mound_pow=.7, loose=.15, grid=(110, 110), notes='fill for SM_PotMedium: origin = disc underside centre, place at pot z = 3.9; complex collision'),
            soil_mesh('SM_SoilPotSmall', 1.33, 1.33, .28, (2, 90, 700, 8, 18), 13, mound_pow=.7, loose=.15, grid=(90, 90), notes='fill for SM_PotSmall: place at pot z = 2.45; complex collision'),
            soil_mesh('SM_SoilPotLarge', 2.96, 2.96, .55, (14, 300, 1500, 28, 55), 17, mound_pow=.7, loose=.15, grid=(130, 130), notes='fill for SM_PotLarge: place at pot z = 5.3; complex collision')]

def spikes(r, n, xy, z0, height, rad):
    """Closed three-sided grass blades, bent once: 9 triangles each."""
    V, F = [], []
    for i in range(n):
        p = np.array((xy[i][0], xy[i][1], z0[i] - .05))
        h = height * r.uniform(.45, 1.25)
        lean = np.array((r.normal(0, .35), r.normal(0, .35), 0)) * h
        a = r.uniform(0, 6.28)
        b = len(V)
        for f, w, off in ((0, 1.0, 0.0), (.6, .65, .3)):
            for k in range(3):
                ang = a + k * 2.094
                V.append(p + lean * off + (0, 0, h * f) + np.array((np.cos(ang), np.sin(ang), 0)) * rad * w * (1.0 if k else .25))
        V.append(p + lean + (0, 0, h * r.uniform(.8, .95)))
        for k in range(3):
            j = (k + 1) % 3
            F += [[b + k, b + j, b + 3 + j, b + 3 + k], [b + 3 + k, b + 3 + j, b + 6]]
    return np.array(V), F

def garden_ground():
    r = rng('garden')
    def height(x, y):
        q = np.stack([x, y, np.zeros_like(x)], -1)
        roll = (fbm(q * .045, 71, 3) - .5) * 4.2 + (fbm(q * .16, 72, 2) - .5) * 1.0
        edge = 1.1 * np.exp(-((y + 20 - (fbm(q * .09, 73) - .5) * 9) / 3.5) ** 2)
        f1 = worley(q * .75, 74)[0]
        cush = np.clip(1 - f1 * 1.35, 0, 1) ** .6 * .42 * smooth(.35, .65, fbm(q * .13, 75))
        fine = (fbm(q * 2.4, 76, 3) - .5) * .28
        border = np.minimum(1, np.minimum(60 - np.abs(x), 30 - np.abs(y)) / 4)
        return np.maximum((roll + edge + cush + fine + 2.1) * np.clip(border, 0, 1), 0)
    nu, nv = 401, 201
    x = np.linspace(-60, 60, nu); y = np.linspace(-30, 30, nv)
    X, Y = np.meshgrid(x, y, indexing='ij')
    Z = height(X, Y)
    P = np.stack([X, Y, Z], -1)
    f1 = worley(np.stack([X, Y, X * 0], -1) * .75, 74)[0]
    sh = tag(Sheet(P, 'ground', cav=np.clip(f1 - .35, 0, 1)), 'moss')
    items = [sh]
    n = 14000
    cl = np.stack([r.uniform(-57, 57, n // 14), r.uniform(-28, 28, n // 14)], 1)
    xy = cl[r.integers(len(cl), size=n)] + r.normal(0, .5, (n, 2))
    V, F = spikes(r, n, xy, height(xy[:, 0], xy[:, 1]), 1.25, .075)
    items.append(Soup(V, F, 'moss', cav=np.clip(.6 - (V[:, 2] - height(V[:, 0], V[:, 1])), 0, 1), moss=0))
    def ao(V):
        h = height(V[:, 0], V[:, 1])
        return np.clip(.15 + .5 * np.clip(1 - (V[:, 2] - h) / .7, 0, 1) * (vnoise(V * .9, 78)), 0, 1)
    return P_('SM_GardenGround', items, collision='complex', recalc=False, ao=ao,
              notes='lawn seen through glass; pivot centre at lowest point; normals authored outward (open surface)')

def leaf_template(variant):
    shape = SP.SHAPES['hosta']
    x, y, U, T = shape.grid(5, 3, 0)
    x = np.array(x, float); y = np.array(y, float)
    x[0, :] = U[0, :] * .05; x[-1, :] = U[-1, :] * .02
    uv = SP.cell_uv(shape, SP.ATLAS['broadleaf'][('f', variant)], x, y)
    z = np.abs(x) * .45 - .18 * y * y
    return np.stack([x, y - .5, z], -1), uv

def hedge():
    r = rng('hedge')
    W, D, H = 60.0, 8.0, 34.0
    def lump(p):
        return (fbm(p * .16, 81, 3) - .5) * 3.0 + (fbm(p * .5, 82, 3) - .5) * 1.4
    faces = [('f', W * H), ('b', W * H * .55), ('t', W * D * 1.5), ('l', D * H), ('r', D * H)]
    total = sum(a for _, a in faces)
    temps = [leaf_template(v) for v in range(4)]
    items = []
    nleaf = 23000
    for kind, a in faces:
        n = int(nleaf * a / total)
        for i in range(n):
            u, v = r.random(), r.random()
            dep = r.random() ** 1.7 * 1.9
            if kind == 'f': p = np.array((u * W - W / 2, -D / 2 + .9 + dep, v * H)); nrm = np.array((0, -1, .25))
            elif kind == 'b': p = np.array((u * W - W / 2, D / 2 - .9 - dep, v * H)); nrm = np.array((0, 1, .25))
            elif kind == 't': p = np.array((u * W - W / 2, (v - .5) * (D - 1.4), H - 1.0 - dep * .6)); nrm = np.array((0, (v - .5) * .9, 1))
            elif kind == 'l': p = np.array((-W / 2 + .9 + dep, (u - .5) * D * .8, v * H)); nrm = np.array((-1, 0, .25))
            else: p = np.array((W / 2 - .9 - dep, (u - .5) * D * .8, v * H)); nrm = np.array((1, 0, .25))
            l = float(lump(p))
            p = p + nz(nrm) * l * .75
            if p[2] < .3: p[2] = .3 + r.random()
            nn = nz(nz(nrm) + r.normal(0, .55, 3))
            al = nz(np.array((r.normal(0, .8), r.normal(0, .8), r.normal(-.7, .7))))
            al = nz(al - nn * np.dot(al, nn))
            ac = np.cross(nn, al)
            L = r.uniform(1.15, 2.05)
            variant = int(r.choice(4, p=[.55, .27, .14, .04]))
            T, uv = temps[variant]
            P = p + L * (T[..., 0:1] * ac * 1.25 + T[..., 1:2] * al + T[..., 2:3] * nn)
            sh = tag(Sheet(P, 'leaf'), 'flora_broadleaf', rnd=r.random(), dry=(variant == 3) * .5, thk=.2)
            sh.uvx = uv
            sh.cav = np.full(P.shape[:2], min(1, dep / 2.4 + max(0, -l) * .2))
            items.append(sh)
    # dark mass inside so no light holes read as a flat card
    ncx, ncz = 90, 52
    for side in (-1, 1):
        x = np.linspace(-W / 2 + 1.6, W / 2 - 1.6, ncx); z = np.linspace(0, H - 2.2, ncz)
        X, Z = np.meshgrid(x, z, indexing='ij')
        P = np.stack([X, np.full_like(X, side * (D / 2 - 2.9)), Z], -1)
        P[..., 1] += side * ((fbm(P * .5, 83, 3) - .5) * 1.8 + (vnoise(P * 1.7, 84) - .5) * .8)
        if side > 0: P = P[::-1]
        sh = tag(Sheet(P, 'core', cav=.9), 'flora_broadleaf', thk=1.0, rnd=.3)
        cell = SP.ATLAS['broadleaf'][('f', 1)]
        sh.uvx = np.stack([cell[0] + cell[2] * (.3 + .4 * np.abs((P[..., 0] * .23) % 2 - 1)),
                           cell[1] + cell[3] * (.25 + .5 * np.abs((P[..., 2] * .19) % 2 - 1))], -1)
        items.append(sh)
    for i in range(26):
        x0 = -W / 2 + 2 + i * (W - 4) / 25 + r.normal(0, .6)
        y0 = r.uniform(-2.6, -1.0)
        pts = [(x0, y0, -.05), (x0 + r.normal(0, .8), y0 + r.normal(0, .5), 4), (x0 + r.normal(0, 1.6), y0 + r.normal(0, 1), 9), (x0 + r.normal(0, 2.4), y0 - 1.2, 14)]
        items.append(tag(tube(pts, lambda s: .42 * (1 - s * .75), kind='trunk', nring=14, nseg=8), 'bark'))
    def ao(V):
        dd = np.minimum(D / 2 - np.abs(V[:, 1]), np.minimum(W / 2 - np.abs(V[:, 0]), H - V[:, 2]))
        return np.clip((dd - .3) / 2.6, 0, .85) + vnoise(V * .8, 85) * .15
    # fit the stated 60 x 8 x 34 box exactly
    A = np.concatenate([s.P.reshape(-1, 3) for s in items])
    lo, hi = np.percentile(A, .0, axis=0), np.percentile(A, 100, axis=0)
    k = np.array((W, D, H)) / (hi - np.array((lo[0], lo[1], 0)))
    off = np.array(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
    for s in items:
        s.P = (s.P - off) * k
        s.P[..., 2] = np.maximum(s.P[..., 2], 0)
    return P_('SM_Hedge', items, collision='complex', recalc=False, ao=ao,
              notes='single-sided leaves on the flora_broadleaf atlas: material must be two-sided; pivot bottom centre; front faces -Y')

def g_garden():
    return [garden_ground(), hedge()]
