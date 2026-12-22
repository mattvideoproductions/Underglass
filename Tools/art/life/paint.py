"""Painters: kind -> colour, roughness, height (m), transmission. Positions are metres."""
import numpy as np
from textures import C, mix, bright, specks, dust, smooth, vnoise, fbm, worley

def out(bc, rough, t=None, h=None, metal=0.0):
    z = np.zeros(bc.shape)
    return dict(bc=bc, rough=rough, t=z if t is None else t, h=np.zeros(bc.shape[:2]) if h is None else h, metal=metal)

def flat(s, c): return np.broadcast_to(C(c), s.shape + (3,)).copy()

def T(bc, col, k=1.0):
    return np.broadcast_to(C(col), bc.shape) * np.asarray(k)[..., None] if np.ndim(k) else np.broadcast_to(C(col) * k, bc.shape).copy()

def tmix(a, b, m): return mix(a, b, m)

def leaf(s, c1, c2, vein, tc, rough, nveins=6.0, top=True, edge=None, age=None, veinw=1.0, gloss=0.0, seed=3):
    p = s.p; u = np.abs(s.field('u')); t = s.field('t')
    n1 = fbm(p * 2.4, seed, 3); n2 = fbm(p * 9, seed + 1, 3); n3 = fbm(p * 34, seed + 2, 2)
    bc = mix(C(c1), C(c2), smooth(.3, .7, n1))
    vp = (t - .42 * u) * nveins
    dv = np.abs(vp - np.round(vp)) / nveins
    lat = np.exp(-(dv / (.008 * veinw * (1.15 - u))) ** 2) * smooth(.03, .12, u) * (1 - smooth(.8, 1, u))
    mid = np.exp(-(u / (.045 * veinw * (1.05 - t * .8))) ** 2)
    f1, f2, cid = worley(p * 15, seed + 3)
    net = np.exp(-((f2 - f1) / .07) ** 2)
    v = np.clip(mid + lat * .8 + net * .25, 0, 1)
    bc = mix(bc, C(vein), v * (.55 if top else .75))
    bc = bright(bc, .86 + .24 * n2 + .1 * (cid - .5) + .06 * (n3 - .5))
    spot = smooth(.73, .82, fbm(p * 4.2, seed + 4, 3))
    bc = mix(bc, C('8c7a1e'), spot * .45)
    hole = specks(p, 6, seed + 5, .08, (.1, .22))
    bc = mix(bc, C('5a3a12'), hole * .85)
    if edge is not None:
        e = smooth(.82, 1.0, u + t * .12 + (n2 - .5) * .35) * smooth(.45, .75, fbm(p * 1.7, seed + 6, 2))
        bc = mix(bc, C(edge), e)
    h = -.006 * (mid + lat) * (1 if top else -1.3) + .004 * (cid - .5) * .6 + .0025 * n3 - .002 * net * (1 if top else -1)
    r = np.clip(rough + .18 * (n2 - .5) - gloss * smooth(.55, .8, n1) + .25 * hole, 0, 1)
    tr = mix(C(tc), C(tc) * .45, v)
    tr = bright(tr, np.clip(.8 + .4 * n1, 0, 1.2)) * (1 - .8 * hole[..., None])
    bc, r = dust(s, bc, r, 'a8946c', .35)
    return out(bc, r, tr * .85, h)

def stemlike(s, c1, c2, tc, rough, streak=30.0, red=None, seed=8, tk=.45):
    p = s.p
    n = fbm(p * np.array((streak, streak, 2.0)), seed, 3); m = fbm(p * 3, seed + 1, 3)
    bc = mix(C(c1), C(c2), smooth(.35, .68, m))
    bc = bright(bc, .78 + .44 * n)
    if red is not None:
        bc = mix(bc, C(red), smooth(.45, .72, fbm(p * 1.4, seed + 2, 3)) * .8)
    dots = specks(p, 45, seed + 3, .12, (.12, .25))
    bc = mix(bc, C('4a2c14'), dots * .7)
    r = np.clip(rough + .2 * (n - .5), 0, 1)
    bc, r = dust(s, bc, r, 'a8946c', .4)
    return out(bc, r, T(bc, tc, tk), .004 * n + .002 * dots)

def hairlike(s, c1, c2, tc, rough=.55, tk=.8):
    q = s.field('s')
    bc = mix(C(c1), C(c2), q) * np.ones(s.shape + (3,))
    return out(bc, np.full(s.shape, rough), T(bc, tc, tk))

# ------------------------------------------------ dandelion
def p_dandelion(s):
    k = s.kind; p = s.p
    if k == 'stem': return stemlike(s, '7c8638', '98964e', 'a8b848', .55, red='8a5a34')
    if k == 'hollow': return stemlike(s, 'b8b984', 'd0cda0', 'c8d070', .7)
    if k == 'cut':
        n = fbm(p * 40, 2, 3)
        return out(bright(flat(s, '9c8a58'), .6 + .8 * n), np.full(s.shape, .85), None, .01 * n)
    if k == 'hair': return hairlike(s, 'b8b49a', 'e8e4d4', 'd8d8b0', .6)
    if k == 'pappus': return hairlike(s, 'd4ccb8', 'fbf8ee', 'f4ecd4', .48, .85)
    if k == 'spinule': return hairlike(s, '8a6a38', 'c8a868', 'a08040', .55, .4)
    if k == 'achene':
        n = fbm(p * 90, 4, 3); q = smooth(.02, .3, p[..., 2])
        bc = mix(C('6e5a36'), C('a8925c'), smooth(.3, .7, fbm(p * 18, 5, 3)))
        bc = mix(bc, C('b09a62'), smooth(.26, .34, p[..., 2]))
        bc = bright(bc, .7 + .6 * n)
        return out(bc, np.clip(.5 + .3 * (n - .5), 0, 1), T(bc, 'b88830', .25), .005 * n + .002 * np.abs(np.sin(p[..., 2] * 260)))
    if k == 'beak': return stemlike(s, 'c4b684', 'e0d6b0', 'e8dca0', .45)
    if k == 'receptacle':
        pit = s.field('pit'); n = fbm(p * 26, 6, 3); n2 = fbm(p * 7, 7, 3)
        bc = mix(C('b9b177'), C('d6ca98'), smooth(.35, .65, n2))
        bc = mix(bc, C('8f8a48'), smooth(.55, .75, fbm(p * 4, 8, 3)) * .7)
        bc = mix(bc, C('6a4624'), smooth(.45, .9, pit) * .85)
        bc = mix(bc, C('e2d6b0'), np.exp(-((pit - .22) / .14) ** 2) * .5)
        bc = bright(bc, .82 + .36 * n)
        return out(bc, np.clip(.62 + .3 * (n - .5), 0, 1), T(bc, 'c8b860', .25), .008 * n - .006 * smooth(.4, 1, pit))
    if k == 'bract':
        r = leaf(s, '45661f', '687d2c', '8c9c4c', '98b838', .52, nveins=1.0, edge='7a4a1c', seed=21)
        tip = smooth(.72, .98, s.field('t') + (fbm(p * 8, 9) - .5) * .3)
        r['bc'] = mix(r['bc'], C('6e3c1c'), tip * .8)
        return r
    raise KeyError(k)

