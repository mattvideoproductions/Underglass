"""One growth function per plant. Each returns (Mesh, info). Game metres, Z up, +X forward."""
import numpy as np
import species as SP
from mesh import Mesh, blade, curve, sample, nz, rot, heading, up_for, noise, UP

GOLD = np.radians(137.508)

def age_variant(rng, age, p_damage=1 / 6):
    if age > 0.86 and rng.random() < 0.55: return 3
    if rng.random() < p_damage: return 2 if rng.random() < 0.75 else 3
    if age < 0.22: return 1
    return 0

def az_vec(a):
    return np.array([np.cos(a), np.sin(a), 0.0])

# ---------------------------------------------------------------- ferns
def scale_flakes(m, rng, pts, radius, n, size, phase=0.0):
    """Brown papery scales on a fern stipe (modelled, not cards)."""
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    cell = SP.ATLAS['fern']['extra']
    for i in range(n):
        s = rng.random() * arc[-1]
        p = np.array([np.interp(s, arc, pts[:, k]) for k in range(3)])
        t = nz(np.array([np.interp(s, arc, np.gradient(pts[:, k])) for k in range(3)]))
        out = nz(np.cross(t, rng.normal(0, 1, 3)))
        d = nz(t * 0.8 + out * 0.6)
        ln = size * (0.6 + rng.random())
        side = nz(np.cross(d, out))
        base = p + out * radius * 0.8
        rows = np.array([base, base + d * ln * .45 + out * ln * .12, base + d * ln + out * ln * .02])
        w = np.array([ln * .2, ln * .13, ln * .006])
        top = np.stack([rows - side * w[:, None], rows + side * w[:, None]], 1)
        nrm = nz(np.cross(side, d))
        uv = np.zeros((3, 2, 2)); uv[..., 0] = cell[0] + np.array([0, cell[2]])[None, :]; uv[..., 1] = cell[1] + np.array([.1, .5, .9])[:, None] * cell[3]
        m.grid(top, top - nrm * 0.006, uv, uv, rim=False, d=s, phase=phase, root=base, R=0.3, B=rng.random(), A=1.0, cav=0.3)

def frond(m, rng, base, az, elev, L, droop, npairs, age, d0=0.0, spread=0.2):
    cell = SP.ATLAS['fern']['stem']
    T = heading(az, elev)
    c = curve(base, T, UP, L, 64, droop / L, wig=0.03, seed=int(rng.integers(1 << 30)), side=rng.normal(0, .05) / L)
    s, P, Ts, Ns = c
    rad = np.linspace(0.011 * L, 0.0015 * L, len(P))
    m.tube(P, rad, 10, cell, d=d0, phase=rng.random(), B=rng.random(), A=0.1 + 0.5 * (age > 0.85), uspan=L)
    scale_flakes(m, rng, P[:20], rad[4], int(8 * L), 0.035 * L ** 0.8)
    plane_side = nz(np.cross(Ts, Ns))
    at = lambda t: sample((s, P, Ts, Ns), t * L)
    for i in range(npairs):
        for sg in (-1, 1):
            f = (i + (0.0 if sg < 0 else 0.42)) / npairs
            t = spread + (0.955 - spread) * f
            prof = np.interp(f, [0, .1, .3, .55, .75, .9, 1], [.74, .9, 1.0, .78, .52, .28, .13])
            pl = 0.215 * L * prof * rng.uniform(.93, 1.07)
            p, tt, nn = at(t)
            S = np.array([np.interp(t * L, s, plane_side[:, k]) for k in range(3)])
            ang = np.radians(np.interp(f, [0, .6, 1], [80, 66, 48]) + rng.normal(0, 3))
            d = nz(tt * np.cos(ang) + S * sg * np.sin(ang) + nn * rng.normal(.04, .05))
            pinna(m, rng, p, d, nn, pl, d0 + t * L, age, npairs)
    # apex
    for k, (t, sg, ln) in enumerate([(.962, -1, .045), (.975, 1, .038), (.988, -1, .030), (.996, 0, .034)]):
        p, tt, nn = at(t)
        S = np.array([np.interp(t * L, s, plane_side[:, j]) for j in range(3)])
        d = nz(tt + S * sg * 0.75)
        blade(m, 'fern', 'pinnule', ln * L, 8, 5, p, d, nn, age_variant(rng, age), botcols=[0, 2, 4], cup=-0.12, fold=0.08, droop=0.2,
              th=(0.014, 0.008), relief=(0.008, 0.004), d0=d0 + t * L, phase=rng.random(), rnd=rng.random())

def pinna(m, rng, p, d, nn, pl, d0, age, npairs):
    """One leaflet branch with its pinnules. It is the unit that flutters about its own root."""
    cell = SP.ATLAS['fern']['stem']
    ph, rb = rng.random(), rng.random()
    c = curve(p, d, nn, pl, 10, droop=0.34 / max(pl, .3) * rng.uniform(.6, 1.4), seed=int(rng.integers(1 << 30)), wig=0.04)
    s, P, Ts, Ns = c
    m.tube(P, np.linspace(0.012 * pl + .007, 0.005, len(P)), 5, cell, d=d0, phase=ph, root=p, B=rb, A=0.05)
    u, side, k = 0.035, 1, 0
    age_var = 3 if (age > 0.85 and rng.random() < 0.45) else None
    for sg in (-1, 1):
        u = 0.05 if sg < 0 else 0.085
        while u < 0.90:
            ln = pl * 0.285 * (1 - 0.62 * u) * rng.uniform(.9, 1.08) + 0.03
            q, tt, n2 = sample(c, u * pl)
            S = nz(np.cross(tt, n2))
            a = np.radians(np.interp(u, [0, 1], [72, 48]) + rng.normal(0, 4))
            dd = nz(tt * np.cos(a) + S * sg * np.sin(a) + n2 * rng.normal(.03, .06))
            v = age_var if age_var is not None else age_variant(rng, age)
            blade(m, 'fern', 'pinnule', ln, 8, 5, q, dd, n2, v, botcols=[0, 2, 4], cup=rng.uniform(-.3, -.05), fold=0.1, droop=rng.uniform(.1, .7) / max(ln, .2) * .5,
                  th=(0.014, 0.008), relief=(0.01, 0.005), wscale=1.2, d0=d0 + u * pl, phase=ph, root=p, rnd=rb * .6 + rng.random() * .4, side_bend=-sg * 0.25 / max(ln, .1))
            u += ln * 0.50 / pl
    q, tt, n2 = sample(c, pl * 0.93)
    blade(m, 'fern', 'pinnule', pl * 0.15 + .05, 8, 5, q, tt, n2, age_var or 0, botcols=[0, 2, 4], cup=-.15, fold=.1,
          th=(0.014, 0.008), d0=d0 + pl * .93, phase=ph, root=p, rnd=rb)

