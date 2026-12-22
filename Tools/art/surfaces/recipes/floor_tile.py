"""Worn Victorian encaustic floor tiles, cream and slate blue, 4x4 tiles of 3 m, dirt-filled joints.
The motif turns through each 2x2 block so quarter circles meet as rosettes."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 12, 6.0
NT, JOINT = 4, 6.0


def build(T):
    r = T.rng(1)
    S = T.T / NT
    wx = T.noise(2, 8, 80, 1.6) * f32(0.8); wy = T.noise(3, 8, 80, 1.6) * f32(0.8)
    x, y = (T.x + wx + f32(S * 0.5)).astype(f32), (T.y + wy + f32(S * 0.5)).astype(f32)
    tx = np.floor(x / f32(S)).astype(np.int32) % NT
    ty = np.floor(y / f32(S)).astype(np.int32) % NT
    tid = ty * NT + tx
    nt = NT * NT

    def per(k, lo, hi):
        return T.rng(k).uniform(lo, hi, nt).astype(f32)[tid]
    lx = (x % f32(S)) - f32(S / 2) + per(4, -1.2, 1.2)
    ly = (y % f32(S)) - f32(S / 2) + per(5, -1.2, 1.2)
    ang = per(6, -0.006, 0.006)
    lx, ly = lx + ly * ang, ly - lx * ang
    half = f32(S / 2 - JOINT / 2)
    edge = half - np.maximum(np.abs(lx), np.abs(ly))           # >0 inside the tile
    edge = edge - np.clip(T.noise(7, 2.5, 22, 1.2) - 1.0, 0, None) * f32(5.0)   # edge spalls
    tile = ss(-0.5, 0.6, edge)

    # ---- encaustic motif, mirrored per 2x2 block; (a,b) 0..1 with origin at the block centre
    a = lx / f32(S) + 0.5; b = ly / f32(S) + 0.5
    a = np.where(tx % 2 == 0, a, 1 - a); b = np.where(ty % 2 == 0, b, 1 - b)
    a = 1 - a; b = 1 - b                                        # corner (0,0) = shared corner
    bx = T.noise(8, 1, 7, 1.0) * f32(0.0022); a = a + bx; b = b + T.noise(9, 1, 7, 1.0) * f32(0.0022)
    aa = f32(T.px / S)

    def fil(d):                                                # signed distance (tile units) -> coverage
        return 1 - ss(-aa, aa, d)
    d0 = np.hypot(a, b)
    d1 = np.hypot(1 - a, 1 - b)
    ring = fil(np.abs(d0 - 0.80) - 0.055)
    thin = fil(np.abs(d0 - 0.93) - 0.018)
    u, v = (a + b) * f32(0.7071), (a - b) * f32(0.7071)        # u along the diagonal
    petal = fil(np.hypot((u - 0.40) / 0.27, v / 0.11) - 1) * 1
    side = np.maximum(fil(np.hypot((a - 0.40) / 0.22, (b - 0.075) / 0.085) - 1),
                      fil(np.hypot((b - 0.40) / 0.22, (a - 0.075) / 0.085) - 1))
    hub = fil(d0 - 0.13)
    hubin = fil(d0 - 0.07)
    corner = fil(d1 - 0.25) - fil(d1 - 0.17) + fil(d1 - 0.09)
    diam = fil(np.abs(a - 0.5 - 0.17) + np.abs(b - 0.5 - 0.17) - 0.075)
    pat = np.clip(ring + thin + petal + side + hub - hubin + np.clip(corner, 0, 1) + diam, 0, 1).astype(f32)
    red = np.clip(fil(np.hypot((u - 0.40) / 0.16, v / 0.05) - 1) + hubin + fil(d1 - 0.09), 0, 1).astype(f32)

    # ---- wear
    wear = ss(-0.2, 1.8, T.noise(10, 60, 260, 1.8) + T.noise(11, 5, 40, 1.3) * f32(0.4))
    grain = T.noise(12, 0.8, 5, 0.6); fine = T.noise(13, 0.5, 2.4, 0.2)
    dish = T.noise(14, 70, 300, 2.0)

    def dots(k, m, dmin, dmax, pw):
        rr = T.rng(k)
        d = dmin + rr.random(m) ** pw * (dmax - dmin)
        H, _, _, _ = T.stamp(rr.uniform(0, T.T, m), rr.uniform(0, T.T, m), rr.uniform(0, 6.3, m), d,
                             d * rr.uniform(0.45, 1.0, m), 0, rr.uniform(0.3, 1.0, m), kind=5,
                             jag=T.noise(k + 1, 1.2, 9, 1.0) * f32(0.3), base=np.zeros((T.n, T.n), f32))
        return H
    pit = dots(20, 5200, 1.2, 12, 4.0)
    m = 650
    scr, _, _, _ = T.stamp(r.uniform(0, T.T, m), r.uniform(0, T.T, m), r.uniform(0, 6.3, m),
                           6 + r.random(m) ** 3 * 80, r.uniform(0.35, 1.1, m), 0, r.uniform(0.3, 1, m), kind=1,
                           bend=r.normal(0, 3, m), base=np.zeros((T.n, T.n), f32))
    # a few cracks: Worley borders, only across some tiles
    c1, c2, _ = T.worley(T.points(24, 240, 1.0), x=x + T.noise(25, 30, 120, 2.0) * f32(3) + T.noise(37, 2, 12, 1.0) * f32(0.5), y=y + T.noise(26, 30, 120, 2.0) * f32(3) + T.noise(38, 2, 12, 1.0) * f32(0.5))
    crack = (1 - ss(0.2, 1.3, c2 - c1)) * tile * ss(0.6, 1.0, T.noise(27, 90, 300, 2.0))

    th = f32(4.6) + per(15, -0.35, 0.35) + lx * per(16, -0.003, 0.003) + ly * per(17, -0.003, 0.003)
    th = th - np.clip(1 - edge / 7.0, 0, 1) ** 2 * f32(0.9) + dish * f32(0.15) + grain * f32(0.035) + fine * f32(0.012)
    th -= T.blur(pit, 0.2) * f32(0.8) + scr * f32(0.09) + crack * f32(1.6)
    th -= wear * (1 - pat) * f32(0.14)                          # the softer body wears faster
    dirt = T.noise(28, 2, 24, 1.1); clod = T.noise(29, 1, 7, 0.6)
    gh = f32(1.7) + dirt * f32(0.55) + clod * f32(0.3)
    h = lerp(gh, th, tile)
    h = np.where(tile > 0.5, np.maximum(h, 0.5), h).astype(f32)

    # ---- colour
    med = T.noise(30, 9, 90, 1.4); tone = T.noise(31, 40, 240, 1.7)
    shade = per(32, -1, 1)
    slate = fill(T, lin(74, 90, 104))
    mix(slate, lin(94, 108, 118), ss(-0.3, 1.5, tone + shade * 0.6))
    mix(slate, lin(54, 66, 80), ss(0.0, 1.8, med - shade * 0.5))
    mix(slate, lin(100, 104, 100), ss(1.0, 2.4, T.noise(33, 3, 30, 1.0)) * 0.6)
    cream = fill(T, lin(192, 174, 138))
    mix(cream, lin(206, 192, 158), ss(-0.3, 1.5, tone - shade * 0.5))
    mix(cream, lin(176, 150, 108), ss(0.1, 1.8, med + shade * 0.4))
    col = slate
    mix(col, cream, pat * (0.97 - 0.3 * wear * ss(-0.3, 1.5, med)))
    mix(col, lin(152, 82, 60), red)
    body = ss(2.0, 3.0, T.noise(34, 1, 6, 0.4))
    mix(col, lin(208, 196, 170), body * (1 - pat) * 0.6)         # flecks in the clay body
    mix(col, lin(104, 84, 62), body * pat * 0.55)
    col *= (1 + 0.09 * grain[..., None] + 0.05 * fine[..., None]).astype(f32)
    mix(col, lin(160, 152, 136), wear * (0.3 + 0.2 * ss(-0.5, 1.5, grain)) * ss(-0.8, 1.2, med))  # abraded haze
    mix(col, lin(186, 176, 156), np.clip(scr * 1.4, 0, 1) * 0.45)
    mix(col, lin(130, 112, 86), np.clip(pit * 1.6, 0, 1) * 0.55)
    mix(col, lin(66, 54, 40), crack * 0.9)
    near = np.clip(1 - edge / 22.0, 0, 1)
    grime = ss(-0.2, 2.0, T.noise(35, 15, 150, 1.5) + dirt * f32(0.5))
    mix(col, lin(100, 82, 56), np.clip(near * near * 0.75 + grime * 0.34, 0, 1) * tile)
    soil = fill(T, lin(76, 62, 46))
    mix(soil, lin(112, 96, 72), ss(0.0, 1.6, dirt))
    mix(soil, lin(46, 38, 28), ss(0.0, 1.6, -dirt))
    mix(soil, lin(70, 82, 38), cover(T.noise(36, 20, 160, 1.6) + clod * f32(0.4), 0.25, 0.6))
    soil *= (1 + 0.2 * clod[..., None]).astype(f32)
    col = lerp(soil, col, tile[..., None]).astype(f32)

    rough = 0.42 + 0.05 * grain + 0.06 * shade + 0.28 * wear + 0.2 * ss(0.3, 1.8, grime)
    rough = lerp(rough, 0.82, np.clip(scr + pit + crack + near * near, 0, 1))
    rough = lerp(0.93, rough, tile)
    return dict(color=col, h=h, rough=np.clip(rough, 0.3, 0.95).astype(f32), metal=0.0)
