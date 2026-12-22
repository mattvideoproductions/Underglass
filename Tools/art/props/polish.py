"""Close-up rebuilds: atlas-textured packets, cork, book, matchbox; strand-wound twine, clean-fracture shard, salt crystals."""
import math
import numpy as np
import bmesh
from mathutils import Vector
import lib
from lib import asset, rbox, lathe, sweep, sheet, box_hull, disc_hull, ur, TAU
import layout as L
from pots import patch_hulls, pot_dims


def face_normal(V, f):
    p = V[f]
    n = np.cross(p[1] - p[0], p[2] - p[0]) if len(f) == 3 else np.cross(p[2] - p[0], p[3] - p[1])
    return n / max(np.linalg.norm(n), 1e-12)


def planar_atlas(part, table, rect_for):
    """rect_for(normal) -> (rect name, u axis, v axis, u sign). UVs stretch the part's bounds over the rect."""
    lo, hi = part.V.min(0), part.V.max(0)
    span = np.maximum(hi - lo, 1e-6)
    for i, f in enumerate(part.F):
        name, a, b, s = rect_for(face_normal(part.V, f))
        u = (part.V[f, a] - lo[a]) / span[a]
        if s < 0:
            u = 1 - u
        part.UV[i] = L.to_uv(table[name], u, (part.V[f, b] - lo[b]) / span[b])


def box_faces(top, bottom, long_side, end):
    def pick(n):
        a = int(np.argmax(np.abs(n)))
        if a == 2:
            return (top if n[2] > 0 else bottom), 0, 1, 1 if n[2] > 0 else -1
        if a == 1:
            return long_side, 0, 2, -1 if n[1] > 0 else 1
        return end, 1, 2, 1 if n[0] > 0 else -1
    return pick


def grid_atlas(part, ns, nt, table, front, back, edge):
    """UVs for a lib.sheet part from its own grid indices."""
    n = ns * nt
    for k, f in enumerate(part.F):
        ids = np.array(f)
        if (ids < n).all():
            i, j = ids // nt, ids % nt
            part.UV[k] = L.to_uv(table[front], i / (ns - 1), j / (nt - 1))
        elif ((ids >= n) & (ids < 2 * n)).all():
            i, j = (ids - n) // nt, (ids - n) % nt
            part.UV[k] = L.to_uv(table[back], 1 - i / (ns - 1), j / (nt - 1))
        else:
            z = part.V[f, 2] + part.V[f, 0]
            part.UV[k] = L.to_uv(table[edge], np.mod(z * 0.3, 0.7) + 0.3 * np.linspace(0, 1, len(f)), np.linspace(0.2, 0.8, len(f)))


# ---------------------------------------------------------------- seed packets
def _packet(slot, seed):
    ns, nt = 104, 150
    bumps, creases = L.packet_data(seed)
    M = np.zeros((ns, nt, 3))
    T = np.zeros((ns, nt))
    X = np.linspace(-2, 2, ns)
    Z = np.linspace(0, 5.5, nt)
    for i, x in enumerate(X):
        pink = 0.06 * abs(((x / 0.2) % 1.0) - 0.5) * 2
        for j, z in enumerate(Z):
            belly = max(0, 1 - (x / 1.9) ** 2) * max(0, math.sin(math.pi * min(1, max(0, (z - 0.3) / 4.3)))) ** 0.7
            seeds = 0.0
            for a, b, h, r in bumps:
                q = ((x - a) ** 2 + (z - b) ** 2) / (r * r)
                if q < 4.0:
                    seeds = max(seeds, h * math.exp(-q * q * 0.9))
            crimp_top = float(lib.smooth01(4.85, 4.98, np.array(z)))
            crimp_bot = 1 - float(lib.smooth01(0.3, 0.45, np.array(z)))
            ridge = (crimp_top + crimp_bot) * 0.05 * math.asin(math.sin(x * TAU / 0.25)) / 1.571
            curl = 0.6 * max(0, (z - 3.6) / 1.9) ** 2 * (0.4 + 0.6 * (x + 2) / 4) + 0.35 * max(0, (x - 0.9) / 1.1) ** 2 * (z / 5.5)
            y = 0.1 * math.sin(x * 0.9 + 0.5) * (z / 5.5) - curl + ridge
            y += 0.05 * float(lib.vnoise(np.array([[x * 1.7, z * 1.7, 0.0]]), seed)[0])
            y += 0.012 * float(lib.vnoise(np.array([[x * 7, z * 7, 0.0]]), seed + 1)[0])
            for x0, z0, x1, z1 in creases:
                d = np.array((x1 - x0, z1 - z0))
                t = min(1.0, max(0.0, ((x - x0) * d[0] + (z - z0) * d[1]) / float(d @ d)))
                dist = math.hypot(x - x0 - d[0] * t, z - z0 - d[1] * t)
                y -= 0.035 * math.exp(-(dist / 0.09) ** 2)
            T[i, j] = 0.035 + 0.3 * belly + seeds
            M[i, j] = (x, y - seeds * 0.5, z + (pink if j == nt - 1 else 0))
    p = sheet(M, T, slot, rim=2, ofac=0.4)
    grid_atlas(p, ns, nt, L.PACKET, 'front', 'back', 'edge')
    p.V[:, 2] -= p.V[:, 2].min()
    return [p], patch_hulls(p, ns, nt, 4, 6)


