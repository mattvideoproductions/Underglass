"""B1-B3: garden ant, seven-spot ladybird, garden spider. +X forward, +Y left, pivot under the body on the ground."""
import numpy as np
from core import *
from bits import *
from crawl import *

# ================================================================ ant, 0.45 m
def g_ant():
    r = rng('ant'); s = 'creature_ant'; body = []
    head = loft([.085, .11, .145, .19, .225, .245], [.022, .052, .058, .046, .028, .01], [.118, .150, .158, .140, .112, .095], [.085, .060, .052, .056, .068, .08], 'head', 40, 48,
                disp=lambda P, u, a: (fbm(P * 90, 3, 3) - .5) * .0028 - .004 * np.exp(-(P[..., 1] / .006) ** 2) * (np.sin(a) > .5))
    body.append(tag(head, s))
    meso = loft([-.075, -.045, -.01, .03, .065, .1], [.018, .034, .028, .04, .034, .016], [.11, .128, .118, .148, .146, .11], [.075, .058, .070, .060, .068, .085], 'thorax', 46, 44,
                disp=lambda P, u, a: (fbm(P * 100, 4, 3) - .5) * .0026 - .0045 * np.exp(-((P[..., 0] - .012) / .006) ** 2))
    body.append(tag(meso, s))
    body.append(tag(tube([(-.06, 0, .085), (-.09, 0, .09), (-.12, 0, .092)], capr([(0, .012), (.5, .011), (1, .013)], .1, .1), kind='petiole', nring=16, nseg=18), s))
    body.append(tag(loft([-.108, -.096, -.084], [.012, .020, .010], [.115, .145, .108], [.078, .076, .08], 'petiole', 20, 28), s))
    gas = loft([-.255, -.235, -.195, -.155, -.125, -.11], [.01, .05, .078, .066, .036, .012], [.118, .158, .178, .158, .122, .1], [.085, .056, .038, .048, .072, .086], 'gaster', 76, 64,
               disp=lambda P, u, a: (.0065 * (((P[..., 0] + .11) / -.036) % 1.0) ** 2.5 - .003) * ((P[..., 0] < -.125) & (P[..., 0] > -.245)) + (fbm(P * 120, 6, 2) - .5) * .0012)
    body.append(tag(gas, s))
    for sg in (-1, 1):
        c = np.array((.162, sg * .052, .122))
        f = lambda P: np.clip(1 - worley(P * 150, 8)[0] * 1.6, 0, 1) * .0022
        body.append(tag(ellipsoid(c, (.022, .012, .019), 'eye', 18, 24, disp=f), s))
        jaw = [(.232, sg * .026, .085), (.262, sg * .045, .074), (.278, sg * .028, .066), (.274, sg * .004, .064)]
        body.append(tag(tube(jaw, lambda q: .015 * (1 - .72 * q), lambda q: .0065 * (1 - .6 * q), kind='jaw', nring=24, nseg=12), s))
        for k in range(3):
            t = .35 + .22 * k
            p = np.array(jaw[1]) * (1 - t) + np.array(jaw[2]) * t
            body.append(tag(tube([p, p + (.004, -sg * .014, -.004)], lambda q: .0035 * (1 - q), kind='jaw', nring=4, nseg=5), s))
        body.append(tag(tube([(.232, sg * .012, .078), (.248, sg * .02, .052), (.24, sg * .024, .038)], lambda q: .0035 * (1 - .5 * q), kind='ant_leg', nring=8, nseg=6), s))
        for x in (.055, .01, -.045):                      # coxae under the thorax
            body.append(tag(ellipsoid((x, sg * .026, .068), (.017, .015, .017), 'thorax', 10, 12), s))
    body.append(surf_hairs([head], 100, .022, .0011, r, 'ant_hair', s, lean=(1, 0, .2)))
    body.append(surf_hairs([meso], 80, .024, .0011, r, 'ant_hair', s))
    body.append(surf_hairs([gas], 240, .027, .0012, r, 'ant_hair', s, lean=(-1, 0, 0), lift=.65))
    parts = [P_('SM_AN_Body', body, [cloudpts(head.P, 30), cloudpts(meso.P, 30), cloudpts(gas.P, 30)], collision='convex',
                notes='head, thorax, petiole node and gaster; pivot on the ground under the thorax')]
    def leg(name, foot_x, knee_x, knee_y, knee_z, reach):
        o = np.zeros(3)
        pts = [o, np.array((knee_x * .12, .03, -.012)), np.array((knee_x, knee_y, knee_z)), np.array((foot_x * .72, reach * .84, -.058)),
               np.array((foot_x * .9, reach * .95, -.072)), np.array((foot_x, reach, -.076))]
        items = limb(pts, [(.0125, .0095), (.0085, .0095), (.0075, .0055), (.0048, .004), (.004, .0032)], s, 'ant_leg', r, nseg=12,
                     spines=7, slen=.016, shr=.0011, hair=22, hlen=.012, hhr=.0008, claw=.016)
        return joint_part(name, items, 'left leg (+Y), pivot at the coxa, foot 0.076 below; mirrored for the right')
    parts += [leg('SM_AN_Leg', -.015, -.01, .10, .052, .185), leg('SM_AN_LegF', .10, .06, .075, .048, .15), leg('SM_AN_LegR', -.17, -.085, .085, .058, .19)]
    o = np.zeros(3)
    elbow = np.array((.035, .085, .07))
    ant = limb([o, elbow], [(.0072, .0085)], s, 'ant_leg', r, nseg=10, hair=30, hlen=.011, hhr=.0008)
    p = elbow
    d = nz(np.array((.9, .35, -.15)))
    for i in range(11):
        q = p + d * .016
        ant.append(tag(tube([p, (p + q) / 2, q], capr([(0, .0048), (.6, .0066 + .00025 * i), (1, .005)], .2, .25), kind='ant_antenna', nring=8, nseg=9), s))
        u = nz(r.normal(0, 1, (9, 3)))
        ant.append(tag(hairs((p + q) / 2 + u * .005, u + d, .008, .0007, .0001, kind='ant_hair', segs=3), s))
        p = q; d = nz(d + np.array((.05, -.02, -.075)))
    parts.append(joint_part('SM_AN_Antenna', ant, 'elbowed antenna, left; pivot at the socket'))
    A = Asm(); A.add('body', 'SM_AN_Body', None, (0, 0, 0), (0, 1, 0))
    for i, (x, mesh) in enumerate(((.055, 'SM_AN_LegF'), (.01, 'SM_AN_Leg'), (-.045, 'SM_AN_LegR'))):
        A.pair(f'leg_{i}', mesh, 'body', (x, .032, .076), rot=(0, 0, [3, -2, 4][i]))
    A.pair('antenna', 'SM_AN_Antenna', 'body', (.222, .022, .135), rot=(0, -4, 0))
    K = .83                                              # modelled large; the brief's ant is 0.45 m head to tail
    for p in parts: p.scale(K)
    for e in A.e: e['joint_position_m'] = [round(x * K, 4) for x in e['joint_position_m']]
    A.save('ant')
    return parts

