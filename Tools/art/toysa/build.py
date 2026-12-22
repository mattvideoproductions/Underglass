"""The toysa lane's meshes. bash Tools/blender.sh Tools/art/toysa/build.py
Units as the props lane: 1 = 100 uu, Z up, +X forward (UE mirrors Y)."""
import bpy, sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'props'))
import lib
from lib import Part, lathe, sweep, slab, rbox, smooth_path, ur, TAU
lib.EXPORT = os.path.join(lib.ROOT, 'Art', 'Export', 'toysa')

POT_R = [.56, .50, .44, .39, .34]
POT_H = [1.05, .93, .83, .73, .64]
TUNE = [3, 1, 4, 0, 2]          # pitch index in play order; the batten's notch heights say the same

def rot(p, axis, ang, c=(0, 0, 0)):
    p.rot(axis, ang, c); return p

def patch(wall, th0, z0, rad, mat, lift, lump, seed, nr=6, ns=30):
    """An irregular crust or blob of paint lying on a surface of revolution r = wall(z)."""
    g = np.random.default_rng(seed)
    a = np.linspace(0, TAU, ns, endpoint=False)
    edge = 1 + sum(g.uniform(.06, .22) / (k - 1) * np.sin(k * a + g.uniform(0, TAU)) for k in (2, 3, 5, 7))
    V, UV = [], []
    for i in range(nr + 1):
        f = i / nr
        for j in range(ns):
            u, v = math.cos(a[j]) * rad * f * edge[j], math.sin(a[j]) * rad * f * edge[j]
            z = z0 + v; r0 = wall(z); th = th0 + u / max(r0, .1)
            r = r0 + lift * (1 - f ** 4) + .0015 + (lump * g.uniform(0, 1) * (1 - f ** 2) if i < nr else 0)
            V.append((r * math.cos(th), r * math.sin(th), z)); UV.append((u + seed * .13, v))
    F, U = [], []
    for i in range(nr):
        for j in range(ns):
            q = [i * ns + j, (i + 1) * ns + j, (i + 1) * ns + (j + 1) % ns, i * ns + (j + 1) % ns]
            if i == 0:
                q = [0, q[1], q[2]]
            F.append(q); U.append([UV[k] for k in q])
    return Part(V, F, U, mat, weld=None if nr == 0 else 1e-5)

