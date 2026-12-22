"""A: interactive plants. Every asset carries the flora bend contract (UV1 distance/phase, UV2+UV3 leaf root)."""
import numpy as np, json
from mathutils import Vector, Matrix
from core import *
from bits import *
import fspecies as SP

GOLD = 2.399963229728653
def az(a): return np.array((np.cos(a), np.sin(a), 0.0))

def plant(name, items, pivot=(0, 0, 0), notes='', hulls=()):
    return P_(name, items, hulls, pivot=pivot, flora=True, notes=notes).localise()

# ================================================================ dandelion
REC_C, REC_R = np.array((.34, .10, 5.55)), .44

def pits(n=130, thmax=1.86):
    k = np.arange(n)
    th = np.arccos(1 - (1 - np.cos(thmax)) * (k + .5) / n)
    return th, k * GOLD

def rec_point(th, ph):
    return REC_C + REC_R * np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), .68 * np.cos(th)], -1)

def dandelion_stalk():
    r = rng('dandstalk'); s = 'flora_dandelion'; items = []
    path = np.array([(0, 0, 0), (-.06, .02, 1.4), (.02, .07, 3.0), (.2, .11, 4.35), REC_C - (0, 0, .28)])
    items.append(stem(path, .15, .112, nring=90, nseg=28, ridges=14, wob=.12, slot=s))
    # hollow: the inner wall and the cut ring at the foot
    inner = np.array([(0, 0, 0), (-.022, .007, .5), (-.045, .015, 1.0)])
    items.append(stem(inner, .118, .02, kind='hollow', nring=16, nseg=28, slot=s))
    a = np.linspace(0, 2 * np.pi, 29)
    ring = np.stack([np.stack([rr * np.cos(a), rr * np.sin(a), np.full(29, zz)], 1) for rr, zz in ((.118, 0), (.14, -.008), (.165, 0))])
    ring[:, -1] = ring[:, 0]
    items.append(tag(Sheet(ring, 'cut', d=0), s, root=(0, 0, 0)))
    items.append(hairy_path(path, (.15, .112), 1500, .11, .0042, r, s, lean=-.25))
    # receptacle: a low dome with a socket for every seed
    th, ph = pits()
    cen = rec_point(th, ph)
    def disp(P):
        d, foot = bumps(P, cen, np.full(len(cen), .047), np.full(len(cen), 1.0), 1.0)
        return -.028 * d + .008 * foot
    rec = ellipsoid(REC_C, (REC_R * .68, REC_R, REC_R), 'receptacle', nu=96, nv=128,
                    axes=np.array(((0, 0, 1), (1, 0, 0), (0, 1, 0))), disp=disp, d=5.6)
    d, _ = bumps(rec.P, cen, np.full(len(cen), .055), np.full(len(cen), 1.0), 1.0)
    rec.cav = d * .8; rec.fields['pit'] = d
    items.append(tag(rec, s, root=REC_C - (0, 0, .3), thk=1.0))
    # bracts turned right down
    for i in range(30):
        a = i * 2 * np.pi / 30 + r.normal(0, .08)
        outer = i % 2
        L = r.uniform(.95, 1.45) * (1.0 if outer else .82)
        base = REC_C + az(a) * (.40 + .03 * outer) + (0, 0, -.2 - .04 * outer)
        items += blade(base, az(a) * .9 + (0, 0, .25), L, lambda t: .075 * np.sin(np.pi * np.clip(.12 + .88 * t, 0, 1)) ** .7 * (1 - .25 * t) + .002,
                       rows=28, cols=9, droop=r.uniform(2.3, 3.4) / L, cup=-.5, fold=.12, th=.022, ribth=.012, kinds=('bract', 'bract'),
                       slot=s, phase=r.random(), rnd=r.random(), dry=r.random() * .3, d0=5.3, root=base, side=r.normal(0, .2))
    seeds = []
    pn = cen.copy()
    for i in range(len(th)):
        t2 = th[i] * 1.36
        dirv = Vector((np.sin(t2) * np.cos(ph[i]) + r.normal(0, .05), np.sin(t2) * np.sin(ph[i]) + r.normal(0, .05), np.cos(t2))).normalized()
        M = Vector((0, 0, 1)).rotation_difference(dirv).to_matrix() @ Matrix.Rotation(r.uniform(0, 6.283), 3, 'Z')
        e = M.to_euler('XYZ')
        nrm = nz((cen[i] - REC_C) / np.array((1, 1, .68 ** 2)))
        p = cen[i] - nrm * .012
        seeds.append(dict(mesh=['SM_DandelionSeed', 'SM_DandelionSeed_B', 'SM_DandelionSeed_C'][int(r.integers(3))],
                          pos_m=[round(float(x), 4) for x in p], rot_euler_deg_xyz=[round(float(np.degrees(x)), 2) for x in e],
                          scale=round(float(r.uniform(.92, 1.06)), 3)))
    json.dump(dict(stalk='SM_DandelionStalk', receptacle_centre_m=[round(float(x), 3) for x in REC_C],
                   note='seed local +Z is its axis, pivot at the achene foot; rotation is Blender XYZ euler', seeds=seeds),
              open(f'{EXPORT}/dandelion.json', 'w'), indent=1)
    return plant('SM_DandelionStalk', items, notes='hollow hairy stalk, pitted receptacle, reflexed bracts; 130 seed transforms in dandelion.json')

def dandelion_seed(name, var):
    r = rng(name); s = 'flora_dandelion'; items = []
    lean = az(r.uniform(0, 6.28)) * r.uniform(.015, .05)
    zs = np.linspace(0, .30, 40); t = zs / .30
    rs = .036 * np.sin(np.pi * np.clip(t * .86 + .02, 0, 1)) ** .75 * (1 - .15 * t) + .004
    rs[0] = 0.0
    ach = revolve(zs, rs, 40, kind='achene', d=zs[:, None] * np.ones(41))
    ang = np.linspace(0, 2 * np.pi, 41)
    ach.P[..., 0] *= (1 + .13 * np.cos(ang * 9)); ach.P[..., 1] *= (1 + .13 * np.cos(ang * 9))
    ach.P[:, -1] = ach.P[:, 0]
    items.append(tag(ach, s, root=(0, 0, 0), thk=1.0))
    ns = 70; u = r.uniform(.6, .97, ns); a = r.uniform(0, 6.28, ns)
    rr = np.interp(u * .30, zs, rs)
    roots = np.stack([rr * np.cos(a), rr * np.sin(a), u * .30], 1)
    items.append(tag(hairs(roots, np.stack([np.cos(a), np.sin(a), np.full(ns, 1.1)], 1), r.uniform(.022, .04, ns), .0038, .0008, kind='spinule', segs=3, d=u * .30), s, root=(0, 0, 0)))
    top = np.array((0, 0, .80)) + lean
    beak = np.array([(0, 0, .288), np.array((0, 0, .56)) + lean * .25, top])
    items.append(stem(beak, .0078, .0055, kind='beak', nring=14, nseg=7, d0=.33, slot=s, root=(0, 0, 0)))
    items.append(tag(ellipsoid(top, (.018, .018, .013), 'beak', 8, 10, d=.82), s, root=(0, 0, 0)))
    n = [96, 84, 90][var]
    k = np.arange(n)
    phi = k * GOLD + r.normal(0, .12, n)
    pol = np.radians([48, 56, 52][var] + 46 * np.sqrt((k + .5) / n) + r.normal(0, 6, n))
    dirs = np.stack([np.sin(pol) * np.cos(phi), np.sin(pol) * np.sin(phi), np.cos(pol)], 1)
    L = r.uniform(.27, .43, n)
    bend = np.stack([r.normal(0, .06, n), r.normal(0, .06, n), r.uniform(.04, .24, n)], 1)
    roots = np.repeat(top[None], n, 0) + dirs * .012
    items.append(tag(hairs(roots, dirs, L, .0029, .0009, kind='pappus', bend=bend, segs=9, sides=3, d=.82), s, root=top))
    return plant(name, items, notes=f'one achene with beak and {n} pappus hairs; pivot at the achene foot, axis +Z')

