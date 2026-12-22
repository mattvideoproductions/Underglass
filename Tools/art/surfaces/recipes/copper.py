"""Dull copper pipe metal with brown oxide and crusted verdigris that has run downwards."""
import numpy as np
from lib import *
from recipes.metal_common import scratches, dents

TILE_M, RELIEF_CM = 3, 1.2


def build(T):
    und = T.noise(1, 20, 100, 2.0)
    skin = T.noise(2, 1.5, 10, 1.1)
    fine = T.noise(3, 0.25, 1.2, 0.3)
    dnt = dents(T, 4, 130, 2, 14)
    pit = dents(T, 6, 3500, 0.35, 2.0)
    sc = scratches(T, 8, 2600, 2, 45, 0.18, 0.0, 0.5, 1.2)

    wx = T.noise(10, 4, 40, 1.5) * f32(4); wy = T.noise(11, 4, 40, 1.5) * f32(4)
    patch = T.warp(T.noise(12, 18, 130, 1.8), wx, wy)
    run = T.warp(T.noise(13, 4, 90, 1.4, sv=7.0), wx * f32(0.4), wy)          # streaks in V
    belt = T.noise(28, 70, 190, 2.0)
    field = belt * f32(0.8) + patch + run * f32(0.55) + T.noise(14, 1.5, 12, 0.9) * f32(0.22) + T.noise(27, 0.5, 3.5, 0.4) * f32(0.24) - und * f32(0.25) + pit * f32(0.5)
    q = f32(np.quantile(field[::8, ::8], 0.78))
    verd = ss(q - 0.3, q + 0.45, field)
    core = ss(q + 0.25, q + 1.1, field)
    veil = ss(q - 1.4, q + 0.05, field) * (1 - verd)
    halo = ss(q - 0.55, q - 0.05, field) * (1 - ss(q - 0.05, q + 0.2, field))
    nf1, nf2, ni = T.worley(T.points(15, 2.4), x=T.x + wx * f32(0.4), y=T.y + wy * f32(0.4))
    nod = np.clip(1 - nf1 / f32(1.9), 0, 1)
    cellr = T.rng(16).random(ni.max() + 1).astype(f32)[ni]
    powder = T.noise(17, 0.4, 3, 0.4)

    h = und * f32(0.1) + skin * f32(0.025) - dnt * f32(0.18) - pit * f32(0.14) - sc * f32(0.035) + fine * f32(0.006)
    h += verd * (0.09 + 0.13 * nod * (0.5 + cellr)) + core * (0.14 * cellr + 0.05)
    h = h.astype(f32)

    low = np.clip((T.blur(h, 4.0) - h) * 8, 0, 1)
    blot = T.noise(20, 9, 90, 1.6); blot2 = T.noise(21, 2, 16, 1.0)
    col = fill(T, lin(188, 122, 92))
    mix(col, lin(218, 150, 112), ss(0.3, 1.8, und - blot * 0.3))
    ox = cover(blot + blot2 * f32(0.4) + low * 1.5, 0.62, 0.8)
    mix(col, lin(122, 78, 60), ox)
    mix(col, lin(86, 56, 48), ox * ss(0.2, 1.7, blot2))
    mix(col, lin(130, 80, 84), ss(0.9, 2.2, T.noise(22, 7, 50, 1.3)) * 0.55)        # purple heat/oxide tints
    mix(col, lin(160, 128, 76), ss(1.0, 2.3, T.noise(23, 7, 60, 1.3)) * 0.4)
    mix(col, lin(66, 44, 34), halo * 0.75)
    mix(col, lin(228, 164, 122), np.clip(sc * 1.5, 0, 1) * 0.7 * (1 - verd))
    col *= (1 + 0.07 * fine[..., None]).astype(f32)

    vc = fill(T, lin(88, 128, 110))
    mix(vc, lin(116, 154, 132), ss(0.35, 0.75, cellr))
    mix(vc, lin(58, 106, 92), ss(0.2, 1.8, -blot2))
    mix(vc, lin(156, 182, 158), core * ss(0.2, 1.6, powder + nod))
    mix(vc, lin(104, 122, 76), ss(0.6, 2.0, T.noise(24, 5, 40, 1.3)) * 0.7)
    mix(vc, lin(60, 72, 56), low * 0.7)
    vc *= (1 + 0.1 * powder[..., None]).astype(f32)
    mix(col, lin(112, 140, 112), veil * ss(0.2, 1.6, T.noise(25, 0.8, 8, 0.7) + veil) * 0.6)
    mix(col, vc, verd)

    cov = np.clip(verd + veil * 0.3, 0, 1)
    rough = 0.34 + 0.06 * blot2 + 0.1 * ox + 0.07 * ss(0.3, 1.8, T.noise(26, 8, 60, 1.4))
    rough = lerp(rough, 0.24, np.clip(sc * 1.5, 0, 1))
    rough = lerp(rough, 0.82 + 0.06 * powder - 0.1 * cellr, cov)
    metal = 1 - ss(0.2, 0.8, cov)
    return dict(color=col, h=h, rough=np.clip(rough, 0.2, 0.92).astype(f32), metal=metal.astype(f32))
