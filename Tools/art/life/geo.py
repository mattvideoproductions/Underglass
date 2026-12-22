"""Numpy geometry for the creatures lane. Every surface is a parametric grid ("Sheet"),
so textures can be painted straight from the 3D position behind each texel.
Units: game metres, +X forward, +Y left, Z up."""
import math, zlib
import numpy as np

def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def nz(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def rng(name):
    return np.random.default_rng(zlib.crc32(name.encode()))

# ---------------------------------------------------------------- noise
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 2147483647 + seed * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
    h = h ^ (h >> 16)
    return (h & 0xffffff).astype(np.float64) / 0xffffff

def vnoise(p, seed=0):
    """Value noise 0..1 at points (...,3)."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out

def fbm(p, seed=0, octaves=3, gain=0.55):
    s, a, tot = 0, 1.0, 0
    for o in range(octaves):
        s = s + a * vnoise(np.asarray(p) * (2.03 ** o) + o * 17.7, seed + o)
        tot += a
        a *= gain
    return s / tot

def worley(p, seed=0, jitter=0.9):
    """(F1, F2, cell random) for cell size 1."""
    p = np.asarray(p, float)
    shape = p.shape[:-1]
    q = p.reshape(-1, 3)
    n = len(q)
    f1 = np.full(n, 9.0); f2 = np.full(n, 9.0); cid = np.zeros(n)
    base = np.floor(q).astype(np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + (dx, dy, dz)
                ix, iy, iz = c[:, 0], c[:, 1], c[:, 2]
                d2 = 0
                for k, s in enumerate((seed, seed + 1, seed + 2)):
                    d = c[:, k] + 0.5 + (_hash(ix, iy, iz, s) - 0.5) * jitter - q[:, k]
                    d2 = d2 + d * d
                d = np.sqrt(d2)
                near = d < f1
                f2 = np.where(near, f1, np.minimum(f2, d))
                cid = np.where(near, _hash(ix, iy, iz, seed + 3), cid)
                f1 = np.where(near, d, f1)
    return f1.reshape(shape), f2.reshape(shape), cid.reshape(shape)

# ---------------------------------------------------------------- curves
def catmull(pts, n):
    """Centripetal-ish Catmull-Rom through pts, resampled evenly to n points."""
    P = np.asarray(pts, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    dense = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1:i + 3]
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        dense.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    dense = np.vstack(dense + [P[-1:]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))])
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, dense[:, k]) for k in range(dense.shape[1])], 1)

def curve1(keys, x):
    """Smooth 1D interpolation through (x,y) keys."""
    k = np.asarray(keys, float)
    xs, ys = k[:, 0], k[:, 1]
    m = np.gradient(ys, xs) if len(xs) > 2 else np.full(len(xs), (ys[-1] - ys[0]) / (xs[-1] - xs[0]))
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x, side='right') - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h * m[i + 1]

# ---------------------------------------------------------------- sheets
class Sheet:
    def __init__(me, P, kind, dens=1.0, wear=None, cav=None, **fields):
        me.P = np.asarray(P, float)
        me.kind, me.dens = kind, dens
        sh = me.P.shape[:2]
        me.wear = np.zeros(sh) if wear is None else np.broadcast_to(wear, sh).astype(float).copy()
        me.cav = np.zeros(sh) if cav is None else np.broadcast_to(cav, sh).astype(float).copy()
        me.fields = {k: np.broadcast_to(v, sh).astype(float).copy() for k, v in fields.items()}

    def normals(s):
        du = np.gradient(s.P, axis=0); dv = np.gradient(s.P, axis=1)
        n = np.cross(du, dv)
        L = np.linalg.norm(n, axis=-1, keepdims=True)
        n = n / np.maximum(L, 1e-14)
        # degenerate rows (poles): borrow the neighbouring row
        for i, j in ((0, 1), (-1, -2)):
            bad = L[i, :, 0] < 1e-10
            n[i][bad] = n[j][bad]
        return n

    def outward(s, ref):
        """Normals oriented away from ref (point or array of points)."""
        n = s.normals()
        if np.sum(n * (s.P - ref)) < 0:
            n = -n
        return n

    def size(s):
        lu = np.linalg.norm(np.diff(s.P, axis=0), axis=-1).sum(0)
        steps = np.linalg.norm(np.diff(s.P, axis=1), axis=-1)
        if getattr(s, 'cuts', None):            # hairs side by side: one hair's width is enough texture for all
            steps[:, s.cuts] = 0
            return float(np.percentile(lu, 75)), float(min(steps.sum(1).mean(), 1.0))
        lv = steps.sum(1)
        return float(np.percentile(lu, 75)), float(np.percentile(lv, 75))

def thick_shell(O, N, thick, kind, kind_in, dens_in=0.3, wear=None, cav=None, **fields):
    """Outer grid O with outward normals N -> [outer, inner, rounded rim] sheets, watertight."""
    nu, nv = O.shape[:2]
    th = np.broadcast_to(thick, (nu, nv))[..., None]
    I = O - N * th
    sh = [Sheet(O, kind, 1.0, wear, cav, **fields), Sheet(I, kind_in, dens_in, None, 0.45, **fields)]
    loop = [(i, 0) for i in range(nu)] + [(nu - 1, j) for j in range(1, nv)] + [(i, nv - 1) for i in range(nu - 2, -1, -1)] + [(0, j) for j in range(nv - 2, -1, -1)]
    li = np.array(loop)
    Ob, Ib = O[li[:, 0], li[:, 1]], I[li[:, 0], li[:, 1]]
    # outward in the surface plane: from the neighbour one step inside
    ci = np.stack([np.clip(li[:, 0], 1, nu - 2), np.clip(li[:, 1], 1, nv - 2)], 1)
    out = nz(Ob - O[ci[:, 0], ci[:, 1]])
    t = th[li[:, 0], li[:, 1]]
    mid = (Ob + Ib) / 2 + out * t * 0.55
    R = np.stack([Ob, mid, Ib], 0)
    f = {k: np.broadcast_to(v, (nu, nv))[li[:, 0], li[:, 1]] for k, v in fields.items()}
    sh.append(Sheet(R, kind, 0.6, 0.9, 0.0, **{k: np.broadcast_to(v, R.shape[:2]) for k, v in f.items()}))
    return sh

def tube(path, ra, rb=None, kind='x', nring=48, nseg=20, up=(0, 0, 1), dens=1.0, disp=None, smooth_path=True, wear=None, cav=None, **fields):
    """Swept ellipse. ra = radius along the 'side' axis, rb along 'up' axis; callables of s in 0..1.
    Radii that reach 0 at the ends close the tube."""
    path = np.asarray(path, float)
    C = catmull(path, nring) if smooth_path else np.stack([np.interp(np.linspace(0, 1, nring), np.linspace(0, 1, len(path)), path[:, k]) for k in range(3)], 1)
    s = np.linspace(0, 1, nring)
    T = nz(np.gradient(C, axis=0))
    U = np.zeros_like(C)
    u = np.asarray(up, float)
    for i in range(nring):
        u = u - T[i] * np.dot(u, T[i])
        if np.linalg.norm(u) < 1e-6:
            u = np.array((0.0, 1.0, 0.0)) - T[i] * T[i][1]
        u = u / np.linalg.norm(u)
        U[i] = u
    S = np.cross(T, U)
    a = np.asarray(ra(s) if callable(ra) else np.full(nring, ra), float)
    b = a if rb is None else np.asarray(rb(s) if callable(rb) else np.full(nring, rb), float)
    ang = np.linspace(0, 2 * math.pi, nseg + 1)
    ca, sa = np.cos(ang), np.sin(ang)
    P = C[:, None, :] + S[:, None, :] * (a[:, None] * ca)[..., None] + U[:, None, :] * (b[:, None] * sa)[..., None]
    if disp is not None:
        Nn = nz(S[:, None, :] * (ca / 1.0)[None, :, None] + U[:, None, :] * sa[None, :, None])
        d = disp(P, s[:, None] * np.ones(nseg + 1), np.ones(nring)[:, None] * ang)
        P = P + Nn * (d * np.minimum(1, a / 0.012)[:, None])[..., None]
    P[:, -1] = P[:, 0]
    sv = s[:, None] * np.ones(nseg + 1)
    return Sheet(P, kind, dens, wear, cav, s=sv, **fields)

def capr(keys, cap0=0.04, cap1=0.04):
    """Radius profile from keys with rounded end caps of the given fraction of length."""
    def f(s):
        r = curve1(keys, s)
        e = np.ones_like(s)
        if cap0:
            e *= np.sqrt(np.clip(1 - (1 - np.clip(s / cap0, 0, 1)) ** 2, 0, 1))
        if cap1:
            e *= np.sqrt(np.clip(1 - (1 - np.clip((1 - s) / cap1, 0, 1)) ** 2, 0, 1))
        return np.maximum(r * e, 0)
    return f

def samples_capped(n, c=0.08):
    """0..1 with points bunched at both ends (for domes)."""
    t = np.linspace(0, 1, n)
    return (1 - np.cos(t * math.pi)) / 2 * (1 - c) + t * c

def ellipsoid(c, r, kind, nu=24, nv=32, axes=None, dens=1.0, disp=None, wear=None, cav=None, **fields):
    th = np.linspace(0, math.pi, nu)
    ph = np.linspace(0, 2 * math.pi, nv + 1)
    st = np.sin(th); st[0] = st[-1] = 0
    d = np.stack([np.cos(th)[:, None] * np.ones(nv + 1), st[:, None] * np.cos(ph), st[:, None] * np.sin(ph)], -1)
    A = np.eye(3) if axes is None else np.asarray(axes, float)   # rows = local axes
    P = (d * np.asarray(r, float)) @ A + np.asarray(c, float)
    if disp is not None:
        P = P + nz(d @ A) * disp(P)[..., None]
    P[:, -1] = P[:, 0]
    return Sheet(P, kind, dens, wear, cav, **fields)

def bumps(P, centres, radius, height, power=1.3):
    """Sum of domes at centres: returns (displacement, groove mask at their feet)."""
    q = P.reshape(-1, 3)
    d = np.zeros(len(q)); foot = np.zeros(len(q))
    for c, r, h in zip(centres, radius, height):
        near = np.where(np.all(np.abs(q - c) < r * 1.7, axis=1))[0]
        if not len(near):
            continue
        t = np.linalg.norm(q[near] - c, axis=1) / r
        d[near] = np.maximum(d[near], h * np.clip(1 - t * t, 0, 1) ** power)
        foot[near] = np.maximum(foot[near], np.exp(-((t - 1.15) / 0.25) ** 2))
    foot = np.where(d > height.min() * 0.15 if len(height) else d > 0, 0, foot)
    return d.reshape(P.shape[:-1]), foot.reshape(P.shape[:-1])

def bristles(sheet, n, length, radius, r, kind, lean=None, lift=0.55, mask=None, segs=4):
    """Hairs rooted on random points of a sheet, pointing out and leaning along `lean`."""
    N = sheet.normals()
    P = sheet.P
    c = P.mean(axis=1, keepdims=True)
    if np.sum(N * (P - c)) < 0:
        N = -N
    nu, nv = P.shape[:2]
    out = []
    tries = 0
    while len(out) < n and tries < n * 20:
        tries += 1
        i = int(r.integers(1, nu - 1)); j = int(r.integers(0, nv - 1))
        if mask is not None and not mask(P[i, j], N[i, j]):
            continue
        a = P[i, j]
        lv = np.asarray(lean if lean is not None else (P[min(i + 2, nu - 1), j] - P[max(i - 2, 0), j]), float)
        d = nz(N[i, j] * lift + nz(lv) * (1 - lift) + r.normal(0, 0.14, 3))
        L = length * r.uniform(0.6, 1.3)
        mid = a + d * L * 0.55 + nz(lv) * L * 0.04
        tip = a + d * L + nz(lv) * L * 0.2
        rr = radius * r.uniform(0.8, 1.2)
        out.append(tube([a - d * rr, mid, tip], lambda s, rr=rr: rr * (1 - s ** 1.5), kind=kind, nring=segs, nseg=4, dens=0.15, smooth_path=False))
    return out

def merge_grids(sheets, kind, dens):
    """Stack many equal-shaped small sheets into one texture region (hairs, spines)."""
    if not sheets:
        return []
    P = np.concatenate([s.P for s in sheets], axis=1)
    m = Sheet(P, kind, dens)
    m.cuts = []
    w = 0
    for s in sheets[:-1]:
        w += s.P.shape[1]
        m.cuts.append(w - 1)            # no faces bridging two hairs
    return [m]

class Part:
    def __init__(s, name, sheets, hulls, notes='', pivot=(0, 0, 0)):
        s.name, s.sheets, s.hulls, s.notes = name, sheets, hulls, notes
        s.pivot = np.asarray(pivot, float)

    def localise(s):
        """Move geometry so the pivot (joint) is the origin."""
        for sh in s.sheets:
            sh.P = sh.P - s.pivot
        s.hulls = [h - s.pivot for h in s.hulls]
        return s

def cloud(sheets, sel=None, n=60):
    """Hull point cloud: extreme points of the sheets' vertices in n directions."""
    V = np.concatenate([s.P.reshape(-1, 3) for s in sheets])
    if sel is not None:
        V = V[sel(V)]
    i = np.arange(n)
    z = 1 - 2 * (i + 0.5) / n
    phi = i * 2.399963
    D = np.stack([np.sqrt(1 - z * z) * np.cos(phi), np.sqrt(1 - z * z) * np.sin(phi), z], 1)
    idx = np.unique(np.argmax(V @ D.T, axis=0))
    return V[idx]
