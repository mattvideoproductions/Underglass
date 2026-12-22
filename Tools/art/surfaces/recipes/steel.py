"""Galvanised steel sheet: soft zinc spangle crystals (15-40 cm) with feathery dendrites, dull
zinc oxide, scratches, a few chips bleeding rust downwards."""
import numpy as np
from lib import *
from recipes.metal_common import scratches, dents

TILE_M, RELIEF_CM = 2, 0.5


def build(T):
    r = T.rng(1)
    wx = T.noise(2, 3, 22, 1.4) * f32(0.6) + T.noise(3, 0.8, 3, 0.8) * f32(0.2)
    wy = T.noise(4, 3, 22, 1.4) * f32(0.6) + T.noise(5, 0.8, 3, 0.8) * f32(0.2)
    x, y = (T.x + wx).astype(f32), (T.y + wy).astype(f32)
    pts = T.points(6, 24.0, 1.0)
    f1, f2, ci = T.worley(pts, x=x, y=y)
    nc = len(pts)

    def per(k, lo, hi):
        return T.rng(k).uniform(lo, hi, nc).astype(f32)[ci]
    half = f32(T.T / 2); tt = f32(T.T)
    du = (x - pts[:, 0].astype(f32)[ci] + half) % tt - half
    dv = (y - pts[:, 1].astype(f32)[ci] + half) % tt - half
    theta = per(7, 0, np.pi / 3)
    arm = np.round((np.arctan2(dv, du) - theta) / f32(np.pi / 3))
    phi = theta + arm * f32(np.pi / 3)
    along = du * np.cos(phi) + dv * np.sin(phi)
    across = np.abs(-du * np.sin(phi) + dv * np.cos(phi))
    c, s = f32(np.cos(0.96)), f32(np.sin(0.96))                 # side branches at 55 degrees
    bu = along * c + across * s + per(8, 0, T.T)
    bv = -along * s + across * c + per(9, 0, T.T)
    feather = T.sample(T.noise(10, 0.7, 3.2, 0.5, su=7.0), bu, bv)
    spine = np.exp(-(across / f32(0.7)) ** 2).astype(f32) * np.exp(-along / f32(14.0)).astype(f32)
    del along, across, bu, bv, phi, arm
    edge = f2 - f1
    joint = 1 - ss(0.1, 1.4, edge)

    und = T.noise(11, 45, 150, 2.2)
    fine = T.noise(12, 0.15, 0.8, 0.1)
    tilt = du * per(13, -0.0022, 0.0022) + dv * per(14, -0.0022, 0.0022)
    tilt = T.blur(tilt.astype(f32), 0.6)

    sc = scratches(T, 15, 620, 3, 34, 0.14, 0.12, 0.45, 0.5)
    sc2 = scratches(T, 17, 110, 6, 60, 0.24, 0.0, 3.0, 2.0)
    deep = scratches(T, 19, 9, 25, 80, 0.45, 0.6, 1.0, 2.5)
    dn = dents(T, 21, 26, 2.5, 13)

    # chips through the zinc, kept clear of the tile edge
    m = 8
    cx, cy = r.uniform(20, T.T - 20, m), r.uniform(15, T.T - 60, m)
    d = 2.0 + r.random(m) ** 1.5 * 8.0
    chip, _, _, _ = T.stamp(cx, cy, r.uniform(0, 6.3, m), d, d * r.uniform(0.45, 0.9, m), 0, 1, kind=5,
                            jag=T.noise(23, 0.5, 4, 0.8) * f32(0.6), base=np.zeros((T.n, T.n), f32))
    chipm = ss(0.05, 0.25, chip)
    speck_n = 46                                               # pinpoint rust round the chips
    pi = r.integers(0, m, speck_n)
    pd = 0.35 + r.random(speck_n) ** 3 * 1.6
    sp, _, _, _ = T.stamp(cx[pi] + r.normal(0, 4.5, speck_n), cy[pi] + r.normal(0, 4.5, speck_n), 0, pd, pd, 0, 1,
                          kind=0, base=np.zeros((T.n, T.n), f32))
    chipm = np.maximum(chipm, ss(0.2, 0.7, sp))
    drip = np.zeros((T.n, T.n), f32)                            # bleed runs down (+row)
    steps = 40
    reach = 36.0
    for i in range(1, steps + 1):
        np.maximum(drip, np.roll(chipm, int(round(i * reach / steps / T.px)), 0) * f32((1 - i / (steps + 1)) ** 1.4), out=drip)
    drip = T.blur(T.sample(drip, T.x + T.noise(32, 3, 20, 1.6) * f32(1.1), T.y + 0), 0.8, 1.6) * ss(-1.3, 0.9, T.noise(24, 1.0, 9, 1.0, sv=9.0))
    drip = np.clip(drip * 1.25, 0, 1) * (1 - chipm)
    halo = np.clip(T.blur(chipm, 1.3) * 2.6, 0, 1) * (1 - chipm)

    h = und * f32(0.045) + tilt + feather * f32(0.0028) + spine * f32(0.008) - joint * f32(0.011)
    h -= sc * f32(0.014) + sc2 * f32(0.022) + deep * f32(0.07) + dn * f32(0.09)
    h -= chipm * (0.075 - 0.028 * T.noise(25, 0.6, 3, 0.6))
    h += halo * f32(0.008) + fine * f32(0.0016)
    h = h.astype(f32)

    tone = per(26, -1, 1)
    blot = T.noise(27, 16, 90, 1.8); med = T.noise(28, 2.5, 18, 1.0)
    col = fill(T, lin(178, 182, 181))
    mix(col, lin(196, 201, 201), np.clip(tone, 0, 1) * 0.5)
    mix(col, lin(160, 164, 162), np.clip(-tone, 0, 1) * 0.5)
    col *= (1 + 0.055 * feather[..., None] + 0.028 * fine[..., None] + 0.018 * med[..., None]).astype(f32)
    mix(col, lin(208, 212, 211), spine * 0.45)
    mix(col, lin(146, 150, 148), joint * 0.4)
    oxide = cover(blot + med * f32(0.3) - und * f32(0.3), 0.16, 1.3)         # chalky zinc carbonate
    mix(col, lin(180, 178, 168), oxide * 0.45)
    mix(col, lin(128, 124, 112), ss(1.3, 3.0, T.noise(29, 22, 120, 1.9)) * 0.25)     # grime
    bare = np.clip(sc * 0.8 + sc2 * 1.0 + deep * 1.3, 0, 1)
    mix(col, lin(214, 214, 208), bare * 0.6)
    mix(col, lin(140, 114, 90), drip * 0.7)
    mix(col, lin(136, 92, 58), halo * 0.7)
    rc = fill(T, lin(110, 62, 36))
    mix(rc, lin(72, 42, 30), ss(-0.4, 1.3, T.noise(30, 0.8, 6, 0.8)))
    mix(rc, lin(154, 94, 50), ss(0.4, 1.8, fine))
    mix(col, rc, chipm)

    rough = 0.36 + 0.055 * per(31, -1, 1) + 0.045 * feather + 0.012 * med
    rough = rough + joint * 0.05 + spine * -0.05
    rough = lerp(rough, 0.6, oxide * 0.8)
    rough = lerp(rough, 0.24, bare)
    rough = lerp(rough, 0.62, np.clip(drip + halo, 0, 1))
    rough = lerp(rough, 0.86, chipm)
    metal = 1 - np.clip(chipm + 0.7 * halo + 0.55 * drip, 0, 1)
    return dict(color=col, h=h, rough=np.clip(rough, 0.18, 0.9).astype(f32), metal=metal.astype(f32))
