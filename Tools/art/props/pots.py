"""Turned things: terracotta pots and shards, saucer, teacup, jar, cloche."""
import math
import numpy as np
import lib
from lib import asset, lathe, sweep, sheet, ring_hulls, disc_hull, ur, TAU


def pot_dims(D, H):
    Rr = D / 2
    return dict(D=D, H=H, Rr=Rr, rim_h=H * 0.165, body=Rr * 0.915, base=Rr * 0.66, t=max(0.19, D * 0.047),
                rim_t=max(0.27, D * 0.068), hole=max(0.22, D * 0.063))


def throw_wobble(p, seed, round_amt=0.005, rings=0.0045, lean=0.004):
    """Hand thrown: slightly oval, leaning, with faint throwing ridges."""
    V = p.V
    th = np.arctan2(V[:, 1], V[:, 0])
    r = np.hypot(V[:, 0], V[:, 1])
    f1, f2 = ur(0, TAU), ur(0, TAU)
    k = 1 + round_amt * np.cos(2 * th + f1) + round_amt * 0.6 * np.cos(3 * th + f2)
    k += rings / np.maximum(r, 0.5) * np.sin(V[:, 2] * 11 + 2.5 * lib.vnoise(V * 0.7, seed)) * (r > 0.6)
    V[:, 0] *= k
    V[:, 1] *= k
    a = ur(0, TAU)
    V[:, 0] += lean * V[:, 2] * math.cos(a)
    V[:, 1] += lean * V[:, 2] * math.sin(a)


def pot_part(d, n, sp):
    H, Rr, rh, body, base, t, rt, hole = d['H'], d['Rr'], d['rim_h'], d['body'], d['base'], d['t'], d['rim_t'], d['hole']
    loop = [(hole, H * 0.022), (base * 0.74, H * 0.022), (base * 0.8, 0.0), (base * 0.95, 0.0), (base, H * 0.035),
            (body, H - rh - 0.02), (Rr - 0.015, H - rh + 0.04), (Rr, H - rh + 0.14), (Rr, H - 0.11), (Rr - 0.06, H - 0.012),
            (Rr - rt * 0.55, H), (Rr - rt * 0.93, H - 0.035), (Rr - rt, H - 0.14), (body - t * 0.94, H - rh - 0.12),
            (base - t * 0.9, t * 1.45), (base - t * 1.5, t * 1.08), (hole + 0.05, t * 1.08), (hole, t * 0.95)]
    p = lathe(loop, 'terracotta', n=n, sp=sp, rad=0.05, k=3, closed=True)
    return p


def pot_hulls(d, n=16):
    H, Rr, rh, body, base, t, rt, hole = d['H'], d['Rr'], d['rim_h'], d['body'], d['base'], d['t'], d['rim_t'], d['hole']
    mid_r, mid_z = (base + body) / 2, (H - rh) / 2
    out = ring_hulls([(base - t, t), (base, 0.02), (mid_r, mid_z), (mid_r - t, mid_z)], n)
    out += ring_hulls([(mid_r - t, mid_z), (mid_r, mid_z), (body, H - rh), (body - t, H - rh)], n)
    out += ring_hulls([(body - t, H - rh), (Rr, H - rh), (Rr, H - 0.02), (Rr - rt, H - 0.02)], n)
    out += ring_hulls([(hole, H * 0.022), (base - t * 0.4, 0.0), (base - t, t * 1.08), (hole, t * 1.08)], 8)
    return out


def finish_pot(p, seed, D):
    throw_wobble(p, seed)
    p.warp(0.006 * D, 0.45, seed=seed)
    p.chips(0.05 + 0.012 * D, freq=1.9, seed=seed, cover=0.16, c0=2.5, c1=11)
    p.pits(0.028, freq=3.6, seed=seed + 1, cover=0.035)
    p.rough(0.006, 5.0, seed=seed + 2)
    return p


def make_pot(D, H, n, sp, seed):
    d = pot_dims(D, H)
    return finish_pot(pot_part(d, n, sp), seed, D), pot_hulls(d), d