@asset('SM_SeedPacket', custom=('seedpacket',), ground=0.8)
def seed_packet():
    parts, hulls = _packet('seedpacket', 7)
    return parts, hulls, 'Printed moonflower seed packet standing on its bottom seal, face toward -Y. Slot seedpacket is a UV0 atlas.'


@asset('SM_SeedPacketB', custom=('seedpacketb',), ground=0.8)
def seed_packet_b():
    parts, hulls = _packet('seedpacketb', 19)
    return parts, hulls, "Printed hart's-tongue fern seed packet, same build as SM_SeedPacket. Slot seedpacketb is a UV0 atlas."


# ---------------------------------------------------------------- cork
@asset('SM_Cork', custom=('cork',), ground=0.25, wear=(3.0, 16.0))
def cork():
    side, top_pits, bot_pits = L.cork_data()
    prof = [(0, 0.0), (0.12, 0.0), (0.34, 0.0), (0.42, 0.05), (0.5, 1.19), (0.46, 1.28), (0.32, 1.3), (0.13, 1.3), (0.095, 1.27),
            (0.085, 1.1), (0.075, 0.95), (0.0, 0.9)]
    p = lathe(prof, 'cork', n=180, sp=0.016, rad=0.035)
    V = p.V
    r = np.hypot(V[:, 0], V[:, 1])
    th = np.mod(np.arctan2(V[:, 1], V[:, 0]) / TAU, 1.0)
    z = V[:, 2].copy()
    hole = (r < 0.125) & (z > 0.85)
    outer = (r > 0.33) & (z > 0.02) & (z < 1.28)
    dr = np.zeros(len(V))
    for t0, z0, hl, hh, dp in side:
        d = np.abs(th - t0)
        d = np.minimum(d, 1 - d)
        q = (d / hl) ** 2 + ((z - z0) / hh) ** 2
        dr = np.maximum(dr, dp * np.clip(1 - q, 0, 1) ** 0.6)
    dr *= outer
    dz = np.zeros(len(V))
    for pits, mask, sgn in ((top_pits, (z > 1.27) & (r > 0.12), -1), (bot_pits, z < 0.02, 1)):
        for x, y, rx, ry, ang, dp in pits:
            c, s = math.cos(ang), math.sin(ang)
            dx, dy = V[:, 0] - x, (V[:, 1] - y) * (1 if sgn < 0 else -1)
            q = ((dx * c + dy * s) / rx) ** 2 + ((-dx * s + dy * c) / ry) ** 2
            dz += sgn * dp * np.clip(1 - q, 0, 1) ** 0.6 * mask
    # crumbled top rim and a slightly oval, lumpy body
    rim = np.exp(-((z - 1.27) / 0.09) ** 2) * (r > 0.3)
    n1 = lib.fbm(V * 6.5, 205, 3)
    crumble = rim * np.clip((n1 - 0.08) * 2.4, 0, 1) * 0.08
    k = 1 - (dr + crumble * 0.8) / np.maximum(r, 1e-3)
    k *= 1 + 0.02 * np.cos(2 * th * TAU + 1.0) * (r > 0.2)
    spiral = np.where(hole, 0.018 * np.sin(th * TAU + z * 42), 0)
    k += spiral / np.maximum(r, 1e-3)
    # torn mouth of the bore
    k += hole * (z > 1.24) * np.clip(lib.fbm(V * 17, 207, 2), -0.3, 1) * 0.35
    V[:, 0] *= k
    V[:, 1] *= k
    V[:, 2] += dz - crumble * 0.7
    p.rough(0.006, 14.0, seed=9)
    for i, f in enumerate(p.F):
        n = face_normal(p.V, f)
        fr, fz = r[f].mean(), z[f].mean()
        if fr < 0.14 and fz > 0.88:
            u = th[f].copy()
            u[u - u[0] > 0.5] -= 1
            u[u - u[0] < -0.5] += 1
            p.UV[i] = L.to_uv(L.CORK['hole'], u, (z[f] - 0.85) / 0.45)
        elif abs(n[2]) > 0.75 and (fz > 1.24 or fz < 0.06):
            key = 'top' if fz > 0.6 else 'bottom'
            sy = 1 if fz > 0.6 else -1
            p.UV[i] = L.to_uv(L.CORK[key], 0.5 + p.V[f, 0] / 1.04, 0.5 + sy * p.V[f, 1] / 1.04)
        else:
            u = th[f].copy()
            if u.max() - u.min() > 0.5:
                u[u < 0.5] += 1
            x0, y0, x1, y1 = L.CORK['side']
            p.UV[i] = np.stack([u * (x1 - x0) / L.SIZE, 1 - (y1 - np.clip(z[f] / 1.3, 0, 1) * (y1 - y0)) / L.SIZE], 1)
    hulls = [disc_hull(0.42, 0, 1.3, 14, r1=0.5)]
    return [p], hulls, 'Bottle cork with lenticels, corkscrew bore (+Z) and wine-stained inner end (-Z). Slot cork is a UV0 atlas.'


