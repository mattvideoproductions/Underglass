"""Shared library for the tileable PBR surfaces. Everything is periodic by construction.

A recipe is a module with TILE_M, RELIEF_CM and build(T) -> dict(color, h, rough, metal[, ao]).
  color  float32 (N,N,3) LINEAR albedo (F0 where metal)
  h      float32 (N,N) height in game cm (rescaled so the full range is RELIEF_CM)
  rough  float32 (N,N)      metal  float32 (N,N) or 0.0
All feature sizes are given in game cm, image x = +U, image row grows downwards.
"""
import math, os, json, zlib
import numpy as np
import cv2
from numba import njit
from scipy import fft as sfft
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = os.path.join(ROOT, 'Art', 'Textures')
N = 4096
WORKERS = 8
f32 = np.float32


class Tile:
    def __init__(s, name, tile_m, n=N):
        s.name, s.n = name, n
        s.T = tile_m * 100.0              # tile size, game cm
        s.px = s.T / n                    # cm per pixel
        s.seed0 = zlib.crc32(name.encode())
        x = (np.arange(n, dtype=f32) + 0.5) * f32(s.px)
        s.x = np.broadcast_to(x, (n, n))             # U in cm
        s.y = np.broadcast_to(x[:, None], (n, n))    # V (down) in cm

    def rng(s, k):
        return np.random.default_rng([s.seed0, k])

    # ------------------------------------------------------------ noise
    def noise(s, k, lo, hi, beta=1.5, su=1.0, sv=1.0):
        """Band-limited spectral noise, zero mean, unit std. Wavelengths lo..hi cm.
        su/sv > 1 elongates features along U/V."""
        n = s.n
        w = s.rng(k).standard_normal((n, n), dtype=np.float32)
        F = sfft.rfft2(w, workers=WORKERS); del w
        kx = (np.arange(n // 2 + 1, dtype=f32) * f32(su))[None, :]
        ky = (sfft.fftfreq(n, 1.0 / n).astype(f32) * f32(sv))[:, None]
        r = np.sqrt(kx * kx + ky * ky); r[0, 0] = 1.0
        klo, khi = f32(s.T / hi), f32(s.T / lo)
        A = r ** f32(-beta)
        A *= 1.0 / (1.0 + (klo / r) ** 6)
        A *= np.exp(-(r / khi) ** 4)
        A[0, 0] = 0
        F *= A; del A, r
        o = sfft.irfft2(F, s=(n, n), workers=WORKERS).astype(f32); del F
        o -= o.mean(); o /= o.std() + 1e-9
        return o

    def white(s, k):
        return s.rng(k).standard_normal((s.n, s.n), dtype=np.float32)

    def blur(s, a, cm, cm_v=None):
        """Periodic gaussian blur (sigma in cm)."""
        su = cm / s.px
        sv = su if cm_v is None else cm_v / s.px
        n = s.n
        F = sfft.rfft2(a.astype(f32), workers=WORKERS)
        kx = (np.arange(n // 2 + 1, dtype=f32) / n)[None, :]
        ky = sfft.fftfreq(n).astype(f32)[:, None]
        F *= np.exp(f32(-2 * math.pi ** 2) * ((kx * f32(su)) ** 2 + (ky * f32(sv)) ** 2))
        return sfft.irfft2(F, s=(n, n), workers=WORKERS).astype(f32)

    # ------------------------------------------------------------ sampling
    def sample(s, a, x_cm, y_cm, order=1):
        """Periodic lookup of image a at positions given in cm."""
        c = np.empty((2,) + x_cm.shape, f32)
        c[0] = y_cm / f32(s.px) - 0.5
        c[1] = x_cm / f32(s.px) - 0.5
        return map_coordinates(a, c, order=order, mode='grid-wrap', prefilter=False)

    def warp(s, a, dx_cm, dy_cm, order=1):
        return s.sample(a, s.x + dx_cm, s.y + dy_cm, order)

    # ------------------------------------------------------------ cells
    def points(s, k, spacing_cm, jitter=0.9, spacing_v=None):
        """Evenly spread periodic points (jittered grid). returns (m,2) x,y cm."""
        r = s.rng(k)
        nx = max(1, int(round(s.T / spacing_cm)))
        ny = max(1, int(round(s.T / (spacing_v or spacing_cm))))
        gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
        p = np.stack([gx.ravel(), gy.ravel()], 1) + 0.5 + (r.random((nx * ny, 2)) - 0.5) * jitter
        return (p * [s.T / nx, s.T / ny]) % s.T

    def worley(s, pts, x=None, y=None, sx=1.0, sy=1.0):
        """F1, F2 distances (cm, in the metric scaled by 1/sx, 1/sy) and nearest id."""
        x = s.x if x is None else x
        y = s.y if y is None else y
        box = np.array([s.T / sx, s.T / sy])
        tree = cKDTree((pts / [sx, sy]) % box, boxsize=box)
        f1 = np.empty((s.n, s.n), f32); f2 = np.empty_like(f1); ii = np.empty((s.n, s.n), np.int32)
        for a in range(0, s.n, 512):
            q = np.stack([(x[a:a + 512] / sx) % box[0], (y[a:a + 512] / sy) % box[1]], -1).astype(np.float64)
            q = np.minimum(q, box * (1 - 1e-12))
            d, i = tree.query(q, k=2, workers=WORKERS)
            f1[a:a + 512] = d[..., 0]; f2[a:a + 512] = d[..., 1]; ii[a:a + 512] = i[..., 0]
        return f1, f2, ii

    # ------------------------------------------------------------ stamps
    def stamp(s, x, y, ang, length, width, z, h, kind=0, bend=0.0, tilt=0.0, base=None, jag=None):
        """Painter's algorithm in height: wrapped shapes, highest wins.
        x,y centre cm; length,width full size cm; z base cm; h relief cm.
        kind 0 dome, 1 leaf, 2 fibre, 3 angular chip, 4 flat disc, 5 ragged dome(jag).
        Returns (height, id (-1 none), u, v) where u,v are local coords in -1..1."""
        m = len(x)
        def arr(a): return np.ascontiguousarray(np.broadcast_to(np.asarray(a, np.float32), (m,)))
        H = np.full((s.n, s.n), -1e9, f32) if base is None else base.astype(f32).copy()
        I = np.full((s.n, s.n), -1, np.int32)
        U = np.zeros((s.n, s.n), f32); V = np.zeros((s.n, s.n), f32)
        p = f32(1.0 / s.px)
        J = np.zeros((1, 1), f32) if jag is None else jag
        _stamp(H, I, U, V, J, arr(x) * p, arr(y) * p, arr(ang), arr(length) * p * 0.5, arr(width) * p * 0.5,
               arr(z), arr(h), arr(kind).astype(np.int32), arr(bend) * p, arr(tilt))
        return H, I, U, V


@njit(cache=False)
def _stamp(H, I, U, V, J, cx, cy, ang, hl, hw, z, h, kind, bend, tilt):
    n = H.shape[0]
    jn = J.shape[0]
    for i in range(cx.shape[0]):
        l = max(hl[i], 0.7); w = max(hw[i], 0.6)
        ca = math.cos(ang[i]); sa = math.sin(ang[i])
        b = bend[i]; k = kind[i]
        ww = w + abs(b)
        grow = 1.35 if k == 5 else 1.0
        ex = (abs(ca) * l + abs(sa) * ww) * grow
        ey = (abs(sa) * l + abs(ca) * ww) * grow
        for yy in range(int(math.floor(cy[i] - ey)), int(math.ceil(cy[i] + ey)) + 1):
            iy = yy % n
            for xx in range(int(math.floor(cx[i] - ex)), int(math.ceil(cx[i] + ex)) + 1):
                dx = xx - cx[i]; dy = yy - cy[i]
                u = (dx * ca + dy * sa) / l
                if k != 5 and (u < -1.0 or u > 1.0):
                    continue
                v = (-dx * sa + dy * ca - b * (1.0 - u * u)) / w
                ix = xx % n
                if k == 0:
                    r = u * u + v * v
                    if r >= 1.0:
                        continue
                    pr = math.sqrt(1.0 - r)
                elif k == 1:
                    wu = (1.0 - u * u) * (1.0 - 0.3 * u) if u > 0 else math.sqrt(1.0 - u * u)
                    if wu <= 0 or abs(v) >= wu:
                        continue
                    q = v / wu
                    pr = math.sqrt(1.0 - q * q) * 0.55 + 0.45 - 0.35 * max(0.0, 1.0 - abs(q) * 4.0)
                elif k == 2:
                    wu = min(1.0, (1.0 - u * u) * 2.5)
                    if wu <= 0 or abs(v) >= wu:
                        continue
                    q = v / wu
                    pr = math.sqrt(1.0 - q * q)
                elif k == 3:
                    j = J[iy % jn, ix % jn]
                    r = max(abs(u), abs(v)) * 0.65 + (abs(u) + abs(v)) * 0.35 + j * 0.10
                    if r >= 0.92:
                        continue
                    pr = min(1.0, (0.92 - r) * 4.0) * (0.8 + 0.25 * v + j * 0.18)
                elif k == 4:
                    r = u * u + v * v
                    if r >= 1.0:
                        continue
                    pr = min(1.0, (1.0 - r) * 3.0)
                else:
                    j = J[iy % jn, ix % jn]
                    r = u * u + v * v + j * 0.45
                    if r >= 1.0:
                        continue
                    pr = math.sqrt(1.0 - max(r, 0.0))
                zz = z[i] + h[i] * pr + tilt[i] * u
                if zz > H[iy, ix]:
                    H[iy, ix] = zz; I[iy, ix] = i; U[iy, ix] = u; V[iy, ix] = v


# ---------------------------------------------------------------- helpers
def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1).astype(f32)
    return t * t * (3 - 2 * t)


def cover(a, frac, soft=0.15):
    """Mask covering roughly `frac` of the area where field a is highest."""
    q = f32(np.quantile(a[::8, ::8], 1 - frac))
    return ss(q - soft, q + soft, a)


def unit(a, lo=0.5, hi=99.5):
    p = np.percentile(a[::8, ::8], [lo, hi]).astype(f32)
    return np.clip((a - p[0]) / (p[1] - p[0] + 1e-9), 0, 1).astype(f32)


def lin(r, g, b):
    """sRGB 0..255 -> linear rgb."""
    c = np.array([r, g, b], f32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(f32)


def fill(T, c):
    o = np.empty((T.n, T.n, 3), f32); o[:] = c
    return o


def mix(col, c, m):
    """col = col*(1-m) + c*m, in place. c is a colour or an image."""
    m = np.clip(m, 0, 1).astype(f32)[..., None]
    col += (np.asarray(c, f32) - col) * m
    return col


def lerp(a, b, m):
    return a + (b - a) * np.clip(m, 0, 1)


def pick(ids, table):
    """Per-stamp attribute lookup; pixels with id -1 get row 0 of the table (caller masks them)."""
    return np.asarray(table, f32)[np.maximum(ids, 0)]


def palette(r, cols, m):
    """m random colours drawn between palette entries."""
    c = np.array(cols, f32)
    a = r.integers(0, len(c), m); b = r.integers(0, len(c), m)
    t = r.random((m, 1)).astype(f32) * 0.6
    return (c[a] * (1 - t) + c[b] * t).astype(f32)


def ao_from_height(T, h, scales=((0.6, 0.35), (3.0, 0.35), (14.0, 0.3)), strength=1.0):
    ao = np.zeros_like(h)
    for cm, wt in scales:
        d = np.maximum(T.blur(h, cm) - h, 0) / f32(cm * 0.9)
        ao += f32(wt) * (d / (1 + d))
    return np.clip(1 - ao * f32(1.6 * strength), 0.12, 1).astype(f32)


def normals(T, h):
    """DirectX (green down) tangent normal from height in cm."""
    k = f32(1.0 / (8 * T.px))
    def sm(a, ax): return np.roll(a, 1, ax) + 2 * a + np.roll(a, -1, ax)
    a = sm(h, 0); gx = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) * k
    a = sm(h, 1); gy = (np.roll(a, -1, 0) - np.roll(a, 1, 0)) * k   # d/drow
    l = np.sqrt(gx * gx + gy * gy + 1)
    return np.stack([-gx / l, -gy / l, 1 / l], -1).astype(f32)


def to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-7) ** (1 / 2.4) - 0.055)


def save(T, d, relief_cm):
    out = os.path.join(OUT, T.name); os.makedirs(out, exist_ok=True)
    h = d['h'].astype(f32)
    lo, hi = np.percentile(h[::4, ::4], [0.03, 99.97])
    h = np.clip((h - f32(lo)) / f32(hi - lo + 1e-9), 0, 1) * f32(relief_cm)
    metal = np.broadcast_to(np.asarray(d.get('metal', 0.0), f32), h.shape)
    rough = np.clip(d['rough'], 0.02, 1).astype(f32)
    ao = ao_from_height(T, h)
    if 'ao' in d:
        ao = np.clip(ao * d['ao'], 0.1, 1)
    col = d['color']
    diel = np.clip(col, 0.03, 0.75)
    col = lerp(diel, np.clip(col, 0.02, 0.95), metal[..., None]).astype(f32)
    dith = T.rng(999).random((T.n, T.n, 1), dtype=np.float32) - 0.5
    bc = np.clip(to_srgb(col) * 255 + dith, 0, 255)
    nm = normals(T, h)
    wr = lambda s, a: cv2.imwrite(os.path.join(out, f'{T.name}_{s}.png'), a, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    wr('BC', np.rint(bc).astype(np.uint8)[..., ::-1])
    del bc, col, diel
    wr('N', np.rint((nm * 0.5 + 0.5) * 255).astype(np.uint8)[..., ::-1]); del nm
    wr('ORM', np.rint(np.stack([metal, rough, ao], -1) * 255).astype(np.uint8))  # BGR = M,R,AO
    wr('H', np.rint(h / f32(relief_cm) * 65535).astype(np.uint16))
    meta = dict(name=T.name, tile_m=T.T / 100, relief_cm=relief_cm, size=T.n,
                rough_p2_p98=[round(float(v), 2) for v in np.percentile(rough[::8, ::8], [2, 98])],
                metal_mean=round(float(metal.mean()), 3), normal='DirectX')
    json.dump(meta, open(os.path.join(out, f'{T.name}.json'), 'w'), indent=1)
    return meta
