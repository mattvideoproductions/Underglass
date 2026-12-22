"""Outside garden lane. Authored in UE axes (1 m = 1 world unit), Y mirrored on export.
blender -b --factory-startup -t 8 -P Tools/art/garden/build.py -- [--render]
"""
import bpy, math, random, json, os, sys
from mathutils import Vector, Matrix, noise

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
EXPORT = os.path.join(ROOT, 'Art', 'Export', 'garden')
SHOTS = (__import__('os').environ.get('UG_SCRATCH','_scratch')+r'\garden')
V = Vector
TAU = math.tau
GZ = -30.5
os.makedirs(EXPORT, exist_ok=True)


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def H(x, y):
    """lawn height above GZ; flat around the glasshouse"""
    k = smooth(0, 140, max(abs(x) - 200, abs(y) - 160))
    edge = 1 - smooth(640, 790, max(abs(x), abs(y)))
    return k * edge * (noise.noise(V((x / 210, y / 210, 0.3))) * 6 + noise.noise(V((x / 70, y / 70, 4.1))) * 1.2)


class M:
    def __init__(s):
        s.v, s.f, s.uv, s.c, s.m, s.slots = [], [], [], [], [], []

    def poly(s, pts, uvs, slot, col=(0, 0, .5, 0)):
        if slot not in s.slots:
            s.slots.append(slot)
        n = len(s.v)
        s.v += [V(p) for p in pts]
        s.f.append(list(range(n, n + len(pts))))
        s.uv.append(uvs)
        s.c.append(col if isinstance(col, list) else [col] * len(pts))
        s.m.append(s.slots.index(slot))

    def surf(s, pts, slot, scale=1.0, col=(0, 0, .5, 0), patch=None):
        """planar UVs by dominant normal; scale = world units per texture metre. patch = (u, v, size) pins to a clean spot"""
        p = [V(q) for q in pts]
        n = (p[1] - p[0]).cross(p[2] - p[0])
        a = max(range(3), key=lambda i: abs(n[i]))
        i, j = [(1, 2), (0, 2), (0, 1)][a]
        uvs = [(q[i] / scale, q[j] / scale) for q in p]
        if patch:
            u0, v0, d = patch
            uvs = [(u0 + d * ((q[i] * .13) % 1), v0 + d * ((q[j] * .13) % 1)) for q in p]
        s.poly(p, uvs, slot, col)

    def box(s, c, size, slot, scale=1.0, col=(0, 0, .5, 0), rot=None, patch=None):
        c = V(c)
        hx, hy, hz = [d / 2 for d in size]
        R = rot or Matrix.Identity(3)
        P = [c + R @ V((x * hx, y * hy, z * hz)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)):
            s.surf([P[i] for i in q], slot, scale, col, patch)

    def tube(s, path, radii, slot, n=8, scale=1.0, col=(0, 0, .5, 0), patch=None):
        path = [V(p) for p in path]
        rings = []
        for k, p in enumerate(path):
            t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
            a = t.orthogonal().normalized() if k == 0 else (a - t * a.dot(t)).normalized()
            b = t.cross(a)
            rings.append([p + (a * math.cos(TAU * i / n) + b * math.sin(TAU * i / n)) * radii[k] for i in range(n)])
        L = 0
        for k in range(len(path) - 1):
            L2 = L + (path[k + 1] - path[k]).length
            for i in range(n):
                j = (i + 1) % n
                u0, u1 = i / n * TAU * radii[k] / scale, (i + 1) / n * TAU * radii[k] / scale
                uv = [(u0, L / scale), (u1, L / scale), (u1, L2 / scale), (u0, L2 / scale)]
                if patch:
                    a0, b0, d = patch
                    uv = [(a0, b0), (a0 + d, b0), (a0 + d, b0 + d), (a0, b0 + d)]
                s.poly([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], uv, slot, col)
            L = L2

    def leaf(s, c, nrm, L, W, slot, reg, col, spin=None):
        c, nrm = V(c), V(nrm).normalized()
        a = nrm.orthogonal().normalized()
        a = Matrix.Rotation(random.uniform(0, TAU) if spin is None else spin, 3, nrm) @ a
        b = nrm.cross(a)
        u0, v0, u1, v1 = reg
        um, vm = (u0 + u1) / 2, (v0 + v1) / 2
        s.poly([c - a * L / 2, c + b * W / 2, c + a * L / 2, c - b * W / 2],
               [(um, v0), (u1, vm), (um, v1), (u0, vm)], slot, col)


