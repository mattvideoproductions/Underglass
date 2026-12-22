"""Atlas rectangles and feature positions shared by textures.py (system Python) and the Blender builders.
Rects are pixels in the 2048 atlas, y down: (x0, y0, x1, y1). UV v = 1 - y / 2048."""
import numpy as np

SIZE = 2048
PACKET = {'front': (0, 0, 1440, 1980), 'back': (1456, 0, 2048, 814), 'edge': (1456, 900, 2040, 1000)}
CORK = {'side': (0, 0, 2048, 860), 'top': (8, 880, 908, 1780), 'bottom': (928, 880, 1828, 1780), 'hole': (0, 1800, 2048, 2040)}
BOOK = {'front': (0, 0, 1344, 960), 'back': (1360, 0, 2048, 491), 'spine': (0, 976, 1792, 1312), 'pages': (0, 1328, 2048, 1632),
        'wrap': (0, 1648, 2048, 1744), 'board': (0, 1760, 2048, 2040), 'ribbon': (1360, 520, 2048, 640)}
MATCH = {'label': (0, 0, 1750, 1150), 'bottom': (0, 1160, 860, 1725), 'striker': (875, 1160, 1925, 1460), 'side': (875, 1470, 1925, 1770),
         'end': (0, 1740, 575, 1904), 'card': (600, 1785, 1390, 2040), 'wood': (1400, 1785, 2040, 1950), 'head': (1400, 1960, 2040, 2040),
         'paper': (1790, 0, 2040, 1150)}


def to_uv(rect, a, b):
    """a, b in 0..1 (right, up) inside a rect -> UV."""
    x0, y0, x1, y1 = rect
    a = np.clip(a, 0.0, 1.0)
    b = np.clip(b, 0.0, 1.0)
    return np.stack([(x0 + 1 + a * (x1 - x0 - 2)) / SIZE, 1.0 - (y1 - 1 - b * (y1 - y0 - 2)) / SIZE], -1)


def packet_data(seed):
    """Seed bumps (x, z, height, radius) and creases (x0, z0, x1, z1) on a 4 x 5.5 packet."""
    r = np.random.default_rng(seed)
    bumps = []
    while len(bumps) < 30:
        x, z = r.uniform(-1.5, 1.5), 0.55 + 1.9 * r.beta(1.2, 2.2)
        rad = r.uniform(0.13, 0.19)
        if all((x - a) ** 2 + (z - b) ** 2 > (0.75 * (rad + d)) ** 2 for a, b, _, d in bumps):
            bumps.append((float(x), float(z), float(r.uniform(0.035, 0.075)), float(rad)))
    creases = [(-2.0, 3.9 + r.uniform(-0.2, 0.2), -0.6, 5.5), (-2.0, 2.45, 2.0, 2.75 + r.uniform(-0.2, 0.2)),
               (1.1, 0.0, 2.0, 1.25), (-0.4, 3.1, 0.9, 4.4)]
    return bumps, [tuple(float(v) for v in c) for c in creases]


def cork_data():
    """Side lenticels (theta 0..1, z, half-len theta, half-height z, depth) and end pits (x, y, rx, ry, angle, depth)."""
    r = np.random.default_rng(41)
    side = [(float(r.uniform(0, 1)), float(r.uniform(0.06, 1.24)), float(r.uniform(0.006, 0.02) * r.uniform(0.4, 1.3)),
             float(r.uniform(0.006, 0.013)), float(r.uniform(0.006, 0.018))) for _ in range(120)]
    side += [(float(r.uniform(0, 1)), float(r.uniform(0.04, 1.26)), float(r.uniform(0.003, 0.008)), float(r.uniform(0.006, 0.012)),
              float(r.uniform(0.004, 0.01))) for _ in range(300)]

    def end(n, rad):
        out = []
        for _ in range(n):
            a, q = r.uniform(0, 6.283), rad * np.sqrt(r.uniform(0.04, 1))
            out.append((float(q * np.cos(a)), float(q * np.sin(a)), float(r.uniform(0.008, 0.04)), float(r.uniform(0.005, 0.016)),
                        float(r.uniform(-0.5, 0.5)), float(r.uniform(0.004, 0.012))))
        return out
    return side, end(46, 0.43), end(46, 0.4)
