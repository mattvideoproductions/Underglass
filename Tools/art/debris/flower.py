"""The open moonflower taken apart: core, three petals, two fallen petals and flower.json.
blender -b --factory-startup -P Tools/art/debris/flower.py

moonflower() is copied from Tools/art/flora/plants.py with the same seed and random draws, so stem,
leaves, sepals and stamens are the plant in SM_MoonflowerOpen; petal calls record a placement
instead of adding geometry."""
import bpy, bmesh, sys, os, json, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from mathutils import Matrix
import species as SP
from mesh import Mesh, blade, nz, up_for, compact, UP, noise
import common as C

GOLD = np.radians(137.50776)
def az_vec(a): return np.array([np.cos(a), np.sin(a), 0.0])

# mesh: (shape, length, curl*length, cup, width scale, flute amplitude, atlas cell)
PETALS = {'SM_FlowerPetal_A': ('pA', 2.82, -.5, .55, 1.08, .017),
          'SM_FlowerPetal_B': ('pB', 2.48, -.6, .65, 1.0, .015),
          'SM_FlowerPetal_C': ('pC', 1.70, -.5, .95, .85, .011)}


def core_and_placements(seed=81):
    rng = np.random.default_rng(seed)
    m = Mesh(['flora_moonflower'])
    Cc = SP.ATLAS['moonflower']
    stem = Cc['stem']
    t = np.linspace(0, 1, 40)
    P = np.stack([0.55 * np.sin(t * 2.6) * t + .25 * t * t, 0.3 * np.sin(t * 4.2) * t, 3.5 * t - .25 * t ** 3], 1)
    m.tube(P, np.interp(t, [0, .1, 1], [.2, .15, .105]), 12, stem, d=0, phase=0.1, B=.5, A=0, uspan=4)
    stem_len = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    for i, (f, L) in enumerate([(.10, 2.7), (.24, 2.5), (.40, 2.4), (.57, 2.0), (.74, 1.45), (.86, .9)]):
        node = np.array([np.interp(f, t, P[:, j]) for j in range(3)])
        a = i * GOLD + 0.5
        out = az_vec(a)
        pl = 0.45 + L * .38
        e = node + out * pl + UP * pl * (.5 - f * .2)
        s_ = np.linspace(0, 1, 10)[:, None]
        Q = (1 - s_) ** 2 * node + 2 * (1 - s_) * s_ * (node + out * pl * .4 + UP * pl * .6) + s_ ** 2 * e
        ph, rb = rng.random(), rng.random()
        m.tube(Q, np.linspace(.07, .042, 10), 8, stem, d=f * stem_len, phase=ph, root=node, B=rb)
        d = nz(out + UP * rng.uniform(-.1, .2))
        v = 2 if i in (1,) else 0
        blade(m, 'moonflower', 'mfleaf', L, 40, 33, e - d * .03 * L, d, up_for(d, UP + rng.normal(0, .15, 3)), v, cells=(('leaf', 'f', v), ('leaf', 'b', v)),
              cup=rng.uniform(.12, .3), fold=.08, droop=rng.uniform(.25, .6) / L, wave=(.02, 2.6, rng.random() * 6), th=(0.02, 0.01), relief=(0.016, 0.008),
              d0=f * stem_len + pl, phase=ph, root=node, rnd=rb, twist=rng.normal(0, .1))
    axis = nz(np.array([0.62, -0.08, 0.78]))
    base = P[-1].copy()
    neck = np.array([base + axis * s_ for s_ in np.linspace(-.08, .95, 14)])
    m.tube(neck, np.interp(np.linspace(0, 1, 14), [0, .25, .6, 1], [.11, .2, .15, .24]), 16, stem, d=stem_len, phase=.6, root=base, B=.4)
    heart = base + axis * 0.93
    ex = up_for(axis, np.array([1.0, 0, 0])); ey = np.cross(axis, ex)
    d_head = stem_len + 0.95
    radial = lambda a: ex * np.cos(a) + ey * np.sin(a)
    places = []
    def petal(a, L, el, ring, mesh_name):
        d = nz(radial(a) * np.cos(el) + axis * np.sin(el))
        N = up_for(d, axis)
        rng.random(); rng.random(); rng.random()                      # phase, random, wave
        tw = rng.normal(0, .12); bend = rng.normal(0, .08)
        pos = heart + radial(a) * (.17 - .03 * ring) - axis * (.1 - .05 * ring)
        M = np.stack([d, np.cross(N, d), N], 1)
        M = M @ np.array(Matrix.Rotation(tw * .9, 3, 'X')) @ np.array(Matrix.Rotation(bend * .8, 3, 'Z'))
        places.append((mesh_name, pos, M, L / PETALS[mesh_name][1]))
    for i in range(8):
        a = i * 2 * np.pi / 8 + rng.normal(0, .05)
        petal(a, 2.82 * rng.uniform(.93, 1.04), np.radians(30), 0, 'SM_FlowerPetal_A')
    for i in range(8):
        a = (i + .5) * 2 * np.pi / 8 + rng.normal(0, .06)
        petal(a, 2.48 * rng.uniform(.93, 1.04), np.radians(46), 1, 'SM_FlowerPetal_B')
    for i in range(6):
        a = i * 2 * np.pi / 6 + .3
        petal(a, 1.7 * rng.uniform(.9, 1.1), np.radians(68), 2, 'SM_FlowerPetal_C')
    for i in range(7):                                                # sepals stay on the core
        a = i * 2 * np.pi / 7 + .2
        d = nz(radial(a) * np.cos(np.radians(7)) + axis * np.sin(np.radians(7)))
        L = 2.75 * rng.uniform(.9, 1.05)
        ph, rb = rng.random(), rng.random()
        blade(m, 'moonflower', 'sepal', L, 28, 9, heart + radial(a) * .2 - axis * .15, d, up_for(d, axis), 0, cells=(('sepal', 'f', 0), ('sepal', 'b', 0)),
              cup=1.0, fold=.1, curl=-.25 / L, wave=(.032, 2.8, rng.random() * 6), th=(0.016, 0.01), relief=(0.012, 0.006), d0=d_head, phase=ph, root=heart,
              rnd=rb, twist=rng.normal(0, .12), side_bend=rng.normal(0, .08) / L)
    for i in range(56):
        a = i * GOLD
        f = (i + .5) / 56
        start = heart + radial(a) * .2 * np.sqrt(f) - axis * .05
        ln = rng.uniform(.85, 1.35)
        s_ = np.linspace(0, 1, 10)[:, None]
        end = start + axis * ln + radial(a) * (.15 + .55 * f) * ln
        ctrl = start + axis * ln * .8 + radial(a) * .05
        Q = (1 - s_) ** 2 * start + 2 * (1 - s_) * s_ * ctrl + s_ ** 2 * end
        ph = rng.random()
        m.tube(Q, np.linspace(.016, .009, 10), 5, Cc['filament'], d=d_head, phase=ph, root=start, B=rng.random(), cap=(False, False), R=.2)
        ad = nz(np.cross(axis, radial(a)) + rng.normal(0, .25, 3))
        u_ = np.linspace(0, 1, 7)
        m.tube(end + ad * ((u_ - .5) * .16)[:, None], .008 + .026 * np.sin(np.pi * np.clip(u_, .04, .96)) ** .7, 7, Cc['anther'], d=d_head + ln + .08, phase=ph, root=start, B=rng.random(), cap=(True, True))
    s_ = np.linspace(0, 1, 12)[:, None]
    st = heart + axis * 1.75 + ex * .12
    Q = heart + (st - heart) * s_ + ex * (np.sin(s_ * np.pi) * .1)
    m.tube(Q, np.linspace(.045, .03, 12), 8, Cc['filament'], d=d_head, phase=.3, root=heart, B=.5)
    for i in range(8):
        a = i * 2 * np.pi / 8
        u_ = np.linspace(0, 1, 7)[:, None]
        tip = st + radial(a) * u_ * .26 + axis * (u_ * .2 - u_ * u_ * .08)
        m.tube(tip, np.linspace(.028, .014, 7), 6, Cc['anther'], d=d_head + 1.8, phase=.3, root=heart, B=.6)
    return m, places, d_head