# ================================================================ ladybird, 2.0 m
EC = np.array((-.2, 0.0, .40))
ER = np.array((.83, .80, .72))

def elytron(sg):
    nu, nv = 110, 56
    th = np.linspace(.0, 1.0, nu)                 # along the length, front to back
    x = EC[0] + ER[0] * np.cos(np.pi * (.045 + .955 * th) if False else np.pi * (.05 + .95 * th))
    prof = np.sqrt(np.clip(1 - ((x - EC[0]) / ER[0]) ** 2, 0, 1))
    wid = prof ** .82 * (1 + .06 * smooth(-.1, .5, x))
    ph = np.linspace(0, 1, nv) * 1.66               # from the suture (top) down past the side
    y = ER[1] * wid[:, None] * np.sin(np.minimum(ph, 1.62))[None, :]
    z = EC[2] + ER[2] * prof[:, None] ** .95 * np.cos(ph)[None, :]
    y = np.maximum(y, .004) * sg
    flare = smooth(1.45, 1.66, ph)[None, :]
    y = y + sg * flare * .035 * prof[:, None]
    P = np.stack([x[:, None] * np.ones(nv), y, z], -1)
    N = nz((P - EC) / ER ** 2)
    q = P * 34
    P = P + N * (-.0028 * np.clip(1 - worley(q, 11)[0] * 2.2, 0, 1) + (fbm(P * 8, 12, 3) - .5) * .006)[..., None]
    P = P - N * (.009 * np.exp(-((ph - .035) / .022) ** 2))[None, :, None]
    th_ = .028 * np.ones((nu, nv))
    sh = thick_shell(P, N, th_, 'elytron', 'elytron_in', dens_in=.45, cav=None)
    tag(sh, 'creature_ladybird')
    return sh

