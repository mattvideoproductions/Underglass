"""Cornu aspersum: 5 m shell, foot along +X, crawling on z = 0."""
import math
import numpy as np
from geo import *

TAU = 2 * math.pi
TURNS = 4.6
END = 5 * TAU                                 # aperture angle; growth tangent there is local -Y
START = END - TURNS * TAU
K = math.log(2.02) / TAU                      # whorl expansion
SC = 1.50                                     # metres per shell unit (diameter about 5 m)
APC = np.array((.72, .12, 1.34))              # aperture centre in the world

def frame():
    xw = nz(np.array((.95, .05, -.30)))        # from the coil axis to the aperture: forward, a little down
    t = np.array((-.28, .10, -.95)); t = nz(t - xw * np.dot(t, xw))      # the tube leaves downwards
    zw = np.cross(xw, -t)                     # apex axis: out to the right
    return np.stack([xw, -t, zw], 1)          # columns: local x, y, z

def section_point(th, al, flare=0.0):
    """Shell surface (local, unscaled): th = whorl angle, al = angle round the tube (rad)."""
    g = np.exp(K * (th - END))
    pole = smooth(START, START + 1.4, th)
    r = np.stack([np.cos(th), -np.sin(th), 0 * th], -1)
    c = r * (1.0 * g)[..., None]
    c[..., 2] += 1.30 * (1 - g) - .0
    a = .93 * g * pole * (1 + flare); b = 1.02 * g * pole * (1 + flare)
    tilt = math.radians(-18)
    ca, sa = np.cos(al), np.sin(al)
    u = a * ca * math.cos(tilt) - b * sa * math.sin(tilt)
    v = a * ca * math.sin(tilt) + b * sa * math.cos(tilt)
    return c + r * u[..., None] + np.array((0, 0, 1.0)) * v[..., None], c

