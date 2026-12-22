"""Builders shared by plants and animals: blades, hairs, merged small solids."""
import numpy as np
from core import *

def merge(sheets, kind, dens=.5):
    """Concatenate many small equal-row grids into one atlas region, keeping their fields."""
    if not sheets: return []
    m = Sheet(np.concatenate([s.P for s in sheets], axis=1), kind, dens)
    m.wear = np.concatenate([s.wear for s in sheets], axis=1)
    m.cav = np.concatenate([s.cav for s in sheets], axis=1)
    keys = set().union(*[set(s.fields) for s in sheets])
    m.fields = {k: np.concatenate([s.fields.get(k, np.zeros(s.P.shape[:2])) for s in sheets], axis=1) for k in keys}
    m.cuts = []; w = 0
    for i, s in enumerate(sheets):
        m.cuts += [w + c for c in getattr(s, 'cuts', [])]
        w += s.P.shape[1]
        if i < len(sheets) - 1: m.cuts.append(w - 1)
    for a in ('slot', 'phase', 'root', 'rnd', 'dry', 'thk'):
        if hasattr(sheets[0], a): setattr(m, a, getattr(sheets[0], a))
    return [m]

def hairs(roots, dirs, length, r0, r1, kind='hair', bend=None, segs=5, sides=3, d=None, r=None, **fields):
    """Fine tapered bent hairs as one sheet. roots,dirs (n,3); length, r0, r1 scalars or (n,)."""
    roots = np.asarray(roots, float); n = len(roots); dirs = nz(np.asarray(dirs, float))
    L = np.broadcast_to(length, (n,)).astype(float); a = np.broadcast_to(r0, (n,)).astype(float); b = np.broadcast_to(r1, (n,)).astype(float)
    bend = np.zeros((n, 3)) if bend is None else np.broadcast_to(bend, (n, 3)).astype(float)
    s = np.linspace(0, 1, segs)
    h = np.where(np.abs(dirs[:, 2:3]) < .9, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))
    e1 = nz(np.cross(dirs, h)); e2 = np.cross(e1, dirs)
    ang = np.linspace(0, 2 * np.pi, sides + 1)
    ring = e1[:, None, :] * np.cos(ang)[None, :, None] + e2[:, None, :] * np.sin(ang)[None, :, None]     # n,k,3
    c = roots[None, :, :] + dirs[None, :, :] * (L[None, :] * s[:, None])[..., None] + bend[None, :, :] * (L[None, :] * s[:, None] ** 2)[..., None]
    rad = a[None, :] * (1 - s[:, None]) + b[None, :] * s[:, None]
    P = c[:, :, None, :] + ring[None, :, :, :] * rad[:, :, None, None]
    P[:, :, -1] = P[:, :, 0]
    k = sides + 1
    P = P.reshape(segs, n * k, 3)
    f = {key: np.repeat(np.broadcast_to(v, (n,))[None, :], segs, 0).repeat(k, 1) for key, v in fields.items()}
    f['s'] = np.repeat(s[:, None], n * k, 1)
    if d is not None: f['d'] = np.repeat((np.broadcast_to(d, (n,))[None, :] + L[None, :] * s[:, None]), k, 1)
    sh = Sheet(P, kind, .12, **f)
    sh.cuts = [(i + 1) * k - 1 for i in range(n - 1)]
    return sh

def path_of(base, T, length, n, droop=0.0, up=(0, 0, 1), side=0.0, lift=0.0):
    """Midline walked from base: droop bends to gravity (rad/m), lift curls toward `up` (rad/m)."""
    T = nz(np.asarray(T, float)); up = np.asarray(up, float)
    N = up - T * np.dot(up, T)
    if np.linalg.norm(N) < 1e-4: N = np.array((1.0, 0, 0)) - T * T[0]
    N = nz(N)
    ds = length / (n - 1); p = np.array(base, float)
    P, Ts, Ns = [], [], []
    for i in range(n):
        P.append(p.copy()); Ts.append(T.copy()); Ns.append(N.copy())
        S = np.cross(N, T)
        T2 = nz(T + np.array((0, 0, -droop * ds)) + N * lift * ds + S * side * ds)
        N = nz(N - T2 * np.dot(N, T2)); T = T2
        p = p + T * ds
    return np.array(P), np.array(Ts), np.array(Ns)

