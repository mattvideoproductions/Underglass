"""Cushion moss: domed colonies built from thousands of small leafy shoots, dark depths, bright tips."""
import numpy as np
from lib import *

TILE_M, RELIEF_CM = 3, 16.0


def build(T):
    r = T.rng(1)
    # ---- form: cushions of varied size over a damp mat
    cp = T.points(2, 43, 0.85)
    crad = r.uniform(29, 41, len(cp)); chei = crad * r.uniform(0.3, 0.55, len(cp))
    wx = T.noise(3, 12, 70, 1.6) * f32(7); wy = T.noise(4, 12, 70, 1.6) * f32(7)
    cush = np.zeros((T.n, T.n), f32); cid = np.zeros((T.n, T.n), np.int32)
    dome = np.zeros((T.n, T.n), f32)
    px, py = (T.x + wx).astype(f32), (T.y + wy).astype(f32)
    for i, (c, R, H) in enumerate(zip(cp, crad, chei)):
        du = (px - f32(c[0]) + T.T / 2) % T.T - T.T / 2
        dv = (py - f32(c[1]) + T.T / 2) % T.T - T.T / 2
        d = np.clip(1 - (du * du + dv * dv) / f32(R * R), 0, 1)
        z = f32(H) * np.sqrt(d)
        m = z > cush; cush[m] = z[m]; cid[m] = i; dome[m] = d[m]
    ci = lambda x, y: ((y / T.px).astype(int) % T.n, (x / T.px).astype(int) % T.n)

    # ---- shoots
    sp = T.points(5, 4.9, 1.0)
    ns = len(sp)
    iy, ix = ci(sp[:, 0], sp[:, 1])
    sz = cush[iy, ix] + r.uniform(0, 1.3, ns)
    scush = cid[iy, ix]
    ssize = r.uniform(0.75, 1.3, ns)
    # lean: leaves on a cushion flank spread outwards
    nl = 17
    sidx = np.repeat(np.arange(ns), nl)
    m = len(sidx)
    k = np.tile(np.arange(nl), ns)
    ang = k * 2.39996 + r.uniform(0, 6.3, ns)[sidx] + r.normal(0, 0.25, m)
    age = k / (nl - 1)                                        # 0 outer/old .. 1 inner/young
    L = (4.6 - 2.6 * age) * ssize[sidx] * r.uniform(0.8, 1.25, m)
    W = L * r.uniform(0.24, 0.34, m)
    x = sp[sidx, 0] + np.cos(ang) * L * 0.46
    y = sp[sidx, 1] + np.sin(ang) * L * 0.46
    z = sz[sidx] + age * 1.5
    hh = W * 0.55
    tilt = 0.3 + 0.8 * age + r.uniform(-0.2, 0.3, m)        # tips lift

    # loose mat underneath so there are no holes
    mm = 90000
    mx, my = r.uniform(0, T.T, mm), r.uniform(0, T.T, mm)
    iy, ix = ci(mx, my)
    mz = cush[iy, ix] - r.uniform(0.8, 3.2, mm)
    mang = r.uniform(0, 6.3, mm); mL = r.uniform(2.5, 5.5, mm)

    X = np.concatenate([mx, x]); Y = np.concatenate([my, y]); A = np.concatenate([mang, ang])
    LL = np.concatenate([mL, L]); WW = np.concatenate([mL * 0.2, W]); Z = np.concatenate([mz, z])
    HH = np.concatenate([mL * 0.1, hh]); TI = np.concatenate([np.full(mm, 0.3), tilt])
    base = (cush - 4.0 + T.noise(6, 2, 20, 1.0) * f32(0.6)).astype(f32)
    H, I, U, V = T.stamp(X, Y, A, LL, WW, Z, HH, kind=1, bend=r.normal(0, 0.45, len(X)), tilt=TI, base=base)

    # ---- spore stalks and dew
    ms = 170
    clump = T.points(20, 75, 1.0); pick_c = r.integers(0, len(clump), ms)
    sx = clump[pick_c, 0] + r.normal(0, 9, ms); sy = clump[pick_c, 1] + r.normal(0, 9, ms)
    sa = r.uniform(0, 6.3, ms); sl = r.uniform(9, 19, ms)
    iy, ix = ci(sx, sy); stz = H[iy, ix] + 1.0
    st, si, su_, _ = T.stamp(sx, sy, sa, sl, 0.45, stz, 0.5, kind=2, bend=r.normal(0, 1.0, ms), tilt=1.0)
    cx = sx + np.cos(sa) * sl * 0.52; cy = sy + np.sin(sa) * sl * 0.52
    cap, ki, ku, _ = T.stamp(cx, cy, sa + r.normal(0, 0.4, ms), r.uniform(2.6, 4.0, ms), r.uniform(1.2, 1.7, ms),
                             stz + 0.9, 1.0, kind=0)
    md = 700
    dx, dy = r.uniform(0, T.T, md), r.uniform(0, T.T, md)
    dd = 0.9 + r.random(md) ** 3 * 3.6
    iy, ix = ci(dx, dy); dz = H[iy, ix] - dd * 0.15
    dw, di, du_, dv_ = T.stamp(dx, dy, 0, dd, dd, dz, dd * 0.5, kind=0)

    stm = (si >= 0) & (st > H); H = np.where(stm, st, H)
    capm = (ki >= 0) & (cap > H); H = np.where(capm, cap, H)
    dew = (di >= 0) & (dw > H); H = np.where(dew, dw, H)

    # ---- colour
    n = len(X)
    mat = I >= 0
    isleaf = I >= mm
    shoot = np.concatenate([np.zeros(mm, int), sidx])
    ck = r.random(len(cp))
    cushion_cols = np.array([lin(94, 114, 34), lin(78, 104, 34), lin(110, 122, 38), lin(70, 98, 40), lin(96, 108, 42)], f32)
    base_c = cushion_cols[(ck * 5).astype(int)] * r.uniform(0.8, 1.2, len(cp)).astype(f32)[:, None]
    scol = base_c[scush] * r.uniform(0.85, 1.18, ns)[:, None]
    dead = r.random(ns) < 0.008 + 0.15 * (ck[scush] > 0.93)
    scol[dead] = lin(128, 92, 46) * r.uniform(0.7, 1.2, dead.sum())[:, None]
    lc = np.empty((n, 3), f32)
    lc[:mm] = palette(r, [lin(44, 52, 20), lin(70, 66, 28), lin(88, 62, 30), lin(30, 36, 16)], mm)
    lc[mm:] = scol[sidx] * (0.72 + 0.55 * age[:, None]) * r.uniform(0.85, 1.15, m)[:, None]
    col = fill(T, lin(34, 34, 18))
    col = np.where(mat[..., None], lc[np.maximum(I, 0)], col).astype(f32)
    tip = ss(0.0, 0.95, U) * isleaf
    mix(col, col * f32([2.1, 1.9, 1.15]), tip * 0.75)
    mix(col, lin(186, 188, 112), ss(0.72, 0.98, U) * isleaf * 0.6)             # pale hair points
    midrib = (1 - ss(0.04, 0.18, np.abs(V))) * isleaf
    mix(col, col * f32([1.35, 1.2, 0.8]), midrib * 0.6)
    col *= (1 + 0.14 * T.noise(30, 0.35, 1.6, 0.2)[..., None]).astype(f32)
    mix(col, col * f32([1.25, 1.15, 0.7]), ss(0.3, 1.8, T.noise(31, 40, 140, 1.6)) * 0.7)
    mix(col, lin(130, 72, 36), stm * 0.95)
    capc = fill(T, lin(150, 92, 38))
    mix(capc, lin(96, 108, 44), ss(0.0, 1.5, T.noise(32, 10, 60, 1.2)))
    mix(col, capc, capm * 1.0)
    depth = T.blur(dome, 1.5)
    col *= (0.34 + 0.9 * ss(0.0, 0.75, depth))[..., None]
    mix(col, col * f32([1.3, 1.25, 0.9]), ss(0.45, 0.9, depth) * tip * 0.8)
    # soil specks and fallen crumbs
    speck = ss(2.1, 2.8, T.noise(33, 0.8, 4, 0.4))
    mix(col, lin(120, 96, 66), speck * 0.8)

    mix(col, col * f32(1.3) + f32(0.02), dew * 0.7)
    mix(col, f32([0.6, 0.65, 0.6]), dew * (1 - ss(0.1, 0.35, np.hypot(du_ + 0.4, dv_ + 0.35))) * 0.7)
    rough = 0.82 - 0.14 * tip + 0.05 * T.noise(34, 1, 8, 0.6)
    rough = np.clip(rough, 0.6, 0.95)
    rough = np.where(dew, 0.06, rough)
    rough = np.where(capm, 0.45, rough)

    return dict(color=col, h=H.astype(f32), rough=rough.astype(f32), metal=0.0)
