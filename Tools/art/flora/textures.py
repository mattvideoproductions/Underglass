"""Paints the flora atlas sets: flora_<species>_BC/_N/_ORM/_T.png, 2048 square.
python Tools/art/flora/textures.py [species ...]"""
import sys, os
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import species as SP
from species import smooth

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = f'{ROOT}/Art/Textures'
N = 2048

def col(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255.0

def mix(a, b, m):
    m = np.clip(m, 0, 1)[..., None]
    return a * (1 - m) + b * m

def vnoise(X, Y, scale, seed):
    r = np.random.default_rng(seed).random((64, 64))
    fx, fy = X * scale + 17.3, Y * scale + 5.1
    ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - ix, fy - iy
    tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty)
    a = r[iy % 64, ix % 64]; b = r[iy % 64, (ix + 1) % 64]; c = r[(iy + 1) % 64, ix % 64]; d = r[(iy + 1) % 64, (ix + 1) % 64]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty

def fbm(X, Y, scale, seed, oct=4):
    s, a, tot = 0, 1.0, 0
    for o in range(oct):
        s = s + a * vnoise(X, Y, scale * 2 ** o, seed + o); tot += a; a *= 0.55
    return s / tot

def cells(X, Y, density, seed, warp=0.02):
    """Reticulate vein lines: 1 on the borders between Voronoi cells."""
    r = np.random.default_rng(seed)
    lo = np.array([X.min(), Y.min()]) - 0.1; hi = np.array([X.max(), Y.max()]) + 0.1
    n = max(8, int(np.prod(hi - lo) * density * density))
    tree = cKDTree(lo + r.random((n, 2)) * (hi - lo))
    Q = np.stack([X + (fbm(X, Y, 14, seed + 3) - .5) * warp, Y + (fbm(X, Y, 14, seed + 9) - .5) * warp], -1).reshape(-1, 2)
    d, _ = tree.query(Q, k=2, workers=4)
    return np.exp(-(((d[:, 1] - d[:, 0]) * density / 0.13) ** 2)).reshape(X.shape)

class Atlas:
    def __init__(s, name):
        s.name = name
        s.bc = np.zeros((N, N, 3), np.float32); s.bc[...] = (.22, .3, .1)
        s.t = s.bc.copy(); s.h = np.zeros((N, N), np.float32)
        s.orm = np.zeros((N, N, 3), np.float32); s.orm[...] = (1, .6, 0)

    def region(s, rect):
        u0, v0, w, h = rect
        c0, c1 = int(round(u0 * N)), int(round((u0 + w) * N))
        r0, r1 = int(round((1 - v0 - h) * N)), int(round((1 - v0) * N))
        return (slice(r0, r1), slice(c0, c1))

    def coords(s, rect):
        sl = s.region(rect)
        u0, v0, w, h = rect
        U = (np.arange(sl[1].start, sl[1].stop) + .5) / N
        V = 1 - (np.arange(sl[0].start, sl[0].stop) + .5) / N
        return np.meshgrid((U - u0) / w, (V - v0) / h)

    def put(s, rect, bc, t, h, rough, ao):
        sl = s.region(rect)
        s.bc[sl] = np.clip(bc, 0, 1); s.t[sl] = np.clip(t, 0, 1); s.h[sl] = h
        s.orm[sl] = np.stack([np.clip(np.broadcast_to(ao, h.shape), 0, 1), np.clip(np.broadcast_to(rough, h.shape), 0, 1), np.zeros(h.shape)], -1)

    def save(s):
        gx = np.gradient(s.h, axis=1); gy = np.gradient(s.h, axis=0)
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        for suf, img in (('BC', s.bc), ('N', n * .5 + .5), ('ORM', s.orm), ('T', s.t)):
            Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), 'RGB').save(f'{OUT}/flora_{s.name}_{suf}.png', compress_level=4)
        print('wrote flora_' + s.name)

# per species palettes: front, back, vein, transmission, margin, dry
PAL = {
    'fern':      dict(f=('2f5214', '4b7a1c'), b=('5d7c33', '728f40'), vein='86a645', t='a6d424', young='7fae2a', old='a8912c', dry='7a4f1f', rough=.7, ret=26),
    'broadleaf': dict(f=('1b4a1d', '2f6a24'), b=('5f8443', '779a53'), vein='93b060', t='9fd02a', young='6ea02c', old='b49a2e', dry='7b4a1d', rough=.3, ret=30),
    'ivy':       dict(f=('15351a', '2a5222'), b=('557240', '6c874c'), vein='a9bd7c', t='7fb51e', young='4f8423', old='8f8a2a', dry='70451c', rough=.44, ret=20),
    'grass':     dict(f=('3b6418', '678c28'), b=('59792c', '7a9740'), vein='a3b96a', t='bcdc34', young='8cb432', old='c0a94a', dry='a8834a', rough=.52, ret=0),
    'clover':    dict(f=('24501d', '3f7229'), b=('6b8a4a', '839f5e'), vein='8fae63', t='9ccb2c', young='62942c', old='9c9430', dry='7d5524', rough=.55, ret=34),
    'mfleaf':    dict(f=('1f4520', '35632a'), b=('5c7c46', '76945a'), vein='8fab62', t='8fbf2c', young='5d8c30', old='a89632', dry='74481f', rough=.48, ret=22),
}