# ------------------------------------------------ mint, pods
def p_mint(s):
    k = s.kind; p = s.p
    if k == 'mleaf': return leaf(s, '2e601a', '50822a', '86a84c', 'a4cc28', .64, nveins=6.5, edge='6a5420', seed=31)
    if k == 'mback': return leaf(s, '648c42', '7fa055', 'b4c884', 'a4c838', .68, nveins=6.5, top=False, seed=31)
    if k in ('stem', 'petiole'): return stemlike(s, '4f6e28', '748234', '9cb438', .55, red='5e2a32')
    if k == 'node': return stemlike(s, '5c7a30', '86983c', '9cb438', .55, red='6c3a2c')
    if k == 'mhair': return hairlike(s, 'a8b88c', 'eef0e0', 'd8e4b0', .55)
    if k == 'sepal': return leaf(s, '527a26', '779434', 'a8bc62', 'a8c830', .55, nveins=3, seed=33)
    if k in ('pod', 'podin'):
        u = np.abs(s.field('u')); n = fbm(p * 16, 34, 3); g = fbm(p * np.array((40, 40, 4.0)), 35, 3)
        if k == 'pod':
            bc = mix(C('6c9430'), C('a4b84a'), smooth(.3, .7, fbm(p * 3, 36, 3)))
            bc = mix(bc, C('4a701c'), np.exp(-((np.cos(u * 1.5708 * 6) - 1) / .35) ** 2) * .5)
            bc = mix(bc, C('a85028'), smooth(.55, .8, fbm(p * 2.2, 37, 3)) * .6)
            bc = mix(bc, C('6a4a1c'), smooth(.93, 1.0, u) * .8)
        else:
            bc = mix(C('cdd08c'), C('e4e2b0'), g)
        bc = bright(bc, .82 + .36 * g)
        return out(bc, np.clip(.45 + .3 * (n - .5) + (.2 if k == 'podin' else 0), 0, 1), T(bc, 'b8cc44', .6), .004 * g + .003 * n)
    if k == 'seed':
        n = fbm(p * 45, 38, 3); f1, f2, cid = worley(p * 30, 39)
        bc = bright(mix(C('3a2210'), C('6e4420'), smooth(.35, .65, n)), .75 + .5 * cid)
        return out(bc, np.clip(.38 + .4 * (n - .5), 0, 1), T(bc, '804010', .15), .006 * smooth(0, .3, f2 - f1) + .003 * n)
    raise KeyError(k)

