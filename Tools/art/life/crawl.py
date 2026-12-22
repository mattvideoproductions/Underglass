"""Shared animal pieces: lofted bodies, jointed limb meshes, assembly.json."""
import numpy as np, json, os
from core import *
from bits import *

def loft(xs, wy, top, bot, kind, nu=60, nv=64, xpow=None, disp=None, dens=1.0, cy=0.0, **fields):
    """Body of revolution-ish along +X: keys of half width, top z and bottom z against x. Ends closed."""
    xs = np.asarray(xs, float)
    u = samples_capped(nu, .25)
    x = xs[0] + (xs[-1] - xs[0]) * u
    k = lambda v: np.interp(x, xs, v) if len(xs) < 3 else curve1(np.stack([xs, v], 1), x)
    w, t, b = k(wy), k(top), k(bot)
    cap = np.sqrt(np.clip(1 - (1 - np.clip(np.minimum(u, 1 - u) / .14, 0, 1)) ** 2, 0, 1))
    zc = (t + b) / 2; hh = (t - b) / 2 * cap; w = w * cap
    a = np.linspace(0, 2 * np.pi, nv + 1)
    P = np.stack([x[:, None] * np.ones(nv + 1), cy + w[:, None] * np.cos(a), zc[:, None] + hh[:, None] * np.sin(a)], -1)
    if disp is not None:
        N = nz(np.stack([P[..., 0] * 0, np.cos(a) * np.ones((nu, 1)) * np.maximum(hh, 1e-4)[:, None], np.sin(a) * np.ones((nu, 1)) * np.maximum(w, 1e-4)[:, None]], -1))
        d = disp(P, u[:, None] * np.ones(nv + 1), a[None, :] * np.ones((nu, 1)))
        P = P + N * (d * cap[:, None])[..., None]
    P[:, -1] = P[:, 0]
    return Sheet(P, kind, dens, u=u[:, None] * np.ones(nv + 1), ang=a[None, :] * np.ones((nu, 1)), **fields)

def surf_hairs(sheets, n, length, hr, r, kind, slot, lean=(-.6, 0, 0), lift=.8, mask=None, segs=3):
    """n hairs over the given sheets, standing out from their surface."""
    P, N = [], []
    for s in sheets:
        nr = s.outward(s.P.reshape(-1, 3).mean(0))
        P.append(s.P[1:-1].reshape(-1, 3)); N.append(nr[1:-1].reshape(-1, 3))
    P = np.concatenate(P); N = np.concatenate(N)
    if mask is not None:
        m = mask(P, N); P, N = P[m], N[m]
    k = r.choice(len(P), size=n, replace=len(P) < n)
    d = nz(N[k] * lift + np.asarray(lean, float) * (1 - lift) + r.normal(0, .2, (n, 3)))
    return tag(hairs(P[k] - d * hr, d, length * r.uniform(.5, 1.5, n), hr * r.uniform(.7, 1.2, n), hr * .18, kind=kind, segs=segs,
                     bend=np.asarray(lean, float) * .25 + r.normal(0, .12, (n, 3))), slot)

def limb(points, radii, slot, kind, r, nseg=14, spines=0, slen=.05, shr=.003, hair=0, hlen=.03, hhr=.0015, joint=1.12, claw=0.0, bulge=.18, rough=0.0, hairkind=None, spinekind=None):
    """Chain of tapered segments with swollen ends, knuckles, spines, hairs and a two-pronged claw."""
    items = []; pts = [np.asarray(p, float) for p in points]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        r0, r1 = radii[i]
        d = b - a; L = np.linalg.norm(d); T = d / L
        path = [a - T * r0 * .25, a + d * .5, b + T * r1 * .25]
        prof = capr([(0, r0 * .8), (.14, r0), (.45, r0 * (1 - bulge * .4)), (.82, r1 * (1 + bulge)), (1, r1 * .85)], .09, .09)
        disp = None
        if rough:
            disp = lambda P, s, an, r0=r0: (vnoise(P * (2.6 / r0), 5) - .5) * rough * r0
        items.append(tag(tube(path, prof, kind=kind, nring=18, nseg=nseg, disp=disp, up=(0, 0, 1), k=np.full((18, nseg + 1), i)), slot))
        if i:
            items.append(tag(ellipsoid(a, (r0 * joint,) * 3, kind, 8, 10, k=i + .5), slot))
        up = nz(np.cross(np.cross(T, (0, 0, 1.0)) if abs(T[2]) < .95 else (0, 1.0, 0), T))
        side = np.cross(T, up)
        for n, ln, hr, kk in ((spines, slen, shr, spinekind or kind + '_spine'), (hair, hlen, hhr, hairkind or kind + '_hair')):
            if not n: continue
            s = r.uniform(.08, .96, n); an = r.uniform(0, 6.283, n)
            o = up * np.cos(an)[:, None] + side * np.sin(an)[:, None]
            rad = r0 + (r1 - r0) * s
            roots = a + d * s[:, None] + o * (rad * .85)[:, None]
            items.append(tag(hairs(roots, o + T * r.uniform(.4, 1.3, n)[:, None], ln * r.uniform(.6, 1.35, n), hr, hr * .15, kind=kk, segs=3, bend=T * .25), slot))
    if claw:
        a, b = pts[-2], pts[-1]; T = nz(b - a); side = nz(np.cross(T, (0, 0, 1.0)))
        for sg in (-1, 1):
            p0 = b; p1 = b + T * claw * .6 + side * sg * claw * .45 + np.array((0, 0, claw * .12)); p2 = b + T * claw * .75 + side * sg * claw * .7 - np.array((0, 0, claw * .42))
            items.append(tag(tube([p0, p1, p2], lambda s: claw * .17 * (1 - .9 * s), kind=kind + '_claw', nring=8, nseg=6), slot))
    return items

class Asm:
    def __init__(s): s.e = []
    def add(s, part, mesh, parent, pos, axis=(0, 0, 1), rot=(0, 0, 0), mirror=False, **kw):
        s.e.append(dict(part=part, mesh=mesh, parent=parent, joint_position_m=[round(float(x), 4) for x in pos],
                        joint_axis=[round(float(x), 4) for x in axis], rest_rotation_deg=[round(float(x), 2) for x in rot], mirror=mirror, curl_deg=0.0, **kw))
    def pair(s, part, mesh, parent, pos, axis=(0, 0, 1), rot=(0, 0, 0), **kw):
        """Left (+Y) as given, right mirrored."""
        s.add(part + '_L', mesh, parent[0] if isinstance(parent, tuple) else parent, pos, axis, rot, False, **kw)
        s.add(part + '_R', mesh, parent[1] if isinstance(parent, tuple) else parent, (pos[0], -pos[1], pos[2]), (axis[0], -axis[1], -axis[2]) if axis[2] else (-axis[0], axis[1], -axis[2]), (-rot[0], rot[1], -rot[2]), True, **kw)
    def save(s, animal):
        path = f'{EXPORT}/assembly.json'
        d = json.load(open(path)) if os.path.exists(path) else {}
        d[animal] = s.e
        json.dump(d, open(path, 'w'), indent=1)

def joint_part(name, items, notes, hull_r=None, pivot=(0, 0, 0)):
    V = np.concatenate([(i.P if isinstance(i, Sheet) else i.V).reshape(-1, 3) for i in items if not getattr(i, 'kind', '').endswith(('hair', 'spine'))])
    return P_(name, items, [cloudpts(V, 40)], pivot=pivot, collision='convex', notes=notes).localise()
