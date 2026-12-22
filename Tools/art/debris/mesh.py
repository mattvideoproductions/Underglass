"""Numpy mesh builder for the flora: blades with a modelled underside, tubes, bend data."""
import numpy as np
import species as SP

UP = np.array([0.0, 0.0, 1.0])

def nz(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def rot(v, axis, ang):
    a = nz(axis)
    return v * np.cos(ang) + np.cross(a, v) * np.sin(ang) + a * np.sum(a * v, -1, keepdims=True) * (1 - np.cos(ang))

def heading(az, el):
    az, el = np.radians(az), np.radians(el)
    return np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])

def up_for(T, hint=UP):
    N = hint - T * np.dot(hint, T)
    if np.linalg.norm(N) < 1e-4:
        N = np.array([1.0, 0, 0]) - T * T[0]
    return nz(N)

_H = np.random.default_rng(5).random((32, 32, 32))
def noise(p, scale=1.0, off=0):
    """3D value noise 0..1."""
    q = np.asarray(p, float) * scale + off * 7.31 + 11.7
    i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _H[(i[..., 0] + dx) % 32, (i[..., 1] + dy) % 32, (i[..., 2] + dz) % 32]
    return out

def curve(base, T, N, length, n=40, droop=0.0, curl=0.0, wig=0.0, seed=0, side=0.0):
    """Walk a midline. droop: gravity (rad/m), curl: bend toward N (rad/m), side: bend sideways."""
    s = np.linspace(0, length, n); ds = s[1] - s[0]
    P = np.zeros((n, 3)); Ts = np.zeros((n, 3)); Ns = np.zeros((n, 3))
    p = np.array(base, float); T = nz(T); N = up_for(T, N)
    r = np.random.default_rng(seed)
    jit = r.normal(0, 1, (n, 3))
    for i in range(n):
        P[i], Ts[i], Ns[i] = p, T, N
        S = nz(np.cross(T, N))
        if curl: T = rot(T, S, curl * ds); N = rot(N, S, curl * ds)
        if side: T = rot(T, N, side * ds)
        T = nz(T - UP * droop * ds + jit[i] * wig * np.sqrt(ds))
        N = up_for(T, N)
        p = p + T * ds
    return s, P, Ts, Ns

def sample(c, y):
    """Interpolate a curve at arc positions y (any shape); extrapolates linearly at both ends."""
    s, P, T, N = c
    y = np.asarray(y, float)
    f = lambda A: np.stack([np.interp(y, s, A[:, k]) for k in range(3)], -1)
    p, t, n = f(P), nz(f(T)), nz(f(N))
    p = p + t * (np.minimum(y - s[0], 0) + np.maximum(y - s[-1], 0))[..., None]
    n = nz(n - t * np.sum(n * t, -1, keepdims=True))
    return p, t, n

def compact(m):
    """Remove vertices no face uses (left behind where holes cut faces away)."""
    used = np.zeros(m.n, bool)
    for f in m.F: used[list(f)] = True
    if used.all(): return
    new = np.cumsum(used) - 1
    for k in ('P', 'd', 'phase', 'root', 'R', 'B', 'A', 'cav'):
        setattr(m, k, [np.concatenate(getattr(m, k))[used]])
    m.F = [tuple(int(new[i]) for i in f) for f in m.F]
    m.sharp = {(int(new[a]), int(new[b])) for a, b in m.sharp if used[a] and used[b]}
    m.n = int(used.sum())