# ------------------------------------------------ strawberry
def p_strawberry(s):
    k = s.kind; p = s.p
    if k == 'berry':
        u = s.field('u'); flesh = s.field('flesh'); pit = s.field('pit'); un = s.field('unripe')
        n1 = fbm(p * 1.3, 41, 3); n2 = fbm(p * 8, 42, 3); n3 = fbm(p * 38, 43, 3)
        red = mix(C('a5060c'), C('d51c12'), smooth(.32, .66, n1))
        red = mix(red, C('6e0309'), smooth(.55, .85, fbm(p * 2.6, 44, 3)) * .55)
        shoulder = 1 - smooth(.02, .2, u + (n1 - .5) * .24)
        red = mix(red, C('e4a246'), shoulder * .85)
        red = mix(red, C('dfd990'), (1 - smooth(0, .07, u + (n2 - .5) * .12)) * .8)
        red = mix(red, C('7c0408'), smooth(.25, .9, pit) * .55)
        green = mix(C('a8b848'), C('cfd27c'), smooth(.35, .65, n1))
        green = mix(green, C('c85a2c'), smooth(.45, .75, fbm(p * 1.7, 45, 3)) * np.clip(1.4 - un, 0, 1))
        bc = mix(red, green, smooth(.15, .9, un))
        bc = bright(bc, .9 + .2 * n3)
        rough = np.clip(.2 + .16 * (n2 - .5) * 2 + .12 * pit + .15 * smooth(.6, .8, n1), .08, 1)
        h = .0035 * n3 + .002 * (vnoise(p * 70, 46) - .5)
        tr = mix(C('a81004'), C('6c0802'), pit * .5) * .55
        # bitten face: pale wet flesh, red rim, fibres running to the core
        d = s.field('depth')
        ang = np.arctan2(p[..., 1], p[..., 0])
        fib = fbm(np.stack([ang * 9, p[..., 2] * 2.0, np.zeros_like(ang)], -1) + (n2[..., None] * .7), 47, 3)
        cells = worley(p * 16, 48)[0]
        fc = mix(C('e0442e'), C('f6b49c'), smooth(.08, .55, d))
        fc = mix(fc, C('fbe2cc'), smooth(.5, .66, fib) * smooth(.1, .4, d))
        fc = mix(fc, C('c41c1a'), smooth(.55, .72, fbm(p * 3.5, 49, 3)) * .5)
        fc = bright(fc, .86 + .28 * cells)
        bc = mix(bc, fc, flesh)
        rough = np.where(flesh > .3, .1 + .12 * n3, rough)
        h = h * (1 - flesh) + flesh * (.012 * (1 - cells) + .006 * fib)
        tr = mix(tr, C('e05038') * .85, flesh)
        bc, rough = dust(s, bc, rough, 'b89870', .12)
        return out(bc, rough, tr, h)
    if k == 'achene':
        n = fbm(p * 60, 51, 3); un = s.field('unripe')
        bc = mix(C('b8901c'), C('8c6a14'), smooth(.3, .7, fbm(p * 5, 52, 2)))
        bc = mix(bc, C('7c1c10'), smooth(.62, .8, fbm(p * 2.2, 53, 2)) * .7)
        bc = mix(bc, C('c4c060'), smooth(.15, .9, un))
        return out(bright(bc, .75 + .5 * n), np.clip(.32 + .3 * (n - .5), 0, 1), T(bc, 'a06808', .3), .006 * n)
    if k == 'sleaf': return leaf(s, '1c4a14', '386a1e', '98b060', '8cbc1c', .46, nveins=7, edge='7a3c18', seed=61, veinw=1.2)
    if k == 'sback': return leaf(s, '5c8044', '7c9a58', 'bcca90', '9cc034', .72, nveins=7, top=False, seed=61, veinw=1.3)
    if k == 'sepal': return leaf(s, '3c6a1a', '5c8a28', '98b458', '9cc424', .55, nveins=3, edge='7a4418', seed=62)
    if k == 'sepalback': return leaf(s, '5c8234', '80a048', 'b4c480', 'a0c030', .68, nveins=3, top=False, seed=62)
    if k in ('sstem', 'node'): return stemlike(s, '5c7a24', '8a9638', 'a4bc34', .55, red='8a2c1c')
    if k == 'shair': return hairlike(s, 'b0b488', 'f0eedc', 'e0e4b0', .55)
    if k == 'petal':
        u = np.abs(s.field('u')); t = s.field('t'); n = fbm(p * 11, 63, 3); n2 = fbm(p * 3, 64, 3)
        fan = np.abs(np.sin(s.field('u') / (t * .7 + .3) * 13 + n * 2))
        bc = mix(C('f2efe4'), C('e2dfd4'), n)
        bc = mix(bc, C('e8c4c0'), smooth(.55, .8, n2) * .45)
        bc = mix(bc, C('c8ccb0'), np.exp(-fan / .12) * .45)
        bc = mix(bc, C('b8c870'), (1 - smooth(.05, .3, t)) * .8)
        bc = mix(bc, C('a87840'), smooth(.86, 1.0, t + u * .1 + (n2 - .5) * .4) * .7)
        bc = mix(bc, C('8a5c28'), specks(p, 9, 65, .06, (.1, .22)) * .8)
        return out(bc, np.clip(.5 + .2 * (n - .5), 0, 1), T(bc, 'fff4e0', .7), .003 * fan + .002 * n)
    if k == 'flowerheart':
        f1, f2, cid = worley(p * 24, 66)
        bc = bright(mix(C('b8a020'), C('e8c828'), cid), .8 + .4 * f1)
        return out(bc, np.full(s.shape, .6), T(bc, 'd8b820', .3), .012 * (1 - f1))
    if k == 'filament': return hairlike(s, 'c8c474', 'eadc78', 'e8d860', .5, .6)
    if k == 'anther':
        n = fbm(p * 90, 67, 2)
        return out(bright(flat(s, 'e0a814'), .6 + .8 * n), np.full(s.shape, .75), T(flat(s, 'e0a814'), 'e0a010', .4), .008 * n)
    if k == 'crown': return stemlike(s, '4a2e16', '7a5a30', '604020', .8, streak=12, tk=.1)
    if k == 'fibre': return hairlike(s, '7a5a34', 'c8b080', 'b08850', .7, .45)
    raise KeyError(k)

# ------------------------------------------------ sundew
def p_sundew(s):
    k = s.kind; p = s.p
    if k == 'petiole':
        r = stemlike(s, '7c8a28', '98963a', 'b0a030', .45, red='8c241c', seed=70)
        return r
    if k in ('pad', 'padback'):
        u = np.abs(s.field('u')); t = s.field('t'); n = fbm(p * 7, 71, 3)
        rim = smooth(.25, .8, np.maximum(u, t) + (n - .5) * .4)
        bc = mix(C('8a9c28'), C('9c1c14'), rim if k == 'pad' else rim * .55)
        bumps_ = specks(p, 22, 72, .45, (.14, .3))
        bc = mix(bc, C('c02418'), bumps_ * .7)
        bc = bright(bc, .8 + .4 * n)
        return out(bc, np.clip(.34 + .25 * (n - .5), .08, 1), T(bc, 'd86018', .65), .006 * bumps_ + .003 * n)
    if k == 'tent':
        q = s.field('s')
        bc = mix(C('9a8a28'), C('b01812'), smooth(.02, .4, q))
        n = fbm(p * 30, 73, 2)
        return out(bright(bc, .8 + .4 * n), np.full(s.shape, .28), T(bc, 'e02818', .75), .002 * n)
    if k == 'gland':
        n = fbm(p * 70, 74, 2)
        bc = bright(mix(C('8c0610'), C('cc1c18'), n), .9)
        return out(bc, np.full(s.shape, .18), T(bc, 'ff2010', .6), .004 * n)
    if k == 'drop':
        bc = flat(s, 'fdeeea')
        return out(bc, np.full(s.shape, .015), T(bc, 'ffd8d0', .9))
    if k == 'dead': 
        r = leaf(s, '4a2c12', '7a5428', '9a7a48', 'a86820', .75, nveins=2, seed=75)
        r['bc'] = mix(r['bc'], C('2c1a0c'), smooth(.5, .7, fbm(p * 5, 76, 3)) * .7)
        return r
    if k == 'bud': return stemlike(s, '6c7c24', 'a09838', 'c0a030', .5, red='a02c20', seed=77)
    if k == 'crown': return stemlike(s, '3c2410', '6a4a24', '503018', .8, streak=10, tk=.1)
    if k == 'fibre': return hairlike(s, '6a4422', 'b89060', 'a87040', .7, .4)
    raise KeyError(k)