def g_dandelion():
    return [dandelion_stalk()] + [dandelion_seed(n, i) for i, n in enumerate(('SM_DandelionSeed', 'SM_DandelionSeed_B', 'SM_DandelionSeed_C'))]

# ================================================================ mint + balsam
def mint_prof(wr):
    return lambda t: wr * np.clip(np.sin(np.pi * np.clip(t * .93 + .035, 0, 1) ** .8), 0, 1) ** .85 * (1 - .12 * t)

def mint_leaf_at(items, base, a, elev, L, r, d0, phase, petiole=.14, droop=None, young=0.0, root=None):
    s = 'flora_mint'
    T = nz(az(a) * np.cos(elev) + (0, 0, np.sin(elev)))
    end = np.asarray(base) + T * petiole * L
    root = base if root is None else root
    items.append(stem(np.array([base, (np.asarray(base) + end) / 2 + (0, 0, .01 * L), end + T * .03]), .022 * L + .008, .016 * L + .005, kind='petiole', nring=10, nseg=8, d0=d0, slot=s, phase=phase, root=root))
    edge = []
    rnd = r.random()
    items.extend(blade(end, T, L, mint_prof(.30), rows=56, cols=33, droop=(r.uniform(.25, .7) if droop is None else droop) / L, cup=.28 + young * .5,
                       fold=.08 + young * .3, wave=.016, wavef=3.3, teeth=(12, .13), quilt=.020, nveins=6.5, rib=.008, th=.012 * L + .006, ribth=.022 * L,
                       d0=d0 + petiole * L, kinds=('mleaf', 'mback'), slot=s, phase=phase, rnd=rnd, dry=max(0, r.random() - .8) * 2, root=root,
                       seed=int(r.integers(99)), edge_out=edge, side=r.normal(0, .12), up=(0, 0, 1)))
    P = np.concatenate([e[0] for e in edge]); D = np.concatenate([e[1] for e in edge]); d = np.concatenate([e[2] for e in edge]); N = np.concatenate([e[3] for e in edge])
    pick = r.integers(len(P), size=150)
    items.append(tag(hairs(P[pick] + r.normal(0, .006, (150, 3)) * L, D[pick] + N[pick] * .4 + r.normal(0, .25, (150, 3)), r.uniform(.03, .075, 150) * L ** .5,
                           .0034, .0008, kind='mhair', segs=4, d=d[pick], bend=D[pick] * .3), s, phase=phase, rnd=rnd, root=np.asarray(root, float)))
    # hairs standing on the upper face
    pick = r.integers(len(P), size=90); inward = end + T * (d[pick] - d0 - petiole * L)[:, None]
    q = P[pick] + (inward - P[pick]) * r.uniform(.2, .9, 90)[:, None]
    items.append(tag(hairs(q + N[pick] * .03 * L, N[pick] + r.normal(0, .3, (90, 3)), r.uniform(.02, .05, 90), .0028, .0007, kind='mhair', segs=3, d=d[pick]), s, phase=phase, rnd=rnd, root=np.asarray(root, float)))

def mint_sprig():
    r = rng('mintsprig'); items = []; s = 'flora_mint'
    path = np.array([(0, 0, 0), (.1, -.04, 1.6), (.02, .08, 3.4), (-.12, .04, 5.2), (-.04, -.02, 6.55)])
    items.append(stem(path, .12, .045, kind='stem', nring=110, nseg=36, square=.34, wob=.1, slot=s))
    items.append(hairy_path(path, (.125, .05), 1100, .085, .0036, r, s, kind='mhair', lean=-.1))
    C = catmull(path, 200); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    at = lambda h: np.array([np.interp(h, arc, C[:, k]) for k in range(3)])
    hs = [1.05, 2.25, 3.4, 4.4, 5.25, 5.95, 6.4]
    Ls = [1.55, 2.0, 2.05, 1.75, 1.3, .85, .55]
    for i, (h, L) in enumerate(zip(hs, Ls)):
        base = at(h)
        items.append(tag(ellipsoid(base, (.11 * (1 - h / 9), .11 * (1 - h / 9), .07), 'node', 10, 14, d=h), s, root=base * 0))
        for side in (0, 1):
            a = i * np.pi / 2 + side * np.pi + r.normal(0, .12)
            el = np.radians([8, 14, 22, 32, 44, 58, 70][i] + r.normal(0, 5))
            mint_leaf_at(items, base + az(a) * .06, a, el, L * r.uniform(.9, 1.08), r, h, r.random(), young=max(0, i - 3) * .25)
    top = at(arc[-1])
    for k in range(4):
        a = k * np.pi / 2 + .7
        mint_leaf_at(items, top, a, np.radians(76), .34, r, arc[-1], r.random(), petiole=.05, droop=-.5, young=1.0)
    return plant('SM_MintSprig', items, notes='source of FROST; square hairy stem, decussate quilted toothed leaves')

def mint_leaf_single(name, L, young):
    r = rng(name); items = []
    mint_leaf_at(items, np.zeros(3), 0.0, np.radians(9), L, r, 0, 0.3, petiole=.17, droop=.3 - young * .8, young=young, root=(0, 0, 0))
    return plant(name, items, notes='single leaf, pivot at the stalk, extends +X')

