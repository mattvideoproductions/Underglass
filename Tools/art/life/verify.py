"""Read the EXPORTED files back: bend UV ranges of flora assets, per-part triangle limit, joint tables, web and seed json."""
import bpy, json, numpy as np, os, sys
EXPORT = os.path.join(os.path.dirname(__file__), '../../../Art/Export/life')
man = json.load(open(f'{EXPORT}/manifest.json'))
entries = man['assets'] if isinstance(man, dict) and 'assets' in man else man
if isinstance(entries, dict): entries = [dict(name=k, **v) for k, v in entries.items()]
asm = json.load(open(f'{EXPORT}/assembly.json'))
jointed = {e['mesh'] for k in ('ant', 'ladybird', 'spider', 'moth', 'worm') for e in asm.get(k, [])}
bad, nb, maxj = [], 0, ('', 0)
for e in entries:
    name = e.get('name') or e.get('asset')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f'{EXPORT}/{name}.fbx')
    o = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith('UCX')][0]
    me = o.data; me.calc_loop_triangles(); tris = len(me.loop_triangles)
    if name in jointed or name.startswith(('SM_AN_', 'SM_LB_', 'SM_SP_', 'SM_MO_', 'SM_EW_')):
        maxj = max(maxj, (name, tris), key=lambda t: t[1])
        if tris >= 30000: bad.append(f'{name} {tris} tris')
    if e.get('bend_data'):
        nb += 1
        names = [u.name for u in me.uv_layers]
        if names[:4] != ['UVMap', 'UV1', 'UV2', 'UV3']: bad.append(f'{name} uv layers {names}'); continue
        a = np.empty(len(me.loops) * 2); me.uv_layers['UV1'].data.foreach_get('uv', a); a = a.reshape(-1, 2)
        lo, hi = a[:, 0].min(), a[:, 0].max()
        print(f'CHECK bend {name:28s} UV1.x {lo:.3f}..{hi:.3f}  phase {a[:,1].min():.2f}..{a[:,1].max():.2f}')
        if not (lo > -1e-4 and lo < .05 and .95 < hi < 1.0001): bad.append(f'{name} bend {lo:.3f}..{hi:.3f}')
web = json.load(open(f'{EXPORT}/web.json'))
n = len(web['nodes']); assert all(0 <= l['a'] < n and 0 <= l['b'] < n for l in web['links'])
seeds = json.load(open(f'{EXPORT}/dandelion.json'))
names = {e.get('name') or e.get('asset') for e in entries}
for k, v in asm.items():
    for p in v:
        if p['mesh'] not in names: bad.append(f'assembly {k} names missing {p["mesh"]}')
print('CHECK assets', len(entries), 'flora with bend', nb, 'largest jointed part', maxj, 'web', n, len(web['links']), 'seeds', len(seeds if isinstance(seeds, list) else next(iter(v for v in seeds.values() if isinstance(v, list)))))
print('CHECK failures', len(bad), bad)