LEAF = (.015, .56, .23, .97)
PETAL = (.02, .55, .18, .96)
RED = ('flora_strawberry', (.04, .09, .40, .29))
WHITE = ('flora_petal', PETAL)
YELLOW = ('flora_moonflower', (.53, .015, .72, .08))
ORANGE = ('honey', (.1, .1, .6, .6))
BLUSH = ('flora_moonflower', PETAL)
IRON = (1.50, .62, .03)          # clean dark paint spot
REDP = (.045, .775, .015)        # plain red on the ladybird atlas


def rdir():
    z = random.uniform(-1, 1)
    a = random.uniform(0, TAU)
    r = math.sqrt(1 - z * z)
    return V((r * math.cos(a), r * math.sin(a), z))


def foliage(m, c, rad, n, L, slot, tone=None, inner=.55):
    b = random.random() if tone is None else tone
    c = V(c)
    for _ in range(n):
        d = rdir()
        t = random.uniform(inner, 1.08)
        p = c + V((d.x * rad[0], d.y * rad[1], d.z * rad[2])) * t
        nrm = d * .6 + V((0, 0, .7)) + rdir() * .6
        g = max(0.0, -d.z) * .45 + max(0.0, .9 - t) * .5
        l = L * random.uniform(.75, 1.25)
        m.leaf(p, nrm, l, l * .62, slot, LEAF, (.2, g, min(1, max(0, b + random.uniform(-.2, .2))), 0))


def flower(m, c, r, kind, up=(0, 0, 1), petals=5):
    slot, reg = kind
    c, up = V(c), V(up).normalized()
    a = up.orthogonal().normalized()
    for k in range(petals):
        d = Matrix.Rotation(TAU * k / petals + random.random() * .4, 3, up) @ a
        side = up.cross(d)
        u0, v0, u1, v1 = reg
        m.poly([c, c + d * r * .65 + side * r * .5 + up * r * .25, c + d * r * 1.15 + up * r * .4, c + d * r * .65 - side * r * .5 + up * r * .25],
               [((u0 + u1) / 2, v0), (u1, (v0 + v1) / 2), ((u0 + u1) / 2, v1), (u0, (v0 + v1) / 2)], slot, (.1, 0, random.random(), 0))


