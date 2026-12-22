"""Potting compost: peat fibres and grit, crumbs, bark chips, perlite, fine roots."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 4, 14.0


def build(T):
    r = T.rng(1)
    jag = T.noise(2, 1.5, 10, 1.3) * f32(0.28)
    jag2 = T.noise(3, 0.8, 5, 1.0) * f32(0.16)
    jag3 = T.noise(8, 2.0, 16, 1.1) * f32(1.1)
    clump = T.noise(4, 25, 140, 1.8)
    base = (clump * f32(1.6) - 4.0 + T.noise(5, 1, 8, 0.8) * f32(0.4)).astype(f32)
    ci = lambda x, y: ((y / T.px).astype(int) % T.n, (x / T.px).astype(int) % T.n)

    def place(m):
        return r.uniform(0, T.T, m), r.uniform(0, T.T, m)

    def zat(x, y, lo, hi):
        iy, ix = ci(x, y)
        return base[iy, ix] + r.uniform(lo, hi, len(x))

    layers = []   # (H, I, U, V, colours, rough)

    def layer(x, y, ang, L, W, z, h, kind, cols, rough, j=jag, **kw):
        H, I, U, V = T.stamp(x, y, ang, L, W, z, h, kind=kind, jag=j, **kw)
        layers.append((H, I, U, V, cols.astype(f32), rough))

    # grit and peat crumbs, three sizes
    for k, m, dmin, dmax, hz, zl, zh in ((0, 70000, 0.8, 3.2, 0.55, -0.3, 2.0),
                                          (1, 9000, 3.0, 11.0, 0.6, -1.0, 2.6),
                                          (2, 900, 10.0, 26.0, 0.45, -2.5, 1.0)):
        x, y = place(m); d = dmin + r.random(m) ** 2 * (dmax - dmin)
        cols = palette(r, [lin(58, 44, 34), lin(80, 62, 47), lin(42, 34, 28), lin(100, 80, 60), lin(68, 53, 41)], m)
        sand = r.random(m) < (0.025 if k == 0 else 0.0)
        cols[sand] = palette(r, [lin(170, 150, 118), lin(128, 106, 80)], int(sand.sum()))
        layer(x, y, r.uniform(0, 6.3, m), d, d * r.uniform(0.6, 1.0, m), zat(x, y, zl, zh), d * hz, 5, cols, 0.88)
    # peat fibres
    m = 16000; x, y = place(m)
    cols = palette(r, [lin(110, 72, 42), lin(84, 56, 34), lin(142, 104, 62), lin(52, 36, 24)], m)
    layer(x, y, r.uniform(0, 6.3, m), r.uniform(4, 17, m), r.uniform(0.45, 1.3, m), zat(x, y, 0.2, 3.6), 0.6, 2, cols, 0.85,
          bend=r.normal(0, 2.0, m), tilt=r.normal(0, 0.8, m))
    # bark chips
    m = 170; p = T.points(6, T.T / 13, 0.95); x, y = p[:, 0], p[:, 1]; m = len(x)
    L = r.uniform(14, 44, m) ; cols = palette(r, [lin(116, 84, 58), lin(92, 66, 48), lin(134, 104, 74), lin(70, 50, 38)], m)
    layer(x, y, r.uniform(0, 6.3, m), L, L * r.uniform(0.34, 0.62, m), zat(x, y, 1.6, 4.0), r.uniform(2.5, 5.0, m), 3, cols, 0.78,
          j=jag3, tilt=r.normal(0, 1.8, m))
    # perlite
    p = T.points(7, T.T / 15, 0.95); x, y = p[:, 0], p[:, 1]; m = len(x)
    d = r.uniform(4.0, 11.0, m) * (0.6 + 0.6 * r.random(m))
    cols = palette(r, [lin(214, 208, 194), lin(196, 190, 176), lin(226, 222, 210)], m)
    layer(x, y, r.uniform(0, 6.3, m), d, d * r.uniform(0.65, 1.0, m), zat(x, y, 1.6, 3.8), d * 0.38, 5, cols, 0.93, j=jag2)
    # roots
    m = 380; x, y = place(m)
    cols = palette(r, [lin(158, 132, 96), lin(120, 94, 66), lin(176, 156, 120)], m)
    layer(x, y, r.uniform(0, 6.3, m), r.uniform(14, 55, m), r.uniform(0.5, 1.3, m), zat(x, y, 1.6, 4.6), 0.8, 2, cols, 0.75,
          bend=r.normal(0, 6.0, m), tilt=r.normal(0, 1.4, m))

    h = base.copy()
    fine = T.noise(20, 0.3, 1.6, 0.2)
    mott = T.noise(21, 1.5, 10, 0.9)
    col = fill(T, lin(38, 27, 20))
    rough = np.full((T.n, T.n), 0.9, f32)
    kindmap = np.zeros((T.n, T.n), np.int8)
    U = np.zeros_like(h); V = np.zeros_like(h)
    for li, (H, I, Ul, Vl, cols, rg) in enumerate(layers):
        m_ = (I >= 0) & (H > h)
        h[m_] = H[m_]; col[m_] = cols[I[m_]]; rough[m_] = rg
        kindmap[m_] = li + 1; U[m_] = Ul[m_]; V[m_] = Vl[m_]
    del layers
    bark = kindmap == 5; perl = kindmap == 6; soilm = (kindmap >= 1) & (kindmap <= 3)

    # surface texture on each thing
    streak = T.noise(22, 0.5, 5, 0.8, su=5.0)
    h += np.where(bark, streak * 0.3, 0).astype(f32) + mott * np.where(soilm, 0.13, 0.05).astype(f32) + fine * f32(0.07)
    col = np.where(bark[..., None], col * (1 + 0.28 * streak[..., None] + 0.2 * mott[..., None]), col).astype(f32)
    mix(col, lin(48, 33, 24), bark * ss(0.45, 1.0, np.abs(V)) * 0.55)
    col *= (1 + 0.16 * fine[..., None] + 0.12 * mott[..., None] * soilm[..., None]).astype(f32)

    # soil dust settles on perlite and bark, depth darkens
    low = np.clip((T.blur(h, 5.0) - h) / 2.0, 0, 1)
    dust = ss(-0.2, 1.6, T.noise(23, 3, 30, 1.3) + low * 2)
    mix(col, lin(92, 70, 50), dust * (perl * 0.75 + bark * 0.35))
    col *= (1 - 0.45 * low)[..., None].astype(f32)
    moist = cover(T.noise(24, 40, 180, 1.8) - h * f32(0.12), 0.35, 0.5)
    col *= (1 - 0.3 * moist * ~perl)[..., None].astype(f32)
    mix(col, lin(86, 96, 44), cover(T.noise(25, 10, 90, 1.5) + mott * 0.4, 0.04, 0.3) * ss(0, 1, h) * 0.5)

    rough = rough - 0.24 * moist * ~perl + 0.04 * fine
    rough = np.clip(rough, 0.55, 0.95)
    return dict(color=col, h=h, rough=rough.astype(f32), metal=0.0)
