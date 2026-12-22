"""Paints flora_petal_BC/_N/_ORM/_T.png (2048): five moonflower petals, front row and back row.
python Tools/art/debris/petal_tex.py
Atlas and noise helpers copied from Tools/art/flora/textures.py."""
import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import species as SP
from species import smooth

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = f'{ROOT}/Art/Textures'
N = 2048

def col(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255.0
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

def freckles(X, Y, n, seed, rmin, rmax, warp):
    """Small irregular spots, clustered."""
    r = np.random.default_rng(seed)
    out = np.zeros_like(X)
    Xw = X + (fbm(X, Y, 60, seed + 1) - .5) * warp; Yw = Y + (fbm(X, Y, 60, seed + 2) - .5) * warp
    centres = r.uniform((-.19, .25), (.19, .98), (max(3, n // 6), 2))
    for i in range(n):
        c = centres[r.integers(len(centres))] + r.normal(0, .035, 2)
        rad = rmin + (rmax - rmin) * r.random() ** 3
        sel = (np.abs(Xw - c[0]) < rad * 2) & (np.abs(Yw - c[1]) < rad * 2)
        if not sel.any(): continue
        d = np.hypot(Xw[sel] - c[0], Yw[sel] - c[1])
        out[sel] = np.maximum(out[sel], (1 - smooth(rad * .45, rad * 1.25, d)) * r.uniform(.45, 1))
    return out

def main():
    bc_ = np.zeros((N, N, 3), np.float32); bc_[...] = (.9, .89, .82)
    t_ = bc_.copy(); h_ = np.zeros((N, N), np.float32)
    orm = np.zeros((N, N, 3), np.float32); orm[...] = (1, .55, 0)
    for i, name in enumerate(('pA', 'pB', 'pC', 'pL1', 'pL2')):
        shape = SP.SHAPES[name]
        age = (.18, .10, .04, .75, .95)[i]
        for side in 'fb':
            u0, v0, w, h = SP.ATLAS['petal'][name, side]
            c0, c1 = int(round(u0 * N)), int(round((u0 + w) * N)); r0, r1 = int(round((1 - v0 - h) * N)), int(round((1 - v0) * N))
            U = (np.arange(c0, c1) + .5) / N; V = 1 - (np.arange(r0, r1) + .5) / N
            U, V = np.meshgrid((U - u0) / w, (V - v0) / h)
            X = shape.xmin + U * (shape.xmax - shape.xmin); Y = shape.ymin + V * (shape.ymax - shape.ymin)
            t = np.clip(Y, 0, 1)
            limit = np.maximum(shape.limit(t, np.sign(X), 2), 1e-4)       # outline including the tears
            s = np.abs(X) / limit
            seed = 2000 + i * 40 + (side == 'b') * 17
            mid, sv = SP.seg_field(X, Y, shape.veins)
            n1 = fbm(X, Y, 8, seed + 1); n2 = fbm(X, Y, 34, seed + 2); n3 = fbm(X, Y, 150, seed + 3, 3)
            rel = X / np.maximum(shape.halfw(t), 1e-3)
            # fine branching veinlets that fan toward the margin, and broad soft flutes
            fine = (1 - np.abs(np.sin(rel * 27 + (fbm(X, Y, 11, seed + 4) - .5) * 7 - t * 3 * np.abs(rel)))) ** 7
            fine *= smooth(.05, .3, t) * (.35 + .65 * fbm(X, Y, 16, seed + 5))
            flute = np.sin(rel * np.pi * 4.0 + .6 * np.sin(Y * 5))
            bc = mix(col('eceada'), col('fcfbf4'), n1 * 2.2 - .6 + (n2 - .5) * .5)
            bc = mix(bc, col('c4d272'), (1 - smooth(.02, .48, t + (n1 - .5) * .2)) * .95)                # green throat
            bc = mix(bc, col('e2e58e'), np.exp(-((rel / .16) ** 2)) * (1 - smooth(.3, .8, t)) * .6)
            bc = mix(bc, col('d9d5ef'), smooth(.45, 1.0, s) * smooth(.25, .7, t) * (.4 + .3 * n2))       # lilac margin
            bc = mix(bc, col('cdd3a0') if side == 'f' else col('afc07c'), np.maximum(mid * .8, sv * .3))
            bc = mix(bc, col('cbcab4'), fine * .42)
            if side == 'b': bc = mix(bc, col('d2d6ae'), .14 + mid * .5)
            bc = bc * (1 + (flute * .025) + (n3 - .5) * .075)[..., None]
            # damage: freckles, browned tear edges, a tired margin and tip
            fr = freckles(X, Y, int(26 + 90 * age), seed + 7, .0022, .0085 + .006 * age, .012)
            tear = np.zeros_like(X)
            for sd, t0, r, depth in shape.bites:
                edge_d = shape.limit(t, np.sign(X), 2) - np.abs(X)
                tear = np.maximum(tear, (np.sign(X) == sd) * (np.abs(Y - t0) < r * 1.9) * np.exp(-(np.maximum(edge_d, 0) / .012) ** 2))
            margin = smooth(.86 - .2 * age, 1.02, s + (fbm(X, Y, 19, seed + 9) - .5) * .75 + (t - .8) * .35) * smooth(.45, .75, t)
            tip = smooth(.9 - .28 * age, 1.02, t + (fbm(X, Y, 14, seed + 10) - .5) * .3)
            brown = np.clip(tear * (.45 + .4 * age) + margin * (.15 + .85 * age) + tip * (.25 + .75 * age), 0, 1)
            if age > .5:                                                  # fallen petals: papery tan patches
                brown = np.maximum(brown, smooth(.50, .72, fbm(X, Y, 6, seed + 11) + (age - .8) * .25))
                bc = mix(bc, col('d8c488'), smooth(.35, .65, fbm(X, Y, 4.5, seed + 12)) * age)
            tan = mix(col('6e4418'), col('b98d48'), n2 * 2.4 - .7 + (n3 - .5))
            halo = smooth(0.02, .5, brown) * (1 - smooth(.5, .9, brown))
            bc = mix(bc, col('d9c274'), halo * .8)
            bc = mix(bc, tan, smooth(.3, .8, brown))
            bc = mix(bc, col('7a4a1c'), fr * .88)
            # light through: glowing thin margin, denser base and midrib
            tc = mix(col('dcea8c'), col('f6f1d8'), smooth(.08, .55, t))
            tc = mix(tc, col('fffef4'), smooth(.4, .95, s) * .75)
            tc = mix(tc, col('e4dcf6'), smooth(.7, 1.0, s) * smooth(.3, .7, t) * .4)
            tc = tc * (.62 + .30 * smooth(.0, .85, s) + .08 * t)[..., None]
            tc *= (1 - .42 * mid)[..., None] * (1 - .2 * sv)[..., None] * (1 - .17 * fine)[..., None] * (1 + flute * .09 + (n1 - .5) * .3 + (n3 - .5) * .12)[..., None]
            tc = mix(tc, col('b5732a') * (.6 + n2)[..., None], smooth(.3, .8, brown))
            tc = mix(tc, col('6a3408'), fr * .85)
            sgn = 1 if side == 'b' else -.7
            height = mid * 3.2 * sgn + sv * 1.6 * sgn + fine * 1.1 * sgn + flute * 1.4 + n2 * 1.8 + n3 * .9 - fr * .6 + smooth(.3, .8, brown) * (n3 - .5) * 5
            rough = .46 + (n2 - .5) * .2 + brown * .28
            ao = 1 - .09 * sv - .06 * fine
            bc_[r0:r1, c0:c1] = np.clip(bc, 0, 1); t_[r0:r1, c0:c1] = np.clip(tc, 0, 1); h_[r0:r1, c0:c1] = height
            orm[r0:r1, c0:c1] = np.stack([np.clip(ao, 0, 1), np.clip(rough, 0, 1), np.zeros_like(ao)], -1)
    gx = np.gradient(h_, axis=1); gy = np.gradient(h_, axis=0)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for suf, img in (('BC', bc_), ('N', n * .5 + .5), ('ORM', orm), ('T', t_)):
        Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), 'RGB').save(f'{OUT}/flora_petal_{suf}.png', compress_level=4)
    print('wrote flora_petal')

if __name__ == '__main__':
    main()
