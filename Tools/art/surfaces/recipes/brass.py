"""Aged brass: broad handled areas polished bright, dull brown patina gathered in the lows,
fine directional hairlines, a few verdigris specks."""
import numpy as np
from lib import *
from recipes.metal_common import scratches, dents

TILE_M, RELIEF_CM = 2, 0.8


def build(T):
    r = T.rng(1)
    # form first: broad hollows and crowns; everything else follows them
    und = T.noise(1, 36, 120, 2.4)
    mid = T.noise(2, 14, 36, 1.8)
    skin = T.noise(3, 2.5, 10, 1.2)
    fine = T.noise(4, 0.2, 1.0, 0.2)
    dnt = dents(T, 5, 55, 3, 15)
    pit = dents(T, 7, 700, 0.35, 1.8)

    low = -und - mid * f32(0.28) + np.clip(dnt, 0, 1) * f32(0.9)
    ragged = T.noise(9, 1.2, 12, 0.9)
    field = low + ragged * f32(0.1) + T.noise(10, 6, 30, 1.4) * f32(0.14)
    amt = unit(field, 1, 99)                                    # 0 crown .. 1 bottom of a hollow
    amt = np.clip(amt + T.noise(16, 0.5, 5, 0.6) * f32(0.035), 0, 1)
    thin = ss(0.42, 0.68, amt)                                  # warm tarnish, wide soft edge
    dense = ss(0.6, 0.86, amt)                                  # dull brown patina in the lows
    handled = 1 - ss(0.22, 0.54, amt)                           # polished crowns
    hair = scratches(T, 11, 5200, 2, 26, 0.13, 0.28, 0.07, 0.25)
    hair2 = scratches(T, 13, 110, 10, 55, 0.2, 0.28, 0.35, 0.8)
    grain = T.noise(15, 0.14, 0.9, 0.2, su=18.0)

    h = und * f32(0.16) + mid * f32(0.035) + skin * f32(0.006) * (1 - handled * 0.7) - dnt * f32(0.11) - pit * f32(0.05)
    h -= hair * f32(0.006) + hair2 * f32(0.016)
    h += dense * (0.0025 * ragged + 0.002 * fine)

    # verdigris: a few small crusts, only deep in the patina
    fam = T.points(17, 62, 1.0)
    fl = field[((fam[:, 1] / T.px).astype(int)) % T.n, ((fam[:, 0] / T.px).astype(int)) % T.n]
    fam = fam[np.argsort(fl)[::-1][:6]]
    m = 260
    ci = r.integers(0, len(fam), m)
    vx = fam[ci, 0] + r.normal(0, 3.6, m); vy = fam[ci, 1] + r.normal(0, 3.6, m)
    d = 0.35 + r.random(m) ** 3 * 2.4
    vd, _, _, _ = T.stamp(vx, vy, r.uniform(0, 6.3, m), d, d * r.uniform(0.6, 1, m), 0, r.uniform(0.4, 1, m), kind=5,
                          jag=T.noise(18, 0.4, 2.5, 0.6) * f32(0.5), base=np.zeros((T.n, T.n), f32))
    verd = ss(0.08, 0.35, vd) * ss(0.2, 0.8, dense)
    h += verd * (0.02 + 0.008 * fine)
    h = h.astype(f32)

    med = T.noise(20, 4, 28, 1.2); broad = T.noise(21, 30, 100, 1.9)
    col = fill(T, lin(212, 170, 92))
    mix(col, lin(240, 202, 120), handled)
    mix(col, lin(246, 214, 138), handled * ss(0.2, 1.8, und))
    mix(col, lin(150, 114, 68), thin * 0.8)
    pc = fill(T, lin(92, 73, 52))
    mix(pc, lin(70, 58, 44), ss(-0.4, 1.4, med))
    mix(pc, lin(108, 86, 58), ss(0.2, 1.8, broad))
    mix(pc, lin(82, 72, 48), ss(0.9, 2.3, T.noise(22, 6, 40, 1.3)) * 0.6)
    mix(col, pc, dense * (0.82 + 0.12 * ss(-1.0, 1.5, ragged)))
    col *= (1 + 0.035 * grain[..., None] + 0.045 * fine[..., None] * (0.3 + dense[..., None])).astype(f32)
    mix(col, lin(236, 204, 134), np.clip(hair * 1.1, 0, 1) * 0.2 * (1 - 0.6 * dense))
    mix(col, lin(234, 200, 132), np.clip(hair2 * 1.4, 0, 1) * 0.35)
    mix(col, lin(72, 52, 34), np.clip(pit * 1.6, 0, 1) * 0.7)
    vc = fill(T, lin(92, 132, 108))
    mix(vc, lin(128, 164, 136), ss(-0.2, 1.4, fine))
    mix(col, vc, verd)

    rough = 0.34 + 0.02 * grain + 0.015 * med
    rough = lerp(rough, 0.22 + 0.028 * broad + 0.012 * grain, handled)
    rough = lerp(rough, 0.42 + 0.025 * med, thin * 0.8)
    rough = rough + np.clip(hair + hair2, 0, 1) * (0.11 - 0.2 * dense)
    rough = lerp(rough, 0.53 + 0.035 * med + 0.015 * fine, dense)
    rough = np.clip(rough, 0.18, 0.6)
    rough = lerp(rough, 0.72, verd)
    metal = 1 - np.maximum(ss(0.55, 1.0, dense), verd)
    return dict(color=col, h=h, rough=rough.astype(f32), metal=metal.astype(f32))
