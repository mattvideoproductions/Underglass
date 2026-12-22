"""B4-B6 and shed skins: underwing moth, earthworm chain, chrysalis, cicada shell, woodlouse shed."""
import numpy as np
from core import *
from bits import *
from crawl import *

MS = 'creature_moth'

# ================================================================ moth wings
FORE = (np.array([(.14, 0), (.32, .45), (.40, 1.05), (.30, 1.55), (.04, 1.87)]), np.array([(-.24, 0), (-.50, .32), (-.74, .82), (-.70, 1.38), (-.34, 1.76), (.04, 1.87)]))
HIND = (np.array([(.02, 0), (.04, .42), (-.10, .88), (-.45, 1.25)]), np.array([(-.34, 0), (-.82, .2), (-1.06, .55), (-.98, .98), (-.72, 1.20), (-.45, 1.25)]))

def wing(name, shape, hind, r):
    nu, nv = 96, 62
    lead = catmull(np.c_[shape[0], np.zeros(len(shape[0]))], nu)
    trail = catmull(np.c_[shape[1], np.zeros(len(shape[1]))], nu)
    s = np.linspace(0, 1, nu); c = np.linspace(0, 1, nv) ** .9
    P = lead[:, None, :] * (1 - c[None, :, None]) + trail[:, None, :] * c[None, :, None]
    # frayed outer margin: scallops, nicks and a split
    edge = smooth(.86, 1.0, c)[None, :] * smooth(.06, .2, s)[:, None]
    nick = (.018 * np.abs(np.sin(s * np.pi * 15)) - .014)[:, None] + (vnoise(np.stack([s * 26, s * 0, s * 0], 1), 31) - .55)[:, None] * .09 * np.ones(nv)
    tear = np.exp(-((s - (.56 if hind else .64)) / .014) ** 2)[:, None] * .17 + np.exp(-((s - .33) / .02) ** 2)[:, None] * .05
    d = nz(trail - lead)
    P = P + d[:, None, :] * (edge * (nick - tear * np.ones(nv)))[..., None]
    ang = np.arctan2(P[..., 1], -(P[..., 0] - .06))
    rho = np.hypot(P[..., 0] - .06, P[..., 1])
    vein = 0
    for a0 in ((.25, .55, .9, 1.3, 1.72, 2.2) if not hind else (.2, .48, .8, 1.15, 1.55, 2.0)):
        vein = vein + np.exp(-((ang - a0 - .08 * np.sin(rho * 2.3 + a0 * 5)) * np.maximum(rho, .12) / .011) ** 2)
    vein = np.clip(vein, 0, 1) * smooth(.02, .12, c)[None, :]
    vein = np.maximum(vein, np.exp(-(c[None, :] / .02) ** 2) * np.ones((nu, 1)))
    P[..., 2] = .045 * np.sin(c * np.pi)[None, :] * np.sin(s * np.pi * .8)[:, None] + .009 * vein * (1 - s[:, None] * .6) + (fbm(P * 3, 33, 3) - .5) * .02 + (fbm(P * 17, 34, 2) - .5) * .004
    P[..., 2] += edge * (fbm(P * 8, 35, 2) - .5) * .05
    th = .004 + .008 * vein
    N = nz(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    if N[..., 2].mean() < 0: N = -N
    kind = 'hind' if hind else 'fore'
    sh = thick_shell(P, N, th, kind, kind + '_under', dens_in=.55, wu=s[:, None] * np.ones(nv), wv=np.ones((nu, 1)) * c[None, :], vein=vein)
    tag(sh, MS)
    items = list(sh)
    for col, n, ln, hr, kk in ((P[:, -1], 340, .05 if hind else .038, .0026, 'fringe'), (P[:, int(nv * .03)], 90, .08, .0028, 'fuzz')):
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(col, axis=0), axis=1))])
        q = r.uniform(.04, .98 if kk == 'fringe' else .4, n) * arc[-1]
        p = np.stack([np.interp(q, arc, col[:, k]) for k in range(3)], 1)
        out = nz(np.stack([np.interp(q, arc, d[:, k]) for k in range(3)], 1)) if kk == 'fringe' else np.tile((0.6, 0, .6), (n, 1))
        items.append(tag(hairs(p, out + r.normal(0, .18, (n, 3)) * (1, 1, .4), ln * r.uniform(.6, 1.3, n), hr, hr * .2, kind=kk + ('_h' if hind else ''), segs=3), MS))
    return P, items

