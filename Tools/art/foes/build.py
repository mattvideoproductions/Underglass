"""Jumping spider, soft-mode beetle and centipede.
bash Tools/blender.sh Tools/art/foes/build.py [spider cent]
Uses the life lane's mesh pipeline, redirected to Art/Export/foes. Units: authoring metres, +X forward, +Y left, Z up.
The game shrinks them: spider x1/3 (body 2.4 -> 80 uu), centipede x0.2 (segment spacing 1.0 -> 20 uu)."""
import bpy, sys, os
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'life'))
import core
from core import *
from bits import *
from crawl import loft, surf_hairs, limb
core.EXPORT = f'{core.ROOT}/Art/Export/foes'
core.SCRATCH = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/foes')
core.PAINTED = {'foes_spider', 'foes_fur', 'foes_cent'}
S, F, C = 'foes_spider', 'foes_fur', 'foes_cent'

def fur(sheets, n, length, hr, r, kind, lean, lift=.7, mask=None, segs=3):
    h = surf_hairs(sheets, n, length, hr, r, kind, F, lean=lean, lift=lift, mask=mask, segs=segs)
    return h if isinstance(h, list) else [h]

def part(name, items, notes, hulls=None, ao=True):
    ao = True if ao else (lambda V: np.zeros(len(V)))
    V = np.concatenate([(i.P if isinstance(i, Sheet) else i.V).reshape(-1, 3) for i in items if not getattr(i, 'kind', '').endswith('hair')])
    return P_(name, items, [cloudpts(V, 36)] if hulls is None else hulls, collision='convex', notes=notes, ao=ao)

# ---------------------------------------------------------------- jumping spider
def eye(name, rad):
    # a unit of glass: the retina is drawn by the material from the view direction
    return part(name, [tag(ellipsoid((0, 0, 0), (rad * .92, rad, rad), 'glass', 20, 28), 'foes_eye')], 'eye, pivot at centre, looks +X', hulls=[], ao=False)

