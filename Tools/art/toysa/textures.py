"""Small textures for the toys: lichen, chipped paint, firefly shell, lantern, wing veins, jar label.
python Tools/art/toysa/textures.py  ->  Art/Export/toysa/tex/*.png  (DirectX normals, ORM packing like the rest)"""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = f'{ROOT}/Art/Export/toysa/tex'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)

def noise(n, cells, seed):
    g = np.random.default_rng(seed).random((cells, cells))
    x = np.arange(n) * cells / n
    i = x.astype(int) % cells; f = x - x.astype(int); f = f * f * (3 - 2 * f); j = (i + 1) % cells
    a = g[i][:, i] * (1 - f)[None, :] + g[i][:, j] * f[None, :]
    b = g[j][:, i] * (1 - f)[None, :] + g[j][:, j] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]

def fbm(n, cells, seed, oct=4):
    s, t, a = 0, 0, 1.0
    for o in range(oct):
        s = s + a * noise(n, cells * 2 ** o, seed + o); t += a; a *= 0.55
    return s / t

def save(name, a):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{OUT}/{name}.png')

def normal(name, h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    N = np.stack([-dx, -dy, np.ones_like(h)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True)
    save(name, N * 0.5 + 0.5)

def orm(name, ao, rough, metal=0.0):
    save(name, np.stack([ao, rough, np.zeros_like(rough) + metal], -1))

def mix(a, b, t):
    return np.asarray(a, float) * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]

def voronoi(n, count, seed):
    r = np.random.default_rng(seed); P = r.random((count, 2)) * n
    y, x = np.mgrid[0:n, 0:n]
    d1 = np.full((n, n), 1e9); d2 = d1.copy(); idx = np.zeros((n, n), int)
    for k, (px, py) in enumerate(P):
        dx = np.abs(x - px); dx = np.minimum(dx, n - dx); dy = np.abs(y - py); dy = np.minimum(dy, n - dy)
        d = np.hypot(dx, dy); m = d < d1
        d2 = np.where(m, d1, np.minimum(d2, d)); idx = np.where(m, k, idx); d1 = np.where(m, d, d1)
    return d1, d2, idx

N = 512
# lichen: crusted pale sage scales with mustard fruiting cups
d1, d2, idx = voronoi(N, 420, 3)
cell = np.clip((d2 - d1) / 7, 0, 1); f = fbm(N, 8, 11); g = fbm(N, 40, 21)
base = mix((0.40, 0.46, 0.34), (0.70, 0.72, 0.58), np.clip((f - 0.35) * 2.4, 0, 1))
base = mix((0.22, 0.24, 0.16), base, cell) * (0.8 + 0.4 * g)[..., None]
cups = (noise(N, 34, 4) > 0.73) & (fbm(N, 6, 9) > 0.52)
base = np.where(cups[..., None], np.array((0.66, 0.50, 0.12)) * (0.7 + 0.6 * g)[..., None], base)
h = cell * 0.7 + g * 0.3 + cups * 0.5
save('toy_lichen_BC', base); normal('toy_lichen_N', h, 3.0); orm('toy_lichen_ORM', 0.55 + 0.45 * cell, 0.92 - 0.1 * cups)

# paint: old matchbox-label colours, brushed thin, chipped back to the clay
for k, col in enumerate(((0.55, 0.09, 0.05), (0.82, 0.56, 0.05), (0.16, 0.42, 0.24), (0.07, 0.22, 0.56), (0.82, 0.80, 0.70))):
    f = fbm(N, 10, 30 + k, 5); g = fbm(N, 90, 40 + k, 3); brush = noise(N, 128, 50 + k).mean(axis=0, keepdims=True) * np.ones((N, N))
    chip = np.clip((f * 0.75 + g * 0.25 - 0.60) * 22, 0, 1)
    paint = np.array(col) * (0.82 + 0.3 * fbm(N, 5, 60 + k))[..., None] * (0.9 + 0.2 * brush)[..., None]
    clay = mix((0.36, 0.18, 0.10), (0.50, 0.29, 0.17), g)
    save(f'toy_paint{k + 1}_BC', mix(paint, clay, chip)); normal(f'toy_paint{k + 1}_N', (1 - chip) * 0.8 + brush * 0.4 + g * 0.2, 1.6)
    orm(f'toy_paint{k + 1}_ORM', 1 - 0.15 * chip, 0.42 + 0.45 * chip + 0.18 * (f - 0.5))

# firefly: pitted dark elytra with a pale seam margin, coral pronotum with a black eye-spot, banded lantern
d1, d2, idx = voronoi(N, 2600, 8); pit = np.clip(d1 / 6, 0, 1); f = fbm(N, 12, 70)
base = mix((0.045, 0.028, 0.018), (0.13, 0.08, 0.04), f) * (0.7 + 0.5 * pit)[..., None]
save('toy_elytra_BC', base); normal('toy_elytra_N', pit, 2.2); orm('toy_elytra_ORM', 0.7 + 0.3 * pit, 0.30 + 0.25 * f)
pale = mix((0.62, 0.44, 0.16), (0.80, 0.64, 0.30), f)
save('toy_margin_BC', pale); normal('toy_margin_N', pit, 1.5); orm('toy_margin_ORM', np.ones((N, N)), 0.38 + 0.2 * f)
y, x = np.mgrid[0:N, 0:N] / N
cor = mix((0.72, 0.22, 0.12), (0.90, 0.48, 0.20), f)
save('toy_pronotum_BC', cor * (0.8 + 0.3 * pit)[..., None]); normal('toy_pronotum_N', pit, 1.8); orm('toy_pronotum_ORM', np.ones((N, N)), 0.33 + 0.2 * f)
band = 0.5 + 0.5 * np.cos(x * np.pi * 2 * 8)
lan = mix((0.80, 0.86, 0.45), (0.95, 0.96, 0.66), f) * (0.82 + 0.18 * np.clip(band * 3, 0, 1))[..., None]
save('toy_lantern_BC', lan); normal('toy_lantern_N', band ** 0.3 + 0.3 * pit, 1.5); orm('toy_lantern_ORM', np.ones((N, N)), 0.28 + 0.1 * f)

# wing: smoky membrane with veins (grey = opacity, coloured slightly)
im = Image.new('L', (N, N), 34); d = ImageDraw.Draw(im)
for k in range(7):
    pts = [(0, N * 0.5)]
    for s in range(1, 9):
        t = s / 8
        pts.append((N * t, N * (0.5 + (k - 3) * 0.14 * np.sin(t * 2.2) + rng.uniform(-0.012, 0.012))))
    d.line(pts, fill=215, width=5 if k in (0, 3) else 3)
    for s in range(2, 8):
        d.line([pts[s], (pts[s][0] + 40, pts[s][1] + rng.uniform(-50, 50))], fill=130, width=2)
save('toy_wing_A', np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), float) / 255)

