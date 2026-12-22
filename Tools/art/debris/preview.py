"""Cycles previews from the exported FBX files.
blender -b --factory-startup -P Tools/art/debris/preview.py -- [frac:PotMedium ... flower loose1 loose2]"""
import bpy, sys, os, json, math, re
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Euler, Matrix
import common as C

TEX = f'{C.ROOT}/Art/Textures'
PV = f'{C.ROOT}/Art/Preview/debris'
FLORA = f'{C.ROOT}/Art/Export/flora'
os.makedirs(PV, exist_ok=True)
TILE = {m.group(1): float(m.group(2)) for m in re.finditer(r'^\| (\w+) \| (\d+) \|', open(f'{C.ROOT}/Docs/SURFACES.md').read(), re.M)}
FRESH = {'terracotta': (.55, .19, .07), 'ceramic': (.72, .66, .55)}

def img(path, srgb):
    i = bpy.data.images.load(path, check_existing=True)
    i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    return i

def simple(name, color, rough=.6, trans=0.0, ior=1.45, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Transmission Weight'].default_value = trans; p.inputs['IOR'].default_value = ior
    p.inputs['Metallic'].default_value = metal
    return m

_mats = {}
def material(name, broken=False):
    if (name, broken) in _mats: return _mats[name, broken]
    m = bpy.data.materials.new('pv_' + name); m.use_nodes = True
    _mats[name, broken] = m
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial'); pr = N.new('ShaderNodeBsdfPrincipled')
    col = N.new('ShaderNodeAttribute'); col.attribute_name = 'Col'
    sep = N.new('ShaderNodeSeparateColor'); L.new(col.outputs['Color'], sep.inputs[0])
    def mr(sock, a, b, lo=0, hi=1):
        n = N.new('ShaderNodeMapRange'); n.inputs['From Min'].default_value = lo; n.inputs['From Max'].default_value = hi
        n.inputs['To Min'].default_value = a; n.inputs['To Max'].default_value = b
        L.new(sock, n.inputs['Value']); return n.outputs['Result']
    def mix(a, b, fac, mode='MIX'):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
        if isinstance(fac, float): n.inputs['Factor'].default_value = fac
        else: L.new(fac, n.inputs['Factor'])
        for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, tuple): sock.default_value = (*v, 1)
            else: L.new(v, sock)
        return n.outputs[2]
    if name == 'glass':
        tint = mr(sep.outputs['Red'], 0, 1)
        pr.inputs['Base Color'].default_value = (.86, .95, .90, 1)
        L.new(mr(sep.outputs['Green'], .015, .16, .3, 1), pr.inputs['Roughness'])
        pr.inputs['Transmission Weight'].default_value = 1; pr.inputs['IOR'].default_value = 1.5
        # broken edges catch light
        L.new(mix((.86, .95, .90), (.62, .93, .80), mr(sep.outputs['Red'], 0, 1, .9, 1)), pr.inputs['Base Color'])
        em = mr(sep.outputs['Red'], 0, .06, .9, 1)
        pr.inputs['Emission Color'].default_value = (.55, .9, .75, 1)
        L.new(em, pr.inputs['Emission Strength'])
        # let sun through, so glass does not throw black shadows
        lp = N.new('ShaderNodeLightPath'); tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (.85, .93, .88, 1)
        sw = N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Shadow Ray'], sw.inputs['Fac'])
        L.new(pr.outputs[0], sw.inputs[1]); L.new(tr.outputs[0], sw.inputs[2]); L.new(sw.outputs[0], out.inputs[0])
        return m
    flora = name.startswith('flora_')
    base = f'{TEX}/{name}' if flora else f'{TEX}/{name}/{name}'
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    mp = N.new('ShaderNodeMapping')
    s = 1.0 if flora else 1.0 / TILE[name]
    mp.inputs['Scale'].default_value = (s, s, 1); L.new(uv.outputs[0], mp.inputs[0])
    def tex(suf, srgb):
        t = N.new('ShaderNodeTexImage'); t.image = img(f'{base}_{suf}.png', srgb); L.new(mp.outputs[0], t.inputs['Vector']); return t
    c = tex('BC', True).outputs['Color']
    if flora:
        hsv = N.new('ShaderNodeHueSaturation')
        L.new(mr(sep.outputs['Blue'], .49, .51), hsv.inputs['Hue']); L.new(mr(sep.outputs['Blue'], .85, 1.12), hsv.inputs['Value'])
        L.new(c, hsv.inputs['Color']); c = hsv.outputs[0]
    elif name in FRESH:
        c = mix(c, FRESH[name], mr(sep.outputs['Red'], 0, .55, .93, 1))
    g = mr(sep.outputs['Green'], 1.0, .5)
    cr = N.new('ShaderNodeCombineColor')
    for k in range(3): L.new(g, cr.inputs[k])
    c = mix(c, cr.outputs[0], 1.0, 'MULTIPLY')
    L.new(c, pr.inputs['Base Color'])
    orm = tex('ORM', False); so = N.new('ShaderNodeSeparateColor'); L.new(orm.outputs[0], so.inputs[0])
    L.new(so.outputs['Green'], pr.inputs['Roughness']); L.new(so.outputs['Blue'], pr.inputs['Metallic'])
    nm = tex('N', False)
    sn = N.new('ShaderNodeSeparateColor'); L.new(nm.outputs[0], sn.inputs[0])
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(sn.outputs['Green'], inv.inputs[1])
    cn = N.new('ShaderNodeCombineColor'); L.new(sn.outputs['Red'], cn.inputs[0]); L.new(inv.outputs[0], cn.inputs[1]); L.new(sn.outputs['Blue'], cn.inputs[2])
    nmap = N.new('ShaderNodeNormalMap'); nmap.uv_map = 'UVMap'; nmap.inputs['Strength'].default_value = .9
    L.new(cn.outputs[0], nmap.inputs['Color']); L.new(nmap.outputs[0], pr.inputs['Normal'])
    if not flora:
        L.new(pr.outputs[0], out.inputs[0]); return m
    tt = tex('T', True)
    tr = N.new('ShaderNodeBsdfTranslucent'); L.new(tt.outputs[0], tr.inputs['Color']); L.new(nmap.outputs[0], tr.inputs['Normal'])
    add = N.new('ShaderNodeMixShader'); add.inputs['Fac'].default_value = .45
    L.new(pr.outputs[0], add.inputs[1]); L.new(tr.outputs[0], add.inputs[2])
    geo = N.new('ShaderNodeNewGeometry'); clear = N.new('ShaderNodeBsdfTransparent'); pick = N.new('ShaderNodeMixShader')
    L.new(geo.outputs['Backfacing'], pick.inputs['Fac']); L.new(add.outputs[0], pick.inputs[1]); L.new(clear.outputs[0], pick.inputs[2])
    L.new(pick.outputs[0], out.inputs[0])
    return m

