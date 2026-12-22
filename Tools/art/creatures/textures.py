"""Paint the creature atlases from the 3D position behind every texel (inputs written by build.py).
python Tools/art/creatures/textures.py [woodlouse beetle snail]"""
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geo import smooth, vnoise, fbm, worley

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = f'{ROOT}/Art/Textures'
SCRATCH = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/creatures')
N = 2048

def C(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255.0

def mix(a, b, m):
    m = np.clip(m, 0, 1)[..., None]
    return a * (1 - m) + np.asarray(b) * m

def bright(a, f):
    return a * np.asarray(f)[..., None]

def scratches(p, seed, amount=1.0):
    """Sparse fine scratches in three directions, only inside worn patches."""
    out = 0
    for k, sc in enumerate(((5, 70, 45), (60, 6, 50), (40, 55, 6))):
        n = vnoise(p * sc + k * 9.1, seed + k)
        patch = smooth(.62, .8, fbm(p * 2.3 + k * 4.7, seed + 7 + k))
        out = np.maximum(out, np.exp(-((n - .5) / .018) ** 2) * patch)
    return out * amount

def specks(p, scale, seed, cover):
    f1, f2, cid = worley(p * scale, seed)
    return (cid > 1 - cover) * (1 - smooth(.18, .36, f1))

class S:
    """One texel region: P position, G cavity, R wear, fields."""
    def __init__(s, d, m):
        x, y, w, h, rot = m['rect']
        i = m['i']
        P = d[f'P{i}']
        nu, nv = P.shape[:2]
        a = np.linspace(0, 1, w)[None, :] * np.ones((h, 1))
        b = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
        uu, vv = (b, a) if rot else (a, b)
        cu, cv = uu * (nu - 1), vv * (nv - 1)
        look = lambda A: map_coordinates(A.astype(float), [cu, cv], order=1, mode='nearest')
        s.p = np.stack([look(P[..., k]) for k in range(3)], -1)
        s.G = look(d[f'G{i}']); s.R = look(d[f'R{i}'])
        s.f = {k: look(d[f'F{i}_{k}']) for k in m['fields']}
        s.kind = m['kind']; s.rect = m['rect']
        s.sx = np.linalg.norm(np.gradient(s.p, axis=1), axis=-1) if w > 1 else np.ones((h, w))
        s.sy = np.linalg.norm(np.gradient(s.p, axis=0), axis=-1) if h > 1 else np.ones((h, w))
    def field(s, k, default=0.0):
        return s.f.get(k, np.full(s.G.shape, default))

def dust(s, bc, rough, colour='9c8460', amount=1.0, seed=90):
    p = s.p
    n = fbm(p * 7, seed, 3); g = fbm(p * 26, seed + 1, 3)
    m = np.clip(smooth(.45, .9, s.G) * smooth(.35, .75, n) * 1.1 + smooth(.68, .86, n) * .18, 0, 1) * smooth(.35, .7, g) * amount
    m = np.maximum(m, specks(p, 55, seed + 2, .06) * .75 * amount)
    bc = mix(bc, C(colour), m * .8)
    rough = rough + (.85 - rough) * np.clip(m, 0, 1)
    return bc, rough, m

# ---------------------------------------------------------------- woodlouse
def wl_shell(s):
    p = s.p
    n1 = fbm(p * 2.2, 11, 4); n2 = fbm(p * 7.5, 12, 3); n3 = fbm(p * 30, 13, 3)
    bc = mix(C('43464b'), C('2a2b30'), smooth(.4, .66, n1))
    bc = mix(bc, C('5b5348'), smooth(.52, .72, fbm(p * 3.3, 14, 3)) * .75)
    bump = s.field('bump'); v = np.abs(s.field('v')); u = s.field('u')
    # pale marbled patches: muscle scars either side of the midline and along the margins
    f1, f2, cid = worley(p * 14 + (fbm(p * 9, 15) - .5)[..., None] * 1.6, 16)
    marble = smooth(.45, .75, fbm(p * 5.5, 17, 3)) * (cid > .45)
    where = np.exp(-((v - .28) / .13) ** 2) * .8 + smooth(.66, .9, v)
    pale = np.clip(marble * where * 1.3, 0, 1)
    bc = mix(bc, mix(C('8d8677'), C('a8936c'), n2), pale * .8)
    bc = mix(bc, C('1c1c20'), np.exp(-(v / .035) ** 2) * .5)
    bc = mix(bc, C('6a6a6c'), bump * (.28 + .5 * n2))
    bc = bright(bc, .82 + .36 * n3)
    flange = smooth(.0, -.12, u) * (s.field('plate') >= 0)
    bc = mix(bc, mix(C('6b6256'), C('514d49'), n2), flange * .85)
    lip = s.field('lip')
    bc = mix(bc, mix(C('8c7c66'), C('b09a78'), n2), smooth(.55, 1.0, lip) * .75)
    pit1, _, _ = worley(p * 75, 18)
    pits = 1 - smooth(.1, .42, pit1)
    scr = scratches(p, 19)
    bc = mix(bc, C('b9b1a2'), scr * .55)
    rough = .40 + (n2 - .5) * .22 - bump * .07 + pits * .12 + scr * .2 + flange * .1
    damp = smooth(.55, .8, fbm(p * 3.9, 20, 3))
    rough = rough - damp * .12
    bc, rough, dm = dust(s, bc, rough, '8f7a58', 1.0, 21)
    h = -pits * .0022 + (n3 - .5) * .0030 + (vnoise(p * 140, 22) - .5) * .0012 - scr * .0012 + dm * .0018
    t = C('8a4a22') * (smooth(.4, 1.0, lip) * (.45 + .4 * n2))[..., None] + C('1c100a') * (1 - smooth(0, .4, lip))[..., None] * .4
    return bc, h, rough, 1 - .7 * s.G, t

def wl_inner(s):
    p = s.p
    n = fbm(p * 8, 30, 3); n3 = fbm(p * 34, 31)
    bc = bright(mix(C('6a5a48'), C('4a4038'), smooth(.4, .65, n)), .85 + .3 * n3)
    return bc, (n3 - .5) * .004, .55 + (n - .5) * .2, 1 - .7 * s.G, C('6a3a1c') * (s.field('lip') * .6)[..., None]

def wl_limb(s, base, dark, tcol, seed=40):
    p = s.p
    n = fbm(p * 16, seed, 3); n3 = fbm(p * 70, seed + 1, 3)
    bc = bright(mix(C(base), C(dark), smooth(.38, .66, n)), .8 + .4 * n3)
    bc = mix(bc, C('2b2118'), smooth(.45, .9, s.G) * .6)
    bc = mix(bc, C('b39a74'), s.R * .5)
    f1, _, _ = worley(p * 95, seed + 2)
    rough = .42 + (n3 - .5) * .25
    bc, rough, dm = dust(s, bc, rough, '8f7a58', .65, seed + 5)
    return bc, -(1 - smooth(.1, .4, f1)) * .0016 + (n3 - .5) * .0022, rough, 1 - .6 * s.G, C(tcol) * (.5 + n)[..., None] * .55

def wl_claw(s):
    n = fbm(s.p * 30, 50, 3)
    return bright(C('3a2314') + 0 * s.p, .8 + .5 * n), (n - .5) * .001, .28 + 0 * n, 1 - .5 * s.G, C('6a3410') * (.5 * n)[..., None]

def wl_hair(s):
    n = fbm(s.p * 40, 55, 2)
    return bright(mix(C('a08a68'), C('5e4c38'), n), .9 + .3 * n), 0 * n, .5 + 0 * n, .8 + 0 * n, C('9a6a38') * (.55 + 0 * n)[..., None]

def wl_eye(s):
    n = fbm(s.p * 60, 60, 2)
    bc = mix(C('0c0b0c'), C('2a1a12'), smooth(.5, .75, n))
    return bc, (vnoise(s.p * 220, 61) - .5) * .0005, .09 + .12 * smooth(.55, .75, n) + 0 * n, 1 - .5 * s.G, bc * 0

def wl_face(s):
    bc, h, r, ao, t = wl_shell(s)
    return mix(bc, C('6e6252'), .35 + 0 * s.G), h, r, ao, t

# ---------------------------------------------------------------- beetle
def chitin(s, hi, lo, seed, punct=30.0, depth=.0045, gloss=.30, dustam=.9):
    p = s.p
    n1 = fbm(p * 1.3, seed, 4); n2 = fbm(p * 5, seed + 1, 3); n3 = fbm(p * 22, seed + 2, 3)
    bc = mix(C(hi), C(lo), smooth(.38, .64, n1) * .85 + (n2 - .5) * .8)
    bc = bright(bc, .84 + .32 * n3)
    f1, _, cid = worley(p * punct, seed + 3, 1.0)
    pit = (1 - smooth(.12, .34 + .12 * n2, f1)) * (cid > .12)
    f1b, _, _ = worley(p * punct * 3.1, seed + 4, 1.0)
    fine = 1 - smooth(.15, .45, f1b)
    bc = bright(bc, 1 - .42 * pit - .1 * fine)
    scr = scratches(p, seed + 5)
    bc = mix(bc, C('a4805e'), scr * .6)
    bc = mix(bc, C('6e2e18'), s.R * .55)
    rough = gloss + (n2 - .5) * .2 + pit * .2 + scr * .25 + smooth(.55, .8, fbm(p * 2.7, seed + 6, 3)) * .16
    bc, rough, dm = dust(s, bc, rough, 'a38a64', dustam, seed + 7)
    h = -pit * depth - fine * depth * .25 + (n3 - .5) * depth * .45 - scr * .0015 + dm * .003 + (fbm(p * 9, seed + 8) - .5) * .008
    return bc, h, rough, 1 - .72 * s.G, C('3a1006') * (s.R * .5)[..., None]

def sb_elytron(s):
    bc, h, rough, ao, t = chitin(s, '4d1e10', '24100b', 100, 24, .0055, .27)
    u, v = s.field('u'), s.field('v')
    # suture and margin darken to black; faint lengthwise striae
    dark = np.maximum(np.exp(-(v / .05) ** 2), smooth(.86, .98, v))
    bc = mix(bc, C('140a08'), dark * .8)
    stria = np.exp(-((np.abs(((v + (fbm(s.p * 3, 101) - .5) * .05) * 6.0) % 1 - .5)) / .09) ** 2) * smooth(.02, .1, v) * (1 - smooth(.7, .85, v))
    bc = bright(bc, 1 - .16 * stria)
    h = h - stria * .0035
    bloom = smooth(.58, .8, fbm(s.p * 1.9, 102, 4)) * .3
    bc = mix(bc, C('7a6450'), bloom * .5)
    rough = rough + bloom * .25
    return bc, h, rough, ao, t

def sb_black(s):
    bc, h, rough, ao, t = chitin(s, '2e150f', '150c0a', 120, 32, .0050, .31)
    return bc, h, rough, ao, t

def sb_mand(s):
    bc, h, rough, ao, t = chitin(s, '5a200f', '30120b', 140, 45, .0022, .22, .6)
    tip = s.field('tip')
    bc = mix(bc, C('150a07'), tip * .9)
    p = s.p
    ridge = vnoise(p * (7, 55, 55), 141)
    h = h + (ridge - .5) * .003 * (1 - tip)
    return bc, h, rough, ao, C('4a1406') * (.35 * (1 - tip) * s.R)[..., None]

def sb_under(s):
    bc, h, rough, ao, t = chitin(s, '33180f', '1a0e0a', 160, 34, .004, .42, 1.2)
    f1, _, cid = worley(s.p * 40, 161)
    fuzz = smooth(.45, .7, fbm(s.p * 2.5, 162)) * (1 - smooth(.15, .4, f1)) * (cid > .4)
    bc = mix(bc, C('9a7234'), fuzz)
    return bc, h + fuzz * .002, rough + fuzz * .3, ao, t

def sb_abdtop(s):
    p = s.p
    n = fbm(p * 4, 170, 4); n3 = fbm(p * 28, 171)
    bc = bright(mix(C('3c2316'), C('1d120d'), smooth(.4, .65, n)), .8 + .4 * n3)
    f1, f2, _ = worley(p * 26, 172)
    creases = 1 - smooth(.02, .12, f2 - f1)
    bc, rough, dm = dust(s, bc, .5 + (n - .5) * .2, '9a825e', .6, 173)
    return bc, -creases * .004 + (n3 - .5) * .003, rough, 1 - .7 * s.G, C('4a2008') * .5 * np.ones_like(bc)

def sb_leg(s):
    bc, h, rough, ao, t = chitin(s, '34150d', '190c09', 180, 48, .003, .29, .8)
    return bc, h, rough, ao, t

def sb_hair(s):
    n = fbm(s.p * 30, 190, 2)
    return bright(mix(C('c08a36'), C('7a4a1c'), n), .9 + .25 * n), 0 * n, .48 + 0 * n, .8 + 0 * n, C('c07820') * (.6 + 0 * n)[..., None]

def sb_spine(s):
    n = fbm(s.p * 20, 195, 3)
    return bright(C('240e08') + 0 * s.p, .7 + .7 * n), (n - .5) * .001, .25 + 0 * n, 1 - .4 * s.G, C('3a1004') * (.3 * n)[..., None]

def sb_eye(s):
    f1, f2, _ = worley(s.p * 55, 200, .2)
    facet = smooth(.02, .16, f2 - f1)
    bc = mix(C('0a0807'), C('1c100a'), facet)
    return bc, facet * .0025, .1 + .15 * (1 - facet), 1 - .5 * s.G, bc * 0

def sb_club(s):
    p = s.p
    n = fbm(p * 30, 205, 3); n3 = fbm(p * 90, 206)
    bc = bright(mix(C('5e4128'), C('33231a'), n), .75 + .5 * n3)
    return bc, (n3 - .5) * .004, .65 + (n - .5) * .2, 1 - .7 * s.G, C('6a3810') * (.45 * n)[..., None]

def wing(s):
    u, v = s.field('u'), s.field('v')
    p = s.p
    n = fbm(p * 2.5, 210, 4); n3 = fbm(p * 18, 211)
    bc = mix(C('6e4a22'), C('3c2814'), smooth(.35, .7, n))
    vein = 0
    for v0, v1, w in ((.06, .03, .035), (.22, .14, .028), (.40, .36, .018), (.52, .62, .016), (.66, .84, .014), (.80, .97, .012)):
        c = v0 + (v1 - v0) * u + .025 * np.sin(u * 6 + v0 * 9)
        vein = np.maximum(vein, np.exp(-((v - c) / (w * (1.15 - .7 * u))) ** 2) * (1 - smooth(.75 + .2 * v0, .98, u)))
    for u0, a, b in ((.36, .05, .42), (.58, .2, .66), (.72, .06, .5)):
        vein = np.maximum(vein, np.exp(-((u - u0 - (v - .3) * .18) / .009) ** 2) * (v > a) * (v < b))
    bc = mix(bc, C('1c0f07'), vein)
    crease = np.exp(-((u - .66 - .1 * v) / .012) ** 2)
    f1, f2, _ = worley(p * 9, 212)
    wr = 1 - smooth(.02, .1, f2 - f1)
    h = vein * .012 + (n3 - .5) * .002 - crease * .006 - wr * .0025
    t = mix(C('b07a28'), C('2a1606'), vein)
    t = bright(t, .7 + .6 * n)
    return bright(bc, .85 + .3 * n3), h, .24 + (n - .5) * .15 + vein * .2, 1 - .5 * s.G, t

# ---------------------------------------------------------------- snail
def sn_shell(s):
    p = s.p
    th = s.field('th'); ph = s.field('ph')            # th = whorl angle (rad), ph = 0..1 round the whorl from the upper suture
    n1 = fbm(p * 1.1, 300, 4); n2 = fbm(p * 4.5, 301, 4); n3 = fbm(p * 21, 302, 3)
    arc = np.stack([th * 9.0, ph * 14.0, th * 0], -1)
    jag = (fbm(np.stack([th * 6, ph * 26, th * 0], -1), 303, 4) - .5) * 1.7
    bc = mix(C('b08a4c'), C('8a5e2e'), smooth(.36, .66, n1))
    bc = mix(bc, C('cfb47c'), smooth(.55, .75, fbm(p * 2.6, 304, 3)) * .6)
    # five spiral bands, each broken by pale zig-zag flames
    flame = smooth(.48, .64, fbm(np.stack([(th + jag * .35) * 15, ph * 3.0, th * 0], -1), 305, 3))
    blot = smooth(.52, .68, fbm(p * 3.4, 320, 4))
    band_all = 0
    for c, w, k in ((.10, .030, .75), (.22, .034, .9), (.385, .052, 1.0), (.565, .060, 1.0), (.73, .034, .85)):
        b = smooth(1.25, .8, np.abs(ph - c + jag * .028 + (fbm(arc, 306) - .5) * .012) / w) * k
        band_all = np.maximum(band_all, b)
    bc = mix(bc, mix(C('4a2712'), C('2c160b'), n2), band_all * (1 - flame * .85))
    bc = mix(bc, mix(C('5a3618'), C('3a2210'), n3), blot * (1 - flame) * .6)
    fleck, _, fid = worley(np.stack([th * 30, ph * 30, th * 0], -1) + jag[..., None] * 2, 321)
    bc = mix(bc, C('d8c08a'), (fid > .6) * (1 - smooth(.2, .55, fleck)) * .65)
    speck = specks(p, 8.5, 307, .35)
    bc = mix(bc, C('dcc793'), speck * .5)
    bc = mix(bc, C('e3d2a4'), flame * (1 - band_all) * .42)
    # growth lines: thin uneven ribs running across the whorl
    g = th * 34 + jag * 5 + fbm(np.stack([th * 3.2, ph * 3, th * 0], -1), 308) * 7
    rib = np.abs(np.sin(g)) ** .35
    major = np.exp(-((np.sin(th * 3.7 + fbm(np.stack([th * 2, ph * 2, th * 0], -1), 309) * 5)) / .05) ** 2)
    bc = bright(bc, .84 + .22 * rib - .09 * major)
    bc = bright(bc, .85 + .3 * n3)
    f1, f2, _ = worley(p * 12, 310)
    wrinkle = 1 - smooth(.02, .1, f2 - f1)
    lipm = s.field('lipm')
    bc = mix(bc, mix(C('e5d9bc'), C('b9a27c'), n2), lipm)
    worn = smooth(.50, .72, fbm(p * 2.0, 311, 4)) * smooth(17.0, 9.0, th) + smooth(10.0, 4.0, th) * .8
    worn = np.clip(worn + specks(p, 4.0, 312, .12) * smooth(20, 14, th), 0, 1)
    bc = mix(bc, mix(C('a59f90'), C('6f675a'), n3), worn * .85)
    moss = s.field('moss')
    mm = np.clip(moss * smooth(.35, .7, fbm(p * 6, 313, 4)) * 1.8, 0, 1)
    bc = mix(bc, mix(C('3c4a14'), C('6d7a24'), fbm(p * 40, 314)), mm)
    scr = scratches(p, 315)
    bc = mix(bc, C('e6dcc0'), scr * .45)
    rough = .26 + (n2 - .5) * .16 + worn * .45 + mm * .55 + scr * .2 + wrinkle * .05
    bc, rough, dm = dust(s, bc, rough, '8c7654', .7, 316)
    h = rib * .006 - major * .012 + (n3 - .5) * .004 - wrinkle * .002 - worn * specks(p, 14, 317, .5) * .006 + mm * fbm(p * 30, 318) * .02 + (n2 - .5) * .01 - scr * .0015
    t = bright(C('b06a22') + 0 * p, (1 - band_all * .7) * (.16 + .5 * lipm) * (1 - worn * .7) * (1 - mm))
    return bc, h, rough, 1 - .7 * s.G, t

def sn_shell_in(s):
    p = s.p
    n = fbm(p * 3, 320, 3); th = s.field('th')
    bc = mix(C('b5a590'), C('7c6754'), smooth(.4, .65, n))
    return bc, np.sin(th * 30) * .0015, .16 + 0 * n, 1 - .75 * s.G, C('a86a30') * (.3 + 0 * n)[..., None]

def sn_skin(s, stalk=False):
    p = s.p
    warp = np.stack([fbm(p * 3, 330 + k, 2) - .5 for k in range(3)], -1)
    n1 = fbm(p * 1.4, 333, 4); n2 = fbm(p * 7, 334, 3); n3 = fbm(p * 30, 335, 3)
    bc = mix(C('8a775a'), C('5a4a38'), smooth(.38, .64, n1))
    bc = mix(bc, C('a8946c'), smooth(.55, .75, fbm(p * 2.8, 336, 3)) * .6)
    tub = s.field('bump'); groove = s.field('groove')
    bc = mix(bc, C('b5a47e'), tub * .45)
    bc = mix(bc, C('33281f'), groove * .75)
    spot = specks(p, 13, 337, .3)
    bc = mix(bc, C('2e2218'), spot * .6)
    bc = mix(bc, C('e8ddb8'), specks(p, 30, 338, .12) * .55)
    edge = s.field('edge')
    bc = mix(bc, mix(C('b9a57c'), C('99805a'), n2), edge * .8)
    bc = bright(bc, .84 + .32 * n3)
    f1, f2, _ = worley(p * 24 + warp * 2.5, 339)
    fine = smooth(0, .2, f2 - f1)
    bc = bright(bc, .9 + .1 * fine)
    mucus = smooth(.45, .7, fbm(p * 2.1, 340, 3))
    rough = .24 + (n2 - .5) * .14 - mucus * .12 + groove * .04
    bc, rough, dm = dust(s, bc, rough, '6e5a40', .35 * smooth(.9, .2, p[..., 2]), 341)
    h = fine * .006 + (n3 - .5) * .0035 + (n2 - .5) * .004
    t = bright(C('a8743c') + 0 * p, .30 + .25 * n1 + edge * .3 - spot * .2 - groove * .12)
    return bc, h, rough, 1 - .6 * s.G, np.clip(t, 0, 1)

def sn_stalk(s):
    bc, h, rough, ao, t = sn_skin(s)
    tip = s.field('tip')
    bc = mix(bc, C('4a3a2a'), tip * .5)
    return bc, h * .5, rough - .04, ao, np.clip(t * 1.25, 0, 1)

def sn_eye(s):
    n = fbm(s.p * 30, 350)
    return C('0a0806') + 0 * s.p, 0 * n, .06 + 0 * n, 1 - .3 * s.G, C('120a04') * np.ones_like(s.p)

PAINT = {k: v for k, v in globals().items() if k.startswith(('wl_', 'sb_', 'sn_'))}
PAINT.pop('wl_limb')
PAINT.update(wing=wing,
             wl_leg=lambda s: wl_limb(s, '7d7263', '4c443c', '9a6a40'),
             wl_ant=lambda s: wl_limb(s, '57514a', '2f2b29', '6a4428', 45),
             wl_uro=lambda s: wl_limb(s, '77685a', '453b34', 'a06030', 47))

def paint_atlas(slot, d, metas):
    bc = np.zeros((N, N, 3), np.float32); t = np.zeros((N, N, 3), np.float32)
    nm = np.zeros((N, N, 3), np.float32); orm = np.zeros((N, N, 3), np.float32)
    done = np.zeros((N, N), bool)
    for m in metas:
        s = S(d, m)
        col, h, rough, ao, tr = PAINT[s.kind](s)
        x, y, w, hh, _ = s.rect
        gx = np.gradient(h, axis=1) / np.maximum(s.sx, .0015)
        gy = np.gradient(h, axis=0) / np.maximum(s.sy, .0015)
        n = np.stack([-np.clip(gx, -1.5, 1.5), np.clip(gy, -1.5, 1.5), np.ones_like(gx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        sl = (slice(N - y - hh, N - y), slice(x, x + w))
        bc[sl] = np.clip(col, 0, 1)[::-1]; t[sl] = np.clip(tr, 0, 1)[::-1]
        nm[sl] = (n * .5 + .5)[::-1]
        orm[sl] = np.stack([np.clip(ao, 0, 1), np.clip(rough, .04, 1), np.zeros_like(ao)], -1)[::-1]
        done[sl] = True
    idx = distance_transform_edt(~done, return_distances=False, return_indices=True)
    for suf, img in (('BC', bc), ('N', nm), ('ORM', orm), ('T', t)):
        img = img[idx[0], idx[1]]
        Image.fromarray((img * 255 + .5).astype(np.uint8), 'RGB').save(f'{OUT}/{slot}_{suf}.png', compress_level=4)
    print(f'wrote {slot} ({len(metas)} regions, {done.mean() * 100:.0f}% used)', flush=True)

if __name__ == '__main__':
    for animal in (sys.argv[1:] or ['woodlouse', 'beetle', 'snail']):
        d = np.load(f'{SCRATCH}/{animal}.npz')
        metas = json.loads(str(d['meta']))
        for slot in sorted({m['slot'] for m in metas}):
            paint_atlas(slot, d, [m for m in metas if m['slot'] == slot])
