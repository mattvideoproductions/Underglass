"""Shared library for the Underglass props lane (Blender 5.2, headless).

Units: 1 Blender unit = 1 game metre = 100 UE cm (33 game cm = 1 real cm). Z up, +X forward.
A Part is one welded piece of geometry with per-face-corner UVs in metres and one surface slot.
Every asset function returns (parts, hulls); export_asset() builds vertex colour, UCX and the FBX.
Everything random is seeded from the asset name, so rerunning rebuilds the same files.
"""
import bpy, bmesh, math, json, os, zlib
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
EXPORT = os.path.join(ROOT, 'Art', 'Export', 'props')
TAU = 2 * math.pi


def seed_of(name):
    return zlib.crc32(name.encode())


class Ctx:
    """Per-asset random state."""
    rng = np.random.default_rng(0)
    seed = 0

    @classmethod
    def start(cls, name):
        cls.seed = seed_of(name) & 0x7fffffff
        cls.rng = np.random.default_rng(cls.seed)


def R():
    return Ctx.rng


def ur(a, b):
    return float(Ctx.rng.uniform(a, b))


# ------------------------------------------------------------------ noise
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.uint32) * np.uint32(374761393)) ^ (iy.astype(np.uint32) * np.uint32(668265263)) \
        ^ (iz.astype(np.uint32) * np.uint32(2147483647)) ^ np.uint32((seed * 1274126177) & 0xffffffff)
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1103515245)
    h = h ^ (h >> np.uint32(16))
    return (h & np.uint32(0xffff)).astype(np.float64) / 65535.0