# jar label: foxed paper, a ruled border, a child's drawing of the thing inside
p = fbm(N, 6, 90, 5); g = fbm(N, 120, 91, 3)
base = mix((0.66, 0.56, 0.38), (0.82, 0.74, 0.56), np.clip((p - 0.3) * 2, 0, 1)) * (0.9 + 0.2 * g)[..., None]
spot = np.clip((fbm(N, 22, 92) - 0.66) * 9, 0, 1)
base = mix(base, np.array((0.36, 0.22, 0.10)) + 0 * base, spot * 0.6)
im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
ink = (58, 40, 26)
def wob(pts, w, c=ink):
    q = [(a + rng.uniform(-3, 3), b + rng.uniform(-3, 3)) for a, b in pts]; d.line(q, fill=c, width=w, joint='curve')
def oval(cx, cy, rx, ry, w, c=ink):
    wob([(cx + rx * np.cos(a), cy + ry * np.sin(a)) for a in np.linspace(0, 6.5, 40)], w, c)
for inset in (26, 40):
    wob([(inset, inset), (N // 2, inset), (N - inset, inset), (N - inset, N // 2), (N - inset, N - inset), (N // 2, N - inset), (inset, N - inset), (inset, N // 2), (inset, inset)], 4)
oval(256, 290, 62, 100, 7); oval(256, 170, 38, 30, 7)
for a in range(5):
    wob([(206, 340 + a * 11), (306, 340 + a * 11)], 6, (196, 160, 30))
for s in (-1, 1):
    oval(256 + s * 108, 250, 72, 34, 4)
    for k in range(3):
        wob([(256 + s * 58, 260 + k * 45), (256 + s * 110, 285 + k * 52), (256 + s * 122, 312 + k * 52)], 5)
    wob([(256 + s * 18, 145), (256 + s * 50, 95), (256 + s * 78, 92)], 4)
for a in np.linspace(0, 6.28, 11)[:-1]:
    wob([(256 + 150 * np.cos(a), 350 + 130 * np.sin(a)), (256 + 185 * np.cos(a), 350 + 165 * np.sin(a))], 5, (190, 150, 40))
im.save(f'{OUT}/toy_label_BC.png'); normal('toy_label_N', fbm(N, 40, 93) * 0.6 + g * 0.4, 1.4); orm('toy_label_ORM', np.ones((N, N)), 0.85 + 0.1 * g - 0.25 * spot)
print('textures done', len(os.listdir(OUT)))