def _pot(D, H, n, sp):
    p, h, d = make_pot(D, H, n, sp, int(D * 10))
    return [p], h, (f'Terracotta pot, wall {d["t"]:.2f}, open top, drain hole diameter {2 * d["hole"]:.2f} m. '
                    'Hollow collision.')


@asset('SM_PotLarge', ground=1.6)
def pot_large():
    return _pot(7.2, 6.8, 176, 0.095)


@asset('SM_PotMedium', ground=1.2)
def pot_medium():
    return _pot(5.3, 5.05, 150, 0.085)


@asset('SM_PotSmall', ground=0.9)
def pot_small():
    return _pot(3.4, 3.3, 120, 0.065)


# ------------------------------------------------------------------ shards
def jag1d(n, amp, seed_pts=7):
    """Fracture line: a few big facets plus fine grain."""
    x = np.linspace(0, 1, n)
    big = np.interp(x, np.linspace(0, 1, seed_pts), [ur(-1, 1) for _ in range(seed_pts)])
    fine = np.interp(x, np.linspace(0, 1, seed_pts * 3), [ur(-0.11, 0.11) for _ in range(seed_pts * 3)])
    return amp * (big + fine)


def shard_part(th0, th1, pa_fn, pb_fn, ns, nt, ja, jb, jp0, jp1):
    """A piece of the medium pot: grid in (angle, distance along the wall from floor centre)."""
    d = pot_dims(5.3, 5.05)
    H, Rr, rh, body, base, t, rt = d['H'], d['Rr'], d['rim_h'], d['body'], d['base'], d['t'], d['rim_t']
    mid = [(0.0, t * 0.6), (base - t * 0.9, t * 0.6), (base - t * 0.45, t * 1.2), (body - t / 2, H - rh - 0.05), (body - t / 2, H - 0.12)]
    P = lib.resample(mid, 0.05)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    L = s[-1]
    M = np.zeros((ns, nt, 3))
    T = np.zeros((ns, nt))
    band = Rr - (body - t)  # rim thickness measured from the inner face
    u = np.linspace(0, 1, ns)
    v = np.linspace(0, 1, nt)
    for i in range(ns):
        pa, pb = pa_fn(u[i], L) + jp0[i], pb_fn(u[i], L) + jp1[i]
        pb = min(pb, L)
        for j in range(nt):
            p = pa + (pb - pa) * v[j]
            r = np.interp(p, s, P[:, 0])
            z = np.interp(p, s, P[:, 1])
            th = th0 + ja[j] + (th1 + jb[j] - th0 - ja[j]) * u[i]
            T[i, j] = t + (band - t) * float(lib.smooth01(H - rh - 0.12, H - rh + 0.16, np.array(z))) * (r > 1.9)
            r += (T[i, j] - t) / 2
            M[i, j] = (r * math.cos(th), r * math.sin(th), z)
    part = sheet(M, T, 'terracotta', rim=3, ofac=0.16)
    # the floor of the pot is flat: map it from above, not round the axis
    off = (ur(0, 4), ur(0, 4))
    part.UV = [part.V[f][:, :2] + off if np.ptp(part.V[f, 2]) < 0.35 * max(np.ptp(part.V[f, 0]), np.ptp(part.V[f, 1])) and part.V[f, 2].max() < t * 1.5
               else uv for f, uv in zip(part.F, part.UV)]
    return part, ns, nt


def patch_hulls(part, ns, nt, a=4, b=3):
    top = part.V[:ns * nt].reshape(ns, nt, 3)
    bot = part.V[ns * nt:2 * ns * nt].reshape(ns, nt, 3)
    out = []
    ii = np.linspace(0, ns - 1, a + 1).astype(int)
    jj = np.linspace(0, nt - 1, b + 1).astype(int)
    for k in range(a):
        for l in range(b):
            sl = (slice(ii[k], ii[k + 1] + 1, 4), slice(jj[l], jj[l + 1] + 1, 4))
            pts = []
            for G in (top, bot):
                pts.append(G[sl].reshape(-1, 3))
                pts.append(G[[ii[k], ii[k + 1]]][:, [jj[l], jj[l + 1]]].reshape(-1, 3))
                pts.append(G[ii[k + 1], sl[1]])
                pts.append(G[sl[0], jj[l + 1]])
            out.append(np.concatenate(pts))
    return out


