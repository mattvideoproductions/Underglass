"""Gate: exported meshes. "<BLENDER>" -b --factory-startup -P Tools/check_meshes.py -- <lane>"""
import bpy,sys,os,json,re
import numpy as np
root=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'));lane=sys.argv[sys.argv.index('--')+1];d=f'{root}/Art/Export/{lane}'
surf=set(re.findall(r'^\| (\w+) \| \d+ \|',open(f'{root}/Docs/SURFACES.md').read(),re.M));man=json.load(open(f'{d}/manifest.json'));bad=0
for a in man:
    err=[];bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.import_scene.fbx(filepath=f"{d}/{a['name']}.fbx");ob=[o for o in bpy.data.objects if o.type=='MESH'];m=[o for o in ob if not o.name.startswith('UCX_')];u=[o for o in ob if o.name.startswith('UCX_')]
        if len(m)!=1:err.append(f'{len(m)} meshes')
        o=m[0];me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles);v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3)@np.array(o.matrix_world)[:3,:3].T;sz=v.max(0)-v.min(0)
        if np.abs(sz-np.array(a['size_m'])).max()>max(.05,.03*max(a['size_m'])):err.append(f'size {sz.round(2)} vs {a["size_m"]}')
        if not 1500<=n<=450000:err.append(f'tris {n}')
        sl={s.material.name.split('.')[0] for s in o.material_slots if s.material};ok=surf|set(a.get('custom_slots',[]))
        if not sl or sl-ok:err.append(f'slots {sl-ok or "none"}')
        if not me.uv_layers:err.append('no UV')
        else:
            uv=np.empty(len(me.loops)*2);me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);t=np.array([l.loops for l in me.loop_triangles]);tv=np.array([l.vertices for l in me.loop_triangles]);p=v[tv];A=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2;q=uv[t];B=np.abs((q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,2,0]-q[:,0,0])*(q[:,1,1]-q[:,0,1]))/2;r=(B.sum()/A.sum())**.5
            if not a.get('custom_slots') and not .6<r<1.5:err.append(f'uv density {r:.2f}')
        c=me.color_attributes
        if not c:err.append('no Col')
        else:
            k=np.empty(len(c[0].data)*4);c[0].data.foreach_get('color',k);k=k.reshape(-1,4)
            if k[:,1].std()<.03:err.append('cavity mask flat')
        if a['collision']!='complex' and not u:err.append('no UCX')
        print(f"{a['name']:28s} {'PASS' if not err else 'FAIL'} tris {n:7d} ucx {len(u):3d} {'; '.join(err)}")
    except Exception as e:err.append(str(e));print(a['name'],'FAIL',e)
    bad+=bool(err)
print(f'RESULT {"PASS" if not bad else "FAIL"} {len(man)} assets, {bad} bad')