# ------------------------------------------------ puffball, sporangia
def p_puffball(s):
    k = s.kind; p = s.p
    if k == 'puff':
        wart = s.field('wart'); inner = s.field('inner'); lip = s.field('lip')
        n1 = fbm(p * 1.5, 81, 3); n2 = fbm(p * 7, 82, 3); n3 = fbm(p * 28, 83, 3)
        bc = mix(C('e4dcc4'), C('cdbf9a'), smooth(.34, .66, n1))
        top = smooth(1.3, 2.4, p[..., 2] + (n1 - .5) * 1.4)
        bc = mix(bc, C('a88a5c'), top * .65)
        f1, f2, cid = worley(p * 9 + (n2[..., None] - .5), 84)
        crack = np.exp(-((f2 - f1) / .06) ** 2)
        bc = mix(bc, C('8c734c'), crack * smooth(.4, .7, n2) * .6)
        bc = mix(bc, C('7a5a34'), smooth(.55, 1.0, wart) * (.35 + .55 * top))
        bc = mix(bc, C('5c4224'), smooth(.25, .8, lip) * smooth(.4, .65, n2) * .9)
        bc = bright(bc, .85 + .3 * n3)
        bc = mix(bc, mix(C('5a4a18'), C('2c2008'), n3), inner)
        bc = mix(bc, C('5c4a30'), (1 - smooth(.04, .4, p[..., 2] + (n2 - .5) * .3)) * .8)
        r = np.clip(.72 + .25 * (n3 - .5) + .2 * inner, 0, 1)
        bc, r = dust(s, bc, r, '98825c', .45)
        return out(bc, r, T(bc, 'd8a860', .18) * (1 - .8 * inner[..., None]), .008 * n3 - .006 * crack + .004 * vnoise(p * 55, 85))
    if k == 'spine': return hairlike(s, 'b09a70', '5c4020', 'b08850', .75, .3)
    if k == 'mycelium': return hairlike(s, 'cbc3ac', 'f0ece0', 'e8e0c8', .7, .6)
    if k == 'sporangium':
        n = fbm(p * 60, 86, 3); f1 = worley(p * 45, 87)[0]
        bc = bright(mix(C('6e3408'), C('b06414'), smooth(.3, .7, fbm(p * 9, 88, 2))), .65 + .7 * n)
        return out(bc, np.full(s.shape, .42), T(bc, 'd07010', .35), .008 * (1 - f1))
    raise KeyError(k)

# ------------------------------------------------ ant
def p_ant(s):
    k = s.kind; p = s.p
    if k.endswith('hair') or k.endswith('spine'): return hairlike(s, '6a5034', 'e0caa0', 'c8a060', .35, .4)
    n = fbm(p * 30, 91, 3); n2 = fbm(p * 140, 92, 3); m = fbm(p * 9, 93, 3)
    bc = mix(C('1c120c'), C('46261a'), smooth(.36, .66, n))
    bc = bright(bc, .75 + .5 * n2)
    rough = np.clip(.26 + .42 * (m - .5) + .25 * (n2 - .5), .12, .8)
    f1, f2, cid = worley(p * 170, 94)
    h = -.0009 * np.clip(1 - f1 * 2, 0, 1) + .0005 * n2
    if k == 'thorax': bc = mix(bc, C('6e3418'), smooth(.45, .7, m) * .6)
    if k == 'gaster':
        band = (((p[..., 0] + .11) / -.036) % 1.0)
        bc = mix(C('120c0a'), C('2a1a12'), smooth(.3, .7, n))
        bc = mix(bc, C('7a5030'), smooth(.82, .97, band) * .7)
        rough = np.clip(.2 + .5 * (m - .5) + .2 * smooth(.82, 1, band), .1, .8)
        pub = smooth(.55, .75, fbm(p * np.array((60, 260, 260.0)), 95, 2))
        bc = mix(bc, C('8a7458'), pub * .25)
    if k in ('head',):
        h = h - .0008 * np.abs(np.sin(p[..., 1] * 900 + fbm(p * 60, 96) * 3))
    if k == 'jaw': bc = mix(C('5a2a10'), C('180a06'), smooth(.25, .275, p[..., 0]))
    if k == 'eye':
        bc = bright(flat(s, '0a0808'), .6 + .9 * cid); rough = np.full(s.shape, .12); h = .002 * np.clip(1 - f1 * 1.5, 0, 1)
    if k.startswith('ant_leg') or k == 'ant_antenna':
        bc = mix(C('3a1c0e'), C('703c1c'), smooth(.34, .68, n))
        bc = bright(bc, .75 + .5 * n2)
    bc, rough = dust(s, bc, rough, '9a8660', .4)
    return out(bc, rough, T(bc, 'a04810', .22), h)

# ------------------------------------------------ ladybird
SPOTS = [((.34, 0.0), .165, 1.0), ((.10, .50), .175, 1.0), ((-.46, .24), .185, 1.1), ((-.56, .60), .115, .9)]

def p_ladybird(s):
    k = s.kind; p = s.p
    if k.endswith('hair') or k.endswith('spine'): return hairlike(s, '3a3026', 'c8b890', 'a08858', .4, .3)
    n = fbm(p * 6, 101, 3); n2 = fbm(p * 26, 102, 3); n3 = fbm(p * 70, 103, 2)
    if k == 'elytron':
        ay = np.abs(p[..., 1])
        bc = mix(C('b8100a'), C('d8300e'), smooth(.35, .65, n))
        bc = mix(bc, C('8c0806'), smooth(.55, .8, fbm(p * 2.4, 104, 3)) * .6)
        front = np.exp(-(((p[..., 0] - .50) / .14) ** 2 + ((ay - .2) / .17) ** 2))
        bc = mix(bc, C('f0d8a8'), smooth(.25, .6, front))
        spot = 0
        for (cx, cy), rad, stretch in SPOTS:
            d = np.sqrt(((p[..., 0] - cx) / stretch) ** 2 + (ay - cy) ** 2) + (n2 - .5) * .035
            spot = np.maximum(spot, 1 - smooth(rad - .012, rad + .008, d))
        bc = mix(bc, C('080606'), spot)
        bc = mix(bc, C('200404'), np.exp(-(ay / .022) ** 2) * .8)
        bc = bright(bc, .9 + .2 * n3)
        scr = np.exp(-((vnoise(p * np.array((60, 5, 40.0)), 105) - .5) / .014) ** 2) * smooth(.62, .8, fbm(p * 3, 106))
        bc = mix(bc, C('f09070'), scr * .5)
        f1 = worley(p * 34, 11)[0]
        rough = np.clip(.09 + .2 * smooth(.5, .8, n) + .3 * scr + .1 * (n3 - .5), .05, 1)
        bc, rough = dust(s, bc, rough, 'b09868', .28, seed=107)
        return out(bc, rough, T(bc, 'a01800', .18) * (1 - spot)[..., None], -.0022 * np.clip(1 - f1 * 2.2, 0, 1) + .0004 * n3)
    if k == 'elytron_in':
        bc = bright(mix(C('5a2008'), C('8a4010'), n), .8 + .4 * n3)
        return out(bc, np.full(s.shape, .4), T(bc, 'a03000', .15), .002 * n3)
    if k in ('lbwing', 'lbvein'):
        bc = mix(C('5a4020'), C('9a7a48'), smooth(.3, .7, n))
        if k == 'lbvein': return out(bright(bc, .45), np.full(s.shape, .3), T(bc, '603810', .3))
        cr = np.exp(-((vnoise(p * np.array((14, 30, 4.0)), 108) - .5) / .03) ** 2)
        bc = mix(bc, C('3a2410'), cr * .5)
        return out(bc, np.full(s.shape, .14), T(bc, 'd8b878', .85), .0012 * cr + .0008 * n2)
    base = mix(C('0c0b0c'), C('221c1a'), smooth(.4, .7, n))
    base = bright(base, .7 + .6 * n2)
    rough = np.clip(.18 + .4 * (fbm(p * 9, 109) - .5) + .2 * (n3 - .5), .08, .8)
    pale = 0
    if k == 'pronotum':
        d = np.sqrt(((p[..., 0] - .72) / 1.0) ** 2 + ((np.abs(p[..., 1]) - .40) / .9) ** 2 + ((p[..., 2] - .7) / 1.6) ** 2) + (n2 - .5) * .06
        pale = 1 - smooth(.15, .18, d)
    if k == 'lbhead':
        d = np.sqrt((p[..., 0] - .93) ** 2 + (np.abs(p[..., 1]) - .11) ** 2 + (p[..., 2] - .65) ** 2) + (n2 - .5) * .03
        pale = 1 - smooth(.07, .085, d)
    base = mix(base, C('e8dcb4'), pale)
    if k == 'lbeye':
        cid = worley(p * 34, 18)[2]
        base = bright(flat(s, '100c0a'), .5 + 1.1 * cid); rough = np.full(s.shape, .1)
    if k.startswith('lb_leg'): rough = np.clip(.32 + .3 * (n3 - .5), .1, .8)
    if k in ('abdomen', 'sternite'):
        base = mix(base, C('3a1c10'), smooth(.5, .72, fbm(p * 4, 110)) * .5); rough = rough + .15
    base, rough = dust(s, base, rough, 'a89068', .45, seed=111)
    return out(base, rough, T(base, '401808', .25), .003 * n2 + .0015 * n3)