def g_spider():
    r = rng('jumper')
    # cephalothorax: tall, square-faced, the whole of it turns to look
    lump = lambda P, u, a: (fbm(P * 7, 31, 3) - .5) * .035
    ceph = loft([-.52, -.40, -.10, .22, .50, .68, .76], [.16, .40, .55, .58, .54, .44, .30], [.86, 1.10, 1.24, 1.30, 1.27, 1.16, 1.00], [.66, .52, .46, .46, .48, .56, .66], 'ceph', 52, 60, disp=lump)
    head = [tag(ceph, S)]
    # the small eyes sit on the top and corners of the head in black mounds
    for sg in (1, -1):
        for (x, y, z, rr) in ((.62, .40, 1.05, .105), (.38, .47, 1.20, .048), (.10, .46, 1.22, .08)):
            head.append(tag(ellipsoid((x, sg * y, z), (rr, rr, rr), 'eye', 12, 14), S))
            head.append(tag(ellipsoid((x - rr * .5, sg * y * .96, z - rr * .25), (rr * 1.3,) * 3, 'socket', 9, 11), S))
        # sockets of the big front pair (the glass itself is a separate part, so it can glint and move)
        head.append(tag(ellipsoid((.58, sg * .215, 1.00), (.17, .235, .235), 'socket', 14, 18), S))
        # chelicerae: two heavy, iridescent jaws
        head.append(tag(tube([(.62, sg * .15, .70), (.80, sg * .17, .54), (.80, sg * .15, .28)], capr([(0, .12), (.35, .15), (1, .085)], .12, .1), kind='chel', nring=26, nseg=24,
                             disp=lambda P, s, a: (fbm(P * 26, 33, 3) - .5) * .012), S))
        head.append(tag(tube([(.80, sg * .15, .30), (.85, sg * .09, .17), (.78, sg * .02, .14)], lambda q: .05 * (1 - .9 * q), kind='fang', nring=16, nseg=10), S))
    face = lambda P, N: (P[:, 0] > .60) & (P[:, 2] > .78) & (np.abs(np.abs(P[:, 1]) - .225) < .25) & (P[:, 2] < 1.27)
    head += fur([ceph], 3400, .085, .0062, r, 'ceph_hair', (.5, 0, .5), .68, mask=lambda P, N: ~face(P, N))
    # brows: two tufts and a pale moustache over the jaws
    head += fur([ceph], 200, .13, .006, r, 'brow_hair', (.2, 0, 1), .45, mask=lambda P, N: (P[:, 0] > .42) & (P[:, 2] > 1.24) & (np.abs(np.abs(P[:, 1]) - .24) < .14))
    head += fur([ceph], 420, .11, .0055, r, 'stache_hair', (.6, 0, -.8), .5, mask=lambda P, N: (P[:, 0] > .58) & (P[:, 2] < .80))
    parts = [part('SM_JS_Head', head, 'cephalothorax with face, small eyes and jaws; pivot under the body on the ground', hulls=[cloudpts(ceph.P, 36)])]
    # abdomen: pivot at the waist, so it can drop and wag
    ab = loft([-1.66, -1.52, -1.20, -.86, -.60, -.44], [.10, .38, .56, .52, .32, .10], [.84, 1.10, 1.28, 1.24, 1.08, .90], [.68, .48, .40, .46, .58, .70], 'abd', 56, 64, disp=lump)
    a = [tag(ab, S)]
    for sg in (-1, 1):
        a.append(tag(tube([(-1.60, sg * .07, .74), (-1.78, sg * .11, .70)], capr([(0, .06), (1, .02)], .1, .25), kind='spin', nring=8, nseg=10), S))
    a += fur([ab], 4200, .14, .0066, r, 'abd_hair', (-1, 0, .25), .62)
    a += fur([ab], 180, .24, .0045, r, 'long_hair', (-1, 0, .5), .6)
    ap = part('SM_JS_Abdomen', a, 'abdomen; pivot at the waist', hulls=[cloudpts(ab.P, 36)]); ap.pivot = np.array((-.46, 0, .80)); parts.append(ap.localise())
    # legs: short and thick, each segment along +X from its joint
    def seg(name, L, r0, r1, arch, hairn, tip=False):
        pts = [(0, 0, 0), (L * .5, 0, arch), (L, 0, 0)]
        t = tube(pts, capr([(0, r0 * .82), (.14, r0), (.5, (r0 + r1) * .52), (.86, r1 * 1.12), (1, r1 * .84)], .07, .09), kind='leg', nring=26, nseg=18,
                 disp=lambda P, s, an: (fbm(P * 12, 35, 3) - .5) * r0 * .16)
        t.fields['along'] = np.clip(t.P[..., 0] / L, 0, 1)
        items = [tag(t, S)]
        h = fur([t], hairn, r0 * .72, .0048, r, 'leg_hair', (1, 0, 0), .62)
        for q in h: q.fields['along'] = np.clip(q.P[..., 0] / L, 0, 1)
        items += h
        if tip:
            for sg in (-1, 1):
                items.append(tag(tube([(L - .02, 0, 0), (L + .05, sg * .035, -.02), (L + .06, sg * .055, -.08)], lambda q: .022 * (1 - .85 * q), kind='claw', nring=8, nseg=7), S))
            brush = fur([t], 90, .07, .006, r, 'pad_hair', (.3, 0, -1), .2, mask=lambda P, N: (P[:, 0] > L * .8) & (P[:, 2] < 0))
            for q in brush: q.fields['along'] = np.ones(q.P.shape[:2])
            items += brush
        return part(name, items, f'leg segment along +X, {L} long', hulls=[])
    parts += [seg('SM_JS_Femur', .80, .135, .105, .05, 620), seg('SM_JS_Tibia', .76, .108, .075, .03, 520), seg('SM_JS_Tarsus', .52, .074, .040, 0, 300, True)]
    # palps: white fluffy mitts
    pl = [(0, 0, 0), (.14, .02, .04), (.26, .0, -.06), (.30, -.02, -.24)]
    pt = tube(pl, capr([(0, .075), (.4, .085), (.75, .10), (1, .06)], .1, .15), kind='palp', nring=28, nseg=18)
    parts.append(part('SM_JS_Palp', [tag(pt, S)] + fur([pt], 520, .10, .006, r, 'palp_hair', (.4, 0, -.5), .66), 'pedipalp, left; pivot at base', hulls=[]))
    parts += [eye('SM_JS_Eye', .185)]
    # arachnophobia switch: a round fluffy beetle
    d = loft([-1.45, -1.25, -.80, -.20, .30, .62, .76], [.18, .62, .84, .86, .72, .50, .24], [.82, 1.34, 1.66, 1.64, 1.44, 1.20, 1.00], [.62, .40, .34, .36, .42, .54, .68], 'dome', 56, 68,
             disp=lambda P, u, a: (fbm(P * 5, 37, 3) - .5) * .05 - .04 * np.exp(-(P[..., 1] / .03) ** 2) * (P[..., 0] < .05) * (np.sin(a) > 0))
    soft = [tag(d, S)]
    for sg in (1, -1):
        soft.append(tag(ellipsoid((.60, sg * .215, 1.00), (.18, .235, .235), 'socket', 14, 18), S))
        soft.append(tag(tube([(.55, sg * .2, 1.25), (.80, sg * .32, 1.56), (1.02, sg * .46, 1.60)], lambda q: .03 * (1 - .4 * q), kind='feeler', nring=18, nseg=8), S))
        soft.append(tag(ellipsoid((1.03, sg * .465, 1.60), (.075, .075, .075), 'feeler', 9, 11), S))
    soft += fur([d], 5600, .17, .0072, r, 'dome_hair', (-.6, 0, .4), .7, mask=lambda P, N: ~((P[:, 0] > .55) & (np.abs(np.abs(P[:, 1]) - .215) < .2) & (np.abs(P[:, 2] - 1.0) < .22)))
    parts.append(part('SM_JS_Soft', soft, 'soft mode body; same pivot as the head', hulls=[cloudpts(d.P, 36)]))
    return parts