def blade(base, T, L, prof, rows=48, cols=25, droop=0.0, lift=0.0, up=(0, 0, 1), side=0.0, cup=0.0, fold=0.0,
          wave=0.0, wavef=4.0, teeth=None, quilt=0.0, nveins=6, rib=0.0, th=.02, ribth=.02, d0=0.0, kinds=('top', 'bot'),
          slot='flora_mint', phase=0.0, rnd=.5, dry=0.0, root=None, seed=0, edge_out=None, jitter=0.0, **extra):
    """A leaf, petal or sepal with real thickness. prof(t) -> half width in units of L.
    Returns sheets; if edge_out is a list the margin (points, outward dirs, d) is appended."""
    P, Ts, Ns = path_of(base, T, L, rows, droop, up, side, lift)
    t = np.linspace(0, 1, rows)
    u = np.linspace(-1, 1, cols); u = np.sign(u) * np.abs(u) ** .85
    w = np.asarray(prof(t), float) * L
    tt = t[:, None] * np.ones(cols); uu = np.ones(rows)[:, None] * u
    W = np.repeat(w[:, None], cols, 1)
    if teeth:
        nt, amp = teeth
        saw = ((tt * nt + (uu > 0) * .37) % 1.0) ** 1.5 - .45
        W = W * (1 + amp * saw * np.abs(uu) ** 3 * smooth(.05, .18, tt) * (1 - smooth(.9, 1, tt)))
    x = W * uu
    vp = (tt - .42 * np.abs(uu)) * nveins
    cell = np.abs(np.sin(np.pi * vp)) ** .6 * (1 - np.abs(uu) ** 4) * smooth(.04, .16, np.abs(uu)) * smooth(.03, .1, tt)
    z = cup * x * x / (w.max() + 1e-6) + fold * (np.sqrt(x * x + (.04 * L) ** 2) - .04 * L)
    z = z + wave * L * np.abs(uu) ** 3 * np.sin(tt * wavef * 2 * np.pi + seed + np.sign(uu) * 1.9)
    z = z + quilt * L * cell - rib * L * np.exp(-(uu / .07) ** 2) * (1 - tt)
    S = np.cross(Ns, Ts)
    O = P[:, None, :] + S[:, None, :] * x[..., None] + Ns[:, None, :] * z[..., None]
    if jitter:
        O = O + Ns[:, None, :] * ((fbm(O * (3.0 / max(L, .2)), seed, 3) - .5) * jitter * L)[..., None]
    nrm = np.cross(np.gradient(O, axis=0), np.gradient(O, axis=1))
    ln = np.linalg.norm(nrm, axis=-1, keepdims=True)
    nrm = np.where(ln > 1e-10, nrm / np.maximum(ln, 1e-12), Ns[:, None, :])
    if np.sum(nrm * Ns[:, None, :]) < 0: nrm = -nrm
    mid = np.exp(-(uu / .09) ** 2) * (1 - .7 * tt)
    thick = th * (1 - .55 * uu ** 2) * (1 - .4 * tt) + ribth * mid
    sh = thick_shell(O, nrm, thick, kinds[0], kinds[1], dens_in=.6, u=uu, t=tt, d=d0 + tt * L, thk=np.clip(mid, 0, 1),
                     **{k: v for k, v in extra.items()})
    tag(sh, slot, phase=phase, rnd=rnd, dry=dry, root=np.asarray(base if root is None else root, float))
    if edge_out is not None:
        for j, sg in ((0, -1), (cols - 1, 1)):
            edge_out.append((O[2:-2, j] - nrm[2:-2, j] * thick[2:-2, j, None] * .5, nz(S[2:-2] * sg + Ts[2:-2] * .45), d0 + t[2:-2] * L, nrm[2:-2, j]))
    return sh

