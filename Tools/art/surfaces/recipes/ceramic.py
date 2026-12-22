"""Cream glazed earthenware: pooled glaze, stained crazing, iron specks, pinholes, a couple of chips."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 4, 0.5


def build(T):
    r = T.rng(1)
    peel = T.noise(2, 9, 45, 1.6)
    wave = T.noise(3, 50, 220, 2.0, su=2.0)

    def craze(k, spacing, width, warp_amp):
        wx = T.noise(k + 1, 14, 80, 1.8) * f32(warp_amp); wy = T.noise(k + 2, 14, 80, 1.8) * f32(warp_amp)
        f1, f2, ci = T.worley(T.points(k, spacing, 1.0), x=(T.x + wx).astype(f32), y=(T.y + wy).astype(f32))
        return (1 - ss(width * 0.25, width, f2 - f1)).astype(f32), ci
    c1, ci = craze(10, 52, 0.75, 2.4)
    c2, ci2 = craze(20, 19, 0.55, 1.2)
    s1 = ss(-0.9, 1.1, T.noise(30, 20, 120, 1.6))               # how far each line has taken stain
    s2 = ss(0.0, 1.6, T.noise(31, 25, 140, 1.7))
    line = np.clip(c1 * (0.35 + 0.65 * s1) + c2 * s2 * 0.75, 0, 1)

    def dots(k, m, dmin, dmax, pw, jagk=0.25, margin=0.0):
        rr = T.rng(k)
        d = dmin + rr.random(m) ** pw * (dmax - dmin)
        # margin keeps big sharp features off the tile edge (the seam gate reads one there as a step)
        H, _, _, _ = T.stamp(rr.uniform(margin, T.T - margin, m), rr.uniform(margin, T.T - margin, m), rr.uniform(0, 6.3, m), d,
                             d * rr.uniform(0.6, 1.0, m), 0, rr.uniform(0.35, 1.0, m), kind=5,
                             jag=T.noise(k + 1, 0.6, 5, 0.8) * f32(jagk), base=np.zeros((T.n, T.n), f32))
        return H
    iron = dots(40, 420, 0.5, 4.2, 4.0)
    tiny = dots(42, 4200, 0.3, 1.0, 2.0)
    pin = dots(44, 420, 0.5, 1.8, 2.0, 0.1)
    chip = dots(46, 4, 9, 26, 1.0, 1.4, margin=40.0)
    chipm = T.blur(ss(0.05, 0.16, chip), 0.3)
    m = 320
    sc, _, _, _ = T.stamp(r.uniform(0, T.T, m), r.uniform(0, T.T, m), r.uniform(0, 6.3, m), 4 + r.random(m) ** 3 * 45,
                          r.uniform(0.25, 0.7, m), 0, r.uniform(0.3, 1, m), kind=1, bend=r.normal(0, 2, m),
                          base=np.zeros((T.n, T.n), f32))
    grain = T.noise(48, 0.5, 4, 0.5)

    h = peel * f32(0.022) + wave * f32(0.07) - line * f32(0.022) + iron * f32(0.012) - T.blur(pin, 0.15) * f32(0.12)
    h = h - chipm * (0.34 + 0.03 * grain) - sc * f32(0.008)
    h = h.astype(f32)

    tone = T.noise(50, 50, 280, 1.8); med = T.noise(51, 10, 70, 1.4)
    cell = T.rng(52).normal(0, 1, ci.max() + 1).astype(f32)[ci]
    col = fill(T, lin(214, 201, 170))
    mix(col, lin(224, 214, 188), ss(-0.3, 1.5, tone))
    mix(col, lin(198, 178, 136), ss(0.1, 1.9, -wave + med * 0.3))            # thicker pooled glaze
    mix(col, lin(204, 186, 150), ss(0.4, 2.0, med) * 0.5)
    mix(col, lin(186, 164, 122), ss(0.6, 1.8, cell) * ss(0.0, 1.5, tone * -1 + med) * 0.55)   # stained panes
    col *= (1 + 0.022 * grain[..., None]).astype(f32)
    halo = np.clip(T.blur(line, 0.9) * 3.0, 0, 1) * s1
    mix(col, lin(178, 148, 102), halo * 0.45)
    mix(col, lin(112, 86, 56), line * 0.85)
    ih = np.clip(T.blur(iron, 0.8) * 2.5, 0, 1)
    mix(col, lin(164, 128, 82), ih * 0.55)
    mix(col, lin(92, 66, 46), ss(0.05, 0.4, iron) * 0.9)
    mix(col, lin(118, 98, 74), ss(0.1, 0.4, tiny) * 0.75)
    mix(col, lin(100, 84, 62), ss(0.1, 0.5, pin))
    grime = ss(0.4, 2.2, T.noise(53, 15, 130, 1.6) + T.noise(54, 1.5, 10, 0.8) * f32(0.5))
    mix(col, lin(140, 122, 90), grime * 0.3)
    bis = fill(T, lin(160, 116, 84))
    mix(bis, lin(150, 112, 82), ss(-0.3, 1.5, grain))
    mix(bis, lin(196, 168, 134), ss(0.3, 1.8, med))
    rim = np.clip(T.blur(chipm, 0.6) * 3, 0, 1) * (1 - chipm)
    mix(col, lin(128, 104, 74), rim * 0.55)
    mix(col, bis, chipm)

    rough = 0.11 + 0.012 * peel + 0.04 * ss(0.3, 2.0, med)
    rough = rough + 0.17 * ss(0.2, 1.8, T.noise(55, 8, 70, 1.4, sv=1.8))       # smears
    rough = lerp(rough, 0.34, grime)
    rough = lerp(rough, 0.35, np.clip(line + sc * 1.3 + pin, 0, 1))
    rough = np.clip(rough, 0.08, 0.35)
    rough = lerp(rough, 0.78 + 0.04 * grain, chipm)
    return dict(color=col, h=h, rough=rough.astype(f32), metal=0.0)
