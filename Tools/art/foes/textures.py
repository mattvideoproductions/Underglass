"""Paint the foes atlases:  python Tools/art/foes/textures.py [slot ...]   (after build.py)"""
import os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'life'))
import numpy as np
import textures as T0
from textures import C, mix, bright, specks, dust, smooth, vnoise, fbm, worley
T0.OUT = f'{T0.ROOT}/Art/Export/foes/tex'; T0.SCRATCH = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/foes')

def out(bc, rough, t=None, h=None, metal=0.0):
    return dict(bc=bc, rough=rough, t=np.zeros(bc.shape) if t is None else t, h=np.zeros(bc.shape[:2]) if h is None else h, metal=metal)
def flat(s, c): return np.broadcast_to(C(c), s.shape + (3,)).copy()

# ---------------------------------------------------------------- jumping spider: black velvet, rust saddle, cream face
def p_body(s):
    k = s.kind; p = s.p; x, y, z = p[..., 0], p[..., 1], p[..., 2]
    n = fbm(p * 5, 201, 3); n2 = fbm(p * 19, 202, 3); n3 = fbm(p * 70, 203, 3)
    if k in ('eye', 'glass'):
        return out(flat(s, '050403'), np.full(s.shape, .03))
    if k == 'socket':
        return out(bright(flat(s, '0c0806'), .7 + .6 * n2), np.full(s.shape, .4), None, .004 * n3)
    if k == 'fang':
        return out(mix(C('3c1204'), C('0c0302'), smooth(.26, .16, z)), np.full(s.shape, .12), None, .001 * n3)
    if k == 'claw': return out(flat(s, '140a06'), np.full(s.shape, .2))
    if k == 'chel':          # the iridescent jaws: green to blue to violet with the curve of the surface
        a = fbm(p * 4.0, 204, 3) + (z - .45) * .9
        bc = mix(C('0f9a58'), C('1878b8'), smooth(.35, .6, a)); bc = mix(bc, C('6a3aa8'), smooth(.62, .82, a))
        f1, f2, cid = worley(p * 55, 205)
        bc = bright(bc, .72 + .5 * cid)
        return out(bc, np.clip(.2 + .12 * (n3 - .5), .08, 1), T(bc, .3), .0022 * (1 - f1) + .001 * n3, .85)
    if k == 'ceph':
        bc = mix(C('1b120d'), C('33231a'), smooth(.35, .65, n))
        band = np.exp(-((z - .80) / .07) ** 2) * smooth(.62, .48, x)                      # pale skirt round the flanks
        bc = mix(bc, C('cfbfa0'), band * smooth(.3, .6, n2) * .9)
        bc = mix(bc, C('b4571c'), np.exp(-(((x + .02) / .22) ** 2 + (y / .2) ** 2)) * smooth(1.05, 1.22, z))
    elif k == 'abd':
        top = smooth(.92, 1.12, z)
        bc = mix(C('b85a1c'), C('d98a30'), smooth(.34, .66, n))
        bc = mix(bc, C('160e0a'), (1 - smooth(.20, .34, np.abs(y) + (n2 - .5) * .14)) * top)                    # black saddle
        bc = mix(bc, C('160e0a'), (1 - top) * smooth(.3, .6, n2) * .8)
        spot = 0
        for cx, cy, rr in ((-.86, 0, .14), (-1.22, .15, .08), (-1.22, -.15, .08), (-1.46, .07, .05), (-1.46, -.07, .05)):
            spot = np.maximum(spot, 1 - smooth(.75, 1.15, np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / rr + (n3 - .5) * 1.1))
        spot = np.maximum(spot, np.exp(-((x + .58 + .5 * y ** 2) / .06) ** 2) * smooth(.95, 1.1, z))           # white collar
        bc = mix(bc, C('f2e8d2'), spot)
        bc = mix(bc, C('6a4a34'), (1 - smooth(.5, .72, z)) * .7)
    elif k == 'palp':
        bc = mix(C('e8dcc0'), C('fbf5e4'), n2); bc = mix(bc, C('3a2416'), smooth(.3, .1, np.abs(p[..., 0])) * .5)
    else:                                       # legs
        a = s.field('along')
        bc = mix(C('2a1a10'), C('4a2e1a'), smooth(.36, .64, n))
        ring = np.maximum(1 - smooth(.10, .18, a + (n2 - .5) * .16), smooth(.80, .9, a + (n2 - .5) * .16))
        bc = mix(bc, C('cdb894'), ring * .9)
        bc = mix(bc, C('a85a20'), np.exp(-((a - .45) / .12) ** 2) * .5)
    bc = bright(bc, .8 + .4 * n3)
    rough = np.clip(.62 + .3 * (n3 - .5), .25, 1)
    bc, rough = dust(s, bc, rough, 'b8a478', .14)
    return out(bc, rough, T(bc, .5), .004 * n3 + .0025 * vnoise(p * 55, 206))

def T(bc, k): return np.clip(bc * np.array((1.25, .85, .55)) * k * 1.4, 0, 1)

FUR = dict(ceph_hair=('150e0a', '6a503a'), brow_hair=('d8c8a8', 'fff8e8'), stache_hair=('e8d8b8', 'fffaf0'), long_hair=('50341c', 'f4e4c4'),
           palp_hair=('e4d8bc', 'fffcf2'), pad_hair=('101018', '303448'), cent_hair=('5a3a14', 'e8c070'))

