"""Weathered grey-brown pine: raised latewood, eroded earlywood, checks, old green paint in the pores."""
import numpy as np
from lib import *
from recipes.wood_common import grain_field, rings

TILE_M, RELIEF_CM = 6, 4.0


def build(T):
    r = T.rng(10)
    knots = [(130, 150, 42, 21), (455, 395, 30, 15), (330, 505, 13, 8)]
    vg, kr = grain_field(T, knots)
    t, rid = rings(T, 11, vg, 19.0)
    late = ss(0.45, 0.72, t) * (1 - ss(0.9, 0.99, t))          # hard dense band, stands proud
    strength = T.rng(12).uniform(0.45, 1.0, rid.max() + 1).astype(f32)[rid]
    late *= strength

    # fibres: drawn straight, then bent with the grain
    fib = T.sample(T.noise(13, 0.35, 3.0, 0.6, su=28.0), T.x, vg)
    fib2 = T.sample(T.noise(14, 1.5, 12.0, 1.0, su=18.0), T.x, vg)
    fine = T.noise(15, 0.3, 1.5, 0.3)

    # checks: long splits along the grain, thick in the middle, fine at the ends
    def cracks(k, m, lmin, lmax, wmin, wmax):
        rr = T.rng(k)
        L = rr.uniform(0, 1, m) ** 2 * (lmax - lmin) + lmin
        H, I, U, V = T.stamp(rr.uniform(0, T.T, m), rr.uniform(0, T.T, m), rr.normal(0, 0.012, m), L,
                             rr.uniform(wmin, wmax, m), 0, rr.uniform(0.4, 1.0, m), kind=1,
                             bend=rr.normal(0, 0.8, m), base=np.zeros((T.n, T.n), f32))
        return H
    cr = np.maximum(cracks(16, 110, 30, 220, 0.7, 2.2), cracks(17, 900, 5, 40, 0.3, 0.8) * f32(0.6))
    cr = T.sample(cr, T.x, vg + T.sample(T.noise(18, 8, 60, 1.6, su=3.0), T.x, vg) * f32(0.25))

    # knots
    knot = 1 - ss(0.85, 1.15, kr)
    kring = 0.5 + 0.5 * np.sin(kr * 24 + fib2 * 1.4)
    kang = T.noise(19, 2, 14, 1.0)
    kcrack = (1 - ss(0.0, 0.28, np.abs(kang))) * ss(0.05, 0.3, kr) * (1 - ss(0.7, 0.95, kr))

    # weathering: whole zones eroded more than others
    zone = T.noise(20, 60, 260, 1.8, su=2.0)
    h = late * f32(1.25) + fib * f32(0.16) + fib2 * f32(0.14) + fine * f32(0.05)
    h += T.noise(21, 40, 300, 2.0) * f32(0.35) + zone * f32(0.1)
    h += knot * (0.5 + kring * 0.45) - kcrack * knot * 0.9
    h -= cr * f32(2.2)

    # old green paint: survives low (earlywood, pores) in islands, flaked edges
    isl = T.sample(T.noise(22, 20, 170, 1.6, su=4.5) + T.noise(23, 3, 20, 0.9, su=5.0) * f32(0.5), T.x, vg)
    keep = isl - late * 2.1 - fib * 0.45 - knot * 1.0 + fine * 0.1
    paint = cover(keep, 0.23, 0.07)
    ghost = cover(keep, 0.45, 0.5) * (1 - late)                 # thin stain left in pores
    pores = ss(0.35, 1.4, -fib + fine * 0.5)
    cf1, cf2, _ = T.worley(T.points(24, 7, spacing_v=5), x=T.x + fib2 * f32(1.0), y=vg)
    craze = (1 - ss(0.1, 0.7, cf2 - cf1)) * paint
    h += paint * f32(0.22) - craze * f32(0.14)
    h = h.astype(f32)

    # ---- colour
    tone = T.noise(30, 70, 400, 1.6, su=3.0)
    med = T.noise(31, 8, 60, 1.2, su=6.0)
    ringt = T.rng(32).normal(0, 1, rid.max() + 1).astype(f32)[rid]
    col = fill(T, lin(146, 130, 108))                            # earlywood
    mix(col, lin(160, 150, 134), ss(-0.2, 1.4, tone))            # silvered
    mix(col, lin(140, 112, 82), ss(0.3, 1.8, -tone + med * 0.4)) # warmer, less exposed
    mix(col, lin(97, 80, 62), late * (0.8 + 0.1 * ringt))
    mix(col, lin(172, 164, 148), ss(0.4, 2.0, fib) * 0.55)       # bleached fibre tips
    mix(col, lin(82, 68, 54), ss(0.4, 2.2, -fib) * 0.65)
    mix(col, lin(108, 96, 80), ss(0.5, 2.0, med) * 0.45)
    mildew = ss(0.9, 2.2, T.noise(33, 2, 30, 1.3, su=2.0) + zone * 0.6)
    mix(col, lin(72, 68, 60), mildew * 0.6)
    mix(col, lin(52, 40, 30), np.clip(cr * 1.6, 0, 1))
    mix(col, lin(118, 88, 62), (1 - ss(0.9, 1.9, kr)) * 0.6)
    mix(col, lin(96, 62, 40), knot * 0.85)
    mix(col, lin(50, 32, 22), knot * np.clip(kring * 0.7 + (1 - ss(0.1, 0.5, kr)) * 0.6 + kcrack, 0, 1))
    mix(col, lin(98, 112, 86), ghost * pores * 0.55)
    pc = fill(T, lin(82, 108, 80))
    mix(pc, lin(124, 141, 112), ss(-0.3, 1.5, T.noise(34, 6, 80, 1.3)))  # chalked
    mix(pc, lin(62, 82, 62), ss(0.6, 2.0, -fib + med * 0.3) * 0.7)
    mix(col, pc, paint * (0.93 - 0.3 * ss(0.8, 2.0, fine)))
    mix(col, lin(56, 54, 36), craze * 0.6)
    col *= (1 + 0.09 * fine[..., None] + 0.06 * T.white(35)[..., None]).astype(f32)

    rough = 0.74 + 0.07 * fib - 0.1 * late + 0.06 * ss(0, 2, tone) + 0.04 * fine
    rough = lerp(rough, 0.58 + 0.1 * ss(-1, 2, med), paint)
    rough = lerp(rough, 0.9, np.clip(cr * 2 + mildew * 0.5, 0, 1))
    rough = np.clip(rough, 0.55, 0.9)
    return dict(color=col, h=h, rough=rough.astype(f32), metal=0.0)