def shell():
    r = rng('sn_shell')
    Rm = frame()
    apc_local = section_point(np.array(END), np.array(0.0))[1]
    origin = APC - Rm @ (apc_local * SC)
    W = lambda P: P * SC @ Rm.T + origin
    # rows spaced by arc length^0.6 so the big whorls get the resolution
    fine = np.linspace(START, END, 4000)
    dens = np.exp(K * (fine - END) * .55)
    cum = np.concatenate([[0], np.cumsum((dens[1:] + dens[:-1]) / 2)])
    nu, nv = 350, 126
    th = np.interp(np.linspace(0, cum[-1], nu), cum, fine)
    al = math.radians(128) - np.linspace(0, 1, nv) * TAU
    ph = np.linspace(0, 1, nv)

    def surface(th_rows, al_, scale_in=1.0):
        T = th_rows[:, None] * np.ones(len(al_))
        A = np.ones((len(th_rows), 1)) * al_
        skew = .15 * np.sin(A) * smooth(END - 3, END, T)            # oblique growth lines and aperture edge
        lipz = smooth(END - .30, END, T)
        P, c = section_point(T + skew, A, .085 * lipz ** 2)
        return P, c, T

    P, c, T = surface(th, al)
    g = np.exp(K * (T - END))
    A = np.ones((nu, 1)) * al
    Pw = W(P); cw = W(c)
    base = Sheet(Pw, 'x')
    N = base.outward(cw)
    d = (fbm(Pw * .9, 700, 3) - .5) * .09 * g
    d += (fbm(Pw * 5, 701, 2) - .5) * .022 * np.sqrt(g)
    d += .010 * g * (np.abs(np.sin(T * 17 + fbm(Pw * 1.5, 702) * 6)) ** .5 - .6) * smooth(END - 14, END - 6, T)   # coarse growth ribs
    hammer = worley(Pw * 3.4, 703)[0]
    d += (hammer - .5) * .020 * g                                    # the dimpled surface of the species
    for _ in range(3):                                              # healed breaks: a step across the whorl
        t0 = r.uniform(END - 7, END - 1.2); a0 = r.uniform(.05, .6)
        ph2 = np.ones((nu, 1)) * ph
        d -= .012 * np.exp(-((T - t0 - .15 * fbm(Pw * 4, 704)) / .025) ** 2) * np.exp(-((ph2 - a0) / .2) ** 2)
    d *= smooth(START + .6, START + 2.5, T)
    Pw = Pw + N * d[..., None]
    th_f = T - START
    ph_f = np.ones((nu, 1)) * ph
    lipm = smooth(END - .17, END - .05, T)
    # suture groove: where this whorl runs under the one before
    cav = np.exp(-((ph_f - .02) / .035) ** 2) * .7 + np.exp(-((ph_f - .98) / .04) ** 2) * .4
    up = smooth(.1, .8, N[..., 2])
    moss = np.clip(smooth(19, 10, th_f) * up * smooth(.42, .62, fbm(Pw * 1.7, 705, 3)) * 1.6 + np.exp(-((ph_f - .02) / .03) ** 2) * up * smooth(.5, .7, fbm(Pw * 2.5, 706)), 0, 1)
    Pw = Pw + N * (moss * fbm(Pw * 16, 707) * .03 * np.sqrt(g))[..., None]
    wear = np.clip(lipm * .7 + smooth(17, 8, th_f) * .5, 0, 1)
    outer = Sheet(Pw, 'sn_shell', 1.0, wear, cav, th=th_f, ph=ph_f, lipm=lipm, moss=moss)
    # inside of the last turn, seen through the mouth
    ni = 90
    thi = np.linspace(END - 6.2, END, ni)
    ali = al[::2] if (nv - 1) % 2 == 0 else math.radians(128) - np.linspace(0, 1, 64) * TAU
    Pi, ci, Ti = surface(thi, ali)
    Piw, ciw = W(Pi), W(ci)
    Ni = nz(Piw - ciw)
    thick = (.045 + .045 * smooth(END - .5, END, Ti)) * np.exp(K * (Ti - END) * .7)
    Piw = Piw - Ni * thick[..., None]
    inner = Sheet(Piw, 'sn_shell_in', .35, cav=.5 * smooth(END, END - 3, Ti), th=Ti - START, ph=0, lipm=smooth(END - .14, END - .02, Ti), moss=0)
    # rolled lip joining outer and inner edges
    a_o = Pw[-1]
    a_i = np.stack([np.interp(np.linspace(0, 1, nv), np.linspace(0, 1, len(ali)), Piw[-1][:, k]) for k in range(3)], 1)
    fwd = nz(Pw[-1] - Pw[-3])
    mid = (a_o + a_i) / 2
    half = np.linalg.norm(a_o - a_i, axis=1, keepdims=True) / 2
    rows = [a_o, a_o * .75 + mid * .25 + fwd * half * .85, mid + fwd * half * 1.25, a_i * .75 + mid * .25 + fwd * half * .85, a_i]
    lip = Sheet(np.stack(rows), 'sn_shell', .8, .9, 0, th=END - START, ph=ph, lipm=1, moss=0)
    sheets = [outer, inner, lip]
    hulls = []
    for a, b in ((END - math.pi * 1.0, END), (END - math.pi * 2.0, END - math.pi * .95), (END - math.pi * 3.3, END - math.pi * 1.9), (START, END - math.pi * 3.2)):
        sel = (th >= a - .05) & (th <= b + .05)
        hulls.append(cloud([Sheet(Pw[sel], 'x')], None, 60))
    aperture = Pw[-1].copy()
    p = Part('SM_SN_Shell', sheets, hulls, 'shell; pivot = centre of the mouth where it sits on the body; vertex A = moss on the old whorls', APC)
    return p, aperture

def skin(P, N, amp=1.0, size=.125, seed=720, stretch=(.5, 1.0, 1.0)):
    """Elongated wet tubercles separated by grooves."""
    warp = np.stack([fbm(P * 2.2, seed + k, 2) - .5 for k in range(3)], -1) * .55
    q = P * np.array(stretch) / size + warp
    f1, f2, cid = worley(q, seed + 5)
    e = f2 - f1
    dome = smooth(.0, .55, e)
    d = amp * ((dome - .65) * .034 + (cid - .5) * .007) + (fbm(P * 1.6, seed + 6) - .5) * .06 * amp
    return d, 1 - smooth(.02, .2, e), smooth(.18, .55, e)

