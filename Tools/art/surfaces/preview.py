"""Cycles preview per surface: bevelled 4 m block + 3 m sphere, low warm sun, soft sky.
blender -b --factory-startup -P preview.py -- name [name ...]
Relief >= 4 cm is real displaced geometry from _H; shallower surfaces use _N (green flipped, it is DirectX)."""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TEX = os.path.join(ROOT, 'Art', 'Textures')
OUT = os.path.join(ROOT, 'Art', 'Preview', 'surfaces')


def clear():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for x in list(coll):
            coll.remove(x)


def image(path, data):
    im = bpy.data.images.load(path)
    if data:
        im.colorspace_settings.name = 'Non-Color'
    return im


def cube_faces():
    # normal, u axis, v axis
    return [((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
            ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), ((0, 0, -1), (1, 0, 0), (0, -1, 0))]


def build(name, kind, size, m, H, tile, relief, centre, mat):
    """kind 'box' (rounded edges) or 'ball' (cube sphere). UVs in metres / tile."""
    half = size / 2
    P, N, UV, W = [], [], [], []
    s = np.linspace(-1, 1, m + 1)
    for fi, (n, a, b) in enumerate(cube_faces()):
        n, a, b = map(np.array, (n, a, b))
        ss, tt = np.meshgrid(s, s)
        if kind == 'box':
            bev = 0.16
            # concentrate some samples into the bevel
            def remap(q):
                inner = (half - bev) / half
                return np.where(np.abs(q) < 0.86, q * inner / 0.86, np.sign(q) * (inner + (np.abs(q) - 0.86) / 0.14 * (1 - inner)))
            su, tv = remap(ss), remap(tt)
            p = n * half + su[..., None] * half * a + tv[..., None] * half * b
            c = np.clip(p, -(half - bev), half - bev)
            d = p - c
            nn = d / np.linalg.norm(d, axis=-1, keepdims=True)
            pos = c + nn * bev
            u, v = su * half + fi * 1.37, tv * half + fi * 0.71
            border = half * (1 - np.maximum(np.abs(su), np.abs(tv)))
        else:
            p = n + np.tan(ss * math.pi / 4)[..., None] * a + np.tan(tt * math.pi / 4)[..., None] * b
            nn = p / np.linalg.norm(p, axis=-1, keepdims=True)
            pos = nn * half
            u, v = ss * math.pi / 4 * half + fi * 1.37, tt * math.pi / 4 * half + fi * 0.71
            border = half * math.pi / 4 * (1 - np.maximum(np.abs(ss), np.abs(tt)))
        P.append(pos.reshape(-1, 3)); N.append(nn.reshape(-1, 3))
        UV.append(np.stack([u / tile, v / tile], -1).reshape(-1, 2))
        W.append(np.clip(border / 0.12, 0, 1).reshape(-1))
    P = np.concatenate(P); N = np.concatenate(N); UVv = np.concatenate(UV); W = np.concatenate(W)
    # weld face borders so displacement cannot crack them
    key = np.round(P * 10000).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    verts = P[first]; norms = N[first]
    if H is not None:
        hn = H.shape[0]
        x = (UVv[:, 0] % 1) * hn - 0.5; y = ((1 - UVv[:, 1]) % 1) * hn - 0.5
        x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
        g = lambda i, j: H[j % hn, i % hn]
        h = (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy
        h = (h - H.mean()) * relief
        h *= W * W * (3 - 2 * W)
        acc = np.zeros(len(verts)); cnt = np.zeros(len(verts))
        np.add.at(acc, inv, h); np.add.at(cnt, inv, 1)
        verts = verts + norms * (acc / cnt)[:, None]
    k = m + 1
    i = np.arange(m); j = np.arange(m)
    I, J = np.meshgrid(i, j)
    q = np.stack([J * k + I, J * k + I + 1, (J + 1) * k + I + 1, (J + 1) * k + I], -1).reshape(-1, 4)
    quads = np.concatenate([q + f * k * k for f in range(6)])
    me = bpy.data.meshes.new(name)
    nq = len(quads)
    me.vertices.add(len(verts)); me.loops.add(nq * 4); me.polygons.add(nq)
    me.vertices.foreach_set('co', (verts + np.array(centre)).astype(np.float32).ravel())
    me.loops.foreach_set('vertex_index', inv[quads].astype(np.int32).ravel())
    me.polygons.foreach_set('loop_start', np.arange(0, nq * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    lay = me.uv_layers.new(name='UVMap')
    lay.data.foreach_set('uv', UVv[quads].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(nq, bool))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def material(name, use_normal):
    d = os.path.join(TEX, name)
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; L = nt.links
    bsdf = nt.nodes['Principled BSDF']
    def tex(suf, data):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = image(os.path.join(d, f'{name}_{suf}.png'), data)
        return n
    bc = tex('BC', False); orm = tex('ORM', True)
    sep = nt.nodes.new('ShaderNodeSeparateColor'); L.new(orm.outputs['Color'], sep.inputs['Color'])
    # ambient occlusion is applied at part strength: the path tracer already shadows the large forms
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 0.35 if not use_normal else 0.6
    L.new(bc.outputs['Color'], mul.inputs[6]); L.new(sep.outputs['Red'], mul.inputs[7])
    L.new(mul.outputs[2], bsdf.inputs['Base Color'])
    L.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    L.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    if use_normal:
        nm = tex('N', True)
        inv = nt.nodes.new('ShaderNodeSeparateColor'); L.new(nm.outputs['Color'], inv.inputs['Color'])
        one = nt.nodes.new('ShaderNodeMath'); one.operation = 'SUBTRACT'; one.inputs[0].default_value = 1.0
        L.new(inv.outputs['Green'], one.inputs[1])
        com = nt.nodes.new('ShaderNodeCombineColor')
        L.new(inv.outputs['Red'], com.inputs['Red']); L.new(one.outputs[0], com.inputs['Green'])
        L.new(inv.outputs['Blue'], com.inputs['Blue'])
        mapn = nt.nodes.new('ShaderNodeNormalMap'); mapn.uv_map = 'UVMap'
        L.new(com.outputs['Color'], mapn.inputs['Color'])
        L.new(mapn.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def scene():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 8
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; L = nt.links
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.16, 0.12, 0.09, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.30, 0.42, 0.62, 1)
    for pos, col in ((0.08, (0.55, 0.42, 0.30, 1)), (0.3, (0.55, 0.62, 0.72, 1)), (0.62, (0.85, 0.88, 0.92, 1))):
        e = cr.elements.new(pos); e.color = col
    L.new(sep.outputs['Z'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.75


def lights_camera():
    def add(name, data, loc, target=(0, 0, 1.5)):
        ob = bpy.data.objects.new(name, data); bpy.context.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return ob
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 4.2; sun.color = (1.0, 0.80, 0.56); sun.angle = math.radians(2.5)
    el, az = math.radians(24), math.radians(-137)      # low, from the camera's left
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    add('sun', sun, tuple(d * 20), (0, 0, 0))
    area = bpy.data.lights.new('pane', 'AREA')
    area.energy = 110; area.size = 3.5; area.color = (0.82, 0.9, 1.0)
    add('pane', area, (7.5, -2.0, 6.0))
    cam = bpy.data.cameras.new('cam'); cam.lens = 70
    c = add('cam', cam, (3.7, -17.2, 9.6), (-0.1, 0.0, 1.65))
    bpy.context.scene.camera = c


def render(name):
    clear()
    meta = json.load(open(os.path.join(TEX, name, f'{name}.json')))
    tile, relief = meta['tile_m'], meta['relief_cm'] / 100.0
    disp = meta['relief_cm'] >= 4
    H = None
    if disp:
        im = image(os.path.join(TEX, name, f'{name}_H.png'), True)
        n = im.size[0]
        buf = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(buf)
        H = buf[0::4].reshape(n, n)[::-1].copy()
        bpy.data.images.remove(im); del buf
    mat = material(name, not disp)
    build('block', 'box', 4.0, 480 if disp else 48, H, tile, relief, (-2.1, 0, 2.0), mat)
    build('ball', 'ball', 3.0, 300 if disp else 64, H, tile, relief, (2.4, -0.3, 1.5), mat)
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True
    b = gm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.11, 0.095, 0.08, 1); b.inputs['Roughness'].default_value = 0.85
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.06))
    bpy.context.object.data.materials.append(gm)
    lights_camera()
    bpy.context.scene.render.filepath = os.path.join(OUT, f'{name}.png')
    bpy.ops.render.render(write_still=True)
    print('PREVIEW', name, flush=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    scene()
    for nm in sys.argv[sys.argv.index('--') + 1:]:
        render(nm)
