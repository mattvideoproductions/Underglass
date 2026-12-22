"""Jute twine: three S-twisted plies (rising to the right along U), individual fibres lying across
them, stray hairs. Ply phase and thickness wander so the bands do not repeat within the tile."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 1, 2.0
PLIES, TWIST = 3, 2          # integers keep the helix periodic


def build(T):
    r = T.rng(1)
    wander = T.noise(2, 30, 80, 2.4) * f32(0.05) + T.noise(3, 6, 20, 1.6) * f32(0.006)
    ph = ((T.y * PLIES + T.x * TWIST) / f32(T.T) + wander).astype(f32)
    frac = ph % 1.0
    gap = np.clip(0.02 + T.noise(4, 20, 60, 2.0) * 0.012, 0.004, 0.05).astype(f32)
    t = np.clip((np.abs(frac - 0.5) * 2) / (1 - gap), 0, 1)        # 0 crown .. 1 groove
    ply = np.sqrt(np.clip(1 - t * t, 0, 1)).astype(f32)            # round strand section
    thick = np.clip(1 + T.noise(5, 25, 80, 2.0) * 0.16, 0.7, 1.3).astype(f32)

    def fibres(k, m, lmin, lmax, wmin, wmax, ang, ang_sd, bend):
        rr = T.rng(k)
        x, y = rr.uniform(0, T.T, m), rr.uniform(0, T.T, m)
        L = rr.uniform(lmin, lmax, m); w = rr.uniform(wmin, wmax, m)
        H, I, U, V = T.stamp(x, y, rr.normal(ang, ang_sd, m), L, w, rr.uniform(0, 1, m), 0.55, kind=2,
                             bend=rr.normal(0, bend, m), tilt=rr.normal(0, 0.18, m),
                             base=np.zeros((T.n, T.n), f32))
        return H, I, V
    # fibres run nearly along the cord, so they cross the slanting plies
    fh, fi, fv = fibres(6, 7600, 9, 28, 0.6, 1.25, 0.2, 0.08, 0.8)
    f2h, f2i, f2v = fibres(7, 2300, 6, 20, 0.4, 0.8, 0.1, 0.16, 1.2)
    top = (f2i >= 0) & (f2h + 0.25 > fh)
    fh = np.where(top, f2h + 0.25, fh); ids = np.where(top, f2i + 7600, fi); V = np.where(top, f2v, fv)
    hh, hi, hv = fibres(8, 170, 5, 18, 0.18, 0.32, 0.0, 1.0, 2.2)           # stray hairs
    hair = (hi >= 0).astype(f32) * np.sqrt(np.clip(1 - hv * hv, 0, 1)).astype(f32)
    lift = T.rng(9).uniform(0.6, 1.0, 170).astype(f32)[np.maximum(hi, 0)]
    sub = T.noise(10, 0.25, 1.5, 0.4, su=10.0)
    fine = T.noise(11, 0.15, 0.8, 0.2)

    h = ply * thick * f32(1.45) + fh * (0.17 + 0.16 * ply) + sub * f32(0.035) + fine * f32(0.008)
    h = h + hair * lift * f32(0.24)
    h = h.astype(f32)

    n = 7600 + 2300
    base = palette(r, [lin(162, 130, 86), lin(188, 158, 110), lin(134, 104, 68), lin(172, 146, 108), lin(150, 124, 92)], n)
    base[r.random(n) < 0.06] = lin(92, 70, 50)
    base[r.random(n) < 0.05] = lin(210, 190, 150)
    col = fill(T, lin(112, 86, 56))
    col = np.where((ids >= 0)[..., None], base[np.maximum(ids, 0)], col).astype(f32)
    mix(col, lin(98, 74, 48), ss(0.45, 1.0, np.abs(V)) * (ids >= 0) * 0.45)
    col *= (1 + 0.15 * sub[..., None] + 0.08 * fine[..., None]).astype(f32)
    col *= (1 + 0.07 * T.noise(12, 8, 40, 1.4)[..., None]).astype(f32)
    groove = ss(0.5, 1.0, t)
    col *= (1 - 0.55 * groove)[..., None].astype(f32)
    col *= (0.6 + 0.48 * ply)[..., None].astype(f32)
    hc = palette(r, [lin(196, 168, 122), lin(166, 136, 94), lin(212, 192, 154)], 170)
    mix(col, hc[np.maximum(hi, 0)], (hi >= 0) * 0.7)

    rough = 0.82 + 0.05 * sub + 0.035 * fine - 0.07 * ply + 0.1 * groove - 0.05 * hair
    return dict(color=col, ao=(0.55 + 0.45 * ply).astype(f32), h=h, rough=np.clip(rough, 0.7, 0.95).astype(f32), metal=0.0)
