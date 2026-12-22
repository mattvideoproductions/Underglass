"""Back-lit Cycles previews from the exported FBX files.
blender -b --factory-startup -P Tools/art/flora/preview.py -- [group ...] [--samples N] [--width W]"""
import bpy, sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
EXP, TEX, OUT = f'{ROOT}/Art/Export/flora', f'{ROOT}/Art/Textures', f'{ROOT}/Art/Preview/flora'
os.makedirs(OUT, exist_ok=True)

# group: list of (asset, x, y, z, yaw degrees) ; camera: (azimuth, elevation, fill) ; ball position
G = {
 'fern': dict(items=[('SM_FernLarge', -9, 3, 0, 20), ('SM_FernMedium', 7.5, 4, 0, 90), ('SM_FernSmall', 15, -3, 0, 40), ('SM_FernFrond', -8, -9, 0, 8), ('SM_FernFiddlehead', 4.5, -8, 0, -20)], ball=(1, -8), el=13),
 'broadleaf': dict(items=[('SM_BroadleafPlant', -3, 1, 0, 0), ('SM_BroadleafLeaf', 2.2, -2.5, 0, 15)], ball=(3.4, 1.2), el=19),
 'ivy': dict(items=[('SM_IvyClimb', -5, 2, 0, -90), ('SM_IvyStrand', 4, 0, 14.2, -90), ('SM_IvyStrandShort', 8, 0, 14.2, -90)], ball=(1.5, -2), el=8, wall=True),
 'grass': dict(items=[('SM_GrassTuftA', -6, 0, 0, 0), ('SM_GrassTuftB', 0, 1.5, 0, 0), ('SM_GrassTuftC', 6, 0, 0, 0)], ball=(3.2, -2.6), el=9),
 'clover': dict(items=[('SM_CloverPatch', -1.2, 0, 0, 0), ('SM_CloverSingle', 1.9, -.6, 0, 0)], ball=(2.4, 1.2), el=18),
 'moss': dict(items=[('SM_MossCushionA', -2.7, 0, 0, 0), ('SM_MossCushionB', 1.9, 0.6, 0, 0)], ball=(-.4, -2.3), el=17),
 'mushroom': dict(items=[('SM_MushroomCluster', -.9, 0, 0, 0), ('SM_MushroomSingle', 1.7, -.3, 0, 0)], ball=(2.7, .9), el=3),
 'moonflower': dict(items=[('SM_MoonflowerOpen', -3.6, 0, 0, -62), ('SM_MoonflowerClosed', 4.2, 1, 0, -75)], ball=(.8, -3), el=14),
 'deadleaf': dict(items=[('SM_DeadLeafA', -3, 0, 0, 25), ('SM_DeadLeafB', 0, .5, 0, -30), ('SM_DeadLeafC', 2.9, -.1, 0, 55)], ball=(.8, 2.2), el=26),
 'wood': dict(items=[('SM_Root', -1, 4.5, 0, 0), ('SM_RootKnot', -5.5, -3.5, 0, 0), ('SM_Twig', 4, -4.5, 0, 12)], ball=(0, -2.5), el=22),
}

def img(path, srgb):
    i = bpy.data.images.load(path, check_existing=True)
    i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    return i