def mo_body(r):
    s = MS; body = []
    wob = lambda f, a: (lambda P, u, an: (fbm(P * f, 41, 3) - .5) * a)
    th = loft([-.12, 0, .14, .30, .40], [.10, .20, .22, .17, .08], [.44, .53, .55, .50, .42], [.24, .18, .17, .2, .27], 'mthorax', 30, 36, disp=wob(14, .03))
    ab = loft([-1.02, -.86, -.58, -.3, -.08], [.035, .10, .165, .175, .12], [.34, .41, .46, .46, .43], [.27, .20, .16, .17, .23], 'mabdomen', 46, 40,
              disp=lambda P, u, an: -.022 * np.exp(-((((P[..., 0] + .08) / .135) % 1 - .5) / .07) ** 2) + (fbm(P * 20, 42, 3) - .5) * .016)
    head = loft([.34, .42, .52, .58], [.09, .14, .12, .05], [.46, .50, .47, .40], [.28, .24, .26, .3], 'mhead', 26, 36)
    body += [tag(th, s), tag(ab, s), tag(head, s)]
    for sg in (-1, 1):
        f = lambda P: np.clip(1 - worley(P * 55, 44)[0] * 1.6, 0, 1) * .005
        body.append(tag(ellipsoid((.50, sg * .12, .37), (.078, .068, .082), 'meye', 14, 18, disp=f), s))
        body.append(tag(tube([(.53, sg * .045, .30), (.66, sg * .075, .31), (.72, sg * .07, .37)], capr([(0, .04), (.6, .032), (1, .012)], .1, .2), kind='mpalp', nring=12, nseg=10), s))
        for i, (x, yaw) in enumerate(((.27, 40), (.10, 4), (-.06, -38))):
            h = np.array((x, sg * .11, .23)); a = np.radians(yaw)
            out = np.array((np.sin(a), sg * np.cos(a), 0))
            pts = [h, h + out * .24 + (0, 0, .03), h + out * .46 + (0, 0, -.11), h + out * .52 + (0, 0, -.2), h + out * .66 + (0, 0, -.226)]
            body += limb(pts, [(.034, .026), (.024, .018), (.014, .011), (.011, .007)], s, 'mleg', r, nseg=6, spines=3, slen=.035, shr=.003, hair=7, hlen=.035, hhr=.002, claw=.03)
    # coiled tongue
    t = np.linspace(0, 4.6 * np.pi, 70)
    rr = .085 * np.exp(-t / 16)
    coil = np.stack([.58 + rr * np.sin(t), t * 0 + .0, .27 - .085 + rr * np.cos(t)], 1)
    body.append(tag(tube(coil, lambda q: .014 * (1 - .65 * q), kind='mtongue', nring=70, nseg=6, smooth_path=False), s))
    body.append(surf_hairs([th], 420, .085, .0031, r, 'mfuzz', s, lean=(-1, 0, .35), lift=.6))
    body.append(surf_hairs([ab], 300, .05, .0026, r, 'mfuzz', s, lean=(-1, 0, .05), lift=.4))
    body.append(surf_hairs([head], 110, .06, .0026, r, 'mfuzz', s, lean=(.6, 0, .5), mask=lambda P, N: (P[:, 2] > .4)))
    return P_('SM_MO_Body', body, [cloudpts(th.P, 30), cloudpts(ab.P, 30), cloudpts(head.P, 20)], collision='convex', notes='furry body with legs, palps, eyes and coiled tongue; pivot on the ground under the thorax')

