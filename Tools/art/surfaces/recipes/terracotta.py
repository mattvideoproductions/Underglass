"""Wheel-thrown terracotta: fine sandy body, faint wide throwing rings, soft lime-bloom clouds,
a few pits and small chips showing brighter clay. No streaked grime."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 4, 2.0


def build(T):
    # form: wide faint rings (integer cycles so they wrap), a little hand wobble
    vw = T.y + T.noise(1, 90, 400, 2.0, su=2.0) * f32(3.0)
    ring = np.zeros((T.n, T.n), f32); r = T.rng(2)
    for cyc, a in ((5, 0.6), (9, 0.45), (15, 0.2)):
        ring += f32(a) * np.sin(vw * f32(2 * np.pi * cyc / T.T) + f32(r.uniform(0, 6.3))).astype(f32)
    ring *= np.clip(1 + T.noise(3, 60, 250, 1.8, su=2.0) * 0.35, 0.35, 1.6)
    sand = T.noise(5, 0.4, 2.4, 0.2)
    grit = T.noise(7, 1.6, 6.0, 0.6)
    body = T.noise(6, 10, 110, 1.9)
    h = ring * f32(0.62) + sand * f32(0.05) + grit * f32(0.022) + body * f32(0.11)

    def dots(k, m, dmin, dmax, power, jagk=0.6, kind=5):
        rr = T.rng(k)
        d = dmin + rr.random(m) ** power * (dmax - dmin)
        H, I, _, _ = T.stamp(rr.uniform(20, T.T - 20, m), rr.uniform(20, T.T - 20, m), rr.uniform(0, 6.3, m), d,
                             d * rr.uniform(0.55, 1.0, m), 0, rr.uniform(0.55, 1.0, m), kind=kind,
                             base=np.zeros((T.n, T.n), f32), jag=T.noise(k + 1, 2.0, 9, 1.0) * f32(jagk))
        return H, I
    pit, _ = dots(10, 420, 1.0, 5.5, 2.5)
    pinh, _ = dots(12, 3800, 0.4, 1.3, 2.0, 0.3)
    grog, gi = dots(14, 2600, 0.6, 3.0, 3.0, 0.4)
    chip, _ = dots(16, 22, 6.0, 19.0, 1.3, 0.55, kind=3)
    chipm = ss(0.02, 0.12, chip)
    pitd = T.blur(pit, 0.15)
    h -= pitd * f32(0.55) + pinh * f32(0.14)
    h += grog * f32(0.07)
    h -= chipm * (0.42 + 0.1 * grit + 0.05 * sand) * (0.55 + 0.45 * np.clip(chip * 1.6, 0, 1))

    # lime bloom: broad soft clouds, powdery, never a hard edge
    wx = T.noise(20, 14, 90, 1.7) * f32(9); wy = T.noise(21, 14, 90, 1.7) * f32(9)
    cloud = T.warp(T.noise(22, 45, 210, 2.2), wx, wy) + T.noise(23, 8, 45, 1.5) * f32(0.28)
    q = f32(np.quantile(cloud[::8, ::8], 0.68))
    bloom = ss(q - 0.9, q + 1.9, cloud)
    powder = ss(-1.6, 1.8, T.noise(24, 0.7, 7, 0.5) + T.noise(25, 4, 22, 1.2) * f32(0.7))
    lime = np.clip(bloom * (0.3 + 0.95 * powder), 0, 1) * (1 - chipm)
    h += lime * f32(0.035)
    h = h.astype(f32)

    # ---- colour
    tone = T.noise(30, 70, 300, 2.0); med = T.noise(31, 14, 80, 1.5)
    col = fill(T, lin(170, 103, 72))
    mix(col, lin(186, 121, 85), ss(-0.4, 1.7, tone))
    mix(col, lin(147, 85, 61), ss(0.0, 1.9, -tone + med * 0.4))
    mix(col, lin(182, 132, 98), ss(0.8, 2.4, med) * 0.45)
    mix(col, lin(130, 76, 57), ss(0.7, 2.4, T.noise(32, 70, 260, 2.1)) * 0.6)           # kiln flash
    mix(col, lin(146, 88, 64), np.clip(-ring * 0.7, 0, 1) * 0.32)                        # rings: faint in colour
    mix(col, lin(188, 128, 92), np.clip(ring * 0.7, 0, 1) * 0.2)
    fine = T.noise(33, 0.3, 1.6, 0.2)
    col *= (1 + 0.12 * fine[..., None] + 0.05 * grit[..., None]).astype(f32)
    mix(col, lin(204, 158, 118), ss(2.0, 2.8, T.noise(34, 0.5, 3, 0.3)) * 0.75)          # quartz sand
    mix(col, lin(100, 62, 48), ss(2.0, 2.8, T.noise(35, 0.5, 3, 0.3)) * 0.7)             # iron specks
    gm = ss(0.0, 0.3, grog) * (gi >= 0)
    pickg = pick(gi, T.rng(36).random(2600))
    mix(col, lin(192, 140, 104), gm * (pickg < 0.45) * 0.7)
    mix(col, lin(104, 66, 52), gm * (pickg > 0.75) * 0.7)
    cav = np.clip(pitd * 1.3 + pinh * 0.6, 0, 1)
    mix(col, lin(112, 66, 46), cav * 0.65)
    mix(col, lin(128, 100, 74), ss(0.6, 2.4, T.noise(37, 40, 220, 2.0)) * 0.2)           # soft handling dirt
    lc = fill(T, lin(210, 196, 178))
    mix(lc, lin(224, 216, 202), ss(-0.2, 1.6, fine))
    mix(lc, lin(190, 162, 140), ss(-0.3, 1.6, med))
    mix(col, lc, lime * 0.6)
    cc = fill(T, lin(196, 122, 84))                                                       # fresh break
    mix(cc, lin(208, 142, 102), ss(-0.3, 1.5, grit))
    mix(cc, lin(172, 102, 70), ss(0.2, 1.8, -grit + med * 0.3))
    cc *= (1 + 0.14 * sand[..., None]).astype(f32)
    mix(col, cc, chipm * 0.85)
    rim = np.clip(T.blur(chipm, 0.5) * 2.5, 0, 1) * (1 - chipm)
    mix(col, lin(108, 66, 48), rim * 0.65)

    rough = 0.8 + 0.055 * sand - 0.07 * ss(0, 2, tone) + 0.03 * body
    rough = lerp(rough, 0.95, np.clip(lime * 1.3 + cav, 0, 1))
    rough = lerp(rough, 0.9 + 0.03 * sand, chipm)
    return dict(color=col, h=h, rough=np.clip(rough, 0.7, 0.95).astype(f32), metal=0.0)