def material(name):
    m = bpy.data.materials.new('pv_' + name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    pr = N.new('ShaderNodeBsdfPrincipled')
    flora = name.startswith('flora_')
    base = f'{TEX}/{name}' if flora else f'{TEX}/{name}/{name}'
    def tex(suf, srgb, vec=None):
        t = N.new('ShaderNodeTexImage'); t.image = img(f'{base}_{suf}.png', srgb)
        if vec: L.new(vec, t.inputs['Vector'])
        return t
    vec = None
    if not flora:
        uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 3, 1 / 3, 1)
        L.new(uv.outputs[0], mp.inputs[0]); vec = mp.outputs[0]
    col = N.new('ShaderNodeAttribute'); col.attribute_name = 'Col'
    sep = N.new('ShaderNodeSeparateColor'); L.new(col.outputs['Color'], sep.inputs[0])
    have = os.path.exists(f'{base}_BC.png')
    if not have and name == 'bark':
        uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.9, 5.5, 1); L.new(uv.outputs[0], mp.inputs[0])
        no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1; no.inputs['Detail'].default_value = 8; no.inputs['Roughness'].default_value = .65
        L.new(mp.outputs[0], no.inputs['Vector'])
        rp = N.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements
        e[0].position = .38; e[0].color = (.012, .007, .004, 1); e[1].position = .66; e[1].color = (.13, .075, .038, 1)
        L.new(no.outputs['Fac'], rp.inputs[0]); L.new(rp.outputs[0], pr.inputs['Base Color'])
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 1; b.inputs['Distance'].default_value = .09
        L.new(no.outputs['Fac'], b.inputs['Height']); L.new(b.outputs[0], pr.inputs['Normal'])
        pr.inputs['Roughness'].default_value = .72
        L.new(pr.outputs[0], out.inputs[0])
        return m, have
    if not have:
        pr.inputs['Base Color'].default_value = (.09, .06, .035, 1) if name == 'bark' else (.07, .13, .02, 1)
        pr.inputs['Roughness'].default_value = .8
        L.new(pr.outputs[0], out.inputs[0])
        return m, have
    bc = tex('BC', True, vec)
    hsv = N.new('ShaderNodeHueSaturation')
    def mr(sock, a, b):
        n = N.new('ShaderNodeMapRange'); n.inputs['To Min'].default_value = a; n.inputs['To Max'].default_value = b
        L.new(sock, n.inputs['Value']); return n.outputs['Result']
    if flora:   # per leaf hue and value shift from Col.B, as the game shader should do
        L.new(mr(sep.outputs['Blue'], .482, .518), hsv.inputs['Hue'])
        L.new(mr(sep.outputs['Blue'], .76, 1.2), hsv.inputs['Value'])
    L.new(bc.outputs['Color'], hsv.inputs['Color'])
    cav = N.new('ShaderNodeMix'); cav.data_type = 'RGBA'; cav.blend_type = 'MULTIPLY'; cav.inputs['Factor'].default_value = 1
    g = mr(sep.outputs['Green'], 1.0, .55)
    cr = N.new('ShaderNodeCombineColor')
    for k in range(3): L.new(g, cr.inputs[k])
    L.new(hsv.outputs[0], cav.inputs[6]); L.new(cr.outputs[0], cav.inputs[7])
    L.new(cav.outputs[2], pr.inputs['Base Color'])
    orm = tex('ORM', False, vec); so = N.new('ShaderNodeSeparateColor'); L.new(orm.outputs[0], so.inputs[0])
    L.new(so.outputs['Green'], pr.inputs['Roughness'])
    nm = tex('N', False, vec)
    sn = N.new('ShaderNodeSeparateColor'); L.new(nm.outputs[0], sn.inputs[0])
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(sn.outputs['Green'], inv.inputs[1])
    cn = N.new('ShaderNodeCombineColor'); L.new(sn.outputs['Red'], cn.inputs[0]); L.new(inv.outputs[0], cn.inputs[1]); L.new(sn.outputs['Blue'], cn.inputs[2])
    nmap = N.new('ShaderNodeNormalMap'); nmap.uv_map = 'UVMap'; nmap.inputs['Strength'].default_value = .8
    L.new(cn.outputs[0], nmap.inputs['Color']); L.new(nmap.outputs[0], pr.inputs['Normal'])
    pr.inputs['Specular IOR Level'].default_value = .4
    if not flora:
        L.new(pr.outputs[0], out.inputs[0]); return m, have
    tt = tex('T', True)
    hsv2 = N.new('ShaderNodeHueSaturation')
    L.new(mr(sep.outputs['Blue'], .482, .518), hsv2.inputs['Hue']); L.new(mr(sep.outputs['Blue'], .8, 1.18), hsv2.inputs['Value'])
    L.new(tt.outputs[0], hsv2.inputs['Color'])
    tr = N.new('ShaderNodeBsdfTranslucent'); L.new(hsv2.outputs[0], tr.inputs['Color']); L.new(nmap.outputs[0], tr.inputs['Normal'])
    add = N.new('ShaderNodeMixShader'); add.inputs['Fac'].default_value = .52
    L.new(pr.outputs[0], add.inputs[1]); L.new(tr.outputs[0], add.inputs[2])
    # thin shells: a ray leaving through the far side of the same leaf passes, so light is transmitted once
    geo = N.new('ShaderNodeNewGeometry')
    clear = N.new('ShaderNodeBsdfTransparent')
    pick = N.new('ShaderNodeMixShader')
    L.new(geo.outputs['Backfacing'], pick.inputs['Fac'])
    L.new(add.outputs[0], pick.inputs[1]); L.new(clear.outputs[0], pick.inputs[2])
    L.new(pick.outputs[0], out.inputs[0])
    return m, have