def g_moth():
    r = rng('moth')
    parts = [mo_body(r)]
    for nm, shape, hind in (('SM_MO_Wing', FORE, False), ('SM_MO_HindWing', HIND, True)):
        P, items = wing(nm, shape, hind, rng(nm))
        L = P_(nm + 'L', items, [cloudpts(P, 30)], collision='convex', notes=('hind' if hind else 'fore') + 'wing, pivot at the root, spreads toward +Y')
        parts.append(L)
        rr = P_(nm + 'R', [], [cloudpts(P * (1, -1, 1), 30)], collision='convex', notes=L.notes.replace('+Y', '-Y'))
        for it in items:                                    # true mirrored mesh sharing the paint
            m = Sheet(it.P * (1, -1, 1), it.kind, it.dens); m.wear, m.cav, m.fields = it.wear, it.cav, it.fields
            m.cuts = getattr(it, 'cuts', []); m.slot = it.slot; m.mirror_of = it
            rr.items.append(m)
        parts.append(rr)
    # antenna: ringed shaft with a fine double comb, along +X from its socket
    pts = [(0, 0, 0), (.3, .06, .13), (.68, .17, .19), (.98, .33, .16), (1.12, .44, .11)]
    ant = [tag(tube(pts, lambda q: .017 * (1 - .6 * q) * (1 + .12 * np.sin(q * 340)), kind='mantenna', nring=130, nseg=10), MS)]
    C_ = catmull(pts, 70); T_ = nz(np.gradient(C_, axis=0))
    side = nz(np.cross(T_, (0, 0, 1.0)))
    for sg in (-1, 1):
        ant.append(tag(hairs(C_[2:-1] + side[2:-1] * sg * .008, side[2:-1] * sg + T_[2:-1] * .7 + (0, 0, -.25), .06 * np.linspace(1, .45, 67), .0028, .0007, kind='mcomb', segs=4), MS))
    parts.append(joint_part('SM_MO_Antenna', ant, 'left antenna, pivot at the socket, runs +X'))
    A = Asm(); A.add('body', 'SM_MO_Body', None, (0, 0, 0), (0, 1, 0))
    for nm, mesh, pos in (('wing', 'SM_MO_Wing', (.16, .14, .47)), ('hindwing', 'SM_MO_HindWing', (-.04, .13, .44))):
        A.add(nm + '_L', mesh + 'L', 'body', pos, (1, 0, 0), flap_deg=[-35, 65])
        A.add(nm + '_R', mesh + 'R', 'body', (pos[0], -pos[1], pos[2]), (-1, 0, 0), flap_deg=[-35, 65])
    A.pair('antenna', 'SM_MO_Antenna', 'body', (.52, .07, .49), rot=(0, -12, 14))
    A.save('moth')
    return parts + sheds()          # one group: they share the creature_moth atlas

# ================================================================ earthworm
def worm_part(name, prof, rings, setae, r, notes, saddle=None, pale=0.0):
    pts = np.array([(x, rr) for x, rr in prof])
    C_ = catmull(np.c_[pts, np.zeros(len(pts))], 150)
    x, rr = C_[:, 0], np.maximum(C_[:, 1], 0); rr[0] = rr[-1] = 0
    a = np.linspace(0, 2 * np.pi, 65)
    P = np.stack([x[:, None] * np.ones(65), rr[:, None] * np.cos(a), rr[:, None] * np.sin(a) * .97], -1)
    groove = 0
    for xr in rings:
        groove = groove + np.exp(-((P[..., 0] - xr - .012 * (vnoise(P * 7, 52) - .5) * 4) / .011) ** 2)
    N = nz(np.stack([P[..., 0] * 0, np.cos(a) * np.ones((150, 1)), np.sin(a) * np.ones((150, 1))], -1))
    outer = (np.arange(150) < 118)[:, None]
    disp = -.013 * groove * outer + (fbm(P * 26, 53, 3) - .5) * .008 + .004 * np.abs(np.sin(a * 23 + P[..., 0] * 6)) * (fbm(P * 9, 54) > .5)
    if saddle is not None:
        disp = disp * (1 - .75 * smooth(.6, .9, np.sin(a) + .5))[None, :]
    P = P + N * (disp * np.clip(rr / .05, 0, 1)[:, None])[..., None]
    P[:, -1] = P[:, 0]
    sh = Sheet(P, 'worm', cav=np.clip(groove * outer, 0, 1), groove=groove * outer, saddle=0.0 if saddle is None else saddle, pale=pale, inner=1.0 - outer * np.ones(65))
    items = [tag(sh, 'creature_worm')]
    for xr in setae:
        ang = np.array([-.55, -.95, -2.2, -2.6]) + r.normal(0, .05, 4)
        rad = np.interp(xr, np.sort(x), rr[np.argsort(x)]) if xr < x.max() else .1
        rad = .212 if abs(rad - .212) > .1 else rad
        roots = np.stack([np.full(4, xr), rad * np.cos(ang) * .97, rad * np.sin(ang) * .95], 1)
        items.append(tag(hairs(roots, np.stack([np.full(4, -.7), np.cos(ang), np.sin(ang)], 1), .045, .0065, .0009, kind='seta', segs=4, sides=4), 'creature_worm'))
    return P_(name, items, [cloudpts(P, 36)], collision='convex', notes=notes)