def g_ladybird():
    r = rng('ladybird'); s = 'creature_ladybird'; body = []
    groove = lambda P, u, a: -.02 * (np.abs(((P[..., 0] + .9) / .19) % 1 - .5) > .43) * (P[..., 0] < .12) + (fbm(P * 13, 13, 3) - .5) * .014
    ab = loft([-.93, -.75, -.4, -.05, .3, .52], [.14, .46, .66, .66, .52, .32], [.56, .78, .94, .98, .9, .72], [.34, .22, .17, .17, .2, .34], 'abdomen', 60, 64, disp=groove)
    body.append(tag(ab, s))
    pro = loft([.38, .48, .62, .76, .86], [.45, .60, .53, .37, .20], [.95, 1.035, .96, .80, .62], [.36, .24, .24, .28, .34], 'pronotum', 52, 64,
               disp=lambda P, u, a: (fbm(P * 17, 14, 3) - .5) * .007 - .004 * np.clip(1 - worley(P * 30, 15)[0] * 2.2, 0, 1))
    body.append(tag(pro, s))
    head = loft([.76, .83, .92, .99, 1.02], [.20, .27, .22, .12, .04], [.66, .70, .64, .52, .42], [.30, .22, .22, .25, .3], 'lbhead', 32, 40,
                disp=lambda P, u, a: (fbm(P * 24, 16, 3) - .5) * .012)
    body.append(tag(head, s))
    body.append(tag(ellipsoid((.47, 0, .985), (.10, .085, .035), 'scutellum', 14, 20), s))
    for sg in (-1, 1):
        f = lambda P: np.clip(1 - worley(P * 34, 18)[0] * 1.6, 0, 1) * .009
        body.append(tag(ellipsoid((.90, sg * .22, .46), (.085, .065, .09), 'lbeye', 22, 28, disp=f), s))
        stalk = [(.95, sg * .15, .52), (1.06, sg * .24, .56), (1.12, sg * .34, .50)]
        body.append(tag(tube(stalk, lambda q: .022 - .006 * q, kind='lbantenna', nring=14, nseg=10), s))
        p = np.array(stalk[-1])
        for i in range(4):
            q = p + np.array((.022, sg * .036, -.012))
            body.append(tag(tube([p, q + (q - p) * .15], capr([(0, .016), (.7, .026 + .005 * i), (1, .022)], .2, .2), kind='lbantenna', nring=8, nseg=10), s)); p = q
        palp = [(.99, sg * .09, .27), (1.09, sg * .13, .24), (1.13, sg * .11, .15)]
        body.append(tag(tube(palp, capr([(0, .022), (.6, .02), (.85, .042), (1, .03)], .05, .2), kind='lbantenna', nring=18, nseg=12), s))
        body.append(tag(tube([(.98, sg * .08, .24), (1.06, sg * .075, .20), (1.075, sg * .015, .19)], lambda q: .026 * (1 - .8 * q), kind='lbjaw', nring=10, nseg=8), s))
        for x in (.45, .05, -.33):
            body.append(tag(ellipsoid((x, sg * .22, .21), (.11, .14, .07), 'sternite', 14, 18), s))
    body.append(surf_hairs([ab], 320, .05, .0032, r, 'lb_hair', s, mask=lambda P, N: N[:, 2] < -.2))
    body.append(surf_hairs([head, pro], 110, .035, .0026, r, 'lb_hair', s, lean=(1, 0, 0), mask=lambda P, N: (N[:, 0] > .25)))
    parts = [P_('SM_LB_Body', body, [cloudpts(ab.P, 40), cloudpts(pro.P, 30), cloudpts(head.P, 24)], collision='convex',
                notes='underside, pronotum, head and abdomen under the elytra; pivot on the ground under the centre')]
    hinge = np.array((.50, .07, .99))
    for sg, nm in ((1, 'SM_LB_ElytronL'), (-1, 'SM_LB_ElytronR')):
        sh = elytron(sg)
        O = sh[0].P
        hu = [cloudpts(O[:60], 30), cloudpts(O[55:], 30)]
        parts.append(P_(nm, list(sh), hu, pivot=hinge * (1, sg, 1), collision='convex', notes='elytron, pivot at the front hinge beside the scutellum').localise())
    # hind wing: clear smoky membrane with raised veins, reaching back from its root
    L = 1.38
    nu, nv = 90, 34
    t = np.linspace(0, 1, nu)
    lead = .02 + .05 * np.sin(np.pi * t * .9)
    trail = lead - (.05 + .43 * np.sin(np.pi * np.clip(t * .9 + .02, 0, 1)) ** .8 * (1 - .1 * np.sin(t * 17)))
    v = np.linspace(0, 1, nv)
    Y = lead[:, None] * (1 - v) + trail[:, None] * v
    X = -L * t[:, None] * np.ones(nv)
    Z = .02 * np.sin(v * 9 + t[:, None] * 5) * t[:, None] - .1 * t[:, None] ** 2
    W = np.stack([X, Y, Z], -1)
    sh = thick_shell(W, np.broadcast_to((0, 0, 1.0), W.shape).copy(), .006, 'lbwing', 'lbwing', dens_in=.3, wu=t[:, None] * np.ones(nv), wv=v[None, :] * np.ones((nu, 1)))
    tag(sh, s)
    wing = list(sh)
    for k, (end, rr) in enumerate((((-1.3, .03), .014), ((-1.18, -.12), .008), ((-.95, -.3), .007), ((-.6, -.36), .006), ((-.3, -.27), .005))):
        mid = (end[0] * .45, .02 + end[1] * .2)
        pts = [(0, 0, .006), (mid[0], mid[1], .006 - .1 * (mid[0] / L) ** 2), (end[0], end[1], .006 - .1 * (end[0] / L) ** 2)]
        wing.append(tag(tube(pts, lambda q, rr=rr: rr * (1 - .7 * q), kind='lbvein', nring=24, nseg=6), s))
    parts.append(P_('SM_LB_Wing', wing, [cloudpts(W, 30)], collision='convex', notes='hind wing, pivot at the root, spread along -X; hidden under the elytra at rest').localise())
    o = np.zeros(3)
    pts = [o, np.array((.01, .2, -.03)), np.array((.02, .47, .05)), np.array((.03, .66, -.12)), np.array((.09, .72, -.18)), np.array((.16, .77, -.20))]
    items = limb(pts, [(.07, .055), (.06, .048), (.043, .03), (.027, .024), (.022, .016)], s, 'lb_leg', r, nseg=16,
                 spines=14, slen=.04, shr=.004, hair=55, hlen=.028, hhr=.0028, claw=.07, rough=.18)
    parts.append(joint_part('SM_LB_Leg', items, 'left leg, pivot at the hip, foot 0.2 below; mirrored for the right'))
    A = Asm(); A.add('body', 'SM_LB_Body', None, (0, 0, 0), (0, 1, 0))
    A.add('elytron_L', 'SM_LB_ElytronL', 'body', hinge, (-.35, .2, .91), open_deg=55)
    A.add('elytron_R', 'SM_LB_ElytronR', 'body', hinge * (1, -1, 1), (.35, .2, -.91), open_deg=55)
    A.pair('wing', 'SM_LB_Wing', 'body', (.36, .14, .985), rot=(0, -7, 4))
    for i, (x, yaw) in enumerate(((.45, 34), (.07, -6), (-.3, -48))):
        A.pair(f'leg_{i}', 'SM_LB_Leg', 'body', (x, .25, .21), rot=(0, 0, yaw))
    A.save('ladybird')
    return parts

