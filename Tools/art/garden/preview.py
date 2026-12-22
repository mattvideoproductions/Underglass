"""Rough Blender look-check of the garden layout (CPU Cycles, approximate materials)."""
import bpy, math, os
from mathutils import Vector

TILE = dict(moss=1, soil=1, paper=1, stone=1, brick=1, bark=1, iron_paint=1, ceramic=1, dark_wood=1, terracotta=1, twine=1, brass=1, steel=1)


def material(root, name):
    m = bpy.data.materials[name]
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tdir = os.path.join(root, 'Art', 'Textures')
    f = os.path.join(tdir, name, name + '_BC.png')
    if not os.path.exists(f):
        f = os.path.join(tdir, name + '_BC.png')
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(f)
    t.image.scale(1024, 1024)
    uv = nt.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'UVMap'
    tile = dict(aged_wood=6, dark_wood=6, terracotta=4, iron_paint=4, brass=2, steel=2, stone=6, brick=8, soil=4, moss=3, paper=3, twine=1, ceramic=4, bark=3).get(name, 1)
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
    mp.inputs['Location'].default_value = (0, 1 - 1 / tile, 0)
    nt.links.new(uv.outputs['UV'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    col = nt.nodes.new('ShaderNodeAttribute')
    col.attribute_name = 'Col'
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(col.outputs['Color'], sep.inputs['Color'])

    def math_(op, a, v):
        n = nt.nodes.new('ShaderNodeMath')
        n.operation = op
        nt.links.new(a, n.inputs[0])
        n.inputs[1].default_value = v
        return n.outputs[0]
    gain = math_('ADD', math_('MULTIPLY', sep.outputs['Blue'], .25), .87)
    gain = nt.nodes.new('ShaderNodeMath') if False else gain
    dk = math_('ADD', math_('MULTIPLY', sep.outputs['Green'], -.5), 1.0)
    k = nt.nodes.new('ShaderNodeMath')
    k.operation = 'MULTIPLY'
    nt.links.new(gain, k.inputs[0])
    nt.links.new(dk, k.inputs[1])
    mul = nt.nodes.new('ShaderNodeVectorMath')
    mul.operation = 'SCALE'
    nt.links.new(t.outputs['Color'], mul.inputs[0])
    nt.links.new(k.outputs[0], mul.inputs['Scale'])
    nt.links.new(mul.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .75


def render(root, out, objs, layout):
    sc = bpy.context.scene
    for m in list(bpy.data.materials):
        material(root, m.name)
    for o in objs.values():
        sc.collection.objects.unlink(o)
    for e in layout:
        src = objs[e['mesh']]
        o = bpy.data.objects.new(e['mesh'], src.data)
        sc.collection.objects.link(o)
        o.location = (e['x'], -e['y'], e['z'])
        o.rotation_euler = (0, 0, -math.radians(e['yaw']))
        o.scale = (e['scale'],) * 3
    # stand-in glasshouse footprint
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (.35, .55, .9, 1)
    bg.inputs['Strength'].default_value = .9
    sun = bpy.data.lights.new('s', 'SUN')
    sun.energy = 4.5
    sun.color = (1, .93, .8)
    sun.angle = .02
    so = bpy.data.objects.new('s', sun)
    sc.collection.objects.link(so)
    so.rotation_euler = Vector((-.55, -.35, -.65)).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new('c')
    cam.angle = math.radians(60)
    cam.clip_end = 20000
    co = bpy.data.objects.new('c', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.view_settings.view_transform = 'Standard'
    for name, tgt in (('view_cottage', (-620, 120, -10)), ('view_plus_y', (-120, 600, -40))):
        loc = Vector((-60, -5, 95))
        t = Vector((tgt[0], -tgt[1], tgt[2]))
        co.location = loc
        co.rotation_euler = (t - loc).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(out, name + '.png')
        bpy.ops.render.render(write_still=True)
        print('SHOT', name, flush=True)
