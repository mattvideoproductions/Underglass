"""Scene recipes for preview.py. make(name, P) where P is the preview module.
Assemblies are rebuilt only from the exported FBX and json files."""
import math, json
from mathutils import Matrix, Vector

CELL = (640, 440)

def make(name, P):
    if name.startswith('SM_'):                       # one asset, one sheet cell
        kw = dict(VIEWS.get(name, {}))
        o = P.put(name)
        P.render(f'{P.SCRATCH}/cell_{name}.png', [o], res=CELL, **kw)
        return
    SCENES[name](P)

def done(P, name, objs, **kw):
    P.render(f'{P.OUT}/{name}.png', objs, **kw)

def dandelion(P):
    d = json.load(open(f'{P.EXPORT}/dandelion.json'))
    objs = [P.put('SM_DandelionStalk')]
    for i, s in enumerate(d['seeds']):
        if i % 13 == 5 or i % 17 == 3: continue                 # a few already blown away
        objs.append(P.put(s['mesh'], P.xf(s['pos_m'], s['rot_euler_deg_xyz'], s['scale'])))
    objs.append(P.put('SM_DandelionSeed', P.xf((1.7, -1.2, .02), (0, 62, 30))))
    objs.append(P.put('SM_DandelionSeed_B', P.xf((2.6, 0.7, 4.1), (14, -22, 0))))
    done(P, 'A1_dandelion', objs, az=-68, el=9, res=(1100, 1280))

def mint(P):
    objs = [P.put('SM_MintSprig'), P.put('SM_MintLeaf', P.xf((2.2, -2.2, .12), (0, 6, -35))), P.put('SM_MintLeaf_B', P.xf((.6, -3.3, .1), (10, 4, 20)))]
    done(P, 'A2_mint', objs, az=-70, el=19, res=(1100, 1200), lift=0.0)

def strawberry(P):
    objs = [P.put('SM_StrawberryPlant', P.xf((-2.6, 1.6, 0))), P.put('SM_Strawberry', P.xf((1.3, -1.9, 1.12), (-86, 0, 25))),
            P.put('SM_StrawberryBitten', P.xf((4.6, -.4, 3.7), (0, 0, -105))), P.put('SM_StrawberryUnripe', P.xf((3.9, -3.4, 1.12), (86, 0, 130)))]
    done(P, 'A3_strawberry', objs, az=-78, el=17, res=(1280, 900), lift=0.0)

def sundew(P):
    d = json.load(open(f'{P.EXPORT}/sundew.json'))
    objs = [P.put('SM_Sundew')] + [P.put(s['mesh'], P.xf(s['pos_m'], s['rot_euler_deg_xyz'], s['scale'])) for s in d['paddles']]
    done(P, 'A4_sundew', objs, az=-70, el=26, res=(1280, 960))

def pods(P):
    objs = [P.put('SM_SeedPodStalk'), P.put('SM_SeedPod_L'), P.put('SM_SeedPod_R')]
    for o, sgn in ((objs[1], -1), (objs[2], 1)): o.matrix_world = Matrix.Rotation(math.radians(9 * sgn), 4, 'X')
    for o, x, a in ((P.put('SM_SeedPod_L'), 1.9, -118), (P.put('SM_SeedPod_R'), 1.9, 118)):
        o.matrix_world = P.T(x, .0, 1.6) @ P.Rx(a); objs.append(o)
    for i, (x, y) in enumerate(((.9, -.5), (1.4, .2), (2.6, -.7), (.7, .55), (2.3, .5))):
        objs.append(P.put('SM_BalsamSeed', P.xf((x, y, 0), (0, 0, 70 * i), 1.0)))
    done(P, 'A5_seedpods', objs, az=-62, el=14, res=(1280, 1000))

def puffball(P):
    objs = [P.put('SM_PuffballMushroom'), P.put('SM_PuffballSmall', P.xf((1.3, -1.35, 0), (0, 0, 40))), P.put('SM_PuffballSmall', P.xf((-1.7, .7, 0), (6, 0, 200), .7))]
    done(P, 'A6_puffball', objs, az=-70, el=24, res=(1280, 900))

def fern(P):
    objs = [P.put('SM_FernSpores', P.xf((0, 0, 1.9), (-42, 0, 0)))]
    done(P, 'A7_fern_spores', objs, az=-90, el=-4, res=(1280, 800), ground=False, ball=True, lift=.4, ballpos=(3.9, -1.6, .75), sun_az=75)

def assemble(P, animal, offset=(0, 0, 0), rot=0.0, pose=None):
    """Rebuild from assembly.json: every part placed at its rest joint; pose[part] = degrees about its axis."""
    A = json.load(open(f'{P.EXPORT}/assembly.json'))[animal]
    pose = pose or {}
    delta = {}; objs = []; pending = list(A)
    base = P.T(*offset) @ P.Rz(rot)
    while pending:
        e = pending.pop(0)
        if e['parent'] and e['parent'] not in delta:
            pending.append(e); continue
        d = delta[e['parent']] if e['parent'] else Matrix.Identity(4)
        if pose.get(e['part']):
            j = P.T(*e['joint_position_m'])
            d = d @ j @ Matrix.Rotation(math.radians(pose[e['part']]), 4, Vector(e['joint_axis'])) @ j.inverted()
        delta[e['part']] = d
        M = base @ d @ P.xf(e['joint_position_m'], e['rest_rotation_deg'], e.get('scale', 1.0), e['mirror'])
        objs.append(P.put(e['mesh'], M))
    return objs

