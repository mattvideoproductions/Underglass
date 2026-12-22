"""Pale limestone: bedded, grainy, pitted, shell fragments; crustose lichens and grime."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 6, 5.0


def build(T):
    r = T.rng(1)
    wx = T.noise(2, 6, 60, 1.6) * f32(5); wy = T.noise(3, 6, 60, 1.6) * f32(5)
    big = T.noise(4, 50, 260, 2.0)
    mid = T.noise(5, 7, 60, 1.7)
    grain = T.noise(6, 0.5, 4, 0.5)
    sugar = T.noise(7, 0.3, 1.2, 0.1)
    bed = T.warp(T.noise(8, 10, 90, 1.6, su=6.0), wx, wy)

    def holes(k, m, dmin, dmax, pw):
        rr = T.rng(k)
        d = dmin + rr.random(m) ** pw * (dmax - dmin)
        H, _, _, _ = T.stamp(rr.uniform(0, T.T, m), rr.uniform(0, T.T, m), rr.uniform(0, 6.3, m), d,
                             d * rr.uniform(0.5, 1.0, m), 0, rr.uniform(0.4, 1.0, m), kind=5,
                             jag=T.noise(k + 1, 0.8, 6, 0.9) * f32(0.3), base=np.zeros((T.n, T.n), f32))
        return H
    clus = ss(-0.6, 1.6, T.noise(9, 25, 150, 1.6))
    pit = holes(10, 3200, 0.8, 12, 4.0) * (0.45 + 0.55 * clus)
    pin = holes(12, 30000, 0.35, 1.6, 2.0) * (0.3 + 0.7 * clus)

    # shell and crinoid fragments
    m = 650
    sh, si, su_, sv = T.stamp(r.uniform(0, T.T, m), r.uniform(0, T.T, m), r.uniform(0, 6.3, m), r.uniform(4, 18, m),
                              r.uniform(0.6, 1.8, m), 0, 1, kind=1, bend=r.normal(0, 3.5, m),
                              base=np.zeros((T.n, T.n), f32))
    shell = ss(0.1, 0.5, sh) * ss(-0.6, 0.6, T.noise(14, 2, 12, 1.0))

    h = big * f32(0.55) + mid * f32(0.2) + bed * f32(0.2) + grain * f32(0.045) + sugar * f32(0.012)
    h -= T.blur(pit, 0.2) * f32(1.5) + pin * f32(0.22)
    h += shell * f32(0.12)

    # lichens: round crusts with ragged growing edges and granular centres
    edge = T.noise(20, 2, 18, 1.1)
    lx, ly = (T.x + wx * f32(0.6)).astype(f32), (T.y + wy * f32(0.6)).astype(f32)
    areo1, areo2, _ = T.worley(T.points(21, 2.8), x=lx, y=ly)
    areo = ss(0.0, 0.7, areo2 - areo1)

    def lichen(k, m, rmin, rmax):
        rr = T.rng(k)
        cen = T.points(k + 1, T.T / np.sqrt(m), 1.0)
        rad = rmin + rr.random(len(cen)) ** 2.2 * (rmax - rmin)
        best = np.full((T.n, T.n), 9.0, f32)
        for c, R in zip(cen, rad):
            du = (lx - f32(c[0]) + T.T / 2) % T.T - T.T / 2
            dv = (ly - f32(c[1]) + T.T / 2) % T.T - T.T / 2
            d = np.sqrt(du * du + dv * dv) / f32(R) + edge * f32(min(0.22, 2.2 / R))
            np.minimum(best, d.astype(f32), out=best)
        return best
    da = lichen(30, 22, 5, 34)     # grey-white crust
    db = lichen(33, 30, 2, 16)     # ochre
    la = 1 - ss(0.9, 1.05, da); lb = 1 - ss(0.88, 1.06, db)
    h += la * (0.14 + 0.14 * areo) + lb * (0.1 + 0.12 * areo)
    md = 1700
    clump = T.points(36, 60, 1.0); ci = r.integers(0, len(clump), md)
    dx = clump[ci, 0] + r.normal(0, 11, md); dy = clump[ci, 1] + r.normal(0, 11, md)
    dd = r.uniform(0.6, 2.4, md)
    dot, di, _, _ = T.stamp(dx, dy, 0, dd, dd, 0, 1, kind=0, base=np.zeros((T.n, T.n), f32))
    h += dot * f32(0.1)
    h = h.astype(f32)

    tone = T.noise(40, 60, 350, 1.8); med = T.noise(41, 9, 80, 1.3)
    col = fill(T, lin(192, 180, 156))
    mix(col, lin(209, 199, 176), ss(-0.2, 1.6, tone))
    mix(col, lin(178, 154, 118), ss(0.3, 1.8, med - tone * 0.3))       # iron staining
    mix(col, lin(162, 156, 142), ss(0.2, 1.9, -tone + med * 0.4))
    mix(col, lin(186, 172, 146), ss(0.2, 1.6, bed))
    mix(col, lin(222, 214, 194), shell * 0.7)
    col *= (1 + 0.075 * grain[..., None] + 0.06 * sugar[..., None]).astype(f32)
    specks = ss(2.0, 2.8, T.noise(42, 0.5, 3, 0.3))
    mix(col, lin(96, 82, 62), specks * 0.8)
    cav = np.clip(pit * 1.5 + pin * 0.7, 0, 1)
    mix(col, lin(122, 106, 80), cav * 0.8)
    low = np.clip((T.blur(h, 8) - h) * 2.2, 0, 1)
    grime = ss(0.1, 2.0, T.noise(43, 20, 160, 1.6) + T.noise(44, 1.5, 12, 0.9) * f32(0.5))
    mix(col, lin(108, 98, 76), grime * (0.25 + 0.6 * low))
    algae = ss(0.7, 2.2, T.noise(45, 30, 200, 1.8) + edge * f32(0.25))
    mix(col, lin(112, 116, 78), algae * 0.6)

    lc = fill(T, lin(170, 176, 156))
    mix(lc, lin(196, 198, 182), ss(0.55, 0.95, da))
    mix(lc, lin(134, 144, 122), ss(-0.2, 1.4, T.noise(46, 4, 30, 1.2)))
    mix(lc, lin(112, 116, 98), (1 - areo) * 0.7)
    mix(col, lin(110, 106, 88), ss(1.0, 1.06, da) * (1 - ss(1.06, 1.14, da)) * 0.7)
    mix(col, lc, la * (0.92 - 0.4 * ss(0.5, 1.9, T.noise(47, 2, 14, 1.0))))
    oc = fill(T, lin(188, 148, 58))
    mix(oc, lin(206, 180, 92), ss(0.5, 0.95, db))
    mix(oc, lin(146, 108, 46), (1 - areo) * 0.6 + ss(0, 1.6, med) * 0.3)
    mix(col, oc, lb * (0.9 - 0.45 * ss(0.3, 1.7, T.noise(48, 2, 14, 1.0))))
    mix(col, lin(44, 42, 36), np.clip(dot * 2, 0, 1) * 0.85)

    rough = 0.8 + 0.06 * grain + 0.04 * med - 0.1 * ss(0.3, 2.0, tone)
    rough = lerp(rough, 0.92, np.clip(la + lb + cav, 0, 1))
    rough = lerp(rough, 0.62, shell)
    return dict(color=col, h=h, rough=np.clip(rough, 0.55, 0.95).astype(f32), metal=0.0)
