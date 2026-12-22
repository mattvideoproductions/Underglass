"""Thimble Row models. bash Tools/blender.sh Tools/art/village/build.py [all | SM_V_Name ...]
Units: 1 = 1 game metre (100 uu, 3 real cm). Front of everything faces Blender -Y (UE +Y, where the player comes from)."""
import bpy, sys, os, json, math, traceback
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'props'))
import lib
from lib import Part, rbox, lathe, sweep, sheet, slab, ur, smooth_path, TAU
lib.EXPORT = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'Art', 'Export', 'village'))
CX, CY = 19.0, -34.0                      # suitcase centre in UE units


def U(x, y, z=0.0):
    """UE world (x,y), height above the tiles -> suitcase-local Blender."""
    return (x - CX, -(y - CY), z)


# ---------------------------------------------------------------- helpers
def box(sx, sy, sz, mat, pos=(0, 0, 0), r=.02, rz=0, rx=0, ry=0, sp=None, grain=None):
    g = int(np.argmax((sx, sy, sz))) if grain is None else grain
    p = rbox((sx, sy, sz), mat, r=r, sp=sp or max(.08, max(sx, sy, sz) / 9), k=2, grain=g)
    if rx: p.rot('X', rx)
    if ry: p.rot('Y', ry)
    if rz: p.rot('Z', rz)
    return p.move(*pos)


def aim(part, p0, p1):
    """rotate a part built along +Z so it runs from p0 toward p1"""
    d = np.array(p1, float) - np.array(p0, float)
    d /= np.linalg.norm(d)
    z = np.array((0., 0, 1))
    v = np.cross(z, d); c = float(np.dot(z, d))
    if np.linalg.norm(v) < 1e-6:
        M = np.eye(3) if c > 0 else np.diag((1., -1, -1))
    else:
        K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        M = np.eye(3) + K + K @ K / (1 + c)
    part.mat3(M)
    return part.move(*p0)


def cyl(r, h, mat, pos=(0, 0, 0), n=24, rad=None, r1=None, sp=None):
    r1 = r if r1 is None else r1
    rad = min(r, h) * .18 if rad is None else rad
    return lathe([(0, 0), (r, 0), (r1, h), (0, h)], mat, n=n, sp=sp or max(.07, max(r, h) / 8), rad=rad, k=2).move(*pos)


def rod(p0, p1, r, mat, n=10, r1=None):
    L = float(np.linalg.norm(np.array(p1, float) - np.array(p0, float)))
    return aim(cyl(r, L, mat, n=n, r1=r1, sp=max(.12, L / 10)), p0, p1)


def tube(pts, r, mat, n=8, sub=8, sp=.12, closed=False):
    return sweep(smooth_path(pts, sub, closed), r, mat, nseg=n, sp=sp, closed=closed)