def pot(k):
    rr, h = POT_R[k], POT_H[k]; rt = rr * .68; lip = .15 * h; w = .06
    prof = [(.075, -.0), (rt * .72, .012), (rt, -.02), (rt * 1.04, -.08), (rr * .93, -h + lip + .01), (rr * 1.04, -h + lip), (rr * 1.05, -h + .015), (rr * 1.0, -h),
            (rr - w, -h), (rr - w * 1.25, -h + lip), (rt - w * .8, -w * 2.0), (rt - w * 2, -w * 1.2), (.075, -w * 1.2)]
    p = lathe(prof, 'terracotta', n=96, sp=.05, rad=.025, closed=True)
    p.warp(.006, 2.5, seed=k + 3); p.rough(.004, 9, seed=k + 9)
    # chips knocked out of the lip: two or three bites, deeper in the middle, with a broken edge
    g = np.random.default_rng(40 + k)
    V = p.V; th = np.arctan2(V[:, 1], V[:, 0]); low = np.clip((-h + lip * .8 - V[:, 2]) / (lip * .8) + 1e-9, 0, 1)
    for _ in range(3):
        c, half, deep = g.uniform(0, TAU), g.uniform(.10, .28), g.uniform(.05, .13)
        d = np.abs((th - c + math.pi) % TAU - math.pi)
        bite = np.clip(1 - d / half, 0, 1) ** .6 * deep * (1 + .35 * lib.vnoise(V * 22, k))
        V[:, 2] = np.where((V[:, 2] < -h + bite) & (bite > 0), -h + bite, V[:, 2])
    parts = [p]
    def wall(z):
        return float(np.interp(z, [-h, -h + lip - .005, -h + lip + .01, -.08, -.02], [rr * 1.05, rr * 1.045, rr * .93, rt * 1.04, rt])) + .004
    paint = f'toy_paint{k + 1}'
    # a brushed ring under the shoulder, gone in places, and one fat dab facing the player
    n = 90
    for th0, th1 in ((0.2, 2.45), (2.75, 4.3), (4.7, 6.2)):
        ts = np.linspace(th0, th1, int((th1 - th0) * 16))
        V2, F, U = [], [], []
        for i, t in enumerate(ts):
            end = min(1, i / 3, (len(ts) - 1 - i) / 3) * .8 + .2
            for j, dz in enumerate((-.5, 0, .5)):
                z = -h * .27 + dz * .085 * end + .008 * math.sin(t * 7 + k)
                r = wall(z) + (.006 if j == 1 else .001)
                V2.append((r * math.cos(t), r * math.sin(t), z))
        for i in range(len(ts) - 1):
            for j in range(2):
                q = [i * 3 + j, (i + 1) * 3 + j, (i + 1) * 3 + j + 1, i * 3 + j + 1]
                F.append(q); U.append([(V2[a][0], V2[a][2] + V2[a][1]) for a in q])
        parts.append(Part(V2, F, U, paint, weld=None))
    parts.append(patch(wall, math.pi, -h * .56, rr * .34, paint, .008, .001, 7 + k))
    for i in range(7):
        t = g.uniform(0, TAU)
        if abs((t - math.pi + math.pi) % TAU - math.pi) < .75:
            t += 1.6
        parts.append(patch(wall, t, -g.uniform(.12, h - lip - .08), g.uniform(.05, .15) * (rr / .5), 'toy_lichen', .012, .012, 100 * k + i))
    # the stick across the drain hole that the twine is tied to
    twig = [(-.2, -.02, .03), (-.07, .0, .045), (.08, .01, .048), (.21, .015, .032)]
    parts.append(sweep(smooth_path(twig, 6), lambda t: .032 + .006 * math.sin(t * 17), 'bark', nseg=10))
    loop = [(.0 + .012 * math.sin(a * 3), .055 * math.cos(a), .045 + .05 * math.sin(a)) for a in np.linspace(0, TAU * 1.9, 46)]
    parts.append(sweep(loop, .013, 'twine', nseg=8))
    hull = np.array([(r * math.cos(a), r * math.sin(a), z) for r, z in ((rr * 1.04, -h), (rr * 1.04, -h + lip), (rt, 0)) for a in np.linspace(0, TAU, 14, endpoint=False)])
    return parts, [hull], 'hanging pot, pivot at the twine knot'

def twine():
    parts = []
    for s in (0, math.pi):
        path = [(.009 * math.cos(s + t * 38), .009 * math.sin(s + t * 38), -t) for t in np.linspace(0, 1, 130)]
        parts.append(sweep(path, .011, 'twine', nseg=7, cap=False))
    return parts, [], 'one metre of two-ply twine hanging from the pivot'