def pod_valve(name, side):
    r = rng(name); s = 'flora_mint'
    nu, nv = 80, 41
    t = np.linspace(0, 1, nu); z = t * 2.5
    rad = .40 * np.sin(np.pi * np.clip(t * .955 + .045, 0, 1)) ** .9 * (1 - .18 * t) ** .5
    rad = np.where(t < .04, rad * np.sqrt(np.maximum(t, 0) / .04), rad) + .012
    ph = np.linspace(-np.pi / 2 + .02, np.pi / 2 - .02, nv)
    k = 1 + .075 * np.cos(ph * 6)[None, :]
    O = np.stack([rad[:, None] * np.cos(ph)[None, :] * k * side, rad[:, None] * np.sin(ph)[None, :] * k * side, z[:, None] * np.ones(nv)], -1)
    O = O[..., [1, 0, 2]]                                    # outer face toward +Y for L, -Y for R
    O[..., 1] = np.abs(O[..., 1]) * side
    N = nz(O * np.array((1.0, 1.0, 0.0)) + np.array((0, 1e-4 * side, 0)))
    th = .075 * (1 - .4 * np.abs(ph / (np.pi / 2)) ** 3)[None, :] * np.clip(np.sin(np.pi * np.clip(t, .02, .98)), .25, 1)[:, None]
    sh = thick_shell(O, N, th, 'pod', 'podin', dens_in=.7, u=ph[None, :] / (np.pi / 2) * np.ones((nu, 1)), t=t[:, None] * np.ones((1, nv)), d=z[:, None] * np.ones((1, nv)))
    tag(sh, s, root=(0, 0, 0), thk=.7, rnd=.4 if side > 0 else .6)
    pts = O.reshape(-1, 3)
    hulls = [cloudpts(np.vstack([pts[(pts[:, 2] >= a) & (pts[:, 2] <= b)], [(0, .03 * side, a), (0, .03 * side, b)]]), 24) for a, b in ((0, 1.25), (1.25, 2.5))]
    items = list(sh)
    fz = r.uniform(.15, 2.3, 500); fr = np.interp(fz, z, rad); fa = r.uniform(.1, np.pi - .1, 500)
    roots = np.stack([fr * np.cos(fa), fr * np.sin(fa) * side, fz], 1)
    items.append(tag(hairs(roots, np.stack([np.cos(fa), np.sin(fa) * side, np.full(500, .4)], 1), r.uniform(.02, .05, 500), .0032, .0008, kind='mhair', segs=3, d=fz), s, root=(0, 0, 0)))
    return P_(name, items, hulls, collision='convex', flora=True,
              notes=f'balsam pod valve, pivot at the tip joint (origin), runs up +Z, outer face {"+Y" if side > 0 else "-Y"}; spring open about X by up to {"-" if side > 0 else "+"}120 deg, then curl').localise()

def pod_stalk():
    r = rng('podstalk'); s = 'flora_mint'; items = []
    path = np.array([(0, 0, 4.1), (.05, 0, 3.6), (.02, 0, 3.0), (0, 0, 2.55)])
    items.append(stem(path[::-1], .07, .05, kind='stem', nring=30, nseg=12, slot=s))
    for i in range(5):
        a = i * 1.2566
        items += blade((0, 0, 2.55), az(a) * .7 + (0, 0, -.7), .5, lambda t: .11 * np.sin(np.pi * np.clip(t * .9 + .08, 0, 1)) + .004, rows=16, cols=9,
                       droop=.5, cup=.5, th=.016, kinds=('sepal', 'sepal'), slot=s, rnd=r.random(), d0=1.6, root=(0, 0, 2.55))
    items.append(stem(np.array([(0, 0, 2.55), (0, 0, 1.4), (0, 0, .2)]), .075, .018, kind='node', nring=40, nseg=10, d0=1.55, ridges=5, slot=s, root=(0, 0, 2.55)))
    for i in range(14):
        z = .55 + i * .125; a = i * 2.4
        c = az(a) * .15 + (0, 0, z)
        items.append(tag(tube([az(a) * .03 + (0, 0, z + .08), c], .012, kind='node', nring=5, nseg=6, d=2.6), s, root=(0, 0, 2.55)))
        items.append(tag(ellipsoid(c, (.085, .085, .115), 'seed', 14, 18, disp=lambda P, c=c: (vnoise(P * 40, 9) - .5) * .014, d=2.7), s, root=c))
    return plant('SM_SeedPodStalk', items, notes='stalk, calyx and seed column that the two valves close round; place valves at (0,0,0)')

def balsam_seed():
    s = 'flora_mint'
    sh = ellipsoid((0, 0, .11), (.115, .09, .09), 'seed', 36, 48, axes=np.array(((0, 0, 1), (1, 0, 0), (0, 1, 0))),
                   disp=lambda P: (vnoise(P * 34, 9) - .5) * .016 + .004 * np.sin(np.arctan2(P[..., 1], P[..., 0]) * 14), d=0)
    tag(sh, s, root=(0, 0, 0))
    return plant('SM_BalsamSeed', [sh], notes='loose seed thrown by the pod; pivot bottom',
                 hulls=[cloudpts(sh.P, 30)]) 

def g_mint():
    return [mint_sprig(), mint_leaf_single('SM_MintLeaf', 2.0, 0.0), mint_leaf_single('SM_MintLeaf_B', 1.15, .7),
            pod_valve('SM_SeedPod_L', 1), pod_valve('SM_SeedPod_R', -1), pod_stalk(), balsam_seed()]

# ================================================================ strawberry
FZ = np.array([0.0, .06, .2, .42, .62, .8, .92, 1.0])      # along the fruit, shoulder to tip
FR = np.array([.22, .72, 1.12, 1.27, 1.08, .74, .42, 0.0])
TOPZ, LEN = -.33, 3.1

def fruit_surface(nu, nv, scale=1.0, bite=None, kind='berry'):
    u = np.linspace(0, 1, nu)
    u = .5 * u + .5 * (1 - np.cos(u * np.pi)) / 2
    rr = curve1(np.stack([FZ, FR], 1), u)
    rr[-1] = 0; rr[0] = .02
    a = np.linspace(0, 2 * np.pi, nv + 1)
    wobx = 1 + .07 * np.cos(a * 2 + .6) + .045 * np.cos(a * 3 + 2)
    P = np.stack([rr[:, None] * np.cos(a) * wobx * scale, rr[:, None] * np.sin(a) * wobx * scale * .94, (TOPZ - u[:, None] * LEN * np.ones(nv + 1)) * scale], -1)
    P[..., 0] += .16 * scale * (u ** 2)[:, None]
    return u, P

def fruit_points(n):
    """Even points over the fruit surface (area weighted), returns (points, normals)."""
    u, P = fruit_surface(200, 240)
    N = Sheet(P, 'x').outward(np.stack([P[..., 2] * 0, P[..., 2] * 0, P[..., 2]], -1))
    area = np.linalg.norm(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)), axis=-1)
    cum = np.cumsum(area.sum(1)); cum /= cum[-1]
    s = .03 + .93 * (np.arange(n) + .5) / n
    rows = np.searchsorted(cum, s)
    cols = ((np.arange(n) * GOLD / (2 * np.pi)) % 1.0 * 240).astype(int)
    return P[rows, cols], N[rows, cols]

