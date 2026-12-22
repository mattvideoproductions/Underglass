"""Rough twig bark: fissured plates running along U, cross lenticels, flaking skin, lichen flecks."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 3, 2.0


def build(T):
    r = T.rng(1)
    wx = T.noise(2, 14, 90, 1.8, su=2.0) * f32(4.0); wy = T.noise(3, 14, 90, 1.8, su=2.0) * f32(2.4)
    wx += T.noise(4, 2.5, 12, 1.0) * f32(0.35); wy += T.noise(5, 2.5, 12, 1.0) * f32(0.35)
    x, y = (T.x + wx).astype(f32), (T.y + wy).astype(f32)

    f1, f2, ci = T.worley(T.points(6, 75, 0.95, spacing_v=19), x=x, y=y, sx=5.0)
    edge = f2 - f1
    width = np.clip(2.2 + T.noise(7, 20, 100, 1.5, su=3.0) * 1.2, 0.25, 5.5)
    plate = ss(0.0, 1.0, edge / (width * 1.5))                    # 0 in fissure
    dome = np.sqrt(np.clip(edge / f32(7.0), 0, 1))
    open_ = ss(-0.9, 0.5, T.noise(8, 25, 120, 1.6, su=3.0))        # some fissures are only seams
    g1, g2, gi = T.worley(T.points(9, 24, 0.95, spacing_v=6), x=x, y=y, sx=4.0)
    split = ((1 - ss(0.1, 0.75, g2 - g1)) * ss(0.0, 1.5, T.noise(28, 15, 80, 1.5))).astype(f32)

    ridge = T.sample(T.noise(10, 1.2, 9, 0.9, su=9.0), x, y)
    fine = T.noise(11, 0.35, 2.0, 0.3)
    rough_ = T.noise(12, 2.5, 18, 1.2)

    # lenticels: short corky lips across the stem
    m = 800
    lx, ly = r.uniform(0, T.T, m), r.uniform(0, T.T, m)
    llen = 2.0 + r.random(m) ** 2.5 * 9
    lent, li, lu, lv = T.stamp(lx, ly, np.pi / 2 + r.normal(0, 0.09, m), llen, llen * r.uniform(0.22, 0.42, m), 0,
                               r.uniform(0.5, 1.0, m), kind=0, base=np.zeros((T.n, T.n), f32))
    lent *= ss(-0.7, 0.5, T.noise(13, 15, 80, 1.5)) * plate
    lip = (lent * (0.6 + 0.4 * ss(0.05, 0.4, np.abs(lv)))).astype(f32)

    # flaking skin: thin scales lifted at one end
    m = 650
    fl, fi, fu, fv = T.stamp(r.uniform(0, T.T, m), r.uniform(0, T.T, m), r.normal(0, 0.12, m), 6 + r.random(m) ** 2 * 26,
                             r.uniform(2.0, 6.5, m), 0, 0.5, kind=3, jag=T.noise(14, 0.8, 8, 0.9) * f32(1.0),
                             tilt=0.35 * np.sign(r.normal(0, 1, m)), base=np.zeros((T.n, T.n), f32))
    fl = (np.clip(fl, 0, None) * plate).astype(f32)

    h = plate * (0.6 + 0.35 * open_) + dome * f32(0.95) * plate + ridge * f32(0.11) + rough_ * f32(0.07) + fine * f32(0.022)
    h = h - (1 - plate) * open_ * 0.35 - split * plate * f32(0.2) + lip * f32(0.16) + fl * f32(0.3)
    h = h.astype(f32)

    tone = T.noise(20, 30, 180, 1.7, su=2.0); med = T.noise(21, 5, 40, 1.3, su=3.0)
    cell = T.rng(22).normal(0, 1, ci.max() + 1).astype(f32)[ci]
    cell2 = T.rng(23).normal(0, 1, gi.max() + 1).astype(f32)[gi]
    col = fill(T, lin(98, 84, 70))
    mix(col, lin(128, 118, 104), ss(-0.2, 1.6, tone + cell * 0.45))          # grey weathered skin
    mix(col, lin(86, 64, 48), ss(0.1, 1.7, -tone + cell2 * 0.4))
    mix(col, lin(108, 86, 68), ss(0.5, 2.0, med) * 0.7)
    mix(col, lin(150, 140, 122), ss(0.5, 2.0, ridge) * 0.55 * plate)
    mix(col, lin(66, 52, 40), ss(0.4, 2.0, -ridge) * 0.6)
    mix(col, lin(160, 148, 126), (fi >= 0) * (fl > 0) * (0.25 + 0.3 * ss(-0.5, 1.0, fu)))
    deep = (1 - plate) * (0.5 + 0.5 * open_)
    mix(col, lin(52, 38, 28), deep)
    mix(col, lin(108, 74, 52), ss(0.15, 0.5, deep) * (1 - ss(0.55, 0.85, deep)) * 0.6)
    mix(col, lin(58, 44, 34), split * 0.7)
    mix(col, lin(150, 126, 100), np.clip(lip * 1.4, 0, 1) * 0.55)
    mix(col, lin(72, 50, 34), np.clip((lent - lip) * 2.5, 0, 1) * 0.6)
    lich = cover(T.noise(24, 14, 90, 1.5) + T.noise(25, 1.2, 9, 0.8) * f32(0.6) + plate * f32(0.3), 0.045, 0.3)
    lc = fill(T, lin(148, 158, 130))
    mix(lc, lin(182, 186, 164), ss(-0.3, 1.4, T.noise(26, 1, 6, 0.6)))
    mix(col, lc, lich * ss(-0.9, 0.6, fine + rough_) * 0.85)
    mix(col, lin(72, 84, 36), cover(T.noise(27, 16, 100, 1.6) + (1 - plate) * f32(1.6) + fine * 0.3, 0.025, 0.5) * 0.55)
    col *= (1 + 0.12 * fine[..., None] + 0.06 * rough_[..., None]).astype(f32)
    h += lich * (0.04 + 0.02 * fine)

    rough = 0.8 + 0.04 * fine - 0.08 * ss(0.3, 2.0, tone) * plate + 0.1 * (1 - plate) + 0.08 * lich
    return dict(color=col, h=h.astype(f32), rough=np.clip(rough, 0.62, 0.95).astype(f32), metal=0.0)