def rod():
    ctrl = [(0, 4.62, -.4), (.02, 4.5, 1.3), (-.01, 4.38, 2.8), (0, 4.12, 3.32), (0, 3.4, 3.45), (.015, 1.7, 3.47), (-.02, 0, 3.43), (.01, -1.7, 3.48), (0, -3.4, 3.45), (0, -4.12, 3.32), (.01, -4.38, 2.8), (-.02, -4.5, 1.3), (0, -4.62, -.4)]
    path = smooth_path(ctrl, 10)
    p = sweep(path, .072, 'iron_paint', nseg=14); p.rough(.006, 14, 3)
    parts = [p]
    for s in (-1, 1):     # a curl bent with pliers at each shoulder
        cur = [(0, s * (4.14 + .30 * (1 - t * .6) * math.sin(t * 5.6)), 3.38 + .30 * (1 - t * .6) * (1 - math.cos(t * 5.6))) for t in np.linspace(0, 1, 40)]
        parts.append(sweep(cur, lambda t: .055 * (1 - .5 * t), 'iron_paint', nseg=10))
    for y, z in ((-3.4, 3.45), (-1.7, 3.475), (0, 3.43), (1.7, 3.475), (3.4, 3.45)):     # binding wire where each pot is tied
        coil = [(.088 * math.cos(a), y + a * .0105 - .12, z + .088 * math.sin(a)) for a in np.linspace(0, TAU * 3.6, 100)]
        parts.append(sweep(coil, .016, 'copper', nseg=8))
    for s in (-1, 1):     # old twine lashed round the feet
        coil = [(.10 * math.cos(a), s * 4.55 + .10 * math.sin(a), .35 + a * .011) for a in np.linspace(0, TAU * 5, 150)]
        parts.append(sweep(coil, .026, 'twine', nseg=8))
    hulls = lib.sweep_hulls(path, .09, seg=.8, nc=6)
    return parts, hulls, 'bent iron rod the chimes hang from, pivot on the ground between its feet'

def batten():
    hw, top = 2.5, 1.0
    out = [(-hw, .02), (-.8, 0), (.9, .015), (hw, 0), (hw + .03, .5), (hw - .02, top)]
    for k in range(5):          # k = order of play, first notch on the player's left (+Y here)
        x = (2 - k) * .95       # outline x turns into +Y below, so run from +x down
        f = .16 + TUNE[k] * .15
        out += [(x + .25, top + ur(-.02, .02)), (x + .17, f + .03), (x + .12, f), (x - .12, f), (x - .17, f + .03), (x - .25, top + ur(-.02, .02))]
    out += [(-hw + .03, top), (-hw - .02, .45)]
    p = slab(out, .11, 'aged_wood', sp=.08, bevel=.018)
    p.rot((0, 0, 1), math.pi / 2)
    p.rough(.004, 7, 5)
    parts = [p]
    for s in (-1, 1):           # lashed to the rod
        for j in range(4):
            y = s * 2.2 + j * .045
            loop = [(.13 * math.cos(a), y + .012 * math.sin(a * 2), .10 + .25 * math.sin(a)) for a in np.linspace(0, TAU, 40)]
            parts.append(sweep(loop, .019, 'twine', nseg=7, cap=False, closed=False))
    return parts, [], 'notched lath, pivot bottom centre'

def peg(k):
    paint = f'toy_paint{k + 1}'
    body = lathe([(0, -.07), (.14, -.07), (.165, -.045), (.165, .05), (.14, .065), (0, .065)], 'bark', n=36, sp=.04, rad=.015)
    face = lathe([(.0, .066), (.118, .066), (.11, .086), (.06, .098), (0, .102)], paint, n=36, sp=.03, rad=.01)
    for p in (body, face):
        p.warp(.006, 8, k + 1); p.rot((0, 1, 0), -math.pi / 2)      # the face looks down -X, at the player
    return [body, face], [], 'painted peg sitting in a notch, pivot at its middle'

def ellipsoid(c, r, mat, nu=18, nv=14, a0=0.0, a1=1.0):
    V, F, U = [], [], []
    for i in range(nv + 1):
        t = math.pi * (a0 + (a1 - a0) * i / nv)
        for j in range(nu + 1):
            f = TAU * j / nu
            V.append((c[0] - r[0] * math.cos(t), c[1] + r[1] * math.sin(t) * math.cos(f), c[2] + r[2] * math.sin(t) * math.sin(f)))
    for i in range(nv):
        for j in range(nu):
            q = [i * (nu + 1) + j, i * (nu + 1) + j + 1, (i + 1) * (nu + 1) + j + 1, (i + 1) * (nu + 1) + j]
            F.append(q); U.append([(V[a][0] * 3 + V[a][1], V[a][2] * 3 + V[a][1]) for a in q])
    return Part(V, F, U, mat)

