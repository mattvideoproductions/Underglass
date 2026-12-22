"""Oiled dark oak: ring-porous grain with open pores, ray flecks, worn pale and polished on the ridges."""
import numpy as np
from lib import *
from recipes.wood_common import grain_field, rings
from recipes.metal_common import scratches, dents

TILE_M, RELIEF_CM = 6, 4.0


def build(T):
    r = T.rng(1)
    vg, kr = grain_field(T, [(420, 190, 26, 12)], wander_cm=18.0, wiggle_cm=1.4)
    # flat-sawn figure: a long arch (cathedral) that pushes the rings apart and together
    vg = (vg + T.noise(21, 150, 600, 2.4, su=2.6) * f32(22.0)).astype(f32)
    t, rid = rings(T, 2, vg, 27.0)
    porous = T.rng(22).uniform(0.25, 1.0, rid.max() + 1).astype(f32)[rid]
    early = (1 - ss(0.22, 0.46, t)) * porous                 # porous spring wood
    late = ss(0.3, 0.7, t)
    fib = T.sample(T.noise(3, 0.35, 3.0, 0.6, su=30.0), T.x, vg)
    fib2 = T.sample(T.noise(4, 2.0, 18.0, 1.1, su=20.0), T.x, vg)
    fine = T.noise(5, 0.3, 1.4, 0.2)

    def pores(k, m, lmin, lmax, wmin, wmax):
        rr = T.rng(k)
        H, _, _, _ = T.stamp(rr.uniform(0, T.T, m), rr.uniform(0, T.T, m), 0, rr.uniform(lmin, lmax, m),
                             rr.uniform(wmin, wmax, m), 0, rr.uniform(0.4, 1.0, m), kind=1,
                             base=np.zeros((T.n, T.n), f32))
        return H
    # drawn straight, bent with the grain; big vessels only live in early wood
    big = T.sample(pores(6, 46000, 1.2, 6.0, 0.6, 1.7), T.x, vg) * early
    small = T.sample(pores(7, 40000, 0.8, 3.0, 0.35, 0.7), T.x, vg)
    rays = T.sample(pores(8, 6500, 2.0, 11.0, 0.5, 1.4), T.x, vg)
    big = big.astype(f32)

    rr = T.rng(9); m = 70
    cr, _, _, _ = T.stamp(rr.uniform(0, T.T, m), rr.uniform(0, T.T, m), rr.normal(0, 0.01, m), rr.uniform(15, 130, m),
                          rr.uniform(0.6, 1.6, m), 0, rr.uniform(0.5, 1, m), kind=1, bend=rr.normal(0, 0.8, m),
                          base=np.zeros((T.n, T.n), f32))
    cr = T.sample(cr, T.x, vg)
    sc = scratches(T, 10, 600, 3, 45, 0.3, 0.2, 0.7, 2.0)
    dn = dents(T, 11, 120, 2, 14)

    knot = 1 - ss(0.85, 1.15, kr)
    kring = 0.5 + 0.5 * np.sin(kr * 22 + fib2)
    und = T.noise(12, 50, 300, 2.0)
    h = late * f32(0.35) + fib * f32(0.07) + fib2 * f32(0.1) + und * f32(0.3) + fine * f32(0.012)
    h -= big * f32(0.75) + small * f32(0.22) + cr * f32(2.4) + sc * f32(0.14) + dn * f32(0.35)
    h += knot * (0.3 + 0.3 * kring)
    h = h.astype(f32)

    wear = ss(0.1, 1.8, T.noise(13, 35, 220, 1.7, su=2.5) + late * 0.5 + fib2 * 0.25 + und * 0.3)
    tone = T.noise(14, 60, 400, 1.7, su=3.0); med = T.noise(15, 7, 60, 1.2, su=8.0)
    ringt = T.rng(16).normal(0, 1, rid.max() + 1).astype(f32)[rid]
    col = fill(T, lin(76, 50, 32))
    mix(col, lin(98, 68, 42), ss(-0.3, 1.5, med + ringt * 0.3))
    mix(col, lin(54, 36, 24), early * 0.5)
    mix(col, lin(56, 38, 27), ss(0.2, 1.8, -tone))
    mix(col, lin(94, 62, 40), ss(0.5, 2.0, tone + med * 0.3) * 0.5)
    mix(col, lin(40, 27, 19), ss(0.3, 2.0, -fib) * 0.6)
    mix(col, lin(108, 76, 48), ss(0.6, 2.2, fib) * 0.45)
    mix(col, lin(140, 106, 70), np.clip(rays * 1.3, 0, 1) * 0.45)
    pale = fill(T, lin(138, 108, 76))
    mix(pale, lin(124, 94, 66), ss(-0.3, 1.5, med))
    mix(col, pale, wear * (0.3 + 0.45 * late) * ss(-1.2, 0.8, fib + fine * 0.3))
    mix(col, lin(34, 22, 15), np.clip(big * 1.6 + small * 0.8, 0, 1) * 0.85)
    mix(col, lin(128, 108, 82), np.clip(big * 1.4, 0, 1) * ss(1.0, 2.2, T.noise(17, 12, 90, 1.5)) * 0.6)  # wax/dust in pores
    mix(col, lin(64, 40, 26), knot * 0.85)
    mix(col, lin(30, 20, 14), knot * np.clip(kring * 0.6 + (1 - ss(0.1, 0.45, kr)), 0, 1))
    mix(col, lin(20, 14, 10), np.clip(cr * 1.8, 0, 1))
    mix(col, lin(140, 108, 76), np.clip(sc * 1.4, 0, 1) * 0.4)
    ringstain = ss(1.3, 2.4, T.noise(18, 20, 140, 1.8))                       # old water marks
    mix(col, lin(58, 50, 44), ringstain * 0.45)
    col *= (1 + 0.07 * fine[..., None] + 0.06 * T.white(19)[..., None]).astype(f32)

    rough = 0.66 + 0.04 * fib - 0.08 * ss(-0.5, 1.5, tone)
    rough = lerp(rough, 0.56, wear * late)
    rough = lerp(rough, 0.85, np.clip(big * 1.5 + cr * 2 + ringstain * 0.6 + dn * 0.5, 0, 1))
    rough = rough + 0.1 * ss(0.5, 2.0, T.noise(20, 10, 90, 1.5))
    return dict(color=col, h=h, rough=np.clip(rough, 0.55, 0.9).astype(f32), metal=0.0)
