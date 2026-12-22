"""Rebuild each animal from the exported FBX files + assembly.json alone, and render it.
blender -b --factory-startup -P Tools/art/creatures/preview.py -- [woodlouse woodlouse_curled beetle snail] [--curl-report] [--az=.. --el=.. --zoom=.. --at=x,y,z --out=name]
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
EXPORT = f'{ROOT}/Art/Export/creatures'
TEX = f'{ROOT}/Art/Textures'
OUT = f'{ROOT}/Art/Preview/creatures'
SCRATCH = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/creatures')
ASM = json.load(open(f'{EXPORT}/assembly.json'))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = {a[2:].split('=')[0]: (a.split('=')[1] if '=' in a else '1') for a in args if a.startswith('--')}
args = [a for a in args if not a.startswith('--')]

def material(slot):
    m = bpy.data.materials.new('p_' + slot)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled')
    def tex(suf, nc):
        t = N('ShaderNodeTexImage')
        t.image = bpy.data.images.load(f'{TEX}/{slot}_{suf}.png', check_existing=True)
        if nc: t.image.colorspace_settings.name = 'Non-Color'
        t.extension = 'EXTEND'
        return t
    if not os.path.exists(f'{TEX}/{slot}_BC.png'):
        b.inputs['Base Color'].default_value = (.12, .11, .1, 1); b.inputs['Roughness'].default_value = .45
        L(b.outputs[0], out.inputs['Surface'])
        return m
    bc = tex('BC', False); L(bc.outputs['Color'], b.inputs['Base Color'])
    orm = N('ShaderNodeSeparateColor'); L(tex('ORM', True).outputs['Color'], orm.inputs[0])
    L(orm.outputs['Green'], b.inputs['Roughness'])
    sn = N('ShaderNodeSeparateColor'); L(tex('N', True).outputs['Color'], sn.inputs[0])
    inv = N('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    L(sn.outputs['Green'], inv.inputs[1])
    cn = N('ShaderNodeCombineColor'); L(sn.outputs['Red'], cn.inputs['Red']); L(inv.outputs[0], cn.inputs['Green']); L(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = N('ShaderNodeNormalMap'); L(cn.outputs[0], nm.inputs['Color']); L(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['IOR'].default_value = 1.5
    t = tex('T', False)
    tr = N('ShaderNodeBsdfTranslucent'); L(t.outputs['Color'], tr.inputs['Color'])
    lum = N('ShaderNodeRGBToBW'); L(t.outputs['Color'], lum.inputs[0])
    fac = N('ShaderNodeMath'); fac.operation = 'MULTIPLY'; fac.inputs[1].default_value = 1.1; fac.use_clamp = True
    L(lum.outputs[0], fac.inputs[0])
    mx = N('ShaderNodeMixShader'); L(fac.outputs[0], mx.inputs['Fac']); L(b.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    if slot == 'creature_wing':
        tp = N('ShaderNodeBsdfTransparent')
        m2 = N('ShaderNodeMixShader'); m2.inputs['Fac'].default_value = .3
        L(mx.outputs[0], m2.inputs[1]); L(tp.outputs[0], m2.inputs[2])
        L(m2.outputs[0], out.inputs['Surface'])
    else:
        L(mx.outputs[0], out.inputs['Surface'])
    return m

def load_meshes(entries):
    meshes, mats = {}, {}
    for e in entries:
        n = e['mesh']
        if n in meshes:
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=f'{EXPORT}/{n}.fbx', colors_type='LINEAR')
        new = [o for o in bpy.data.objects if o not in before]
        ob = [o for o in new if o.type == 'MESH' and not o.name.startswith('UCX_')][0]
        me = ob.data
        me.transform(ob.matrix_world)          # the FBX axis conversion only; the pivot stays at the origin
        for i, s in enumerate(me.materials):
            slot = s.name.split('.')[0]
            mats.setdefault(slot, material(slot))
            me.materials[i] = mats[slot]
        meshes[n] = me
        for o in new:
            bpy.data.objects.remove(o)
    return meshes

def rest_matrix(e, rot=None):
    R = Euler([math.radians(a) for a in (rot or e['rest_rotation_deg'])], 'XYZ').to_matrix().to_4x4()
    S = Matrix.Diagonal((1, -1 if e['mirror'] else 1, 1, 1))
    return Matrix.Translation(e['joint_position_m']) @ R @ S

def posed(entries, curl=0.0, extra=None):
    """curl 0..38 degrees; extra: {part: degrees about joint_axis}."""
    extra = extra or {}
    f = curl / 38.0
    delta, out = {}, {}
    pending = list(entries)
    while pending:
        e = pending.pop(0)
        if e['parent'] and e['parent'] not in delta:
            pending.append(e); continue
        d = delta[e['parent']] if e['parent'] else Matrix.Identity(4)
        ang = e.get('curl_deg', 0) * f + extra.get(e['part'], 0)
        if ang:
            j = Vector(e['joint_position_m'])
            d = d @ Matrix.Translation(j) @ Matrix.Rotation(math.radians(ang), 4, Vector(e['joint_axis'])) @ Matrix.Translation(-j)
        delta[e['part']] = d
        rot = None
        if f and 'curled_rotation_deg' in e:
            rot = [a + (b - a) * f for a, b in zip(e['rest_rotation_deg'], e['curled_rotation_deg'])]
        out[e['part']] = d @ rest_matrix(e, rot)
    return out

def spawn(entries, meshes, mats, prefix=''):
    obs = {}
    for e in entries:
        o = bpy.data.objects.new(prefix + e['part'], meshes[e['mesh']])
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = mats[e['part']]
        obs[e['part']] = o
    return obs

# ------------------------------------------------------------ curl report
def largest_shell(me):
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, best = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop(); comp.append(a.index)
            for ed in a.link_edges:
                b = ed.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); stack.append(b)
        if len(comp) > len(best):
            best = comp
    keep = set(best)
    V = np.array([v.co for v in bm.verts])
    ids = {i: k for k, i in enumerate(sorted(keep))}
    F = [[ids[v.index] for v in f.verts] for f in bm.faces if f.verts[0].index in keep]
    bm.free()
    return V[sorted(keep)], F

def curl_report():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    entries = ASM['woodlouse']
    meshes = load_meshes(entries)
    shells = {e['part']: largest_shell(meshes[e['mesh']]) for e in entries if not e['part'].startswith(('leg', 'antenna'))}
    pairs = [('plate_0', 'head')] + [('plate_%d' % i, 'plate_%d' % (i + 1)) for i in range(6)] + [('plate_6', 'tail'), ('head', 'tail'), ('head', 'plate_6'), ('tail', 'plate_0')]
    dirs = [Vector((.577, .577, .577)), Vector((-.7, .3, .648)), Vector((.1, -.9, -.424))]
    rows = []
    for curl in (0, 20, 38):
        W = posed(entries, curl)
        world = {}
        for p, (V, F) in shells.items():
            M = np.array(W[p])
            P = V @ M[:3, :3].T + M[:3, 3]
            world[p] = (P, BVHTree.FromPolygons([tuple(v) for v in P], F))
        print(f'CURL {curl:2d} deg   pair                 crossing_tris  max_depth_m  verts_inside   max_poke_through_m')
        for a, b in pairs:
            (PA, TA), (PB, TB) = world[a], world[b]
            cross = len(TA.overlap(TB))
            depth, inside, nv = 0.0, 0, 0
            for P, tree, other in ((PA, TB, PB), (PB, TA, PA)):
                lo, hi = other.min(0), other.max(0)
                sel = np.where(np.all((P > lo) & (P < hi), axis=1))[0]
                for i in sel[::2]:
                    o = Vector(P[i]); votes = 0
                    loc, nr, _, dist = tree.find_nearest(o)
                    if dist is None or dist < .002:
                        continue
                    for d in dirs:
                        c, q = 0, o
                        while c < 30:
                            h = tree.ray_cast(q, d)
                            if h[0] is None:
                                break
                            c += 1; q = h[0] + d * 1e-5
                        votes += c % 2
                    if votes >= 2:
                        inside += 1; depth = max(depth, dist)
                nv += len(sel[::2])
            # how far the rear (inner) part shows outside the front part that should cover it
            poke, where = 0.0, None
            if (a, b) in pairs[:8]:
                Mb = W[b]; Mi = Mb.inverted()
                for i in range(0, len(PB), 2):
                    o = Vector(PB[i]); loc = Mi @ o
                    d = (Mb @ Vector((loc.x, loc.y * .35, -.25)) - o)
                    if d.length < 1e-4:
                        continue
                    d.normalize()
                    h = TA.ray_cast(o, d, .2)
                    if h[0] is not None and h[3] > .002:
                        # count only if the vertex is on the outside of B (its visible skin)
                        out = TB.ray_cast(o - d * 1e-4, -d, .06)
                        if out[0] is None:
                            if h[3] > poke:
                                poke, where = h[3], tuple(np.round(loc, 3))
            row = dict(curl=curl, pair=f'{a}/{b}', crossing_tris=cross, max_depth_m=round(depth, 4), inside_frac=round(inside / max(nv, 1), 4), poke_m=round(poke, 4), poke_at=str(where))
            rows.append(row)
            if cross or inside or poke:
                print(f"            {row['pair']:22s} {cross:8d}      {depth:8.4f}     {inside:6d}/{nv:<6d}   {poke:8.4f} {where if 'where' in opt else ''}", flush=True)
    json.dump(rows, open(f'{SCRATCH}/curl_report.json', 'w'), indent=1)

# ------------------------------------------------------------ render
def simple(name, color, rough, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m

def ground(z, size, scale):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z - .002))
    g = bpy.context.object
    m = simple('soil', (.06, .04, .025), .85)
    nt = m.node_tree; N, L = nt.nodes.new, nt.links.new
    b = nt.nodes['Principled BSDF']
    tc = N('ShaderNodeNewGeometry')
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2 / scale; nz.inputs['Detail'].default_value = 9; nz.inputs['Roughness'].default_value = .65
    L(tc.outputs['Position'], nz.inputs['Vector'])
    vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 7 / scale
    L(tc.outputs['Position'], vo.inputs['Vector'])
    ramp = N('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .34; ramp.color_ramp.elements[0].color = (.018, .011, .007, 1)
    ramp.color_ramp.elements[1].position = .72; ramp.color_ramp.elements[1].color = (.17, .105, .055, 1)
    L(nz.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], b.inputs['Base Color'])
    add = N('ShaderNodeMath'); add.operation = 'SUBTRACT'; L(nz.outputs['Fac'], add.inputs[0]); L(vo.outputs['Distance'], add.inputs[1])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .12 * scale
    L(add.outputs[0], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    g.data.materials.append(m)

VIEWS = {  # az, el, zoom, lens
    'woodlouse': (38, 27, 1.0, 100), 'woodlouse_curled': (52, 17, 1.0, 100), 'beetle': (34, 27, 1.0, 90), 'snail': (-62, 16, 1.0, 90)}

def render(view):
    animal = view.split('_')[0]
    curled = view.endswith('curled')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    entries = ASM[animal]
    meshes = load_meshes(entries)
    extra = json.loads(open(f'{SCRATCH}/pose.json').read()) if opt.get('pose') else None
    W = posed(entries, 38 if curled else float(opt.get('curl', 0)), extra)
    obs = spawn(entries, meshes, W)
    bpy.context.view_layer.update()
    pts = []
    for o in obs.values():
        V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
        M = np.array(o.matrix_world)
        pts.append(V[::23] @ M[:3, :3].T + M[:3, 3])
    V = np.concatenate(pts)
    lo, hi = V.min(0), V.max(0)
    drop = 0.0
    if curled:                                           # rest the ball on the ground
        drop = -lo[2]
        for o in obs.values():
            o.matrix_world = Matrix.Translation((0, 0, drop)) @ o.matrix_world
        V = V + (0, 0, drop); lo, hi = V.min(0), V.max(0)
        print('CURLED BALL extents', np.round(hi - lo, 3))
    size = hi - lo
    dv = VIEWS[view]
    az = math.radians(float(opt.get('az', dv[0]))); el = math.radians(float(opt.get('el', dv[1])))
    zoom = float(opt.get('zoom', dv[2]))
    to_cam = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    right = Vector((-math.sin(az), math.cos(az), 0)); up = to_cam.cross(right)
    centre = Vector(tuple((lo + hi) / 2))
    rxy = np.array((right.x, right.y))
    half = float(np.max((V[:, :2] - np.array(centre[:2])) @ rxy))
    bpos = Vector((centre.x, centre.y, .5)) + right * (half + .55) - Vector((math.cos(az), math.sin(az), 0)) * .4
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=.5, location=bpos)
    ball = bpy.context.object; ball.data.shade_smooth()
    ball.data.materials.append(simple('jelly', (.12, .75, .2), .05, **{'Transmission Weight': .9, 'IOR': 1.38, 'Emission Color': (.04, .4, .07, 1), 'Emission Strength': .12}))
    ground(0.0, max(size) * 30 + 30, max(.6, float(max(size)) / 5))
    frame = [Vector(tuple(v)) for v in V[::3]] + [bpos + Vector((dx, dy, dz)) * .5 for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    w, h = 1280, 820
    cd.lens = dv[3]; cd.sensor_width = 36
    tx = 18 / dv[3]; ty = tx * h / w
    xs = [p.dot(right) for p in frame]; ys = [p.dot(up) for p in frame]
    target = right * ((max(xs) + min(xs)) / 2) + up * ((max(ys) + min(ys)) / 2) + to_cam * centre.dot(to_cam)
    dist = 0
    for p in frame:
        q = p - target
        dist = max(dist, q.dot(to_cam) + abs(q.dot(right)) / tx, q.dot(to_cam) + abs(q.dot(up)) / ty)
    dist *= 1.04
    if 'at' in opt:
        target = Vector(tuple(float(v) for v in opt['at'].split(',')))
    dist /= zoom
    cam.location = target + to_cam * dist
    cam.rotation_euler = to_cam.to_track_quat('Z', 'Y').to_euler()
    cd.clip_end = dist * 8 + 200; cd.clip_start = .02
    cd.dof.use_dof = True
    cd.dof.focus_distance = dist - min(size[0], size[1]) * .18
    cd.dof.aperture_fstop = .5 / max(.5, float(max(size)) / 3) if not opt.get('sharp') else 32
    cd.dof.aperture_fstop = float(opt.get('fstop', {'woodlouse': .55, 'beetle': .3, 'snail': .3}[animal]))

    def sun(name, az_, el_, energy, color, angle):
        L = bpy.data.lights.new(name, 'SUN'); L.energy = energy; L.color = color; L.angle = math.radians(angle)
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
        d = Vector((math.cos(el_) * math.cos(az_), math.cos(el_) * math.sin(az_), math.sin(el_)))
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    sun('back', az + math.radians(148), math.radians(21), 6.0, (1.0, .60, .30), 2.0)
    sun('key', az - math.radians(48), math.radians(38), 2.6, (1.0, .84, .66), 9.0)
    sun('fill', az + math.radians(55), math.radians(50), .8, (.62, .74, 1.0), 40)
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    bg = wd.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.30, .38, .40, 1); bg.inputs['Strength'].default_value = .55
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = int(opt.get('samples', 64)); sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 8
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.filepath = f'{SCRATCH}/{opt["out"]}.png' if 'out' in opt else f'{OUT}/{view}.png'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath, flush=True)

def pivot_report():
    """Each FBX alone: its origin is the joint. Compare with where assembly.json puts that joint."""
    for animal, entries in ASM.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        meshes = load_meshes(entries)
        for e in entries:
            me = meshes[e['mesh']]
            V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
            k = np.empty(len(me.color_attributes[0].data) * 4); me.color_attributes[0].data.foreach_get('color', k)
            near = float(np.linalg.norm(V, axis=1).min())
            lo, hi = V.min(0), V.max(0)
            print(f"PIVOT {animal:9s} {e['part']:11s} joint {str(e['joint_position_m']):24s} mesh_bounds_rel_pivot x[{lo[0]:5.2f},{hi[0]:5.2f}] y[{lo[1]:5.2f},{hi[1]:5.2f}] z[{lo[2]:5.2f},{hi[2]:5.2f}] nearest_vert {near:.3f} A_max {k[3::4].max():.2f}")

if 'pivots' in opt:
    pivot_report()
if 'curl-report' in opt:
    curl_report()
for v in args:
    render(v)