def crozier(m, rng, base, H, az, phase=0.0, small=False, d0=0.0):
    """Young curled frond."""
    cell, leafcell = SP.ATLAS['fern']['stem'], {}
    out = az_vec(az)
    lean = nz(UP + out * 0.18)
    stem_n, coil_n = 24, 70
    top_h = H * 0.70
    P = [np.array(base, float) + out * (0.10 * H * np.sin(k / stem_n * 2.4)) + UP * top_h * k / stem_n for k in range(stem_n)]
    # spiral in the (out, up) plane, curling forward and down
    p = P[-1].copy()
    d = nz(P[-1] - P[-2])
    ang = np.arctan2(np.dot(d, UP), np.dot(d, out))
    R0 = H * 0.20
    s, ds = 0.0, H * 0.026
    Ttot = 2.05 * 2 * np.pi
    a = 0.0
    while a < Ttot and len(P) < stem_n + 200:
        r = R0 * np.exp(-a / (2 * np.pi) * 0.82)
        da = ds / r
        a += da; ang -= da
        p = p + (out * np.cos(ang) + UP * np.sin(ang)) * ds
        P.append(p.copy())
        ds = max(H * 0.008, ds * 0.985)
    P = np.array(P)
    n = len(P)
    rad = np.interp(np.arange(n) / n, [0, .5, .8, 1], [0.040 * H, 0.030 * H, 0.020 * H, 0.012 * H])
    m.tube(P, rad, 14, cell, d=d0, phase=phase, B=rng.random(), A=0.05, uspan=H)
    scale_flakes(m, rng, P, rad[n // 2] * 1.0, int(130 if small else 420), 0.045 * H, phase)
    # rolled-up leaflets beading the coil
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    side = nz(np.cross(out, UP))
    start = arc[stem_n - 3]
    for i in range(20):
        ss = start + (arc[-1] - start) * (i / 20) * 0.86
        q = np.array([np.interp(ss, arc, P[:, k]) for k in range(3)])
        t = nz(np.array([np.interp(ss, arc, np.gradient(P[:, k])) for k in range(3)]))
        inward = nz(np.cross(side, t))
        if np.dot(inward, np.cross(t, side)) > 0: inward = -inward
        inward = nz(np.cross(t, side))
        ln = H * 0.17 * (1 - i / 28)
        for sg in (-1, 1):
            dd = nz(side * sg * 0.75 + t * 0.45 + inward * 0.45)
            blade(m, 'fern', 'pinnule', ln, 8, 5, q + side * sg * np.interp(ss, arc, rad) * .7, dd, nz(side * sg - inward * .3), 1,
                  botcols=[0, 2, 4], curl=rng.uniform(3.2, 4.6) / ln, fold=0.3, cup=0.3, th=(0.018, 0.01), d0=d0 + ss, phase=phase, rnd=rng.random(), relief=(0.012, 0.008))

def fern(seed, L, nfronds, npairs, fiddles=0):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_fern'])
    for i in range(nfronds):
        age = i / max(1, nfronds - 1)
        az = np.degrees(i * GOLD) + rng.normal(0, 7)
        ln = L * [0.82, 1.0, 0.97, 0.93, 0.86][i % 5]
        elev = 77 - 29 * age + rng.normal(0, 3)
        base = az_vec(np.radians(az)) * (0.012 * L + 0.02 * L * age)
        frond(m, rng, base, az, elev, ln, droop=1.25 + 0.55 * age + rng.normal(0, .08), npairs=npairs, age=age)
    for i in range(fiddles):
        a = 1.9 + i * 2.3
        crozier(m, rng, az_vec(a) * 0.02 * L, L * (0.27 - 0.07 * i), a, rng.random(), small=True)
    return m, dict(note=f'{nfronds} bipinnate fronds, frond length {L} m; each pinna is one flutter unit (UV2/3 = pinna root)')

def fern_frond(seed, L):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_fern'])
    frond(m, rng, (0, 0, 0.05), 0.0, 46, L, 1.25, 13, 0.3)
    return m, dict(note='single frond, pivot at stipe base, arches toward +X')

def fiddlehead(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_fern'])
    crozier(m, rng, (0, 0, 0), 4.0, 0.0, 0.3)
    crozier(m, rng, (-0.35, 0.3, 0), 2.3, 2.4, 0.7, small=True)
    return m, dict(note='two croziers, curled toward +X')

# ---------------------------------------------------------------- broadleaf
def hosta_leaf(m, rng, base, T, petiole, L, age, v, ph, droop=0.25, roll=0.0, pdroop=0.5, rows=44, cols=37, wscale=1.0, level=None):
    stem = SP.ATLAS['broadleaf']['stem']
    c = curve(base, T, UP, petiole, 14, droop=pdroop / petiole, seed=int(rng.integers(1 << 30)), wig=0.03)
    s, P, Ts, Ns = c
    rb = rng.random()
    r0 = 0.035 + 0.022 * L
    m.tube(P, np.linspace(r0 * 1.35, r0 * 0.8, len(P)), 10, stem, d=0.0, phase=ph, B=rb, A=0.4 * (v == 3), uspan=petiole)
    T2 = Ts[-1].copy()
    horiz = T2.copy(); horiz[2] = 0; horiz = nz(horiz)
    el = level if level is not None else 52 - 62 * age + rng.normal(0, 6)
    T2 = nz(horiz * np.cos(np.radians(el)) + UP * np.sin(np.radians(el)))
    N = up_for(T2)
    N = nz(rot(N, T2, rng.normal(0, .18)) + np.array([-0.08, 0.08, 0]))      # lean to the light
    end = P[-1]
    blade(m, 'broadleaf', 'hosta', L, rows, cols, end - T2 * 0.02 * L, T2, N, v, droop=droop * (1.0 + age) / L * 1.6, cup=rng.uniform(.22, .42) if not roll else 0.1,
          roll=roll, wave=(rng.uniform(.012, .025), rng.uniform(3, 4.5), rng.random() * 6), relief=(0.016, -0.0085), th=(0.02, 0.01),
          d0=petiole, phase=ph, rnd=rb, fold=rng.uniform(.04, .14), twist=rng.normal(0, .12), wscale=wscale, dry=0.0, side_bend=rng.normal(0, .07) / L)

def broadleaf_plant(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_broadleaf'])
    n = 15
    for i in range(n):
        age = i / (n - 1)
        az = np.degrees(i * GOLD) + rng.normal(0, 6)
        L = np.interp(age, [0, .2, .45, .75, 1], [1.5, 2.3, 3.0, 3.2, 2.9]) * rng.uniform(.92, 1.08)
        pet = np.interp(age, [0, .3, .7, 1], [1.5, 2.3, 2.3, 2.0]) * rng.uniform(.88, 1.1)
        T = heading(az, 87 - 56 * age ** 0.8)
        base = az_vec(np.radians(az)) * (0.10 + 0.28 * age)
        v = age_variant(rng, age)
        roll = [2.6, 1.5][i] / L * 1.3 if i < 2 else 0.0
        hosta_leaf(m, rng, base, T, pet, L, age, v, rng.random(), roll=roll, pdroop=0.35 + 0.35 * age,
                   level=[82, 68][i] if i < 2 else None)
    return m, dict(note='15 cordate ribbed leaves in a 137.5 deg rosette, 2 young rolled', fit=('xy', 9.0))

def broadleaf_leaf(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_broadleaf'])
    hosta_leaf(m, rng, (0, 0, 0.04), heading(0, 34), 1.25, 4.4, 0.4, 0, 0.5, droop=0.14, pdroop=0.6, rows=64, cols=49, level=15)
    return m, dict(note='single leaf, pivot at stalk base, extends +X', fitxy=(5.5, 3.2))

# ---------------------------------------------------------------- ivy
def ivy_leaf(m, rng, node, out, L, v, d0, face, tipdir, petiole=None):
    stem = SP.ATLAS['ivy']['stem']
    ph, rb = rng.random(), rng.random()
    pl = petiole if petiole is not None else rng.uniform(.18, .5) * (L + .2)
    out = nz(out + UP * rng.uniform(-.7, .5) + rng.normal(0, .25, 3))
    mid = node + out * pl * .5 + rng.normal(0, .22, 3) * pl
    end = node + out * pl + face * pl * .25
    L = L * 1.14
    t = np.linspace(0, 1, 8)[:, None]
    P = (1 - t) ** 2 * node + 2 * (1 - t) * t * mid + t ** 2 * end
    m.tube(P, np.linspace(.028, .016, 8), 6, stem, d=d0, phase=ph, root=node, B=rb, A=0.2)
    N = nz(face + rng.normal(0, .22, 3))
    T = tipdir - N * np.dot(tipdir, N); T = nz(T)
    blade(m, 'ivy', 'ivy', L, 8, 37, end, T, N, v, cup=rng.uniform(.03, .16), fold=rng.uniform(.05, .16), droop=rng.uniform(.1, .5) / L * .6,
          wave=(rng.uniform(.012, .03), 2.2, rng.random() * 6), th=(0.018, 0.01), relief=(0.014, 0.007), d0=d0 + np.linalg.norm(end - node), phase=ph,
          root=node, rnd=rb, twist=rng.normal(0, .12))

def ivy_strand(seed, length, spacing=0.40):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_ivy'])
    stem = SP.ATLAS['ivy']['stem']
    def vine(start, length_, d0, r0, thick_phase, drift, main=True):
        n = int(length_ * 8) + 6
        s = np.linspace(0, length_, n)
        k1, k2 = rng.random() * 6, rng.random() * 6
        ramp = np.clip(s / 1.5, 0, 1)
        P = np.stack([drift[0] * s + 0.34 * ramp * np.sin(s * 1.1 + k1) + .09 * np.sin(s * 3.3 + k2),
                      drift[1] * s + 0.38 * ramp * np.sin(s * 0.8 + k2) + .09 * np.sin(s * 2.7 + k1), -s * (1 - 0.02 * ramp)], 1) + start
        m.tube(P, np.linspace(r0, 0.022, n), 8, stem, d=d0, phase=thick_phase, B=rng.random(), A=0.35, uspan=length)
        q, az = 0.25, rng.random() * 6
        while q < length_ - 0.1:
            node = np.array([np.interp(q, s, P[:, j]) for j in range(3)])
            az += np.pi + rng.normal(0, .5)
            out = nz(az_vec(az) * 0.85 + np.array([0.45, 0, 0]))
            f = q / length_
            L = np.interp(f, [0, .15, .6, 1], [.78, 1.02, .82, .34]) * rng.uniform(.78, 1.15) if main else .65 * rng.uniform(.6, 1.1) * (1 - .5 * f)
            v = 1 if f > .86 else age_variant(rng, 0.9 if (f < .12) else 0.5)
            face = nz(out * 0.75 + np.array([0.35, 0, 0.45]) + rng.normal(0, .28, 3))
            ivy_leaf(m, rng, node, out, L, v, d0 + q, face, nz(out * .35 - UP + rng.normal(0, .25, 3)))
            q += spacing * rng.uniform(.75, 1.25) * (1 - .35 * f)
        L = .26
        ivy_leaf(m, rng, P[-1], np.array([1.0, 0, 0]), L, 1, d0 + length_, nz(np.array([1.0, .2, .5])), -UP, petiole=.1)
        return s, P
    s, P = vine(np.array([0, 0, 0.0]), length, 0.0, 0.085 if length > 8 else 0.065, 0.2, (0.0, 0.0))
    for i, f in enumerate([0.22, 0.48] if length > 8 else [0.35]):
        q = f * length
        node = np.array([np.interp(q, s, P[:, j]) for j in range(3)])
        vine(node, length * (0.26 - .05 * i), q, 0.04, 0.6 + .1 * i, ((.16 if i == 0 else .1), (.18 if i == 0 else -.2)), main=False)
    return m, dict(note='hanging strand, pivot at the top, hangs toward -Z, leaves face +X', fitz=length, hang=True)

def ivy_climb(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_ivy'])
    stem = SP.ATLAS['ivy']['stem']
    placed = []
    def runner(start, ang, length, r0, d0, depth):
        step = 0.22
        p = np.array(start, float); pts = [p.copy()]; a = ang
        for i in range(int(length / step)):
            a += rng.normal(0, .17) + (np.pi / 2 - a) * 0.015
            if abs(p[1]) > 5.2: a += 0.14 * np.sign(p[1])
            if p[2] > 7.0: a = a + (0.0 - a if a < np.pi / 2 else np.pi - a) * 0.3
            if p[2] < 0.6 and np.sin(a) < 0: a = -a
            p = p + step * np.array([0, np.cos(a), np.sin(a)])
            p[1] = np.clip(p[1], -5.7, 5.7); p[2] = np.clip(p[2], 0.05, 7.7)
            p[0] = 0.09 + 0.05 * np.sin(i * .7 + ang * 5)
            pts.append(p.copy())
        P = np.array(pts)
        m.tube(P, np.linspace(r0, 0.02, len(P)), 8, stem, d=d0, phase=rng.random(), B=rng.random(), A=0.45, uspan=10)
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for k in range(1, len(P), 2):                                       # aerial rootlets
            for j in range(3):
                q = P[k] + rng.normal(0, .05, 3)
                e = q + np.array([-P[k, 0], rng.normal(0, .12), rng.normal(-.05, .1)]); e[0] = 0.004
                m.tube(np.array([q, (q + e) / 2 + rng.normal(0, .02, 3), e]), [.012, .008, .004], 4, stem, d=d0 + arc[k], phase=0.0, B=.4, A=0.8, cap=(False, False))
        q, sg = 0.2, 1
        while q < arc[-1]:
            node = np.array([np.interp(q, arc, P[:, j]) for j in range(3)])
            t = nz(np.array([np.interp(q, arc, np.gradient(P[:, j])) for j in range(3)]))
            sg = -sg
            side = nz(np.cross(t, [1, 0, 0])) * sg
            out = nz(side * 0.9 + np.array([0.35, 0, 0.1]) + rng.normal(0, .2, 3))
            f = q / arc[-1]
            L = np.interp(f, [0, .5, .85, 1], [1.05, .95, .7, .42]) * rng.uniform(.7, 1.2)
            v = 1 if f > .88 else age_variant(rng, 0.9 if f < .15 else 0.5)
            face = nz(np.array([1.0, rng.normal(0, .3), 0.42]))
            tipdir = nz(np.array([0, side[1] * .7 + rng.normal(0, .35), -1.0 + rng.random() * .5]))
            ivy_leaf(m, rng, node, out, L, v, d0 + q, face, tipdir, petiole=rng.uniform(.22, .62))
            q += 0.46 * rng.uniform(.7, 1.3)
        if depth < 1:
            for f in (0.22, 0.45, 0.68):
                k = int(f * (len(P) - 1))
                tang = P[min(k + 1, len(P) - 1)] - P[k]
                base_a = np.arctan2(tang[2], tang[1])
                runner(P[k], base_a + rng.choice([-1, 1]) * rng.uniform(.7, 1.3), length * rng.uniform(.3, .45), r0 * .55, d0 + arc[k], depth + 1)
    for i, (ang, ln) in enumerate([(172, 6.0), (135, 8.0), (96, 7.6), (55, 8.0), (10, 6.0)]):
        runner((0.08, (i - 2) * 0.22, 0.08), np.radians(ang), ln, 0.11, 0.0, 0)
    return m, dict(note='flat on a wall in the YZ plane at x=0, faces +X, pivot bottom centre', fitsize=(None, 12.0, 8.0))

# ---------------------------------------------------------------- grass
def grass(seed, nblades, H, culms=0, spread=0.38, top=4.4):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_grass'])
    stem = SP.ATLAS['grass']['stem']
    for i in range(nblades):
        age = (i + .5) / nblades
        az = i * GOLD + rng.normal(0, .15)
        r = spread * np.sqrt(age) * rng.uniform(.8, 1.15)
        base = az_vec(az) * r + np.array([0, 0, 0.0])
        dead = age > 0.9 and rng.random() < 0.8
        L = H * rng.uniform(.7, 1.18) * (1.05 if age < .5 else 1.0)
        el = 88 - 30 * age ** 1.3 + rng.normal(0, 4)
        droop = rng.uniform(.25, .9) + 0.9 * age ** 2
        v = 3 if dead else age_variant(rng, age * 0.8, 1 / 6)
        if dead: el, droop, L = rng.uniform(35, 58), rng.uniform(1.6, 2.4), L * .85
        d = heading(np.degrees(az) + rng.normal(0, 14), el)
        width = rng.uniform(.75, 1.25) * (4.0 / H) ** 0.35
        blade(m, 'grass', 'grass', L, 28, 9, base, d, up_for(d, UP * 0.35 - az_vec(az)), v, fold=rng.uniform(.010, .018) / 0.024 * .55, wscale=width,
              droop=droop / L, twist=rng.normal(0, 1.1), th=(0.016, 0.010), relief=(0.01, 0.004), phase=rng.random(), rnd=rng.random(),
              side_bend=rng.normal(0, .18) / L, dry=0.55 if dead else 0.0, seed=i)
    for i in range(int(nblades * 0.45)):                                     # pale sheaths hugging the base
        az = i * GOLD * 1.7
        base = az_vec(az) * spread * rng.random() * .8
        d = heading(np.degrees(az), rng.uniform(68, 86))
        blade(m, 'grass', 'grass', rng.uniform(.4, .9), 10, 7, base, d, up_for(d, -az_vec(az)), 3, fold=.6, wscale=2.6, droop=.5,
              th=(0.014, 0.01), relief=(0.004, 0.0), phase=rng.random(), rnd=rng.random(), dry=.85)
    for i in range(culms):
        az = i * 2.4 + 0.8
        L = H * rng.uniform(1.0, 1.12)
        c = curve(az_vec(az) * .1, heading(np.degrees(az), rng.uniform(78, 86)), UP, L, 30, droop=0.28 / L, seed=i)
        s, P, Ts, Ns = c
        ph = rng.random()
        m.tube(P, np.linspace(.042, .014, len(P)), 7, stem, d=0, phase=ph, B=rng.random(), A=.3, uspan=L)
        for k in range(22):
            q = L * (0.70 + 0.30 * k / 22)
            p, tt, nn = sample(c, q)
            a = k * GOLD
            side = nz(np.cross(tt, nn)); out = nz(side * np.cos(a) + nn * np.sin(a))
            br = (0.75 - 0.6 * k / 22) * rng.uniform(.55, 1.15)
            e = p + out * br * .6 + tt * br * .75 - UP * br * br * .12
            mid = (p + e) / 2 + out * br * .12 + UP * br * .1
            Q = np.array([p, (p + mid) / 2, mid, (mid + e) / 2, e])
            m.tube(Q, np.linspace(.0075, .004, 5), 4, stem, d=q, phase=ph, root=p, B=.5, A=.55, cap=(False, False))
            for j, at_ in enumerate((e, mid)):
                ed = nz(tt + out * .5 + rng.normal(0, .3, 3))
                blade(m, 'grass', 'grass', rng.uniform(.11, .17), 7, 5, at_ - ed * .01, ed, up_for(ed, out), 3, cup=2.2, wscale=5.0, th=(0.02, 0.012),
                      relief=(0, 0), d0=q + br, phase=ph, root=p, rnd=rng.random(), dry=.55)
    return m, dict(note=f'{nblades} folded blades' + (f', {culms} seed heads' if culms else ''), fitz=top)

# ---------------------------------------------------------------- clover
def clover_leaf(m, rng, base, top, L, v, ph, rows=26, cols=13, fold=0.22):
    stem = SP.ATLAS['clover']['stem']
    mid = (base + top) / 2 + np.array([(base - top)[0], (base - top)[1], 0]) * 0.3 + UP * 0.08
    t = np.linspace(0, 1, 12)[:, None]
    P = (1 - t) ** 2 * base + 2 * (1 - t) * t * mid + t ** 2 * top
    rb = rng.random()
    m.tube(P, np.linspace(.028, .017, 12) * (0.6 + L), 8, stem, d=0, phase=ph, B=rb, A=0.3 * (v == 3))
    ln = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    a0 = rng.random() * 6.28
    tilt = np.array([rng.normal(0, .22), rng.normal(0, .22), 0])
    for k in range(3):
        a = a0 + k * 2.094 + rng.normal(0, .08)
        el = rng.uniform(2, 24)
        d = nz(heading(np.degrees(a), el) + tilt * .4)
        lv = v if (v != 2 or k == 0) else 0
        blade(m, 'clover', 'clover', L * rng.uniform(.9, 1.08), rows, cols, top + d * .02, d, up_for(d, UP + tilt), lv, fold=fold + rng.uniform(-.05, .08),
              droop=rng.uniform(.1, .9) / L * .5, th=(0.014, 0.01), relief=(0.011, 0.0045), d0=ln, phase=ph, root=top, rnd=rb * .7 + .3 * rng.random(),
              wave=(.008, 2.5, rng.random() * 6), cup=rng.uniform(-.04, .08))

def floret_head(m, rng, base, top, ph):
    stem = SP.ATLAS['clover']['stem']; white = SP.ATLAS['clover']['extra']
    t = np.linspace(0, 1, 12)[:, None]
    mid = (base + top) / 2 + UP * .1 + np.array([(base - top)[0], (base - top)[1], 0]) * .25
    P = (1 - t) ** 2 * base + 2 * (1 - t) * t * mid + t ** 2 * top
    m.tube(P, np.linspace(.034, .026, 12), 8, stem, d=0, phase=ph, B=.5)
    ln = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    n = 58
    for i in range(n):
        z = 1 - 1.35 * (i + .5) / n
        a = i * GOLD
        d = nz(np.array([np.sqrt(max(0, 1 - z * z)) * np.cos(a), np.sqrt(max(0, 1 - z * z)) * np.sin(a), z]))
        fl = rng.uniform(.17, .25)
        bend = UP * .35 if z > 0 else -UP * .5
        Q = np.array([top + d * .03, top + d * fl * .55, top + d * fl * .85 + bend * fl * .2, top + d * fl + bend * fl * .45])
        m.tube(Q, [.012, .02, .03, .005], 6, white, d=ln, phase=ph, root=top, B=rng.random(), A=.5 * (z < -.1), R=0.2, cap=(False, True))

def clover_patch(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_clover'])
    n = 40
    for i in range(n):
        f = np.sqrt((i + .5) / n)
        a = i * GOLD
        r = 1.12 * f * rng.uniform(.85, 1.1)
        top = np.array([r * np.cos(a), r * np.sin(a), np.interp(f, [0, .5, 1], [1.35, 1.1, .55]) * rng.uniform(.72, 1.15)])
        base = np.array([top[0] * .55 + rng.normal(0, .08), top[1] * .55 + rng.normal(0, .08), 0.0])
        age = f
        clover_leaf(m, rng, base, top, rng.uniform(.34, .5), age_variant(rng, age * .9), rng.random(), rows=24, cols=13)
    for i, (x, y, h) in enumerate([(.35, -.55, 1.5), (-.6, .25, 1.35), (.5, .5, 1.05)]):
        floret_head(m, rng, np.array([x * .4, y * .4, 0]), np.array([x, y, h]), rng.random())
    return m, dict(note='40 trifoliate leaves, 3 flower heads', fitsize=(3.0, 3.0, 1.6))

def clover_single(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_clover'])
    clover_leaf(m, rng, np.array([0, 0, 0.0]), np.array([.12, .02, 1.3]), .68, 0, .3, rows=44, cols=29, fold=.16)
    clover_leaf(m, rng, np.array([.02, -.03, 0.0]), np.array([-.3, -.22, .55]), .32, 1, .7, rows=24, cols=15, fold=1.0)
    return m, dict(note='one leaf and one folded young leaf')

# ---------------------------------------------------------------- moss
def moss(seed, R, H, spacing, nspore, nleaf):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_moss', 'moss'])
    def surf(rn, th):
        x0, y0 = np.cos(th), np.sin(th)
        ring = np.stack([x0, y0, np.zeros_like(x0)], -1)
        rad = R * (1 + 0.22 * (noise(ring, 1.7, seed) - .5) + 0.08 * (noise(ring, 5, seed + 1) - .5))
        rr = rad * rn
        x, y = rr * x0, rr * y0
        p = np.stack([x, y, np.zeros_like(x)], -1)
        h = H * np.clip(1 - rn ** 2.4, 0, 1) ** 0.62 * (1 + 0.55 * (noise(p, 1.9 / R * 1.3, seed + 2) - .5) + 0.25 * (noise(p, 5.5 / R, seed + 3) - .5))
        return np.stack([x, y, h], -1)
    nr, na = 40, 128
    rn = np.linspace(0, 1, nr) ; rn[0] = 0.01
    th = np.linspace(0, 2 * np.pi, na, endpoint=False)[::-1]
    TH, RN = np.meshgrid(th, rn)
    top = surf(RN, TH)
    arc = np.concatenate([np.zeros((1, na)), np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=2), axis=0)], 0)
    uv = np.stack([arc * np.cos(TH), arc * np.sin(TH)], -1)
    under = top.copy(); under[..., 2] = 0.0; under[..., :2] *= 0.96
    m.grid(top, under, uv, uv, wrap=True, rim=True, mat=1, d=0.0, phase=0.0, root=top, R=0.9, B=0.5, A=0.1, cav=0.55)
    m.root[-1], m.root[-2] = m.P[-1].copy(), m.P[-2].copy()
    # normals of the dome, used to aim shoots
    pts, cell = [], {}
    tries = int(60 * np.pi * R * R * 2 / spacing ** 2)
    for _ in range(tries):
        rnn, a = np.sqrt(rng.random()) * 0.995, rng.random() * 2 * np.pi
        if rng.random() < 0.25: rnn = rng.uniform(.82, 1.0)
        p = surf(np.array(rnn), np.array(a))
        key = tuple(np.floor(p / spacing).astype(int))
        near = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q in cell.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        if (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 + (q[2] - p[2]) ** 2 < spacing ** 2: near = True; break
                    if near: break
                if near: break
            if near: break
        if near: continue
        cell.setdefault(key, []).append(p)
        e = 0.01
        du = surf(np.array(min(rnn + e, 1)), np.array(a)) - surf(np.array(max(rnn - e, 0)), np.array(a))
        dv = surf(np.array(rnn), np.array(a + e)) - surf(np.array(rnn), np.array(a - e))
        nr_ = nz(np.cross(du, dv))
        if nr_[2] < 0: nr_ = -nr_
        pts.append((p, nr_))
    for i, (p, nr_) in enumerate(pts):
        patch = noise(p, 2.2 / R * 1.4, seed + 7)
        if patch > 0.70: v = 3 if patch > 0.76 else 2
        elif patch < 0.40: v = 1
        else: v = 0 if rng.random() > 0.1 else 1
        axis = nz(nr_ * 0.9 + UP * 0.45 + rng.normal(0, .22, 3))
        ph, rb = rng.random(), rng.random()
        h = rng.uniform(.09, .19) * (spacing / .12) ** .5
        side = nz(np.cross(axis, rng.normal(0, 1, 3))); other = np.cross(axis, side)
        for j in range(nleaf):
            f = (j + .5) / nleaf
            a = j * GOLD
            o = side * np.cos(a) + other * np.sin(a)
            open_ = np.interp(f, [0, 1], [1.15, 0.25])
            d = nz(axis * np.cos(open_) + o * np.sin(open_))
            base = p + axis * (h * f * 0.85 - 0.045)
            ln = rng.uniform(.085, .14) * (spacing / .12) ** .4
            blade(m, 'moss', 'moss', ln, 3, 3, base, d, up_for(d, axis - o * .3), v, curl=rng.uniform(.3, 1.6) / ln, fold=.35, th=(0.007, 0.004),
                  relief=(0, 0), d0=h * f, phase=ph, root=p, rnd=rb * .7 + .3 * rng.random(), rim=False, wscale=1.25, cavx=0.55 * (1 - f))
    stem = SP.ATLAS['moss']['stem']; caps = SP.ATLAS['moss']['extra']
    cluster = [rng.integers(len(pts)) for _ in range(4)]
    for i in range(nspore):
        c0 = pts[cluster[i % 4]][0]
        d2 = [np.sum((q[0] - c0) ** 2) for q in pts]
        p, nr_ = pts[int(np.argsort(d2)[rng.integers(0, 40)])]
        axis = nz(UP + nr_ * .5 + rng.normal(0, .18, 3))
        ln = rng.uniform(.32, .62) * (spacing / .12) ** .5
        c = curve(p, axis, nz(rng.normal(0, 1, 3)), ln, 9, curl=rng.uniform(-1.2, 1.2) / ln, seed=i)
        s, P, Ts, Ns = c
        ph = rng.random()
        m.tube(P, .0085, 5, stem, d=s, phase=ph, root=p, B=rng.random(), A=.5, R=.6, cap=(False, False))
        e, d = P[-1], nz(Ts[-1] + Ns[-1] * .7)
        t = np.linspace(0, 1, 9)
        Q = e + d * (t[:, None] * .11)
        m.tube(Q, .006 + .022 * np.sin(np.pi * np.clip(t * .85 + .05, 0, 1)) ** .8, 8, caps, d=s[-1] + t * .11, phase=ph, root=p, B=rng.random(), A=.4, R=1.0)
    return m, dict(note=f'cushion of {len(pts)} modelled shoots with {nspore} sporophytes over a dome (slot moss)', fit=('xy', 2 * R))

# ---------------------------------------------------------------- mushrooms
def mushroom(m, rng, base, H, Rc, openness, lean, ph, damage=False):
    C = SP.ATLAS['mushroom']
    base = np.array(base, float)
    Hc = Rc * np.interp(openness, [0, .4, 1], [1.45, 1.05, .62])
    stem_h = H - Hc * 0.85
    lv = np.array([lean[0], lean[1], 0.0])
    t = np.linspace(0, 1, 28)[:, None]
    p1 = base + UP * stem_h * .5 + lv * stem_h * .10
    p2 = base + UP * stem_h + lv * stem_h * .55
    P = (1 - t) ** 2 * base + 2 * (1 - t) * t * p1 + t ** 2 * p2
    wob = rng.random() * 6
    P[:, 0] += np.sin(t[:, 0] * 5 + wob) * .03 * stem_h * np.sin(t[:, 0] * np.pi)
    sr = (0.028 + 0.075 * Rc) * np.interp(t[:, 0], [0, .06, .2, 1], [1.9, 1.3, 1.0, .72])
    rb = rng.random()
    m.tube(P, sr, 16, C['stem'], d=0, phase=ph, B=rb, A=0.1, R=1.0, uspan=stem_h, cap=(True, True))
    for i in range(20):                                                  # fuzz of hyphae at the foot
        a = rng.random() * 6.28
        q = base + az_vec(a) * sr[0] * .6 + UP * rng.uniform(.01, .12)
        e = base + az_vec(a) * sr[0] * rng.uniform(1.2, 2.3); e[2] = 0.006
        m.tube(np.array([q, (q + e) / 2 + rng.normal(0, .015, 3), e]), [.0045, .003, .001], 4, C['young'], d=0, phase=ph, root=base, B=rb, A=.6, cap=(False, False))
    axis = nz(P[-1] - P[-4])
    ex = up_for(axis, np.array([1.0, 0, 0])); ey = np.cross(axis, ex)
    apex0 = P[-1] + axis * Hc * 0.16
    nr, na = 20, 145
    na = 144
    rho = np.linspace(0, 1, nr); rho[0] = 0.015
    th = np.linspace(0, 2 * np.pi, na, endpoint=False)[::-1]
    TH, RHO = np.meshgrid(th, rho)
    prof_r = [np.interp(RHO, [0, .25, .5, .75, 1], v) for v in ([0, .36, .64, .80, .76], [0, .34, .64, .87, 1.0], [0, .27, .53, .78, 1.0])]
    prof_z = [np.interp(RHO, [0, .25, .5, .75, 1], v) for v in ([1.0, .95, .74, .40, -.02], [1.0, .91, .70, .38, -.02], [1.0, .93, .76, .50, .18])]
    w = [np.clip(1 - 2 * openness, 0, 1), 1 - abs(2 * openness - 1), np.clip(2 * openness - 1, 0, 1)]
    r = Rc * sum(wi * p for wi, p in zip(w, prof_r))
    z = Hc * (sum(wi * p for wi, p in zip(w, prof_z)) - 1.0)
    z += Hc * 0.10 * np.exp(-(RHO / .16) ** 2)                              # umbo
    rib = np.cos(TH * 36)                                                   # 36 ribs over 36 gills
    z += 0.016 * Rc * rib * np.clip((RHO - .25) / .75, 0, 1)
    r = r * (1 + 0.022 * rib * RHO ** 8 + 0.05 * (noise(np.stack([np.cos(TH), np.sin(TH), TH * 0], -1), 2.3, int(ph * 97)) - .5) * RHO ** 2)
    ph3 = rng.random() * 6
    z += Hc * RHO ** 3 * (0.085 * np.sin(3 * TH + ph3) + 0.05 * np.sin(7 * TH + ph3 * 2)) * openness
    if damage:
        bite = np.maximum(0, 1 - (np.angle(np.exp(1j * (TH - 4.0))) / .22) ** 2) ** .5
        r = np.minimum(r, Rc * (1.05 - .3 * bite))
    top = apex0 + ex * (r * np.cos(TH))[..., None] + ey * (r * np.sin(TH))[..., None] + axis * z[..., None]
    nrm = nz(np.cross(np.gradient(top, axis=1), np.gradient(top, axis=0)))
    nrm[:, :] = nz((np.roll(top, -1, 1) - np.roll(top, 1, 1)))
    nrm = nz(np.cross(np.roll(top, -1, 1) - np.roll(top, 1, 1), np.gradient(top, axis=0)))
    thick = np.interp(RHO, [0, .5, 1], [.035, .016, .006])
    under = top - nrm * thick[..., None]
    def cu(key):
        u0, v0, uw, vh = C[key]
        return np.stack([u0 + uw * (.5 + .495 * RHO * np.cos(TH)), v0 + vh * (.5 + .495 * RHO * np.sin(TH))], -1)
    m.grid(top, under, cu('captop'), cu('capunder'), wrap=True, d=stem_h + RHO * Rc + 0.0, phase=ph, root=P[-1], R=np.clip(1 - RHO * 1.4, 0, 1), B=rb, A=np.clip((RHO - .93) * 8, 0, 1) * (0.8 if damage else .2))
    # gills: thin curtains hanging under every rib
    gu0, gv0, guw, gvh = C['gill']
    ncol = under.shape[1]
    for k in range(72):
        full = k % 2 == 0
        ang = k * np.pi / 36
        if damage and abs(np.angle(np.exp(1j * (ang - 4.0)))) < .22: continue
        col = int(np.argmin(np.abs(np.angle(np.exp(1j * (th - ang))))))
        start = 0.12 if full else rng.uniform(.52, .62)
        rs = np.linspace(start, 0.97, 12)
        edge = np.stack([np.stack([np.interp(rs, rho, under[:, col, j]) for j in range(3)], -1)], 0)[0]
        depth = Rc * 0.20 * (0.7 + 0.3 * openness) * np.sin(np.pi * np.clip((rs - start) / (0.97 - start) * .86 + .07, 0, 1)) ** .8 * (1 if full else .75)
        low = edge - axis * (depth + .004)[:, None]
        sheet = np.stack([edge + axis * .004, (edge + low) / 2, low], 1)           # rows along radius, cols down the depth
        tang = nz(-ex * np.sin(ang) + ey * np.cos(ang))
        U = gu0 + guw * np.linspace(0, 1, 12)[:, None] * np.ones((12, 3))
        V = gv0 + gvh * np.linspace(0, 1, 3)[None, :] * np.ones((12, 3))
        uv = np.stack([U, V], -1)
        a, b = sheet + tang * .0035, sheet - tang * .0035
        front = nz(np.cross(np.gradient(a, axis=1), np.gradient(a, axis=0)))
        if np.sum(front[6, 1] * tang) < 0: a, b = b, a
        m.grid(a, b, uv, uv, d=np.repeat((stem_h + rs * Rc)[:, None], 3, 1), phase=ph, root=P[-1], R=0.15, B=rb, A=0.0, cav=0.45)

def mushrooms(seed, specs):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_mushroom'])
    for i, (x, y, H, Rc, op, lx, ly) in enumerate(specs):
        mushroom(m, rng, (x, y, 0), H, Rc, op, (lx, ly), rng.random(), damage=(i == 2))
    return m, dict(note=f'{len(specs)} thin-capped mushrooms with 72 modelled gills each', fitz=max(s[2] for s in specs))

CLUSTER = [(0, 0, 2.6, .78, .66, .05, -.08), (.48, .22, 2.0, .62, .9, .55, .25), (-.45, .30, 1.6, .50, .55, -.5, .3),
           (.18, -.46, 1.15, .36, .28, .12, -.6), (-.36, -.30, .8, .25, .08, -.45, -.4), (.55, -.20, .55, .17, .0, .5, -.1)]
SINGLE = [(0, 0, 1.8, .66, .64, .12, -.05)]

# ---------------------------------------------------------------- moonflower
def moonflower(seed, opened):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_moonflower'])
    C = SP.ATLAS['moonflower']
    stem = C['stem']
    t = np.linspace(0, 1, 40)
    P = np.stack([0.55 * np.sin(t * 2.6) * t + .25 * t * t, 0.3 * np.sin(t * 4.2) * t, 3.5 * t - .25 * t ** 3], 1)
    m.tube(P, np.interp(t, [0, .1, 1], [.2, .15, .105]), 12, stem, d=0, phase=0.1, B=.5, A=0, uspan=4)
    stem_len = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    for i, (f, L) in enumerate([(.10, 2.7), (.24, 2.5), (.40, 2.4), (.57, 2.0), (.74, 1.45), (.86, .9)]):
        node = np.array([np.interp(f, t, P[:, j]) for j in range(3)])
        a = i * GOLD + 0.5
        out = az_vec(a)
        pl = 0.45 + L * .38
        e = node + out * pl + UP * pl * (.5 - f * .2)
        s_ = np.linspace(0, 1, 10)[:, None]
        Q = (1 - s_) ** 2 * node + 2 * (1 - s_) * s_ * (node + out * pl * .4 + UP * pl * .6) + s_ ** 2 * e
        ph, rb = rng.random(), rng.random()
        m.tube(Q, np.linspace(.07, .042, 10), 8, stem, d=f * stem_len, phase=ph, root=node, B=rb)
        d = nz(out + UP * rng.uniform(-.1, .2))
        v = 2 if i in (1,) else 0
        blade(m, 'moonflower', 'mfleaf', L, 40, 33, e - d * .03 * L, d, up_for(d, UP + rng.normal(0, .15, 3)), v, cells=(('leaf', 'f', v), ('leaf', 'b', v)),
              cup=rng.uniform(.12, .3), fold=.08, droop=rng.uniform(.25, .6) / L, wave=(.02, 2.6, rng.random() * 6), th=(0.02, 0.01), relief=(0.016, 0.008),
              d0=f * stem_len + pl, phase=ph, root=node, rnd=rb, twist=rng.normal(0, .1))
    # flower head
    axis = nz(np.array([0.62, -0.08, 0.78])) if opened else nz(np.array([0.18, -0.02, 0.98]))
    base = P[-1].copy()
    neck = np.array([base + axis * s_ for s_ in np.linspace(-.08, .95, 14)])
    m.tube(neck, np.interp(np.linspace(0, 1, 14), [0, .25, .6, 1], [.11, .2, .15, .24]), 16, stem, d=stem_len, phase=.6, root=base, B=.4)
    heart = base + axis * 0.93
    ex = up_for(axis, np.array([1.0, 0, 0])); ey = np.cross(axis, ex)
    d_head = stem_len + 0.95
    radial = lambda a: ex * np.cos(a) + ey * np.sin(a)
    def petal(a, L, el, curl, ring, var, shape='petal', key='petal', wsc=1.0, cup=0.5, cols=15):
        d = nz(radial(a) * np.cos(el) + axis * np.sin(el))
        N = up_for(d, axis)
        ph, rb = rng.random(), rng.random()
        blade(m, 'moonflower', shape, L, 28, cols, heart + radial(a) * (.17 - .03 * ring) - axis * (.1 - .05 * ring), d, N, 0, cells=((key, 'f', var), (key, 'b', var)),
              cup=cup, fold=.1, curl=curl / L, wave=(.032, 2.8, rng.random() * 6), th=(0.016, 0.01), relief=(0.012, 0.006), d0=d_head, phase=ph, root=heart,
              rnd=rb, twist=rng.normal(0, .12), wscale=wsc, side_bend=rng.normal(0, .08) / L)
    if opened:
        for i in range(8):
            a = i * 2 * np.pi / 8 + rng.normal(0, .05)
            petal(a, 2.82 * rng.uniform(.93, 1.04), np.radians(30), -0.5, 0, i % 2, cup=.55, wsc=1.08)
        for i in range(8):
            a = (i + .5) * 2 * np.pi / 8 + rng.normal(0, .06)
            petal(a, 2.48 * rng.uniform(.93, 1.04), np.radians(46), -0.6, 1, (i + 1) % 2, cup=.65)
        for i in range(6):
            a = i * 2 * np.pi / 6 + .3
            petal(a, 1.7 * rng.uniform(.9, 1.1), np.radians(68), -0.5, 2, i % 2, cup=.95, wsc=.85)
        for i in range(7):
            a = i * 2 * np.pi / 7 + .2
            petal(a, 2.75 * rng.uniform(.9, 1.05), np.radians(7), -0.25, -1, 0, shape='sepal', key='sepal', cup=1.0, cols=9)
        for i in range(56):
            a = i * GOLD
            f = (i + .5) / 56
            start = heart + radial(a) * .2 * np.sqrt(f) - axis * .05
            ln = rng.uniform(.85, 1.35)
            s_ = np.linspace(0, 1, 10)[:, None]
            end = start + axis * ln + radial(a) * (.15 + .55 * f) * ln
            ctrl = start + axis * ln * .8 + radial(a) * .05
            Q = (1 - s_) ** 2 * start + 2 * (1 - s_) * s_ * ctrl + s_ ** 2 * end
            ph = rng.random()
            m.tube(Q, np.linspace(.016, .009, 10), 5, C['filament'], d=d_head, phase=ph, root=start, B=rng.random(), cap=(False, False), R=.2)
            ad = nz(np.cross(axis, radial(a)) + rng.normal(0, .25, 3))
            u_ = np.linspace(0, 1, 7)
            m.tube(end + ad * ((u_ - .5) * .16)[:, None], .008 + .026 * np.sin(np.pi * np.clip(u_, .04, .96)) ** .7, 7, C['anther'], d=d_head + ln + .08, phase=ph, root=start, B=rng.random(), cap=(True, True))
        s_ = np.linspace(0, 1, 12)[:, None]
        st = heart + axis * 1.75 + ex * .12
        Q = heart + (st - heart) * s_ + ex * (np.sin(s_ * np.pi) * .1)
        m.tube(Q, np.linspace(.045, .03, 12), 8, C['filament'], d=d_head, phase=.3, root=heart, B=.5)
        for i in range(8):
            a = i * 2 * np.pi / 8
            u_ = np.linspace(0, 1, 7)[:, None]
            tip = st + radial(a) * u_ * .26 + axis * (u_ * .2 - u_ * u_ * .08)
            m.tube(tip, np.linspace(.028, .014, 7), 6, C['anther'], d=d_head + 1.8, phase=.3, root=heart, B=.6)
    else:
        def bud(k, n, offset, Lb, rb_, wrap, layer, shape, key, var, cols, tmax=1.0):
            sh = SP.SHAPES[shape]
            a0 = k * 2 * np.pi / n + offset
            def place(X, Y, Z):
                tt = np.clip(Y / Lb_local, -0.05, 1.0)
                hw = np.maximum(sh.halfw(np.clip(tt, 0, 1)) * Lb_local, 1e-4)
                u = np.clip(X / hw, -1.2, 1.2)
                wide = np.sqrt(np.clip(sh.halfw(np.clip(tt, 0, 1)) / sh.wmax, 0, 1))
                prof = np.interp(tt, [-.05, 0, .12, .3, .5, .7, .85, .95, 1], [.2, .25, .62, .96, 1.0, .74, .44, .2, .03])
                ang = a0 + u * wrap * wide + 2.1 * tt
                r = rb_ * prof * (1 + .035 * layer + .11 * (u * .5 + .5)) + .012 * np.sin(u * 7) * (1 - tt)
                z = Lb * tt
                return heart - axis * .12 + axis * z[..., None] + (ex * np.cos(ang)[..., None] + ey * np.sin(ang)[..., None]) * r[..., None]
            Lb_local = Lb * 1.02
            ph, rbn = rng.random(), rng.random()
            blade(m, 'moonflower', shape, Lb_local, 30, cols, variant=0, cells=((key, 'f', var), (key, 'b', var)), place=place, th=(0.016, 0.01),
                  relief=(0.02, 0.01), d0=d_head, phase=ph, root=heart, rnd=rbn)
        for i in range(5):
            bud(i, 5, 0.0, 3.0, .56, .72, 1, 'petal', 'petal', i % 2, 17)
        for i in range(5):
            bud(i, 5, .63, 2.8, .48, .72, 0, 'petal', 'petal', (i + 1) % 2, 17)
        for i in range(6):
            bud(i, 6, .2, 1.9, .65, .5, 1, 'sepal', 'sepal', 0, 11)
    return m, dict(note=('open bloom, petals, sepals, stamens and style as separate parts' if opened else 'closed twisted bud, same stem and leaves as Open'))

# ---------------------------------------------------------------- dead leaves
def dead_leaf(seed, kind, L, curl, cupx, holes, variant, twist, tilt):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_deadleaf'])
    C = SP.ATLAS['deadleaf']
    sh = SP.SHAPES[kind]
    rows, cols = 60, 41
    def place(X, Y, Z):
        y01 = Y / L
        q = np.stack([X / L, y01, Y * 0], -1)
        Z = Z + L * (0.11 * (noise(q, 3.2, seed) - .5) + 0.055 * (noise(q, 7.5, seed + 1) - .5) + .018 * (noise(q, 17, seed + 2) - .5))
        kx = cupx / L * (1 + .5 * np.sin(y01 * 5 + seed))
        a = X * kx
        x = np.sin(a) / kx - Z * np.sin(a)
        z = (1 - np.cos(a)) / kx + Z * np.cos(a)
        w = twist * (y01 - .5)
        x, z = x * np.cos(w) - z * np.sin(w), x * np.sin(w) + z * np.cos(w)
        ky = curl / L
        yc = Y - 0.45 * L
        b = yc * ky * (1 + .35 * np.clip(y01 - .4, 0, 1))
        y = np.sin(b) / ky - z * np.sin(b)
        zz = (1 - np.cos(b)) / ky + z * np.cos(b)
        return np.stack([y + 0.05 * L * np.sin(y01 * 4), -x, zz], -1)        # blade lies along +X
    ph = rng.random()
    blade(m, 'deadleaf', kind, L, rows, cols, variant=variant, cells=((kind, 'f'), (kind, 'b')), place=place, fold=0.16, relief=(0.03, 0.018),
          th=(0.014, 0.008), holes=holes, phase=ph, root=(-0.45 * L, 0, 0.05), rnd=rng.random(), dry=1.0, seed=seed)
    y0 = np.linspace(0.02 * L, -0.22 * L, 9)
    Q = place(0.012 * L * np.sin(np.linspace(0, 2, 9)), y0, np.zeros(9) - .006)
    m.tube(Q, np.linspace(.036, .022, 9), 8, C['stem'], d=0, phase=ph, B=.4, A=1.0, root=Q[0])
    y1 = np.linspace(0.0, 0.93 * L, 40)                                    # raised midrib below the blade
    Q = place(np.zeros(40), y1, np.full(40, -.012))
    m.tube(Q, np.linspace(.026, .004, 40), 7, C['stem'], d=y1, phase=ph, B=.4, A=1.0, root=Q[0])
    return m, dict(note=f'curled dry {kind} leaf, pivot under its resting point', tilt=tilt, rest=True)

# ---------------------------------------------------------------- wood
def limb(m, rng, pts, radii, sides, seed, knots=0.25, ridge=0.10, spiral=0.0, hulls=0, cap=(True, True), A=0.7):
    pts = np.asarray(pts, float); n = len(pts)
    radii = np.broadcast_to(radii, (n,))
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    a = np.arange(sides) / sides * 2 * np.pi
    AA, SS = np.meshgrid(a, arc)
    r0 = float(np.mean(radii))
    q = np.stack([np.cos(AA) * r0, np.sin(AA) * r0, SS], -1)
    tw = AA + SS * spiral + 1.6 * (noise(q, 1.3, seed + 5) - .5)
    qt = np.stack([np.cos(tw) * r0, np.sin(tw) * r0, SS * 0.16], -1)
    r = (1 + knots * 2 * (noise(q, 1.1 / max(r0, .12) * .5, seed) - .5)
           + ridge * 2.2 * (0.5 - np.abs(noise(qt, 3.0 / max(r0, .12) * .55, seed + 1) - .5) * 2)
           + 0.07 * (noise(q, 14, seed + 2) - .5) + 0.05 * (noise(q, 34, seed + 3) - .5))
    m.tube(pts, radii, sides, metric=True, rmul=r, d=arc, phase=0.0, B=rng.random(), A=A, cav=np.clip((1.05 - r) * 2.2, 0, 1).reshape(-1), cap=cap, R=1.0)
    if hulls: m.hull(pts, radii * 1.04, hulls)

def bez(ctrl, n):
    ctrl = np.array(ctrl, float)
    t = np.linspace(0, 1, n)[:, None]
    P = [ctrl.copy() for _ in range(1)]
    Q = np.repeat(ctrl[None], n, 0)
    while Q.shape[1] > 1:
        Q = Q[:, :-1] * (1 - t[:, None]) + Q[:, 1:] * t[:, None]
    return Q[:, 0]

def jitter(P, amp, scale, seed):
    off = np.stack([noise(P, scale, seed + k) - .5 for k in range(3)], -1)
    fade = np.clip(np.linspace(0, 6, len(P)), 0, 1)[:, None]
    return P + off * amp * 2 * fade

def twig(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['bark'])
    nodes = np.array([(-3.5, .05, .20), (-2.2, -.14, .19), (-.9, .10, .23), (.35, .02, .18), (1.7, .24, .20), (2.6, .08, .17), (3.5, .26, .16)])
    t = np.linspace(0, 1, 260)
    at = np.linspace(0, 1, len(nodes))
    P = np.stack([np.interp(t, at, nodes[:, k]) for k in range(3)], 1)
    P = jitter(P, .05, 2.2, seed)
    rad = np.interp(t, [0, .5, 1], [.165, .125, .075])
    for f in at[1:-1]: rad = rad * (1 + .30 * np.exp(-((t - f) / .012) ** 2))
    limb(m, rng, P, rad, 36, seed, knots=.12, ridge=.07, hulls=6)
    branches = [(2, [(.0, .0, 0), (.6, .55, .12), (1.0, 1.0, .34), (1.55, 1.25, .30)], .085), (4, [(0, 0, 0), (.45, -.40, .05), (.75, -.82, .02), (1.25, -1.0, .10)], .065),
                (5, [(0, 0, 0), (.2, .22, .2), (.45, .28, .38)], .045)]
    for i, (node, pts, r) in enumerate(branches):
        B = jitter(bez(np.array(pts) + nodes[node], 60), .03, 3, seed + 10 + i)
        limb(m, rng, B, np.linspace(r, r * .55, 60), 22, seed + 20 + i, knots=.12, ridge=.07, hulls=2 if i < 2 else 1)
    for i in range(14):                                                    # buds and leaf scars
        k = rng.integers(10, 250)
        out = nz(np.array([rng.normal(0, .3), rng.choice([-1, 1]), rng.uniform(0, .9)]))
        base = P[k] + out * rad[k] * .7
        u = np.linspace(0, 1, 8)
        ln = rng.uniform(.12, .24)
        Q = base + nz(out + np.array([.9, 0, 0]))[None] * (u * ln)[:, None]
        m.tube(Q, .006 + .058 * np.sin(np.pi * np.clip(u * .8 + .12, 0, 1)) * (1 - u * .5), 10, metric=True, d=0, phase=0, B=rng.random(), A=.6, cap=(False, True))
    for end, sgn in ((P[0], -1), (P[-1], 1)):                              # splintered ends
        for i in range(7):
            o = np.array([0, rng.normal(0, 1), rng.normal(0, 1)]); o = nz(o) * rng.uniform(.01, .09 if sgn < 0 else .045)
            Q = np.array([end + o - [sgn * .05, 0, 0], end + o + [sgn * rng.uniform(.07, .25), 0, 0] + rng.normal(0, .02, 3)])
            m.tube(Q, [.03, .003], 5, metric=True, d=0, phase=0, B=.9, A=1.0, cap=(False, True))
    return m, dict(note='knotted dry twig, 3 side shoots, buds, splintered ends', ground=True, fitx=7.0, collision='ucx')

def rootlets(m, rng, P, rad, n, seed, length=(.5, 1.6), r=.04):
    for i in range(n):
        k = rng.integers(len(P) // 12, len(P) - 2)
        t = nz(P[k + 1] - P[k])
        out = nz(np.cross(t, rng.normal(0, 1, 3)))
        ln = rng.uniform(*length)
        base = P[k] + out * rad[k] * .7
        mid = base + out * ln * .4 + t * ln * .25
        e = mid + out * ln * .2 + t * ln * .3 - UP * ln * .6
        e[2] = max(e[2], .03); mid[2] = max(mid[2], .05)
        Q = jitter(bez([base, mid, e], 20), .06, 4, seed + i)
        Q[:, 2] = np.maximum(Q[:, 2], .02)
        limb(m, rng, Q, np.linspace(r * rng.uniform(.6, 1.3), .006, 20), 7, seed + i, knots=.2, ridge=.05, cap=(False, True), A=.8)

def root(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['bark'])
    P = bez([(-8, 0, .75), (-5.5, 1.6, .5), (-3.2, -1.9, 2.3), (-.8, .2, .2), (1.6, 2.4, -.2), (3.6, -2.2, 2.2), (5.6, -.3, .1), (8, .8, .2)], 340)
    P = jitter(P, .38, .9, seed)
    t = np.linspace(0, 1, len(P))
    rad = np.interp(t, [0, .08, .3, .55, .8, 1], [.95, .78, .62, .48, .30, .09])
    limb(m, rng, P, rad, 72, seed, knots=.36, ridge=.19, spiral=1.1, hulls=16)
    for i in range(60):                                                    # splintered butt
        a, r_ = rng.random() * 6.28, rng.random() ** .5 * .82
        o = np.array([0, np.cos(a) * r_, np.sin(a) * r_])
        Q = np.array([P[0] + o + [.2, 0, 0], P[0] + o + [-.08, 0, 0] + rng.normal(0, .03, 3),
                      P[0] + o + [-.12 - rng.random() ** 2 * .45, 0, 0] + rng.normal(0, .07, 3)])
        Q[:, 2] = np.maximum(Q[:, 2], .03)
        w_ = rng.uniform(.08, .19)
        m.tube(Q, [w_, w_ * .8, w_ * .22], 5, metric=True, d=0, phase=0, B=rng.random(), A=1.0, cap=(False, True),
               rmul=1 + .9 * (rng.random((3, 5)) - .5))
    twin = P + np.stack([0 * t, np.sin(t * 17) * rad * 1.05, np.cos(t * 17) * rad * .85], 1)
    sl = slice(20, 250)
    limb(m, rng, jitter(twin[sl], .1, 1.6, seed + 3), rad[sl] * .42, 36, seed + 4, knots=.2, ridge=.12, spiral=1.4, hulls=7)
    for i, (k, pts, r) in enumerate([(50, [(0, 0, 0), (.4, -1.5, .3), (1.6, -2.3, -.4), (2.8, -2.4, -.6)], .34),
                                     (130, [(0, 0, 0), (.9, 1.3, .2), (1.4, 2.4, -.2), (2.7, 2.7, -.4)], .26),
                                     (215, [(0, 0, 0), (.2, -1.0, .1), (1.1, -1.6, -.5), (1.6, -2.6, -.5)], .22),
                                     (268, [(0, 0, 0), (.8, .9, .3), (1.9, 1.2, .1)], .15)]):
        B = bez(np.array(pts) + P[k], 90)
        B[:, 2] = np.maximum(B[:, 2], .08)
        B = jitter(B, .14, 1.6, seed + 30 + i)
        B[:, 2] = np.maximum(B[:, 2], .06)
        limb(m, rng, B, np.linspace(r, r * .22, 90), 28, seed + 30 + i, knots=.22, ridge=.11, spiral=1.0, hulls=4)
    rootlets(m, rng, P, rad, 46, seed + 60)
    return m, dict(note='gnarled root with a twisting twin, 4 side roots, rootlets', ground=True, fitx=16.0, collision='ucx')

def root_knot(seed):
    rng = np.random.default_rng(seed)
    m = Mesh(['bark'])
    t = np.linspace(0, 1, 190)
    n = 10
    for i in range(n):
        a0 = i * GOLD + rng.normal(0, .2)
        turn = np.pi * rng.uniform(.75, 1.15) * rng.choice([-1, 1])
        ang = a0 + turn * (t * t * (3 - 2 * t)) + .5 * np.sin(t * 9 + i)
        rho = rng.uniform(3.3, 4.0) * np.abs(2 * t - 1) ** 1.25 + rng.uniform(.25, 1.15)
        H = rng.uniform(.7, 2.7) if i > 2 else rng.uniform(2.4, 3.2)
        z = .1 + H * np.sin(np.pi * t) ** 1.3 + .35 * np.sin(np.pi * t) * np.sin(t * 13 + i * 2)
        P = np.stack([rho * np.cos(ang), rho * np.sin(ang), z], 1)
        P = jitter(P, .26, 1.4, seed + i)
        P[:, 2] = np.maximum(P[:, 2], .07)
        r = rng.uniform(.2, .44)
        rad = r * np.interp(t, [0, .15, .5, .85, 1], [.16, .72, 1.12, .66, .13])
        limb(m, rng, P, rad, 30, seed + i * 3, knots=.34, ridge=.18, spiral=1.8, hulls=6)
        rootlets(m, rng, P, rad, 5, seed + 100 + i * 9, (.35, 1.1), .045)
    u = np.linspace(0, 1, 60)
    spine = np.stack([(u - .5) * 2.0, .3 * np.sin(u * 6), .75 + .2 * np.sin(u * 9)], 1)
    limb(m, rng, spine, .85 * np.sin(np.pi * np.clip(u * .9 + .05, 0, 1)) ** .7, 64, seed + 50, knots=.55, ridge=.2, spiral=2.0, hulls=3)
    return m, dict(note='ten roots woven round a burl', ground=True, fitxy8=8.0, collision='ucx')

ASSETS = {
    'SM_FernLarge': lambda: fern(11, 11.0, 5, 11, fiddles=2), 'SM_FernMedium': lambda: fern(12, 8.0, 5, 11, fiddles=1), 'SM_FernSmall': lambda: fern(13, 5.0, 5, 10, fiddles=1),
    'SM_FernFrond': lambda: fern_frond(14, 8.0), 'SM_FernFiddlehead': lambda: fiddlehead(15),
    'SM_BroadleafPlant': lambda: broadleaf_plant(21), 'SM_BroadleafLeaf': lambda: broadleaf_leaf(22),
    'SM_IvyStrand': lambda: ivy_strand(31, 14.0, 0.36), 'SM_IvyStrandShort': lambda: ivy_strand(32, 6.0, 0.32), 'SM_IvyClimb': lambda: ivy_climb(33),
    'SM_GrassTuftA': lambda: grass(41, 42, 4.0, top=4.2), 'SM_GrassTuftB': lambda: grass(42, 58, 4.4, culms=3, spread=.48, top=5.0), 'SM_GrassTuftC': lambda: grass(43, 28, 3.1, spread=.3, top=3.1),
    'SM_CloverPatch': lambda: clover_patch(51), 'SM_CloverSingle': lambda: clover_single(52),
    'SM_MossCushionA': lambda: moss(61, 1.1, .82, .088, 16, 8), 'SM_MossCushionB': lambda: moss(62, 2.2, 1.35, .112, 34, 7),
    'SM_MushroomCluster': lambda: mushrooms(71, CLUSTER), 'SM_MushroomSingle': lambda: mushrooms(72, SINGLE),
    'SM_MoonflowerClosed': lambda: moonflower(81, False), 'SM_MoonflowerOpen': lambda: moonflower(81, True),
    'SM_DeadLeafA': lambda: dead_leaf(91, 'oak', 2.6, 2.3, 1.5, .31, 2, .9, .1), 'SM_DeadLeafB': lambda: dead_leaf(92, 'beech', 2.6, 1.7, 1.7, .29, 2, -.7, -.08),
    'SM_DeadLeafC': lambda: dead_leaf(93, 'willow', 2.7, 2.1, 1.7, .24, 2, 1.7, .05),
    'SM_Twig': lambda: twig(101), 'SM_Root': lambda: root(102), 'SM_RootKnot': lambda: root_knot(103),
}