# ------------------------------------------------ spider
def p_spider(s):
    k = s.kind; p = s.p
    if k.endswith('spine'): return hairlike(s, '1c1008', 'a88050', 'a06830', .4, .35)
    if k.endswith('hair'): return hairlike(s, '8a6a44', 'ecdcb4', 'd8a860', .5, .7)
    n = fbm(p * 4.5, 121, 3); n2 = fbm(p * 17, 122, 3); n3 = fbm(p * 60, 123, 3)
    if k == 'spab':
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        bc = mix(C('8a521c'), C('b87c2c'), smooth(.36, .64, n))
        bc = mix(bc, C('5c3010'), smooth(.45, .72, fbm(p * 2.6, 124, 3)) * .8)
        top = smooth(.95, 1.25, z)
        half = .5 * np.clip(1 - ((x + .82) / .78) ** 2, 0, 1) * (1 + .22 * np.abs(np.sin(x * 13)))
        ay = np.abs(y) + (n2 - .5) * .1
        folium = (1 - smooth(half - .06, half, ay)) * top
        bc = mix(bc, C('38200e'), folium * .85)
        bc = mix(bc, C('e8d4a0'), np.exp(-((ay - half - .02) / .045) ** 2) * top * .7)
        cross = 0
        for cx, cy, rx, ry in ((-.34, 0, .11, .055), (-.55, 0, .085, .06), (-.72, 0, .13, .07), (-.92, 0, .06, .045), (-1.07, 0, .045, .035),
                               (-.55, .17, .045, .085), (-.55, -.17, .045, .085), (-.57, .31, .03, .045), (-.57, -.31, .03, .045), (-.19, 0, .05, .03)):
            d = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) + (n2 - .5) * .9
            cross = np.maximum(cross, 1 - smooth(.8, 1.15, d))
        bc = mix(bc, C('f4ead0'), cross * top)
        bc = mix(bc, C('6a3c18'), specks(p, 16, 125, .25, (.14, .3)) * .6)
        under = 1 - smooth(.55, .8, z)
        bc = mix(bc, C('2c1c10'), under * .8)
        bc = mix(bc, C('d8c080'), under * np.exp(-((np.abs(y) - .2) / .05) ** 2))
        bc = bright(bc, .8 + .4 * n3)
        rough = np.clip(.55 + .3 * (n3 - .5) - .2 * cross, .15, 1)
        bc, rough = dust(s, bc, rough, 'b8a070', .25)
        return out(bc, rough, T(bc, 'c86818', .4), .006 * n3 + .004 * vnoise(p * 45, 126))
    if k == 'speye':
        return out(flat(s, '060404'), np.full(s.shape, .05), T(flat(s, '000000'), '000000'))
    if k == 'spfang':
        bc = bright(mix(C('3a1004'), C('100402'), smooth(.45, .38, p[..., 2])), .85 + .3 * n3)
        return out(bc, np.full(s.shape, .14), T(bc, '802000', .25), .001 * n3)
    bc = mix(C('8c5a26'), C('b4843c'), smooth(.36, .64, n))
    bc = mix(bc, C('3a2010'), smooth(.5, .68, n2) * .6)
    rough = np.clip(.4 + .35 * (fbm(p * 7, 127) - .5) + .2 * (n3 - .5), .14, .9)
    if k == 'spceph':
        stripe = np.exp(-(p[..., 1] / .07) ** 2) + np.exp(-((np.abs(p[..., 1]) - .3) / .06) ** 2)
        bc = mix(bc, C('3c2210'), np.clip(stripe, 0, 1) * .75)
    if k == 'spchel': bc = mix(bc, C('42200c'), smooth(.75, .5, p[..., 2]) * .8); rough = rough * .7
    if k.startswith('sp_leg'):
        a = s.field('along')
        band = smooth(.5, .7, np.sin(a * np.pi * 4.6) * .5 + .5 + (n2 - .5) * .5)
        bc = mix(bc, C('2c180a'), band * .88)
        bc = mix(bc, C('e0c890'), np.exp(-((np.sin(a * np.pi * 4.6 + 1.9) - .9) / .2) ** 2) * .4)
    if k.endswith('claw'): bc = flat(s, '180a04') + 0; rough = np.full(s.shape, .18)
    bc = bright(bc, .78 + .44 * n3)
    bc, rough = dust(s, bc, rough, 'b8a070', .3)
    return out(bc, rough, T(bc, 'c86010', .42), .004 * n3 + .002 * vnoise(p * 90, 128))