def lawn():
    m = M()
    N, S = 80, 800
    g = [-S + 2 * S * i / N for i in range(N + 1)]
    for i in range(N):
        for j in range(N):
            q = [(g[i], g[j]), (g[i + 1], g[j]), (g[i + 1], g[j + 1]), (g[i], g[j + 1])]
            cols = []
            for x, y in q:
                stripe = .2 if int((y + 800) // 40) % 2 else .85
                n = noise.noise(V((x / 130, y / 130, 9)))
                cols.append((0, max(0, n * .35) + (.22 if stripe < .5 else 0), min(1, max(0, stripe + n * .4)), 0))
            m.poly([(x, y, H(x, y)) for x, y in q], [(x / 22, y / 22) for x, y in q], 'moss', cols)
    return m


def spline(P, step=9.0):
    out = []
    E = [P[0]] + P + [P[-1]]
    for i in range(1, len(E) - 2):
        p0, p1, p2, p3 = [V((*E[i + k], 0)) for k in (-1, 0, 1, 2)]
        n = max(2, int((p2 - p1).length / step))
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(V((*P[-1], 0)))
    return out


GATE = V((-420, -60, 0))
COT = V((-620, 180, 0))
CYAW = math.degrees(math.atan2(-180 + 40, 620 - 60))
DOOR = COT + Matrix.Rotation(math.radians(CYAW), 3, 'Z') @ V((100, 0, 0))
PATH = spline([(-180, 0), (-260, -28), (-345, -55), (-420, -60), (-478, -40), (-500, 30), (-492, 105), (DOOR.x, DOOR.y)])
GYAW = math.degrees(math.atan2(-55 + 40, -345 + 478)) + 14


def path():
    m = M()
    for k in range(len(PATH) - 1):
        a, b = PATH[k], PATH[k + 1]
        d = (b - a).normalized()
        s = V((-d.y, d.x, 0))
        z = lambda p, o: V((p.x, p.y, H(p.x, p.y) + o))
        m.surf([z(a - s * 19, .5), z(b - s * 19, .5), z(b + s * 19, .5), z(a + s * 19, .5)], 'soil', 16, (0, .2, .5, 0))
        for off in (-10, 0, 10):
            j = lambda: V((random.uniform(-1, 1), random.uniform(-1, 1), 0))
            p = [a + s * (off - 4.6) + d * .5 + j(), b + s * (off - 4.6) - d * .5 + j(), b + s * (off + 4.6) - d * .5 + j(), a + s * (off + 4.6) + d * .5 + j()]
            h = random.uniform(1.0, 1.5)
            m.surf([z(q, h) for q in p], 'stone', 14, (0, random.uniform(0, .25), random.random(), 0))
    return m


def bed(kinds):
    m = M()
    n = 20
    ring = [V((55 * math.cos(TAU * i / n), 27 * math.sin(TAU * i / n), .8)) for i in range(n)]
    for i in range(n):
        m.surf([V((0, 0, 4)), ring[i], ring[(i + 1) % n]], 'soil', 16, (0, .2, .5, 0))
    for _ in range(46):
        x, y = random.uniform(-48, 48), random.uniform(-22, 22)
        if (x / 52) ** 2 + (y / 25) ** 2 > 1:
            continue
        tall = smooth(-5, 20, -y)
        h = 6 + tall * 12 + random.uniform(-1, 3)
        foliage(m, (x, y, h * .55), (8, 8, h * .55), 55, 4.2, random.choice(['flora_broadleaf', 'flora_mint']), inner=.2)
        kind = kinds[int((x + 55) / 22 + (y > 0) * 2) % len(kinds)]
        for _ in range(9):
            d = rdir()
            d.z = abs(d.z)
            p = V((x, y, h * .6)) + V((d.x * 8, d.y * 8, d.z * h * .65 + 1))
            flower(m, p, random.uniform(2.0, 2.9), kind, V((d.x * .5, d.y * .5, 1)))
        if tall > .7 and random.random() < .45:
            top = h + random.uniform(10, 20)
            m.tube([(x, y, 2), (x, y, top)], [.5, .3], 'flora_mint', 3)
            for k in range(14):
                flower(m, (x + random.uniform(-2, 2), y + random.uniform(-2, 2), top - k * 1.1), 1.9, kind, rdir(), 4)
    return m


def tree(kind):
    m = M()
    bark = lambda pts, r: m.tube(pts, r, 'bark', 8, 9)
    th = 105 if kind == 'A' else 80
    bark([(0, 0, -2), (2, 1, th * .5), (-2, 3, th), (1, 0, th * 1.6)], [17, 11, 9, 4])
    clumps = []
    if kind == 'A':
        cz, rx, rz, nc = 185, 100, 72, 34
    else:
        cz, rx, rz, nc = 140, 92, 56, 28
    clumps.append(V((0, 0, cz + rz * .55)))
    while len(clumps) < nc:
        d = rdir()
        p = V((d.x * rx, d.y * rx, d.z * rz + cz)) if random.random() < .8 else V((d.x * rx * .45, d.y * rx * .45, d.z * rz * .5 + cz))
        if all((p - q).length > 30 for q in clumps):
            clumps.append(p)
    for i, c in enumerate(clumps):
        if i % 3 == 0:
            start = V((0, 0, th * random.uniform(.7, 1.15)))
            mid = start.lerp(c, .5) + V((0, 0, 10))
            bark([start, mid, c], [6, 3.5, 1.2])
        r = random.uniform(27, 40)
        tone = random.random()
        foliage(m, c, (r, r, r * .72), 620 if kind == 'A' else 580, 7.6, 'flora_broadleaf' if kind == 'A' else 'flora_ivy', tone)
        if kind == 'B':
            for _ in range(34):
                d = rdir()
                d.z = abs(d.z)
                flower(m, c + V((d.x * r, d.y * r, d.z * r * .75)), 3.0, random.choice([WHITE, WHITE, BLUSH]), d, 4)
    return m


def bush():
    m = M()
    for c, r in (((0, 0, 17), 22), ((17, 5, 12), 15), ((-15, -7, 13), 17), ((3, -14, 10), 13), ((-4, 14, 12), 14)):
        foliage(m, c, (r, r, r * .85), 420, 5.5, 'flora_mint', inner=.7)
    for _ in range(34):
        d = rdir()
        d.z = abs(d.z)
        flower(m, V((0, 0, 17)) + d * 23, 2.2, WHITE, d, 5)
    return m


def hedge():
    m = M()
    m.box((0, 0, 17), (146, 17, 34), 'flora_ivy', 40, (0, .7, .2, 0))
    for _ in range(5200):
        x = random.uniform(-76, 76)
        t = random.uniform(-.25, math.pi + .25)
        w = noise.noise(V((x / 17, t * 2, 0))) * 3
        y = max(-1, min(1, math.cos(t) * 1.45)) * (11 + w)
        z = min(1, math.sin(t) * 1.45) * (38 + w) if 0 < t < math.pi else random.uniform(0, 8)
        nrm = V((0, math.cos(t), max(.2, math.sin(t)))) + rdir() * .7
        m.leaf((x, y + random.uniform(-2, 2), max(1, z + random.uniform(-2, 2))), nrm, 6, 4, 'flora_ivy', LEAF, (.2, .35 * (z < 12), random.random(), 0))
    return m


def cottage():
    m = M()
    D, W, Hw, Ht = 150, 270, 150, 232
    X, Y = D / 2, W / 2
    br = lambda p: m.surf(p, 'brick', 4.5, (0, .05, .55, 0))
    br([(X, -Y, 0), (X, Y, 0), (X, Y, Hw), (X, -Y, Hw)])
    br([(-X, Y, 0), (-X, -Y, 0), (-X, -Y, Hw), (-X, Y, Hw)])
    for s in (-1, 1):
        br([(s * X, s * Y, 0), (-s * X, s * Y, 0), (-s * X, s * Y, Hw), (s * X, s * Y, Hw)])
        br([(s * X, s * Y, Hw), (-s * X, s * Y, Hw), (0, s * Y, Ht)])
    # slate rows
    for s in (-1, 1):
        eave, ridge = V((s * (X + 14), 0, Hw - 13)), V((0, 0, Ht + 2))
        d = ridge - eave
        up = d.normalized()
        nrm = V((s * d.z, 0, abs(d.x))).normalized()
        rows = 13
        for r in range(rows):
            y = -Y - 12 + (r % 2) * 7
            a = eave + up * (d.length * r / rows)
            b = eave + up * min(d.length, d.length * (r + 1.3) / rows)
            tone = random.uniform(.2, .8)
            while y < Y + 12:
                w = random.uniform(13, 17)
                y1 = min(Y + 12, y + w - .8)
                lo, hi = a + nrm * 3.2, b + nrm * .8
                g = random.uniform(0, .5)
                q = [V((lo.x, y, lo.z)), V((lo.x, y1, lo.z)), V((hi.x, y1, hi.z)), V((hi.x, y, hi.z))]
                if s < 0:
                    q.reverse()
                c = (0, g, min(1, max(0, tone + random.uniform(-.3, .3))), 0)
                m.surf(q, 'iron_paint', 4, c, IRON)
                lip = [V((a.x, y, a.z)) + nrm * .5, V((a.x, y1, a.z)) + nrm * .5, q[1 if s > 0 else 2], q[0 if s > 0 else 3]]
                m.surf(lip if s > 0 else lip[::-1], 'iron_paint', 4, (0, .9, .2, 0), IRON)
                y += w
    m.tube([(0, -Y - 13, Ht + 4), (0, Y + 13, Ht + 4)], [4, 4], 'terracotta', 8, 20)
    for y in (-Y + 14, Y - 14):
        m.box((0, y, 222), (34, 26, 78), 'brick', 4.5)
        m.box((0, y, 263), (40, 32, 6), 'stone', 25)
        for x in (-8, 8):
            m.tube([(x, y, 265), (x, y, 282)], [6, 4.5], 'terracotta', 10, 12)

    def window(c, n, w, h):
        c, n = V(c), V(n)
        side = V((-n.y, n.x, 0))
        R = Matrix((n, side, V((0, 0, 1)))).transposed()
        bx = lambda o, sz, slot, sc, p=None, col=(0, 0, .6, 0): m.box(c + R @ V(o), sz, slot, sc, col, R, p)
        bx((.6, 0, 0), (1.2, w, h), 'iron_paint', 4, IRON)
        for o, sz in (((2, 0, h / 2), (4, w + 8, 5)), ((2, 0, -h / 2), (4, w + 8, 5)), ((2, w / 2, 0), (4, 5, h)), ((2, -w / 2, 0), (4, 5, h)),
                      ((2, 0, 0), (2.5, 3.5, h)), ((2, 0, h / 6), (2.5, w, 2)), ((2, 0, -h / 6), (2.5, w, 2))):
            bx(o, sz, 'ceramic', 4)
        bx((5, 0, -h / 2 - 5), (10, w + 16, 5), 'stone', 25)
        bx((2, 0, h / 2 + 7), (4, w + 16, 8), 'stone', 25)

    front = [(-90, 50, 44, 46), (90, 50, 44, 46), (-90, 118, 40, 38), (0, 118, 34, 38), (90, 118, 40, 38)]
    for y, z, w, h in front:
        window((X, y, z), (1, 0, 0), w, h)
        window((-X, y, z), (-1, 0, 0), w, h)
    for s in (-1, 1):
        window((-25, s * Y, 55), (0, s, 0), 34, 44)
        window((25, s * Y, 130), (0, s, 0), 30, 36)
    m.box((X + 1.5, 0, 39), (3, 40, 78), 'creature_ladybird', 1, (0, 0, .5, 0), None, REDP)
    for y in (-23, 23):
        m.box((X + 3, y, 40), (6, 6, 84), 'ceramic', 4)
    m.box((X + 12, 0, 88), (30, 66, 4), 'iron_paint', 4, (0, 0, .5, 0), Matrix.Rotation(math.radians(18), 3, 'Y'), IRON)
    m.tube([(X + 4.5, 12, 38), (X + 6.5, 12, 38)], [2.5, 2.5], 'brass', 8)
    m.box((X + 14, 0, 2), (30, 56, 5), 'stone', 25)

    def clear(y, z):
        return all(not (abs(y - a) < w / 2 + 8 and abs(z - b) < h / 2 + 11) for a, b, w, h in front) and not (abs(y) < 30 and z < 95)
    for _ in range(15000):
        y, z = random.uniform(-Y, Y), random.uniform(2, Hw - 22)
        n = noise.noise(V((y / 42, z / 42, 2))) + smooth(40, 120, -y) * .5 + (abs(y - 40) < 15) * .45 - z / 480
        if n > .12 and clear(y, z):
            m.leaf((X + 2 + random.random() * 5, y, z), V((1, 0, .4)) + rdir() * .6, 7, 5, 'flora_ivy', LEAF, (.2, 0, random.random(), 0))
            if random.random() < .045:
                flower(m, (X + 9, y, z), 3.6, random.choice([RED, BLUSH]), (1, 0, .3), 6)
    # flower border along the front
    for _ in range(130):
        y = random.choice([-1, 1]) * random.uniform(34, Y)
        x = X + random.uniform(8, 24)
        foliage(m, (x, y, 7), (7, 7, 8), 22, 4.5, 'flora_broadleaf', inner=.2)
        for _ in range(4):
            flower(m, (x + random.uniform(-5, 5), y + random.uniform(-5, 5), random.uniform(10, 20)), 2.8, [RED, WHITE, YELLOW][int(abs(y) / 30) % 3])
    return m


def gate():
    """gate plane is local Y-Z, opening centred on origin"""
    m = M()

    def post(y, h):
        m.box((0, y, h / 2), (7, 7, h), 'dark_wood', 6)
        m.box((0, y, h + 2), (10, 10, 4), 'dark_wood', 6)

    def picket(y, h, w):
        m.box((0, y, h / 2), (2, w, h), 'ceramic', 6, (0, .08, .6, 0))
        for s in (-1, 1):
            tri = [(s, y - w / 2, h), (s, y + w / 2, h), (s, y, h + 3)]
            m.surf(tri if s > 0 else tri[::-1], 'ceramic', 6, (0, .08, .6, 0))
    for y in (-25, 25):
        post(y, 46)
    for i in range(9):
        picket(-20 + i * 5, 32 + 6 * math.sin(math.pi * i / 8), 3.4)
    for z in (9, 27):
        m.box((-2, 0, z), (2, 44, 3.5), 'ceramic', 6)
    for s in (-1, 1):
        for i in range(34):
            y = s * (31 + i * 6.5)
            picket(y, 28 + random.uniform(-1, 1), 3.8)
            if i % 9 == 8:
                post(y + s * 3.2, 36)
        for z in (8, 22):
            m.box((-2, s * 140, z), (2, 226, 3), 'ceramic', 6)
    return m


def bike():
    """side-on in local Y-Z, ground at z=0, leaning toward -X"""
    m = M()
    R = 9.0

    def red(pts, r=.85):
        m.tube(pts, [r] * len(pts), 'creature_ladybird', 8, col=(0, 0, .6, 0), patch=REDP)
    for y in (-13, 13):
        ring = lambda rr, r, slot, p: m.tube([(0, y + rr * math.cos(TAU * i / 28), R + rr * math.sin(TAU * i / 28)) for i in range(29)], [r] * 29, slot, 6, col=(0, 0, .5, 0), patch=p)
        ring(R - 1.1, 1.3, 'iron_paint', IRON)
        ring(R - 2.6, .45, 'steel', None)
        for i in range(10):
            a = TAU * i / 10
            m.tube([(0, y, R), (0, y + (R - 2.6) * math.cos(a), R + (R - 2.6) * math.sin(a))], [.18, .18], 'steel', 4)
        red([(0, y + (R + .9) * math.cos(a), R + (R + .9) * math.sin(a)) for a in [math.radians(t) for t in range(30, 151, 20)]], .9)
    bb, seat, head, rear, front = (0, -1.5, 8), (0, -5, 20), (0, 9, 20), (0, -13, R), (0, 13, R)
    for a, b in ((bb, seat), (bb, head), (seat, head), (rear, bb), (rear, seat), (front, head), (head, (0, 8, 25))):
        for x in (0,):
            red([a, b], 1.0)
    m.tube([(0, -5, 20), (0, -5.6, 22.5)], [.7, .7], 'steel', 6)
    m.box((0, -6, 23.2), (3.6, 8, 2), 'dark_wood', 6)
    m.tube([(0, 8, 25), (0, 7.4, 28)], [.6, .6], 'steel', 6)
    m.tube([(-7, 6, 28.6), (-3, 7.4, 28), (3, 7.4, 28), (7, 6, 28.6)], [.6] * 4, 'steel', 6)
    for x in (-6.5, 6.5):
        m.tube([(x * .85, 6.2, 28.5), (x * 1.15, 5.8, 28.7)], [1.1, 1.1], 'iron_paint', 6, patch=IRON)
    m.tube([(-3, -1.5, 8), (3, -1.5, 8)], [1, 1], 'steel', 6)
    m.box((3.8, -1.5, 6), (3, 3, 1), 'iron_paint', 4, patch=IRON)
    m.box((0, 14.5, 24), (6, 6, 5), 'twine', 4)
    T = Matrix.Rotation(math.radians(-11), 3, 'Y')
    m.v = [T @ p for p in m.v]
    return m


def blob(m, c, r, slot, col, sub=1, uvr=LEAF):
    import bmesh
    if sub not in ICO:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        ICO[sub] = [[v.co.copy() for v in f.verts] for f in bm.faces]
        bm.free()
    k = random.uniform(0, 50)
    for tri in ICO[sub]:
        p = [V(c) + V((q.x * r[0], q.y * r[1], q.z * r[2])) * (1 + .35 * noise.noise(q * 2.3 + V((k, 0, 0)))) for q in tri]
        uv = [(.05 + q.x * .012, .70 + q.y * .012) for q in tri]
        m.poly(p, uv, slot, col)


ICO = {}


def hills():
    m = M()
    seeds = []
    while len(seeds) < 420:
        a, r = random.uniform(0, TAU), math.sqrt(random.uniform(600 ** 2, 4100 ** 2))
        kind = random.choices(['moss', 'flora_grass', 'paper', 'soil'], [52, 20, 18, 6])[0]
        seeds.append((r * math.cos(a), r * math.sin(a), kind, random.random(), random.uniform(0, .35)))

    def near(x, y):
        d = sorted(((s[0] - x) ** 2 + (s[1] - y) ** 2, i) for i, s in enumerate(seeds))[:2]
        return d[0][1], math.sqrt(d[1][0]) - math.sqrt(d[0][0])

    def hz(x, y):
        r = math.hypot(x, y)
        rise = smooth(1500, 3200, r) * (340 + 270 * noise.noise(V((x / 900, y / 900, 1.7))) + 70 * noise.noise(V((x / 330, y / 330, 5))))
        return -1.8 + rise * (1 - .5 * smooth(3600, 4100, r)) + noise.noise(V((x / 240, y / 240, 3))) * 9 * smooth(850, 1300, r)
    na, nr = 240, 52
    rad = [690 + (4100 - 690) * (i / nr) ** 1.25 for i in range(nr + 1)]
    P = lambda i, j: (rad[i] * math.cos(TAU * j / na), rad[i] * math.sin(TAU * j / na))
    for i in range(nr):
        for j in range(na):
            q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
            cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            k, _ = near(cx, cy)
            s = seeds[k]
            kind = s[2] if math.hypot(cx, cy) > 880 else 'moss'
            sc = {'moss': 60, 'soil': 90, 'paper': 70}.get(kind)
            uv = [(x / sc, y / sc) for x, y in q] if sc else [(.04 + .15 * ((i + e) % 2), .62 + .3 * f) for e, f in ((0, 0), (1, 0), (1, 1), (0, 1))]
            furrow = .12 * ((int(cx * math.cos(s[3] * 3) + cy * math.sin(s[3] * 3)) // 45) % 2)
            m.poly([(x, y, hz(x, y)) for x, y in q], uv, kind, (0, s[4] if kind != 'paper' else s[4] * .4, min(1, s[3] + furrow), 0))
    cnt = 0
    while cnt < 4200:
        a, r = random.uniform(0, TAU), math.sqrt(random.uniform(860 ** 2, 3500 ** 2))
        x, y = r * math.cos(a), r * math.sin(a)
        _, gap = near(x, y)
        if gap > 22:
            continue
        cnt += 1
        s = random.uniform(9, 16)
        blob(m, (x, y, hz(x, y) + s * .4), (s * 1.3, s * 1.3, s), 'flora_ivy', (.2, random.uniform(.35, .7), random.random(), 0))
    for _ in range(170):
        a, r = random.uniform(0, TAU), math.sqrt(random.uniform(950 ** 2, 3700 ** 2))
        g = random.random()
        for _ in range(random.randint(2, 9)):
            x, y = r * math.cos(a) + random.uniform(-80, 80), r * math.sin(a) + random.uniform(-80, 80)
            s = random.uniform(30, 58)
            z = hz(x, y)
            sl = random.choice(['flora_broadleaf', 'flora_ivy'])
            near_ = r < 1800
            k = .72 if near_ else 1.0
            blob(m, (x, y, z + s), (s * k, s * k, s * 1.15 * k), sl, (.2, random.uniform(.45, .75), g, 0), 2)
            for _ in range(110 if near_ else 0):
                d = rdir()
                m.leaf(V((x, y, z + s)) + V((d.x, d.y, d.z * 1.15)) * s * random.uniform(.75, 1.1), d * .6 + V((0, 0, .7)) + rdir() * .6,
                       15, 10, sl, LEAF, (.2, max(0, -d.z) * .45, min(1, max(0, g + random.uniform(-.2, .2))), 0))
    return m


def obj(name, m):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(p.x, -p.y, p.z) for p in m.v], [], [f[::-1] for f in m.f])
    for s in m.slots:
        mt = bpy.data.materials.get(s) or bpy.data.materials.new(s)
        me.materials.append(mt)
    me.polygons.foreach_set('material_index', m.m)
    u0 = me.uv_layers.new(name='UVMap')
    u0.uv.foreach_set('vector', [x for f in m.uv for uv in f[::-1] for x in uv])
    u1 = me.uv_layers.new(name='UV2')          # zero: no wind bend in M_Flora
    u1.uv.foreach_set('vector', [0.0] * (2 * len(me.loops)))
    ca = me.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='CORNER')
    ca.data.foreach_set('color', [x for f in m.c for c in f[::-1] for x in c])
    me.shade_smooth() if name in ('SM_GardenLawn', 'SM_Hills') else me.shade_flat()
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def layout():
    L = [dict(mesh=n, x=0, y=0, z=GZ, yaw=0, scale=1) for n in ('SM_GardenLawn', 'SM_GardenPath', 'SM_Hills')]

    def add(n, x, y, yaw=None, s=1.0, dz=0.0):
        L.append(dict(mesh=n, x=round(x, 1), y=round(y, 1), z=round(GZ + H(x, y) + dz, 2), yaw=round(random.uniform(0, 360) if yaw is None else yaw, 1), scale=round(s, 3)))
    add('SM_Cottage', COT.x, COT.y, CYAW, 1.0, -1)
    add('SM_GardenGate', GATE.x, GATE.y, GYAW)
    g = GATE + Matrix.Rotation(math.radians(GYAW), 3, 'Z') @ V((10, 44, 0))
    add('SM_KidBike', g.x, g.y, GYAW, 1.25)
    gdir = Matrix.Rotation(math.radians(GYAW), 3, 'Z') @ V((0, 1, 0))

    def ok(x, y, r):
        if abs(x) < 172 + r and abs(y) < 132 + r:
            return False
        p = V((x, y, 0))
        if min((p - q).length for q in PATH) < r + 20:
            return False
        if (p - COT).length < r + 165:
            return False
        rel = p - GATE
        if abs(rel.dot(gdir)) < 255 + r and abs(rel.dot(V((gdir.y, -gdir.x, 0)))) < r + 16:
            return False
        return True
    # flower beds: along the path, round the house, round the glasshouse
    spots = [(-240, 25, 60), (-245, -82, -15), (-330, 5, -20), (-340, -110, 10), (-455, 62, 80), (-450, 140, 60), (-530, -30, 75), (-540, 60, 90),
             (-225, 170, 0), (-225, -170, 5), (-100, 190, 4), (0, 185, -3), (100, 190, 6), (-100, -188, -5), (20, -190, 3), (130, -185, -8),
             (230, 60, 90), (235, -70, 86), (-380, 90, 30), (-300, 250, 20), (-300, -240, -30), (60, 330, 15), (-160, 330, -20), (100, -340, 8), (-200, -370, 25),
             (-500, -150, 40), (-560, -250, 10), (-420, 340, -10)]
    for i, (x, y, yaw) in enumerate(spots):
        add('SM_FlowerBed_A' if i % 2 else 'SM_FlowerBed_B', x, y, yaw, random.uniform(.9, 1.15), -.5)
    # boundary hedges
    def run(x0, y0, x1, y1):
        d = V((x1 - x0, y1 - y0, 0))
        n = max(1, round(d.length / 146))
        for i in range(n):
            x, y = x0 + d.x * (i + .5) / n, y0 + d.y * (i + .5) / n
            if (V((x, y, 0)) - COT).length > 190:
                add('SM_HedgeLong', x, y, math.degrees(math.atan2(d.y, d.x)), 1.0 if d.length > 700 else .9, -2)
    run(-760, -640, -760, 640)
    run(-760, 640, 660, 640)
    run(660, 640, 660, -640)
    run(660, -640, -760, -640)
    run(-430, -370, -120, -430)
    run(-330, 440, 200, 420)
    run(320, -300, 330, 280)
    cam = V((-60, 5, 0))
    face = lambda p: math.atan2(p.y - cam.y, p.x - cam.x)
    keep = [(face(COT), .30, 700), (face(GATE), .17, 620)]

    def blocks(x, y):
        p = V((x, y, 0))
        return any(abs(math.remainder(face(p) - a, TAU)) < w and (p - cam).length < d for a, w, d in keep)
    trees = []
    for band, count, sc in (((360, 600), 9, .55), ((600, 950), 22, .72), ((950, 1900), 48, .95)):
        n = tries = 0
        while n < count and tries < 9000:
            tries += 1
            a, r = random.uniform(0, TAU), random.uniform(*band)
            x, y = r * math.cos(a), r * math.sin(a)
            if ok(x, y, 80) and not blocks(x, y) and all((x - a_) ** 2 + (y - b_) ** 2 > (190 if r < 950 else 170) ** 2 for a_, b_ in trees):
                trees.append((x, y))
                add('SM_GardenTree_A' if random.random() < .68 else 'SM_GardenTree_B', x, y, None, sc * random.uniform(.85, 1.15), -2)
                n += 1
    for x, y in ((-830, 90), (-840, 300), (-700, 410), (-760, -90)):
        add('SM_GardenTree_A', x, y, None, random.uniform(.95, 1.2), -2)
    n = 0
    while len(L) < 396 and n < 5000:
        n += 1
        x, y = random.uniform(-740, 640), random.uniform(-620, 620)
        if n % 2:
            x, y = random.uniform(-560, 330), random.uniform(-420, 420)
        if ok(x, y, 32):
            add('SM_Bush', x, y, None, random.uniform(.55, 1.25), -2)
        if sum(e['mesh'] == 'SM_Bush' for e in L) >= 105:
            break
    return L[:400]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(7)
    makers = [('SM_GardenLawn', lawn), ('SM_GardenPath', path), ('SM_FlowerBed_A', lambda: bed([RED, WHITE, YELLOW, BLUSH])),
              ('SM_FlowerBed_B', lambda: bed([ORANGE, WHITE, RED, YELLOW])), ('SM_GardenTree_A', lambda: tree('A')), ('SM_GardenTree_B', lambda: tree('B')),
              ('SM_Bush', bush), ('SM_HedgeLong', hedge), ('SM_Cottage', cottage), ('SM_GardenGate', gate), ('SM_KidBike', bike), ('SM_Hills', hills)]
    man, objs = [], {}
    for name, fn in makers:
        random.seed(name)
        m = fn()
        o = obj(name, m)
        objs[name] = o
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=os.path.join(EXPORT, name + '.fbx'), use_selection=True, object_types={'MESH'},
                                 global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                                 axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE', colors_type='LINEAR',
                                 use_mesh_modifiers=False, bake_anim=False, add_leaf_bones=False)
        lo = [min(p[i] for p in m.v) for i in range(3)]
        hi = [max(p[i] for p in m.v) for i in range(3)]
        tris = sum(len(f) - 2 for f in m.f)
        man.append(dict(name=name, size_m=[round(hi[i] - lo[i], 3) for i in range(3)], tris=tris, slots=m.slots, collision='none', ucx=0,
                        bounds_min_m=[round(lo[0], 3), round(-hi[1], 3), round(lo[2], 3)], notes='garden; place from layout.json (world units, UE axes)'))
        print('BUILT', name, tris, flush=True)
    json.dump(man, open(os.path.join(EXPORT, 'manifest.json'), 'w'), indent=1)
    random.seed(11)
    L = layout()
    json.dump(L, open(os.path.join(EXPORT, 'layout.json'), 'w'), indent=0)
    print('LAYOUT', len(L), 'TOTAL', sum(e['tris'] for e in man))
    if '--render' in sys.argv:
        import preview
        preview.render(ROOT, SHOTS, objs, L)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
main()