def vnoise(p, seed=0):
    """Value noise in [-1,1] at points p (N,3)."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    u = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        wx = u[:, 0] if dx else 1 - u[:, 0]
        for dy in (0, 1):
            wy = u[:, 1] if dy else 1 - u[:, 1]
            for dz in (0, 1):
                wz = u[:, 2] if dz else 1 - u[:, 2]
                out = out + wx * wy * wz * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out * 2 - 1


def fbm(p, seed=0, octaves=3):
    a, s, out, tot = 1.0, 1.0, 0.0, 0.0
    for o in range(octaves):
        out = out + a * vnoise(p * s + o * 17.31, seed + o * 101)
        tot += a
        a *= 0.5
        s *= 2.03
    return out / tot


def smooth01(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ Part
class Part:
    def __init__(self, V, F, UV, mat, weld=1e-4):
        self.V = np.asarray(V, float).reshape(-1, 3)
        self.F = [list(map(int, f)) for f in F]
        self.UV = [np.asarray(u, float) for u in UV]
        self.M = mat
        self.tag = float(Ctx.rng.uniform(0.05, 0.95))
        self.dirt = 0.0      # extra G
        if weld:
            self.weld(weld)

    def weld(self, tol=1e-4):
        key = np.round(self.V / tol).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        V = self.V[first]
        F, UV = [], []
        for f, uv in zip(self.F, self.UV):
            g, keep = [], []
            for c, v in enumerate(f):
                w = int(inv[v])
                if w not in g:
                    g.append(w)
                    keep.append(c)
            if len(g) >= 3:
                F.append(g)
                UV.append(uv[keep])
        used = np.zeros(len(V), bool)
        for f in F:
            used[f] = True
        remap = np.cumsum(used) - 1
        self.V = V[used]
        self.F = [[int(remap[i]) for i in f] for f in F]
        self.UV = UV

    # ---- topology helpers
    def tris(self):
        T = []
        for f in self.F:
            for k in range(1, len(f) - 1):
                T.append((f[0], f[k], f[k + 1]))
        return np.array(T, np.int64)

    def edges(self):
        a, b = [], []
        for f in self.F:
            a.extend(f)
            b.extend(f[1:])
            b.append(f[0])
        e = np.sort(np.stack([a, b], 1), axis=1)
        return np.unique(e, axis=0)

    def normals(self):
        T = self.tris()
        p = self.V[T]
        fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        N = np.zeros_like(self.V)
        for k in range(3):
            np.add.at(N, T[:, k], fn)
        return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

    def convexity(self, c0=2.0, c1=12.0, spread=2):
        """0..1 per vertex, 1 on tight convex edges (curvature in 1/m)."""
        N = self.normals()
        E = self.edges()
        d = self.V[E[:, 1]] - self.V[E[:, 0]]
        k = np.einsum('ij,ij->i', N[E[:, 1]] - N[E[:, 0]], d) / np.maximum(np.einsum('ij,ij->i', d, d), 1e-8)
        k = np.clip(k, -60, 60)
        acc = np.zeros(len(self.V))
        cnt = np.zeros(len(self.V))
        for c in (0, 1):
            np.add.at(acc, E[:, c], k)
            np.add.at(cnt, E[:, c], 1)
        cur = acc / np.maximum(cnt, 1)
        conv = smooth01(c0, c1, cur)
        for _ in range(spread):
            nb = conv.copy()
            np.maximum.at(nb, E[:, 0], conv[E[:, 1]] * 0.6)
            np.maximum.at(nb, E[:, 1], conv[E[:, 0]] * 0.6)
            conv = nb
        return conv

    # ---- transforms
    def move(self, x=0, y=0, z=0):
        self.V = self.V + np.array([x, y, z], float)
        return self

    def rot(self, axis, ang, center=(0, 0, 0)):
        Mx = np.array(Matrix.Rotation(ang, 3, axis))
        c = np.array(center, float)
        self.V = (self.V - c) @ Mx.T + c
        return self

    def mat3(self, M):
        self.V = self.V @ np.array(M, float).T
        return self

    def scale(self, sx, sy=None, sz=None):
        sy = sx if sy is None else sy
        sz = sx if sz is None else sz
        self.V = self.V * np.array([sx, sy, sz], float)
        return self

    def copy(self):
        q = Part.__new__(Part)
        q.V = self.V.copy()
        q.F = [list(f) for f in self.F]
        q.UV = [u.copy() for u in self.UV]
        q.M, q.tag, q.dirt = self.M, float(Ctx.rng.uniform(0.05, 0.95)), self.dirt
        return q

    def uvshift(self, du=None, dv=None):
        du = ur(0, 16) if du is None else du
        dv = ur(0, 16) if dv is None else dv
        self.UV = [u + (du, dv) for u in self.UV]
        return self

    # ---- surface irregularity
    def warp(self, amp, freq, seed=1):
        s = Ctx.seed + seed
        p = self.V * freq
        off = np.stack([vnoise(p, s), vnoise(p + 31.7, s + 1), vnoise(p + 77.1, s + 2)], 1)
        self.V = self.V + off * np.array(amp if np.iterable(amp) else (amp, amp, amp))
        return self

    def rough(self, amp, freq, seed=5, octaves=3):
        n = fbm(self.V * freq, Ctx.seed + seed, octaves)
        self.V = self.V + self.normals() * (amp * n)[:, None]
        return self

    def chips(self, depth, freq=2.5, seed=11, cover=0.25, c0=3.0, c1=14.0):
        """Bites out of convex edges, where hits happen. cover ~ fraction of edge affected."""
        conv = self.convexity(c0, c1, spread=2)
        n = fbm(self.V * freq, Ctx.seed + seed, 3)
        thr = np.quantile(n, 1 - cover)
        mask = smooth01(thr, thr + 0.18, n)
        jag = 0.6 + 0.4 * vnoise(self.V * freq * 4.1, Ctx.seed + seed + 3)
        self.V = self.V - self.normals() * (depth * mask * conv * jag)[:, None]
        return self

    def pits(self, depth, freq=3.0, seed=23, cover=0.06):
        n = fbm(self.V * freq, Ctx.seed + seed, 2)
        thr = np.quantile(n, 1 - cover)
        self.V = self.V - self.normals() * (depth * smooth01(thr, thr + 0.12, n))[:, None]
        return self


# ------------------------------------------------------------------ generators
def _axis_coords(h, r, sp, k, extra=()):
    inner = max(h - r, 0.0)
    n = max(1, int(math.ceil(2 * inner / sp)))
    mid = np.linspace(-inner, inner, n + 1)
    ex = [e for e in extra if -inner < e < inner]
    if ex:
        mid = np.concatenate([mid, ex])
    mid = np.unique(np.round(mid, 5))
    ang = np.linspace(0, math.pi / 4, k + 1)[1:]
    hi = inner + r * np.tan(ang)
    return np.concatenate([-hi[::-1], mid, hi])


def rbox(size, mat, r=0.03, sp=0.25, k=3, grain=0, extra=((), (), ()), uvoff=None, center=(0, 0, 0)):
    """Rounded box with its own dense grid on every face; UV U runs along axis `grain`."""
    h = np.array(size, float) / 2
    r = min(r, float(h.min()) * 0.92)
    sp = np.array(sp if np.iterable(sp) else (sp, sp, sp), float)
    C = [_axis_coords(h[a], r, sp[a], k, extra[a]) for a in range(3)]
    inner = h - r
    uvoff = (ur(0, 16), ur(0, 16)) if uvoff is None else uvoff
    Vs, F, UV = [], [], []
    base = 0
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        nb, nc = len(C[b]), len(C[c])
        for sgn in (-1, 1):
            B, Cc = np.meshgrid(C[b], C[c], indexing='ij')
            p = np.zeros((nb, nc, 3))
            p[..., a] = sgn * h[a]
            p[..., b] = B
            p[..., c] = Cc
            p = p.reshape(-1, 3)
            q = np.clip(p, -inner, inner)
            d = p - q
            p2 = q + d / np.linalg.norm(d, axis=1, keepdims=True) * r
            Vs.append(p2)
            if a != grain:
                ua = grain
                va = b if c == grain else c
            else:
                ua, va = b, c
            uvp = np.stack([p[:, ua] + uvoff[0], p[:, va] + uvoff[1] + (a * 3.17 if a != grain else 1.3)], 1)
            for i in range(nb - 1):
                for j in range(nc - 1):
                    q4 = [i * nc + j, (i + 1) * nc + j, (i + 1) * nc + j + 1, i * nc + j + 1]
                    if sgn < 0:
                        q4 = q4[::-1]
                    F.append([base + v for v in q4])
                    UV.append(uvp[q4])
            base += nb * nc
    part = Part(np.concatenate(Vs), F, UV, mat)
    part.move(*center)
    return part


def fillet(prof, rad, k=3):
    """Round the interior corners of an (r,z) polyline."""
    P = [np.array(p, float) for p in prof]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        d = min(rad, la * 0.45, lc * 0.45)
        if d < 1e-4:
            out.append(b)
            continue
        p0 = b + (a - b) / la * d
        p1 = b + (c - b) / lc * d
        for t in np.linspace(0, 1, k + 1):
            out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1)
    out.append(P[-1])
    return out


def resample(prof, sp):
    P = [np.array(p, float) for p in prof]
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a)
        if L < 1e-6:
            continue
        n = max(1, int(math.ceil(L / sp)))
        for t in range(1, n + 1):
            out.append(a + (b - a) * t / n)
    return np.array(out)


def lathe(prof, mat, n=96, sp=0.2, rad=0.03, k=3, closed=False, uvoff=None, do_fillet=True):
    """Spin an (r,z) profile about +Z. Order the profile bottom-centre -> outside -> top -> inside."""
    P = fillet(prof, rad, k) if do_fillet else [np.array(p, float) for p in prof]
    if closed:
        P = list(P) + [P[0]]
    P = resample(P, sp) if sp else np.array(P)
    if closed:
        P = P[:-1]
    uvoff = (ur(0, 16), ur(0, 16)) if uvoff is None else uvoff
    m = len(P)
    seg = m if closed else m - 1
    s = np.zeros(m + 1)
    for j in range(seg):
        s[j + 1] = s[j] + np.linalg.norm(P[(j + 1) % m] - P[j])
    flat = [abs(P[(j + 1) % m][1] - P[j][1]) < 0.6 * abs(P[(j + 1) % m][0] - P[j][0]) for j in range(seg)]
    wr = [(s[j + 1] - s[j]) for j in range(seg) if not flat[j]]
    rr = [(P[j][0] + P[(j + 1) % m][0]) / 2 for j in range(seg) if not flat[j]]
    Rref = float(np.average(rr, weights=wr)) if wr else float(P[:, 0].max())
    th = np.linspace(0, TAU, n + 1)
    ring = []
    V = []
    for j in range(m):
        r, z = P[j]
        if r < 1e-5:
            ring.append([len(V)] * (n + 1))
            V.append((0, 0, z))
        else:
            base = len(V)
            for i in range(n):
                V.append((r * math.cos(th[i]), r * math.sin(th[i]), z))
            ring.append([base + i for i in range(n)] + [base])
    F, UV = [], []
    for j in range(seg):
        j2 = (j + 1) % m
        for i in range(n):
            q = [ring[j][i], ring[j][i + 1], ring[j2][i + 1], ring[j2][i]]
            jj = [j, j, j2, j2]
            ii = [i, i + 1, i + 1, i]
            if flat[j]:
                uv = [(P[a][0] * math.cos(th[b]) + uvoff[0], P[a][0] * math.sin(th[b]) + uvoff[1]) for a, b in zip(jj, ii)]
            else:
                uv = [(th[b] * Rref + uvoff[0], (s[j] if c < 2 else s[j + 1]) + uvoff[1]) for c, b in enumerate(ii)]
            keep = [c for c in range(4) if q[c] not in q[:c]]
            if len(keep) >= 3:
                F.append([q[c] for c in keep])
                UV.append([uv[c] for c in keep])
    return Part(V, F, UV, mat)


def frames(path, up=(0, 0, 1), closed=False):
    """Parallel transport frames (t, n, b) along a path."""
    P = np.asarray(path, float)
    m = len(P)
    T = np.zeros_like(P)
    T[1:-1] = P[2:] - P[:-2]
    T[0] = P[1] - P[0]
    T[-1] = P[-1] - P[-2]
    if closed:
        T[0] = T[-1] = P[1] - P[-2]
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    n = np.array(up, float)
    if abs(np.dot(n, T[0])) > 0.93:
        n = np.array((1.0, 0, 0)) if abs(T[0][0]) < 0.9 else np.array((0, 1.0, 0))
    N = np.zeros_like(P)
    for i in range(m):
        n = n - T[i] * np.dot(n, T[i])
        ln = np.linalg.norm(n)
        if ln < 1e-6:
            n = np.cross(T[i], (0, 0, 1))
            ln = np.linalg.norm(n)
        n = n / ln
        N[i] = n
    B = np.cross(T, N)
    return T, N, B


def circle_cs(nseg):
    a = np.linspace(0, TAU, nseg, endpoint=False)
    return np.stack([np.cos(a), np.sin(a)], 1)


def rect_cs(w, h, r, k=2):
    """Rounded rectangle cross section, width w along n, h along b, counter-clockwise."""
    r = min(r, w / 2 * 0.9, h / 2 * 0.9)
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for t in np.linspace(0, 90, k + 1):
            a = math.radians(a0 + t)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(out)


def resample_path(path, sp):
    P = np.asarray(path, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(1, int(math.ceil(d[-1] / sp)))
    t = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(t, d, P[:, c]) for c in range(3)], 1)


def smooth_path(ctrl, sub=12, closed=False):
    """Catmull-Rom through control points."""
    P = [np.array(p, float) for p in ctrl]
    ext = ([P[-2]] + P + [P[1]]) if closed else ([2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for t in np.linspace(0, 1, sub, endpoint=False):
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return np.array(out)


def sweep(path, radius, mat, nseg=12, cs=None, sp=None, up=(0, 0, 1), cap=True, capr=None, closed=False, uvoff=None, twist=0.0):
    """Sweep a cross section along a path. radius: scalar, or function of t in [0,1]."""
    P = np.asarray(path, float)
    if sp:
        P = resample_path(P, sp)
    T, N, B = frames(P, up, closed)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    L = d[-1]
    if callable(radius):
        rad = np.array([radius(x / L) for x in d])
    else:
        rad = np.full(len(P), float(radius))
    if cs is None:
        cs = circle_cs(nseg)
        unit = True
    else:
        unit = False
        rad = rad if callable(radius) else np.ones(len(P)) * radius
    K = len(cs)
    rings = []  # (center, n, b, scale, u)
    size = float(np.abs(cs).max()) * float(np.max(rad))
    capr = size * 0.6 if capr is None else capr
    if cap and not closed:
        for a in (90, 62, 30):
            a = math.radians(a)
            rings.append((P[0] - T[0] * capr * math.sin(a), N[0], B[0], rad[0] * math.cos(a), -capr * math.sin(a)))
    for i in range(len(P)):
        rings.append((P[i], N[i], B[i], rad[i], d[i]))
    if cap and not closed:
        for a in (30, 62, 90):
            a = math.radians(a)
            rings.append((P[-1] + T[-1] * capr * math.sin(a), N[-1], B[-1], rad[-1] * math.cos(a), L + capr * math.sin(a)))
    per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[cs, cs[:1]], axis=0), axis=1))]
    meanr = float(np.mean(rad))
    uvoff = (ur(0, 16), ur(0, 16)) if uvoff is None else uvoff
    V, idx = [], []
    for c, n, b, s, u in rings:
        if abs(s) < 1e-6:
            idx.append([len(V)] * (K + 1))
            V.append(c)
        else:
            base = len(V)
            tw = twist * u
            ct, st = math.cos(tw), math.sin(tw)
            for x, y in cs:
                xx, yy = x * ct - y * st, x * st + y * ct
                V.append(c + (n * xx + b * yy) * s)
            idx.append([base + k for k in range(K)] + [base])
    F, UV = [], []
    nr = len(rings) - 1
    for i in range(nr):
        for k in range(K):
            q = [idx[i][k], idx[i][k + 1], idx[i + 1][k + 1], idx[i + 1][k]]
            u0, u1 = rings[i][4] + uvoff[0], rings[i + 1][4] + uvoff[0]
            v0, v1 = per[k] * meanr + uvoff[1], per[k + 1] * meanr + uvoff[1]
            uv = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
            keep = [c for c in range(4) if q[c] not in q[:c]]
            if len(keep) >= 3:
                F.append([q[c] for c in keep])
                UV.append([uv[c] for c in keep])
    return Part(V, F, UV, mat)


def path_lathe(path, prof, mat, nseg=48, up=(0, 0, 1), sp=0.2, uvoff=None, lip=0.04):
    """Hollow tube along a path. prof(s) -> (r_inner, r_outer); closed wall loop with rounded lips."""
    P = resample_path(path, sp)
    T, N, B = frames(P, up)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    L = d[-1]

    def at(s):
        sc = min(max(s, 0), L)
        p = np.array([np.interp(sc, d, P[:, c]) for c in range(3)])
        i = int(np.argmin(np.abs(d - sc)))
        return p + T[i] * (s - sc), N[i], B[i]

    loop = []  # (s, r)
    ri0, ro0 = prof(0)
    ri1, ro1 = prof(L)
    for s in d:  # outer, s increasing
        if lip < s < L - lip:
            loop.append((s, prof(s)[1]))
    loop += [(L - lip, ro1), (L - lip * 0.3, ro1 - lip * 0.3), (L, ro1 - lip), (L, ri1 + lip), (L - lip * 0.3, ri1 + lip * 0.3), (L - lip, ri1)]
    for s in d[::-1]:
        if lip < s < L - lip:
            loop.append((s, prof(s)[0]))
    loop += [(lip, ri0), (lip * 0.3, ri0 + lip * 0.3), (0, ri0 + lip), (0, ro0 - lip), (lip * 0.3, ro0 - lip * 0.3), (lip, ro0)]
    m = len(loop)
    arc = np.zeros(m + 1)
    for j in range(m):
        a, b = loop[j], loop[(j + 1) % m]
        arc[j + 1] = arc[j] + math.hypot(b[0] - a[0], b[1] - a[1])
    th = np.linspace(0, TAU, nseg + 1)
    uvoff = (ur(0, 16), ur(0, 16)) if uvoff is None else uvoff
    V, idx = [], []
    for s, r in loop:
        p, n, b = at(s)
        base = len(V)
        for i in range(nseg):
            V.append(p + (n * math.cos(th[i]) + b * math.sin(th[i])) * r)
        idx.append([base + i for i in range(nseg)] + [base])
    Rm = (ri0 + ro0) / 2
    F, UV = [], []
    for j in range(m):
        j2 = (j + 1) % m
        for i in range(nseg):
            F.append([idx[j][i], idx[j][i + 1], idx[j2][i + 1], idx[j2][i]])
            u0, u1 = arc[j] + uvoff[0], arc[j + 1] + uvoff[0]
            v0, v1 = th[i] * Rm + uvoff[1], th[i + 1] * Rm + uvoff[1]
            UV.append([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
    return Part(V, F, UV, mat)


def sheet(M, thick, mat, rim=3, uvoff=None, ofac=1.0):  # ofac: how far the edge bulges
    """Thick shell from a mid-surface grid M (ns,nt,3). thick scalar or (ns,nt). Outward = ds x dt."""
    M = np.asarray(M, float)
    ns, nt = M.shape[:2]
    H = np.broadcast_to(np.asarray(thick, float), (ns, nt))
    ds = np.gradient(M, axis=0)
    dt = np.gradient(M, axis=1)
    N = np.cross(ds, dt)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    top = M + N * H[..., None] / 2
    bot = M - N * H[..., None] / 2
    ls = np.zeros((ns, nt))
    ls[1:] = np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=2), axis=0)
    ls = ls - ls.mean(axis=0, keepdims=True) + ls[-1].mean() / 2
    lt = np.zeros((ns, nt))
    lt[:, 1:] = np.cumsum(np.linalg.norm(np.diff(M, axis=1), axis=2), axis=1)
    lt = lt - lt.mean(axis=1, keepdims=True) + lt[:, -1].mean() / 2
    uvoff = (ur(0, 16), ur(0, 16)) if uvoff is None else uvoff
    uvg = np.stack([ls + uvoff[0], lt + uvoff[1]], 2)
    V = list(top.reshape(-1, 3)) + list(bot.reshape(-1, 3))
    off = ns * nt
    F, UV = [], []
    for i in range(ns - 1):
        for j in range(nt - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            F.append([a * nt + b for a, b in q])
            UV.append([uvg[a, b] for a, b in q])
            F.append([off + a * nt + b for a, b in q[::-1]])
            UV.append([uvg[a, b] + (0.37, 0.21) for a, b in q[::-1]])
    loop = [(i, 0) for i in range(ns)] + [(ns - 1, j) for j in range(1, nt)] + \
           [(i, nt - 1) for i in range(ns - 2, -1, -1)] + [(0, j) for j in range(nt - 2, 0, -1)]
    ang = np.linspace(0, math.pi, rim + 2)[1:-1]
    cols = []
    for i, j in loop:
        ii = min(max(i, 1), ns - 2) if ns > 2 else 1 - i
        jj = min(max(j, 1), nt - 2) if nt > 2 else 1 - j
        o = M[i, j] - M[ii, jj]
        n = N[i, j]
        o = o - n * np.dot(o, n)
        o /= max(np.linalg.norm(o), 1e-9)
        col = [i * nt + j]
        for a in ang:
            col.append(len(V))
            V.append(M[i, j] + n * math.cos(a) * H[i, j] / 2 + o * math.sin(a) * H[i, j] / 2 * ofac)
        col.append(off + i * nt + j)
        cols.append(col)
    V = np.array(V)
    u = 0.0
    L = len(loop)
    for l in range(L):
        c0, c1 = cols[l], cols[(l + 1) % L]
        du = np.linalg.norm(M[loop[(l + 1) % L]] - M[loop[l]])
        v = 0.0
        for k in range(len(c0) - 1):
            dv = np.linalg.norm(V[c0[k + 1]] - V[c0[k]])
            F.append([c0[k], c0[k + 1], c1[k + 1], c1[k]])
            UV.append([(u + uvoff[0], v), (u + uvoff[0], v + dv), (u + du + uvoff[0], v + dv), (u + du + uvoff[0], v)])
            v += dv
        u += du
    # not welded: callers index the grid (top = V[:ns*nt], bottom = the next ns*nt) for collision
    return Part(V, F, UV, mat, weld=None)


def slab(outline, thick, mat, sp=0.2, bevel=0.03, uvoff=None, holes=()):
    """Extrude a 2D polygon (x,z) to thickness along Y (centred), with a small rounded edge."""
    def densify(poly):
        out = []
        for i in range(len(poly)):
            a, b = np.array(poly[i], float), np.array(poly[(i + 1) % len(poly)], float)
            n = max(1, int(math.ceil(np.linalg.norm(b - a) / sp)))
            out += [a + (b - a) * t / n for t in range(n)]
        return np.array(out)

    loops = [densify(outline)] + [densify(h) for h in holes]
    # orient: outline counter-clockwise, holes clockwise
    for li, lp in enumerate(loops):
        area = 0.5 * np.sum(lp[:, 0] * np.roll(lp[:, 1], -1) - np.roll(lp[:, 0], -1) * lp[:, 1])
        if (area < 0) != (li > 0):
            loops[li] = lp[::-1]
    pts, edges, spans = [], [], []
    for lp in loops:
        b = len(pts)
        pts += [tuple(p) for p in lp]
        edges += [(b + i, b + (i + 1) % len(lp)) for i in range(len(lp))]
        spans.append((b, len(lp)))
    allp = np.array(pts)
    lo, hi = allp.min(0), allp.max(0)

    def inside(q):
        c = False
        for lp in loops:
            x1, y1 = lp[:, 0], lp[:, 1]
            x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
            cond = (y1 > q[1]) != (y2 > q[1])
            xx = x1[cond] + (q[1] - y1[cond]) / (y2[cond] - y1[cond]) * (x2[cond] - x1[cond])
            if np.count_nonzero(xx > q[0]) % 2:
                c = not c
        return c

    for i, x in enumerate(np.arange(lo[0] + sp / 2, hi[0], sp * 0.95)):
        for y in np.arange(lo[1] + sp / 2 + (i % 2) * sp * 0.45, hi[1], sp * 0.95):
            q = np.array((x, y))
            if inside(q) and np.min(np.sum((allp - q) ** 2, 1)) > (0.55 * sp) ** 2:
                pts.append((x, y))
    res = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-6)
    v2 = np.array([tuple(p) for p in res[0]])
    tris = []
    for f in res[2]:
        c = v2[list(f)].mean(0)
        if inside(c):
            a, b, d = v2[list(f)]
            if (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]) < 0:
                f = list(f)[::-1]
            tris.append(list(f))
    # boundary normals (2D, outward) by matching loop points back to cdt verts
    bidx = {}
    for li, (b, n) in enumerate(spans):
        for i in range(n):
            p = np.array(pts[b + i])
            j = int(np.argmin(np.sum((v2 - p) ** 2, 1)))
            bidx[(li, i)] = j
    out2 = np.zeros_like(v2)
    for li, (b, n) in enumerate(spans):
        for i in range(n):
            t = np.array(pts[b + (i + 1) % n]) - np.array(pts[b + (i - 1) % n])
            t /= max(np.linalg.norm(t), 1e-9)
            out2[bidx[(li, i)]] = (t[1], -t[0])
    h = thick / 2
    bv = min(bevel, h * 0.8)
    n2 = len(v2)
    front = v2 - out2 * bv
    V = [(front[i, 0], h, front[i, 1]) for i in range(n2)] + [(front[i, 0], -h, front[i, 1]) for i in range(n2)]
    uvoff = (ur(0, 16), ur(0, 16)) if uvoff is None else uvoff
    F, UV = [], []
    for t in tris:
        uv = [v2[i] + uvoff for i in t]
        # CCW in (x,z) faces -Y
        F.append([n2 + i for i in t])
        UV.append(uv)
        F.append(t[::-1])
        UV.append(uv[::-1])
    for li, (b, n) in enumerate(spans):
        cols = []
        for i in range(n):
            j = bidx[(li, i)]
            col = [j]
            for y, o in ((h - bv * 0.35, -0.3 * bv), (h - bv, 0.0), (-h + bv, 0.0), (-h + bv * 0.35, -0.3 * bv)):
                col.append(len(V))
                V.append((v2[j, 0] + out2[j, 0] * o, y, v2[j, 1] + out2[j, 1] * o))
            col.append(n2 + j)
            cols.append(col)
        u = uvoff[0]
        for i in range(n):
            c0, c1 = cols[i], cols[(i + 1) % n]
            du = np.linalg.norm(v2[c1[0]] - v2[c0[0]])
            for k in range(5):
                q = [c0[k], c1[k], c1[k + 1], c0[k + 1]]
                F.append(q)
                v0, v1 = k * bv * 0.8, (k + 1) * bv * 0.8
                UV.append([(u, v0), (u + du, v0), (u + du, v1), (u, v1)])
            u += du
    return Part(V, F, UV, mat)


def from_object(obj, mat, uvfn):
    """Evaluated object -> Part with UVs from uvfn(face_points(k,3), face_normal) -> (k,2)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3)
    F = [list(p.vertices) for p in me.polygons]
    bpy.context.view_layer.update()
    Mw = np.array(obj.matrix_world)
    V = V @ Mw[:3, :3].T + Mw[:3, 3]
    UV = []
    for f in F:
        p = V[f]
        n = np.cross(p[1] - p[0], p[2] - p[0]) if len(f) == 3 else np.cross(p[2] - p[0], p[3] - p[1])
        n /= max(np.linalg.norm(n), 1e-12)
        UV.append(uvfn(p, n))
    bpy.data.meshes.remove(me)
    return Part(V, F, UV, mat)