# ------------------------------------------------ moth, chrysalis, shed skins
def scales(p, seed):
    f1, f2, cid = worley(p * np.array((70, 55, 40.0)), seed)
    return f1, cid

def p_moth(s):
    k = s.kind; p = s.p
    if k.startswith('fringe'):
        return hairlike(s, 'c8a878' if k.endswith('_h') else '7a6a54', 'f4ead0' if k.endswith('_h') else 'c4b496', 'e0c890', .7, .6)
    if k.startswith('fuzz'): return hairlike(s, 'b8601c' if k.endswith('_h') else '6c5c48', 'e8b060' if k.endswith('_h') else 'bcae90', 'c89050', .75, .5)
    if k == 'mfuzz': return hairlike(s, '54432f', 'd8c8a4', 'b89868', .75, .55)
    n = fbm(p * 4, 131, 3); n2 = fbm(p * 14, 132, 3); n3 = fbm(p * 55, 133, 3)
    f1, cid = scales(p, 134)
    if k.startswith(('fore', 'hind')):
        wu = s.field('wu'); wv = s.field('wv'); vein = s.field('vein')
        x, y = p[..., 0], np.abs(p[..., 1])
        rho = np.hypot(x - .06, y); ang = np.arctan2(y, -(x - .06))
        warp = (fbm(p * 3.3, 135, 3) - .5) * .42
        if k.startswith('fore'):
            bc = mix(C('6e6250'), C('a89a80'), smooth(.34, .68, n))
            bc = mix(bc, C('4a3c2c'), smooth(.46, .68, fbm(p * 2.2, 136, 3)) * .8)
            bc = mix(bc, C('c8bca0'), smooth(.6, .78, fbm(p * 3.1, 137, 3)) * .7)
            for r0, amp, wid, col, str_ in ((.55, .07, .020, '1c130b', .95), (.92, .10, .016, '1c130b', .9), (1.28, .09, .022, '241a10', .85), (1.52, .05, .012, 'd8ccae', .8), (1.58, .05, .012, '241a10', .9), (.32, .04, .018, '2c2014', .8)):
                z = np.abs(((ang * rho * 5.5) % 1.0) - .5) * 2 * amp
                d = rho - r0 - z - warp * .45
                bc = mix(bc, C(col), np.exp(-(d / wid) ** 2) * str_)
                bc = mix(bc, C('cfc2a4'), np.exp(-((d - wid * 2.2) / wid) ** 2) * .4)
            dk = np.sqrt(((rho - 1.08) / .10) ** 2 + ((ang - .95) / .14) ** 2) + warp
            bc = mix(bc, C('b0946c'), 1 - smooth(.7, 1.0, dk))
            bc = mix(bc, C('1c130b'), np.exp(-((dk - 1.0) / .2) ** 2) * .9)
            bc = mix(bc, C('24180e'), (1 - smooth(.6, 1.0, np.sqrt(((rho - .8) / .07) ** 2 + ((ang - .78) / .09) ** 2) + warp)) * .8)
            tc, tk = 'a07848', .3
        else:
            bc = mix(C('d8561a'), C('ee8a20'), smooth(.34, .68, n))
            bc = mix(bc, C('b8300e'), smooth(.55, .8, fbm(p * 2.6, 138, 3)) * .6)
            outer = rho + warp * .25
            blk = np.exp(-((outer - .98) / .13) ** 4) + np.exp(-((outer - .57 - .1 * np.sin(ang * 4)) / .065) ** 4)
            bc = mix(bc, C('140c08'), np.clip(blk, 0, 1))
            bc = mix(bc, C('6a4a30'), 1 - smooth(.12, .42, rho + warp * .3))
            bc = mix(bc, C('f0dcb0'), smooth(.93, .985, wv + warp * .1))
            tc, tk = 'ff8420', .75
        under = k.endswith('_under')
        if under: bc = mix(bc, C('d8c8a4'), .38)
        bc = bright(bc, .8 + .36 * cid + .12 * (n3 - .5))
        bc = mix(bc, bc * .6, vein * .55)
        worn = smooth(.66, .8, fbm(p * 3.7, 139, 3)) * smooth(.55, .9, wv)
        bc = mix(bc, C('b0a48c'), worn * .5)
        rough = np.clip(.62 - .2 * cid * (cid > .8) + .2 * (n3 - .5), .2, 1)
        h = .0022 * np.clip(1 - f1 * 1.6, 0, 1) + .001 * n3
        bc, rough = dust(s, bc, rough, 'b8a478', .15)
        tr = mix(C(tc), bc, .5) * tk
        tr = tr * (1 + .5 * worn[..., None]) * (1 - .4 * vein[..., None])
        return out(bc, rough, tr, h)
    if k in ('mthorax', 'mhead', 'mabdomen', 'mpalp'):
        bc = mix(C('5c4c38'), C('9c8a6a'), smooth(.34, .68, n2))
        bc = bright(mix(bc, C('2c2014'), smooth(.55, .75, n) * .6), .75 + .5 * cid)
        return out(bc, np.full(s.shape, .75), T(bc, 'a07040', .2), .004 * np.clip(1 - f1 * 1.6, 0, 1))
    if k == 'meye':
        c2 = worley(p * 55, 44)[2]
        bc = bright(mix(C('241408'), C('5a3c18'), n2), .6 + .8 * c2)
        return out(bc, np.full(s.shape, .1), T(bc, '603000', .2))
    if k == 'mtongue': return out(bright(flat(s, '7a4a1c'), .7 + .6 * n3), np.full(s.shape, .35), T(flat(s, 'a06020'), 'a06020', .4), .002 * n3)
    if k.startswith('mleg') or k in ('mantenna', 'mcomb'):
        if k.endswith(('hair', 'spine')) or k == 'mcomb': return hairlike(s, '5a4830', 'c8b48c', 'b89060', .6, .5)
        bc = bright(mix(C('4a3824'), C('b4a07c'), smooth(.45, .62, n2)), .8 + .4 * n3)
        return out(bc, np.full(s.shape, .55), T(bc, 'a07040', .2), .003 * n3)
    if k in ('pupa', 'pupa_in', 'cremaster'):
        seg = s.field('seg'); wc = s.field('wingc'); line = s.field('line')
        bc = mix(C('a85c14'), C('c88428'), smooth(.34, .68, n))
        bc = mix(bc, C('98902c'), wc * .65)
        bc = mix(bc, C('5c2806'), np.clip(seg * .8 + line * .6, 0, 1))
        bc = mix(bc, C('7a3c0c'), smooth(.55, .75, fbm(p * 3, 141, 3)) * .5)
        gold = specks(p, 7, 142, .12, (.1, .2)) * (1 - wc)
        bc = mix(bc, C('f0c850'), gold)
        dead = s.field('empty')
        bc = mix(bc, mix(C('b89058'), C('8c6430'), n2), dead * .8)
        bc = bright(bc, .85 + .3 * n3)
        if k == 'cremaster': bc = mix(C('2c1404'), C('5c2c08'), n2)
        rough = np.clip(.22 + .2 * (n2 - .5) + .2 * dead - .1 * gold, .08, 1)
        tr = mix(C('f0a030'), C('e8d850'), wc) * (1 - .55 * seg[..., None]) * (1 - .4 * line[..., None])
        tr = tr * (.8 + .4 * n2[..., None])
        if k == 'pupa_in': bc = mix(bc, C('d8b880'), .4); rough = rough + .25
        return out(bc, rough, tr * (.95 if k != 'cremaster' else .2), .0035 * n3 + .002 * np.abs(vnoise(p * 45, 143) - .5))
    if k == 'silk': return hairlike(s, 'd8d0bc', 'f8f4e8', 'f0e8d0', .4, .7)
    if k.endswith(('hair', 'spine', 'claw')) and k.startswith(('exo', 'shed')):
        return hairlike(s, '4a2608', 'd09848', 'd89040', .4, .6) if not k.endswith('claw') else out(flat(s, '4a2406') + 0, np.full(s.shape, .25), T(flat(s, 'c06010'), 'c06010', .4))
    if k.startswith('exo'):
        bc = mix(C('a45c14'), C('cc8c30'), smooth(.34, .68, n))
        bc = mix(bc, C('6c3408'), smooth(.52, .72, n2) * .6)
        band = np.clip(np.sin((p[..., 0] + 2) / .24 * 2 * np.pi - 1.2), 0, 1) ** 6 * (p[..., 0] < .1)
        bc = mix(bc, C('5c2c06'), band * .7)
        mud = smooth(.52, .75, fbm(p * 3.4, 144, 3) + smooth(.6, .1, p[..., 2]) * .2)
        bc = mix(bc, C('8a7250'), mud * .7)
        rough = np.clip(.25 + .5 * mud + .2 * (n3 - .5), .1, 1)
        if k == 'exoeye': bc = mix(C('e8c888'), C('b88c4c'), n2); rough = np.full(s.shape, .08)
        tr = mix(C('ffac34'), C('c86c10'), n2) * (1 - .7 * mud[..., None]) * (1.0 if k == 'exoeye' else .85)
        return out(bright(bc, .85 + .3 * n3), rough, tr, .006 * n3 + .004 * np.clip(1 - worley(p * 24, 145)[0] * 2, 0, 1))
    if k.startswith('shed'):
        bc = mix(C('d8d4c4'), C('f0ece0'), smooth(.34, .68, n))
        bc = mix(bc, C('a8a090'), specks(p, 14, 146, .35, (.16, .34)) * .5)
        bc = mix(bc, C('8a7c68'), smooth(.6, .8, fbm(p * 3, 147, 3)) * .5)
        bc = mix(bc, C('fffdf4'), smooth(.75, 1.0, s.field('rim_')) * .5)
        rough = np.clip(.32 + .35 * (n2 - .5), .1, 1)
        return out(bright(bc, .88 + .24 * n3), rough, T(bc, 'fff4dc', .75) * (.7 + .6 * n2[..., None]), .006 * n3 - .004 * np.clip(1 - worley(p * 20, 148)[0] * 2, 0, 1))
    raise KeyError(k)

