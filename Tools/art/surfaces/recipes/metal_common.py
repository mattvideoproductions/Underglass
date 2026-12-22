"""Shared bits for the metals: scratch layers and dents."""
import numpy as np
from lib import *


def scratches(T, k, m, lmin, lmax, w, ang_mean=0.0, ang_sd=3.0, bend=1.0):
    """Fine scratch mask 0..1 (depth-like), wrapped. ang_sd large = any direction."""
    r = T.rng(k)
    L = lmin + r.random(m) ** 3 * (lmax - lmin)
    H, _, _, _ = T.stamp(r.uniform(0, T.T, m), r.uniform(0, T.T, m), r.normal(ang_mean, ang_sd, m), L,
                         w * r.uniform(0.6, 1.6, m), 0, r.uniform(0.25, 1.0, m), kind=1,
                         bend=r.normal(0, bend, m), base=np.zeros((T.n, T.n), f32))
    return H


def dents(T, k, m, dmin, dmax):
    r = T.rng(k)
    d = dmin + r.random(m) ** 2.5 * (dmax - dmin)
    H, _, _, _ = T.stamp(r.uniform(0, T.T, m), r.uniform(0, T.T, m), r.uniform(0, 6.3, m), d,
                         d * r.uniform(0.5, 1.0, m), 0, r.uniform(0.3, 1.0, m), kind=5,
                         jag=T.noise(k + 1, 2, 9, 1.2) * f32(0.2), base=np.zeros((T.n, T.n), f32))
    return T.blur(H, 0.25)