def fruit(items, origin, scale, r, slot='flora_strawberry', bite=None, phase=0.0, d0=0.0, unripe=0.0, nach=190, res=(230, 280)):
    origin = np.asarray(origin, float)
    cen, nrm = fruit_points(nach)
    cen = cen * scale
    u, P = fruit_surface(res[0], res[1], scale)
    inside_bite = np.zeros(len(cen), bool)
    N = Sheet(P, 'x').outward(np.stack([P[..., 2] * 0, P[..., 2] * 0, P[..., 2]], -1))
    d, foot = bumps(P, cen, np.full(nach, .125 * scale), np.full(nach, 1.0), 1.0)
    P = P + N * ((-.075 * d + .022 * foot) * scale + (fbm(P * 3.0, 17, 3) - .5) * .025)[..., None]
    pit = d.copy()
    flesh = np.zeros(P.shape[:2]); depth = np.zeros(P.shape[:2])
    if bite is not None:
        c, R = np.asarray(bite[0], float), bite[1]
        rel = P - c
        dist = np.linalg.norm(rel, axis=-1)
        axis = np.stack([P[..., 0] * 0, P[..., 1] * 0, P[..., 2]], -1)
        inward = nz(axis - P)
        b = np.sum(rel * inward, -1); cc = dist ** 2 - R ** 2
        tt = -b + np.sqrt(np.maximum(b * b - cc, 0))
        scal = .055 * np.abs(np.sin(np.arctan2(rel[..., 2], rel[..., 1]) * 9)) + (fbm(P * 7, 21, 3) - .5) * .11
        move = np.where(dist < R, np.maximum(tt + scal, 0), 0)
        P = P + inward * move[..., None]
        flesh = smooth(.01, .08, move); depth = np.clip(move / R, 0, 1)
        P += inward * (flesh * ((fbm(P * 13, 22, 3) - .5) * .05))[..., None]
        pit = pit * (1 - flesh)
        inside_bite = np.linalg.norm(cen - c, axis=1) < R + .06
    P[:, -1] = P[:, 0]
    sh = Sheet(P + origin, 'berry', 1.3, cav=pit * .7, pit=pit, flesh=flesh, depth=depth, u=u[:, None] * np.ones(res[1] + 1), unripe=unripe, d=d0 + u[:, None] * LEN * scale * np.ones(res[1] + 1))
    items.append(tag(sh, slot, phase=phase, root=origin, thk=1.0))
    seeds = []
    for c0, n0, gone in zip(cen, nrm, inside_bite):
        if gone: continue
        down = nz(np.array((0, 0, -1.0)) - n0 * -n0[2])
        x = nz(down + n0 * .25); y = nz(np.cross(n0, x)); z = np.cross(x, y)
        seeds.append(ellipsoid(origin + c0 - n0 * .045 * scale, (.062 * scale, .04 * scale, .034 * scale), 'achene', 7, 9, axes=np.stack([x, y, z]), d=d0 - c0[2], unripe=unripe))
    for s_ in seeds: tag(s_, slot, phase=phase, root=origin)
    items += merge(seeds, 'achene', .5)

def calyx(items, top, scale, r, slot='flora_strawberry', phase=0.0, d0=0.0, stalk=True, lift=0.0):
    top = np.asarray(top, float)
    base = top + np.array((0, 0, TOPZ * scale + .03))
    for i in range(11):
        a = i * 2 * np.pi / 11 + r.normal(0, .15)
        L = r.uniform(.75, 1.15) * scale
        items += blade(base, az(a) + (0, 0, .25 + lift), L, lambda t: .14 * np.sin(np.pi * np.clip(t * .88 + .08, 0, 1)) ** .8 * (1 - .4 * t) + .004,
                       rows=26, cols=11, droop=r.uniform(.3, 2.2) / L, lift=r.uniform(0, .8), cup=.3, fold=.12, th=.03 * scale, ribth=.02 * scale,
                       kinds=('sepal', 'sepalback'), slot=slot, phase=phase, rnd=r.random(), dry=max(0, r.random() - .6), d0=d0, root=top,
                       side=r.normal(0, .35), edge_out=(edge := []))
        P = np.concatenate([e[0] for e in edge]); D = np.concatenate([e[1] for e in edge]); d = np.concatenate([e[2] for e in edge]); N = np.concatenate([e[3] for e in edge])
        k = r.integers(len(P), size=45)
        items.append(tag(hairs(P[k], D[k] + r.normal(0, .3, (45, 3)), r.uniform(.04, .09, 45) * scale, .0034, .0008, kind='shair', segs=3, d=d[k]), slot, phase=phase, root=top))
    if stalk:
        path = np.array([base + (0, 0, -.08), base + (.02, 0, .12 * scale), top])
        items.append(stem(path, .11 * scale, .085 * scale, kind='sstem', nring=14, nseg=14, d0=d0, slot=slot, wob=.15, root=top, phase=phase))
        items.append(hairy_path(path, .1 * scale, 160, .09 * scale, .0036, r, slot, d0=d0, kind='shair', root=top, phase=phase))

def strawberry(name, bite=None, unripe=0.0, note=''):
    r = rng('strawberry' if not unripe else name); items = []
    fruit(items, (0, 0, 0), 1.0, r, bite=bite, unripe=unripe)
    calyx(items, (0, 0, 0), 1.0, r)
    u, P = fruit_surface(24, 32)
    hulls = [cloudpts(P[u <= .45], 30), cloudpts(P[u >= .4], 30)]
    p = plant(name, items, notes=note, hulls=hulls); p.collision = 'convex'
    return p

def toothed(n, amp, wr):
    return lambda t: wr * np.clip(np.sin(np.pi * np.clip(t * .9 + .03, 0, 1) ** .9), 0, 1) ** .7

