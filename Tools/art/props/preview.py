"""Render preview tiles from the exported FBX files (so the export is what gets judged).
blender -b --factory-startup -P Tools/art/props/preview.py -- [all | SM_Name ...] [--close]
Tiles go to <UG_SCRATCH>/props/tiles; then run sheets.py with system Python.
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
EXPORT = f'{ROOT}/Art/Export/props'
TEX = f'{ROOT}/Art/Textures'
TILES = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/props/tiles')
os.makedirs(TILES, exist_ok=True)

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
close = '--close' in args
args = [a for a in args if a != '--close']
# optional view override: --az=deg --el=deg --zoom=f --at=x,y,z
opt = {a[2:].split('=')[0]: a.split('=')[1] for a in args if a.startswith('--')}
args = [a for a in args if not a.startswith('--')]
man = {e['name']: e for e in json.load(open(f'{EXPORT}/manifest.json'))}
names = list(man) if args in ([], ['all']) else args

# plain colours (linear) used when a surface has no texture yet
PLAIN = {'aged_wood': (0.16, 0.12, 0.085, 0.75, 0), 'dark_wood': (0.07, 0.04, 0.022, 0.55, 0), 'terracotta': (0.45, 0.17, 0.07, 0.8, 0),
         'iron_paint': (0.035, 0.085, 0.055, 0.5, 0.3), 'brass': (0.45, 0.29, 0.09, 0.35, 1), 'copper': (0.45, 0.18, 0.09, 0.4, 1),
         'steel': (0.3, 0.31, 0.32, 0.45, 1), 'stone': (0.38, 0.35, 0.28, 0.85, 0), 'brick': (0.3, 0.085, 0.045, 0.85, 0),
         'floor_tile': (0.32, 0.27, 0.18, 0.55, 0), 'soil': (0.035, 0.022, 0.014, 0.95, 0), 'moss': (0.05, 0.12, 0.02, 0.9, 0),
         'paper': (0.55, 0.43, 0.25, 0.85, 0), 'twine': (0.3, 0.19, 0.08, 0.9, 0), 'ceramic': (0.66, 0.6, 0.47, 0.18, 0),
         'bark': (0.3, 0.17, 0.075, 0.9, 0)}
TILE = {'aged_wood': 6, 'dark_wood': 6, 'terracotta': 4, 'iron_paint': 4, 'brass': 2, 'copper': 3, 'steel': 2, 'stone': 6, 'brick': 8,
        'floor_tile': 12, 'soil': 4, 'moss': 3, 'paper': 3, 'twine': 1, 'ceramic': 4, 'bark': 3,
        'seedpacket': 1, 'seedpacketb': 1, 'cork': 1, 'bookcloth': 1, 'matchbox': 1, 'salt': 0.5}


def material(name, thin_glass_tint=(0.82, 0.93, 0.88)):
    m = bpy.data.materials.new('p_' + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N('ShaderNodeOutputMaterial')
    b = N('ShaderNodeBsdfPrincipled')
    L(b.outputs[0], out.inputs['Surface'])
    if name == 'glass':
        # thin old glass: mostly see-through with a reflective skin, no refraction
        tr = N('ShaderNodeBsdfTransparent')
        tr.inputs['Color'].default_value = (*thin_glass_tint, 1)
        gl = N('ShaderNodeBsdfGlossy')
        gl.inputs['Roughness'].default_value = 0.04
        lw = N('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.22
        mx = N('ShaderNodeMixShader')
        add = N('ShaderNodeMath')
        add.operation = 'MULTIPLY_ADD'
        add.inputs[1].default_value = 0.85
        add.inputs[2].default_value = 0.04
        L(lw.outputs['Facing'], add.inputs[0])
        L(add.outputs[0], mx.inputs['Fac'])
        L(tr.outputs[0], mx.inputs[1])
        L(gl.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs['Surface'])
        return m
    col = N('ShaderNodeAttribute')
    col.attribute_name = 'Col'
    sep = N('ShaderNodeSeparateColor')
    L(col.outputs['Color'], sep.inputs[0])
    pr = PLAIN.get(name, (0.5, 0.5, 0.5, 0.6, 0))
    bc = f'{TEX}/{name}/{name}_BC.png'
    if os.path.exists(bc):
        uv = N('ShaderNodeUVMap')
        mp = N('ShaderNodeMapping')
        s = 1.0 / TILE[name]
        mp.inputs['Scale'].default_value = (s, s, s)
        L(uv.outputs['UV'], mp.inputs['Vector'])

        def tex(suffix, noncolor):
            t = N('ShaderNodeTexImage')
            img = bpy.data.images.load(f'{TEX}/{name}/{name}_{suffix}.png', check_existing=True)
            if img.size[0] > 1024 and TILE[name] != 1:
                img.scale(1024, 1024)
            if noncolor:
                img.colorspace_settings.name = 'Non-Color'
            t.image = img
            L(mp.outputs['Vector'], t.inputs['Vector'])
            return t

        base = tex('BC', False).outputs['Color']
        if name == 'salt':
            b.inputs['Subsurface Weight'].default_value = 0.6
            b.inputs['Subsurface Scale'].default_value = 0.05
            b.inputs['IOR'].default_value = 1.54
        rough_out = metal_out = None
        if os.path.exists(f'{TEX}/{name}/{name}_ORM.png'):
            orm = N('ShaderNodeSeparateColor')
            L(tex('ORM', True).outputs['Color'], orm.inputs[0])
            rough_out, metal_out = orm.outputs['Green'], orm.outputs['Blue']
            L(rough_out, b.inputs['Roughness'])
            L(metal_out, b.inputs['Metallic'])
        if os.path.exists(f'{TEX}/{name}/{name}_N.png'):
            sn = N('ShaderNodeSeparateColor')
            L(tex('N', True).outputs['Color'], sn.inputs[0])
            inv = N('ShaderNodeMath')
            inv.operation = 'SUBTRACT'
            inv.inputs[0].default_value = 1.0
            L(sn.outputs['Green'], inv.inputs[1])
            cn = N('ShaderNodeCombineColor')
            L(sn.outputs['Red'], cn.inputs['Red'])
            L(inv.outputs[0], cn.inputs['Green'])
            L(sn.outputs['Blue'], cn.inputs['Blue'])
            nm = N('ShaderNodeNormalMap')
            L(cn.outputs[0], nm.inputs['Color'])
            L(nm.outputs['Normal'], b.inputs['Normal'])
    else:
        rgb = N('ShaderNodeRGB')
        rgb.outputs[0].default_value = (*pr[:3], 1)
        base = rgb.outputs[0]
        b.inputs['Roughness'].default_value = pr[3]
        b.inputs['Metallic'].default_value = pr[4]
        # gentle mottling so flat colour does not read as plastic
        tc = N('ShaderNodeNewGeometry')
        nz = N('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 1.6
        nz.inputs['Detail'].default_value = 6
        L(tc.outputs['Position'], nz.inputs['Vector'])
        mr = N('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.3
        mr.inputs['From Max'].default_value = 0.7
        mr.inputs['To Min'].default_value = 0.75
        mr.inputs['To Max'].default_value = 1.2
        L(nz.outputs['Fac'], mr.inputs['Value'])
        mm = N('ShaderNodeVectorMath')
        mm.operation = 'SCALE'
        L(base, mm.inputs[0])
        L(mr.outputs['Result'], mm.inputs['Scale'])
        base = mm.outputs['Vector']

    def mix(a, bcol, fac_socket, scale):
        x = N('ShaderNodeMix')
        x.data_type = 'RGBA'
        mul = N('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = scale
        L(fac_socket, mul.inputs[0])
        L(mul.outputs[0], x.inputs['Factor'])
        L(a, x.inputs['A'])
        x.inputs['B'].default_value = (*bcol, 1)
        return x.outputs['Result']

    # the vertex masks, roughly as the game material will use them
    base = mix(base, (min(1, pr[0] * 1.9 + 0.04), min(1, pr[1] * 1.9 + 0.035), min(1, pr[2] * 1.9 + 0.03)), sep.outputs['Red'], 0.35)
    base = mix(base, (0.03, 0.024, 0.016), sep.outputs['Green'], 0.6)
    a = N('ShaderNodeAttribute')
    a.attribute_name = 'Col'
    base = mix(base, (0.035, 0.085, 0.012), a.outputs['Alpha'], 0.85)
    L(base, b.inputs['Base Color'])
    return m


def ball_material():
    m = bpy.data.materials.new('jelly')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.12, 0.75, 0.2, 1)
    b.inputs['Roughness'].default_value = 0.06
    b.inputs['Transmission Weight'].default_value = 0.85
    b.inputs['IOR'].default_value = 1.38
    b.inputs['Emission Color'].default_value = (0.05, 0.45, 0.08, 1)
    b.inputs['Emission Strength'].default_value = 0.25
    return m


def render(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.fbx(filepath=f'{EXPORT}/{name}.fbx')
    obs = [o for o in sc.collection.all_objects if o.type == 'MESH' and not o.name.startswith('UCX_')]
    for o in list(sc.collection.all_objects):
        if o.name.startswith('UCX_'):
            bpy.data.objects.remove(o)
    ob = obs[0]
    for s in ob.material_slots:
        s.material = material(s.material.name.split('.')[0])
    bpy.context.view_layer.update()
    V = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    lo, hi = V.min(0), V.max(0)
    size = hi - lo

    az = math.radians(float(opt.get('az', -58)))
    el = math.radians(float(opt.get('el', 27)))
    if 'az' not in opt:
        az = math.radians({'SM_Lantern': -64, 'SM_GlassWallBay': -72, 'SM_GlassPane': -68, 'SM_GlassPaneBroken': -76,
                           'SM_SeedPacket': -70, 'SM_PlantLabel': -68, 'SM_RoofBay': -28, 'SM_PlantStand': -128, 'SM_Secateurs': -80,
                           'SM_Trowel': -75, 'SM_PotStack': -35, 'SM_Teacup': -70, 'SM_WateringCan': -68, 'SM_Matchbox': -55,
                           'SM_Dibber': -75, 'SM_Book': 55}.get(name, -58))
    if 'el' not in opt:
        el = math.radians({'SM_GlassWallBay': 12, 'SM_GlassPane': 12, 'SM_GlassPaneBroken': 8, 'SM_SeedPacket': 14, 'SM_Column': 8,
                           'SM_PlantLabel': 16, 'SM_BenchFrame': 24, 'SM_Trowel': 38, 'SM_Secateurs': 52, 'SM_FloorPatch': 34,
                           'SM_BenchTop': 38, 'SM_LowerShelf': 36, 'SM_RoofBay': 14, 'SM_ValveWheel': 40}.get(name, 27))
    to_cam = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    right = Vector((-math.sin(az), math.cos(az), 0))
    up = to_cam.cross(right)

    # 1 m jelly ball beside the asset, on the ground at its near right
    zfloor = lo[2]
    centre = (lo + hi) / 2
    rxy = np.array((right.x, right.y))
    half_r = float(np.max((V[:, :2] - centre[:2]) @ rxy))
    bpos = Vector((centre[0], centre[1], 0)) + right * (half_r + 0.85)
    fwd = Vector((math.cos(az), math.sin(az), 0))
    bpos += fwd * min(2.5, float(np.max((V[:, :2] - centre[:2]) @ np.array((fwd.x, fwd.y)))) * 0.5)
    bpos.z = zfloor + 0.5
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.5, location=bpos)
    ball = bpy.context.object
    ball.data.shade_smooth()
    ball.data.materials.append(ball_material())

    pts = [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    step = max(1, len(V) // 4000)
    pts = [Vector(tuple(v)) for v in V[::step]] + [bpos + Vector((dx, dy, dz)) * 0.55 for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    w, h = (640, 480)
    cam_data = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_data.lens = 80
    cam_data.sensor_width = 36
    tx = 18 / 80
    ty = tx * h / w
    xs = [p.dot(right) for p in pts]
    ys = [p.dot(up) for p in pts]
    target = right * ((max(xs) + min(xs)) / 2) + up * ((max(ys) + min(ys)) / 2) + to_cam * (Vector(tuple(centre)).dot(to_cam))
    dist = 0
    for p in pts:
        q = p - target
        dist = max(dist, q.dot(to_cam) + abs(q.dot(right)) / tx, q.dot(to_cam) + abs(q.dot(up)) / ty)
    dist *= 1.07
    if 'at' in opt:
        target = Vector(tuple(float(v) for v in opt['at'].split(',')))
    dist /= float(opt.get('zoom', 1))
    cam.location = target + to_cam * dist
    cam.rotation_euler = to_cam.to_track_quat('Z', 'Y').to_euler()
    cam_data.clip_end = dist * 6 + 100

    bpy.ops.mesh.primitive_plane_add(size=max(size) * 40 + 40, location=(centre[0], centre[1], zfloor - 0.005))
    g = bpy.context.object
    gm = bpy.data.materials.new('ground')
    gm.use_nodes = True
    gb = gm.node_tree.nodes['Principled BSDF']
    gb.inputs['Base Color'].default_value = (0.13, 0.11, 0.09, 1)
    gb.inputs['Roughness'].default_value = 0.92
    g.data.materials.append(gm)

    # warm low sun from front-left, cool sky fill
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 4.6
    sun.color = (1.0, 0.76, 0.48)
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('sun', sun)
    sc.collection.objects.link(so)
    saz, sel = az - math.radians(62), math.radians(26)
    sdir = Vector((math.cos(sel) * math.cos(saz), math.cos(sel) * math.sin(saz), math.sin(sel)))
    so.rotation_euler = sdir.to_track_quat('Z', 'Y').to_euler()
    wd = bpy.data.worlds.new('w')
    sc.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.42, 0.5, 0.66, 1)
    bg.inputs['Strength'].default_value = 0.75

    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 16
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 8
    sc.render.resolution_x, sc.render.resolution_y = (1280, 960) if close else (w, h)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.filepath = f'{TILES}/{"close_" if close else ""}{name}{opt.get("tag", "")}.png'
    bpy.ops.render.render(write_still=True)


views = [v.split(':') for v in opt['views'].split(',')] if 'views' in opt else [None]
for n in names:
    for vi, view in enumerate(views):
        if view:
            opt['az'], opt['el'], opt['tag'] = view[0], view[1], f'_v{vi}'
        render(n)
        print('RENDERED', n, flush=True)