def elytron(s, openness):
    """One wing case: a thin domed shell hinged at the shoulder. openness 0 closed, 1 spread."""
    ns, nt = 16, 9
    M = np.zeros((ns, nt, 3))
    for i in range(ns):
        u = i / (ns - 1)
        wide = .058 * math.sin(min(1, u * .9 + .12) * math.pi) ** .6
        for j in range(nt):
            v = j / (nt - 1)
            y = s * (v * wide + .002)
            z = .058 - .030 * v ** 2 - .012 * u * u + .006 * math.sin(u * math.pi)
            M[i, j] = (-u * .19, y, z)
    p = lib.sheet(M if s < 0 else M[:, ::-1], .006, 'toy_elytra', rim=2)
    # pale seam and rim, the thing that says beetle
    edge = [tuple(M[i, -1] + np.array((0, 0, .002))) for i in range(ns)]
    e = sweep(edge, .0055, 'toy_margin', nseg=6)
    seam = sweep([tuple(M[i, 0] + np.array((0, 0, .002))) for i in range(ns)], .0028, 'toy_margin', nseg=5)
    out = [p, e, seam]
    hinge = (0, s * .012, .05)
    for q in out:
        q.move(.05, 0, 0)
        if openness:
            rot(q, (1, 0, 0), s * .55 * openness, (.05, hinge[1], hinge[2]))
            rot(q, (0, 0, 1), -s * .75 * openness, (.05, hinge[1], hinge[2]))
            rot(q, (0, 1, 0), .30 * openness, (.05, hinge[1], hinge[2]))
    return out

def firefly(openness):
    parts = [ellipsoid((.115, 0, .016), (.030, .032, .026), 'toy_elytra')]
    for s in (-1, 1):
        parts.append(ellipsoid((.128, s * .026, .022), (.017, .015, .016), 'toy_elytra', 12, 9))
    parts.append(ellipsoid((.078, 0, .034), (.050, .056, .030), 'toy_pronotum', 24, 14))
    parts.append(ellipsoid((.072, 0, .062), (.022, .016, .005), 'toy_elytra', 14, 8))
    # belly: three dark rings then two lit ones
    for i, (x, r) in enumerate(((.030, .048), (-.005, .050), (-.040, .049))):
        parts.append(ellipsoid((x, 0, .004), (.028, r, .034), 'toy_elytra', 18, 10))
    parts.append(ellipsoid((-.082, 0, .000), (.036, .048, .036), 'toy_lantern', 24, 14))
    parts.append(ellipsoid((-.130, 0, .002), (.033, .038, .030), 'toy_lantern', 22, 12))
    for s in (-1, 1):
        parts += elytron(s, openness)
        for j, (x, fx) in enumerate(((.075, .055), (.035, -.005), (-.005, -.075))):
            leg = [(x, s * .028, -.018), (x + fx * .35, s * .082, -.008), (x + fx * .75, s * .100, -.055), (x + fx, s * .116, -.062)]
            parts.append(sweep(smooth_path(leg, 4), lambda t: .0085 * (1 - .6 * t) + .001, 'toy_elytra', nseg=6))
        ant = [(.135, s * .012, .030), (.175, s * .045, .062), (.215, s * .085, .060), (.245, s * .12, .040)]
        parts.append(sweep(smooth_path(ant, 5), lambda t: .006 * (1 - .4 * t) + .001 * (int(t * 14) % 2), 'toy_elytra', nseg=6))
    return parts, [], 'firefly, pivot at the thorax, faces +X'

