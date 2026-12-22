"""Re-imports every exported flora FBX and checks the data the gate does not: UV sets, bend data, Col, triangle budget.
blender -b --factory-startup -P Tools/art/flora/verify.py"""
import bpy, os, json
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
d = f'{ROOT}/Art/Export/flora'
bad = 0
for a in json.load(open(f'{d}/manifest.json')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f"{d}/{a['name']}.fbx", colors_type='LINEAR')
    o = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('UCX_')][0]
    me = o.data
    names = [l.name for l in me.uv_layers]
    def uv(n):
        x = np.empty(len(me.loops) * 2); me.uv_layers[n].data.foreach_get('uv', x); return x.reshape(-1, 2)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v)
    w = v.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
    u1, u2, u3 = uv('UV1'), uv('UV2'), uv('UV3')
    root = np.column_stack([u2, u3[:, 0]])
    reach = np.linalg.norm(w[lv] - root, axis=1)
    c = np.empty(len(me.color_attributes[0].data) * 4); me.color_attributes[0].data.foreach_get('color', c); c = c.reshape(-1, 4)
    me.calc_loop_triangles(); tris = len(me.loop_triangles)
    err = []
    if names != ['UVMap', 'UV1', 'UV2', 'UV3']: err.append(f'uv sets {names}')
    if u1[:, 0].min() < -1e-4 or abs(u1[:, 0].max() - 1) > 1e-3: err.append('UV1.x range')
    if not 5000 <= tris <= 250000: err.append(f'tris {tris} outside 5K..250K')
    if c.min() < -1e-4 or c.max() > 1.001: err.append('Col range')
    bad += bool(err)
    print(f"V {a['name']:22s} uv1x {u1[:,0].min():.2f}-{u1[:,0].max():.2f} phases {len(np.unique(u1[:,1].round(4))):5d} root_reach med {np.median(reach):5.2f} max {reach.max():5.2f} G_std {c[:,1].std():.2f} A_max {c[:,3].max():.2f} {'; '.join(err)}")
print(f'V RESULT {"ok" if not bad else "FAIL"} bad {bad}')