# ------------------------------------------------ earthworm
def p_worm(s):
    k = s.kind; p = s.p
    if k == 'seta': return hairlike(s, 'c89850', 'f0d8a0', 'e0b060', .35, .6)
    n = fbm(p * 8, 151, 3); n2 = fbm(p * 30, 152, 3); g = s.field('groove'); inner = s.field('inner')
    a = np.arctan2(p[..., 2], p[..., 1])
    back = smooth(-.3, .9, np.sin(a))
    bc = mix(C('c87c70'), C('8c3c3a'), back)
    bc = mix(bc, C('a85458'), smooth(.4, .66, n) * .7)
    bc = mix(bc, C('e0a898'), s.field('pale') * .35)
    bc = mix(bc, C('c47c5c'), s.field('saddle') * .85)
    ves = np.exp(-((a - np.pi / 2) / .07) ** 2)
    bc = mix(bc, C('5c1418'), ves * .7 * (1 - s.field('saddle')))
    bc = mix(bc, C('6c2c2c'), g * .55)
    bc = mix(bc, C('e8c4b8'), np.exp(-((g - .25) / .15) ** 2) * .3)
    pores = specks(p, 34, 153, .25, (.12, .26))
    bc = mix(bc, C('f0d0c0'), pores * .35)
    bc = bright(bc, .84 + .32 * n2)
    soil = specks(p, 13, 154, .2, (.14, .3)) * smooth(.45, .7, fbm(p * 2.5, 155, 2))
    bc = mix(bc, C('2c1c10'), soil)
    rough = np.clip(.16 + .25 * smooth(.45, .75, n2) + .55 * soil + .1 * inner, .06, 1)
    tr = mix(C('d84838'), C('903028'), back) * .5 * (1 - soil[..., None])
    return out(bc, rough, tr, .0025 * n2 - .004 * pores + .006 * soil)

