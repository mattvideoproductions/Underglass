"""Grain coordinate system shared by the two woods: rings run along U, parting round knots."""
import numpy as np
from lib import f32, ss


def grain_field(T, knots, wander_cm=9.0, wiggle_cm=1.2):
    """Returns (vg, knot_r): warped across-grain coordinate (cm) and normalised knot radius field."""
    vg = T.y + T.noise(1, 90, 500, 2.0, su=3.0) * f32(wander_cm) + T.noise(2, 12, 90, 1.6, su=4.0) * f32(wiggle_cm)
    kr = np.full((T.n, T.n), 9.0, f32)
    jit = T.noise(3, 4, 40, 1.4)
    for ku, kv, rl, rw in knots:   # centre, half length, half width (cm)
        du = ((T.x - ku + T.T / 2) % T.T - T.T / 2).astype(f32)
        dv = ((T.y - kv + T.T / 2) % T.T - T.T / 2).astype(f32)
        r = np.sqrt((du / rl) ** 2 + (dv / rw) ** 2) + jit * f32(0.06)
        kr = np.minimum(kr, r)
        push = np.sign(dv) * f32(rw * 1.6) * np.exp(-(du / (rl * 2.2)) ** 2) * np.exp(-np.abs(dv) / (rw * 2.2))
        vg -= push
    return vg.astype(f32), kr


def rings(T, k, vg, mean_cm):
    """Irregular periodic growth rings. returns (phase 0..1 inside ring, ring id)."""
    r = T.rng(k)
    m = int(round(T.T / mean_cm))
    w = np.exp(r.normal(0, 0.45, m)); e = np.concatenate([[0], np.cumsum(w)]); e *= T.T / e[-1]
    t = np.interp(vg % T.T, e, np.arange(m + 1)).astype(f32)
    return t % 1.0, np.minimum(t.astype(np.int32), m - 1)