def strawberry_plant():
    r = rng('strawplant'); s = 'flora_strawberry'; items = []
    crown = np.array((0, 0, .12))
    items.append(tag(ellipsoid((0, 0, .22), (.32, .32, .28), 'crown', 40, 48, disp=lambda P: (fbm(P * 9, 4, 3) - .5) * .16, d=0), s, root=(0, 0, 0)))
    for i in range(130):
        pass
    a = r.uniform(0, 6.28, 260); el = r.uniform(.3, 1.3, 260)
    roots = np.stack([np.cos(a) * .24, np.sin(a) * .24, r.uniform(.1, .45, 260)], 1)
    items.append(tag(hairs(roots, np.stack([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)], 1), r.uniform(.15, .55, 260), .006, .001, kind='fibre', segs=4, bend=r.normal(0, .3, (260, 3)), d=0), s, root=(0, 0, 0)))
    for i in range(6):
        ang = i * GOLD + .4
        H = [4.3, 3.6, 3.9, 2.7, 3.2, 1.7][i]
        reach = [1.0, 2.1, 1.7, 2.7, 2.3, .6][i]
        end = az(ang) * reach + (0, 0, H)
        path = np.array([crown, crown + az(ang) * reach * .18 + (0, 0, H * .45), crown + az(ang) * reach * .58 + (0, 0, H * .85), end])
        ph = r.random(); L = [2.0, 2.2, 2.1, 2.25, 1.9, 1.1][i]
        d_end = float(np.linalg.norm(np.diff(catmull(path, 40), axis=0), axis=1).sum())
        items.append(stem(path, .095, .06, kind='sstem', nring=50, nseg=14, ridges=6, slot=s, phase=ph, root=crown, rnd=r.random()))
        items.append(hairy_path(path, (.095, .06), 520, .13, .0038, r, s, kind='shair', lean=-.15, root=crown, phase=ph))
        items.append(tag(ellipsoid(end, (.09, .09, .07), 'node', 8, 10, d=d_end), s, root=crown, phase=ph))
        for j, (da, k) in enumerate(((0, 1.0), (1.85, .86), (-1.85, .86))):
            a2 = ang + da + r.normal(0, .1)
            T = nz(az(a2) + (0, 0, r.uniform(0, .45) + (i == 5) * 1.4))
            base = end + T * .14
            items.append(stem(np.array([end, base]), .045, .035, kind='sstem', nring=5, nseg=8, d0=d_end, slot=s, phase=ph, root=crown))
            items += blade(base, T, L * k, toothed(9, .2, .37), rows=56, cols=33, droop=r.uniform(.25, .6) / L, cup=.22, fold=.22 + (i == 5) * .7, wave=.02,
                           wavef=2.6, teeth=(9, .2), quilt=.022, nveins=7.0, rib=.014, th=.028, ribth=.05, d0=d_end + .14, kinds=('sleaf', 'sback'), slot=s,
                           phase=ph, rnd=r.random(), dry=max(0, r.random() - .75) * 2.4, root=end, seed=int(r.integers(99)), edge_out=(edge := []), side=r.normal(0, .08))
            P = np.concatenate([e[0] for e in edge]); D = np.concatenate([e[1] for e in edge]); d = np.concatenate([e[2] for e in edge])
            q = r.integers(len(P), size=110)
            items.append(tag(hairs(P[q], D[q] + r.normal(0, .3, (110, 3)), r.uniform(.03, .08, 110), .0032, .0008, kind='shair', segs=3, d=d[q]), s, phase=ph, root=end))
    # flower
    ang = 2.0; ph = .77
    fc = az(ang) * 2.2 + (0, 0, 3.55)
    path = np.array([crown, crown + az(ang) * .7 + (0, 0, 2.0), crown + az(ang) * 1.6 + (0, 0, 3.1), fc])
    items.append(stem(path, .08, .05, kind='sstem', nring=40, nseg=12, slot=s, phase=ph, root=crown))
    items.append(hairy_path(path, (.08, .05), 380, .12, .0036, r, s, kind='shair', root=crown, phase=ph))
    d_f = 4.4
    up = nz(az(ang) * .45 + (0, 0, 1))
    ex = nz(np.cross(up, (0, 0, 1))); ey = np.cross(up, ex)
    for i in range(5):
        a = i * 1.2566 + .2
        T = nz(ex * np.cos(a) + ey * np.sin(a) + up * .28)
        items += blade(fc + T * .1 + up * .03, T, .82, lambda t: .47 * np.sin(np.clip(t, 0, 1) * np.pi * .93 + .02) ** .6 * (.45 + .55 * np.clip(t * 1.5, 0, 1)) + .01,
                       rows=28, cols=23, droop=.05, lift=.25, up=up, cup=.34, wave=.035, wavef=2.0, quilt=.01, nveins=4, th=.02, ribth=.008, d0=d_f, kinds=('petal', 'petal'),
                       slot=s, phase=ph, rnd=r.random(), root=fc, seed=i, jitter=.04)
        T2 = nz(ex * np.cos(a + .63) + ey * np.sin(a + .63) - up * .05)
        items += blade(fc - up * .03, T2, .72, lambda t: .17 * np.sin(np.pi * np.clip(t * .88 + .08, 0, 1)) * (1 - .45 * t) + .004, rows=18, cols=9, droop=.3, up=up,
                       cup=.3, fold=.1, th=.025, kinds=('sepal', 'sepalback'), slot=s, phase=ph, rnd=r.random(), d0=d_f, root=fc)
    items.append(tag(ellipsoid(fc + up * .09, (.2, .2, .2), 'flowerheart', 36, 44, disp=lambda P: (vnoise(P * 34, 6) - .5) * .05, d=d_f + .2), s, root=fc, phase=ph))
    n = 34
    a = np.arange(n) * GOLD; rr = .24 + r.random(n) * .05
    roots = fc + up * .08 + (ex * np.cos(a)[:, None] + ey * np.sin(a)[:, None]) * rr[:, None] * .85
    dirs = nz(up + (ex * np.cos(a)[:, None] + ey * np.sin(a)[:, None]) * r.uniform(.3, 1.0, n)[:, None])
    L = r.uniform(.16, .3, n)
    items.append(tag(hairs(roots, dirs, L, .011, .006, kind='filament', segs=5, sides=5, d=d_f), s, root=fc, phase=ph))
    tips = [ellipsoid(roots[i] + dirs[i] * L[i], (.033, .022, .02), 'anther', 6, 8, d=d_f + .3) for i in range(n)]
    for t_ in tips: tag(t_, s, root=fc, phase=ph)
    items += merge(tips, 'anther', .6)
    # a small green berry and a ripening one
    for ang, hz, reach, sc, un in ((4.5, 1.5, 2.3, .36, 1.0), (5.5, .95, 2.5, .5, .45)):
        top = az(ang) * reach + (0, 0, hz + 1.0)
        path = np.array([crown, crown + az(ang) * reach * .5 + (0, 0, hz + 1.7), top])
        items.append(stem(path, .075, .045, kind='sstem', nring=36, nseg=10, slot=s, root=crown, phase=un))
        items.append(hairy_path(path, (.075, .045), 260, .11, .0036, r, s, kind='shair', root=crown, phase=un))
        fruit(items, top, sc, r, unripe=un, d0=3.0, phase=un, nach=110, res=(90, 110))
        calyx(items, top, sc, r, d0=3.0, stalk=False, phase=un, lift=.2)
    return plant('SM_StrawberryPlant', items, notes='6 trifoliate leaves on hairy petioles, one flower, a green and a ripening berry')