def rest(part, mode):
    """Lay a shard down: 'bowl' = hollow side up, 'arch' = hollow side down."""
    N = part.normals()
    ns_nt = len(part.V)
    c = part.V.mean(0)
    th = math.atan2(c[1], c[0])
    part.rot('Z', -th)  # piece faces +X
    part.rot('Y', math.pi / 2 if mode == 'bowl' else -math.pi / 2)


def _finish_shard(part, ns, nt, mode, seed):
    throw_wobble(part, seed, rings=0.005, lean=0)
    part.chips(0.06, freq=3.0, seed=seed, cover=0.2, c0=4, c1=16)
    part.rough(0.008, 6.0, seed=seed + 1)
    part.pits(0.025, freq=3.6, seed=seed + 2, cover=0.04)
    if mode:
        rest(part, mode)
    part.V[:, :2] -= (part.V[:, :2].max(0) + part.V[:, :2].min(0)) / 2
    part.V[:, 2] -= part.V[:, 2].min()
    return [part], patch_hulls(part, ns, nt, 8, 5)


@asset('SM_PotShard_B', ground=0.6)
def shard_b():
    ns, nt = 80, 56
    p, ns, nt = shard_part(0, math.radians(128), lambda u, L: 2.0 + 0.7 * u, lambda u, L: 5.6 - 1.1 * abs(u - 0.35),
                           ns, nt, jag1d(nt, 0.13), jag1d(nt, 0.11), jag1d(ns, 0.3), jag1d(ns, 0.28))
    parts, hulls = _finish_shard(p, ns, nt, 'arch', 4)
    return parts, hulls, 'Curved wall piece, hollow side down: the ball can roll under the arch.'


@asset('SM_PotShard_C', ground=0.6)
def shard_c():
    ns, nt = 96, 56
    p, ns, nt = shard_part(0, math.radians(155), lambda u, L: 0.45 + 0.5 * math.sin(u * 3.1),
                           lambda u, L: 2.4 + 1.4 * min(1, max(0, 1 - abs(u - 0.3) / 0.3) * 1.25) + 0.35 * lib.smooth01(0.6, 0.66, np.array(u)) * (1.6 - u),
                           ns, nt, jag1d(nt, 0.07), jag1d(nt, 0.07), jag1d(ns, 0.14, 9), jag1d(ns, 0.2, 9))
    parts, hulls = _finish_shard(p, ns, nt, None, 5)
    return parts, hulls, 'Base of a broken pot with two jagged wall tongues, sitting upright.'


def stack_hulls(i):
    """Outer pot: walls and base. Middle pot: only its rim shows. Inner pot: walls, rim and floor, so the mouth is hollow."""
    d = pot_dims(5.3, 5.05)
    H, Rr, rh, body, base, t = d['H'], d['Rr'], d['rim_h'], d['body'], d['base'], d['t']
    rim = ring_hulls([(body - t, H - rh), (Rr, H - rh), (Rr, H), (body - t, H)], 12)
    if i == 1:
        return rim
    wall = ring_hulls([(base - t, 0.0), (base, 0.0), (body, H - rh), (body - t, H - rh)], 12)
    return rim + wall + [disc_hull(base - t * 0.5, 0.0, t * 1.2, 12)]


@asset('SM_PotStack', ground=1.2)
def pot_stack():
    parts, hulls = [], []
    for i in range(3):
        p, _, d = make_pot(5.3, 5.05, 132, 0.11, 70 + i)
        roll = ur(0, TAU)
        tilt = ur(-0.012, 0.012)
        M = np.array(lib.Matrix.Rotation(math.pi / 2, 3, 'Y')) @ np.array(lib.Matrix.Rotation(tilt, 3, 'X')) \
            @ np.array(lib.Matrix.Rotation(roll, 3, 'Z'))
        off = np.array((i * 1.42, 0, 0))
        p.V = p.V @ M.T + off
        p.dirt = 0.04 * (2 - i)
        parts.append(p)
        hulls += lib.xform_hulls(stack_hulls(i), M, off)
    parts, hulls, _ = lib.pivot_bottom(parts, hulls)
    return parts, hulls, 'Three medium pots nested, lying on their side; mouth of the stack faces +X.'