def g_worm():
    r = rng('worm')
    ball = [(.2, 0.0), (.185, .09), (.13, .162), (.04, .196)]
    socket = [(-.55, .222), (-.62, .232), (-.648, .221), (-.632, .206), (-.56, .197), (-.45, .15), (-.43, 0.0)]
    body = list(reversed(socket)) + [(-.3, .214), (-.12, .208)] + list(reversed(ball))
    seg = lambda xs: list(reversed([(a, b) for a, b in xs]))
    prof = ball + [(-.12, .208), (-.3, .216), (-.5, .221), (-.62, .232), (-.648, .221), (-.632, .206), (-.56, .197), (-.45, .15), (-.43, 0.0)]
    rings = [-.02, -.16, -.31, -.46]
    parts = [worm_part('SM_EW_Segment', prof, rings, [-.09, -.38], r, 'pivot at the front ball joint, runs -X; next joint at -0.6 X; the rear socket covers the next ball when bent'),
             worm_part('SM_EW_Clitellum', [(a, b * (1.07 if -.5 < a < -.05 else 1.0)) for a, b in prof], [-.02, -.46], [-.09, -.38], r, 'saddle segment, same joints', saddle=1.0),
             worm_part('SM_EW_Tail', ball + [(-.12, .205), (-.3, .18), (-.48, .128), (-.62, .07), (-.7, .03), (-.74, 0.0)], rings + [-.6], [-.09, -.38], r, 'last segment, pivot at its ball joint', pale=.6)]
    head = [(.76, 0.0), (.755, .025), (.72, .048), (.66, .058), (.645, .048), (.625, .074), (.55, .11), (.40, .158), (.22, .197), (.06, .22), (-.03, .232), (-.055, .221), (-.04, .206), (.05, .197), (.14, .15), (.16, 0.0)]
    parts.append(worm_part('SM_EW_Head', head, [.08, .2, .31, .41, .50, .57, .625], [.14, .36], r, 'head with prostomium and mouth fold; pivot at the rear socket, runs +X', pale=.35))
    A = Asm(); A.add('head', 'SM_EW_Head', None, (0, 0, .225), (0, 0, 1))
    prev = 'head'
    for i in range(14):
        mesh = 'SM_EW_Clitellum' if i in (4, 5) else 'SM_EW_Segment'
        sc = 1.0 if i < 9 else 1.0 - (i - 8) * .025
        A.add(f'seg_{i}', mesh, prev, (-.6 * i, 0, .225), (0, 0, 1), scale=round(sc, 3), bend_deg=28); prev = f'seg_{i}'
    A.add('tail', 'SM_EW_Tail', prev, (-.6 * 14, 0, .225), (0, 0, 1), scale=.86, bend_deg=28)
    A.save('worm')
    return parts