def stem(path, r0, r1, kind='stem', nring=40, nseg=12, d0=0.0, square=0.0, ridges=0, slot='flora_mint', phase=0.0, rnd=.5,
         dry=0.0, root=None, thk=.8, wob=0.0, **fields):
    path = np.asarray(path, float)
    L = float(np.linalg.norm(np.diff(catmull(path, 60), axis=0), axis=1).sum())
    def disp(P, s, a):
        r = r0 + (r1 - r0) * s
        out = 0 * s
        if square:
            out = out + r * square * ((np.abs(np.cos(a)) ** 5 + np.abs(np.sin(a)) ** 5) ** (-.2) - 1.08)
        if ridges:
            out = out + r * .06 * np.cos(a * ridges)
        if wob:
            out = out + r * wob * (fbm(P * 4.0, 5, 3) - .5)
        return out
    s01 = np.linspace(0, 1, nring)
    sh = tube(path, lambda s: r0 + (r1 - r0) * s, kind=kind, nring=nring, nseg=nseg, disp=disp, d=(d0 + s01 * L)[:, None] * np.ones(nseg + 1), **fields)
    return tag(sh, slot, phase=phase, rnd=rnd, dry=dry, thk=thk, root=np.asarray(path[0] if root is None else root, float))

def hairy_path(path, radius, n, length, hr, r, slot, d0=0.0, lean=.35, kind='hair', **att):
    """n hairs round a stem that follows `path` (dense points); radius scalar or (r0,r1)."""
    C = catmull(path, 80); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    s = r.random(n) * arc[-1]
    p = np.stack([np.interp(s, arc, C[:, k]) for k in range(3)], 1)
    t = nz(np.stack([np.interp(s, arc, np.gradient(C[:, k])) for k in range(3)], 1))
    o = r.normal(0, 1, (n, 3)); o = nz(o - t * np.sum(o * t, 1, keepdims=True))
    r0, r1 = (radius if isinstance(radius, tuple) else (radius, radius))
    rad = r0 + (r1 - r0) * s / arc[-1]
    L = length * r.uniform(.5, 1.4, n)
    h = hairs(p + o * (rad * .9)[:, None], o + t * lean + r.normal(0, .2, (n, 3)), L, hr, hr * .25, kind=kind,
              bend=(t * .25 + r.normal(0, .15, (n, 3))), segs=4, d=d0 + s)
    return tag(h, slot, thk=.6, **att)

def revolve(zs, rs, nv=64, kind='x', wob=0.0, seed=0, **fields):
    """Surface of revolution from a dense profile (z, r) running bottom to top."""
    a = np.linspace(0, 2 * np.pi, nv + 1)
    P = np.stack([np.asarray(rs)[:, None] * np.cos(a), np.asarray(rs)[:, None] * np.sin(a), np.asarray(zs)[:, None] * np.ones(nv + 1)], -1)
    if wob:
        k = 1 + (fbm(P * 1.6, seed, 3) - .5) * wob
        P[..., 0] *= k; P[..., 1] *= k
    P[:, -1] = P[:, 0]
    return Sheet(P, kind, **fields)

def dome(centre, radius, axis, kind, nu=8, nv=10, **fields):
    """Small ellipsoid with local x along `axis`."""
    x = nz(np.asarray(axis, float)); h = np.array((0.0, 0, 1)) if abs(x[2]) < .9 else np.array((0.0, 1, 0))
    y = nz(np.cross(h, x)); z = np.cross(x, y)
    return ellipsoid(centre, radius, kind, nu, nv, axes=np.stack([x, y, z]), **fields)