def wings():
    parts = []
    for s in (-1, 1):
        ns, nt = 12, 6
        V, F, U = [], [], []
        for i in range(ns):
            u = i / (ns - 1); wide = .075 * math.sin(min(1, u * .82 + .1) * math.pi) ** .7
            for j in range(nt):
                v = j / (nt - 1) - .5
                V.append((.045 - u * .09 + v * wide * 1.6, s * (.02 + u * .215), .05 + u * .075 - .01 * v * v))
        for i in range(ns - 1):
            for j in range(nt - 1):
                q = [i * nt + j, (i + 1) * nt + j, (i + 1) * nt + j + 1, i * nt + j + 1]
                if s < 0:
                    q = q[::-1]
                F.append(q); U.append([((a // nt) / (ns - 1), (a % nt) / (nt - 1)) for a in q])
        parts.append(Part(V, F, U, 'toy_wing', weld=None))
    return parts, [], 'flight wings, both'

def jartie():
    parts = []
    a = np.linspace(0, TAU * 3.3, 300)
    coil = [(1.55 * math.cos(t), 1.55 * math.sin(t), 4.78 + .052 * t / TAU * 3 + .012 * math.sin(t * 5)) for t in a]
    parts.append(sweep(coil, .062, 'twine', nseg=8))
    knot = [(-1.62 - .08 * math.sin(3 * t), .12 * math.sin(2 * t), 4.95 + .1 * math.cos(t)) for t in np.linspace(0, TAU, 40)]
    parts.append(sweep(knot, .06, 'twine', nseg=8))
    for s in (-1, 1):
        tail = [(-1.64, s * .05, 4.92), (-1.9, s * .3, 4.7), (-2.0, s * .55, 4.35), (-1.98, s * .8, 4.1)]
        parts.append(sweep(smooth_path(tail, 8), lambda t: .055 if t < .9 else .08, 'twine', nseg=8))
    return parts, [], 'twine round the jar neck, jar local frame'

def jarlabel():
    ns, nt = 60, 24
    V, F, U = [], [], []
    g = np.random.default_rng(3)
    for i in range(ns):
        u = i / (ns - 1); th = math.radians(-52 + 100 * u)
        for j in range(nt):
            v = j / (nt - 1)
            torn = (g.uniform(-.05, .02) if j in (0, nt - 1) else 0)
            z = 1.45 + v * 1.85 + torn + (.03 * math.sin(u * 11) if j in (0, nt - 1) else 0)
            curl = .16 * max(0, (u - .86) / .14) ** 2 * (1 if v > .5 else .35)
            r = 1.818 + curl
            V.append((r * math.cos(th), r * math.sin(th), z))
    for i in range(ns - 1):
        for j in range(nt - 1):
            q = [i * nt + j, (i + 1) * nt + j, (i + 1) * nt + j + 1, i * nt + j + 1]
            F.append(q); U.append([((a % nt) / (nt - 1), (a // nt) / (ns - 1)) for a in q])
    return [Part(V, F, U, 'toy_label', weld=None)], [], 'paper label, jar local frame'

A = {}
for k in range(5):
    A[f'SM_ToyPot{k + 1}'] = (lambda k=k: pot(k), 'convex', dict(ground=.12, wear=(3.0, 18.0), moss_freq=1.3))
    A[f'SM_ToyPeg{k + 1}'] = (lambda k=k: peg(k), 'none', dict(ground=.05))
A.update(SM_ToyTwine=(twine, 'none', dict(ground=.01)), SM_ToyRod=(rod, 'convex', dict(ground=1.1)), SM_ToyBatten=(batten, 'none', dict(ground=.1)),
         SM_ToyFirefly=(lambda: firefly(1.0), 'none', dict(ground=.005)), SM_ToyFireflyRest=(lambda: firefly(0.0), 'none', dict(ground=.005)),
         SM_ToyWings=(wings, 'none', dict(ground=.005)), SM_ToyJarTie=(jartie, 'none', dict(ground=.2)), SM_ToyJarLabel=(jarlabel, 'none', dict(ground=.6)))
os.makedirs(lib.EXPORT, exist_ok=True)
man = []
for name, (fn, col, opts) in A.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib.Ctx.start(name)
    parts, hulls, notes = fn()
    e = lib.export_asset(name, parts, hulls, col, (), notes, opts)
    man.append(e)
    print('BUILT', name, e['tris'], e['size_m'], e['ucx'], flush=True)
json.dump(man, open(os.path.join(lib.EXPORT, 'manifest.json'), 'w'), indent=1)
print('BUILD DONE', len(man))