@asset('SM_Saucer', ground=0.4)
def saucer():
    prof = [(0, 0.13), (2.15, 0.13), (2.28, 0.0), (2.66, 0.0), (2.82, 0.12), (3.0, 0.86), (2.95, 0.98), (2.76, 0.98), (2.62, 0.86),
            (2.5, 0.38), (2.2, 0.3), (0, 0.3)]
    p = lathe(prof, 'terracotta', n=160, sp=0.09, rad=0.07)
    finish_pot(p, 12, 4.0)
    p.dirt = 0.05
    hulls = [disc_hull(2.55, 0.0, 0.3, 20, r1=2.6)] + ring_hulls([(2.55, 0.28), (2.82, 0.1), (3.0, 0.95), (2.65, 0.95)], 20)
    return [p], hulls, 'Shallow terracotta saucer.'


@asset('SM_Teacup', ground=0.5)
def teacup():
    prof = [(0, 0.17), (0.66, 0.17), (0.73, 0.0), (0.93, 0.0), (1.0, 0.14), (1.17, 0.45), (1.27, 1.0), (1.3, 1.6), (1.38, 1.98),
            (1.355, 2.05), (1.29, 2.05), (1.24, 1.93), (1.17, 1.55), (1.14, 1.0), (0.98, 0.52), (0.62, 0.34), (0, 0.32)]
    p = lathe(prof, 'ceramic', n=120, sp=0.06, rad=0.035)
    throw_wobble(p, 4, round_amt=0.004, rings=0.0, lean=0.002)
    # one chip out of the rim, showing the unglazed body
    p.chips(0.015, freq=4, cover=0.1)
    V = p.V
    a = np.angle(np.exp(1j * (np.arctan2(V[:, 1], V[:, 0]) - math.atan2(-1.22, -0.55))))
    u = np.abs(a) / 0.24 + 0.22 * lib.vnoise(np.stack([a * 16, a * 0, a * 0], 1), 5)
    cap = 2.07 - 0.15 * np.clip(1 - u, 0, 1) ** 0.6
    hit = V[:, 2] > cap
    V[hit, 2] = cap[hit]
    cut = [i for i, f in enumerate(p.F) if hit[f].mean() > 0.5]
    keep = [i for i in range(len(p.F)) if hit[p.F[i]].mean() <= 0.5]
    chip = lib.Part(V, [p.F[i] for i in cut], [p.UV[i] for i in cut], 'stone')
    chip.dirt = 0.15
    p = lib.Part(V, [p.F[i] for i in keep], [p.UV[i] for i in keep], 'ceramic')
    path = lib.smooth_path([(1.22, 0, 1.68), (1.75, 0, 1.78), (2.12, 0, 1.45), (2.0, 0, 0.95), (1.5, 0, 0.66), (1.12, 0, 0.55)], 10)
    handle = sweep(path, lambda t: 1.0 + 0.35 * abs(2 * t - 1) ** 3, 'ceramic', cs=lib.rect_cs(0.34, 0.2, 0.09, 3), sp=0.06, up=(0, 1, 0))
    # keep the handle's end caps buried in the wall so they never show inside the cup
    H = handle.V
    r = np.hypot(H[:, 0], H[:, 1])
    H[:, :2] *= (np.maximum(r, np.interp(H[:, 2], [0.45, 1.0, 1.6, 1.98], [1.17, 1.27, 1.3, 1.38]) - 0.05) / r)[:, None]
    hulls = [disc_hull(0.95, 0, 0.34, 16, r1=1.1)]
    hulls += ring_hulls([(0.98, 0.34), (1.15, 0.34), (1.29, 1.1), (1.12, 1.1)], 16)
    hulls += ring_hulls([(1.12, 1.1), (1.29, 1.1), (1.38, 2.02), (1.23, 2.02)], 16)
    hulls += lib.sweep_hulls(path, 0.17, seg=0.6, nc=4)
    return [p, chip, handle], hulls, 'Cream glazed cup, 2.76 across the bowl, handle toward +X, chipped rim.'


