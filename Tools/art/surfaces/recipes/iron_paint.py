"""Cast iron: thick dark green paint crazed and flaked off over orange rust, rust runs, rubbed steel."""
import numpy as np
from lib import *
from recipes.metal_common import scratches

TILE_M, RELIEF_CM = 4, 1.5


def build(T):
    r = T.rng(1)
    cast = T.noise(2, 2.5, 14, 1.0)             # sand-cast orange peel
    grit = T.noise(3, 0.4, 2.0, 0.4)
    und = T.noise(4, 30, 180, 2.0)
    wx = T.noise(5, 6, 40, 1.8) * f32(1.3) + T.noise(30, 1.5, 6, 1.0) * f32(0.25)
    wy = T.noise(6, 6, 40, 1.8) * f32(1.3) + T.noise(31, 1.5, 6, 1.0) * f32(0.25)
    x, y = (T.x + wx).astype(f32), (T.y + wy).astype(f32)

    # flaking: whole polygonal chips of paint are either there or gone
    dmg = T.noise(7, 22, 150, 1.7) + T.noise(8, 4, 22, 1.0) * f32(0.35)
    pts = T.points(9, 7.0)
    f1, f2, ci = T.worley(pts, x=x, y=y)
    cval = T.sample(dmg, pts[:, 0].astype(f32)[None, :], pts[:, 1].astype(f32)[None, :])[0]
    cval = (cval + T.rng(10).normal(0, 0.3, len(pts))).astype(f32)
    q = f32(np.quantile(cval, 0.73))
    gone = (cval[ci] > q).astype(f32)
    # small nicks too
    m = 1500
    nick, _, _, _ = T.stamp(r.uniform(0, T.T, m), r.uniform(0, T.T, m), r.uniform(0, 6.3, m),
                            0.8 + r.random(m) ** 3 * 5, 0.5 + r.random(m) ** 3 * 3, 0, 1, kind=5,
                            jag=T.noise(11, 0.5, 4, 0.7) * f32(0.4), base=np.zeros((T.n, T.n), f32))
    gone = np.maximum(gone, (nick > 0.15).astype(f32))
    gone = T.blur(gone, 0.14)
    paint = 1 - ss(0.3, 0.7, gone)
    near = T.blur(gone, 2.2)                                   # proximity to a bare patch
    lift = np.clip(near * 2.4, 0, 1) * paint
    craze = (1 - ss(0.08, 0.45, f2 - f1)) * paint * ss(0.02, 0.22, T.blur(gone, 7.0))

    # rust: scaly nodules, blisters under paint
    g1, g2, gi = T.worley(T.points(12, 2.6), x=x, y=y)
    nod = np.clip(1 - g1 / f32(2.4), 0, 1) * T.rng(13).random(gi.max() + 1).astype(f32)[gi]
    scale = T.noise(14, 1.5, 14, 0.9)
    bm = 900
    near_i = T.sample(T.blur(gone, 6.0), r.uniform(0, T.T, bm * 6).astype(f32)[None, :], r.uniform(0, T.T, bm * 6).astype(f32)[None, :])
    br = T.rng(15)
    bx, by = br.uniform(0, T.T, bm), br.uniform(0, T.T, bm)
    bd = 1.2 + br.random(bm) ** 2 * 7
    blist, _, _, _ = T.stamp(bx, by, br.uniform(0, 6.3, bm), bd, bd * br.uniform(0.7, 1, bm), 0, br.uniform(0.3, 1, bm),
                             kind=5, jag=T.noise(16, 1, 6, 1.0) * f32(0.15), base=np.zeros((T.n, T.n), f32))
    blist *= paint * ss(-0.3, 1.2, T.noise(17, 25, 120, 1.6))

    sc = scratches(T, 18, 700, 3, 40, 0.3, 0.1, 1.2, 1.5)
    orange = cast * f32(0.035) + grit * f32(0.008) + und * f32(0.08)
    h = orange + paint * f32(0.42) + lift * f32(0.13) - craze * f32(0.14) + blist * f32(0.2)
    h += (1 - paint) * (nod * 0.16 + scale * 0.045 + grit * 0.014)
    h -= sc * f32(0.07)
    h = h.astype(f32)

    tone = T.noise(20, 40, 220, 1.7); med = T.noise(21, 7, 60, 1.3)
    pc = fill(T, lin(44, 72, 54))
    mix(pc, lin(62, 90, 68), ss(0.0, 1.7, tone))                                 # chalking
    mix(pc, lin(34, 60, 47), ss(0.5, 2.0, -med))
    mix(pc, lin(84, 106, 84), ss(1.4, 2.6, T.noise(22, 4, 35, 1.1) + tone * 0.4) * 0.5)
    pc *= (1 + 0.07 * grit[..., None] + 0.05 * cast[..., None]).astype(f32)
    dust = ss(0.0, 2.0, T.noise(23, 15, 120, 1.6) + T.noise(24, 1, 8, 0.8) * f32(0.5))
    mix(pc, lin(120, 108, 84), dust * 0.17)
    mix(pc, lin(20, 30, 24), craze * 0.8)

    rc = fill(T, lin(102, 62, 42))
    mix(rc, lin(70, 43, 32), ss(-0.2, 1.4, scale))
    mix(rc, lin(130, 82, 50), ss(0.2, 1.7, -scale + med * 0.3))
    mix(rc, lin(52, 34, 28), ss(0.6, 2.0, T.noise(25, 9, 60, 1.4)))
    mix(rc, lin(164, 112, 66), ss(0.45, 0.8, nod) * 0.6)
    rc *= (1 + 0.16 * grit[..., None]).astype(f32)

    col = lerp(rc, pc, paint[..., None]).astype(f32)
    edge = np.clip(1 - np.abs(gone - 0.34) * 3.6, 0, 1)
    mix(col, lin(116, 128, 100), edge * ss(-0.4, 0.8, med) * 0.45)               # primer at chip edge
    halo = lift * ss(-0.3, 1.2, T.noise(26, 1.5, 14, 1.0))
    mix(col, lin(108, 62, 34), halo * 0.75)
    run = np.zeros((T.n, T.n), f32)                                              # runs go down (+row)
    src = 1 - paint
    for d in range(1, 15):
        np.maximum(run, np.roll(src, int(round(d * 2.4 / T.px)), 0) * f32(1 - d / 15), out=run)
    run = T.blur(run, 1.0, 2.5) * ss(0.3, 2.0, T.noise(27, 2, 22, 1.2, sv=7.0)) * ss(-0.2, 1.0, T.noise(29, 12, 60, 1.4)) * paint
    mix(col, lin(112, 70, 42), run * 0.65)
    mix(col, lin(150, 90, 46), ss(0.4, 1.0, blist) * ss(0.4, 1.6, med) * 0.8)

    rubbed = np.clip(sc * 1.8, 0, 1) * ss(0.2, 0.9, sc + paint * 0.3)
    mix(col, lin(150, 143, 134), rubbed * 0.85)

    rough = 0.4 + 0.06 * med + 0.04 * grit
    rough = lerp(rough, 0.6, dust)
    rough = lerp(0.84 + 0.05 * scale - 0.08 * ss(0.5, 1.8, T.noise(28, 9, 60, 1.4)), rough, paint)
    rough = lerp(rough, 0.75, np.clip(run + halo, 0, 1))
    rough = lerp(rough, 0.34, rubbed)
    metal = ss(0.3, 0.7, rubbed)
    return dict(color=col, h=h, rough=np.clip(rough, 0.3, 0.92).astype(f32), metal=metal.astype(f32))