def g_strawberry():
    return [strawberry_plant(), strawberry('SM_Strawberry', note='fruit with calyx; pivot at the stem end so it hangs below it'),
            strawberry('SM_StrawberryBitten', bite=((1.45, -.12, -1.55), .78), note='jelly-sized bite out of +X side, wet flesh'),
            strawberry('SM_StrawberryUnripe', unripe=.85, note='pale green fruit, same shape and pivot')]

# ================================================================ sundew
def tentacle(items, drops, glands, base, out, up, L, r, d0, root, phase):
    s = 'flora_sundew'
    tip_dir = nz(out + up * r.uniform(.3, 1.1))
    mid = base + nz(out + up * .15) * L * .55 + r.normal(0, .02, 3)
    tip = mid + tip_dir * L * .5
    items.append(tag(tube([base, mid, tip], lambda q: .017 - .011 * q, kind='tent', nring=7, nseg=5, d=d0 + np.linspace(0, L, 7)[:, None] * np.ones(6)), s, phase=phase, root=root, thk=.5))
    glands.append(tag(dome(tip + tip_dir * .012, (.034, .021, .021), tip_dir, 'gland', 7, 8, d=d0 + L), s, phase=phase, root=root))
    if r.random() < .93:
        rad = r.uniform(.036, .062) * (.6 + .6 * min(L, .45))  * 1.2
        drops.append(tag(dome(tip + tip_dir * (.02 + rad * .35), (rad * 1.15, rad, rad), tip_dir, 'drop', 9, 12, d=d0 + L), s, phase=phase, root=root))