def paint_leaf(a, rect, shape, pal, variant, side, seed, chevron=False, gloss_spots=True):
    U, V = a.coords(rect)
    X = shape.xmin + U * (shape.xmax - shape.xmin); Y = shape.ymin + V * (shape.ymax - shape.ymin)
    s, t = shape.edge(X, Y)
    mid, sv = SP.seg_field(X, Y, shape.veins)
    ret = cells(X, Y, pal['ret'], seed) if pal['ret'] else np.zeros_like(X)
    n1 = fbm(X, Y, 5, seed + 11); n2 = fbm(X, Y, 19, seed + 23); n3 = fbm(X, Y, 80, seed + 31, 3)
    lo, hi = (col(c) for c in pal['f' if side == 'f' else 'b'])
    bc = mix(lo, hi, (n1 - .5) * 2.2 + .5 + (n2 - .5) * .9)
    if variant == 1: bc = mix(bc, col(pal['young']), .65)
    if chevron:
        band = np.exp(-(((Y - (.66 - 1.0 * np.abs(X))) / .065) ** 2)) * (1 - smooth(.55, .9, np.abs(s)))
        bc = mix(bc, col('c3d6a2'), band * (1.0 if side == 'f' else .25) * (.75 + n2 * .7))
    vc = col(pal['vein'])
    bc = mix(bc, vc, np.maximum(mid * .95, sv * (.62 if side == 'f' else .8)))
    bc = mix(bc, mix(bc, vc, .6), ret * (.34 if side == 'f' else .45))
    bc *= (1 + (n3 - .5) * .22)[..., None]
    edge = smooth(.86, 1.02, np.abs(s))
    bc = mix(bc, col(pal['young']), edge * .3)
    dry = np.zeros_like(X)
    spots = smooth(.70, .80, fbm(X, Y, 13, seed + 41)) if gloss_spots else 0
    if variant == 2:                                  # damaged: brown rim round bites, brown tip, spots
        dry = np.maximum(dry, smooth(.80, .97, t + (n2 - .5) * .3))
        if shape.radial:
            for th0, w, depth in shape.bites[:1]:
                th = np.degrees(np.arctan2(X, Y)); rim = shape.radius(th, 2) - np.hypot(X, Y)
                dry = np.maximum(dry, np.exp(-((rim / .045) ** 2)) * (np.abs(th - th0) < w * 1.2))
        else:
            for side_, t0, r, depth in shape.bites[:2]:
                rim = shape.limit(Y, np.full(Y.shape, side_), 2) - X * side_
                dry = np.maximum(dry, np.exp(-((rim / (shape.wmax * .13)) ** 2)) * (np.abs(Y - t0) < r * 1.25) * (X * side_ > 0))
        dry = np.maximum(dry, spots * .9)
    if variant == 3:                                  # dying
        yel = smooth(.30, .62, fbm(X, Y, 4, seed + 57) + np.abs(s) * .25 + t * .2 - .25)
        bc = mix(bc, col(pal['old']), yel * .92 * (1 - mid * .5))
        dry = np.maximum(smooth(.78, 1.08, np.abs(s) * .6 + t * .55 + (n2 - .5) * .9), spots)
    halo = smooth(.02, .5, dry) * (1 - smooth(.5, .8, dry))
    bc = mix(bc, col(pal['old']), halo)
    brown = mix(col(pal['dry']) * .55, col(pal['dry']) * 1.25, n2 + (n3 - .5))
    bc = mix(bc, brown, smooth(.35, .75, dry))
    # transmission: bright blade, darker veins
    tc = mix(col(pal['t']) * .72, col(pal['t']), n1 * 1.6 - .3)
    if variant == 1: tc = mix(tc, col('d2e838'), .5)
    if variant == 3: tc = mix(tc, col('e0b82c'), yel * .85)
    if chevron: tc = mix(tc, col('e6f29a'), band * .55)
    tc *= (1 - .68 * mid)[..., None] * (1 - .5 * sv)[..., None] * (1 - .26 * ret)[..., None] * (1 + (n3 - .5) * .5)[..., None]
    tc = mix(tc, col('8a4a12') * (.5 + n2)[..., None], smooth(.35, .75, dry))
    tc = mix(tc, col('e8c030'), halo * .7)
    relief = (1 if side == 'b' else -.6)
    h = (mid * 5.5 + sv * 2.4) * (relief if side == 'b' else .5) + ret * relief * .9 + n3 * 1.1 + n2 * 1.3
    rough = (pal['rough'] if side == 'f' else .68) + (n2 - .5) * .14 + dry * .3
    ao = 1 - .12 * ret - .1 * sv
    a.put(rect, bc, tc, h, rough, ao)