def body(aperture):
    r = rng('sn_body')
    # foot: flat sole, frilled margin, keeled tail
    nx, ns = 236, 140
    t = samples_capped(nx, .5)
    x = -4.35 + 8.05 * t
    w = curve1([(-4.35, .04), (-3.8, .34), (-2.8, .74), (-1.5, 1.05), (.2, 1.18), (1.6, 1.02), (2.7, .80), (3.35, .62), (3.7, .20)], x)
    h = curve1([(-4.35, .07), (-3.6, .34), (-2.5, .66), (-1.2, .98), (0, 1.10), (1.0, .90), (2.0, .55), (3.0, .34), (3.7, .12)], x)
    end = np.sqrt(np.clip(1 - (1 - np.clip(t / .03, 0, 1)) ** 2, 0, 1)) * np.sqrt(np.clip(1 - (1 - np.clip((1 - t) / .05, 0, 1)) ** 2, 0, 1))
    w, h = w * end, h * end
    an = np.linspace(0, TAU, ns)
    c, s = np.cos(an), np.sin(an)
    F = np.zeros((nx, ns, 3))
    F[..., 0] = x[:, None]
    F[..., 1] = w[:, None] * np.sign(c) * np.abs(c) ** .72
    F[..., 2] = np.where(s >= 0, .075 + h[:, None] * np.abs(s) ** .95, .075 - .072 * np.abs(s) ** .35)
    X = F[..., 0]
    edge = np.exp(-((F[..., 2] - .09) / .09) ** 2) * (np.abs(c)[None, :] > .75)
    F[..., 1] *= 1 + edge * (.055 + .045 * np.sin(X * 9 + 3 * fbm(F * 2, 710)) + .02 * np.sin(X * 23))
    ref = np.stack([X, 0 * X, np.full(X.shape, .3)], -1)
    N = Sheet(F, 'x').outward(ref)
    d, groove, bump = skin(F, N)
    upper = smooth(.06, .22, F[..., 2])
    d *= upper * np.minimum(1, w / .3)[:, None]
    d -= .06 * np.exp(-((F[..., 2] - .24) / .035) ** 2) * (np.abs(c)[None, :] > .6) * np.minimum(1, w / .4)[:, None]   # margin furrow
    d += .035 * np.exp(-(F[..., 1] / .07) ** 2) * (X < -1.6) * (F[..., 2] > .25)                                        # tail keel
    F = F + N * d[..., None]
    F[:, -1] = F[:, 0]
    foot = Sheet(F, 'sn_skin', 1.0, cav=groove * upper * .7, groove=groove * upper, bump=bump * upper, edge=np.maximum(edge * .8, 1 - smooth(.02, .2, F[..., 2])))
    # neck and head lifting off the foot
    path = [(.2, .05, .56), (1.3, .02, .62), (2.35, 0, .63), (3.05, 0, .68), (3.55, 0, .72), (3.90, 0, .60), (4.05, 0, .46)]
    ra = lambda s: np.interp(s, [0, .2, .5, .72, .86, .96, 1], [.62, .66, .50, .50, .40, .22, 0])
    rb = lambda s: np.interp(s, [0, .2, .5, .72, .86, .96, 1], [.54, .56, .50, .47, .38, .22, 0])
    nk = tube(path, ra, rb, 'sn_skin', 120, 96)
    Nn = Sheet(nk.P, 'x').outward(nk.P.mean(axis=1, keepdims=True))
    d, groove, bump = skin(nk.P, Nn, .9, .11, 730)
    d *= np.clip((1 - nk.fields['s']) / .08, 0, 1)
    nk.P = nk.P + Nn * d[..., None]
    nk.P[:, -1] = nk.P[:, 0]
    nk.cav = groove * .7
    nk.fields.update(groove=groove, bump=bump, edge=np.zeros(groove.shape))
    sheets = [foot, nk]

    def blob(sh, amp, size, seed, edge=0.0):
        Nb = sh.outward(sh.P.reshape(-1, 3).mean(0))
        d, gr, bu = skin(sh.P, Nb, amp, size, seed)
        sh.P = sh.P + Nb * d[..., None]
        sh.P[:, -1] = sh.P[:, 0]
        sh.cav = gr * .6
        sh.fields = dict(groove=gr, bump=bu, edge=np.full(gr.shape, edge))
        sheets.append(sh)

    # the soft hump that carries the shell, and the thick collar round its mouth
    cen = aperture.mean(0)
    blob(ellipsoid((cen[0] - .25, cen[1], 1.0), (1.25, .80, .58), 'sn_skin', 60, 80), .5, .17, 740)
    ring = cen + (aperture - cen) * .93 + np.array((0, 0, -.03))
    ring = ring[::4]
    ring = np.vstack([ring, ring[:1]])
    col = tube(ring, lambda s: .15 + .04 * np.sin(s * 37), None, 'sn_skin', 150, 28, dens=.7)
    col.cav = np.zeros(col.P.shape[:2])
    nc = Sheet(col.P, 'x').outward(col.P.mean(axis=1, keepdims=True))
    d, gr, bu = skin(col.P, nc, .6, .12, 750)
    col.P = col.P + nc * d[..., None]; col.P[:, -1] = col.P[:, 0]
    col.cav = gr * .6; col.fields.update(groove=gr, bump=bu, edge=np.full(gr.shape, .35))
    sheets.append(col)
    for sd in (-1, 1):
        # lips and the short lower feelers
        blob(ellipsoid((3.84, sd * .17, .37), (.22, .20, .15), 'sn_skin', 26, 34, dens=.8), .35, .09, 760 + sd, .3)
        lt = tube([(3.74, sd * .24, .46), (4.08, sd * .38, .32), (4.38, sd * .50, .18)], lambda s: np.interp(s, [0, .5, .85, .94, 1], [.115, .072, .055, .060, 0]), None, 'sn_skin', 44, 24, dens=.8)
        lt.fields.update(groove=np.zeros(lt.P.shape[:2]), bump=np.zeros(lt.P.shape[:2]), edge=np.full(lt.P.shape[:2], .4))
        sheets.append(lt)
        blob(ellipsoid((3.40, sd * .24, 1.01), (.24, .17, .15), 'sn_skin', 24, 32, dens=.7), .25, .09, 770 + sd)       # stalk roots
    hulls = [cloud([foot], lambda V, a=a, b=b: (V[:, 0] >= a) & (V[:, 0] <= b), 60) for a, b in ((-4.4, -2.3), (-2.35, -.3), (-.35, 1.8))]
    hulls.append(cloud([foot, nk], lambda V: V[:, 0] >= 1.75, 70))
    return Part('SM_SN_Body', sheets, hulls, 'foot, neck, head, lower feelers, mantle collar; pivot = ground under the middle', (0, 0, 0))