def paddle(items, base, yaw, scale, r, phase, ntent=90, d0=0.0, rise=.25):
    s = 'flora_sundew'
    base = np.asarray(base, float)
    T = nz(az(yaw) + (0, 0, rise))
    PL = 1.35 * scale
    P, Ts, Ns = path_of(base, T, PL, 20, droop=.18 / scale)
    items += blade(base, T, PL, lambda t: .075 + .02 * np.sin(np.pi * t) - .025 * smooth(.7, 1, t), rows=20, cols=11, droop=.18 / scale, cup=.6, th=.05 * scale, ribth=.02 * scale,
                   kinds=('petiole', 'petiole'), slot=s, phase=phase, rnd=r.random(), root=base, d0=d0)
    st = P[-1] - Ts[-1] * .05
    BL = 1.15 * scale
    edge = []
    sh = blade(st, Ts[-1], BL, lambda t: .40 * np.sqrt(np.clip(1 - (2 * np.clip(t, 0, 1) - 1.04) ** 2 / 1.09, 0, 1)) + .012, rows=30, cols=23, droop=-.12 / scale, cup=.34,
               th=.05 * scale, ribth=.01, kinds=('pad', 'padback'), slot=s, phase=phase, rnd=r.random(), root=base, d0=d0 + PL, edge_out=edge)
    items += sh
    O = sh[0].P; N = nz(np.cross(np.gradient(O, axis=0), np.gradient(O, axis=1)))
    if N[..., 2].mean() < 0: N = -N
    centre = O[len(O) // 2, O.shape[1] // 2]
    drops, glands = [], []
    nm = int(ntent * .55)
    # marginal ring, evenly round the outline
    ring = np.concatenate([O[2:, 0], O[-1, 1:-1], O[2:, -1][::-1]])
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    for i in range(nm):
        a = (i + .5 + r.normal(0, .18)) / nm * arc[-1]
        p = np.array([np.interp(a, arc, ring[:, k]) for k in range(3)])
        out = nz((p - centre) * np.array((1, 1, .2)))
        tentacle(items, drops, glands, p - out * .012, out, np.array((0, 0, 1.0)), r.uniform(.3, .55) * scale, r, d0 + PL + BL * .5, base, phase)
    for i in range(ntent - nm):
        iu = int(r.integers(4, O.shape[0] - 3)) if i % 3 else int(2 + i * (O.shape[0] - 5) / (ntent - nm))
        iv = int(2 + ((i * .618034) % 1.0) * (O.shape[1] - 5))
        p = O[iu, iv]; n = N[iu, iv]
        out = nz((p - centre) * np.array((1, 1, 0)))
        tentacle(items, drops, glands, p, nz(n * .9 + out * .5), n, r.uniform(.11, .24) * scale, r, d0 + PL + BL * .5, base, phase)
    items += merge(glands, 'gland', .8) + merge(drops, 'drop', .25)

def sundew_paddle(i):
    r = rng(f'sundew{i}'); items = []
    paddle(items, (0, 0, 0), 0.0, [1.0, 1.08, .9][i], r, .2 + .3 * i, d0=0, rise=[.28, .14, .45][i])
    return plant(f'SM_SundewPaddle_{i}', items, notes='petiole and blade with 90 dewy tentacles; pivot at the petiole base, extends +X')

def sundew_crown():
    r = rng('sundewcrown'); s = 'flora_sundew'; items = []
    items.append(tag(ellipsoid((0, 0, .1), (.36, .36, .2), 'crown', 30, 36, disp=lambda P: (fbm(P * 8, 3, 3) - .5) * .12, d=0), s, root=(0, 0, 0)))
    a = r.uniform(0, 6.28, 320); rr = np.sqrt(r.random(320)) * .34
    items.append(tag(hairs(np.stack([np.cos(a) * rr, np.sin(a) * rr, .2 + .08 * (1 - rr)], 1), np.stack([np.cos(a) * .6, np.sin(a) * .6, np.ones(320)], 1),
                           r.uniform(.15, .45, 320), .0055, .001, kind='fibre', segs=4, bend=r.normal(0, .35, (320, 3)), d=.1), s, root=(0, 0, 0)))
    for i in range(9):                                       # dead leaves of past years lying flat
        ang = i * GOLD + 1.1
        items += blade(az(ang) * .25 + (0, 0, .1), az(ang) + (0, 0, -.04), r.uniform(1.3, 2.1),
                       lambda t: .05 + .13 * np.exp(-((t - .8) / .14) ** 2), rows=36, cols=11, droop=.02, side=r.normal(0, .6), fold=.2, wave=.03, th=.025,
                       kinds=('dead', 'dead'), slot=s, phase=r.random(), rnd=r.random(), dry=1.0, root=az(ang) * .25, jitter=.06, seed=i)
    for i in range(5):                                       # young curled paddles
        ang = i * GOLD + .3; base = az(ang) * .16 + (0, 0, .2); ph = r.random()
        L = r.uniform(.6, 1.0)
        P, Ts, Ns = path_of(base, az(ang) * .45 + (0, 0, 1), L, 20, lift=-2.4 / L, up=(-np.cos(ang), -np.sin(ang), .3))
        items.append(stem(P, .05, .045, kind='petiole', nring=20, nseg=10, slot=s, phase=ph, root=base))
        tip = P[-1]
        items.append(tag(ellipsoid(tip, (.11, .11, .09), 'pad', 20, 24, d=L), s, root=base, phase=ph))
        n = 60
        v = nz(r.normal(0, 1, (n, 3)))
        items.append(tag(hairs(tip + v * .09, v, r.uniform(.07, .16, n), .012, .006, kind='tent', segs=4, sides=4, d=L, bend=r.normal(0, .3, (n, 3))), s, root=base, phase=ph))
        g = [dome(tip + v[k] * (.09 + .11), (.028, .02, .02), v[k], 'gland', 6, 7, d=L + .1) for k in range(0, n, 2)]
        for q in g: tag(q, s, root=base, phase=ph)
        items += merge(g, 'gland', .8)
    # flower scape, coiled at the tip with buds
    P = [(0, 0, .2), (.06, .03, 1.3), (-.05, .05, 2.6), (.02, .02, 3.4), (.3, 0, 3.85), (.68, -.02, 3.8), (.8, -.02, 3.5), (.66, -.02, 3.36)]
    items.append(stem(np.array(P), .055, .02, kind='petiole', nring=80, nseg=10, slot=s, root=(0, 0, 0), phase=.5))
    C = catmull(P, 100)
    items.append(hairy_path(P, (.05, .02), 260, .06, .0035, r, s, kind='tent', root=(0, 0, 0), phase=.5))
    for k in range(10):
        q = C[62 + k * 4 if 62 + k * 4 < 100 else 99]
        sz = .14 * (1 - k * .06)
        dn = nz(np.array((r.normal(0, .3), r.normal(0, 1), -1.0)))
        c = q + dn * sz * 1.3
        items.append(tag(tube([q, c], .014, kind='petiole', nring=4, nseg=6, d=3.5 + k * .1), s, root=(0, 0, 0), phase=.5))
        items.append(tag(dome(c, (sz, sz * .55, sz * .55), dn, 'bud', 16, 18, d=3.6 + k * .1, disp=lambda P: (vnoise(P * 30, 2) - .5) * .02), s, root=(0, 0, 0), phase=.5))
    place = []
    for i in range(7):
        a = i * 360 / 7 + r.normal(0, 8)
        place.append(dict(mesh=f'SM_SundewPaddle_{i % 3}', pos_m=[round(float(.22 * np.cos(np.radians(a))), 3), round(float(.22 * np.sin(np.radians(a))), 3), .14],
                          rot_euler_deg_xyz=[0, 0, round(float(a), 2)], scale=round(float(r.uniform(.9, 1.04)), 3)))
    json.dump(dict(rosette='SM_Sundew', paddles=place), open(f'{EXPORT}/sundew.json', 'w'), indent=1)
    return plant('SM_Sundew', items, notes='rosette centre, dead leaves, young curled paddles and flower scape; add the 7 paddles of sundew.json')

def g_sundew():
    return [sundew_crown()] + [sundew_paddle(i) for i in range(3)]

# ================================================================ puffball + fern spores
def puffball(name, H, seed, lean=0.0):
    r = rng(name); s = 'flora_puffball'; k = H / 2.4
    prof = [(0, .34), (.05, .52), (.32, .50), (.55, .62), (.95, .93), (1.45, 1.05), (1.85, .93), (2.16, .66), (2.32, .42), (2.42, .30), (2.45, .245),
            (2.38, .19), (2.22, .25), (1.9, .36), (1.6, .2), (1.55, .001)]
    pts = np.array([(rr, 0, z) for z, rr in prof])
    C = catmull(pts, 300)
    nu, nv = 300, 260
    a = np.linspace(0, 2 * np.pi, nv + 1)
    P = np.stack([C[:, 0:1] * np.cos(a), C[:, 0:1] * np.sin(a), C[:, 2:3] * np.ones(nv + 1)], -1)
    i_lip = int(np.argmax(C[:, 2]))
    torn = np.exp(-((np.arange(nu) - i_lip) / 14.0) ** 2)
    P[..., 2] += torn[:, None] * ((fbm(np.stack([np.cos(a) * 3, np.sin(a) * 3, a * 0], -1), seed, 3) - .5) * .3 + .05 * np.abs(np.sin(a * 6 + 1)))[None, :]
    inner = (np.arange(nu) > i_lip + 3).astype(float)[:, None] * np.ones(nv + 1)
    wob = 1 + (fbm(P * 1.1, seed + 1, 3) - .5) * .22
    P[..., 0] *= wob; P[..., 1] *= wob
    P[..., 0] += lean * P[..., 2]
    N = nz(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    out = np.stack([P[..., 0], P[..., 1], P[..., 2] - 1.3], -1)
    if np.sum((N * out)[10:i_lip - 10]) < 0: N = -N
    # warts: pointed, larger on the shoulders
    n = 520
    cand_i = r.integers(30, i_lip - 6, n * 3); cand_j = r.integers(0, nv, n * 3)
    chosen = []
    pts_c = []
    for i, j in zip(cand_i, cand_j):
        p = P[i, j]
        rad = (.04 + .06 * r.random()) * (.5 + .7 * smooth(.6, 1.6, p[2]))
        if all(np.sum((p - q) ** 2) > (rad + rq) ** 2 * .55 for q, rq in pts_c):
            pts_c.append((p.copy(), rad))
        if len(pts_c) >= n: break
    cen = np.array([p for p, _ in pts_c]); rad = np.array([q for _, q in pts_c])
    d, foot = bumps(P, cen, rad, rad * .95, 2.2)
    fine = (np.clip(1 - worley(P * 17, seed)[0] * 1.5, 0, 1)) * .022
    disp = (d + fine - .012 * foot) * (1 - inner) + (fbm(P * 8, seed + 2, 3) - .5) * .05 + (fbm(P * 23, seed + 3, 2) - .5) * .02
    P = P + N * disp[..., None]
    P[:, -1] = P[:, 0]
    P[..., 2] = np.maximum(P[..., 2], 0)
    P *= k
    sh = Sheet(P, 'puff', 1.0, cav=np.clip(foot * .6 + inner * .85, 0, 1), wart=np.clip(d / .07, 0, 1) * (1 - inner), inner=inner,
               lip=torn[:, None] * np.ones(nv + 1), d=np.clip(P[..., 2], 0, None))
    items = [tag(sh, s, root=(0, 0, 0), thk=.8)]
    ns = 260
    pick = r.integers(len(cen), size=ns)
    nrm = nz(cen - np.array((0, 0, 1.3)))
    q = (cen[pick] + nrm[pick] * rad[pick, None] * .75) * k
    items.append(tag(hairs(q, nrm[pick] + r.normal(0, .35, (ns, 3)), r.uniform(.03, .08, ns) * k, .009 * k, .001, kind='spine', segs=3, sides=4, d=q[:, 2]), s, root=(0, 0, 0)))
    na = r.uniform(0, 6.28, 90)
    base = np.stack([np.cos(na) * .42 * k, np.sin(na) * .42 * k, r.uniform(.03, .1, 90) * k], 1)
    items.append(tag(hairs(base, np.stack([np.cos(na), np.sin(na), r.uniform(-.25, .05, 90)], 1), r.uniform(.15, .55, 90) * k, .012 * k, .002, kind='mycelium', segs=6, bend=r.normal(0, .25, (90, 3)) * (1, 1, .2), d=0), s, root=(0, 0, 0)))
    p = plant(name, items, notes='warty puffball with open torn pore; squashes by the flora bend data; spores puff from the top')
    return p

def fern_spores():
    r = rng('fernspores'); items = []; s = 'flora_fern'
    cells = SP.ATLAS['fern']
    L = 5.0
    P, Ts, Ns = path_of((0, 0, 0), (1, 0, .34), L, 90, droop=.16)
    def at(t):
        return (np.array([np.interp(t, np.linspace(0, 1, 90), A[:, k]) for k in range(3)]) for A in (P, Ts, Ns))
    st = stem(P, .085, .018, kind='x', nring=90, nseg=14, slot=s)
    nu, nv = st.P.shape[:2]
    c = cells['stem']
    st.uvx = np.stack([c[0] + c[2] * np.linspace(0, 1, nu)[:, None] * np.ones(nv), c[1] + c[3] * (1 - np.abs(2 * np.linspace(0, 1, nv) - 1))[None, :] * np.ones((nu, 1))], -1)
    items.append(st)
    sori = []
    shape = SP.SHAPES['pinnule']
    for i in range(17):
        for side in (-1, 1):
            t = .07 + .87 * (i + (0 if side < 0 else .45)) / 17
            p, tt, nn = at(t)
            tt = nz(tt); nn = nz(nn); S = nz(np.cross(nn, tt))
            pl = 1.3 * np.interp(t, [0, .12, .35, .7, .9, 1], [.7, .95, 1.0, .68, .36, .15]) * r.uniform(.92, 1.06)
            T = nz(tt * .52 + S * side + nn * r.normal(.02, .06))
            phase = r.random(); v = int(r.choice(4, p=[.7, .16, .1, .04]))
            rows, cols = 34, 13
            tg = np.linspace(0, 1, rows); U = np.ones((rows, 1)) * np.linspace(-1, 1, cols); Tg = tg[:, None] * np.ones(cols)
            lobes = .80 + .20 * np.abs(np.sin(tg * np.pi * 6.5)) ** .45
            hw = .112 * min(1.0, pl * 1.25) * np.sqrt(np.clip(1 - tg ** 2.6, 0, 1)) * (.55 + .45 * np.clip(tg * 6, 0, 1)) * lobes + .006
            x = U * hw[:, None] / pl; y = Tg
            tx = U * shape.halfw(Tg)          # texture follows the painted leaf outline
            C, CT, CN = path_of(p, T, pl, 40, droop=.3, up=nn)
            sy = np.linspace(0, pl, 40)
            def mid(q): return np.stack([np.interp(q, sy, C[:, k]) for k in range(3)], -1), nz(np.stack([np.interp(q, sy, CT[:, k]) for k in range(3)], -1)), nz(np.stack([np.interp(q, sy, CN[:, k]) for k in range(3)], -1))
            pm, tm, nm = mid(np.clip(y, 0, None) * pl)
            sm = np.cross(nm, tm)
            xx = x * pl
            zz = -xx ** 2 * 1.6 + .014 * np.abs(np.sin((y - np.abs(U) * .09) * 20)) ** .6 * (1 - U ** 2) - .012 * np.exp(-(U / .12) ** 2)
            O = pm + sm * xx[..., None] + nm * zz[..., None]
            N = nz(np.cross(np.gradient(O, axis=0), np.gradient(O, axis=1)))
            if np.sum(N * nm) < 0: N = -N
            th = .012 + .02 * np.exp(-(U / .1) ** 2)
            sh = thick_shell(O, N, th, 'x', 'x', dens_in=.6)
            rf = cells[('f', v)]; rb = cells[('b', v)]
            uf = SP.cell_uv(shape, rf, tx, y); ub = SP.cell_uv(shape, rb, tx, y)
            sh[0].uvx = uf; sh[1].uvx = ub
            loop = [(a, 0) for a in range(rows)] + [(rows - 1, b) for b in range(1, cols)] + [(a, cols - 1) for a in range(rows - 2, -1, -1)] + [(0, b) for b in range(cols - 2, -1, -1)]
            li = np.array(loop)
            sh[2].uvx = np.repeat(uf[li[:, 0], li[:, 1]][None], 3, 0)
            dd = t * L + np.clip(y, 0, 1) * pl
            sh[0].fields['d'] = dd; sh[1].fields['d'] = dd; sh[2].fields['d'] = np.repeat(dd[li[:, 0], li[:, 1]][None], 3, 0)
            tag(sh, s, phase=phase, root=p, rnd=r.random())
            items += sh
            items.append(stem(np.array([p, C[2]]), .022, .012, kind='x', nring=5, nseg=6, d0=t * L, slot=s, phase=phase, root=p))
            items[-1].uvx = np.stack([c[0] + c[2] * np.linspace(.3, .4, 5)[:, None] * np.ones(7), c[1] + c[3] * np.ones((5, 1)) * np.linspace(.2, .8, 7)[None, :]], -1)
            # sori: two rows of round clusters under each pinnule
            for row_u in (-.46, .46):
                for k in range(5):
                    fy = .14 + .155 * k
                    if pl < .5 and k % 2: continue
                    iu = int(fy * (rows - 1)); iv = int((row_u + 1) / 2 * (cols - 1) + .5)
                    q = O[iu, iv] - N[iu, iv] * (th[iu, iv] + .012)
                    R0 = .058 * min(1, pl) * (1 - k * .06)
                    e1 = nz(np.cross(N[iu, iv], tt)); e2 = np.cross(N[iu, iv], e1)
                    for m_ in range(17):
                        rr = R0 * np.sqrt((m_ + .3) / 17); aa = m_ * GOLD
                        c0 = q + (e1 * np.cos(aa) + e2 * np.sin(aa)) * rr - N[iu, iv] * .012 * (1 - (rr / R0) ** 2)
                        sp = ellipsoid(c0 + r.normal(0, .004, 3), (R0 * .25,) * 3, 'sporangium', 5, 7, d=t * L + fy * pl)
                        sori.append(tag(sp, 'flora_puffball', phase=phase, root=p, rnd=r.random()))
    items += merge(sori, 'sporangium', .5)
    return plant('SM_FernSpores', items, notes='one pinna 5 m with sori clusters underneath; pivot at the rachis base, extends +X; uses the flora_fern atlas')

def g_puffball():
    return [puffball('SM_PuffballMushroom', 2.4, 5), puffball('SM_PuffballSmall', 1.35, 9, .14), fern_spores()]