@asset('SM_Jar', custom=('glass',), ground=0.6)
def jar():
    prof = [(0, 0.3), (1.05, 0.24), (1.45, 0.02), (1.66, 0.0), (1.8, 0.22), (1.8, 4.2), (1.72, 4.55), (1.52, 4.82), (1.49, 4.98),
            (1.49, 5.36), (1.57, 5.4), (1.57, 5.48), (1.5, 5.52), (1.39, 5.5), (1.37, 5.4), (1.37, 4.98), (1.42, 4.8),
            (1.6, 4.5), (1.68, 4.18), (1.68, 0.36), (1.55, 0.22), (1.1, 0.36), (0, 0.42)]
    p = lathe(prof, 'glass', n=128, sp=0.1, rad=0.1)
    V = p.V
    p.warp(0.012, 0.9, seed=2)
    a = np.linspace(0, 2.1 * TAU, 180)
    helix = np.stack([1.5 * np.cos(a), 1.5 * np.sin(a), 5.0 + 0.3 * a / a[-1]], 1)
    thread = sweep(helix, lambda t: 0.055 * min(1, 8 * t, 8 * (1 - t)) + 0.005, 'glass', nseg=10, up=(0, 0, 1))
    hulls = [disc_hull(1.7, 0, 0.36, 16, r1=1.8)]
    hulls += ring_hulls([(1.68, 0.36), (1.8, 0.36), (1.8, 4.2), (1.68, 4.2)], 16)
    hulls += ring_hulls([(1.68, 4.2), (1.8, 4.2), (1.54, 4.85), (1.4, 4.85)], 16)
    hulls += ring_hulls([(1.37, 4.85), (1.52, 4.85), (1.57, 5.5), (1.37, 5.5)], 16)
    return [p, thread], hulls, 'Open glass jar with screw thread, wall 0.12, mouth 2.74 across.'


@asset('SM_Cloche', custom=('glass',), ground=1.0)
def cloche():
    prof = [(4.6, 0.0), (4.74, 0.08), (4.75, 0.24), (4.58, 0.45), (4.52, 0.8), (4.5, 4.9), (4.3, 6.3), (3.75, 7.45), (2.9, 8.3),
            (1.85, 8.85), (0.8, 9.1), (0.4, 9.18), (0.34, 9.3), (0.6, 9.5), (0.62, 9.72), (0.45, 9.93), (0.2, 10.0), (0, 10.0),
            (0, 8.95), (0.8, 8.93), (1.8, 8.68), (2.8, 8.14), (3.6, 7.33), (4.13, 6.25), (4.33, 4.9), (4.36, 0.8), (4.4, 0.25),
            (4.45, 0.04), (4.6, 0.0)]
    p = lathe(prof, 'glass', n=176, sp=0.14, rad=0.25)
    p.warp(0.022, 0.55, seed=3)
    hulls = []
    for quad, n in (([(4.36, 0.0), (4.72, 0.0), (4.5, 4.9), (4.33, 4.9)], 20), ([(4.33, 4.9), (4.5, 4.9), (4.3, 6.3), (4.13, 6.25)], 20),
                    ([(4.13, 6.25), (4.3, 6.3), (3.75, 7.45), (3.6, 7.33)], 20), ([(3.6, 7.33), (3.75, 7.45), (2.9, 8.3), (2.8, 8.14)], 20),
                    ([(2.8, 8.14), (2.9, 8.3), (1.85, 8.85), (1.8, 8.68)], 20)):
        hulls += ring_hulls(quad, n)
    hulls += [disc_hull(1.85, 8.75, 9.18, 16, r1=0.6), disc_hull(0.6, 9.18, 10.0, 8, r1=0.45)]
    return [p], hulls, 'Glass bell, 9.5 across, wall 0.15, open underneath.'