def p_fur(s):
    k = s.kind; p = s.p; q = s.field('s')
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    n = fbm(p * 9, 211, 3)
    if k in FUR:
        a, b = FUR[k]; bc = mix(C(a), C(b), q) * np.ones(s.shape + (3,))
    elif k == 'abd_hair':          # the fur carries the pattern of the skin under it
        base = p_body(_as(s, 'abd'))['bc']
        bc = mix(base * .9, np.clip(base * 1.5 + .06, 0, 1), q)
    elif k == 'leg_hair':
        a = s.field('along')
        ring = np.maximum(1 - smooth(.10, .2, a), smooth(.78, .9, a))
        bc = mix(C('22150c'), C('e6d4b0'), np.clip(ring + smooth(.72, .9, n) * .6, 0, 1))
        bc = mix(bc, np.clip(bc * 1.6 + .08, 0, 1), q * .7)
    else:                          # dome_hair: soft mode, honey and chocolate stripes
        stripe = smooth(-.25, .25, np.sin(x * 6.0 + (n - .5) * 2.0))
        bc = mix(C('3a2012'), C('e8a83c'), stripe)
        bc = mix(bc, C('fff0d0'), smooth(.25, .75, x) * .8)
        bc = mix(bc * .85, np.clip(bc * 1.4 + .07, 0, 1), q)
    return out(bc, np.full(s.shape, .5), np.clip(bc * np.array((1.2, .9, .65)) * .9, 0, 1))

def _as(s, kind):
    class V: pass
    v = V(); v.__dict__.update(s.__dict__); v.kind = kind; v.field = s.field
    v.G = s.G; return v

# ---------------------------------------------------------------- centipede: wet-looking chestnut plates, honey legs
def p_cent(s):
    k = s.kind; p = s.p; x, y, z = p[..., 0], p[..., 1], p[..., 2]
    n = fbm(p * 3.5, 221, 3); n2 = fbm(p * 13, 222, 3); n3 = fbm(p * 48, 223, 3)
    pits = 1 - smooth(.08, .28, worley(p * 17, 224)[0])
    if k == 'hole': return out(bright(flat(s, '040302'), .6 + .8 * n2), np.full(s.shape, .95))
    if k == 'chip':
        f1, f2, cid = worley(p * 5, 225)
        bc = mix(C('6e5c48'), C('a08c70'), smooth(.3, .7, n)); bc = bright(bc, .65 + .5 * n2 + .2 * cid)
        bc = mix(bc, C('3a4a1c'), smooth(.6, .75, fbm(p * 2, 226, 3)) * .7)
        return out(bc, np.full(s.shape, .92), None, .03 * n2 + .012 * n3 - .02 * (1 - smooth(0, .12, f2 - f1)))
    if k == 'ocellus': return out(flat(s, '080404'), np.full(s.shape, .06))
    metal = 0.0
    if k == 'cent_hair': return out(mix(C('5a3a14'), C('e8c070'), s.field('s')) * np.ones(s.shape + (3,)), np.full(s.shape, .4))
    if k in ('tergite', 'shield'):
        bc = mix(C('5a1c06'), C('9a3c0a'), smooth(.34, .66, n))
        bc = mix(bc, C('2a0c04'), smooth(.55, .9, np.abs(y)) * .6)
        bc = mix(bc, C('1c0803'), np.exp(-((x + .60) / .14) ** 2) * .85 if k == 'tergite' else smooth(.3, .9, x) * .35)   # dark rear rim
        bc = mix(bc, C('c87018'), np.exp(-(y / .12) ** 2) * .35)
        rough = np.clip(.2 + .25 * smooth(.55, .8, n2) + .2 * pits, .08, 1)
    elif k == 'pleura':
        bc = mix(C('8a6a44'), C('b89868'), n2); rough = np.full(s.shape, .5)
    elif k == 'belly':
        bc = mix(C('a86818'), C('d09838'), n); rough = np.full(s.shape, .35)
    elif k in ('fangc', 'maxil'):
        a = smooth(.55, .25, np.abs(y)) if k == 'fangc' else 0
        bc = mix(mix(C('8a2c06'), C('b0500c'), n), C('0c0402'), a); rough = np.full(s.shape, .14)
    elif k == 'antenna':
        a = s.field('along'); bc = mix(C('9a4808'), C('e0a030'), smooth(.2, .9, a) + (n2 - .5) * .3); rough = np.full(s.shape, .25)
    else:                                              # legs: amber with darker joints and black claws
        a = s.field('along')
        bc = mix(C('c47410'), C('e8a428'), smooth(.34, .66, n))
        bc = mix(bc, C('582004'), np.clip(np.exp(-((a - .25) / .07) ** 2) + np.exp(-((a - .56) / .07) ** 2) + np.exp(-((a - .84) / .06) ** 2), 0, 1) * .8)
        if k.endswith('claw'): bc = flat(s, '100602')
        if k.endswith(('spine', 'hair')): bc = flat(s, '5a3008')
        rough = np.clip(.24 + .3 * (n3 - .5), .1, 1)
    bc = bright(bc, .84 + .3 * n3)
    bc, rough = dust(s, bc, rough, 'a89068', .2)
    return out(bc, rough, np.clip(bc * np.array((1.3, .8, .4)), 0, 1), .007 * pits * -1 + .004 * n3 + .002 * n2, metal)

PAINT = {'foes_spider': p_body, 'foes_fur': p_fur, 'foes_cent': p_cent}

def atlas(slot, scratch_suffix=''):
    T0.atlas(slot, PAINT[slot])

if __name__ == '__main__':
    os.makedirs(T0.OUT, exist_ok=True)
    for slot in (sys.argv[1:] or list(PAINT)): atlas(slot)