class Mesh:
    def __init__(m, slots):
        m.slots = slots; m.n = 0
        m.P, m.d, m.phase, m.root, m.R, m.B, m.A, m.cav = ([] for _ in range(8))
        m.F, m.UV, m.M = [], [], []
        m.sharp = set(); m.ucx = []

    def verts(m, P, d=0.0, phase=0.0, root=(0, 0, 0), R=1.0, B=0.5, A=0.0, cav=0.0):
        P = np.asarray(P, float).reshape(-1, 3); k = len(P); base = m.n
        col = lambda x: np.array(np.broadcast_to(np.asarray(x, float).reshape(-1) if np.ndim(x) else x, (k,)), float)
        m.P.append(P); m.d.append(col(d)); m.phase.append(col(phase))
        m.root.append(np.array(np.broadcast_to(np.asarray(root, float).reshape(-1, 3), (k, 3))))
        m.R.append(col(R)); m.B.append(col(B)); m.A.append(col(A)); m.cav.append(col(cav))
        m.n += k
        return base

    def face(m, idx, uv, mat=0):
        m.F.append(idx); m.UV.append(uv); m.M.append(mat)

    def grid(m, top, bot, uvt, uvb, botcols=None, mask=None, wrap=False, rim=True, mat=0, **att):
        """top/bot: (R,C,3); normal of top = d/dcol x d/drow. bot is the underside surface."""
        R, C = top.shape[:2]
        att = {k: (np.asarray(v) if np.ndim(v) else v) for k, v in att.items()}
        def per(v, cols):
            if np.ndim(v) == 0: return v
            v = np.asarray(v)
            if v.shape[:2] == (R, C): return v[:, cols].reshape((R * len(cols),) + v.shape[2:])
            return v
        allc = list(range(C)); bc = allc if botcols is None else list(botcols)
        a = {k: per(v, allc) for k, v in att.items()}; b = {k: per(v, bc) for k, v in att.items()}
        cav = b.get('cav', 0.0); b['cav'] = np.clip(np.asarray(cav) + 0.28, 0, 1)
        t0 = m.verts(top, **a); b0 = m.verts(bot[:, bc], **b)
        uvt = np.asarray(uvt); uvb = np.asarray(uvb)[:, bc]
        Cb = len(bc); ncol = C if wrap else C - 1; ncb = Cb if wrap else Cb - 1
        ti = lambda r, c: t0 + r * C + c % C
        bi = lambda r, c: b0 + r * Cb + c % Cb
        directed = set(); edges = []
        for r in range(R - 1):
            for c in range(ncol):
                if mask is not None and not mask[r, c]: continue
                c1 = (c + 1) % C
                m.face((ti(r, c), ti(r, c1), ti(r + 1, c1), ti(r + 1, c)), [uvt[r, c], uvt[r, c1], uvt[r + 1, c1], uvt[r + 1, c]], mat)
                q = [(r, c), (r, c1), (r + 1, c1), (r + 1, c)]
                for k in range(4):
                    e = (q[k], q[(k + 1) % 4]); directed.add(e); edges.append(e)
            for c in range(ncb):
                if mask is not None and not mask[r, c]: continue
                c1 = (c + 1) % Cb
                m.face((bi(r, c), bi(r + 1, c), bi(r + 1, c1), bi(r, c1)), [uvb[r, c], uvb[r + 1, c], uvb[r + 1, c1], uvb[r, c1]], mat)
        if not rim: return
        if botcols is None:
            for e in edges:
                if (e[1], e[0]) in directed: continue
                (r0, c0), (r1, c1) = e
                a_, b_ = ti(r0, c0), ti(r1, c1); a2, b2 = bi(r0, c0), bi(r1, c1)
                m.face((a_, a2, b2, b_), [uvt[r0, c0], uvb[r0, c0], uvb[r1, c1], uvt[r1, c1]], mat)
                m.sharp.add((min(a_, b_), max(a_, b_))); m.sharp.add((min(a2, b2), max(a2, b2)))
        else:
            for r in range(R - 1):
                for ct, cb, fwd in ((C - 1, Cb - 1, True), (0, 0, False)):
                    r0, r1 = (r, r + 1) if fwd else (r + 1, r)
                    a_, b_ = ti(r0, ct), ti(r1, ct); a2, b2 = bi(r0, cb), bi(r1, cb)
                    m.face((a_, a2, b2, b_), [uvt[r0, ct], uvb[r0, cb], uvb[r1, cb], uvt[r1, ct]], mat)
                    m.sharp.add((min(a_, b_), max(a_, b_))); m.sharp.add((min(a2, b2), max(a2, b2)))

    def tube(m, pts, radii, sides=8, rect=(0, 0, 1, 1), metric=False, mat=0, cap=(False, True), rmul=None,
             d=0.0, phase=0.0, root=None, R=1.0, B=0.5, A=0.0, cav=0.15, uspan=None):
        pts = np.asarray(pts, float); n = len(pts)
        radii = np.broadcast_to(np.asarray(radii, float), (n,))
        T = nz(np.gradient(pts, axis=0))
        N = np.zeros((n, 3)); N[0] = up_for(T[0])
        for i in range(1, n): N[i] = up_for(T[i], N[i - 1])
        S = np.cross(T, N)
        ang = np.arange(sides) / sides * 2 * np.pi
        ring = np.cos(ang)[None, :, None] * N[:, None, :] + np.sin(ang)[None, :, None] * S[:, None, :]
        rr = radii[:, None] * (1 if rmul is None else rmul)
        P = pts[:, None, :] + ring * np.broadcast_to(rr, (n, sides))[..., None]
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        dd = np.broadcast_to(np.asarray(d, float), (n,)) if np.ndim(d) else d + arc
        rt = pts if root is None else np.broadcast_to(np.asarray(root, float), (n, 3))
        rep = lambda x: np.repeat(np.broadcast_to(np.asarray(x, float), (n,)), sides)
        base = m.verts(P, d=rep(dd), phase=phase, root=np.repeat(rt, sides, axis=0), R=R, B=B, A=A, cav=cav)
        u0, v0, w, h = rect
        if metric:
            U = arc; circ = 2 * np.pi * float(np.mean(radii))
            V = lambda c: c / sides * circ
        else:
            U = u0 + np.clip(arc / (uspan or max(arc[-1], 1e-6)), 0, 1) * w
            V = lambda c: v0 + (1 - abs(2 * c / sides - 1)) * h
        I = lambda r, c: base + r * sides + c % sides
        for r in range(n - 1):
            for c in range(sides):
                m.face((I(r, c), I(r, c + 1), I(r + 1, c + 1), I(r + 1, c)),
                       [(U[r], V(c)), (U[r], V(c + 1)), (U[r + 1], V(c + 1)), (U[r + 1], V(c))], mat)
        for end, on in ((0, cap[0]), (n - 1, cap[1])):
            if not on: continue
            sign = 1 if end else -1
            ci = m.verts(pts[end] + T[end] * sign * radii[end] * 0.55, d=float(np.broadcast_to(dd, (n,))[end]), phase=phase, root=rt[end], R=R, B=B, A=A, cav=cav if np.ndim(cav) == 0 else 0.3)
            for c in range(sides):
                ids = (I(end, c), I(end, c + 1)) if end else (I(end, c + 1), I(end, c))
                u = U[end]; vv = [V(c), V(c + 1)] if end else [V(c + 1), V(c)]
                m.face((ci, ids[0], ids[1]), [(u + radii[end] if metric else u, (V(c) + V(c + 1)) / 2), (u, vv[0]), (u, vv[1])], mat)

    def hull(m, pts, radii, segs, sides=8):
        """Convex collision pieces along a tube."""
        pts = np.asarray(pts); n = len(pts); radii = np.broadcast_to(radii, (n,))
        cut = np.linspace(0, n - 1, segs + 1).astype(int)
        T = nz(np.gradient(pts, axis=0))
        for a, b in zip(cut[:-1], cut[1:]):
            cloud = []
            for i in sorted({a, (2 * a + b) // 3, (a + 2 * b) // 3, b}):
                N = up_for(T[i]); S = np.cross(T[i], N)
                for k in range(sides):
                    t = 2 * np.pi * k / sides
                    cloud.append(pts[i] + (N * np.cos(t) + S * np.sin(t)) * radii[i])
            m.ucx.append(np.array(cloud))

_cache = {}
def _unit(shape, name, rows, cols, variant):
    key = (name, rows, cols, variant)
    if key not in _cache:
        x, y, u, t = shape.grid(rows, cols, variant)
        mid, side = SP.seg_field(x, y, shape.veins)
        _cache[key] = (x, y, u, t, mid, side)
    return _cache[key]

def blade(m, atlas, name, L, rows, cols, base=(0, 0, 0), T=(1, 0, 0), N=(0, 0, 1), variant=0, cells=None,
          droop=0.0, curl=0.0, side_bend=0.0, twist=0.0, cup=0.0, fold=0.0, roll=0.0, wave=(0.0, 5.0, 0.0), relief=(0.012, 0.006), crumple=0.0,
          th=(0.02, 0.01), flute=(0.0, 0.0), edge_thin=0.0, d0=0.0, phase=0.0, root=None, rnd=0.5, dry=0.0, botcols=None, holes=0.0, rim=True, mat=0, place=None, seed=0, cavx=0.0, wscale=1.0):
    """One leaf / petal / pinnule. Geometry comes from species.SHAPES[name]; uv from its atlas cells."""
    shape = SP.SHAPES[name]
    x, y, u, t, mid, side = _unit(shape, name, rows, cols, variant)
    k = variant
    cf, cb = cells if cells else (('f', k), ('b', k))
    rf, rb = SP.ATLAS[atlas][cf], SP.ATLAS[atlas][cb]
    w = shape.xmax / 1.12
    xl = x * wscale
    z = cup * xl * xl / w + fold * (np.sqrt(xl * xl + (0.05 * w) ** 2) - 0.05 * w)
    s = np.clip(np.abs(u), 0, 1)
    z = z + wave[0] * s ** 3 * np.sin(y * wave[1] * 2 * np.pi + wave[2] + np.sign(u) * 1.7)
    if crumple:
        q = np.stack([x, y, np.zeros_like(x)], -1)
        z = z + crumple * ((noise(q, 6, seed) - .5) + 0.5 * (noise(q, 15, seed + 1) - .5))
    z = z + (relief[0] * mid + relief[1] * side) / max(L, 1e-3) * np.ones_like(z)
    if roll:                                              # roll the sides round the midrib
        a = xl * roll
        xl, z = np.sin(a) / roll - z * np.sin(a), (1 - np.cos(a)) / roll + z * np.cos(a)
    if twist:
        a = twist * np.clip(y, 0, 1)
        xl, z = xl * np.cos(a) - z * np.sin(a), xl * np.sin(a) + z * np.cos(a)
    if flute[0]:
        z = z + flute[0] * np.sin(u * np.pi * flute[1] + .6 * np.sin(y * 5)) * np.clip(y * 2.5, 0, 1) * (1 - .4 * np.abs(u)) / max(L, 1e-3)
    X, Y, Z = xl * L, y * L, z * L
    if place is None:
        T = nz(T); N = up_for(T, np.asarray(N, float))
        c = curve(base, T, N, max(shape.ymax, 1.0) * L, 32, droop, curl, side=side_bend)
        p, tt, nn = sample(c, Y)
        ss = np.cross(tt, nn)
        P = p + ss * X[..., None] + nn * Z[..., None]
    else:
        P = place(X, Y, Z)
    nrm = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    ln = np.linalg.norm(nrm, axis=-1)
    bad = ln < 1e-10
    nrm = nrm / np.maximum(ln, 1e-10)[..., None]
    if bad.any(): nrm[bad] = nz(np.asarray(N, float))
    thick = th[1] + (th[0] - th[1]) * np.maximum(mid, 0.5 * side)
    thick = thick * (1 - edge_thin * np.clip(np.abs(u), 0, 1) ** 2.5) * (1 - .5 * edge_thin * np.clip(y, 0, 1) ** 3)
    under = P - nrm * (thick + 0.35 * th[0] * mid)[..., None]          # midrib swells underneath
    uvt = SP.cell_uv(shape, rf, x, y); uvb = SP.cell_uv(shape, rb, x, y)
    mask = None
    if holes:
        q = np.stack([x, y, np.zeros_like(x)], -1)
        h = noise(q, 9, seed + 3) * 0.75 + noise(q, 23, seed + 4) * 0.25 - 0.25 * mid - 0.1 * side
        fc = (h[:-1, :-1] + h[1:, 1:] + h[1:, :-1] + h[:-1, 1:]) / 4
        mask = fc < 1 - holes
    ty = np.clip(y, 0, 1)
    A = np.clip(dry + (variant == 2) * 0.6 * np.clip((ty - 0.75) * 4, 0, 1) + (variant == 3) * 0.45, 0, 1)
    R = np.clip(np.maximum(mid, 0.6 * side), 0, 1)
    rr = np.asarray(base if root is None else root, float)
    m.grid(P, under, uvt, uvb, botcols=botcols, mask=mask, rim=rim, mat=mat,
           d=d0 + np.maximum(Y, 0), phase=phase, root=rr, R=R, B=rnd, A=A, cav=cavx)
    return P