def paint_strip(a, rect, c0, c1, tc, rough, seed, fibres=28, speck=0.0):
    U, V = a.coords(rect)
    f = fbm(U * 3, V * fibres, 1, seed); n = fbm(U, V, 30, seed + 5)
    bc = mix(col(c0), col(c1), (f - .5) * 2 + .5 + (n - .5))
    if speck:
        bc = mix(bc, col('4a2c12'), smooth(.62, .75, fbm(U * 6, V * 2, 9, seed + 7)) * speck)
    a.put(rect, bc, col(tc) * (.6 + f)[..., None], f * 2.5 + n, rough + (n - .5) * .15, .9 + .1 * f)

def atlas_leaves(name, shape, pal, seed, stem, extra, chevron=False):
    a = Atlas(name)
    for k in range(4):
        for side in 'fb':
            paint_leaf(a, SP.ATLAS[name][(side, k)], shape, pal, k, side, seed + k * 7 + (side == 'b') * 3, chevron)
    paint_strip(a, SP.ATLAS[name]['stem'], *stem, seed + 90)
    paint_strip(a, SP.ATLAS[name]['extra'], *extra, seed + 91)
    a.save()

def fern():
    atlas_leaves('fern', SP.SHAPES['pinnule'], PAL['fern'], 100, ('3b5216', '63702a', '647416', .6), ('5a3312', 'a9702c', 'c07a20', .5))
def broadleaf():
    atlas_leaves('broadleaf', SP.SHAPES['hosta'], PAL['broadleaf'], 200, ('5c7f2c', '94ac52', 'a8c83c', .42), ('3f5c1e', '6b8030', '708820', .5))
def ivy():
    atlas_leaves('ivy', SP.SHAPES['ivy'], PAL['ivy'], 300, ('4a3a22', '6d6a34', '403010', .65), ('6b5232', 'a58a5c', '806020', .7))
def grass():
    atlas_leaves('grass', SP.SHAPES['grass'], PAL['grass'], 400, ('6d8c34', 'b0b866', 'b0c440', .5), ('8a7a3c', 'd2bc78', 'd8b850', .6))
def clover():
    atlas_leaves('clover', SP.SHAPES['clover'], PAL['clover'], 500, ('4e6c2a', '7f9648', '8aac2c', .55), ('d9d6c4', 'f4efe2', 'f0e8c0', .55), chevron=True)

def moss():
    a = Atlas('moss'); sh = SP.SHAPES['moss']
    tints = [('3c6a10', '8db526'), ('6c941c', 'bcd83a'), ('2c4e10', '618a20'), ('7d7a22', 'c0a838')]
    for k in range(4):
        for side in 'fb':
            rect = SP.ATLAS['moss'][(side, k)]
            U, V = a.coords(rect)
            n = fbm(U, V, 22, 600 + k); mid = np.exp(-(((U - .5) / .05) ** 2))
            g = smooth(.05, .95, V + (n - .5) * .3)
            bc = mix(col('24420c'), col(tints[k][0]), g * 1.8); bc = mix(bc, col(tints[k][1]), (g - .45) * 1.8)
            tc = bc * 1.7 * (1 - .4 * mid)[..., None]
            a.put(rect, bc * (1 + (n - .5) * .35)[..., None], tc, mid * 4 + n * 2, .62 + (n - .5) * .2, .55 + .45 * g)
    paint_strip(a, SP.ATLAS['moss']['stem'], '6e2c10', 'a85a20', 'c06018', .45, 690)
    paint_strip(a, SP.ATLAS['moss']['extra'], '8a5a18', 'c89430', 'd09020', .4, 691)
    a.save()