def simple(name, color, rough=.6, trans=0.0, ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Transmission Weight'].default_value = trans; p.inputs['IOR'].default_value = ior
    return m

def soil_material():
    m = simple('soil', (.02, .012, .007), .95)
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeNewGeometry')
    nz_ = nt.nodes.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 1.7; nz_.inputs['Detail'].default_value = 9; nz_.inputs['Roughness'].default_value = .72
    nt.links.new(tc.outputs['Position'], nz_.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position = .35; rp.color_ramp.elements[0].color = (.008, .005, .003, 1)
    rp.color_ramp.elements[1].position = .7; rp.color_ramp.elements[1].color = (.07, .042, .022, 1)
    nt.links.new(nz_.outputs['Fac'], rp.inputs[0]); nt.links.new(rp.outputs[0], p.inputs['Base Color'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 1; b.inputs['Distance'].default_value = .25
    nt.links.new(nz_.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs[0], p.inputs['Normal'])
    return m

def render(group, samples, width, height, suffix='', close=None):
    cfg = G[group]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    man = {a['name']: a for a in json.load(open(f'{EXP}/manifest.json'))}
    mats, objs, missing = {}, [], []
    for name, x, y, z, yaw in cfg['items']:
        if name not in man: missing.append(name); continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=f'{EXP}/{name}.fbx', colors_type='LINEAR')
        for o in set(bpy.data.objects) - before:
            if o.name.startswith('UCX_'): bpy.data.objects.remove(o); continue
            o.location = Vector((x, y, z)); o.rotation_euler.z += math.radians(yaw)
            for s in o.material_slots:
                key = s.material.name.split('.')[0]
                if key not in mats: mats[key] = material(key)
                s.material = mats[key][0]
            objs.append(o)
    bpy.context.view_layer.update()
    def vpts(o):
        a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', a)
        M = np.array(o.matrix_world)
        return a.reshape(-1, 3)[::17] @ M[:3, :3].T + M[:3, 3]
    pts = np.vstack([vpts(o) for o in objs])
    bx, by = cfg['ball']
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.5, location=(bx, by, .5))
    ball = bpy.context.object; bpy.ops.object.shade_smooth()
    ball.data.materials.append(simple('ball', (.12, .75, .22), .06, 1.0, 1.33))
    pts = np.vstack([pts, [[bx - .5, by, 0], [bx + .5, by, 1]]])
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0))
    bpy.context.object.data.materials.append(soil_material())
    if cfg.get('wall'):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(-5, 2.02, 4.6), rotation=(math.radians(90), 0, 0))
        w = bpy.context.object; w.scale = (13.5, 9.2, 1); w.visible_shadow = False; w.data.materials.append(simple('wall', (.09, .045, .028), .9))
    # camera looks toward +Y; the low sun sits behind the plants
    el = math.radians(close[2] if close else cfg.get('el', 18))
    fwd = Vector((0, math.cos(el), -math.sin(el)))
    right = Vector((1, 0, 0)); up = right.cross(fwd)
    lo, hi = pts.min(0), pts.max(0)
    centre = Vector(((lo + hi) / 2).tolist())
    if close: centre = Vector(close[0])
    cam = bpy.data.cameras.new('cam'); cam.lens = 85
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    th = 36 / 2 / cam.lens; tv = th * height / width
    dist = 0
    for p in pts:
        v = Vector(p.tolist()) - centre
        dist = max(dist, abs(v.dot(right)) / th - v.dot(fwd), abs(v.dot(up)) / tv - v.dot(fwd))
    dist *= 1.02
    if close: dist = close[1]
    co.location = centre - fwd * dist
    co.rotation_euler = fwd.to_track_quat('-Z', 'Y').to_euler()
    cam.dof.use_dof = True; cam.dof.focus_distance = dist * (.97 if not close else 1.0)
    cam.dof.aperture_fstop = 0.5 if not close else 0.3
    def sun(az, elev, energy, color, angle):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = energy; l.color = color; l.angle = math.radians(angle)
        o = bpy.data.objects.new('s', l); sc.collection.objects.link(o)
        d = Vector((math.cos(math.radians(elev)) * math.sin(math.radians(az)), math.cos(math.radians(elev)) * math.cos(math.radians(az)), math.sin(math.radians(elev))))
        o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sun(-30, 22, 8.5, (1.0, .72, .42), 2.0)          # low warm sun behind, to the left
    sun(150, 38, 1.5, (1.0, .9, .78), 25)           # soft bounce from the front right
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.20, .26, .34, 1); bg.inputs['Strength'].default_value = .85
    r = sc.render
    r.engine = 'CYCLES'; r.threads_mode = 'FIXED'; r.threads = 8
    r.resolution_x, r.resolution_y = width, height
    c = sc.cycles
    c.device = 'CPU'; c.samples = samples; c.use_denoising = True; c.transparent_max_bounces = 48; c.max_bounces = 8
    c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .3
    r.filepath = (__import__('os').environ.get('UG_SCRATCH','_scratch')+f'/flora/{group}_close.png') if close else f'{OUT}/{group}.png'
    bpy.ops.render.render(write_still=True)
    print(f'RENDERED {r.filepath} textures_missing={[k for k, v in mats.items() if not v[1]]} assets_missing={missing}', flush=True)

def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = {'--samples': 64, '--width': 1280, '--height': 800}
    names = []; close = None
    if '--close' in args:
        k = args.index('--close'); v = [float(x) for x in args[k + 1].split(',')]; close = ((v[0], v[1], v[2]), v[3], v[4])
        del args[k:k + 2]
    i = 0
    while i < len(args):
        if args[i] in opt: opt[args[i]] = int(args[i + 1]); i += 2
        else: names.append(args[i]); i += 1
    for g in names or G:
        render(g, opt['--samples'], opt['--width'], opt['--height'], close=close)

if __name__ == '__main__':
    main()