# ------------------------------------------------ feather
def p_feather(s):
    k = s.kind; p = s.p
    x = p[..., 0]
    n = fbm(p * 3, 161, 3); n2 = fbm(p * 16, 162, 3)
    if k == 'rachis':
        bc = mix(C('e8dcc0'), C('8a5c30'), smooth(.8, 4.5, x + (n - .5)))
        bc = bright(bc, .85 + .3 * fbm(p * np.array((3, 60, 60.0)), 163, 2))
        return out(bc, np.full(s.shape, .25), T(bc, 'd0a060', .45), .002 * n2)
    if k == 'down': return hairlike(s, '6e6054', 'c8bcaa', 'c0b098', .8, .6)
    u = np.abs(s.field('u')); a = s.field('a'); t = s.field('along'); side = s.field('side')
    bc = mix(C('6a3a1a'), C('9c5e2c'), smooth(.34, .66, n))
    wave = t * 62 + a * 2.6 * side * .35 + (n - .5) * 1.6
    bar = smooth(.15, .6, np.sin(wave))
    bars_on = np.where(side > 0, 1.0, .9)
    bc = mix(bc, C('1e1208'), bar * bars_on * .92)
    bc = mix(bc, C('d8bc90'), np.exp(-((np.sin(wave) + .35) / .2) ** 2) * (side < 0) * smooth(.3, .8, a) * .7)
    bc = mix(bc, C('b09878'), (1 - smooth(.02, .3, a)) * .8)
    bc = mix(bc, C('241608'), smooth(.8, 1.0, t))
    hooks = np.abs(np.sin((a * 5.0 + u * .6) * 40 + n2 * 3))
    bc = bright(bc, .8 + .3 * hooks + .2 * (n2 - .5))
    bc = mix(bc, C('e8d8b8'), np.exp(-(u / .12) ** 2) * .45)
    rough = np.clip(.42 + .3 * (n2 - .5), .2, .9)
    bc, rough = dust(s, bc, rough, 'b8a684', .12)
    return out(bc, rough, mix(C('b86c2c'), C('3a2008'), bar) * .5, .003 * hooks * (1 - u) + .004 * np.exp(-(u / .12) ** 2))

# ------------------------------------------------ pocket watch
def p_watch(s):
    k = s.kind; p = s.p
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    n = fbm(p * 1.3, 171, 3); n2 = fbm(p * 6, 172, 3); n3 = fbm(p * 28, 173, 3)
    scratch = 0
    for i, sc in enumerate(((1.2, 30, 9.0), (30, 1.5, 7.0), (19, 23, 3.0))):
        scratch = np.maximum(scratch, np.exp(-((vnoise(p * sc + i * 9, 174 + i) - .5) / .012) ** 2) * smooth(.55, .72, fbm(p * .9 + i * 4, 177 + i, 2)))
    silver = mix(C('c9c6bc'), C('e4e0d4'), smooth(.34, .66, n))
    tarn = np.clip(smooth(.3, .8, s.G) * 1.1 + smooth(.55, .8, fbm(p * .8, 180, 3)) * .6, 0, 1)
    if k == 'dial':
        bc = mix(C('efe8d4'), C('e2d8bc'), smooth(.35, .65, n))
        f1, f2, cid = worley(p * 1.15 + (fbm(p * 2.2, 181, 3)[..., None] - .5) * 1.4, 182)
        craze = np.exp(-((f2 - f1) / .012) ** 2) * smooth(.45, .7, fbm(p * .5, 183, 2))
        bc = mix(bc, C('6a5430'), craze * .75)
        hair = np.exp(-((y - .55 * x - 1.8 - (fbm(p * 1.4, 184, 3) - .5) * .9) / .018) ** 2) * (x > .6)
        bc = mix(bc, C('4a3418'), hair * .9)
        rad = np.hypot(x, y)
        bc = mix(bc, C('a88c58'), smooth(4.9, 5.55, rad) * .55)
        bc = mix(bc, C('8a6c38'), specks(p, 3, 185, .12, (.1, .25)) * .7)
        for rc in (3.55, 3.62):
            bc = mix(bc, C('3a3020'), np.exp(-((rad - rc) / .012) ** 2) * .8)
        d2 = np.hypot(x, y + 2.45)
        for k2 in range(14):
            bc = mix(bc, C('c8bc9c'), np.exp(-((d2 - .1 - k2 * .075) / .012) ** 2) * (d2 < 1.14) * .6)
        rough = np.clip(.1 + .12 * (n2 - .5) + .3 * craze, .05, 1)
        bc, rough = dust(s, bc, rough, 'b8a478', .18)
        return out(bc, rough, T(bc, 'a09070', .08), -.006 * craze - .008 * hair + .0015 * n2)
    if k == 'numeral':
        bc = bright(flat(s, '12100e'), .8 + .6 * n3)
        return out(bc, np.full(s.shape, .18), T(bc, '000000'), .001 * n3)
    if k == 'blued':
        bc = mix(C('101a48'), C('24388c'), smooth(.34, .66, n2))
        bc = mix(bc, C('4a2450'), smooth(.6, .8, n) * .7)
        bc = mix(bc, C('6a3818'), specks(p, 9, 186, .15, (.15, .3)) * .7)
        return out(bc, np.clip(.16 + .25 * scratch + .1 * (n3 - .5), .08, 1), T(bc, '000000'), .001 * n3 - .002 * scratch, metal=1.0)
    bc = mix(silver, C('6e5c40'), tarn * .85)
    bc = mix(bc, C('3c3020'), smooth(.55, .9, s.G) * smooth(.4, .7, n3))
    rough = np.clip(.18 + .38 * tarn + .2 * scratch + .15 * (n3 - .5), .08, 1)
    h = -.006 * scratch + .002 * n3
    if k in ('case', 'lid'):
        ang = np.arctan2(y, x); rad = np.hypot(x, y if k == 'case' else np.hypot(y + 6.2, z) * 1.0)
        guil = np.sin(ang * 90 + np.sin(np.hypot(x, y) * 9) * 2.5) * (np.hypot(x, y) < 3.0) if k == 'case' else 0 * x
        h = h + .012 * guil
        bc = mix(bc, bc * .7, smooth(.3, .9, -guil) * .5)
    rough2, bc2 = rough, bc
    met = 1.0 - smooth(.4, .8, tarn) * .35
    bc2 = mix(bc2, C('a89878'), specks(p, 7, 187, .06, (.1, .25)) * .6)
    return out(bc2, rough2, T(bc2, '000000'), h, metal=met)

PAINT = {'feather': p_feather, 'watch': p_watch, 'creature_moth': p_moth, 'creature_worm': p_worm, 'creature_ant': p_ant, 'creature_ladybird': p_ladybird, 'creature_spider': p_spider, 'flora_dandelion': p_dandelion, 'flora_mint': p_mint, 'flora_strawberry': p_strawberry, 'flora_sundew': p_sundew, 'flora_puffball': p_puffball}