def mushroom():
    a = Atlas('mushroom'); C = SP.ATLAS['mushroom']
    for key in ('captop', 'capunder'):
        U, V = a.coords(C[key]); X, Y = U * 2 - 1, V * 2 - 1
        r = np.hypot(X, Y); th = np.arctan2(Y, X)
        n = fbm(X, Y, 5, 700); n2 = fbm(X, Y, 24, 705)
        wob = (fbm(X, Y, 8, 709) - .5) * .12
        gill = np.abs(np.cos((th + wob * .3) * 18)) ** 10            # 36 striations, matches the 36 gills
        stri = gill * smooth(.25, .75, r)
        if key == 'captop':
            bc = mix(col('8a4a1c'), col('d9a25c'), smooth(.05, .55, r + (n - .5) * .35))
            bc = mix(bc, col('efd9ad'), smooth(.5, .98, r + (n - .5) * .2))
            bc = mix(bc, col('b57838'), stri * .55)
            fleck = smooth(.70, .78, fbm(X, Y, 20, 711))
            bc = mix(bc, col('f3e2bc'), fleck * smooth(.1, .4, r) * .4)
            bc *= (1 + (n2 - .5) * .16)[..., None]
            tc = mix(col('b4581a'), col('ffd58a'), smooth(.15, .85, r)) * (1 - .5 * stri)[..., None] * (.85 + .3 * n2)[..., None]
            a.put(C[key], bc, tc, -stri * 3 + n2 * 1.5 + fleck * 1.5, .3 + (n - .5) * .2, 1 - .1 * stri)
        else:
            bc = mix(col('d9bc8a'), col('efe0c2'), r + (n - .5) * .4)
            bc = mix(bc, col('c99c66'), stri * .4)
            tc = mix(col('d08030'), col('ffd898'), r) * (1 - .3 * stri)[..., None]
            a.put(C[key], bc, tc, stri * 2 + n2, .6, 1 - .2 * (1 - r))
    U, V = a.coords(C['gill']); n = fbm(U, V, 26, 720)
    bc = mix(col('e6d2ac'), col('f8efd8'), n * 1.6 - .3)
    bc = mix(bc, col('b8824c'), smooth(.82, 1, V))
    a.put(C['gill'], bc, mix(col('ffc878'), col('ffe6b0'), n) * (1 - .35 * smooth(.8, 1, V))[..., None], n * 2, .55, .85 + .15 * V)
    U, V = a.coords(C['stem']); f = fbm(U * 2.5, V * 46, 1, 730); n = fbm(U, V, 34, 731)
    bc = mix(col('6a3414'), col('e8cf9c'), smooth(.02, .7, U + (n - .5) * .3))
    bc *= (1 + (f - .5) * .3)[..., None]
    a.put(C['stem'], bc, mix(col('7a2c08'), col('f0b866'), U) * (.7 + .6 * f)[..., None], f * 3 + n, .35 + (n - .5) * .25, .95)
    paint_strip(a, C['young'], 'b9a688', 'e8dcc2', 'd8c090', .7, 740)
    a.save()

def moonflower():
    a = Atlas('moonflower'); C = SP.ATLAS['moonflower']
    pet, sep, leaf = SP.SHAPES['petal'], SP.SHAPES['sepal'], SP.SHAPES['mfleaf']
    for var in (0, 1):
        for side in 'fb':
            rect = C[('petal', side, var)]; U, V = a.coords(rect)
            X = pet.xmin + U * (pet.xmax - pet.xmin); Y = pet.ymin + V * (pet.ymax - pet.ymin)
            s, t = pet.edge(X, Y); mid, sv = SP.seg_field(X, Y, pet.veins)
            n = fbm(X, Y, 7, 800 + var); n2 = fbm(X, Y, 40, 805 + var)
            fine = np.abs(np.sin(X / np.maximum(pet.halfw(t), 1e-3) * 26 + (n - .5) * 4)) ** 6
            bc = mix(col('ece9dc'), col('fbfaf4'), n * 2 - .5)
            bc = mix(bc, col('c9d67c'), (1 - smooth(.0, .46, t + (n - .5) * .16)))       # green-yellow throat
            bc = mix(bc, col('dcd8ee'), smooth(.55, 1.05, np.abs(s)) * .45)
            bc = mix(bc, col('d9ddb4') if side == 'f' else col('b9c88a'), np.maximum(mid * .75, sv * .22))
            if side == 'b': bc = mix(bc, col('cfd4ae'), mid * .7 + .15)
            bc = bc * (1 - .018 * fine * (1 - mid))[..., None] * (1 + (n2 - .5) * .05)[..., None]
            tc = mix(col('e8efb0'), col('f4f2e2'), smooth(.1, .6, t))
            tc = tc * (1 - .42 * mid)[..., None] * (1 - .16 * sv)[..., None] * (1 - .05 * fine)[..., None] * (.8 + .4 * n)[..., None]
            a.put(rect, bc, tc, mid * 2.2 + sv * .8 + fine * .35 + n2 * 1.6, .48 + (n - .5) * .2, 1 - .1 * sv)
    for side in 'fb':
        rect = C[('sepal', side, 0)]; U, V = a.coords(rect)
        n = fbm(U, V * 4, 6, 830); mid = np.exp(-(((U - .5) / .08) ** 2))
        bc = mix(col('6d8a3c'), col('b9c478'), V + (n - .5) * .5); bc = mix(bc, col('8a5a40'), smooth(.65, 1, V) * .6)
        bc = mix(bc, col('d0d89a'), mid * .5)
        a.put(rect, bc, bc * 1.5 * (1 - .4 * mid)[..., None], mid * 3 + n * 2, .55, .95)
        for var in (0, 2):
            paint_leaf(a, C[('leaf', side, var)], leaf, PAL['mfleaf'], var, side, 850 + var + (side == 'b'))
    paint_strip(a, C['stem'], '4c6a26', '87964a', '90b030', .5, 860, speck=.5)
    paint_strip(a, C['anther'], 'd8960c', 'ffd23c', 'ffc020', .65, 861, fibres=40)
    paint_strip(a, C['filament'], 'e4e4b8', 'f8f6dc', 'f4f0b0', .4, 862, fibres=6)
    a.save()