# ================================================================ spider, body 2.6 m
def g_spider():
    r = rng('spider'); s = 'creature_spider'; body = []
    lobes = lambda P, u, a: (fbm(P * 6, 21, 3) - .5) * .05 + (vnoise(P * 22, 22) - .5) * .014 + .075 * np.exp(-(((P[..., 0] + .42) / .2) ** 2 + ((np.abs(P[..., 1]) - .4) / .17) ** 2)) * (np.sin(a) > 0)
    ab = loft([-1.55, -1.36, -1.0, -.62, -.28, -.02], [.09, .43, .66, .66, .42, .08], [.98, 1.38, 1.60, 1.62, 1.36, 1.02], [.74, .50, .36, .38, .56, .82], 'spab', 60, 68, disp=lobes)
    body.append(tag(ab, s))
    ceph = loft([-.06, .14, .42, .66, .86, .98], [.13, .40, .45, .31, .25, .11], [.95, 1.10, 1.13, 1.08, 1.04, .86], [.78, .66, .64, .66, .68, .74], 'spceph', 46, 52,
                disp=lambda P, u, a: (fbm(P * 11, 23, 3) - .5) * .024 - .035 * np.exp(-((np.abs(P[..., 1]) - (P[..., 0] - .12) * .5) / .03) ** 2) * ((np.sin(a) > .3) & (P[..., 0] > .15) & (P[..., 0] < .66)))
    body.append(tag(ceph, s))
    body.append(tag(tube([(-.14, 0, .86), (.02, 0, .84)], .09, kind='spceph', nring=8, nseg=16), s))
    eyes = [(.93, .065, 1.075, .052), (.985, .06, .975, .044), (.83, .205, 1.035, .036), (.79, .235, 1.0, .030)]
    for sg in (1, -1):
        for x, y, z, rr in eyes:
            body.append(tag(ellipsoid((x, sg * y, z), (rr, rr, rr), 'speye', 10, 12), s))
            body.append(tag(ellipsoid((x - rr * .45, sg * y, z - rr * .2), (rr * 1.25,) * 3, 'spceph', 8, 10), s))
        ch = [(.86, sg * .12, .82), (1.04, sg * .15, .72), (1.08, sg * .13, .50)]
        body.append(tag(tube(ch, capr([(0, .11), (.35, .125), (1, .06)], .12, .06), kind='spchel', nring=20, nseg=20), s))
        body.append(tag(tube([(1.08, sg * .13, .52), (1.10, sg * .07, .40), (1.03, sg * .02, .36)], lambda q: .042 * (1 - .93 * q), kind='spfang', nring=14, nseg=10), s))
    for k in range(5):
        a = (k - 2) * .09
        body.append(tag(tube([(-1.46, a, .72), (-1.62 - .03 * (k % 2), a * 1.5, .68)], capr([(0, .07), (1, .022)], .1, .25), kind='spspin', nring=8, nseg=10), s))
    body.append(surf_hairs([ab], 520, .11, .0042, r, 'sp_hair', s, lean=(-1, 0, .1), lift=.68))
    body.append(surf_hairs([ceph], 280, .085, .0036, r, 'sp_hair', s, lean=(1, 0, .15), lift=.65, mask=lambda P, N: P[:, 0] < .76))
    parts = [P_('SM_SP_Body', body, [cloudpts(ab.P, 40), cloudpts(ceph.P, 30)], collision='convex', notes='cephalothorax and abdomen with the white cross; pivot on the ground, body carried at 0.4 to 1.6')]
    def seg(name, L, r0, r1, arch, spines, hair, tarsus=False):
        if tarsus:
            pts = [(0, 0, 0), (L * .62, 0, .02), (L, 0, -.02)]
            rad = [(r0, r0 * .6), (r0 * .55, r1)]
        else:
            pts = [(0, 0, 0), (L * .5, 0, arch), (L, 0, 0)]
            rad = [(r0, (r0 + r1) / 2 * 1.05), ((r0 + r1) / 2, r1)]
        items = limb(pts, rad, s, 'sp_leg', r, nseg=18, spines=spines, slen=r0 * 1.5, shr=.008, hair=hair, hlen=r0 * .8, hhr=.0032, joint=1.04, bulge=.12, rough=.2, claw=r1 * 3.2 if tarsus else 0)
        for i in items:
            if isinstance(i, Sheet) and i.kind == 'sp_leg': i.fields['along'] = np.clip(i.P[..., 0] / L, 0, 1)
        return joint_part(name, items, f'leg segment, pivot at its joint, extends +X {L} m')
    parts += [seg('SM_SP_Femur', 1.45, .115, .085, .10, 16, 150), seg('SM_SP_Tibia', 1.5, .09, .055, .07, 20, 140), seg('SM_SP_Tarsus', 1.05, .058, .022, 0, 6, 120, True)]
    palp = limb([(0, 0, 0), (.22, .05, .07), (.42, .04, -.01), (.55, .0, -.17)], [(.07, .055), (.055, .048), (.048, .038)], s, 'sp_leg', r, nseg=14, spines=8, slen=.1, shr=.006, hair=60, hlen=.055, hhr=.0028)
    for i in palp:
        if isinstance(i, Sheet) and i.kind == 'sp_leg': i.fields['along'] = np.clip(i.P[..., 0] / .55, 0, 1)
    parts.append(joint_part('SM_SP_Pedipalp', palp, 'pedipalp, left; pivot at the base'))
    A = Asm(); A.add('body', 'SM_SP_Body', None, (0, 0, 0), (0, 1, 0))
    A.pair('palp', 'SM_SP_Pedipalp', 'body', (.78, .22, .74), rot=(0, 0, 14))
    hips = [(.62, .28, .74), (.45, .33, .73), (.27, .33, .73), (.08, .27, .74)]
    for i, (hip, yaw, k) in enumerate(zip(hips, (38, 70, 112, 146), (1.18, 1.0, .82, 1.05))):
        h = np.array(hip)
        dirv = lambda yw, el: np.array((np.cos(np.radians(yw)) * np.cos(np.radians(el)), np.sin(np.radians(yw)) * np.cos(np.radians(el)), np.sin(np.radians(el))))
        el_f = 34 + r.normal(0, 3); yw = yaw + r.normal(0, 3)
        knee = h + dirv(yw, el_f) * 1.45
        el_t = -20 + r.normal(0, 3)
        ankle = knee + dirv(yw, el_t) * 1.5
        el_m = -np.degrees(np.arcsin(np.clip((ankle[2] - .045) / 1.05, 0, .99)))
        ax = (-np.sin(np.radians(yw)), np.cos(np.radians(yw)), 0)
        A.pair(f'femur_{i}', 'SM_SP_Femur', 'body', h, rot=(0, -el_f, yw))
        A.pair(f'tibia_{i}', 'SM_SP_Tibia', (f'femur_{i}_L', f'femur_{i}_R'), knee, axis=ax, rot=(0, -el_t, yw))
        A.pair(f'tarsus_{i}', 'SM_SP_Tarsus', (f'tibia_{i}_L', f'tibia_{i}_R'), ankle, axis=ax, rot=(0, -el_m, yw))
    A.save('spider')
    return parts