def ant(P):
    objs = assemble(P, 'ant') + assemble(P, 'ant', (-.1, .75, 0), -55, {'antenna_L': 20, 'leg_0_L': 15})
    done(P, 'B1_ant', objs, az=-55, el=24, res=(1280, 860), ballpos=(-1.25, 1.0, .5), zoom=1.45, look=(.0, .28, .12))

def ladybird(P):
    objs = assemble(P, 'ladybird') + assemble(P, 'ladybird', (-1.2, 2.6, 0), -40, {'elytron_L': 55, 'elytron_R': 55, 'wing_L': -42, 'wing_R': -42})
    done(P, 'B2_ladybird', objs, az=-48, el=26, res=(1280, 900))

def spider(P):
    objs = assemble(P, 'spider')
    done(P, 'B3_spider', objs, az=-42, el=30, res=(1280, 900))

def moth(P):
    objs = assemble(P, 'moth', (0, 0, .02), -20)
    done(P, 'B4_moth', objs, az=-48, el=40, res=(1280, 900))

def worm(P):
    objs = []
    A = json.load(open(f'{P.EXPORT}/assembly.json'))['worm']
    # a curving, crawling pose: bend every joint, keep the chain connected
    bends = [0, -10, -14, -16, -12, -4, 8, 15, 18, 16, 10, 2, -8, -14, -16, -12]
    M = P.T(1.5, 0, .23) @ P.Rz(8)
    for i, e in enumerate(A):
        if i:
            prev = A[i - 1]['joint_position_m']
            M = M @ P.T(*(Vector(e['joint_position_m']) - Vector(prev))) @ P.Rz(bends[i % len(bends)] * 1.6)
        objs.append(P.put(e['mesh'], M @ P.S(e.get('scale', 1.0))))
    done(P, 'B5_earthworm', objs, az=-70, el=42, res=(1280, 860))

def chrysalis(P):
    stem = []
    objs = [P.put('SM_Chrysalis', P.T(-.8, 0, 3.0) @ P.Rz(-50)), P.put('SM_ChrysalisOpen', P.T(.95, -.2, 3.0) @ P.Rz(-55))]
    done(P, 'B6_chrysalis', objs, az=-55, el=7, res=(1280, 1000), lift=0.0)

def sheds(P):
    objs = [P.put('SM_CicadaShell', P.T(-1.3, 0, 0) @ P.Rz(-25)), P.put('SM_WoodlouseShed', P.T(1.7, -.3, 0) @ P.Rz(-50))]
    done(P, 'B7_sheds', objs, az=-70, el=30, res=(1280, 860))

def watch(P):
    A = json.load(open(f'{P.EXPORT}/assembly.json'))['watch']
    objs = assemble(P, 'watch')
    done(P, 'C_watch', objs, az=-84, el=50, res=(1280, 960))

def web(P):
    d = json.load(open(f'{P.EXPORT}/web.json'))
    import bpy
    cu = bpy.data.curves.new('web', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .006; cu.bevel_resolution = 1
    for l in d['links']:
        sp = cu.splines.new('POLY'); sp.points.add(1)
        for i, n in enumerate((l['a'], l['b'])):
            q = d['nodes'][n]['pos_m']; sp.points[i].co = (q[0], q[1], q[2] + 4.6, 1)
    m = bpy.data.materials.new('silk'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.85, .85, .8, 1); b.inputs['Roughness'].default_value = .2
    cu.materials.append(m)
    o = bpy.data.objects.new('web', cu); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH')
    done(P, 'C_web', [o], az=-90, el=2, res=(960, 960), lift=0.0, ball=True)

SCENES = dict(watch=watch, web=web, moth=moth, worm=worm, chrysalis=chrysalis, sheds=sheds, ant=ant, ladybird=ladybird, spider=spider, dandelion=dandelion, mint=mint, strawberry=strawberry, sundew=sundew, pods=pods, puffball=puffball, fern=fern)

VIEWS = {
    'SM_Feather': dict(az=-80, el=52), 'SM_Candle': dict(az=-70, el=24), 'SM_Thimble': dict(az=-60, el=26),
    'SM_PocketWatch': dict(az=-72, el=40), 'SM_PaperBoat': dict(az=-64, el=20), 'SM_Spectacles': dict(az=-28, el=22),
    'SM_Feather_Small': dict(az=-80, el=40),
    'SM_Honeycomb': dict(az=-65, el=36),
    'SM_SoilHeap_A': dict(az=-65, el=22), 'SM_SoilHeap_B': dict(az=-65, el=22),
    'SM_SoilPot': dict(az=-65, el=34), 'SM_SoilPotSmall': dict(az=-65, el=34), 'SM_SoilPotLarge': dict(az=-65, el=34),
    'SM_GardenGround': dict(az=-90, el=14, ground=False, ball=False),
    'SM_Hedge': dict(az=-72, el=6, ball=False),
}
