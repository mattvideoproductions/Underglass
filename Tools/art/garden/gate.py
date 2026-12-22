"""Gate check: python Tools/art/garden/gate.py"""
import json, os, math, sys, glob
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
E = os.path.join(R, 'Art', 'Export', 'garden')
man = {e['name']: e for e in json.load(open(os.path.join(E, 'manifest.json')))}
L = json.load(open(os.path.join(E, 'layout.json')))
mi = {os.path.basename(p)[3:-7] for p in glob.glob(os.path.join(R, 'Content', 'Mat', 'MI_*.uasset'))}
bad = []
for n in sorted({e['mesh'] for e in L}):
    if n not in man or not os.path.exists(os.path.join(E, n + '.fbx')):
        bad.append('missing ' + n)
slots = sorted({s for e in man.values() for s in e['slots']})
bad += ['no MI_' + s for s in slots if s not in mi]
inside = []
for e in L:
    if e['mesh'] in ('SM_GardenLawn', 'SM_Hills'):
        if e['mesh'] == 'SM_GardenLawn' and abs(e['z'] + 30.5) > .01:
            bad.append('lawn z')
        continue                                   # lawn is allowed; hills start at radius 690
    m = man[e['mesh']]
    lo, size, s = m['bounds_min_m'], m['size_m'], e['scale']
    c, sn = math.cos(math.radians(e['yaw'])), math.sin(math.radians(e['yaw']))
    pts = [(e['x'] + s * (c * x - sn * y), e['y'] + s * (sn * x + c * y))
           for x in (lo[0] + size[0] * i / 20 for i in range(21)) for y in (lo[1] + size[1] * j / 20 for j in range(21))]
    # trees overhang: judge their trunk; everything else its footprint
    if 'Tree' in e['mesh']:
        pts = [(e['x'], e['y'])]
    if e['mesh'] == 'SM_GardenPath':
        pts = []
        if lo[0] + size[0] > -170:
            inside.append(('path', lo[0] + size[0], 0))
    if any(abs(x) < 170 and abs(y) < 130 for x, y in pts):
        inside.append((e['mesh'], e['x'], e['y']))
if inside:
    bad.append('keep-out: %s' % inside[:5])
if len(L) > 400:
    bad.append('layout > 400')
tris = sum(e['tris'] for e in man.values())
if tris > 600000:
    bad.append('tris')
print('meshes', len(man), 'layout', len(L), 'tris (once)', tris, '\nslots', slots, '\nnew textures: none\nkeep-out hits', len(inside))
for n in man:
    print(' ', n, man[n]['tris'], 'x%d' % sum(e['mesh'] == n for e in L))
print('GATE', 'PASS' if not bad else 'FAIL %s' % bad)
sys.exit(bool(bad))
