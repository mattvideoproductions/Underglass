"""Sheets for the loose things and the rebuilt flower (run through preview.py)."""
import json, math
import numpy as np
import preview as P
import common as C

def layout(rows, path, el=40, gap=.7, **kw):
    P.start()
    pts = []
    y = 0.0
    for row in rows:
        obs = [(P.load(n), rz) for n, rz in row]
        dims = []
        for o, rz in obs:
            v = C.coords(o.data); a = math.radians(rz)
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            w = v @ R.T
            dims.append((w.min(0), w.max(0), w[::11]))
        W = sum(d[1][0] - d[0][0] for d in dims) + gap * (len(dims) - 1)
        depth = max(d[1][1] - d[0][1] for d in dims)
        x = -W / 2
        for (o, rz), (lo, hi, w) in zip(obs, dims):
            off = np.array([x - lo[0], y - depth / 2 - (lo[1] + hi[1]) / 2, -lo[2]])
            o.location = off; o.rotation_euler.z = math.radians(rz)
            pts += (w + off).tolist()
            x += hi[0] - lo[0] + gap
        y -= depth + gap
    lo, hi = np.min(pts, 0), np.max(pts, 0)
    pts += P.ball(lo[0] - .2 if lo[0] < -6 else lo[0] - .9, (lo[1] + hi[1]) / 2)
    P.shoot(path, pts, el=el, **kw)

def loose1():
    layout([[('SM_Acorn', 15), ('SM_SeedSunflower', 25), ('SM_SeedBean', -20), ('SM_SeedPumpkin', 30)],
            [('SM_BarkChip_C', 8), ('SM_BarkChip_B', -18), ('SM_BarkChip_A', 25), ('SM_MossClump', 0)],
            [('SM_Pebble_D', 10), ('SM_Pebble_C', 40), ('SM_Pebble_B', -15), ('SM_Pebble_A', 20), ('SM_Perlite_B', 0), ('SM_Perlite_A', 0)]],
           f'{P.PV}/loose_1.png', width=1280, height=900)

def loose2():
    layout([[('SM_Pencil', 8), ('SM_Coin', 0)],
            [('SM_Splinter_B', -10), ('SM_Match', 14), ('SM_Splinter_A', 22), ('SM_ShellSmall', 0)],
            [('SM_Key', 12), ('SM_Screw', -20), ('SM_Nail', 18), ('SM_Button', 0), ('SM_HexNut', 10)]],
           f'{P.PV}/loose_2.png', width=1280, height=900, el=48)

def flower():
    """Left: SM_FlowerCore + 22 petals placed from flower.json. Right: the parts laid out."""
    import bpy
    from mathutils import Euler, Vector
    P.start()
    pts = []
    yaw = math.radians(-62)
    spec = json.load(open(f'{C.OUT}/flower.json'))
    Rz = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
    origin = np.array([-3.4, 0, 0])
    from mathutils import Matrix
    def place(o, M):
        o.matrix_world = M
        v = C.coords(o.data)[::9]; m = np.array(M)
        pts.extend((v @ m[:3, :3].T + m[:3, 3]).tolist())
    world = Matrix.Translation(Vector(origin.tolist())) @ Matrix.Rotation(yaw, 4, 'Z')
    place(P.load('SM_FlowerCore'), world)
    cache = {}
    for e in spec:
        if e['mesh'] not in cache:
            cache[e['mesh']] = P.load(e['mesh']); o = cache[e['mesh']]
        else:
            o = cache[e['mesh']].copy(); bpy.context.scene.collection.objects.link(o)
        local = Matrix.LocRotScale(Vector(e['pos_m']), Euler([math.radians(a) for a in e['rot_euler_deg_xyz']], 'XYZ'), Vector((e['scale'],) * 3))
        place(o, world @ local)
    x = 2.4
    for n, y, rz in (('SM_FlowerPetal_A', 1.4, 62), ('SM_FlowerPetal_B', 1.4, 80), ('SM_FlowerPetal_C', 1.4, 98)):
        o = P.load(n); lo = C.coords(o.data)[:, 2].min()
        place(o, Matrix.Translation((x, y - 1.6, -lo + .45)) @ Matrix.Rotation(math.radians(40), 4, 'X') @ Matrix.Rotation(math.radians(rz), 4, 'Z')); x += 1.45
    for n, x_, y_, rz in (('SM_PetalLoose_A', 2.9, -2.9, 20), ('SM_PetalLoose_B', 5.0, -2.7, -35)):
        o = P.load(n); place(o, Matrix.Translation((x_, y_, 0)) @ Matrix.Rotation(math.radians(rz), 4, 'Z'))
    pts.extend(P.ball(1.1, -2.8))
    P.shoot(f'{P.PV}/flower.png', pts, el=27, width=1280, height=800, back=True)
