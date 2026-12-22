"""Lane check (not the gate): is the collision honest?  blender -b --factory-startup -P Tools/art/props/check_ucx.py
out   = how far render vertices stick out of every hull (99th percentile, m): the ball would sink in that much.
float = share of exposed hull surface more than 0.35 m from any render surface: invisible wall.
inside= for hollow things, clearance (m) from the listed interior point to the nearest hull; needs >= 0.5."""
import bpy, os, sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
D = f'{ROOT}/Art/Export/props'
man = {e['name']: e for e in json.load(open(f'{D}/manifest.json'))}
# interior points in asset space where the 1 m ball must be able to sit
INSIDE = {'SM_PotLarge': (0, 0, 2.0), 'SM_PotMedium': (0, 0, 1.6), 'SM_PotSmall': (0, 0, 1.2), 'SM_Jar': (0, 0, 2.0),
          'SM_Cloche': (0, 0, 3.0), 'SM_Teacup': (-0.43, 0, 1.0), 'SM_WateringCan': (-1.5, 0, 2.0), 'SM_PipeStraight': (0, 0, 0.86),
          'SM_PipeElbow': (-1.3, -1.17, 0.86), 'SM_PipeTee': (0, -1.07, 0.86), 'SM_Crate': (0, 0, 1.2), 'SM_Lantern': (0, -0.2, 3.2), 'SM_PotShard_B': (0, 0, 0.52)}
rng = np.random.default_rng(1)
for name, e in man.items():
    if e['collision'] == 'complex':
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f'{D}/{name}.fbx')
    obs = [o for o in bpy.context.scene.collection.all_objects if o.type == 'MESH']

    def world(o):
        M = np.array(o.matrix_world)
        v = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get('co', v)
        return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]

    ob = [o for o in obs if not o.name.startswith('UCX_')][0]
    V = world(ob)
    hulls = []
    for o in obs:
        if not o.name.startswith('UCX_'):
            continue
        H = world(o)
        o.data.calc_loop_triangles()
        T = np.array([t.vertices for t in o.data.loop_triangles])
        p = H[T]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        L = np.linalg.norm(n, axis=1)
        p, n = p[L > 1e-9], n[L > 1e-9] / L[L > 1e-9][:, None]
        c = H.mean(0)
        flip = np.einsum('ij,ij->i', n, p[:, 0] - c) < 0
        n[flip] *= -1
        hulls.append((n, np.einsum('ij,ij->i', n, p[:, 0]), p, L[L > 1e-9] / 2))

    def depth(P):
        best = np.full(len(P), 1e9)
        for n, d, _, _ in hulls:
            best = np.minimum(best, (P @ n.T - d).max(1))
        return best

    S = V[::max(1, len(V) // 20000)]
    out = float(np.percentile(np.maximum(depth(S), 0), 99))
    me = ob.data
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [list(q.vertices) for q in me.polygons])
    area = np.concatenate([h[3] for h in hulls])
    tris = np.concatenate([h[2] for h in hulls])
    pick = rng.choice(len(tris), 3000, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(3000)), rng.random(3000)
    Q = tris[pick, 0] * (1 - r1)[:, None] + tris[pick, 1] * (r1 * (1 - r2))[:, None] + tris[pick, 2] * (r1 * r2)[:, None]
    Q = Q[depth(Q) > -0.02]
    def solid(q):
        votes = 0
        for d in ((0.57, 0.58, 0.58), (-0.71, 0.1, 0.69), (0.13, -0.79, 0.6)):
            d, o, n = Vector(d).normalized(), Vector(q), 0
            while n < 64:
                hit = tree.ray_cast(o, d)
                if hit[0] is None:
                    break
                o, n = hit[0] + d * 1e-4, n + 1
            votes += n % 2
        return votes >= 2

    far = float(np.mean([tree.find_nearest(Vector(q))[3] > 0.35 and not solid(q) for q in Q])) if len(Q) else 0.0
    ins = f"inside {float(depth(np.array([INSIDE[name]], float))[0]):.2f}" if name in INSIDE else ''
    print(f'UCX {name:22s} out {out:5.2f}  float {far * 100:4.0f}%  {ins}', flush=True)