def petal_mesh(shape, L, curl, cup, wsc, flute, seed, d0=0.0, dry=0.0, **kw):
    m = Mesh(['flora_petal'])
    args = dict(cup=cup, fold=.1, curl=curl / L, wave=(.03, 2.8, seed * 1.7), th=(0.024, 0.0075), relief=(0.012, 0.006),
                flute=(flute, 4.0), edge_thin=.72, d0=d0, phase=(seed * .37) % 1, root=(0, 0, 0), rnd=(seed * .61) % 1, dry=dry, wscale=wsc,
                crumple=.008, seed=seed)
    args.update(kw)
    blade(m, 'petal', shape, L, 60, 25, (0, 0, 0), (1, 0, 0), (0, 0, 1), 2, cells=((shape, 'f'), (shape, 'b')), **args)
    return m


def finalize(m, dmax):
    """The part of flora/build.py finalize() the moonflower uses, with the plant-wide distance scale."""
    compact(m)
    P = np.concatenate(m.P); root = np.concatenate(m.root).copy()
    d = np.clip(np.concatenate(m.d) / dmax, 0, 1)
    rad = np.linalg.norm(P, axis=1)
    close = np.clip(1 - rad / (np.percentile(rad, 92) + 1e-6), 0, 1)
    G = np.clip(np.concatenate(m.cav) + 0.75 * close, 0, 1)
    return P, root, d, G


