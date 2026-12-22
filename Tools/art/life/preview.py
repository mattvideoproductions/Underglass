"""Render exported life assets (rebuilt from the FBX + json files only).
blender -b --factory-startup -t 8 -P Tools/art/life/preview.py -- scene [scene ...] [--az= --el= --zoom= --w=]"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
EXPORT = f'{ROOT}/Art/Export/life'
TEX = f'{ROOT}/Art/Textures'
OUT = f'{ROOT}/Art/Preview/life'
SCRATCH = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/life')
TILE = dict(aged_wood=6, dark_wood=6, terracotta=4, iron_paint=4, brass=2, copper=3, steel=2, stone=6, brick=8, floor_tile=12, soil=4, moss=3, paper=3, twine=1, ceramic=4, bark=3, wax=2, honey=2)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = {a[2:].split('=')[0]: a.split('=')[1] for a in args if a.startswith('--')}
args = [a for a in args if not a.startswith('--')]
MATS = {}

def material(slot):
    if slot in MATS: return MATS[slot]
    m = MATS[slot] = bpy.data.materials.new('p_' + slot)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled')
    if slot == 'glass':
        g = N('ShaderNodeBsdfGlass'); g.inputs['Color'].default_value = (.93, .97, .95, 1); g.inputs['Roughness'].default_value = .03; g.inputs['IOR'].default_value = 1.45
        L(g.outputs[0], out.inputs['Surface']); return m
    base = f'{TEX}/{slot}' if os.path.exists(f'{TEX}/{slot}_BC.png') else f'{TEX}/{slot}/{slot}'
    if not os.path.exists(base + '_BC.png'):
        print('CHECK no texture for', slot)
        b.inputs['Base Color'].default_value = (.2, .16, .1, 1); b.inputs['Roughness'].default_value = .5
        L(b.outputs[0], out.inputs['Surface']); return m
    tiled = slot in TILE
    vec = None
    if tiled:
        uv = N('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
        mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / TILE[slot],) * 2 + (1,)
        L(uv.outputs[0], mp.inputs[0]); vec = mp.outputs[0]
    def tex(suf, nc):
        t = N('ShaderNodeTexImage')
        t.image = bpy.data.images.load(f'{base}_{suf}.png', check_existing=True)
        if nc: t.image.colorspace_settings.name = 'Non-Color'
        t.extension = 'REPEAT' if tiled else 'EXTEND'
        if vec: L(vec, t.inputs['Vector'])
        return t
    bc = tex('BC', False); L(bc.outputs['Color'], b.inputs['Base Color'])
    orm = N('ShaderNodeSeparateColor'); L(tex('ORM', True).outputs['Color'], orm.inputs[0])
    L(orm.outputs['Green'], b.inputs['Roughness']); L(orm.outputs['Blue'], b.inputs['Metallic'])
    sn = N('ShaderNodeSeparateColor'); L(tex('N', True).outputs['Color'], sn.inputs[0])
    inv = N('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    L(sn.outputs['Green'], inv.inputs[1])
    cn = N('ShaderNodeCombineColor'); L(sn.outputs['Red'], cn.inputs['Red']); L(inv.outputs[0], cn.inputs['Green']); L(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = N('ShaderNodeNormalMap'); L(cn.outputs[0], nm.inputs['Color']); L(nm.outputs['Normal'], b.inputs['Normal'])
    surf = b.outputs[0]
    if os.path.exists(base + '_T.png'):
        t = tex('T', False)
        tr = N('ShaderNodeBsdfTranslucent'); L(t.outputs['Color'], tr.inputs['Color'])
        lum = N('ShaderNodeRGBToBW'); L(t.outputs['Color'], lum.inputs[0])
        fac = N('ShaderNodeMath'); fac.operation = 'MULTIPLY'; fac.inputs[1].default_value = 1.1; fac.use_clamp = True
        L(lum.outputs[0], fac.inputs[0])
        mx = N('ShaderNodeMixShader'); L(fac.outputs[0], mx.inputs['Fac']); L(surf, mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
        surf = mx.outputs[0]
        # clear drops: very smooth painted regions act as liquid
        g = N('ShaderNodeBsdfGlass'); L(bc.outputs['Color'], g.inputs['Color']); g.inputs['IOR'].default_value = 1.34; g.inputs['Roughness'].default_value = .0
        if slot != 'honey':
            isd = N('ShaderNodeMath'); isd.operation = 'LESS_THAN'; isd.inputs[1].default_value = .045
            L(orm.outputs['Green'], isd.inputs[0])
            m3 = N('ShaderNodeMixShader'); L(isd.outputs[0], m3.inputs['Fac']); L(surf, m3.inputs[1]); L(g.outputs[0], m3.inputs[2]); surf = m3.outputs[0]
        else:
            m3 = N('ShaderNodeMixShader'); m3.inputs['Fac'].default_value = .35; L(surf, m3.inputs[1]); L(g.outputs[0], m3.inputs[2]); surf = m3.outputs[0]
    L(surf, out.inputs['Surface'])
    return m

MESH = {}
def mesh(name):
    if name in MESH: return MESH[name]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f'{EXPORT}/{name}.fbx', colors_type='LINEAR')
    new = [o for o in bpy.data.objects if o not in before]
    ob = [o for o in new if o.type == 'MESH' and not o.name.startswith('UCX_')][0]
    me = ob.data
    me.transform(ob.matrix_world)
    for i, s in enumerate(me.materials):
        me.materials[i] = material(s.name.split('.')[0])
    MESH[name] = me
    for o in new: bpy.data.objects.remove(o)
    return me

def put(name, M=None):
    o = bpy.data.objects.new(name, mesh(name))
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = M if M is not None else Matrix.Identity(4)
    return o

def T(*p): return Matrix.Translation(p)
def Rz(d): return Matrix.Rotation(math.radians(d), 4, 'Z')
def Rx(d): return Matrix.Rotation(math.radians(d), 4, 'X')
def Ry(d): return Matrix.Rotation(math.radians(d), 4, 'Y')
def S(x, y=None, z=None): return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))
def xf(pos, rot=(0, 0, 0), scale=1.0, mirror=False):
    return Matrix.Translation(pos) @ Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((scale, -scale if mirror else scale, scale, 1))

def bounds(objs):
    P = []
    for o in objs:
        me = o.data
        v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        M = np.array(o.matrix_world)
        P.append(v @ M[:3, :3].T + M[:3, 3])
    P = np.concatenate(P)
    return P.min(0), P.max(0), P

def render(path, objs, az=-60, el=24, zoom=1.0, ground=True, ball=True, sun_az=None, res=(1280, 860), exposure=0.0, lift=None, ballpos=None, look=None, lens=70):
    sc = bpy.context.scene
    lo, hi, P = bounds(objs)
    az = float(opt.get('az', az)); el = float(opt.get('el', el)); zoom = float(opt.get('zoom', zoom))
    size = float(max(hi - lo))
    ctr = (lo + hi) / 2
    a, e = math.radians(az), math.radians(el)
    view = np.array((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    right = np.array((-math.sin(a), math.cos(a), 0))
    extra = []
    gz = lo[2] if lift is None else lift
    if ball:
        bp = ballpos
        if bp is None:
            s = (P - ctr) @ right
            bp = ctr + right * (s.max() + .75); bp = (bp[0], bp[1], gz + .5)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.5, location=bp)
        o = bpy.context.object; bpy.ops.object.shade_smooth()
        m = bpy.data.materials.new('ball'); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (.12, .75, .2, 1); b.inputs['Roughness'].default_value = .02; b.inputs['IOR'].default_value = 1.35
        b.inputs['Transmission Weight'].default_value = 1
        o.data.materials.append(m); extra.append(o)
    pts = np.concatenate([P] + [np.array([np.array(o.location) + d for d in ((.5, 0, .5), (-.5, 0, -.5), (0, .5, 0), (0, -.5, 0))]) for o in extra])
    lo2, hi2 = pts.min(0), pts.max(0)
    ctr = (lo2 + hi2) / 2 if look is None else np.array(look, float)
    cam = bpy.data.cameras.new('c'); cam.lens = lens; cam.sensor_width = 36
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    fwd = -view; up = np.cross(right, fwd)
    th = 18 / lens; tv = th * res[1] / res[0]
    q = pts - ctr
    x = np.abs(q @ right); y = np.abs(q @ up); z = q @ fwd
    dist = float(np.max(np.maximum(x / th, y / tv) - z)) * 1.07 / zoom
    co.location = Vector(ctr + view * dist)
    co.rotation_euler = Vector(fwd).to_track_quat('-Z', 'Y').to_euler()
    cam.clip_end = 5000
    cam.dof.use_dof = True; cam.dof.focus_distance = dist; cam.dof.aperture_fstop = max(.25, 2.2 / max(size, .3)) if size < 12 else 2.0
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=max(size, 2) * 60, location=(0, 0, gz - .006))
        o = bpy.context.object; extra.append(o)
        m = bpy.data.materials.new('floor'); m.use_nodes = True; nt = m.node_tree
        b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .75
        tc = nt.nodes.new('ShaderNodeTexCoord'); no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.2; no.inputs['Detail'].default_value = 9
        nt.links.new(tc.outputs['Object'], no.inputs['Vector'])
        rp = nt.nodes.new('ShaderNodeValToRGB'); el_ = rp.color_ramp.elements
        el_[0].position = .35; el_[0].color = (.035, .022, .012, 1); el_[1].position = .7; el_[1].color = (.17, .11, .06, 1)
        nt.links.new(no.outputs['Fac'], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs['Base Color'])
        bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Distance'].default_value = .06
        nt.links.new(no.outputs['Fac'], bu.inputs['Height']); nt.links.new(bu.outputs[0], b.inputs['Normal'])
        o.data.materials.append(m)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.30, .38, .48, 1); bg.inputs['Strength'].default_value = .75
    def sun(azd, eld, col, strength, ang):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = strength; l.color = col; l.angle = math.radians(ang)
        o = bpy.data.objects.new('s', l); sc.collection.objects.link(o)
        a, e = math.radians(azd), math.radians(eld)
        o.rotation_euler = Vector((-math.cos(e) * math.cos(a), -math.cos(e) * math.sin(a), -math.sin(e))).to_track_quat('-Z', 'Y').to_euler()
        extra.append(o)
    sun(az + 140 if sun_az is None else sun_az, 26, (1.0, .70, .42), 6.5, 2)       # low warm back light
    sun(az - 45, 35, (1.0, .9, .8), 1.3, 20)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 8
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = exposure
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for o in extra + [co]: bpy.data.objects.remove(o)
    print('RENDERED', path, flush=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear(); MESH.clear()

def main():
    import scenes
    os.makedirs(OUT, exist_ok=True)
    for name in args:
        reset()
        scenes.make(name, sys.modules[__name__])

sys.path.insert(0, HERE); sys.dont_write_bytecode = True
main()