def eyestalk():
    r = rng('sn_stalk')
    path = [(-.10, 0, -.02), (.45, 0, .03), (1.05, 0, .02), (1.62, 0, -.02), (1.80, 0, -.025)]
    rad = lambda s: np.interp(s, [0, .06, .3, .78, .86, .93, .975, 1], [.17, .165, .12, .085, .118, .122, .085, 0])
    sh = tube(path, rad, None, 'sn_stalk', 190, 48,
              disp=lambda P, s, a: -.008 * np.abs(np.sin(s * 150 + fbm(P * 9, 780) * 5)) * (s < .8) + (worley(P * 24, 781)[0] - .5) * .014)
    s = sh.fields['s']
    z = np.zeros(sh.P.shape[:2])
    sh.fields.update(tip=smooth(.82, .95, s), groove=z, bump=z, edge=z + .5)
    sh.cav = z + .2 * (s < .1)
    eye = ellipsoid((1.775, -.035, .045), (.055, .055, .055), 'sn_eye', 18, 24)
    return Part('SM_SN_Eyestalk', [sh, eye], [cloud([sh], None, 40)], 'upper tentacle with eye, canonical left; mirrored for right; pivot = base')

def build():
    sp, aperture = shell()
    parts = [body(aperture), sp, eyestalk()]
    for p in parts:
        p.localise()
    ins = []
    def add(part, mesh, parent, pos, axis, rot=(0, 0, 0), mirror=False):
        ins.append(dict(part=part, mesh=mesh, parent=parent, joint_position_m=[round(float(x), 4) for x in pos], joint_axis=list(axis),
                        rest_rotation_deg=list(rot), mirror=mirror))
    add('body', 'SM_SN_Body', None, (0, 0, 0), (0, 0, 1))
    add('shell', 'SM_SN_Shell', 'body', APC, (0, 1, 0))
    add('eyestalk_L', 'SM_SN_Eyestalk', 'body', (3.40, .24, 1.04), (0, -1, 0), (0, -52, 24))
    add('eyestalk_R', 'SM_SN_Eyestalk', 'body', (3.40, -.24, 1.04), (0, -1, 0), (0, -43, -27), True)
    return parts, ins