def make_object(name, V, F):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ collision hulls
def box_hull(cx, cy, cz, sx, sy, sz, M=None):
    pts = np.array([(cx + i * sx / 2, cy + j * sy / 2, cz + k * sz / 2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
    return pts


def pts_of(part, sel=None):
    return part.V if sel is None else part.V[sel]


def part_box(part, shrink=0.0):
    lo, hi = part.V.min(0) + shrink, part.V.max(0) - shrink
    c, s = (lo + hi) / 2, hi - lo
    return box_hull(c[0], c[1], c[2], s[0], s[1], s[2])


def obb_hull(part, n=1, axis=None):
    """n boxes along the part's long axis, so bowed pieces stay honest."""
    V = part.V
    ext = V.max(0) - V.min(0)
    a = int(np.argmax(ext)) if axis is None else axis
    lo, hi = V[:, a].min(), V[:, a].max()
    hulls = []
    for i in range(n):
        s0, s1 = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
        pts = []
        for s in (s0, s1):
            w = max((hi - lo) / n * 0.15, 0.3)
            sel = V[np.abs(V[:, a] - s) < w]
            if len(sel) == 0:
                sel = V[np.argsort(np.abs(V[:, a] - s))[:32]]
            mn, mx = sel.min(0), sel.max(0)
            o = [c for c in range(3) if c != a]
            for u in (mn[o[0]], mx[o[0]]):
                for v in (mn[o[1]], mx[o[1]]):
                    p = np.zeros(3)
                    p[a], p[o[0]], p[o[1]] = s, u, v
                    pts.append(p)
        hulls.append(np.array(pts))
    return hulls


def ring_hulls(quad, n=16, a0=0.0, a1=TAU, sx=1.0, sy=1.0, center=(0, 0, 0)):
    """Wedges of a revolved (r,z) quadrilateral: walls a ball can get inside."""
    c = np.array(center, float)
    out = []
    for i in range(n):
        t0, t1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        pts = [c + (r * math.cos(t) * sx, r * math.sin(t) * sy, z) for r, z in quad for t in (t0, t1)]
        out.append(np.array(pts))
    return out


def disc_hull(r, z0, z1, n=16, center=(0, 0, 0), r1=None):
    r1 = r if r1 is None else r1
    c = np.array(center, float)
    return np.array([c + (rr * math.cos(TAU * i / n), rr * math.sin(TAU * i / n), z) for i in range(n) for rr, z in ((r, z0), (r1, z1))])


def sweep_hulls(path, radius, seg=1.0, nc=6):
    P = resample_path(path, seg)
    T, N, B = frames(P)
    out = []
    for i in range(len(P) - 1):
        pts = []
        for k in (i, i + 1):
            r = radius(k / (len(P) - 1)) if callable(radius) else radius
            for a in np.linspace(0, TAU, nc, endpoint=False):
                pts.append(P[k] + (N[k] * math.cos(a) + B[k] * math.sin(a)) * r)
        out.append(np.array(pts))
    return out


def xform_hulls(hulls, M=None, t=(0, 0, 0)):
    M = np.eye(3) if M is None else np.array(M, float)
    return [h @ M.T + np.array(t, float) for h in hulls]


def hull_object(name, pts):
    bm = bmesh.new()
    vs = [bm.verts.new(tuple(p)) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs)
    junk = [g for g in res.get('geom_interior', []) + res.get('geom_unused', []) if isinstance(g, bmesh.types.BMVert) and g.is_valid]
    if junk:
        bmesh.ops.delete(bm, geom=list(set(junk)), context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ vertex colour
def _hemi(n=24):
    pts = []
    for i in range(n):
        u = (i + 0.5) / n
        phi = i * 2.399963
        r = math.sqrt(u)
        pts.append((r * math.cos(phi), r * math.sin(phi), math.sqrt(max(0, 1 - u))))
    return np.array(pts)


def ambient_occlusion(V, N, bvh, dist=0.4, cell=0.07):
    key = np.concatenate([np.round(V / cell).astype(np.int64), np.round(N * 1.6).astype(np.int64)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    H = _hemi(24)
    occ = np.zeros(len(first))
    ray = bvh.ray_cast
    for a, i in enumerate(first):
        n = N[i]
        t = np.cross(n, (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0.0, 0.0))
        t /= np.linalg.norm(t)
        b = np.cross(n, t)
        D = H @ np.stack([t, b, n])
        o = Vector(V[i] + n * 0.006)
        s = 0.0
        for d in D:
            hit = ray(o, Vector(d), dist)
            if hit[0] is not None:
                s += 1.0 - 0.6 * hit[3] / dist
        occ[a] = s / 24
    return occ[inv]


def vertex_colors(parts, opts):
    allV = np.concatenate([p.V for p in parts])
    faces, base = [], 0
    for p in parts:
        faces += [[base + i for i in f] for f in p.F]
        base += len(p.V)
    bvh = BVHTree.FromPolygons([tuple(v) for v in allV], faces, epsilon=0.0)
    zmin = allV[:, 2].min()
    size = allV.max(0) - allV.min(0)
    cell = float(np.clip(size.max() / 260, 0.035, 0.22))
    cols = []
    for p in parts:
        N = p.normals()
        occ = ambient_occlusion(p.V, N, bvh, 0.4, cell)
        E = p.edges()
        for _ in range(2):
            acc, cnt = occ.copy(), np.ones(len(occ))
            np.add.at(acc, E[:, 0], occ[E[:, 1]])
            np.add.at(cnt, E[:, 0], 1)
            np.add.at(acc, E[:, 1], occ[E[:, 0]])
            np.add.at(cnt, E[:, 1], 1)
            occ = acc / cnt
        n1 = fbm(p.V * 1.3, Ctx.seed + 401, 3)
        wear = p.convexity(*opts.get('wear', (2.0, 14.0)), spread=2) * np.clip(0.75 + 0.7 * n1, 0, 1)
        gh = opts.get('ground', min(1.2, 0.25 * size[2]))
        ground = (1 - smooth01(0, max(gh, 1e-3), p.V[:, 2] - zmin)) * 0.55
        grime = smooth01(-0.1, 0.55, fbm(p.V * 0.9, Ctx.seed + 402, 3)) * 0.26 + smooth01(0.0, 0.6, fbm(p.V * 3.1, Ctx.seed + 404, 2)) * 0.14
        G = np.clip(occ * 1.5 + ground * (0.7 + 0.5 * n1) + grime + p.dirt, 0, 1)
        up = smooth01(0.3, 0.85, N[:, 2])
        low = smooth01(0.02, 0.4, fbm(p.V * opts.get('moss_freq', 0.45), Ctx.seed + 403, 3))
        A = np.clip(up * smooth01(0.08, 0.5, G) * low * 1.6, 0, 1)
        Bc = np.full(len(p.V), p.tag)
        cols.append(np.stack([np.clip(wear, 0, 1), G, Bc, A], 1))
    return cols


# ------------------------------------------------------------------ build + export
def surface_material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    return m


def export_asset(name, parts, hulls, collision, custom, notes, opts):
    cols = vertex_colors(parts, opts)
    V, F, UV, C, MI, slots = [], [], [], [], [], []
    base = 0
    for p, col in zip(parts, cols):
        if p.M not in slots:
            slots.append(p.M)
        mi = slots.index(p.M)
        V.append(p.V)
        for f, uv in zip(p.F, p.UV):
            F.append([base + i for i in f])
            UV.append(uv)
            C.append(col[f])
            MI.append(mi)
        base += len(p.V)
    V = np.concatenate(V)
    ob = make_object(name, V, F)
    me = ob.data
    assert len(me.polygons) == len(F), (name, len(me.polygons), len(F))
    for s in slots:
        me.materials.append(surface_material(s))
    me.polygons.foreach_set('material_index', np.array(MI, np.int32))
    uvl = me.uv_layers.new(name='UVMap')
    uvl.uv.foreach_set('vector', np.concatenate(UV).astype(np.float32).ravel())
    ca = me.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='CORNER')
    ca.data.foreach_set('color', np.concatenate(C).astype(np.float32).ravel())
    me.shade_smooth()
    me.update()
    hobs = []
    if collision != 'complex':
        for i, h in enumerate(hulls):
            hobs.append(hull_object(f'UCX_{name}_{i:02d}', h))
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    for h in hobs:
        h.select_set(True)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(EXPORT, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(EXPORT, name + '.fbx'), use_selection=True, object_types={'MESH'},
                             global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                             axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE', colors_type='LINEAR',
                             use_mesh_modifiers=False, bake_anim=False, add_leaf_bones=False)
    sz = V.max(0) - V.min(0)
    tris = int(sum(len(f) - 2 for f in F))
    entry = {'name': name, 'size_m': [round(float(x), 3) for x in sz], 'tris': tris, 'slots': slots,
             'collision': collision, 'ucx': len(hobs),
             'bounds_min_m': [round(float(x), 3) for x in V.min(0)], 'notes': notes}
    cs = [s for s in slots if s in custom]
    if cs:
        entry['custom_slots'] = cs
    return entry


# ------------------------------------------------------------------ registry
ASSETS = {}


def asset(name, collision='convex', custom=(), **opts):
    def deco(fn):
        ASSETS[name] = (fn, collision, tuple(custom), opts)
        return fn
    return deco


def pivot_bottom(parts, hulls, center_xy=True):
    """Move everything so the pivot is the bottom centre of the bounding box."""
    V = np.concatenate([p.V for p in parts])
    lo, hi = V.min(0), V.max(0)
    t = np.array([-(lo[0] + hi[0]) / 2 if center_xy else 0, -(lo[1] + hi[1]) / 2 if center_xy else 0, -lo[2]])
    for p in parts:
        p.V = p.V + t
    return parts, [h + t for h in hulls], t