# ================================================================ chrysalis + shed skins (moth paint group)
def pupa_shell(opened, r):
    nu, nv = 150, 140
    zk = np.array([0, -.08, -.3, -.55, -.9, -1.35, -1.8, -2.2, -2.5, -2.68, -2.8])
    rk = np.array([.09, .21, .34, .46, .48, .60, .62, .52, .37, .22, .0])
    z = np.linspace(-.02, -2.8, nu)
    z = np.where(z < -2.6, z, z)
    rr = curve1(np.stack([-zk, rk], 1), -z); rr[-1] = .008
    g = (np.clip((-z - .95) / 1.3, 0, 1) ** .8 * .72 * (1 - .55 * smooth(2.45, 2.8, -z))) if opened else np.zeros(nu)
    t = np.linspace(0, 1, nv)
    a0 = .0
    rag = (fbm(np.stack([z * 7, z * 0, z * 0], 1), 61, 3) - .5) * (.45 if opened else 0)
    lo = a0 + np.clip(g + rag * (g > .02), 0, None); hi = a0 + 2 * np.pi - np.clip(g - rag * (g > .02), 0, None)
    A = lo[:, None] + (hi - lo)[:, None] * t[None, :]
    P = np.stack([rr[:, None] * np.cos(A), rr[:, None] * np.sin(A) * .92, z[:, None] * np.ones(nv)], -1)
    da = np.angle(np.exp(1j * A))                       # 0 on the front (+X)
    seg = 0
    for zz in (-.34, -.52, -.72, -.94, -1.14):          # abdominal rings, seen all round near the top
        seg = seg + np.exp(-((z - zz) / .022) ** 2)[:, None] * np.ones(nv)
    wcase = np.sqrt(((np.abs(da) - .62) / .62) ** 2 + ((z[:, None] + 1.85) / .78) ** 2)
    low = smooth(1.0, 1.25, -z)[:, None]
    wing_ = (1 - smooth(.93, 1.02, wcase))
    edge = np.exp(-((wcase - 1) / .045) ** 2)
    ant = np.exp(-((np.abs(da) - .06 - .2 * smooth(1.2, 2.3, -z)[:, None]) / .035) ** 2) * ((z < -1.15) & (z > -2.45))[:, None]
    veins = np.exp(-((np.sin(da * 13 + (z[:, None] + 1.2) * 5.5 * np.sign(da)) - 1) / .12) ** 2) * wing_
    ringsback = np.exp(-((((z[:, None] + 1.2) / .21) % 1 - .5) / .055) ** 2) * (np.abs(da) > 1.35) * ((z < -1.2) & (z > -2.4))[:, None]
    keel = np.exp(-((np.abs(da) - np.pi) / .1) ** 2) * np.exp(-((z + 1.0) / .2) ** 2)[:, None]
    eye = np.exp(-(((np.abs(da) - .5) / .2) ** 2 + ((z[:, None] + 2.5) / .1) ** 2))
    N = nz(np.stack([np.cos(A), np.sin(A), (np.gradient(rr) / np.gradient(z))[:, None] * -1 * np.ones(nv)], -1))
    ant = ant * (1 + .35 * np.sin(z * 75))[:, None]                    # beaded antenna cases
    front = np.zeros((nu, nv))
    for off, z1 in ((0.0, -2.62), (.085, -2.3), (.17, -2.02)):           # tongue and folded leg cases lie between the antennae
        front = np.maximum(front, np.exp(-((np.abs(da) - off) / .024) ** 2) * ((z < -1.12) & (z > z1))[:, None])
    ant = np.maximum(ant, front * .7)
    d = .045 * wing_ * low + .032 * edge * low + .034 * ant + .006 * veins - .013 * seg - .012 * ringsback + .09 * keel + .05 * eye + (fbm(P * 9, 62, 3) - .5) * .02 + (fbm(P * 30, 63, 2) - .5) * .006
    for zz in (-.45, -.65, -.88, -1.3, -1.55, -1.8):     # spiracles
        d += -.012 * np.exp(-(((np.abs(da) - 1.75) / .08) ** 2 + ((z[:, None] - zz) / .025) ** 2))
    curl = 0
    if opened:
        e = np.minimum(t, 1 - t)
        curl = np.exp(-(e / .06) ** 2)[None, :] * smooth(.05, .5, g)[:, None]
        d = d + curl * .10
        P[..., 0] += .0
    P = P + N * (d * np.clip(rr / .1, 0, 1)[:, None])[..., None]
    if not opened: P[:, -1] = P[:, 0]
    P[..., 0] += .13 * np.sin(np.pi * (-P[..., 2] / 2.8)) - .06 * (P[..., 2] / -2.8)      # the body hangs in a slight curve
    N2 = nz(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    if np.sum(N2 * N) < 0: N2 = -N2
    sh = thick_shell(P, N2, .018, 'pupa', 'pupa_in', dens_in=.4 if not opened else .7, cav=None, seg=np.clip(seg + ringsback, 0, 1), wingc=wing_ * low, line=np.clip(edge * low + ant + .6 * veins, 0, 1),
                     split=np.zeros((nu, nv)) + (curl if opened else 0), ang=da, empty=np.full((nu, nv), 1.0 if opened else 0.0))
    tag(sh, MS)
    items = list(sh)
    items.append(tag(tube([(0, 0, .0), (.0, 0, -.06), (.004, 0, -.16)], capr([(0, .035), (.5, .028), (1, .08)], .1, .1), kind='cremaster', nring=12, nseg=14), MS))
    n = 46
    u = nz(r.normal(0, 1, (n, 3)) * (1, 1, .4) + (0, 0, .5))
    items.append(tag(hairs(np.tile((0, 0, -.035), (n, 1)), u, r.uniform(.07, .2, n), .006, .0016, kind='silk', segs=5, bend=r.normal(0, .25, (n, 3))), MS))
    return items, P

def chrysalis(opened):
    r = rng('chrysalis' + str(opened))
    items, P = pupa_shell(opened, r)
    return P_('SM_ChrysalisOpen' if opened else 'SM_Chrysalis', items, [cloudpts(P, 40)], collision='convex',
              notes='thin shell, pivot at the top where it hangs' + ('; empty, split down the front' if opened else '; bright T map lets light through'))

def exo_legs(r, mount, scale=1.0):
    items = []
    for i, (x, yaw) in enumerate(mount):
        for sg in (-1, 1):
            h = np.array((x, sg * .4 * scale, .46 * scale)); a = np.radians(yaw)
            out = np.array((np.sin(a), sg * np.cos(a), 0))
            fat = 1.9 if i == 0 else 1.0
            pts = [h, h + out * .38 * scale + (0, 0, .12), h + out * .68 * scale + (0, 0, -.2), h + out * .86 * scale + (0, 0, -.36), h + out * 1.03 * scale + (0, 0, -.425 * scale)]
            items += limb(pts, [(.07 * fat, .065 * fat), (.06 * fat, .038), (.032, .024), (.024, .017)], MS, 'exo_leg', r, nseg=12, spines=9 if i == 0 else 4, slen=.085, shr=.009, hair=14, hlen=.06, hhr=.003, claw=.1, rough=.25)
    return items

def cicada_shell():
    r = rng('cicada'); items = []
    def shell(sheet, th=.016):
        N = sheet.outward(sheet.P.mean(axis=1, keepdims=True))
        sh = thick_shell(sheet.P, N, th, 'exo', 'exo_in', dens_in=.45, **{k: v for k, v in sheet.fields.items()})
        tag(sh, MS); items.extend(sh)
    ab = loft([-1.6, -1.35, -.95, -.5, -.1, .15], [.08, .36, .60, .66, .58, .44], [.55, .86, 1.08, 1.12, 1.0, .9], [.34, .2, .16, .18, .24, .32], 'exo', 90, 60,
              disp=lambda P, u, a: .045 * ((((P[..., 0] + 2) / .24) % 1.0) ** 2 - .4) + (fbm(P * 11, 71, 3) - .5) * .04)
    shell(ab)
    # thorax: split open along the back
    nu, nv = 60, 70
    x = np.linspace(.05, .98, nu)
    w = curve1(np.array([(.05, .50), (.35, .66), (.7, .58), (.98, .40)]), x); top = curve1(np.array([(.05, .98), (.35, 1.36), (.7, 1.26), (.98, .92)]), x)
    gap = .42 * np.sin(np.pi * np.clip((x - .05) / .93, 0, 1)) ** .8
    a = np.pi / 2 + gap[:, None] + (2 * np.pi - 2 * gap[:, None]) * np.linspace(0, 1, nv)[None, :]
    zc = .58
    Pt = np.stack([x[:, None] * np.ones(nv), w[:, None] * np.cos(a), zc + np.where(np.sin(a) > 0, (top[:, None] - zc) * np.sin(a), .38 * np.sin(a))], -1)
    lip = np.exp(-(np.minimum(np.linspace(0, 1, nv), 1 - np.linspace(0, 1, nv)) / .05) ** 2)[None, :] * (gap / .42)[:, None]
    Pt[..., 2] += lip * .11 + (fbm(Pt * 9, 72, 3) - .5) * .05 * (1 + lip * 2)
    Pt[..., 1] += (fbm(Pt * 9, 73, 3) - .5) * .05
    Nt = nz(np.stack([Pt[..., 0] * 0, Pt[..., 1], Pt[..., 2] - zc], -1))
    sh = thick_shell(Pt, Nt, .018, 'exo', 'exo_in', dens_in=.7); tag(sh, MS); items.extend(sh)
    head = loft([.93, 1.12, 1.32, 1.46], [.42, .46, .33, .12], [.94, 1.02, .88, .68], [.3, .26, .3, .4], 'exo', 44, 48,
                disp=lambda P, u, a: (fbm(P * 13, 74, 3) - .5) * .035 + .02 * np.abs(np.sin(P[..., 1] * 34)) * (P[..., 0] > 1.25))
    shell(head)
    for sg in (-1, 1):
        sh = thick_shell(*(lambda e: (e.P, e.outward((1.2, sg * .44, .84))))(ellipsoid((1.2, sg * .44, .84), (.17, .17, .17), 'exo', 26, 32, disp=lambda P: np.clip(1 - worley(P * 38, 75)[0] * 1.6, 0, 1) * .008)), .012, 'exoeye', 'exo_in', dens_in=.3)
        tag(sh, MS); items.extend(sh)
        items.append(tag(tube([(1.34, sg * .2, .86), (1.62, sg * .36, 1.0), (1.86, sg * .55, .9)], lambda s: .028 * (1 - .8 * s) * (1 + .25 * np.abs(np.sin(s * 22))), kind='exo_leg', nring=40, nseg=8), MS))
        wb = ellipsoid((-.08, sg * .6, .72), (.45, .07, .24), 'exo', 24, 32, axes=np.array(((.93, 0, -.36), (0, 1, 0), (.36, 0, .93))), disp=lambda P: .014 * np.abs(np.sin(P[..., 2] * 38 + P[..., 0] * 9)))
        items.append(tag(wb, MS))
    items += exo_legs(r, ((.82, 62), (.36, 2), (-.02, -46)))
    items.append(surf_hairs([ab, head], 300, .07, .0032, r, 'exo_hair', MS))
    V = np.concatenate([i.P.reshape(-1, 3) for i in items]); z0 = V[:, 2].min()
    p = P_('SM_CicadaShell', items, [cloudpts(ab.P, 30), cloudpts(Pt, 24), cloudpts(head.P, 24)], pivot=(0, 0, z0), collision='convex',
           notes='empty nymph skin, split down the back; pivot under its feet')
    return p.localise()

def louse_shed():
    r = rng('shed'); items = []
    for i in range(4):
        x0 = -.55 + i * .34
        nu, nv = 26, 70
        t = np.linspace(0, 1, nu); a = np.linspace(-.12, np.pi + .12, nv)
        w = .84 - .05 * (i - 2.2) ** 2; h = .66 - .03 * (i - 2) ** 2
        lift = 1 + .11 * t
        P = np.stack([x0 + .44 * t[:, None] - .09 * (np.abs(np.cos(a)) ** 3)[None, :], (w * np.cos(a))[None, :] * lift[:, None], (h * np.sin(a))[None, :] * lift[:, None] + .1], -1)
        N = nz(P - np.stack([P[..., 0], P[..., 0] * 0, P[..., 0] * 0 + .08], -1))
        P = P + N * (.018 * np.clip(1 - worley(P * 13, 80 + i)[0] * 2, 0, 1) + (fbm(P * 7, 81, 3) - .5) * .06)[..., None]
        P[0] += (fbm(P[0] * 14, 82, 3) - .5)[:, None] * .11        # torn front edge
        if i in (0, 3):
            j = 0 if i == 0 else -1
            P[j] += (fbm(P[j] * 9, 83, 3) - .5)[:, None] * .2
        sh = thick_shell(P, N, .014, 'shed', 'shed_in', dens_in=.7, rim_=t[:, None] * np.ones(nv))
        tag(sh, MS); items.extend(sh)
        for sg in (-1, 1):
            if (i + (sg > 0)) % 3:
                h0 = np.array((x0 + .2, sg * w * .95, .1))
                items += limb([h0, h0 + (0, sg * .22, .02), h0 + (-.06, sg * .38, -.06)], [(.05, .035), (.032, .018)], MS, 'shed_leg', r, nseg=10, hair=8, hlen=.05, hhr=.003)
    V = np.concatenate([i.P.reshape(-1, 3) for i in items]); lo, hi = V.min(0), V.max(0)
    p = P_('SM_WoodlouseShed', items, [cloudpts(V[V[:, 0] <= 0], 30), cloudpts(V[V[:, 0] > 0], 30)], pivot=((lo[0] + hi[0]) / 2, 0, lo[2]), collision='convex',
           notes='pale shed half skin of a woodlouse, four hoops; pivot bottom centre')
    return p.localise()

def sheds():
    return [chrysalis(False), chrysalis(True), cicada_shell(), louse_shed()]
