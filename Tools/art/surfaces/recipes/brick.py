"""Hand-made red-brown bricks in lime mortar, stretcher courses offset by half.
Tile holds 2 bricks x 6 courses (brick face 376 x 111 game cm)."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 8, 12.0
NX, NY, JOINT = 2, 6, 23.0


def build(T):
    r = T.rng(1)
    bw, ch = T.T / NX, T.T / NY
    wx = T.noise(2, 10, 90, 1.6) * f32(2.6) + T.noise(3, 2, 10, 1.0) * f32(0.7)
    wy = T.noise(4, 10, 90, 1.6) * f32(2.6) + T.noise(5, 2, 10, 1.0) * f32(0.7)
    x, y = (T.x + wx).astype(f32), (T.y + wy).astype(f32)
    ys = y - f32(ch * 0.43)
    row = np.floor(ys / f32(ch)).astype(np.int32) % NY
    off = (np.arange(NY) % 2) * bw * 0.5 + r.uniform(-18, 18, NY) + bw * 0.21
    xs = x - off.astype(f32)[row]
    col_i = np.floor(xs / f32(bw)).astype(np.int32) % NX
    bid = row * NX + col_i
    nb = NX * NY
    lx = (xs % f32(bw)) - f32(bw / 2)
    ly = (ys % f32(ch)) - f32(ch / 2)

    def per(k, lo, hi):
        return T.rng(k).uniform(lo, hi, nb).astype(f32)[bid]
    ly = ly + lx * per(6, -0.008, 0.008) + per(7, -2.5, 2.5)
    hx = f32((bw - JOINT) / 2) + per(8, -6, 3)
    hy = f32((ch - JOINT) / 2) + per(9, -3.5, 2)
    rad = f32(9.0)
    qx, qy = np.abs(lx) - (hx - rad), np.abs(ly) - (hy - rad)
    sdf = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad   # <0 inside
    # knocked-off arrises
    chipn = T.noise(10, 5, 34, 1.3)
    sdf = sdf + np.clip(chipn - 0.7, 0, None) * f32(7.5)
    brick = ss(-0.8, 0.8, -sdf)
    inset = np.clip(-sdf, 0, None)
    arris = np.sqrt(np.clip(inset / 12.0, 0, 1))                  # rounded edge profile

    # brick body: creased, sandy, pitted
    fold = T.noise(11, 8, 70, 1.8, su=2.2)
    sandm = T.noise(12, 0.8, 5, 0.6)
    fine = T.noise(13, 0.4, 1.8, 0.2)
    face = T.noise(14, 30, 150, 2.0)

    def dots(k, m, dmin, dmax, pw, jagk):
        rr = T.rng(k)
        d = dmin + rr.random(m) ** pw * (dmax - dmin)
        H, I, _, _ = T.stamp(rr.uniform(0, T.T, m), rr.uniform(0, T.T, m), rr.uniform(0, 6.3, m), d,
                             d * rr.uniform(0.45, 1.0, m), 0, rr.uniform(0.4, 1.0, m), kind=5,
                             jag=T.noise(jagk, 1.0, 8, 1.0) * f32(0.3), base=np.zeros((T.n, T.n), f32))
        return H, I
    pit, _ = dots(20, 5000, 1.0, 14, 3.5, 21)
    incl, ii = dots(22, 1700, 1.2, 11, 4.0, 23)
    crease, _, _, _ = T.stamp(r.uniform(0, T.T, 90), r.uniform(0, T.T, 90), r.normal(0, 0.5, 90), r.uniform(8, 40, 90),
                              r.uniform(1.6, 4.5, 90), 0, 1, kind=1, bend=r.normal(0, 3, 90),
                              base=np.zeros((T.n, T.n), f32))

    bh = f32(8.4) + per(15, -1.1, 1.1) + lx * per(16, -0.006, 0.006) + ly * per(17, -0.02, 0.02)
    bh = bh * (0.55 + 0.45 * arris) + fold * f32(0.45) + face * f32(0.45) + sandm * f32(0.13) + fine * f32(0.04)
    bh -= T.blur(pit, 0.25) * f32(1.7) + crease * f32(0.9)
    bh += incl * f32(0.45)

    # mortar: sandy lime, weathered back, with grit
    mm = 26000
    gd = 0.9 + r.random(mm) ** 3 * 5.5
    grit, gi, _, _ = T.stamp(r.uniform(0, T.T, mm), r.uniform(0, T.T, mm), r.uniform(0, 6.3, mm), gd,
                             gd * r.uniform(0.6, 1, mm), 0, gd * 0.34, kind=5,
                             jag=T.noise(24, 0.8, 6, 0.8) * f32(0.2), base=np.zeros((T.n, T.n), f32))
    lump = T.noise(25, 5, 45, 1.5)
    mh = f32(2.6) + lump * f32(0.8) + sandm * f32(0.25) + grit * f32(0.6) + np.clip(1 - np.maximum(sdf, 0) / 12, 0, 1) * f32(1.0)
    # mortar smeared up onto some faces
    smear = cover(T.noise(26, 8, 60, 1.6) - inset * f32(0.09), 0.05, 0.25) * brick
    h = lerp(mh, bh, brick) + smear * f32(0.35)
    h = h.astype(f32)

    # ---- colour
    med = T.noise(30, 9, 80, 1.4); tone = T.noise(31, 40, 220, 1.7)
    cols = np.array([lin(150, 76, 54), lin(166, 90, 60), lin(128, 66, 52), lin(174, 108, 72), lin(108, 62, 54),
                     lin(156, 82, 56)], f32)
    order = T.rng(32).permutation(nb)
    bc = cols[order % len(cols)][bid].astype(f32)
    mix(bc, lin(92, 56, 54), ss(0.2, 1.9, tone + face * 0.3) * 0.7)            # burnt clamp ends
    mix(bc, lin(192, 130, 86), ss(0.3, 1.9, -tone + med * 0.4) * 0.65)
    mix(bc, lin(118, 58, 42), ss(0.3, 1.8, med) * 0.6)
    mix(bc, lin(184, 146, 106), ss(1.2, 2.4, T.noise(33, 3, 26, 1.0)) * 0.7)   # clay marl streaks
    bc *= (1 + 0.14 * sandm[..., None] + 0.07 * fine[..., None]).astype(f32)
    kind = pick(ii, T.rng(34).random(1700))
    inc = (ii >= 0) & (incl > 0.1)
    mix(bc, lin(76, 52, 46), inc * (kind < 0.55) * 0.8)
    mix(bc, lin(186, 156, 122), inc * (kind > 0.8) * 0.8)
    cav = np.clip(pit * 1.6 + crease * 0.8, 0, 1)
    mix(bc, lin(84, 46, 36), cav * 0.65)
    worn = ss(5.0, 0.5, inset)
    mix(bc, lin(184, 118, 84), worn * ss(-0.5, 1.2, med) * 0.5)

    mc = fill(T, lin(158, 146, 122))
    mix(mc, lin(176, 165, 142), ss(-0.2, 1.5, tone + lump * 0.3))
    mix(mc, lin(132, 118, 94), ss(0.0, 1.8, -lump + med * 0.4))
    gk = pick(gi, T.rng(35).random(mm))
    g = (gi >= 0) & (grit > 0.15)
    mix(mc, lin(112, 96, 76), g * (gk < 0.3))
    mix(mc, lin(196, 188, 170), g * (gk > 0.78))
    mix(mc, lin(150, 108, 76), g * ((gk >= 0.3) & (gk < 0.42)))
    mc *= (1 + 0.1 * sandm[..., None] + 0.05 * fine[..., None]).astype(f32)

    col = lerp(mc, bc, brick[..., None]).astype(f32)
    mix(col, lin(180, 168, 144), smear * 0.8)
    low = np.clip((T.blur(h, 7) - h) * 0.7, 0, 1)
    grime = ss(0.0, 2.0, T.noise(36, 20, 170, 1.6) + T.noise(37, 1.5, 12, 0.9) * f32(0.4))
    mix(col, lin(72, 62, 46), grime * (0.2 + 0.55 * low))
    mix(col, lin(62, 74, 34), cover(T.noise(38, 12, 120, 1.6) + low * 2.0 + sandm * 0.4, 0.045, 0.7) * (1 - brick * 0.65) * 0.75)
    bloom = cover(T.noise(39, 40, 220, 1.9) + T.noise(40, 1, 9, 0.7) * f32(0.45), 0.08, 1.0) * brick
    mix(col, lin(204, 190, 176), bloom * ss(-0.8, 1.2, sandm) * 0.38)

    rough = 0.82 + 0.05 * sandm - 0.09 * ss(0.3, 2, face) * brick
    rough = lerp(rough, 0.94, np.clip(1 - brick + bloom + smear, 0, 1))
    rough = lerp(rough, 0.55, inc * (kind < 0.55) * 1.0)
    return dict(color=col, h=h, rough=np.clip(rough, 0.55, 0.95).astype(f32), metal=0.0)