def load(name, folder=C.OUT):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f'{folder}/{name}.fbx', colors_type='LINEAR')
    keep = None
    for o in set(bpy.data.objects) - before:
        if o.name.startswith('UCX_'): bpy.data.objects.remove(o)
        else: keep = o
    me = keep.data
    me.transform(keep.matrix_world); keep.matrix_world = Matrix.Identity(4)
    for s in keep.material_slots:
        s.material = material(s.material.name.split('.')[0])
    return keep

def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()

def ball(x, y):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.5, location=(x, y, .5))
    bpy.ops.object.shade_smooth()
    bpy.context.object.data.materials.append(simple('ball', (.12, .75, .22), .05, 1.0, 1.33))
    return [(x - .5, y, 0), (x + .5, y, 1), (x, y - .5, .5)]

def shoot(path, pts, el=26, az=0, width=1280, height=720, samples=64, floor=True, lens=70, margin=1.04, dof=None, back=False):
    sc = bpy.context.scene
    pts = np.array(pts, float)
    if floor:
        bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -.002))
        m = material('dark_wood')
        pl = bpy.context.object
        me = pl.data
        uv = me.uv_layers[0]
        for i, l in enumerate(me.loops):
            uv.data[i].uv = me.vertices[l.vertex_index].co.xy
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        ca.data.foreach_set('color', np.tile([0, .15, .5, 0], len(me.loops)).astype(np.float32))
        me.materials.append(m)
    el, az = math.radians(el), math.radians(az)
    fwd = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), -math.sin(el)))
    rot = fwd.to_track_quat('-Z', 'Y')
    right = rot @ Vector((1, 0, 0)); up = rot @ Vector((0, 1, 0))
    R = np.array([right, up, fwd])
    q = pts @ R.T
    mid = (q.min(0) + q.max(0)) / 2
    centre = Vector((mid @ R).tolist())
    cam = bpy.data.cameras.new('cam'); cam.lens = lens
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    th = 36 / 2 / lens; tv = th * height / width
    rel = q - mid
    dist = float(np.max(np.maximum(np.abs(rel[:, 0]) / th, np.abs(rel[:, 1]) / tv) - rel[:, 2])) * margin
    co.location = centre - fwd * dist
    co.rotation_euler = rot.to_euler()
    if dof:
        cam.dof.use_dof = True; cam.dof.focus_distance = dist; cam.dof.aperture_fstop = dof
    def sun(azd, eld, energy, color, angle):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = energy; l.color = color; l.angle = math.radians(angle)
        o = bpy.data.objects.new('s', l); sc.collection.objects.link(o)
        a, e = math.radians(azd), math.radians(eld)
        d = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
        o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    if back: sun(-28, 24, 7.5, (1.0, .74, .45), 2.0)
    else: sun(-62, 27, 5.5, (1.0, .76, .50), 3.0)
    sun(140, 45, 1.6, (1.0, .92, .84), 30)
    sun(30, 50, 1.0, (.75, .84, 1.0), 40)
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.32, .36, .40, 1); bg.inputs['Strength'].default_value = .8
    r = sc.render
    r.engine = 'CYCLES'; r.threads_mode = 'FIXED'; r.threads = 8
    r.resolution_x, r.resolution_y = width, height
    c = sc.cycles
    c.device = 'CPU'; c.samples = samples; c.use_denoising = True; c.transparent_max_bounces = 40; c.max_bounces = 10
    c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .15
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDERED', path, flush=True)