# ---------------------------------------------------------------- book
@asset('SM_Book', custom=('bookcloth',), ground=0.4, wear=(3.0, 18.0))
def book():
    parts = []
    W, D, H, c = 7.0, 5.0, 1.3, 0.15
    for i, zc in enumerate((c / 2, H - c / 2)):
        cov = rbox((W, D - 0.08, c), 'bookcloth', r=0.045, sp=(0.07, 0.07, 0.035), k=3, grain=0, center=(0, 0.03, zc))
        planar_atlas(cov, L.BOOK, box_faces('front' if i else 'board', 'board' if i else 'back', 'wrap', 'wrap'))
        V = cov.V
        cx, cy = V[:, 0] / (W / 2), (V[:, 1] - 0.03) / ((D - 0.08) / 2)
        # crushed corners and a lifted front board
        corner = np.clip(np.abs(cx) * 6.0 - 5.0, 0, 1) * np.clip(np.abs(cy) * 4.5 - 3.5, 0, 1)
        V[:, 0] -= np.sign(cx) * 0.09 * corner * (1 + 0.5 * lib.vnoise(V * 9, 3 + i))
        V[:, 1] -= np.sign(cy) * 0.07 * corner
        if i:
            V[:, 2] += 0.14 * np.clip(cx * cy, 0, 1) ** 3
        cov.warp((0, 0, 0.014), 0.5, seed=i).chips(0.05, freq=3.0, seed=i + 3, cover=0.2, c0=4, c1=18)
        parts.append(cov)
        for sx in (-1, 1):  # frayed threads at the open corners
            for k in range(9):
                p0 = np.array((sx * (W / 2 - ur(0.02, 0.2)), D / 2 - ur(0.0, 0.09), zc + ur(-0.06, 0.06)))
                d = np.array((sx * ur(0.02, 0.14), ur(0.01, 0.13), ur(-0.05, 0.05)))
                t = sweep([p0, p0 + d * 0.55 + (0, 0, ur(-0.02, 0.02)), p0 + d], lambda s: 0.0055 * (1 - 0.6 * s), 'bookcloth', nseg=3, cap=False)
                t.UV = [L.to_uv(L.BOOK['board'], np.full(len(f), 0.3), np.full(len(f), 0.5)) for f in t.F]
                t.V[:, 2] = np.clip(t.V[:, 2], 0.01, None)
                parts.append(t)
    # page block: one loop per leaf edge, each leaf waving and sitting proud or shy of its neighbours
    hx, y0, y1 = (W - 0.3) / 2, -D / 2 + 0.1, D / 2 - 0.15
    loop = []
    for a, b, n in (((-hx, y0), (hx, y0), 40), ((hx, y0), (hx, y1), 110), ((hx, y1), (-hx, y1), 150), ((-hx, y1), (-hx, y0), 110)):
        for t in np.linspace(0, 1, n, endpoint=False):
            loop.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    loop = np.array(loop)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[loop, loop[:1]], axis=0), axis=1))]
    N = len(loop)
    out = np.zeros((N, 2))
    for k, (x, y) in enumerate(loop):
        if x >= hx - 1e-6:
            out[k] = (1, 0)
        elif x <= -hx + 1e-6:
            out[k] = (-1, 0)
        elif y >= y1 - 1e-6:
            out[k] = (0, 1)
    leaves, z0, z1 = 40, c - 0.01, H - c + 0.01
    dz = (z1 - z0) / leaves
    rows = []  # (z, offset, v)
    for k in range(leaves):
        rows += [(k, 0.12, -0.01), (k, 0.5, 0.006), (k, 0.88, -0.006)]
    rows.append((leaves, 0.0, -0.022))
    rows = [(0, 0.0, -0.022)] + rows
    V = []
    for k, frac, off in rows:
        zz = z0 + (k + frac) * dz
        P = np.stack([s[:N] * 1.3, np.full(N, k * 2.37), np.zeros(N)], 1)
        wav = lib.vnoise(P, 31) * 0.55 * dz + lib.vnoise(P * (0.3, 1, 1), 33) * 0.3 * dz
        proud = 0.026 * lib.vnoise(P * (0.45, 1, 1), 35) + 0.014 * lib.vnoise(P * 3.0, 37)
        swell = 0.07 * math.sin(math.pi * (zz - z0) / (z1 - z0))
        o = off + proud * (0 < k < leaves)
        xy = loop + out * (o + np.where(out[:, 1] > 0, -swell, swell * 0.4) )[:, None]
        V += [(xy[i, 0], xy[i, 1], zz + wav[i] * (0 < k < leaves)) for i in range(N)]
    V = np.array(V)
    F, UV = [], []
    for j in range(len(rows) - 1):
        for i in range(N):
            i2 = (i + 1) % N
            F.append([j * N + i, j * N + i2, (j + 1) * N + i2, (j + 1) * N + i])
            u = np.array([s[i], s[i + 1], s[i + 1], s[i]]) / s[-1]
            vj = np.array([V[j * N + i, 2], V[j * N + i2, 2], V[(j + 1) * N + i2, 2], V[(j + 1) * N + i, 2]])
            UV.append(L.to_uv(L.BOOK['pages'], u, (vj - z0) / (z1 - z0)))
    parts.append(lib.Part(V, F, UV, 'bookcloth'))
    # rounded spine with raised bands
    a = np.linspace(-math.pi / 2, math.pi / 2, 36)
    xs = np.linspace(-W / 2, W / 2, 200)
    grid = np.array([[(x, -D / 2 + 0.12 - 0.3 * math.cos(t), H / 2 + (H / 2 - c / 2) * math.sin(t)) for t in a] for x in xs])
    for i, x in enumerate(xs):
        g = sum(math.exp(-((x - xb) / 0.065) ** 2) for xb in (-2.95, -2.55, 2.55, 2.95))
        grid[i, :, 1] -= 0.06 * g * np.cos(a) ** 0.3
        grid[i, :, 1] += 0.018 * float(lib.vnoise(np.array([[x * 2.2, 0.0, 0.0]]), 41)[0]) * np.cos(a)
    spine = sheet(grid, 0.11, 'bookcloth')
    grid_atlas(spine, len(xs), len(a), L.BOOK, 'spine', 'board', 'wrap')
    n = len(xs) * len(a)
    if spine.V[:n, 1].mean() > spine.V[n:2 * n, 1].mean():  # outward face must carry the title
        grid_atlas(spine, len(xs), len(a), L.BOOK, 'board', 'spine', 'wrap')
        for k, f in enumerate(spine.F):
            ids = np.array(f)
            if ((ids >= n) & (ids < 2 * n)).all():
                spine.UV[k] = L.to_uv(L.BOOK['spine'], ((ids - n) // len(a)) / (len(xs) - 1), ((ids - n) % len(a)) / (len(a) - 1))
    spine.chips(0.04, freq=3.5, seed=8, cover=0.16, c0=4, c1=20)
    parts.append(spine)
    ribbon = lib.smooth_path([(1.2, -1.6, H / 2 + 0.06), (1.3, 1.4, H / 2 + 0.04), (1.42, 2.42, H / 2 - 0.05), (1.5, 2.72, 0.5), (1.75, 3.0, 0.05), (2.3, 3.25, 0.035)], 14)
    rb = sweep(ribbon, 1.0, 'bookcloth', cs=lib.rect_cs(0.34, 0.035, 0.012), sp=0.06, up=(1, 0, 0))
    rb.UV = [L.to_uv(L.BOOK['ribbon'], rb.V[f, 1] / 6 + 0.4, (rb.V[f, 0] - 1.0) / 1.5) for f in rb.F]
    parts.append(rb)
    hulls = [box_hull(0, -0.05, H / 2, W, D + 0.1, H)]
    low = min(p.V[:, 2].min() for p in parts)
    for p in parts:
        p.V[:, 2] -= low
    return parts, hulls, 'Worn cloth book lying flat, spine with gilt title toward -Y, ribbon marker. Slot bookcloth is a UV0 atlas.'


# ---------------------------------------------------------------- matchbox
@asset('SM_Matchbox', custom=('matchbox',), ground=0.12, wear=(4.0, 22.0))
def matchbox():
    parts = []
    Lx, W, H, t = 1.75, 1.15, 0.5, 0.035

    def plate(size, center, faces, sp=0.04, chip=0.016):
        p = rbox(size, 'matchbox', r=0.011, sp=(sp, sp, sp), k=2, grain=0, center=center)
        planar_atlas(p, L.MATCH, faces)
        p.warp(0.006, 2.5, seed=3).chips(chip, freq=7, cover=0.22, c0=6, c1=36)
        parts.append(p)
        return p

    every = lambda name: box_faces(name, name, name, name)
    plate((Lx, W, t), (0, 0, t / 2), box_faces('paper', 'bottom', 'end', 'paper'))
    top = plate((Lx, W, t), (0, 0, H - t / 2), box_faces('label', 'card', 'side', 'paper'), sp=0.03)
    top.V[:, 2] -= 0.016 * np.exp(-((top.V[:, 0] - 0.2) ** 2 + top.V[:, 1] ** 2) / 0.12)
    for s in (-1, 1):
        plate((Lx, t, H - 2 * t + 0.02), (0, s * (W / 2 - t / 2), H / 2), box_faces('paper', 'card', 'striker', 'paper'), sp=0.03)
    off = 0.55
    iw, ih = W - 2 * t - 0.03, H - 2 * t - 0.03
    plate((Lx - 0.05, iw, 0.03), (off, 0, t + 0.026), every('card'))
    for s in (-1, 1):
        plate((Lx - 0.05, 0.03, ih), (off, s * (iw / 2 - 0.016), t + ih / 2 + 0.012), box_faces('paper', 'card', 'card', 'end'))
        plate((0.035, iw - 0.05, ih - 0.02), (off + s * (Lx / 2 - 0.045), 0, t + ih / 2 + 0.008), box_faces('paper', 'card', 'card', 'end'))
    for i in range(16):
        y = -iw / 2 + 0.1 + (i % 9) * (iw - 0.2) / 8 + ur(-0.02, 0.02)
        z = 0.13 + 0.078 * (i // 9) + ur(0, 0.02)
        x = off + 0.02 + ur(-0.04, 0.03)
        ang = ur(-0.035, 0.035)
        s = rbox((1.45, 0.07, 0.07), 'matchbox', r=0.01, sp=(0.12, 0.035, 0.035), k=1, grain=0, center=(x, y, z))
        planar_atlas(s, L.MATCH, every('wood'))
        s.rot('Z', ang, (x, y, z))
        head = lathe([(0.052 * math.sin(a), -0.078 * math.cos(a)) for a in np.linspace(0, math.pi, 14)], 'matchbox', n=18, sp=0, do_fillet=False)
        head.UV = [L.to_uv(L.MATCH['head'], u[:, 0] % 1.0, u[:, 1] * 4 % 1.0) for u in head.UV]
        head.rough(0.003, 40.0, seed=i).rot('Y', math.pi / 2).move(x + 0.74, y, z).rot('Z', ang, (x, y, z))
        parts += [s, head]
    # torn flaps of printed paper lifting from the sleeve
    for cx, cy, sx, sy, lift, zz in ((-0.875, -0.575, 1, 1, 0.04, H),):  # one lifted tear; three read as photo corners
        ns, nt = 12, 12
        M = np.zeros((ns, nt, 3))
        for i, u in enumerate(np.linspace(0, 1, ns)):
            for j, v in enumerate(np.linspace(0, 1, nt)):
                reach = 0.15 * (1 - u * 0.85) * (1 + 0.25 * float(lib.vnoise(np.array([[u * 9, lift * 90, 0.0]]), 51)[0]))
                q = v * reach
                M[i, j] = (cx + sx * (u * 0.17), cy + sy * q, zz + 0.006 + lift * (1 - v) ** 2 * (1 - u))
        flap = sheet(M[::(1 if sx * sy > 0 else -1)], 0.008, 'matchbox', rim=1)
        grid_atlas(flap, ns, nt, L.MATCH, 'paper', 'paper', 'paper')
        parts.append(flap)
    hulls = [box_hull(0, 0, H / 2, Lx, W, H), box_hull(Lx / 2 + off / 2 - 0.01, 0, t + ih / 2, off - 0.02, iw, ih + 0.02)]
    parts, hulls, _ = lib.pivot_bottom(parts, hulls)
    return parts, hulls, 'Matchbox, tray out 0.55 toward +X, striker strips on both long sides, own-design label. Slot matchbox is a UV0 atlas.'


# ---------------------------------------------------------------- twine
def _lobes(n=12):
    a = np.linspace(0, TAU, n, endpoint=False)
    r = 1.0 + 0.2 * np.cos(3 * a)
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


@asset('SM_TwineBall', ground=0.5, wear=(6.0, 30.0))
def twine_ball():
    parts = []
    zc = 1.5
    core = lathe([(1.36 * math.sin(a), -1.36 * math.cos(a)) for a in np.linspace(0, math.pi, 36)], 'twine', n=60, sp=0.14, do_fillet=False)
    core.V[:, 2] = core.V[:, 2] * 0.94 + zc
    core.dirt = 0.45
    parts.append(core)
    rng = lib.R()
    cs = _lobes(9)
    axes = []
    while len(axes) < 9:
        ax = rng.normal(size=3)
        ax /= np.linalg.norm(ax)
        if all(abs(ax @ b) < 0.86 for b in axes):
            axes.append(ax)
    for band, ax in enumerate(axes):
        u = np.cross(ax, (0, 0, 1))
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        rr = 1.395 + 0.0165 * band
        for k in range(9):
            off = (k - 4) * 0.137 + ur(-0.012, 0.012)
            cr = math.sqrt(max(0.1, rr * rr - off * off))
            n = int(TAU * cr / 0.072)
            a = np.linspace(0, TAU, n + 1)[:-1]
            wob = 0.016 * np.sin(a * 3 + ur(0, 6)) + 0.006 * np.sin(a * 11 + ur(0, 6))
            path = (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) * cr + ax * (off + wob[:, None])
            path[:, 2] = path[:, 2] * 0.94 + zc
            s = sweep(path, 0.058, 'twine', cs=cs, cap=False, closed=True, twist=TAU / 3 / 0.23)
            parts.append(s)
    low = min(p.V[:, 2].min() for p in parts)
    for p in parts:
        p.V[:, 2] -= low
    zc -= low
    ctrl = [(0.6, -1.1, zc + 0.75), (1.35, -1.25, zc + 0.1), (1.72, -1.0, 0.75), (2.0, -0.5, 0.08), (2.65, -0.55, 0.075), (3.1, -1.25, 0.075),
            (2.65, -1.9, 0.075), (1.95, -1.75, 0.22), (2.05, -1.15, 0.2), (2.75, -1.0, 0.2), (3.55, -0.7, 0.075)]
    tail = lib.smooth_path(ctrl, 14)
    parts.append(sweep(tail, 0.064, 'twine', cs=_lobes(12), sp=0.045, twist=TAU / 3 / 0.2))
    e = tail[-1]
    for i in range(16):  # frayed end: the plies opening up
        d = np.array((ur(0.12, 0.45), ur(-0.2, 0.3), ur(-0.04, 0.12)))
        parts.append(sweep([e - (0.08, -0.03, 0), e + d * 0.5 + (0, 0, ur(-0.02, 0.04)), e + d], lambda s: 0.016 * (1 - 0.75 * s), 'twine', nseg=4, sp=0.05))
    # stray fibres standing off the surface
    for i in range(520):
        if i < 440:
            q = rng.normal(size=3)
            q /= np.linalg.norm(q)
            p0 = q * (1.585 if i % 3 else 1.56)
            p0[2] = p0[2] * 0.94 + zc
        else:
            p0 = tail[int(rng.integers(20, len(tail) - 1))].copy()
            q = rng.normal(size=3)
            q /= np.linalg.norm(q)
            p0 = p0 + q * 0.055
        side = np.cross(q, rng.normal(size=3))
        side /= np.linalg.norm(side)
        ln = ur(0.07, 0.24)
        mid = p0 + (q * 0.45 + side) * ln * 0.5
        end = p0 + (q * ur(0.2, 0.9) + side * ur(0.5, 1.0)) * ln
        h = sweep([p0 - q * 0.02, mid, end], lambda s: 0.0045 * (1 - 0.8 * s), 'twine', nseg=3, cap=False)
        h.V[:, 2] = np.maximum(h.V[:, 2], 0.008)
        parts.append(h)
    hulls = [np.array([(1.56 * math.sin(a) * math.cos(b), 1.56 * math.sin(a) * math.sin(b), zc - 1.49 * math.cos(a))
                       for a in np.linspace(0, math.pi, 8) for b in np.linspace(0, TAU, 12, endpoint=False)])]
    hulls += lib.sweep_hulls(tail, 0.09, seg=0.8, nc=4)
    return parts, hulls, 'Ball of twisted jute twine 3.1 across with a loose frayed tail toward +X. Pivot under the ball.'


# ---------------------------------------------------------------- pot shard with real fracture faces
CLEAN = None  # filled from the terracotta texture: (u0, v0, du, dv) of its least bloomed window


def _clean_window():
    import bpy
    img = bpy.data.images.load(f'{lib.ROOT}/Art/Textures/terracotta/terracotta_BC.png')
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::8, ::8, :3]
    bpy.data.images.remove(img)
    bad = a[..., 2] + 4 * np.maximum(a[..., 1] - 0.55 * a[..., 0], 0)  # bloom is blue-rich, moss is green-rich
    bw, bh = int(bad.shape[1] * 0.25), int(bad.shape[0] * 0.09)
    best = min((float(bad[y:y + bh, x:x + bw].mean()), x, y) for y in range(0, bad.shape[0] - bh, 8) for x in range(0, bad.shape[1] - bw, 8))
    return best[1] / bad.shape[1], best[2] / bad.shape[0], 0.25, 0.09


@asset('SM_PotShard_A', ground=0.25, wear=(4.0, 20.0))
def shard_a():
    d = pot_dims(5.3, 5.05)
    H, Rr, rh, body, base, t = d['H'], d['Rr'], d['rim_h'], d['body'], d['base'], d['t']
    mid = [(0.0, t * 0.6), (base - t * 0.9, t * 0.6), (base - t * 0.45, t * 1.2), (body - t / 2, H - rh - 0.05), (body - t / 2, H - 0.12)]
    P = lib.resample(mid, 0.03)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    Lw = s[-1]
    ns, nt = 110, 80
    band = Rr - (body - t)
    u = np.linspace(0, 1, ns)
    v = np.linspace(0, 1, nt)

    def zig(n, pts, amp):
        x = np.linspace(0, 1, n)
        kx = np.r_[0, np.sort(np.array([ur(0.05, 0.95) for _ in range(pts)])), 1]
        return np.interp(x, kx, [ur(-amp, amp) for _ in kx]) + np.interp(x, np.linspace(0, 1, 15), [ur(-0.014, 0.014) for _ in range(15)])

    j0, j1, jp = zig(nt, 5, 0.1), zig(nt, 5, 0.1), zig(ns, 6, 0.24)
    th0, th1 = 0.0, math.radians(84)
    M = np.zeros((ns, nt, 3))
    T = np.zeros((ns, nt))
    for i in range(ns):
        pa = Lw - 1.0 - 2.1 * max(0, 1 - abs(u[i] - 0.62) / 0.62) ** 0.9 + jp[i]
        for j in range(nt):
            p = pa + (Lw - pa) * v[j]
            r, z = np.interp(p, s, P[:, 0]), np.interp(p, s, P[:, 1])
            th = th0 + j0[j] + (th1 + j1[j] - th0 - j0[j]) * u[i]
            step = float(lib.smooth01(H - rh - 0.03, H - rh + 0.03, np.array(z)))  # crisp shoulder under the rim
            T[i, j] = t + (band - t) * step * (r > 1.9)
            M[i, j] = (r * math.cos(th), r * math.sin(th), z)
    ds, dt = np.gradient(M, axis=0), np.gradient(M, axis=1)
    N = np.cross(ds, dt)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    top, bot = M + N * (T - t / 2)[..., None], M - N * t / 2
    M = (top + bot) / 2
    V = np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)])
    n = ns * nt
    off = (ur(0, 4), ur(0, 4))
    F, UV = [], []
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M[ns // 2], axis=0), axis=1))]
    for i in range(ns - 1):
        for j in range(nt - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            uv = np.array([(u[a] * (Rr * th1), arc[b]) for a, b in q]) + off
            F.append([a * nt + b for a, b in q])
            UV.append(uv)
            F.append([n + a * nt + b for a, b in q[::-1]])
            UV.append(uv[::-1] + (0.37, 0.21))
    skin = lib.Part(V, F, UV, 'terracotta', weld=None)
    # the original lip: a rounded, glazed-smooth join along the rim edge
    lip = []
    for i in range(ns):
        a, b = top[i, nt - 1], bot[i, nt - 1]
        c, h = (a + b) / 2, (a - b) / 2
        o = M[i, nt - 1] - M[i, nt - 2]
        o /= np.linalg.norm(o)
        lip.append([c + h * math.cos(q) + o * math.sin(q) * np.linalg.norm(h) * 0.55 for q in np.linspace(0, math.pi, 9)])
    lip = np.array(lip)
    lf, luv = [], []
    for i in range(ns - 1):
        for k in range(8):
            q = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
            lf.append([a * 9 + b for a, b in q[::-1]])
            luv.append(np.array([(u[a] * Rr * th1, b * 0.07) for a, b in q[::-1]]) + off)
    for i, di in ((0, -1.0), (ns - 1, 1.0)):  # close the ends of the lip
        away = (M[ns - 1, nt - 1] - M[0, nt - 1]) * di
        ring = list(range(i * 9, i * 9 + 9))
        p3 = lip[i]
        if np.cross(p3[4] - p3[0], p3[8] - p3[0]) @ away < 0:
            ring = ring[::-1]
        lf.append(ring)
        luv.append(np.array([(q * 0.04, (q % 5) * 0.05) for q in range(9)]) + off)
    rimpart = lib.Part(lip.reshape(-1, 3), lf, luv, 'terracotta', weld=None)
    # fracture faces: separate vertices (hard arris), stepped and grainy across the wall
    loop = [(i, 0) for i in range(ns)] + [(ns - 1, j) for j in range(1, nt)]
    loop2 = [(0, j) for j in range(nt - 1, -1, -1)]
    u0, v0, du, dv = _clean_window()
    frac = []
    K = 14
    for run in (loop, loop2):
        col, outs = [], []
        for i, j in run:
            a, b = top[i, j], bot[i, j]
            ii, jj = min(max(i, 1), ns - 2), min(max(j, 1), nt - 2)
            o = M[i, j] - M[ii, jj]
            o -= N[i, j] * (o @ N[i, j])
            o /= max(np.linalg.norm(o), 1e-9)
            pts = np.array([a + (b - a) * q / K for q in range(K + 1)])
            w = np.sin(math.pi * np.linspace(0, 1, K + 1)) ** 0.35
            coarse = lib.vnoise(pts * 6.5, 61)
            grit = lib.vnoise(pts * 24.0, 63)
            pts += o * (w * (0.09 * coarse + 0.035 * grit + 0.03 * np.sin(np.linspace(0, 1, K + 1) * math.pi)))[:, None]
            pts += N[i, j] * (w * 0.018 * lib.vnoise(pts * 19.0, 65))[:, None]
            col.append(pts)
            outs.append(o)
        col = np.array(col)
        m = len(run)
        d_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(col[:, K // 2], axis=0), axis=1))]
        tri, tuv, agree = [], [], 0.0
        for c in range(m - 1):
            for q in range(K):
                i0, i1, i2, i3 = c * (K + 1) + q, c * (K + 1) + q + 1, (c + 1) * (K + 1) + q + 1, (c + 1) * (K + 1) + q
                uq = lambda cc, qq: (u0 + du * (1 - abs((d_[cc] / 1.6) % 2 - 1)), v0 + dv * (qq / K))
                uvq = [uq(c, q), uq(c, q + 1), uq(c + 1, q + 1), uq(c + 1, q)]
                for abc in ((0, 1, 2), (0, 2, 3)):
                    f3 = [[i0, i1, i2, i3][x] for x in abc]
                    pa_, pb_, pc_ = (col[k_ // (K + 1), k_ % (K + 1)] for k_ in f3)
                    agree += float(np.cross(pb_ - pa_, pc_ - pa_) @ (outs[c] + outs[c + 1]))
                    tri.append(f3)
                    tuv.append(np.array([uvq[x] for x in abc]) * 4.0)  # preview and engine tile terracotta at 4 m
        flat = col.reshape(-1, 3)
        if agree < 0:  # one winding for the whole run, facing out of the break
            tri, tuv = [f[::-1] for f in tri], [a_[::-1] for a_ in tuv]
        # one vertex per corner gives hard, gritty facets
        fv = np.array([flat[i] for f in tri for i in f])
        part = lib.Part(fv, [[3 * k, 3 * k + 1, 3 * k + 2] for k in range(len(tri))], tuv, 'terracotta', weld=None)
        part.dirt = 0.12
        frac.append(part)
    parts = [skin, rimpart] + frac
    allc = np.concatenate([p.V for p in parts])
    th_mid = math.atan2(allc[:, 1].mean(), allc[:, 0].mean())
    hulls = patch_hulls(lib.Part(V, [], [], 'terracotta', weld=None), ns, nt, 8, 5)
    Rz = np.array(lib.Matrix.Rotation(-th_mid, 3, 'Z'))
    Ry = np.array(lib.Matrix.Rotation(math.pi / 2, 3, 'Y'))
    Mx = Ry @ Rz
    for p in parts:
        p.V = p.V @ Mx.T
    hulls = [h @ Mx.T for h in hulls]
    allc = np.concatenate([p.V for p in parts])
    lo, hi = allc.min(0), allc.max(0)
    shift = np.array((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    for p in parts:
        p.V = p.V + shift
    return parts, [h + shift for h in hulls], 'Broken rim piece of a medium pot, lying hollow side up, raw fracture edges.'


# ---------------------------------------------------------------- salt
def _crystal(size, rng, hopper):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([v.co[i] * (1 + rng.uniform(-0.16, 0.16)) for i in range(3)])
    for _ in range(int(rng.integers(2, 6))):
        n = Vector(rng.choice([-1.0, 1.0], 3) * rng.uniform(0.3, 1.0, 3)).normalized()
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=n * rng.uniform(0.42, 0.66), plane_no=n, clear_outer=True)
        edges = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if hopper:
        big = sorted(bm.faces, key=lambda f: -f.calc_area())[:3]
        for f in big:
            depth = 0.0
            for k in range(2):
                res = bmesh.ops.inset_individual(bm, faces=[f], thickness=0.09, depth=-0.035)
                depth += 0.035
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.022, segments=1, affect='EDGES', profile=0.5)
    bm.verts.index_update()
    faces = [[v.co.copy() for v in f.verts] for f in bm.faces]
    bm.free()
    V, F, UV = [], [], []
    off = rng.uniform(0, 1, 2)
    for poly in faces:
        p = np.array(poly) * size
        nrm = np.cross(p[1] - p[0], p[2] - p[0])
        a = int(np.argmax(np.abs(nrm)))
        uv = p[:, [(a + 1) % 3, (a + 2) % 3]] + off
        F.append(list(range(len(V), len(V) + len(p))))
        V += list(p)
        UV.append(uv)
    return lib.Part(V, F, UV, 'salt', weld=None)


@asset('SM_SaltSpill', collision='complex', custom=('salt',), ground=0.06, wear=(12.0, 60.0))
def salt_spill():
    rng = lib.R()
    parts, placed = [], []
    clusters = [(0.95, 0.0, 0.3, 46), (0.86, 0.5, 0.17, 18), (1.1, -0.45, 0.19, 20), (1.32, 0.22, 0.14, 11)]
    specs = []
    for cx, cy, sp, n in clusters:
        for i in range(n):
            size = float(np.clip(0.028 * math.exp(rng.exponential(0.55)), 0.03, 0.14))
            specs.append((size, cx, cy, sp))
    specs.sort(key=lambda s: -s[0])
    for k, (size, cx, cy, sp) in enumerate(specs):
        x, y = cx + rng.normal(0, sp * 0.55), cy + rng.normal(0, sp * 0.6)
        z = 0.0
        for a, b, zz, r in placed:
            d = math.hypot(x - a, y - b)
            if d < (r + size * 0.5) * 0.85:
                z = max(z, zz + r * 0.75)
        c = _crystal(size, rng, size > 0.075)
        c.rot('Z', rng.uniform(0, TAU)).rot('X', rng.uniform(-0.45, 0.45)).rot('Y', rng.uniform(-0.45, 0.45))
        c.V[:, 2] -= c.V[:, 2].min()
        c.move(x, y, z)
        placed.append((x, y, z + size * 0.3, size * 0.55))
        parts.append(c)
    for k in range(1500):  # crushed dust between and around the crystals
        cx, cy, sp, _ = clusters[int(rng.integers(0, len(clusters)))]
        x, y = cx + rng.normal(0, sp * 1.05), cy + rng.normal(0, sp * 1.1)
        s = float(rng.uniform(0.006, 0.019))
        T = np.array([(1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1)]) * s * 0.5 * rng.uniform(0.6, 1.4, (4, 3))
        fc = [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]
        d = lib.Part(np.array([T[i] for f in fc for i in f]), [[3 * q, 3 * q + 1, 3 * q + 2] for q in range(4)],
                     [np.array(((0, 0), (s, 0), (0, s))) + (x, y) for q in range(4)], 'salt', weld=None)
        d.V[:, 2] -= d.V[:, 2].min()
        d.move(x, y, 0)
        parts.append(d)
    for p in parts:
        p.V[:, 0] -= 1.05
    low = min(p.V[:, 2].min() for p in parts)
    for p in parts:
        p.V[:, 2] -= low
    return parts, [], 'Spilled salt: broken halite cubes 3-14 cm in clumps with dust, lay beside SM_SaltShaker at about +1.05 X. collision: complex. Slot salt tiles 0.5 m.'
