"""Paint the life lane textures.  python Tools/art/life/textures.py [slot ...]
Atlas slots are painted from the 3D position behind every texel (npz written by build.py);
wax and honey are tileable (2 m, UVs are metres)."""
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates, gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geo import smooth, vnoise, fbm, worley

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = f'{ROOT}/Art/Textures'
SCRATCH = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/life')
N = 2048

def C(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255.0

def mix(a, b, m):
    m = np.clip(m, 0, 1)[..., None]
    return a * (1 - m) + np.asarray(b) * m

def bright(a, f):
    return a * np.asarray(f)[..., None]

def specks(p, scale, seed, cover, soft=(.18, .36)):
    f1, f2, cid = worley(p * scale, seed)
    return (cid > 1 - cover) * (1 - smooth(soft[0], soft[1], f1))

def save(slot, bc, n, orm, t):
    for suf, img in (('BC', bc), ('N', n), ('ORM', orm), ('T', t)):
        Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), 'RGB').save(f'{OUT}/{slot}_{suf}.png', compress_level=4)
    print('wrote', slot, flush=True)

def normal_from(h, sx, sy, strength=1.0):
    """DirectX normal (green down) from a height field in metres with texel size sx, sy."""
    gx = np.gradient(h, axis=1) / np.maximum(sx, 1e-4) if h.shape[1] > 1 else h * 0
    gy = np.gradient(h, axis=0) / np.maximum(sy, 1e-4) if h.shape[0] > 1 else h * 0
    n = np.stack([-gx * strength, gy * strength, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * .5 + .5

# ---------------------------------------------------------------- tileable
def pnoise(seed, sigma):
    """Periodic smooth noise, mean 0, unit deviation."""
    a = np.random.default_rng(seed).standard_normal((N, N)).astype(np.float32)
    a = gaussian_filter(a, sigma, mode='wrap')
    return (a - a.mean()) / a.std()

def wrap_normal(h, texel):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * texel)
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * texel)
    n = np.stack([-gx, gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * .5 + .5

def wax():
    a, b, c, d = pnoise(1, 90), pnoise(2, 24), pnoise(3, 6), pnoise(4, 1.6)
    bc = mix(C('c98e2c'), C('e3b24e'), smooth(-1, 1, a))
    bc = mix(bc, C('a8691c'), smooth(.6, 2.2, b) * .4)
    bc = mix(bc, C('f0d08a'), smooth(.8, 2.2, pnoise(5, 14)) * .55)          # bloom
    grime = smooth(1.0, 2.4, pnoise(6, 40) + .4 * c)
    bc = mix(bc, C('6e4718'), grime * .6)
    dots = smooth(2.3, 3.1, pnoise(7, 2.2))
    bc = mix(bc, C('4a2c0c'), dots * .8)
    bc = bright(bc, 1 + .02 * c + .01 * d)
    h = .004 * b + .0008 * c + .0002 * d + .0012 * np.abs(pnoise(8, 11))
    rough = np.clip(.3 + .06 * smooth(-1, 1.5, c) + .25 * grime - .06 * smooth(0, 1.5, b), 0, 1)
    t = mix(C('b4691a'), C('e0992e'), smooth(-1, 1, a)) * (1 - .6 * grime[..., None]) * .8
    orm = np.stack([np.clip(1 - .1 * smooth(0, 2, -b), 0, 1), rough, np.zeros((N, N))], -1)
    save('wax', bc, wrap_normal(h, 2.0 / N), orm, t)

def honey():
    a, b, c = pnoise(11, 110), pnoise(12, 30), pnoise(13, 7)
    bc = mix(C('8a4204'), C('c46f08'), smooth(-1.2, 1.2, a))
    bc = mix(bc, C('5c2702'), smooth(.4, 2, b) * .7)
    bc = mix(bc, C('e89a1c'), smooth(.9, 2.4, -b + .3 * c) * .6)
    gy, gx = np.mgrid[0:N, 0:N] * (40.0 / N)
    f1, f2, cid = worley(np.stack([gx, gy, np.zeros((N, N))], -1), 5)
    bub = (cid > .93) * (1 - smooth(.1, .16, f1))
    rim = (cid > .93) * np.exp(-((f1 - .14) / .025) ** 2)
    bc = mix(bc, C('ffd470'), rim * .8 + bub * .25)
    h = .004 * a + .0012 * b + .003 * bub
    rough = np.clip(.04 + .03 * smooth(0, 2, c) + .1 * smooth(2.0, 3, pnoise(14, 3)), 0, 1)
    t = mix(C('e07c04'), C('ffb81e'), smooth(-1.2, 1.2, a))
    orm = np.stack([np.ones((N, N)), rough, np.zeros((N, N))], -1)
    save('honey', bc, wrap_normal(h, 2.0 / N), orm, t)

# ---------------------------------------------------------------- atlas regions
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
        s.kind = m['kind']; s.rect = m['rect']; s.part = m['part']
        s.shape = s.G.shape
        s.sx = np.linalg.norm(np.gradient(s.p, axis=1), axis=-1) if w > 1 else np.ones((h, w))
        s.sy = np.linalg.norm(np.gradient(s.p, axis=0), axis=-1) if h > 1 else np.ones((h, w))
    def field(s, k, default=0.0):
        return s.f.get(k, np.full(s.shape, default))

def atlas(slot, paint):
    path = f'{SCRATCH}/{slot}.npz'
    d = np.load(path)
    meta = json.loads(str(d['meta']))
    bc = np.zeros((N, N, 3), np.float32); nm = np.zeros((N, N, 3), np.float32); orm = np.zeros((N, N, 3), np.float32); t = np.zeros((N, N, 3), np.float32)
    cover = np.zeros((N, N), bool)
    for m in meta:
        s = S(d, m)
        r = paint(s)
        x, y, w, h, rot = m['rect']
        sl = (slice(y, y + h), slice(x, x + w))
        ao = np.clip(1 - np.clip(s.G - .1, 0, 1) * .65, .25, 1)
        bc[sl] = r['bc']; t[sl] = r['t']
        nm[sl] = normal_from(r.get('h', s.G * 0), s.sx, s.sy)
        orm[sl] = np.stack([ao, np.clip(r['rough'], 0, 1), np.broadcast_to(r.get('metal', 0.0), s.shape)], -1)
        cover[sl] = True
    idx = distance_transform_edt(~cover, return_distances=False, return_indices=True)
    out = [a[idx[0], idx[1]][::-1] for a in (bc, nm, orm, t)]          # UV v up -> image row down
    save(slot, *out)

def dust(s, bc, rough, colour='9c8460', amount=1.0, seed=90):
    p = s.p
    n = fbm(p * 7, seed, 3); g = fbm(p * 26, seed + 1, 3)
    m = np.clip(smooth(.45, .9, s.G) * smooth(.35, .75, n) * 1.1 + smooth(.7, .88, n) * .16, 0, 1) * smooth(.35, .7, g) * amount
    m = np.maximum(m, specks(p, 55, seed + 2, .05) * .75 * amount)
    bc = mix(bc, C(colour), m * .8)
    rough = rough + (.85 - rough) * np.clip(m, 0, 1)
    return bc, rough

def run(slots, painters):
    for slot in slots:
        if slot == 'wax': wax()
        elif slot == 'honey': honey()
        else: atlas(slot, painters[slot])

if __name__ == '__main__':
    import paint
    args = sys.argv[1:] or ['wax', 'honey'] + [s for s in paint.PAINT if os.path.exists(f'{SCRATCH}/{s}.npz')]
    run(args, paint.PAINT)