def deadleaf():
    a = Atlas('deadleaf'); C = SP.ATLAS['deadleaf']
    pals = {'oak': ('5c3414', '9a6428', 'b98a4c', 'd07a1c'), 'beech': ('8a4e1c', 'c08838', 'd8ae6c', 'f09424'), 'willow': ('6e5a2c', 'a8904c', 'c8b478', 'dcae34')}
    for i, (nm, (c0, c1, vein, tr)) in enumerate(pals.items()):
        sh = SP.SHAPES[nm]
        for side in 'fb':
            rect = C[(nm, side)]; U, V = a.coords(rect)
            X = sh.xmin + U * (sh.xmax - sh.xmin); Y = sh.ymin + V * (sh.ymax - sh.ymin)
            s, t = sh.edge(X, Y); mid, sv = SP.seg_field(X, Y, sh.veins)
            seed = 900 + i * 20 + (side == 'b')
            ret = cells(X, Y, 58, seed); n1 = fbm(X, Y, 4, seed + 1); n2 = fbm(X, Y, 14, seed + 2); n3 = fbm(X, Y, 70, seed + 3)
            bc = mix(col(c0), col(c1), (n1 - .5) * 2.8 + .5 + (n2 - .5))
            if side == 'b': bc = mix(bc, col(vein), .3)
            bc = mix(bc, col('2e1a0a'), smooth(.62, .76, fbm(X, Y, 8, seed + 4)) * .75)
            bc = mix(bc, col('3a2410'), smooth(.72, .8, fbm(X, Y, 30, seed + 5)) * .8)
            bc = mix(bc, col(vein), np.maximum(mid * .95, sv * .75))
            bc = mix(bc, col(vein) * .85, ret * .28)
            bc = mix(bc, col('3c2008'), smooth(.8, 1.05, np.abs(s) + (n2 - .5) * .5) * .65)
            bc *= (1 + (n3 - .5) * .35)[..., None]
            skel = smooth(.66, .82, fbm(X, Y, 6, seed + 8))                  # skeletonised patches glow through
            tc = mix(col(tr) * .65, col(tr), n1 * 1.8 - .4)
            tc = mix(tc, col('ffd890'), skel * .5)
            tc = tc * (1 - .7 * mid)[..., None] * (1 - .55 * sv)[..., None] * (1 - (.18 + .25 * skel) * ret)[..., None]
            tc = mix(tc, col('2a1404'), smooth(.62, .76, fbm(X, Y, 8, seed + 4)) * .7)
            rel = 1 if side == 'b' else .6
            h = (mid * 7 + sv * 3.5 + ret * 1.3) * rel + n2 * 4 + n3 * 1.5
            a.put(rect, bc, tc, h, .68 + (n2 - .5) * .3, 1 - .15 * ret - .12 * sv)
    paint_strip(a, C['stem'], '2e1a0a', '63421f', '402406', .65, 990, speck=.6)
    a.save()

ALL = dict(fern=fern, broadleaf=broadleaf, ivy=ivy, grass=grass, clover=clover, moss=moss, mushroom=mushroom, moonflower=moonflower, deadleaf=deadleaf)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for k in (sys.argv[1:] or ALL):
        ALL[k]()