def make_object(name, m, P, root, d, G):
    """As flora/build.py: four UV sets UVMap, UV1, UV2, UV3 and Col."""
    col = np.stack([np.concatenate(m.R), G, np.concatenate(m.B), np.concatenate(m.A)], 1)
    uv1 = np.stack([d, np.concatenate(m.phase)], 1)
    uv2 = root[:, :2]; uv3 = np.stack([root[:, 2], np.zeros(len(P))], 1)
    ob = C.new_object(name, P, m.F)
    me = ob.data
    assert len(me.polygons) == len(m.F)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    uv0 = np.array([u for f in m.UV for u in f], np.float32)
    for nm, data in (('UVMap', uv0), ('UV1', uv1[lv]), ('UV2', uv2[lv]), ('UV3', uv3[lv])):
        layer = me.uv_layers.new(name=nm, do_init=False)
        layer.data.foreach_set('uv', np.ascontiguousarray(data, np.float32).ravel())
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    ca.data.foreach_set('color', np.ascontiguousarray(col[lv], np.float32).ravel())
    for s in m.slots: me.materials.append(C.mat(s))
    me.polygons.foreach_set('material_index', np.array(m.M, np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if m.sharp:
        ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
        flags = np.array([(min(a, b), max(a, b)) in m.sharp for a, b in ev.tolist()])
        attr = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
        attr.data.foreach_set('value', flags)
    return ob


def write(name, ob, hulls, note, collision='convex'):
    hobs = []
    for i, h in enumerate(hulls):
        V, F = C.hull_data(h)
        hobs.append(C.new_object(f'UCX_{name}_{i:02d}', V, F))
    bpy.ops.export_scene.fbx(filepath=f'{C.OUT}/{name}.fbx', use_selection=False, object_types={'MESH'}, global_scale=1.0,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='OFF', colors_type='LINEAR', add_leaf_bones=False, bake_anim=False)
    e = C.entry(name, ob, hulls, note, custom=('flora_petal', 'flora_moonflower'), collision=collision)
    C.record(e)
    print(f"FLOWER {name:20s} tris {e['tris']:6d} size {e['size_m']} ucx {len(hulls)}", flush=True)


def petal_hulls(V, k=3):
    lo, hi = V[:, 0].min(), V[:, 0].max()
    edges = np.linspace(lo, hi, k + 1)
    return [C.shrink_hull(C.decimate_points(V[(V[:, 0] >= edges[i] - .03) & (V[:, 0] <= edges[i + 1] + .03)], 48), .012) for i in range(k)]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    core, places, d_head = core_and_placements()
    dmax = max(float(np.concatenate(core.d).max()), d_head + max(PETALS[n][1] * s for n, _, _, s in places))
    # core
    P, root, d, G = finalize(core, dmax)
    floor = 0.035
    def soft(q):
        q = q.copy(); low = q[..., 2] < floor
        q[..., 2] = np.where(low, floor * np.exp(np.minimum(q[..., 2] - floor, 0) / floor * 0.35), q[..., 2])
        return q
    ob = make_object('SM_FlowerCore', core, soft(P), soft(root), d, G)
    write('SM_FlowerCore', ob, [], 'Moonflower without its petals: stem, leaves, sepals, stamens, style. Add petals from Art/Export/debris/flower.json.', 'complex')
    # attached petals
    for k, (name, (shape, L, curl, cup, wsc, flute)) in enumerate(PETALS.items()):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        m = petal_mesh(shape, L, curl, cup, wsc, flute, 3 + k, d0=d_head)
        P, root, d, G = finalize(m, dmax)
        y = np.clip(P[:, 0] / L, 0, 1)
        G = np.clip(np.concatenate(m.cav) + .75 * np.clip(1 - y * 2.2, 0, 1), 0, 1)
        ob = make_object(name, m, P, root, d, G)
        write(name, ob, petal_hulls(C.coords(ob.data)), 'Single petal, pivot at its attachment, extends along +X, cupped toward +Z.')
    # fallen petals: curled, browned, resting on the ground
    for name, shape, L, seed, kw in (('SM_PetalLoose_A', 'pL1', 2.45, 11, dict(cup=1.3, curl=.55, twist=.55, roll=1.7, side_bend=.22)),
                                     ('SM_PetalLoose_B', 'pL2', 2.05, 12, dict(cup=1.0, curl=.95, twist=-.4, roll=1.0, side_bend=-.3))):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        cup, curl = kw.pop('cup'), kw.pop('curl')
        sb = kw.pop('side_bend')
        m = petal_mesh(shape, L, curl, cup, 1.0, .014, seed, dry=.7, side_bend=sb / L, **dict(kw, crumple=.03, wave=(.06, 3.4, seed)))
        compact(m)
        P = np.concatenate(m.P)
        # let it lie down: long axis on X, flattest direction up, hollow side up
        c = P.mean(0)
        _, _, Vt = np.linalg.svd(P - c, full_matrices=False)
        ex, ez = Vt[0] * np.sign(Vt[0][0]), Vt[2] * np.sign(Vt[2][2])
        R = np.stack([ex, np.cross(ez, ex), ez])
        P = (P - c) @ R.T
        m.P = [P]
        for k_ in ('d', 'phase', 'root', 'R', 'B', 'A', 'cav'): setattr(m, k_, [np.concatenate(getattr(m, k_))])
        shift = np.array([(P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 1].min() + P[:, 1].max()) / 2, P[:, 2].min()])
        P = P - shift
        root = np.zeros_like(P)
        d = np.clip(np.concatenate(m.d) / max(np.concatenate(m.d).max(), 1e-6), 0, 1)
        G = np.clip(np.concatenate(m.cav) + .5 * np.clip(1 - P[:, 2] / .35, 0, 1), 0, 1)
        ob = make_object(name, m, P, root, d, G)
        V = C.coords(ob.data)
        write(name, ob, petal_hulls(V), 'Fallen petal, curled and browned, pivot bottom centre.')
    # placements
    out = []
    for name, pos, M, s in places:
        e = Matrix(M.tolist()).to_euler('XYZ')
        out.append(dict(mesh=name, pos_m=[round(float(x), 4) for x in pos], rot_euler_deg_xyz=[round(math.degrees(a), 3) for a in e], scale=round(float(s), 4)))
    json.dump(out, open(f'{C.OUT}/flower.json', 'w'), indent=1)
    C.write_manifest()
    print('FLOWER placements', len(out))

main()