def frac(key):
    start()
    man = json.load(open(f'{C.OUT}/manifest.json'))
    names = sorted(a['name'] for a in man if a['name'].startswith(f'SM_Frac{key}_'))
    src = next(a['source'] for a in man if a['name'] == names[0])
    a = [load(n) for n in names]
    lo = np.min([C.coords(o.data).min(0) for o in a], 0); hi = np.max([C.coords(o.data).max(0) for o in a], 0)
    size = hi - lo; W = max(size[0], size[1])
    ctr = (lo + hi) / 2
    pts = []
    for o in a:
        o.location = (-W * .95 - ctr[0], -ctr[1], -lo[2])
    b = [load(n) for n in names]
    spread = .75
    moved = []
    for o in b:
        v = C.coords(o.data); c = v.mean(0)
        moved.append((c - ctr) * spread)
    zmin = min(C.coords(o.data).min(0)[2] + m[2] for o, m in zip(b, moved))
    for o, m in zip(b, moved):
        o.location = (W * .98 - ctr[0] + m[0], -ctr[1] + m[1], m[2] - zmin + .05)
    for o in a + b:
        v = C.coords(o.data)[::7] + np.array(o.location)
        pts += v.tolist()
    pts += ball(0, -W * .55)
    shoot(f'{PV}/frac_{key}.png', pts, el=20 if key != 'Pane' else 12, width=1280, height=720)

def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    for a in args:
        if a.startswith('frac:'): frac(a[5:])
        elif a.startswith('close:'):
            start(); pts = []; x = 0.0
            for n in a[6:].split(','):
                o = load(n); v = C.coords(o.data)
                lo, hi = v.min(0), v.max(0)
                o.location = (x - lo[0], -(lo[1] + hi[1]) / 2, -lo[2]); x += hi[0] - lo[0] + .5
                pts += (v[::9] + np.array(o.location)).tolist()
            shoot((__import__('os').environ.get('UG_SCRATCH','_scratch')+'/debris/close.png'), pts, el=50, width=1280, height=560, samples=40)
        else:
            import sheets
            getattr(sheets, a)()

if __name__ == '__main__':
    main()
