"""Old seed-packet paper: matted fibres, mottled ageing, foxing, a tide mark, soft creases."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 3, 0.5


def build(T):
    r = T.rng(1)

    def fibres(k, m, lmin, lmax, wmin, wmax, bend):
        rr = T.rng(k)
        H, I, _, _ = T.stamp(rr.uniform(0, T.T, m), rr.uniform(0, T.T, m), rr.normal(0, 0.9, m),
                             rr.uniform(lmin, lmax, m), rr.uniform(wmin, wmax, m), rr.uniform(0, 0.6, m), 0.5, kind=2,
                             bend=rr.normal(0, bend, m), base=np.zeros((T.n, T.n), f32))
        return H, I
    mat, mi = fibres(2, 110000, 1.5, 7, 0.16, 0.45, 0.7)
    long_, li = fibres(3, 1500, 4, 15, 0.3, 0.6, 1.2)
    dark_, di = fibres(4, 1100, 1.0, 5, 0.18, 0.45, 0.6)

    tooth = T.noise(5, 0.4, 2.5, 0.5)
    cockle = T.noise(6, 25, 150, 2.0)
    lumps = T.noise(7, 3, 20, 1.2)

    # creases: a few folds running across the tile, periodic lines with a soft ridge
    wig = T.noise(8, 30, 200, 2.2)
    def crease(a, b, c, sharp):
        ph = (a * T.x + b * T.y) / f32(T.T) + f32(c) + wig * f32(0.012)
        d = (ph - np.round(ph)) * f32(T.T / np.hypot(a, b))
        return np.exp(-np.abs(d) / f32(sharp)).astype(f32)
    fade1 = ss(0.2, 1.4, T.noise(9, 80, 300, 2.0)); fade2 = ss(0.2, 1.4, T.noise(10, 80, 300, 2.0))
    cr1 = crease(1, 1, 0.13, 2.2) * fade1
    cr2 = crease(-1, 2, 0.57, 1.6) * fade2

    h = mat * f32(0.04) + long_ * f32(0.035) + dark_ * f32(0.05) + tooth * f32(0.014) + lumps * f32(0.015)
    h += cockle * f32(0.2) + T.noise(27, 12, 60, 1.6) * f32(0.05) + cr1 * f32(0.24) - cr2 * f32(0.2)
    h = h.astype(f32)

    tone = T.noise(20, 40, 220, 1.8); med = T.noise(21, 5, 45, 1.3); clo = T.noise(22, 2, 12, 0.9)
    col = fill(T, lin(197, 173, 130))
    mix(col, lin(210, 191, 152), ss(-0.3, 1.5, tone))
    mix(col, lin(166, 134, 90), ss(0.1, 1.9, -tone + med * 0.5))
    mix(col, lin(150, 122, 86), ss(0.8, 2.4, T.noise(28, 60, 280, 2.0)) * 0.6)     # handled, grubby
    mix(col, lin(186, 160, 118), ss(0.0, 1.8, clo) * 0.6)                  # pulp flocculation
    mc = palette(r, [lin(212, 194, 158), lin(188, 164, 122), lin(172, 147, 107), lin(202, 182, 140)], 110000)
    mix(col, mc[np.maximum(mi, 0)], (mi >= 0) * 0.45)
    lc = palette(r, [lin(226, 214, 184), lin(150, 120, 82), lin(206, 190, 156)], 1500)
    mix(col, lc[np.maximum(li, 0)], (li >= 0) * 0.4)
    dc = palette(r, [lin(96, 70, 46), lin(120, 80, 60), lin(70, 66, 62)], 1100)
    mix(col, dc[np.maximum(di, 0)], (di >= 0) * 0.75)

    # foxing: rusty spots with a soft halo, in families
    fam = T.points(23, 75, 1.0)
    m = 460
    ci = r.integers(0, len(fam), m); spread = (r.random(len(fam)) ** 2 * 30 + 2)[ci]
    fx = fam[ci, 0] + r.normal(0, 1, m) * spread; fy = fam[ci, 1] + r.normal(0, 1, m) * spread
    d = 0.7 + r.random(m) ** 4 * 17
    fox, _, _, _ = T.stamp(fx, fy, r.uniform(0, 6.3, m), d, d * r.uniform(0.6, 1, m), 0, r.uniform(0.3, 1, m), kind=5,
                           jag=T.noise(24, 0.8, 6, 0.8) * f32(0.35), base=np.zeros((T.n, T.n), f32))
    halo = np.clip(T.blur(fox, 1.6) * 1.8, 0, 1)
    mix(col, lin(166, 118, 68), halo * 0.5)
    mix(col, lin(128, 78, 42), fox * (0.55 + 0.25 * ss(-1, 1, tooth)))

    wn = T.noise(25, 35, 220, 2.0) + T.noise(26, 4, 30, 1.2) * f32(0.14)
    q = f32(np.quantile(wn[::8, ::8], 0.78))
    inside = ss(q - 0.02, q + 0.05, wn)
    tide = np.exp(-((wn - q) / f32(0.035)) ** 2).astype(f32)
    mix(col, lin(178, 148, 100), inside * 0.4)
    mix(col, lin(134, 98, 60), tide * (0.45 + 0.25 * ss(-1, 1, med)))
    mix(col, lin(220, 206, 172), np.clip(cr1 * 1.1, 0, 1) * 0.5 * ss(-1, 1, clo))
    mix(col, lin(148, 120, 84), np.clip(cr2 * 1.2, 0, 1) * 0.45)
    col *= (1 + 0.055 * tooth[..., None]).astype(f32)

    rough = 0.87 + 0.035 * tooth - 0.04 * ss(0, 2, med) - 0.07 * np.clip(cr1 + cr2, 0, 1) - 0.06 * ss(0.5, 2, tone) * 1
    rough = rough - 0.06 * fox
    return dict(color=col, h=h, rough=np.clip(rough, 0.68, 0.95).astype(f32), metal=0.0)