# ---------------------------------------------------------------- centipede
def g_cent():
    r = rng('centipede'); parts = []
    def plate(x0, x1, w, top, kind, name_dens=1.0):
        xs = np.linspace(x0, x1, 6)
        return loft(xs, [w * .80, w * .95, w, w * .99, w * .92, w * .74], [top * .86, top * .96, top, top * .99, top * .93, top * .80], [.40, .34, .32, .32, .34, .40], kind, 30, 44,
                    disp=lambda P, u, a: (fbm(P * 6, 41, 3) - .5) * .022 - .035 * np.exp(-((np.abs(P[..., 1]) - w * .55) / .05) ** 2) * (np.sin(a) > .2) + .05 * np.exp(-((u - .06) / .04) ** 2) * (np.sin(a) > 0))
    def trunk(name, w, top):
        items = [tag(plate(-.66, .56, w, top, 'tergite'), C),
                 tag(loft([-.52, -.2, .2, .52], [w * .55, w * .82, w * .82, w * .55], [.56, .60, .60, .56], [.20, .10, .10, .20], 'belly', 18, 30, disp=lambda P, u, a: (fbm(P * 8, 43, 3) - .5) * .03), C)]
        for sg in (-1, 1):
            items.append(tag(ellipsoid((.02, sg * w * .82, .40), (.30, .16, .15), 'pleura', 12, 16, disp=lambda P: (fbm(P * 14, 44, 3) - .5) * .05), C))
        items += tag(fur([items[0]], 90, .10, .006, r, 'cent_hair', (-1, 0, .3), .5), C)
        return part(name, items, 'one trunk segment, pivot at its centre on the ground', hulls=[cloudpts(items[0].P, 24)])
    parts.append(trunk('SM_CP_Seg', 1.02, 1.00))
    # head: a flat shield, the venom claws curving in under it
    hd = loft([-.62, -.42, -.05, .38, .72, .92], [.66, .92, .98, .86, .56, .20], [.82, .98, 1.04, .96, .76, .56], [.36, .28, .28, .30, .36, .44], 'shield', 36, 46,
              disp=lambda P, u, a: (fbm(P * 6, 45, 3) - .5) * .024 - .03 * np.exp(-(P[..., 1] / .035) ** 2) * (np.sin(a) > .4) * (P[..., 0] < .2))
    h = [tag(hd, C)]
    for sg in (-1, 1):
        for k, (x, y, rr) in enumerate(((.55, .60, .085), (.44, .70, .065), (.34, .77, .055))):
            h.append(tag(ellipsoid((x, sg * y, .74 - .02 * k), (rr, rr, rr * .8), 'ocellus', 9, 11), C))
        base = [(.02, sg * .62, .34), (.55, sg * 1.02, .30), (1.02, sg * .84, .28)]
        h.append(tag(tube(base, capr([(0, .24), (.45, .21), (1, .12)], .1, .1), kind='maxil', nring=24, nseg=18), C))
        h.append(tag(tube([(1.0, sg * .84, .28), (1.34, sg * .56, .28), (1.40, sg * .20, .30)], lambda q: .115 * (1 - .92 * q), kind='fangc', nring=22, nseg=12), C))
    h += tag(fur([hd], 140, .12, .006, r, 'cent_hair', (1, 0, .4), .5), C)
    parts.append(part('SM_CP_Head', h, 'head with venom claws; pivot at its centre on the ground', hulls=[cloudpts(hd.P, 24)]))
    def beads(path, n, r0, r1, kind):
        P = catmull(path, n + 1); out = []
        for i in range(n):
            rr = r0 + (r1 - r0) * i / n
            out.append(tag(tube([P[i], (P[i] + P[i + 1]) / 2, P[i + 1]], capr([(0, rr * .72), (.5, rr), (1, rr * .72)], .2, .2), kind=kind, nring=8, nseg=9), C))
        return out
    an = beads([(0, 0, 0), (.9, .42, .46), (1.9, .95, .52), (2.7, 1.62, .18), (3.2, 2.2, .0)], 22, .085, .026, 'antenna')
    for i, t in enumerate(an): t.fields['along'] = np.full(t.P.shape[:2], i / 22)
    parts.append(part('SM_CP_Antenna', an, 'antenna, left; pivot at base', hulls=[]))
    def leg(name, pts, radii, kind):
        items = limb(pts, radii, C, kind, r, nseg=12, spines=4, slen=.09, shr=.008, hair=24, hlen=.07, hhr=.005, joint=1.10, claw=.16, bulge=.14)
        tot = pts[-1][1] - pts[0][1]
        for i in items:
            if isinstance(i, Sheet): i.fields['along'] = np.clip(i.P[..., 1] / tot, 0, 1)
        return part(name, items, 'leg, pivot at the hip, reaching +Y and down', hulls=[])
    # hip is 0.45 above the ground, so the tip hangs 0.45 below it
    parts.append(leg('SM_CP_Leg', [(0, 0, 0), (-.02, .42, .10), (-.02, .92, .34), (.0, 1.38, .06), (.04, 1.62, -.43)], [(.15, .12), (.12, .10), (.095, .07), (.062, .034)], 'cleg'))
    parts.append(leg('SM_CP_LegEnd', [(0, 0, 0), (-.30, .34, .12), (-.92, .66, .28), (-1.62, .86, .02), (-2.45, 1.02, -.36)], [(.19, .16), (.155, .12), (.11, .08), (.072, .03)], 'cleg'))
    # the crack it lives in: a black slot among broken mortar
    ck = [tag(ellipsoid((0, 0, .02), (2.0, 1.15, .05), 'hole', 16, 40, disp=lambda P: (fbm(P * 2.2, 47, 3) - .5) * .5), C)]
    for i in range(46):
        a = i / 46 * 6.283 + r.uniform(-.06, .06); rr = r.uniform(.14, .42)
        cx, cy = np.cos(a) * (2.0 + rr * .6 + r.uniform(-.2, .25)), np.sin(a) * (1.2 + rr * .6 + r.uniform(-.2, .25))
        ck.append(tag(ellipsoid((cx, cy, rr * .18), (rr, rr * r.uniform(.6, 1.1), rr * r.uniform(.28, .55)), 'chip', 9, 12, disp=lambda P: (fbm(P * 5, 49, 2) - .5) * .2), C))
    parts.append(part('SM_CP_Crack', ck, 'crack in the floor, pivot at centre', hulls=[]))
    return parts

GROUPS = {'spider': g_spider, 'cent': g_cent}
want = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
os.makedirs(core.EXPORT, exist_ok=True); os.makedirs(core.SCRATCH, exist_ok=True)
for g in (want or list(GROUPS)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    core.build_group(g, GROUPS[g]())
    print('GROUP', g, 'done', flush=True)