def ball(r, mat, pos=(0, 0, 0), s=(1, 1, 1), n=20):
    prof = [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, max(7, n // 2 + 1))]
    return lathe(prof, mat, n=n, sp=0, do_fillet=False).scale(*s).move(*pos)


def disc(r, mat, pos, n=24, t=.02):
    """flat disc facing -Y"""
    return cyl(r, t, mat, n=n, rad=t * .3).rot('X', math.pi / 2).move(*pos)


def pencil(p0, p1, r=.14, paint='v_tinplain', sharp=True):
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    d = p1 - p0; L = np.linalg.norm(d); d /= L
    tip = min(r * 2.4, L * .35) if sharp else 0
    body = aim(cyl(r, L - tip, paint, n=6, rad=.015), p0, p1)
    out = [body]
    if sharp:
        a = p0 + d * (L - tip)
        out.append(aim(cyl(r * .97, tip * .72, 'aged_wood', n=6, r1=r * .3, rad=.008), a, p1))
        out.append(aim(cyl(r * .3, tip * .3, 'iron_paint', n=6, r1=.005, rad=.004), a + d * tip * .7, p1))
    return out


def cap(r, mat, pos=(0, 0, 0), h=None, flip=False, teeth=21, depth=.075):
    """crimped bottle cap, top face up, open side down"""
    h = h or r * .36
    p = lathe([(0, h), (r * .80, h), (r * .93, h * .86), (r * 1.0, h * .42), (r * 1.06, 0), (r * .97, 0),
               (r * .9, h * .5), (r * .82, h * .78), (0, h * .80)], mat, n=teeth * 6, sp=max(.06, r / 6), rad=r * .03, k=2)
    V = p.V
    th = np.arctan2(V[:, 1], V[:, 0]); rr = np.hypot(V[:, 0], V[:, 1])
    skirt = np.clip((h - V[:, 2]) / h, 0, 1) * (rr > r * .7)
    f = 1 + depth * np.sin(th * teeth) * np.clip(skirt * 1.6, 0, 1)
    V[:, 0] *= f; V[:, 1] *= f
    if flip:
        p.rot('X', math.pi).move(0, 0, h)
    return p.move(*pos)


def facecap(r, mat, pos, teeth=21, depth=.075, h=None):
    """bottle cap facing the front (-Y), spinning about Y"""
    return cap(r, mat, teeth=teeth, depth=depth, h=h).rot('X', math.pi / 2).move(*pos)


def card(w, h, mat, pos, rect=(0, 0, 1, 1), t=.04, rz=0, ry=0, rx=0, bow=0.0):
    """thin panel facing -Y whose face shows the atlas rectangle (u0,v0,u1,v1), v up"""
    p = rbox((w, t, h), mat, r=t * .35, sp=max(.12, max(w, h) / 8), k=1, grain=0)
    u0, v0, u1, v1 = rect
    UV = []
    for f in p.F:
        q = p.V[f]
        u = u0 + np.clip(q[:, 0] / w + .5, 0, 1) * (u1 - u0)
        v = v0 + np.clip(q[:, 2] / h + .5, 0, 1) * (v1 - v0)
        UV.append(np.stack([u, v], 1))
    p.UV = UV
    if bow:
        p.V[:, 1] -= bow * ((p.V[:, 0] / (w / 2)) ** 2)
    if rx: p.rot('X', rx)
    if ry: p.rot('Y', ry)
    if rz: p.rot('Z', rz)
    return p.move(*pos)


def wrapcyl(p, around, H, z0=0.0):
    """cylindrical UVs about Z: u = turns*around, v = height/H"""
    UV = []
    for f in p.F:
        q = p.V[f]
        th = np.arctan2(q[:, 1], q[:, 0]) / TAU + .25
        if th.max() - th.min() > .5:
            th = np.where(th < th.mean(), th + 1, th)
        UV.append(np.stack([th * around, (q[:, 2] - z0) / H], 1))
    p.UV = UV
    return p


def stamp_rect(k):
    return ((k % 4) / 4, .5 - (k // 4) * .5, (k % 4 + 1) / 4, 1 - (k // 4) * .5)


def label_rect(k):
    return ((k % 2) / 2, .5 - (k // 2) * .5, (k % 2 + 1) / 2, 1 - (k // 2) * .5)


def pin(pos, mat='brass', r=.07):
    return [ball(r, mat, pos, (1, .6, 1), n=10)]


def stitches(path, step=.22, L=.12, r=.012, mat='twine'):
    P = np.array(path, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    out = []
    for s in np.arange(step / 2, d[-1] - L, step):
        a = np.array([np.interp(s, d, P[:, c]) for c in range(3)])
        b = np.array([np.interp(s + L, d, P[:, c]) for c in range(3)])
        out.append(sweep(np.array([a, b]), r, mat, nseg=5, capr=r))
    return out


ASSETS = {}


def asset(name, coll='complex', **opts):
    def deco(f):
        ASSETS[name] = (f, coll, opts)
        return f
    return deco


# ================================================================= the suitcase
HX, HY, WH, FT = 15.2, 7.7, 1.35, .30     # half extents, wall height above floor, floor top


@asset('SM_V_CaseBase')
def case_base():
    P = []
    P.append(box(HX * 2 + .7, HY * 2 + .7, .24, 'v_leather', (0, 0, .12), r=.1, sp=1.1))
    P.append(box(HX * 2, HY * 2, .10, 'v_lining', (0, 0, FT - .05), r=.02, sp=1.0))

    def wall(x0, y0, x1, y1, h=WH, lip=True):
        a = np.array((x0, y0), float); b = np.array((x1, y1), float)
        L = np.linalg.norm(b - a); c = (a + b) / 2; ang = math.atan2(b[1] - a[1], b[0] - a[0])
        n = np.array((-math.sin(ang), math.cos(ang)))          # left of travel = inward (walls run anticlockwise)
        P.append(box(L, .26, h + .12, 'v_leather', (c[0], c[1], FT + h / 2 - .06), r=.09, rz=ang, sp=.8))
        q = c + n * .15
        P.append(box(L - .1, .06, h - .22, 'v_lining', (q[0], q[1], FT + (h - .22) / 2), r=.015, rz=ang, sp=.8))
        if lip:
            P.append(tube([(a[0], a[1], FT + h), (c[0], c[1], FT + h + .01), (b[0], b[1], FT + h)], .15, 'v_leather', n=10, sp=.5))
            P.extend(stitches([(a[0] + n[0] * .11, a[1] + n[1] * .11, FT + h + .11), (b[0] + n[0] * .11, b[1] + n[1] * .11, FT + h + .11)], .3, .17, .016))
            P.extend(stitches([(a[0] - n[0] * .145, a[1] - n[1] * .145, FT + h - .32), (b[0] - n[0] * .145, b[1] - n[1] * .145, FT + h - .32)], .3, .17, .014))
    # anticlockwise: front (-Y, two halves with the gate), east, back, west
    wall(-HX, -HY, U(13.0, 0)[0], -HY, h=.85)
    wall(U(25.0, 0)[0], -HY, HX, -HY, h=.85)
    wall(HX, -HY, HX, U(0, -30.0)[1], h=.85)
    wall(HX, U(0, -34.6)[1], HX, HY)
    wall(HX, HY, -HX, HY)
    wall(-HX, HY, -HX, U(0, -36.4)[1])
    wall(-HX, U(0, -31.0)[1], -HX, -HY)
    # brass corners and latches
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (HX + .05), sy * (HY + .05)
            h = .85 if sy < 0 else WH
            P.append(box(1.3, .08, .9, 'brass', (x - sx * .6, y + sy * .17, .55), r=.03))
            P.append(box(.08, 1.3, .9, 'brass', (x + sx * .17, y - sy * .6, .55), r=.03))
            P.append(ball(.24, 'brass', (x + sx * .02, y + sy * .02, FT + h + .02), (1, 1, .8)))
            for k in (0, 1):
                P.extend(pin((x - sx * (.25 + .7 * k), y + sy * .22, .42)))
    for x in (-9.0, 9.0):
        P.append(box(1.5, .12, .75, 'brass', (x, -HY - .2, .72), r=.05))
        P.append(box(.55, .14, .5, 'brass', (x, -HY - .28, .9), r=.08))
        P.extend(pin((x - .5, -HY - .29, .52))); P.extend(pin((x + .5, -HY - .29, .52)))
    # little holes in the walls: framed mouse doors on the back and side walls
    for x, y, rz, k in ((U(7.2, 0)[0], HY - .19, 0, 0), (U(17.2, 0)[0], HY - .19, 0, 1), (U(27.6, 0)[0], HY - .19, 0, 2), (-HX + .19, U(0, -38.6)[1], math.pi / 2, 3), (HX - .19, U(0, -38.2)[1], -math.pi / 2, 4)):
        hole = [disc(.42, 'iron_paint', (0, 0, FT + .36), n=20)]
        arch = [(-.5, 0, FT), (-.52, -.02, FT + .42), (-.3, -.03, FT + .76), (0, -.03, FT + .86), (.3, -.03, FT + .76), (.52, -.02, FT + .42), (.5, 0, FT)]
        hole.append(tube(arch, .09, 'aged_wood' if k % 2 else 'cork', n=8))
        hole.append(box(1.25, .3, .08, 'aged_wood', (0, -.14, FT + .04), r=.025))
        for p in hole:
            if rz: p.rot('Z', rz)
            p.move(x, y, 0)
        P.extend(hole)
    # card ramp up to the gate, and a worn step on the west back gate
    for x0, w in ((U(19.0, 0)[0], 9.0),):
        s = slab([(-w / 2, 0), (w / 2, 0), (w / 2, 3.7), (-w / 2, 3.7)], .10, 'v_card', sp=.5)
        a = math.atan2(.32, 3.7)
        s.rot('X', math.pi / 2)                       # lies flat, running +Y
        s.rot('X', a).move(x0, -HY - 3.85, .0)
        P.append(s)
    return P


@asset('SM_V_CaseLid')
def case_lid():
    H = 12.0; W = HX * 2 + .7
    P = []
    hole = [(8.6 + 1.0 * math.cos(a) + .12 * math.cos(3 * a), 8.3 + .9 * math.sin(a) + .1 * math.sin(5 * a)) for a in np.linspace(0, TAU, 22, endpoint=False)]
    P.append(slab([(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)], .5, 'v_leather', sp=1.0, bevel=.16, holes=[hole]))
    # lining, torn along the top so the card shows
    top = [(x, H - .55 - abs(math.sin(x * 1.7)) * .25 - (1.5 * math.exp(-((x + 9) / 1.6) ** 2)) - ur(0, .18)) for x in np.linspace(HX - .25, -HX + .25, 70)]
    tear = [(-HX + .25, .25), (HX - .25, .25)] + top
    big = [(x * 1.0 + (8.6 - x) * 0, z) for x, z in hole]
    hole2 = [(8.6 + (x - 8.6) * 1.45 + ur(-.12, .12), 8.3 + (z - 8.3) * 1.45 + ur(-.12, .12)) for x, z in hole]
    lin = slab(tear, .05, 'v_lining', sp=.8, bevel=.012, holes=[hole2])
    lin.UV = [np.stack([p.V[f][:, 0] / 1.0, p.V[f][:, 2] / 1.0], 1) for p, f in ((lin, f) for f in lin.F)]
    P.append(lin.move(0, -.29, 0))
    P.append(slab([(-HX + .2, .2), (HX - .2, .2), (HX - .2, H - .3), (-HX + .2, H - .3)], .04, 'v_card', sp=1.0, holes=[hole2]).move(0, -.265, 0))
    # piping and stitching round the rim
    ring = [(-W / 2 + .15, -.2, .1), (-W / 2 + .15, -.2, H - .15), (W / 2 - .15, -.2, H - .15), (W / 2 - .15, -.2, .1)]
    for a, b in zip(ring[:-1], ring[1:]):
        P.append(tube([a, b], .17, 'v_leather', n=10, sp=.8))
    P.extend(stitches([(-W / 2 + .5, -.34, H - .42), (W / 2 - .5, -.34, H - .42)], .34, .2, .02))
    for sx in (-1, 1):
        P.append(ball(.36, 'brass', (sx * (W / 2 - .2), -.2, H - .2), (1, .7, 1)))
        P.append(box(1.6, .1, .8, 'brass', (sx * (W / 2 - 1.0), -.33, H - .35), r=.04))
        P.append(box(.8, .1, 1.6, 'brass', (sx * (W / 2 - .42), -.33, H - 1.1), r=.04))
        for k in (0, 1):
            P.extend(pin((sx * (W / 2 - .5 - k), -.4, H - .35), r=.09))
    # travel labels, pinned postage stamps
    for x, z, k, tilt, s in ((-11.6, 8.6, 0, .09, 3.1), (-6.4, 9.5, 1, -.13, 2.5), (3.2, 9.9, 2, .06, 2.4), (12.4, 4.6, 3, -.08, 3.0), (-12.8, 3.9, 2, -.22, 2.2)):
        P.append(card(s * 1.15, s, 'v_labels', (x, -.34 - ur(0, .02), z), label_rect(k), ry=tilt))
    for x, z, k, tilt in ((-2.6, 8.4, 0, .2), (-.6, 8.9, 5, -.12), (6.1, 7.2, 2, .1), (13.2, 9.3, 3, .25), (-9.0, 5.4, 6, -.18)):
        P.append(card(.9, 1.15, 'v_stamps', (x, -.345, z), stamp_rect(k), t=.03, ry=tilt))
        P.extend(pin((x, -.4, z + .48)))
    # two cloth straps crossing, buckled
    for x0, x1 in ((-14.0, -4.5), (14.0, 5.5)):
        pts = [(x0, -.42, 11.4), ((x0 + x1) / 2, -.6, 6.0), (x1, -.42, .5)]
        s = sweep(smooth_path(pts, 14), .5, 'v_stripe', cs=np.array([(-.04, -.42), (.04, -.42), (.04, .42), (-.04, .42)]) * np.array((1, 1)), sp=.4, cap=False, up=(0, 1, 0))
        P.append(s)
        P.append(tube([(x1 - .55, -.55, 1.3), (x1 + .55, -.55, 1.3), (x1 + .55, -.55, 2.1), (x1 - .55, -.55, 2.1)], .09, 'brass', n=8, closed=True, sub=4))
    for p in P:
        p.rot('X', -.16)                      # leans back
    return P


@asset('SM_V_Boardwalk')
def boardwalk():
    """lolly sticks laid crosswise: the lane, the gate spur and two yard paths"""
    P = []

    def run(a, b, w, step=.52):
        a = np.array(a[:2], float); b = np.array(b[:2], float)
        L = np.linalg.norm(b - a); d = (b - a) / L; ang = math.atan2(d[1], d[0])
        for i in range(int(L / step) + 1):
            c = a + d * min(L, i * step + ur(-.03, .03))
            wl = w * ur(.93, 1.05)
            out = [(-.23, -wl / 2 + .23), (-.16, -wl / 2 + .06), (0, -wl / 2), (.16, -wl / 2 + .06), (.23, -wl / 2 + .23),
                   (.23, wl / 2 - .23), (.16, wl / 2 - .06), (0, wl / 2), (-.16, wl / 2 - .06), (-.23, wl / 2 - .23)]
            s = slab(out, .055, 'aged_wood', sp=.3, bevel=.02)
            s.rot('X', math.pi / 2)
            s.UV = [u[:, ::-1] for u in s.UV]
            s.rot('Z', ang + ur(-.04, .04)).move(c[0] + ur(-.04, .04), c[1], FT + .035 + ur(-.006, .006))
            P.append(s)
    run(U(5.0, -31.5), U(33.4, -31.5), 3.2)
    run(U(19.0, -27.0), U(19.0, -29.7), 3.6)
    run(U(14.6, -33.2), U(14.6, -34.0), 2.0)
    run(U(28.4, -33.2), U(28.4, -34.0), 2.4)
    return P


# ================================================================= buildings
def window(x, y, z, w=.55, h=.55, stamp=None, frame='aged_wood'):
    out = [box(w, .06, h, 'v_glow', (x, y + .02, z), r=.01)]
    for dx, dz, sx, sz in ((0, h / 2, w + .14, .09), (0, -h / 2, w + .2, .11), (-w / 2, 0, .09, h), (w / 2, 0, .09, h), (0, 0, .045, h), (0, 0, w, .045)):
        out.append(box(sx, .1, sz, frame, (x + dx, y - .04, z + dz), r=.015))
    if stamp is not None:
        out.append(card(w * .46, h * .92, 'v_stamps', (x - w * .28, y - .035, z), stamp_rect(stamp), t=.025, bow=.04))
    return out


def door(x, y, z, w=.66, h=1.0, mat='aged_wood'):
    out = [slab([(-w / 2, 0), (w / 2, 0), (w / 2, h - w / 2), (w * .35, h - w * .12), (0, h), (-w * .35, h - w * .12), (-w / 2, h - w / 2)], .07, mat, sp=.16).move(x, y - .03, z)]
    out.append(tube([(x - w / 2 - .05, y - .06, z), (x - w / 2 - .04, y - .07, z + h - w / 2), (x, y - .07, z + h + .06), (x + w / 2 + .04, y - .07, z + h - w / 2), (x + w / 2 + .05, y - .06, z)], .06, 'twine', n=7))
    out.append(ball(.05, 'brass', (x + w * .28, y - .1, z + h * .45)))
    for k in (-.22, 0, .22):
        out.append(box(.012, .012, h * .75, 'iron_paint', (x + k * w / .66, y - .072, z + h * .4), r=.003))
    return out


def roof_card(w, d, z, rise, mat='v_card', x=0, y=0):
    out = []
    for s in (-1, 1):
        a = math.atan2(rise, w / 2); L = math.hypot(rise, w / 2) + .28
        out.append(box(L, d, .10, mat, (x + s * w / 4 * 1.02, y, z + rise / 2), r=.03, ry=s * a))
    return out


@asset('SM_V_HouseMatch')
def house_match():
    """three matchboxes stacked, the top drawer pulled out as a balcony"""
    P = []
    z = 0
    for k, (w, d, h, dx) in enumerate(((3.6, 2.3, 1.35, 0), (3.3, 2.2, 1.25, .18))):
        P.append(box(w, d, h, 'v_card', (dx, 0, z + h / 2), r=.05))
        P.append(card(w - .1, h - .06, 'v_matchprint', (dx, -d / 2 - .012, z + h / 2), (0, .12, 1, .88), t=.02))
        P.append(box(.14, d - .04, h - .06, 'v_stripe', (dx - w / 2 - .02, 0, z + h / 2), r=.02))
        P.append(box(.12, d - .06, h - .2, 'iron_paint', (dx + w / 2 + .01, 0, z + h / 2), r=.02))     # striker strip
        z += h
        P.append(box(w + .2, d + .12, .07, 'aged_wood', (dx, -.04, z), r=.02))
    P.extend(door(-.85, -1.16, 0))
    P.extend(window(.75, -1.17, .72, stamp=1))
    # pulled drawer balcony on the upper box
    P.append(box(1.9, .9, .08, 'v_card', (.45, -1.5, 1.45), r=.025))
    P.append(box(1.9, .09, .42, 'v_card', (.45, -1.93, 1.66), r=.03))
    for sx in (-.5, 1.4):
        P.append(box(.09, .9, .42, 'v_card', (sx, -1.5, 1.66), r=.03))
    for i in range(9):
        P.append(rod((-.45 + i * .23, -1.98, 1.85), (-.45 + i * .23 + ur(-.02, .02), -1.98, 2.3), .028, 'aged_wood', n=6))
    P.append(rod((-.5, -1.98, 2.3), (1.45, -1.98, 2.3), .035, 'aged_wood'))
    P.extend(window(-.55, -1.12, 2.05, stamp=4))
    P.extend(door(.9, -1.12, 1.5, w=.55, h=.95, mat='v_stripe'))
    # roof: bottle caps as shingles over card, pen cap chimney
    P.extend(roof_card(3.9, 2.7, z + .02, 1.25, x=.18))
    gable = slab([(-1.62, 0), (1.62, 0), (0, 1.15)], .08, 'v_matchprint', sp=.3)
    P.append(gable.move(.18, -1.05, z + .04))
    for s in (-1, 1):
        a = math.atan2(1.25, 1.95)
        for i in range(4):
            for j in range(5):
                u = (i + .5) / 4
                xx = .18 + s * (2.1 - u * 2.05); zz = z + .02 + u * 1.31 + .085
                c = cap(.31, ['v_tinplain', 'brass', 'v_tin', 'iron_paint'][(i + j * 3 + (s > 0)) % 4], h=.09)
                c.rot('Y', s * (a - .1)).move(xx, -1.12 + j * .55 + (i % 2) * .2, zz)
                P.append(c)
    P.append(rod((.18, -1.45, z + 1.36), (.18, 1.45, z + 1.36), .1, 'aged_wood'))
    P.append(cyl(.24, 1.0, 'v_tinplain', (1.15, .35, z + .65), rad=.06))
    P.append(cyl(.27, .1, 'brass', (1.15, .35, z + 1.55)))
    for x in (-1.83, 2.02):
        P.extend(pencil((x, -1.18, 0), (x + ur(-.05, .05), -1.14, 3.1), .11, 'v_tin' if x < 0 else 'v_tinplain'))
    P.extend(window(-.55, -1.3, 3.05, .42, .42, frame='cork'))
    return P


@asset('SM_V_Teapot')
def teapot():
    P = []
    prof = [(0, 0), (1.35, 0), (1.5, .14), (1.42, .3), (1.95, .8), (2.28, 1.7), (2.2, 2.6), (1.8, 3.3), (1.25, 3.68), (1.15, 3.8), (1.0, 3.78), (0, 3.7)]
    body = lathe(prof, 'v_enamel', n=72, sp=.22, rad=.07)
    P.append(wrapcyl(body, 3.0, 4.0))
    lid = [lathe([(0, 0), (1.22, 0), (1.18, .14), (.8, .46), (.25, .62), (0, .62)], 'v_enamel', n=48, sp=.16, rad=.05),
           lathe([(0, .6), (.16, .6), (.11, .78), (.26, .98), (.2, 1.18), (0, 1.22)], 'brass', n=24, sp=.08, rad=.04)]
    for p in lid:
        p.rot('Y', .2).move(.16, 0, 3.86)
    P.extend(lid)
    P.append(tube([(1.9, 0, 1.3), (2.75, 0, 1.75), (3.0, 0, 2.7), (3.5, 0, 3.35)], 1, 'v_enamel', n=18) if False else
             sweep(smooth_path([(1.9, 0, 1.2), (2.75, 0, 1.75), (3.0, 0, 2.7), (3.55, 0, 3.4)], 12), lambda t: .48 - .29 * t, 'v_enamel', nseg=18, sp=.18, cap=False))
    P.append(tube([(3.5, -.16, 3.38), (3.62, 0, 3.48), (3.5, .16, 3.38), (3.4, 0, 3.3)], .05, 'brass', closed=True))
    P.append(tube([(-2.0, 0, 2.9), (-3.0, 0, 3.1), (-3.45, 0, 2.1), (-3.0, 0, 1.0), (-2.0, 0, .9)], .24, 'v_enamel', n=14))
    # round door let into the side, stone sill, two ring windows
    P.append(disc(.82, 'iron_paint', (0, -2.12, 1.02), t=.14))
    P.append(disc(.7, 'dark_wood', (0, -2.21, 1.02), t=.1))
    P.append(tube([(.86 * math.cos(a), -2.2, 1.02 + .86 * math.sin(a)) for a in np.linspace(0, TAU, 14, endpoint=False)], .11, 'brass', closed=True, n=10))
    P.append(ball(.08, 'brass', (.36, -2.34, 1.0)))
    for k in (-.34, 0, .34):
        P.append(box(.018, .02, 1.15, 'iron_paint', (k, -2.3, 1.02), r=.004))
    P.append(box(1.7, .55, .2, 'stone', (0, -2.3, .1), r=.07))
    for a, z in ((-.72, 2.45), (.66, 2.6), (.0, 3.0)):
        r = {2.45: 2.24, 2.6: 2.2, 3.0: 2.0}[z]
        x, y = r * math.sin(a), -r * math.cos(a)
        parts = [disc(.3, 'v_glow', (0, 0, 0), t=.08), tube([(.34 * math.cos(t), -.07, .34 * math.sin(t)) for t in np.linspace(0, TAU, 10, endpoint=False)], .065, 'brass', closed=True),
                 box(.035, .04, .62, 'brass', (0, -.08, 0), r=.008), box(.62, .04, .035, 'brass', (0, -.08, 0), r=.008)]
        for p in parts:
            p.rot('Z', a).move(x, y, z)
        P.extend(parts)
    # hanging sign: a button on thread from a matchstick
    P.append(rod((1.35, -1.7, 2.1), (2.25, -2.35, 2.15), .05, 'aged_wood'))
    P.append(tube([(2.2, -2.32, 2.12), (2.2, -2.34, 1.75)], .012, 'twine', n=5))
    P.append(disc(.3, 'v_bone', (2.2, -2.32, 1.46), t=.09))
    for dx in (-.09, .09):
        for dz in (-.09, .09):
            P.append(disc(.04, 'iron_paint', (2.2 + dx, -2.38, 1.46 + dz), n=10, t=.05))
    return P


@asset('SM_V_TinHouse')
def tin_house():
    P = []
    R_, H = 1.45, 2.9
    body = lathe([(0, 0), (R_, 0), (R_ + .07, .08), (R_, .16), (R_, H - .16), (R_ + .07, H - .08), (R_, H), (0, H)], 'v_tin', n=64, sp=.2, rad=.02)
    P.append(wrapcyl(body, 2.0, H * 1.05, -.05))
    P.extend(door(0, -R_ - .02, .05, w=.8, h=1.25, mat='v_tinplain'))
    for a, z, s in ((-.75, 1.7, 2), (.78, 1.55, 7), (0, 2.2, 5)):
        parts = window(0, -R_ - .02, z, .5, .5, stamp=s, frame='brass')
        for p in parts:
            p.rot('Z', a)
        P.extend(parts)
    cone = lathe([(0, H), (R_ + .38, H - .02), (R_ + .3, H + .14), (.2, H + 1.5), (0, H + 1.56)], 'v_card', n=40, sp=.22, rad=.04)
    P.append(cone)
    for ring, (rr, zz, n) in enumerate(((1.5, H + .28, 15), (1.05, H + .72, 11), (.62, H + 1.14, 7))):
        for i in range(n):
            a = TAU * i / n + ring * .3
            c = cap(.34, ['v_tinplain', 'brass', 'iron_paint'][(i + ring) % 3], h=.09)
            c.rot('Y', .78).rot('Z', a).move(rr * math.cos(a), rr * math.sin(a), zz - .02)
            P.append(c)
    P.append(ball(.17, 'v_rubber', (0, 0, H + 1.68)))
    P.append(box(1.5, .5, .16, 'aged_wood', (0, -R_ - .3, .08), r=.04))
    return P


@asset('SM_V_ShardHouse')
def shard_house():
    """two broken flowerpot shards leaned into a house, the joint packed with mud"""
    P = []
    def bent(out, holes, th, curve, mat='terracotta'):
        s = slab(out, th, mat, sp=.22, bevel=.05, holes=holes)
        s.V[:, 1] += curve * s.V[:, 0] ** 2
        return s
    hole = [(.0 + .52 * math.cos(a), .66 + .66 * math.sin(a)) for a in np.linspace(0, TAU, 18, endpoint=False)]
    hole = [(x, max(z, .06)) for x, z in hole]
    win = [(1.05 + .26 * math.cos(a), 1.6 + .26 * math.sin(a)) for a in np.linspace(0, TAU, 12, endpoint=False)]
    out = [(-1.9, 0), (1.9, 0), (2.05, 1.2), (1.55, 2.05), (1.0, 2.35), (.55, 2.2), (.1, 3.0), (-.5, 2.75), (-1.3, 2.9), (-1.75, 1.9), (-2.1, .9)]
    P.append(bent(out, [hole, win], .2, .2).move(0, -.75, 0))
    P.append(bent([(-1.9, 0), (1.9, 0), (1.7, 2.2), (.5, 2.55), (-1.6, 2.3)], [], .2, -.16).move(0, .95, 0))
    for p in (bent([(-2.0, 0), (1.9, 0), (1.95, 1.3), (.4, 1.9), (-1.7, 1.4)], [], .18, .1),):
        p.rot('X', math.pi / 2 - .16).move(.1, -1.0, 2.62)
        P.append(p)
    P.append(box(.9, .2, 1.3, 'iron_paint', (0, -.45, .7), r=.05))
    for x, y, z in [(-1.95, -.1, .2), (-1.9, -.05, .65), (-1.85, .05, 1.15), (1.95, -.1, .2), (1.9, 0, .7), (1.8, .1, 1.2), (-1.7, .2, 1.7), (1.6, .2, 1.75), (-.65, -.82, .12), (.68, -.82, .12)]:
        P.append(ball(ur(.2, .36), 'soil', (x, y, z), (1, ur(1.0, 1.6), ur(.7, 1.0)), n=12).rough(.05, 7))
    P.extend(window(1.05, -.6, 1.6, .42, .42, frame='cork'))
    P.extend(pencil((-.75, -1.2, 0), (-.7, -1.15, 1.55), .09, 'v_tinplain', sharp=False))
    P.extend(pencil((.75, -1.2, 0), (.72, -1.15, 1.55), .09, 'v_tin', sharp=False))
    P.append(card(1.9, .7, 'v_gingham', (0, -1.42, 1.62), (0, 0, 1, .4), t=.03, rx=-1.15, bow=.12))
    return P


@asset('SM_V_ClockTower')
def clock_tower():
    P = []
    P.append(cyl(1.1, .35, 'stone', n=10, rad=.1))
    for sx, sy in ((-.55, -.3), (.55, -.3), (0, .45)):
        P.extend(pencil((sx, sy, .3), (sx * .45, sy * .45, 3.5), .15, 'v_tinplain' if sx else 'v_tin', sharp=False))
    for z in (1.4, 2.5):
        P.append(tube([(-.42, -.24, z), (.42, -.24, z), (0, .35, z)], .045, 'twine', closed=True, sub=3))
    Z = 4.55
    P.append(disc(1.18, 'brass', (0, .2, Z), n=48, t=.55))
    d = disc(1.0, 'v_dial', (0, -.37, Z), n=48, t=.03)
    d.UV = [np.stack([d.V[f][:, 0] / 2.0 + .5, (d.V[f][:, 2] - Z) / 2.0 + .5], 1) for f in d.F]
    P.append(d)
    P.append(tube([(1.09 * math.cos(a), -.39, Z + 1.09 * math.sin(a)) for a in np.linspace(0, TAU, 22, endpoint=False)], .11, 'brass', closed=True, n=12))
    P.append(cyl(.2, .25, 'brass', (0, -.05, Z + 1.2)))
    P.append(tube([(-.22, -.05, Z + 1.45), (0, -.05, Z + 1.72), (.22, -.05, Z + 1.45), (0, -.05, Z + 1.38)], .05, 'brass', closed=True))
    for s in (-1, 1):
        P.append(sweep(smooth_path([(s * 1.1, .1, Z - .2), (s * 1.45, .1, 3.2), (s * 1.25, -.2, 1.6), (s * 1.7, -.5, .2)], 10), 1, 'v_leather', cs=np.array([(-.04, -.28), (.04, -.28), (.04, .28), (-.04, .28)]), sp=.25, cap=False, up=(0, 1, 0)))
    P.append(cap(.55, 'v_tin', (0, .2, Z + 1.1), h=.2) if False else ball(.06, 'brass', (0, -.5, Z)))
    return P


def hand(L, w, mat):
    s = slab([(-w, -.22), (w, -.22), (w * .7, L * .72), (w * 1.9, L * .76), (0, L), (-w * 1.9, L * .76), (-w * .7, L * .72)], .035, mat, sp=.2, bevel=.008)
    return [s, disc(w * 2.1, mat, (0, -.02, 0), n=14, t=.04)]


@asset('SM_V_HandH', coll='convex')
def hand_h():
    return hand(.58, .055, 'iron_paint')


@asset('SM_V_HandM', coll='convex')
def hand_m():
    return hand(.86, .035, 'iron_paint')


@asset('SM_V_Well')
def well():
    P = []
    R_ = .95
    mats = ['stone', 'v_bone', 'terracotta', 'stone', 'ceramic', 'stone']
    for i in range(15):
        a = TAU * i / 15
        P.append(ball(.21, mats[i % 6], (R_ * math.cos(a), R_ * math.sin(a), .12), (ur(.95, 1.2), ur(.95, 1.2), ur(.7, .95)), n=12).rough(.018, 6))
    P.append(tube([(R_ * math.cos(a), R_ * math.sin(a), .05) for a in np.linspace(0, TAU, 16, endpoint=False)], .13, 'soil', closed=True))
    P.append(cyl(.82, .03, 'iron_paint', (0, 0, .0), n=32))
    P.append(cyl(.8, .035, 'glassware', (0, 0, .05), n=32))
    for s in (-1, 1):
        P.extend(pencil((s * 1.2, .05, 0), (s * 1.14, .05, 2.75), .13, 'v_tin'))
    P.append(rod((-1.35, .05, 2.2), (1.35, .05, 2.2), .075, 'aged_wood'))
    reel = [cyl(.22, .7, 'twine', (0, 0, -.35), n=24), cyl(.36, .08, 'aged_wood', (0, 0, .34)), cyl(.36, .08, 'aged_wood', (0, 0, -.42))]
    for p in reel:
        p.rot('Y', math.pi / 2).move(0, .05, 2.2)
    P.extend(reel)
    P.append(tube([(1.35, .05, 2.2), (1.5, .05, 2.2), (1.52, .05, 1.85), (1.72, .05, 1.85)], .04, 'brass', sub=3))
    for s in (-1, 1):
        P.append(box(1.9, 1.3, .07, 'v_card', (s * .72, .05, 2.98), r=.025, ry=s * .5))
        for j in range(3):
            c = cap(.3, ['v_tinplain', 'v_tin', 'brass'][(j + (s > 0)) % 3], h=.09)
            c.rot('Y', s * .5).move(s * (.62 + .05 * j % 2), -.42 + j * .46, 3.06)
            P.append(c)
    P.append(rod((0, -.68, 3.34), (0, .78, 3.34), .07, 'aged_wood'))
    return P


# ================================================================= the works
@asset('SM_V_CogBoard')
def cog_board():
    """card board on pencil posts that carries the gear train; local x matches the world, z from the floor"""
    P = [box(7.0, .16, 3.4, 'v_card', (0, .3, 2.0), r=.05, sp=.5)]
    for x in (-3.55, 3.55):
        P.extend(pencil((x, .3, 0), (x, .3, 4.3), .15, 'v_tin'))
    P.append(rod((-3.7, .26, 3.75), (3.7, .26, 3.75), .1, 'aged_wood'))
    P.append(card(1.6, 1.6, 'v_stamps', (2.3, .2, 2.75), stamp_rect(1), t=.03, ry=.1))
    P.append(card(1.5, 1.3, 'v_labels', (-2.3, .2, 2.95), label_rect(1), t=.03, ry=-.12))
    for x, z in ((-3.2, .55), (3.2, 3.45), (-3.2, 3.45), (3.2, .55)):
        P.extend(pin((x, .2, z), r=.1))
    for x, z in COGS_XZ:
        P.append(rod((x, .28, z), (x, -.3, z), .08, 'brass'))
    P.append(box(7.6, 1.1, .16, 'aged_wood', (0, .1, .08), r=.05))
    return P


# gear centres (x,z) and pitch radius: the code uses the same table
COGS = [(-2.55, 1.15, .72), (-1.17, 1.45, .66), (.10, .92, .72), (1.43, 1.50, .72), (2.62, 2.28, .66), (-1.30, 2.55, .46)]
COGS_XZ = [(c[0], c[1]) for c in COGS]


@asset('SM_V_CogCap', coll='convex')
def cog_cap():
    """unit radius 1 crimped cap gear, centred, axis Y"""
    P = [cap(1.0, 'v_tin', teeth=13, depth=.13, h=.34).rot('X', math.pi / 2).move(0, .17, 0)]
    P.append(disc(.42, 'brass', (0, -.19, 0), t=.06))
    for i in range(3):
        a = TAU * i / 3
        P.append(ball(.09, 'iron_paint', (.62 * math.cos(a), -.2, .62 * math.sin(a)), (1, .6, 1), n=10))
    return P


@asset('SM_V_CogButton', coll='convex')
def cog_button():
    """unit radius button gear with cut match heads for teeth"""
    P = [lathe([(0, 0), (.86, 0), (.9, .14), (.8, .3), (.62, .3), (.55, .2), (0, .2)], 'v_bone', n=48, sp=.14, rad=.04).rot('X', math.pi / 2).move(0, .15, 0)]
    for i in range(14):
        a = TAU * i / 14
        P.append(box(.34, .2, .17, 'aged_wood', (1.0 * math.cos(a), 0, 1.0 * math.sin(a)), r=.04, ry=-a))
    for dx in (-.22, .22):
        for dz in (-.22, .22):
            P.append(disc(.1, 'iron_paint', (dx, -.085, dz), n=12, t=.05))
    P.append(tube([(-.22, -.13, -.22), (.22, -.13, .22)], .03, 'v_stripe', n=6))
    P.append(tube([(.22, -.13, -.22), (-.22, -.13, .22)], .03, 'v_stripe', n=6))
    return P


@asset('SM_V_Treadwheel', coll='convex')
def treadwheel():
    """open drum a woodlouse walks inside; axis Y, centred"""
    P = []
    R_ = 1.25
    for y in (-.55, .55):
        P.append(tube([(R_ * math.cos(a), y, R_ * math.sin(a)) for a in np.linspace(0, TAU, 24, endpoint=False)], .075, 'brass', closed=True, n=10))
        for i in range(4):
            a = TAU * i / 4 + .4
            P.append(rod((0, y, 0), (R_ * math.cos(a), y, R_ * math.sin(a)), .045, 'aged_wood'))
        P.append(disc(.22, 'v_bone', (0, y - .06, 0), t=.12))
    for i in range(16):
        a = TAU * i / 16
        P.append(rod((R_ * math.cos(a), -.6, R_ * math.sin(a)), (R_ * math.cos(a), .6, R_ * math.sin(a)), .06, 'aged_wood', n=7))
    return P


@asset('SM_V_WheelStand')
def wheel_stand():
    P = []
    for y in (-.8, .8):
        for s in (-1, 1):
            P.extend(pencil((s * .8, y, 0), (s * .02, y, 1.55), .09, 'v_tinplain', sharp=False))
    P.append(rod((0, -.95, 1.45), (0, .95, 1.45), .07, 'iron_paint'))
    P.append(box(2.0, 1.9, .1, 'aged_wood', (0, 0, .05), r=.03))
    return P


@asset('SM_V_LinePost')
def line_post():
    P = pencil((0, 0, 0), (0, 0, 3.6), .15, 'v_tin', sharp=False)
    P.append(cyl(.45, .25, 'cork', n=16))
    w = [disc(.34, 'v_bone', (0, 0, 0), t=.12), disc(.1, 'brass', (0, -.05, 0), t=.14)]
    for p in w:
        p.move(0, -.2, 3.35)
    P.extend(w)
    return P


def cloth(w, h, mat, rect, seed):
    s = card(w, h, mat, (0, 0, -h / 2 - .02), rect, t=.028)
    V = s.V
    d = np.clip(-V[:, 2] / h, 0, 1)
    V[:, 1] += np.sin(V[:, 0] * 7 + seed) * .07 * d + np.sin(V[:, 2] * 5 + seed * 2) * .03 * d
    V[:, 0] *= 1 + .08 * d
    out = [s]
    for x in (-w * .36, w * .36):
        out.append(box(.09, .16, .3, 'aged_wood', (x, 0, -.04), r=.02))
        out.append(tube([(x - .06, -.09, -.02), (x + .06, -.09, -.02)], .018, 'iron_paint', n=6))
    return out


@asset('SM_V_ClothA', coll='convex')
def cloth_a(): return cloth(.95, 1.05, 'v_gingham', (0, 0, .5, .55), 1)
@asset('SM_V_ClothB', coll='convex')
def cloth_b(): return cloth(.8, 1.3, 'v_stripe', (0, 0, .42, .65), 3)
@asset('SM_V_ClothC', coll='convex')
def cloth_c(): return cloth(1.1, .8, 'v_wool', (0, 0, .6, .45), 5)


@asset('SM_V_LiftFrame')
def lift_frame():
    P = []
    for s in (-1, 1):
        P.extend(pencil((s * 1.05, .5, 0), (s * .95, .5, 5.2), .13, 'v_tinplain'))
    P.append(rod((-1.15, .5, 4.6), (1.15, .5, 4.6), .08, 'aged_wood'))
    reel = [cyl(.2, .6, 'twine', (0, 0, -.3)), cyl(.38, .09, 'aged_wood', (0, 0, .3)), cyl(.38, .09, 'aged_wood', (0, 0, -.39))]
    for p in reel:
        p.rot('X', math.pi / 2).move(0, .15, 4.6)
    P.extend(reel)
    P.append(box(2.6, 1.1, .14, 'aged_wood', (0, 1.0, 3.3), r=.04))
    for x in (-1.1, -.4, .4, 1.1):
        P.append(rod((x, .55, 3.35), (x, .55, 3.85), .035, 'aged_wood', n=6))
    P.append(rod((-1.2, .55, 3.85), (1.2, .55, 3.85), .04, 'aged_wood'))
    P.extend(door(0, 1.45, 3.37, w=.6, h=.9))
    return P


@asset('SM_V_LiftPlate', coll='convex')
def lift_plate():
    P = [cyl(.72, .14, 'aged_wood', n=32)]
    P.append(tube([(.72 * math.cos(a), .72 * math.sin(a), .07) for a in np.linspace(0, TAU, 16, endpoint=False)], .04, 'twine', closed=True))
    for i in range(3):
        a = TAU * i / 3 + .5
        P.append(rod((.62 * math.cos(a), .62 * math.sin(a), .1), (0, 0, 1.25), .016, 'twine', n=5))
    P.append(ball(.09, 'brass', (0, 0, 1.27)))
    return P


@asset('SM_V_RopeSeg', coll='convex')
def rope_seg():
    """unit length along +X, for scaling"""
    P = [aim(lathe([(0, 0), (.06, .0), (.06, 1.0), (0, 1.0)], 'twine', n=8, sp=.25, rad=.01, k=1), (0, 0, 0), (1, 0, 0))]
    return P


@asset('SM_V_Handle', coll='convex')
def handle():
    P = [ball(.3, 'v_rubber', (0, 0, .28), (1, 1, .95))]
    P.append(tube([(.34 * math.cos(a), 0, .28 + .34 * math.sin(a)) for a in np.linspace(0, TAU, 14, endpoint=False)], .045, 'brass', closed=True))
    return P


# ================================================================= street furniture
@asset('SM_V_Lamp')
def lamp():
    P = [cap(.38, 'iron_paint', (0, 0, 0), h=.12)]
    P.append(rod((0, 0, .1), (0, 0, 1.55), .055, 'iron_paint'))
    P.append(tube([(0, 0, 1.5), (0, -.05, 1.85), (0, -.3, 2.0), (0, -.48, 1.88)], .035, 'brass'))
    P.append(cap(.42, 'v_tin', (0, -.48, 1.62), h=.2))
    P.append(tube([(.2 * math.cos(a), -.48 + .2 * math.sin(a), 1.32) for a in np.linspace(0, TAU, 10, endpoint=False)], .022, 'brass', closed=True))
    for i in range(3):
        a = TAU * i / 3
        P.append(rod((.2 * math.cos(a), -.48 + .2 * math.sin(a), 1.32), (.3 * math.cos(a), -.48 + .3 * math.sin(a), 1.66), .016, 'brass', n=5))
    P.append(tube([(0, .02, .55), (.18, .02, .7), (.02, .02, .95)], .018, 'twine', n=5))
    return P


@asset('SM_V_Bulb', coll='convex')
def bulb():
    """centred at the flame"""
    return [ball(.18, 'v_glow', (0, 0, 0), (1, 1, 1.15), n=18), cyl(.08, .06, 'brass', (0, 0, -.23), n=12)]


@asset('SM_V_Drum')
def drum():
    """a squat jar with a balloon skin tied over it: the bounce court"""
    P = []
    P.append(lathe([(0, 0), (1.45, 0), (1.62, .2), (1.62, 1.0), (1.45, 1.2), (0, 1.2)], 'glassware', n=48, sp=.22, rad=.1))
    P.append(lathe([(0, 1.24), (1.5, 1.22), (1.68, 1.3), (1.74, 1.18), (1.7, .92), (1.63, .92), (1.62, 1.18), (0, 1.14)], 'v_rubber', n=56, sp=.18, rad=.05))
    for z in (.98, 1.08):
        P.append(tube([(1.72 * math.cos(a), 1.72 * math.sin(a), z) for a in np.linspace(0, TAU, 28, endpoint=False)], .055, 'v_tin' if z > 1 else 'twine', closed=True))
    P.append(cyl(1.55, .14, 'cork', n=40))
    for i in range(20):
        P.append(cap(.2, 'brass', (ur(-.9, .9), ur(-.9, .9), .2 + ur(0, .35)), h=.07).rot('X', ur(-.5, .5), (0, 0, .3)))
    return P


@asset('SM_V_Ring', coll='convex')
def ring():
    """flat hoop of rice paper on wire, radius 1.35, centred"""
    P = []
    R_ = 1.35
    P.append(tube([(R_ * math.cos(a), R_ * math.sin(a), 0) for a in np.linspace(0, TAU, 28, endpoint=False)], .05, 'brass', closed=True, n=9))
    for i in range(26):
        a = TAU * i / 26
        s = card(.34, .26, 'v_ricepaper', (0, 0, 0), (i / 26, 0, i / 26 + .12, .12), t=.02, rx=ur(-.3, .3))
        s.move(0, 0, -.12).rot('Z', a + math.pi / 2).move(R_ * math.cos(a), R_ * math.sin(a), 0)
        P.append(s)
    return P


@asset('SM_V_RingPole')
def ring_pole():
    P = pencil((0, 0, 0), (0, 0, 7.6), .16, 'v_tinplain')
    P.append(cyl(.5, .3, 'cork', n=16))
    for k in range(6):
        P.append(tube([(.17 * math.cos(a), .17 * math.sin(a), 1.2 + k) for a in np.linspace(0, TAU, 8, endpoint=False)], .03, 'twine', closed=True, sub=3))
    return P


@asset('SM_V_MusicDrum', coll='convex')
def music_drum():
    """pinned barrel, axis X, centred"""
    P = [cyl(.7, 2.2, 'brass', n=40, rad=.05).move(0, 0, -1.1)]
    for x in (-1.14, 1.06):
        P.append(cyl(.82, .08, 'iron_paint', (0, 0, x), n=32))
    for i in range(70):
        a = ur(0, TAU); z = -.95 + 1.9 * (i + .5) / 70
        P.append(rod((.68 * math.cos(a), .68 * math.sin(a), z), (.82 * math.cos(a), .82 * math.sin(a), z), .025, 'steel', n=5))
    for p in P:
        p.rot('Y', math.pi / 2)
    return P


@asset('SM_V_Bandstand')
def bandstand():
    P = [box(3.8, 2.2, .3, 'dark_wood', (0, 0, .15), r=.08)]
    for s in (-1, 1):
        P.append(box(.2, 1.2, 1.3, 'brass', (s * 1.45, .1, .9), r=.06))
        P.extend(pencil((s * 1.75, .85, .2), (s * 1.6, .8, 3.3), .11, 'v_tin', sharp=False))
    P.append(box(3.0, .35, .25, 'steel', (0, -.82, .75), r=.05))
    for i in range(17):
        x = -1.35 + i * .17
        P.append(box(.1, .06, .35 + .5 * (i / 16), 'steel', (x, -.78, 1.0 + .25 * (i / 16)), r=.015, rx=-.45))
    canopy = []
    for i in range(9):
        x = -2.0 + i * .5
        canopy.append(card(.52, .7, ['v_gingham', 'v_linen', 'v_stripe'][i % 3], (x, .2, 3.45), (i / 9, 0, i / 9 + .25, .35), t=.04, rx=-.9, bow=.05))
    P.extend(canopy)
    P.append(tube([(-2.2, .45, 3.62), (0, .45, 3.7), (2.2, .45, 3.62)], .07, 'aged_wood'))
    return P


@asset('SM_V_Table')
def table():
    """cotton reel with a button top"""
    P = [cyl(.5, .1, 'aged_wood', n=28), cyl(.3, .55, 'twine', (0, 0, .1), n=28), cyl(.5, .1, 'aged_wood', (0, 0, .65), n=28)]
    for z in np.linspace(.14, .6, 9):
        P.append(tube([(.31 * math.cos(a), .31 * math.sin(a), z) for a in np.linspace(0, TAU, 12, endpoint=False)], .018, 'v_stripe', closed=True, sub=3))
    P.append(lathe([(0, .75), (.68, .75), (.72, .84), (.64, .9), (.45, .9), (.4, .85), (0, .85)], 'v_bone', n=36, sp=.14, rad=.02))
    P.append(cap(.17, 'brass', (.18, -.1, .85), h=.12, flip=True))
    P.append(cyl(.09, .18, 'ceramic', (-.2, .12, .85), n=14))
    return P


@asset('SM_V_Fence')
def fence():
    """clothes pegs on a thread rail, 4 units along x"""
    P = []
    for i in range(9):
        x = -1.8 + i * .45 + ur(-.04, .04); h = ur(.62, .78); tilt = ur(-.07, .07)
        for s in (-1, 1):
            p = box(.1, .14, h, 'aged_wood', (x + s * .07, 0, h / 2), r=.03, ry=s * .05 + tilt)
            P.append(p)
        P.append(tube([(x - .14, -.08, h * .55), (x + .14, -.08, h * .55)], .025, 'steel', n=6))
    P.append(tube([(-2.0, -.1, .4), (-.6, -.1, .34), (.7, -.1, .42), (2.0, -.1, .36)], .022, 'twine', n=6))
    return P


@asset('SM_V_CombGate')
def comb_gate():
    P = [box(3.4, .22, .42, 'dark_wood', (0, 0, .25), r=.1)]
    for i in range(24):
        x = -1.6 + i * .139
        if i in (7, 15, 16):
            continue
        P.append(box(.07, .12, .62 + (.1 if i % 9 == 0 else 0), 'dark_wood', (x, 0, .75), r=.025))
    for x in (-1.78, 1.78):
        P.extend(pencil((x, 0, 0), (x, 0, 1.7), .12, 'v_tin'))
    return P


@asset('SM_V_Zip')
def zipfast():
    """a zip laid flat as a railway, 6 units along x"""
    P = []
    top = card(6.0, .9, 'v_zip', (0, 0, 0), (0, 0, 5, 1), t=.05, rx=math.pi / 2)
    P.append(top.move(0, 0, .04))
    for i in range(48):
        x = -2.95 + i * .125
        P.append(box(.07, .22, .09, 'brass', (x, (.05 if i % 2 else -.05), .09), r=.02))
    for x in (1.2,):
        P.append(box(.55, .5, .22, 'brass', (x, 0, .2), r=.09))
        P.append(tube([(x + .25, 0, .3), (x + .8, .1, .14), (x + .85, -.1, .12), (x + .25, -.02, .3)], .04, 'brass', closed=True, sub=4))
    return P


@asset('SM_V_BrushArch')
def brush_arch():
    P = []
    for s in (-1, 1):
        P.extend(pencil((s * 2.95, 0, 0), (s * 2.9, 0, 6.0), .22, 'v_tin'))
        P.append(cyl(.55, .3, 'cork', (s * 2.95, 0, 0), n=16))
        for k in range(3):
            P.append(tube([(s * 2.92 + .24 * math.cos(a), .24 * math.sin(a), 4.9 + k * .09) for a in np.linspace(0, TAU, 8, endpoint=False)], .035, 'twine', closed=True, sub=3))
    # toothbrush handle across the top
    P.append(box(6.4, .55, .3, 'v_tinplain', (0, 0, 5.05), r=.14))
    P.append(box(3.6, .62, .34, 'v_tinplain', (0, 0, 5.07), r=.15))
    for i in range(22):
        for j in (-1, 0, 1):
            x = -1.6 + i * .152
            P.append(rod((x, j * .17, 4.9), (x + ur(-.06, .06), j * .17 + ur(-.06, .06), 4.15 + ur(-.05, .12)), .035, 'v_linen', n=5))
    P.append(card(2.2, .75, 'v_labels', (0, -.4, 5.6), (0, .62, .5, .9), t=.05, ry=.04))
    return P


@asset('SM_V_Brush', coll='convex')
def brush():
    """spinning bottle brush along Z, centred"""
    P = [rod((0, 0, -1.9), (0, 0, 1.9), .06, 'steel')]
    for i in range(240):
        z = -1.7 + 3.4 * i / 240; a = i * 2.4
        rr = .55 + ur(-.07, .07)
        P.append(rod((.05 * math.cos(a), .05 * math.sin(a), z), (rr * math.cos(a), rr * math.sin(a), z + ur(-.1, .1)), .028, 'v_linen' if (i // 30) % 2 else 'v_rubber', n=4))
    return P


@asset('SM_V_PostBox')
def post_box():
    P = []
    b = lathe([(0, 0), (.62, 0), (.66, .08), (.62, .16), (.62, 1.5), (.68, 1.58), (.62, 1.66), (.4, 1.95), (0, 2.05)], 'v_tinplain', n=36, sp=.18, rad=.03)
    P.append(wrapcyl(b, 1.0, 1.9))
    P.append(box(.7, .12, .14, 'brass', (0, -.62, 1.25), r=.04))
    P.append(box(.56, .14, .05, 'iron_paint', (0, -.65, 1.25), r=.015))
    P.append(card(.5, .65, 'v_stamps', (0, -.645, .72), stamp_rect(3), t=.025))
    P.append(ball(.13, 'brass', (0, 0, 2.12)))
    return P


@asset('SM_V_Sugar', coll='convex')
def sugar():
    P = [box(.62, .62, .62, 'v_sugar', (0, 0, .31), r=.05)]
    P.append(box(.64, .3, .64, 'paper', (0, 0, .315), r=.03))
    for a in ('X', 'Y'):
        P.append(tube([(-.33, 0, 0), (-.33, 0, .66), (.33, 0, .66), (.33, 0, 0)], .018, 'v_tin', closed=True, sub=3, n=6))
        if a == 'Y':
            P[-1].rot('Z', math.pi / 2)
        P[-1].move(0, 0, -.005)
    for s in (-1, 1):
        P.append(tube([(0, 0, .65), (s * .2, .05, .82), (s * .06, 0, .66)], .02, 'v_tin', n=6))
    return P


@asset('SM_V_Bookend', coll='convex')
def bookend():
    """brass owlish bookend, fallen on its back across the gate"""
    P = [box(1.1, 2.4, .2, 'brass', (0, 0, .1), r=.06)]
    P.append(box(.24, 2.4, 2.1, 'brass', (-.45, 0, 1.15), r=.1))
    P.append(ball(.55, 'brass', (.0, 0, .85), (.75, 1.0, 1.25), n=24))
    P.append(ball(.36, 'brass', (.05, 0, 1.75), (.8, 1.0, .85)))
    for s in (-1, 1):
        P.append(ball(.13, 'copper', (.33, s * .17, 1.8), (.5, 1, 1), n=12))
        P.append(rod((.05, s * .28, 1.95), (.0, s * .38, 2.3), .08, 'brass', r1=.01))
    return P


@asset('SM_V_Cap', coll='convex')
def loose_cap(): return [cap(.42, 'v_tin', h=.16)]
@asset('SM_V_CapB', coll='convex')
def loose_cap_b(): return [cap(.34, 'v_tinplain', h=.13)]


@asset('SM_V_PencilStub', coll='convex')
def stub():
    P = pencil((-.9, 0, .13), (.85, 0, .13), .13, 'v_tin')
    P.append(cyl(.135, .18, 'brass', n=12).rot('Y', math.pi / 2).move(-1.08, 0, .13))
    P.append(cyl(.125, .16, 'v_rubber', n=12).rot('Y', math.pi / 2).move(-1.23, 0, .13))
    return P


@asset('SM_V_Bottle', coll='convex')
def bottle():
    P = [lathe([(0, 0), (.36, 0), (.4, .06), (.4, .85), (.18, 1.08), (.16, 1.34), (.21, 1.38), (.21, 1.44), (.13, 1.44), (.12, 1.1), (.34, .82), (.34, .1), (0, .1)], 'glassware', n=32, sp=.14, rad=.02)]
    P.append(cyl(.14, .22, 'cork', (0, 0, 1.36), n=16))
    P.append(tube([(.17 * math.cos(a), .17 * math.sin(a), 1.2) for a in np.linspace(0, TAU, 10, endpoint=False)], .025, 'twine', closed=True))
    P.append(card(.42, .42, 'v_labels', (0, -.405, .45), (0, .5, .5, 1), t=.012, bow=-.06))
    return P


@asset('SM_V_Bead', coll='convex')
def bead():
    return [lathe([(.06, 0), (.2, .02), (.26, .2), (.2, .38), (.06, .4)], 'v_rubber', n=24, sp=.08, rad=.03, closed=True)]


@asset('SM_V_BeadB', coll='convex')
def bead_b():
    return [lathe([(.06, 0), (.18, .02), (.23, .18), (.18, .34), (.06, .36)], 'v_bone', n=24, sp=.08, rad=.03, closed=True)]


@asset('SM_V_Die', coll='convex')
def die():
    P = [box(1.0, 1.0, 1.0, 'v_bone', (0, 0, .5), r=.14)]
    pips = {0: [(0, 0)], 1: [(-.22, -.22), (.22, .22)], 2: [(-.22, -.22), (0, 0), (.22, .22)]}
    for u, v in pips[0]:
        P.append(ball(.1, 'v_rubber', (u, v, 1.0), (1, 1, .25), n=12))
    for u, v in pips[1]:
        P.append(ball(.09, 'iron_paint', (u, -.5, .5 + v), (1, .25, 1), n=12))
    for u, v in pips[2]:
        P.append(ball(.09, 'iron_paint', (.5, u, .5 + v), (.25, 1, 1), n=12))
        P.append(ball(.09, 'iron_paint', (-.5, u, .5 + v), (.25, 1, 1), n=12))
    return P


@asset('SM_V_Pawn', coll='convex')
def pawn():
    return [lathe([(0, 0), (.52, 0), (.55, .12), (.42, .24), (.46, .34), (.25, .5), (.17, 1.15), (.34, 1.24), (.3, 1.34), (.16, 1.4), (.31, 1.62), (.27, 1.86), (.12, 1.98), (0, 2.0)], 'v_bone', n=36, sp=.1, rad=.025)]


@asset('SM_V_Knight', coll='convex')
def knight():
    P = [lathe([(0, 0), (.66, 0), (.7, .14), (.54, .3), (.58, .42), (.38, .6), (0, .62)], 'dark_wood', n=36, sp=.12, rad=.03)]
    head = slab([(-.4, .55), (.38, .55), (.34, 1.1), (.18, 1.45), (.62, 1.5), (.7, 1.72), (.34, 2.05), (.1, 2.35), (.05, 2.12), (-.12, 2.3), (-.2, 2.0), (-.42, 1.65), (-.34, 1.1)], .4, 'dark_wood', sp=.14, bevel=.14)
    P.append(head)
    P.append(ball(.06, 'brass', (.18, -.21, 1.88)))
    return P


@asset('SM_V_Clutter')
def clutter():
    """a little mound of bits: wax drips, pins, thread loops, crumbs, a snapped match"""
    P = []
    for i in range(3):
        x, y = ur(-.5, .5), ur(-.3, .3)
        P.append(ball(ur(.18, .34), 'wax', (x, y, .03), (1.3, 1.1, .35), n=14).rough(.03, 6))
    for i in range(10):
        P.append(ball(ur(.04, .11), ['stone', 'soil', 'cork', 'v_bone'][i % 4], (ur(-.9, .9), ur(-.6, .6), .05), (1, 1, .7), n=8).rough(.012, 12))
    for i in range(4):
        x, y = ur(-.7, .7), ur(-.4, .4)
        tip = (x + ur(-.4, .4), y + ur(-.3, .3), .04)
        top = (x, y, ur(.35, .6))
        P.append(rod(tip, top, .014, 'steel', n=5))
        P.append(ball(.07, ['v_rubber', 'brass', 'glassware', 'v_tinplain'][i], top, n=10))
    pts = [(ur(-.6, .6), ur(-.4, .4), .02 + ur(0, .03)) for _ in range(9)]
    P.append(tube(pts, .022, 'v_stripe', n=6, sp=.1))
    P.append(rod((-.6, -.3, .05), (.1, -.5, .05), .04, 'aged_wood', n=6))
    P.append(ball(.06, 'v_rubber', (.12, -.505, .05), n=8))
    return P


@asset('SM_V_Bunting')
def bunting():
    """thread with stamp and cloth flags, spanning 10 units, sagging 1.1; pivot at left end"""
    P = []
    def sag(t):
        return (10 * t, 0, -4.4 * t * (1 - t))
    P.append(tube([sag(t) for t in np.linspace(0, 1, 9)], .022, 'twine', n=6, sp=.3))
    for i in range(16):
        t = (i + .7) / 17
        x, y, z = sag(t)
        slope = math.atan(-4.4 * (1 - 2 * t) / 10)
        if i % 3 == 0:
            P.append(card(.42, .54, 'v_stamps', (x, ur(-.03, .03), z - .28), stamp_rect(i % 8), t=.02, ry=-slope + ur(-.08, .08), rz=ur(-.3, .3)))
        else:
            f = slab([(-.22, 0), (.22, 0), (0, -.55)], .02, ['v_gingham', 'v_linen', 'v_stripe', 'v_wool'][i % 4], sp=.18, bevel=.004)
            f.rot('Y', -slope).rot('Z', ur(-.3, .3)).move(x, 0, z)
            P.append(f)
    return P


@asset('SM_V_Dock')
def dock():
    """matchstick pier and an opened sardine tin moored as a boat"""
    P = []
    for i in range(13):
        P.append(box(.17, 1.5, .09, 'aged_wood', (-2.2 + i * .2, 0, .3 + ur(-.015, .015)), r=.02, rz=ur(-.05, .05)))
        if i % 4 == 0:
            for y in (-.65, .65):
                P.append(rod((-2.2 + i * .2, y, 0), (-2.2 + i * .2, y, .55), .07, 'aged_wood', n=8))
    def rr(w, h, r, z):
        return [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a), z) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in [a0 * math.pi / 2 + k * math.pi / 8 for k in range(5)]]
    hull = []
    hull.append(box(2.3, 1.15, .1, 'steel', (0, 0, .12), r=.04))
    for z, th in ((.2, .085), (.34, .085), (.48, .085), (.6, .11)):
        hull.append(sweep(np.array(rr(2.4, 1.25, .5, z) + rr(2.4, 1.25, .5, z)[:1]), th, 'v_tin' if z < .55 else 'steel', nseg=8, sp=.2, cap=False))
    lid = [card(1.0, 1.1, 'v_tin', (0, 0, .55), (0, 0, 1, 1), t=.05, ry=-.6)]
    lid[0].move(1.35, 0, .15)
    hull.extend(lid)
    hull.append(rod((-.3, 0, .15), (-.3, 0, 2.0), .045, 'aged_wood'))
    hull.append(card(.85, 1.0, 'v_stamps', (.14, 0, 1.4), stamp_rect(2), t=.025, bow=.1))
    for p in hull:
        p.rot('Z', .12).move(1.9, .1, 0)
    P.extend(hull)
    P.append(tube([(.3, -.3, .55), (.6, -.4, .25), (.85, -.2, .5)], .025, 'twine', n=6))
    return P


@asset('SM_V_Puddle')
def puddle():
    """irregular meniscus, radius about 1.4"""
    out = []
    for a in np.linspace(0, TAU, 36, endpoint=False):
        r = 1.25 + .22 * math.sin(3 * a + 1) + .12 * math.sin(7 * a)
        out.append((r * math.cos(a), r * math.sin(a)))
    s = slab(out, .03, 'glassware', sp=.25, bevel=.014)
    s.rot('X', math.pi / 2).move(0, 0, .018)
    return [s]


@asset('SM_V_WaterWheel', coll='convex')
def water_wheel():
    """bottle caps as buckets on a button hub; axis Y, centred, radius 1.7"""
    P = [disc(.5, 'v_bone', (0, 0, 0), t=.3)]
    P.append(rod((0, -.6, 0), (0, .6, 0), .1, 'iron_paint'))
    for i in range(10):
        a = TAU * i / 10
        P.append(rod((0, -.05, 0), (1.45 * math.cos(a), -.05, 1.45 * math.sin(a)), .07, 'aged_wood'))
        c = cap(.36, ['v_tin', 'v_tinplain', 'brass'][i % 3], h=.3)
        c.move(0, 0, -.15).rot('Y', -a - .25).move(1.55 * math.cos(a), -.05, 1.55 * math.sin(a))
        P.append(c)
    P.append(tube([(1.3 * math.cos(a), -.05, 1.3 * math.sin(a)) for a in np.linspace(0, TAU, 20, endpoint=False)], .05, 'twine', closed=True))
    return P


@asset('SM_V_Chute')
def chute():
    """split pen barrel gutter on stilts, high end at +x: the loose end for the fall to feed"""
    P = []
    a = np.array((0, 0, 3.6)); b = np.array((4.6, 0, 5.0))
    for dy, dz in ((-.36, .22), (-.2, .02), (0, -.05), (.2, .02), (.36, .22)):
        P.append(rod(tuple(a + (0, dy, dz)), tuple(b + (0, dy, dz)), .11, 'v_tinplain', n=8))
    for x in (.9, 3.6):
        z = 3.6 + 1.4 * x / 4.6
        for s in (-1, 1):
            P.extend(pencil((x, s * .7, 0), (x, s * .1, z - .1), .11, 'v_tin', sharp=False))
    P.append(rod((-.2, .9, 0), (-.2, .9, 2.3), .14, 'aged_wood'))
    P.append(rod((-.2, .9, 2.0), (-.2, .25, 2.0), .09, 'iron_paint'))
    return P


@asset('SM_V_Shutter', coll='convex')
def shutter():
    """half shutter, hinge at x=0, extends +x .34"""
    P = [box(.33, .05, .62, 'v_tinplain', (.17, 0, 0), r=.012)]
    for k in range(5):
        P.append(box(.27, .03, .05, 'aged_wood', (.17, -.035, -.22 + k * .11), r=.008, rx=.4))
    return P


# ================================================================= the folk
def shell_ell(rx, ry, rz, mat, x, z, segs=(), n=26, m=10, x0=-1.0, x1=1.0, flare=.08):
    """one tergite: a half ellipsoid band from x0..x1 (-1..1 along the body) with a lifted trailing edge"""
    us = np.linspace(x0, x1, m); th = np.linspace(-.12, math.pi + .12, n)
    M = np.zeros((m, n, 3))
    for i, u in enumerate(us):
        s = math.sqrt(max(.02, 1 - (u * .93) ** 2))
        f = 1 + flare * ((x1 - u) / max(1e-3, x1 - x0))
        for j, t in enumerate(th):
            M[i, j] = (x + u * rx, math.cos(t) * ry * s * f, z + max(-.01, math.sin(t)) * rz * s * f)
    return sheet(M, .013, mat, rim=2)


@asset('SM_V_LouseBody', coll='convex')
def louse_body():
    """origin at body centre; 7 plates, telson, pale underside"""
    P = []
    L = .56
    edges = np.linspace(-L / 2, L / 2, 9)
    for i in range(8):
        x0, x1 = edges[i] - .02, edges[i + 1] + .012
        u0, u1 = x0 / (L / 2 + .02), x1 / (L / 2 + .02)
        P.append(shell_ell(L / 2 + .02, .17, .14, 'v_louse', 0, -.02 + i * .0016, x0=max(-1, u0), x1=min(1, u1), flare=.09, m=5, n=22))
    P.append(ball(.2, 'v_limb', (0, 0, -.015), (1.25, .7, .28), n=16))
    for s in (-1, 1):
        P.append(rod((-L / 2 + .02, s * .04, -.03), (-L / 2 - .07, s * .085, -.05), .016, 'v_louse', r1=.004, n=6))
    return P


@asset('SM_V_LouseHead', coll='convex')
def louse_head():
    """origin at the neck, faces +x"""
    P = [ball(.085, 'v_louse', (.05, 0, 0), (.95, 1.25, .8), n=18)]
    for s in (-1, 1):
        P.append(ball(.028, 'iron_paint', (.085, s * .088, .018), n=10))
        for k in range(5):
            P.append(ball(.008, 'v_limb', (.085 + .02 * math.cos(k * 1.3), s * .112, .018 + .017 * math.sin(k * 1.3)), n=6))
        P.append(rod((.11, s * .025, -.035), (.15, s * .012, -.06), .013, 'v_limb', r1=.005, n=6))
    return P


@asset('SM_V_ShieldBody', coll='convex')
def shield_body():
    """shield bug: angular shoulders, triangular scutellum, leaf coat closed with a button"""
    P = []
    def outline(u):   # half width along the body, u=-1 tail .. 1 neck
        return np.interp(u, [-1, -.6, 0, .45, .65, 1], [.03, .13, .19, .245, .2, .07])
    us = np.linspace(-1, 1, 16); vs = np.linspace(-1, 1, 15)
    top = np.zeros((16, 15, 3))
    for i, u in enumerate(us):
        w = outline(u)
        for j, v in enumerate(vs):
            top[i, j] = (u * .25, v * w, .015 + .085 * (1 - abs(v) ** 1.7) * (1 - abs(u) ** 3 * .7))
    P.append(sheet(top, .016, 'v_shield', rim=2))
    P.append(ball(.17, 'v_limb', (0, 0, 0), (1.3, .9, .3), n=16))
    sc = np.zeros((8, 7, 3))
    for i, u in enumerate(np.linspace(0, 1, 8)):
        for j, v in enumerate(np.linspace(-1, 1, 7)):
            x = .12 - u * .2
            sc[i, j] = (x, v * .1 * (1 - u * .9), .125 - .02 * u - .02 * v * v)
    P.append(sheet(sc[::-1], .014, 'v_shield', rim=2))
    for s in (-1, 1):
        lf = np.zeros((10, 7, 3))
        for i, u in enumerate(np.linspace(0, 1, 10)):
            w = math.sin(math.pi * (.12 + u * .8))
            for j, t in enumerate(np.linspace(0, 1, 7)):
                a = .12 + t * 1.35 * w
                lf[i, j] = (.09 - u * .36, s * math.sin(a) * (.245 - .06 * u), .02 + math.cos(a) * .135 - .02 * u)
        c = sheet(lf if s > 0 else lf[:, ::-1], .011, 'v_leaf', rim=1)
        c.UV = [np.stack([(c.V[f][:, 0] + .3) * 2.6, c.V[f][:, 1] * 2.6 + .5], 1) for f in c.F]
        P.append(c)
    P.append(ball(.038, 'v_bone', (.06, 0, .158), (1, 1, .4), n=14))
    P.append(tube([(.045, -.012, .174), (.075, .012, .174)], .005, 'v_rubber', n=5))
    P.append(tube([(.045, .012, .174), (.075, -.012, .174)], .005, 'v_rubber', n=5))
    return P


@asset('SM_V_ShieldHead', coll='convex')
def shield_head():
    P = [ball(.075, 'v_shield', (.045, 0, 0), (1.15, 1.0, .6), n=18)]
    for s in (-1, 1):
        P.append(ball(.032, 'v_rubber', (.06, s * .072, .008), n=12))
    P.append(rod((.1, 0, -.02), (.02, 0, -.08), .011, 'v_limb', r1=.006, n=6))
    return P


@asset('SM_V_SpringBody', coll='convex')
def spring_body():
    """springtail: round abdomen, furcula under it, a thread scarf"""
    P = [ball(.115, 'v_spring', (-.045, 0, .01), (1.15, .95, .92), n=20), ball(.07, 'v_spring', (.075, 0, -.005), (1.0, .95, .9), n=16)]
    for s in (-1, 1):
        P.append(rod((-.14, s * .02, -.05), (.02, s * .05, -.095), .013, 'v_limb', r1=.006, n=6))
    for i in range(60):
        a = ur(0, TAU); b = ur(.2, 1.4)
        p = np.array((-.045 + .13 * math.cos(a) * math.sin(b), .108 * math.sin(a) * math.sin(b), .01 + .104 * math.cos(b)))
        P.append(rod(tuple(p), tuple(p * 1.06 + (-.02, 0, .022)), .0028, 'v_limb', n=3))
    ring_ = [(.07, .066 * math.cos(a), .066 * math.sin(a)) for a in np.linspace(0, TAU, 12, endpoint=False)]
    P.append(tube(ring_, .015, 'v_gingham', closed=True))
    P.append(tube([(.07, -.05, -.04), (0, -.11, -.05), (-.07, -.13, -.085)], .013, 'v_gingham', n=6))
    return P


@asset('SM_V_SpringHead', coll='convex')
def spring_head():
    P = [ball(.078, 'v_spring', (.05, 0, .008), (1.0, 1.1, 1.0), n=18)]
    for s in (-1, 1):
        for k in range(6):
            P.append(ball(.012, 'iron_paint', (.085 + .012 * math.cos(k), s * .07, .035 + .015 * math.sin(k)), n=8))
    return P


@asset('SM_V_Antenna', coll='convex')
def antenna():
    """root at origin, out and up toward +x, elbowed, beaded"""
    pts = [(0, 0, 0), (.07, 0, .055), (.13, 0, .07), (.2, 0, .045)]
    P = [sweep(smooth_path(pts, 10), lambda t: .012 - .007 * t, 'v_limb', nseg=6, sp=.02)]
    for p in pts[1:]:
        P.append(ball(.0125, 'v_limb', p, n=8))
    return P


@asset('SM_V_LegA', coll='convex')
def leg_a():
    """thigh: unit length along +x"""
    s = sweep(np.array([(0, 0, 0), (.3, 0, 0), (.7, 0, 0), (1, 0, 0)]), lambda t: .075 + .045 * math.sin(math.pi * min(1, t * 1.2)), 'v_limb', nseg=7, sp=.14)
    return [s, ball(.1, 'v_limb', (1, 0, 0), n=8)]


@asset('SM_V_LegB', coll='convex')
def leg_b():
    """shin and tarsus: unit length, claws at the far end"""
    s = sweep(np.array([(0, 0, 0), (.4, 0, 0), (.8, 0, 0), (1, 0, 0)]), lambda t: .08 - .052 * t, 'v_limb', nseg=7, sp=.14)
    P = [s]
    for k in range(4):
        x = .25 + k * .18
        P.append(rod((x, 0, 0), (x + .09, .09 if k % 2 else -.09, 0), .014, 'v_limb', r1=.003, n=4))
    for sgn in (-1, 1):
        P.append(rod((.97, 0, 0), (1.04, sgn * .07, -.04), .022, 'v_limb', r1=.004, n=5))
    return P


@asset('SM_V_BeadCap', coll='convex')
def bead_cap():
    """the elders' hat: half a glass bead with a thread bobble"""
    P = [lathe([(0, .0), (.085, 0), (.092, .02), (.075, .055), (.035, .08), (0, .084)], 'v_rubber', n=24, sp=.02, rad=.008)]
    P.append(tube([(.09 * math.cos(a), .09 * math.sin(a), .006) for a in np.linspace(0, TAU, 14, endpoint=False)], .011, 'brass', closed=True))
    P.append(ball(.022, 'v_wool', (0, 0, .095), n=10))
    return P


@asset('SM_V_Broom', coll='convex')
def broom():
    """held at origin; handle up, bristles down"""
    P = [rod((0, 0, -.2), (0, 0, .34), .014, 'aged_wood', n=6)]
    for i in range(16):
        a = ur(0, TAU); r = ur(0, .05)
        P.append(rod((0, 0, -.16), (r * math.cos(a) * 1.6, r * math.sin(a) * 1.6, -.32 + ur(-.01, .01)), .006, 'twine', n=4))
    P.append(tube([(.022 * math.cos(a), .022 * math.sin(a), -.17) for a in np.linspace(0, TAU, 8, endpoint=False)], .008, 'v_tin', closed=True, sub=3))
    return P


@asset('SM_V_Sack', coll='convex')
def sack():
    P = [ball(.12, 'v_linen', (0, 0, 0), (1.0, 1.1, .85), n=18).rough(.012, 14)]
    P.append(rod((0, 0, .08), (.02, 0, .17), .035, 'v_linen', r1=.055, n=10))
    P.append(tube([(.045 * math.cos(a), .045 * math.sin(a), .1) for a in np.linspace(0, TAU, 9, endpoint=False)], .011, 'v_tin', closed=True, sub=3))
    return P


@asset('SM_V_FishRod', coll='convex')
def fish_rod():
    P = [rod((0, 0, 0), (.55, 0, .3), .011, 'aged_wood', n=6)]
    P.append(tube([(.55, 0, .3), (.66, 0, .1), (.68, 0, -.16)], .004, 'twine', n=4, sp=.04))
    P.append(tube([(.68, 0, -.16), (.71, 0, -.2), (.69, 0, -.22), (.665, 0, -.19)], .006, 'brass', n=5, sp=.015))
    return P



# ================================================================= market and home
@asset('SM_V_Stall')
def stall():
    """counter of a tin lid on cork legs, striped awning, back board with a shelf"""
    P = [box(2.3, .9, .16, 'aged_wood', (0, .1, .72), r=.05)]
    for x in (-.95, .95):
        for y in (-.2, .4):
            P.append(cyl(.17, .66, 'cork', (x, y, 0), n=14))
        P.extend(pencil((x * 1.14, .5, 0), (x * 1.1, .5, 2.75), .09, 'v_tinplain', sharp=False))
    P.append(box(2.2, .1, 1.5, 'v_card', (0, .62, 1.55), r=.03))
    P.append(box(2.1, .42, .07, 'aged_wood', (0, .38, 1.62), r=.02))
    for i in range(7):
        x = -1.2 + i * .4
        P.append(card(.41, 1.15, ['v_gingham', 'v_linen'][i % 2], (x, -.02, 2.72), (i / 7, 0, i / 7 + .16, .45), t=.04, rx=-1.18, bow=.04))
        P.append(slab([(-.2, 0), (.2, 0), (0, -.24)], .03, ['v_gingham', 'v_linen'][i % 2], sp=.12, bevel=.006).move(x, -.55, 2.49))
    P.append(tube([(-1.45, -.52, 2.5), (0, -.52, 2.55), (1.45, -.52, 2.5)], .05, 'aged_wood'))
    P.append(tube([(-1.45, .46, 2.95), (0, .46, 3.0), (1.45, .46, 2.95)], .05, 'aged_wood'))
    return P


@asset('SM_V_Tray')
def tray():
    """the paying place: a jam lid almost flush with the boards, a pressed dent in the middle"""
    P = [lathe([(0, 0), (.66, 0), (.69, .05), (.64, .085), (.58, .045), (.36, .045), (.3, .022), (0, .018)], 'brass', n=48, sp=.1, rad=.012)]
    P.append(tube([(.31 * math.cos(a), .31 * math.sin(a), .045) for a in np.linspace(0, TAU, 18, endpoint=False)], .018, 'v_linen', closed=True))
    return P


@asset('SM_V_WantString', coll='convex')
def want_string():
    """pivot at the top: a thread and a little picture frame where the wanted thing is tied"""
    P = [tube([(0, 0, 0), (.01, 0, -.42)], .012, 'twine', n=5)]
    P.append(tube([(.27 * math.cos(a), .02, -.72 + .27 * math.sin(a)) for a in np.linspace(0, TAU, 14, endpoint=False)], .03, 'brass', closed=True))
    P.append(disc(.25, 'v_ricepaper', (0, .06, -.72), t=.02))
    return P


@asset('SM_V_JarHome')
def jar_home():
    """a jam-jar lid tipped up into a little house with no door to keep anyone out"""
    P = [lathe([(0, 0), (1.75, 0), (1.8, .03), (0, .06)], 'v_stripe', n=64, sp=.25, rad=.01)]
    # the lid wall stands round the back half only
    n = 30
    a0, a1 = .05, math.pi - .05
    M = np.zeros((n, 7, 3))
    for i, a in enumerate(np.linspace(a1, a0, n)):
        for j, z in enumerate(np.linspace(0, 1.25, 7)):
            r = 1.82 + (.045 if j in (1, 5) else 0) + .014 * math.sin(i * 3.1) * (j > 1)
            M[i, j] = (r * math.cos(a), r * math.sin(a), z)
    P.append(sheet(M, .07, 'brass', rim=2))
    P.append(tube([(1.84 * math.cos(a), 1.84 * math.sin(a), 1.27) for a in np.linspace(a0, a1, 16)], .075, 'brass', n=10))
    for a in np.linspace(.3, math.pi - .3, 13):
        P.append(rod((1.88 * math.cos(a), 1.88 * math.sin(a), .2), (1.88 * math.cos(a), 1.88 * math.sin(a), 1.05), .025, 'brass', n=5))
    # a bed of folded cloth at the back, a button pillow, three niches on a shelf
    P.append(box(1.7, .9, .12, 'v_gingham', (-.15, .9, .12), r=.055, rz=.08))
    P.append(box(1.3, .7, .1, 'v_wool', (-.3, .95, .2), r=.045, rz=-.05))
    P.append(ball(.26, 'v_linen', (.75, 1.05, .22), (1.2, .9, .55)))
    P.append(box(2.3, .34, .08, 'aged_wood', (0, 1.55, .9), r=.02))
    for x in (-.76, 0, .76):
        P.append(tube([(x + .24 * math.cos(a), 1.45 + .12 * math.sin(a), .95) for a in np.linspace(0, TAU, 10, endpoint=False)], .018, 'v_tin', closed=True, sub=3))
    for s in (-1, 1):
        P.extend(pencil((s * 1.7, -.45, 0), (s * 1.68, -.4, 2.3), .1, 'v_tin', sharp=False))
        P.append(cyl(.26, .2, 'cork', (s * 1.7, -.45, 0), n=12))
    P.append(tube([(-1.68, -.4, 2.22), (-.6, -.4, 1.9), (.5, -.4, 1.93), (1.68, -.4, 2.22)], .016, 'twine', n=5))
    for i in range(7):
        x = -1.2 + i * .4
        z = 1.93 + .1 * (x / 1.2) ** 2
        P.append(slab([(-.14, 0), (.14, 0), (0, -.32)], .016, ['v_gingham', 'v_linen', 'v_wool'][i % 3], sp=.12, bevel=.003).move(x, -.4, z))
    P.append(card(.55, .7, 'v_stamps', (-1.0, 1.72, .5), stamp_rect(0), t=.02, rz=.3, ry=.1))
    return P


@asset('SM_V_Bell', coll='convex')
def gift_bell():
    P = [lathe([(.02, .36), (.11, .34), (.16, .2), (.19, .03), (.23, 0), (.2, -.0), (.15, .03), (.12, .2), (.02, .3)], 'brass', n=28, sp=.05, rad=.012, closed=True)]
    P.append(tube([(-.06, 0, .36), (0, 0, .48), (.06, 0, .36)], .016, 'brass', n=6))
    P.append(ball(.05, 'iron_paint', (0, 0, .04)))
    return P


@asset('SM_V_Top', coll='convex')
def gift_top():
    P = [lathe([(0, 0), (.04, .03), (.28, .2), (.3, .25), (.24, .3), (.07, .34), (.05, .5), (0, .52)], 'v_tin', n=32, sp=.05, rad=.012)]
    P.append(tube([(.29 * math.cos(a), .29 * math.sin(a), .25) for a in np.linspace(0, TAU, 14, endpoint=False)], .014, 'brass', closed=True))
    return P


@asset('SM_V_GrubBody', coll='convex')
def grub_body():
    """The Warden: a curled cream grub, asleep. origin at ground"""
    P = []
    for i in range(9):
        t = i / 8
        a = -.2 + t * 2.3
        r = .09 + .06 * math.sin(math.pi * (.15 + .75 * t))
        x, y = .2 * math.cos(a) - .02, .2 * math.sin(a) - .1
        P.append(ball(r, 'v_bone', (x, y, r * .9), (1, 1, .9), n=16))
        for s in (.9,):
            P.append(ball(r * .1, 'v_limb', (x + r * .9 * math.cos(a), y + r * .9 * math.sin(a), r * .8), n=6))
    return P


@asset('SM_V_GrubHead', coll='convex')
def grub_head():
    P = [ball(.09, 'cork', (.03, 0, 0), (1.0, 1.1, .85), n=18)]
    for s in (-1, 1):
        P.append(rod((.09, s * .03, -.03), (.14, s * .012, -.05), .018, 'v_limb', r1=.006, n=6))
        P.append(tube([(.085, s * .05, .03), (.1, s * .03, .025), (.085, s * .012, .03)], .005, 'iron_paint', n=4, sp=.01))
    # nightcap of linen
    P.append(rod((-.01, 0, .06), (-.14, .03, .11), .075, 'v_stripe', r1=.012, n=14))
    P.append(ball(.028, 'v_wool', (-.15, .032, .112), n=10))
    return P


@asset('SM_V_RavelBody', coll='convex')
def ravel_body():
    """Madame Ravel, orb weaver: origin at the waist, faces +x, a shawl"""
    P = [ball(.19, 'v_spring', (-.2, 0, .06), (1.15, .95, .95), n=24), ball(.11, 'v_limb', (.09, 0, .02), (1.1, .95, .7), n=18)]
    for i in range(7):
        a = i * .9
        P.append(ball(.03, 'v_bone', (-.2 - .09 * math.cos(a) * (i % 3), .09 * math.sin(a), .23 - .012 * (i % 3)), (1, 1, .4), n=8))
    for s in (-1, 1):
        for k, (dy, dz) in enumerate(((.022, .05), (.058, .035))):
            P.append(ball(.022 - k * .007, 'iron_paint', (.19, s * dy, dz), n=10))
        P.append(rod((.17, s * .03, -.01), (.22, s * .02, -.06), .022, 'v_limb', r1=.006, n=6))
    sh = np.zeros((7, 11, 3))
    for i, u in enumerate(np.linspace(0, 1, 7)):
        for j, v in enumerate(np.linspace(-1.5, 1.5, 11)):
            r = .125 + u * .05
            sh[i, j] = (.1 - u * .19, math.sin(v) * r, .02 + math.cos(v) * r * .85)
    P.append(sheet(sh, .012, 'v_wool', rim=1))
    for s in (-1, 1):
        P.append(rod((.16, s * .1, -.01), (.38, -s * .07, .08), .006, 'steel', n=5))
        P.append(ball(.016, 'v_rubber', (.16, s * .1, -.01), n=8))
    for k in range(6):
        P.append(tube([(.24 + k * .012, -.05, .02 - k * .02), (.27 + k * .012, 0, .005 - k * .02), (.24 + k * .012, .05, .02 - k * .02)], .008, 'v_gingham', n=5, sp=.02))
    return P

# ================================================================= export
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
names = list(ASSETS) if args in ([], ['all']) else args
man_path = os.path.join(lib.EXPORT, 'manifest.json')
os.makedirs(lib.EXPORT, exist_ok=True)
man = {e['name']: e for e in json.load(open(man_path))} if os.path.exists(man_path) else {}
failed = []
for name in names:
    fn, coll, opts = ASSETS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib.Ctx.start(name)
    try:
        parts = fn()
        hulls = []
        if coll == 'convex':
            V = np.concatenate([p.V for p in parts])
            sel = V[:: max(1, len(V) // 400)]
            ext = []
            for d in [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]:
                ext.append(V[int(np.argmax(V @ np.array(d, float)))])
            hulls = [np.array(ext)]
        e = lib.export_asset(name, parts, hulls, coll, (), '', opts)
        man[name] = e
        print(f"BUILT {name:20s} tris {e['tris']:7d} size {e['size_m']}", flush=True)
    except Exception:
        traceback.print_exc()
        failed.append(name)
    json.dump([man[n] for n in ASSETS if n in man], open(man_path, 'w'), indent=1)
print('BUILD DONE', len(names), 'failed', failed)
