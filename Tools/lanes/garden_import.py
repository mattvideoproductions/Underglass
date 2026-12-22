# The garden outside. Meshes only; every slot uses a material the game already has.
import unreal,os,json
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools()
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0');bad=0
S=R+'Saved/UG/garden_stamp.json';st=json.load(open(S)) if os.path.exists(S) else {}
for a in json.load(open(R+'Art/Export/garden/manifest.json')):
    f=R+'Art/Export/garden/%s.fbx'%a['name'];dst='/Game/Mesh/'+a['name'];t=os.path.getmtime(f)
    if st.get(f)==t and EAL.does_asset_exist(dst):continue
    o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH;d=o.static_mesh_import_data
    for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():
        try:d.set_editor_property(k,v)
        except Exception as x:unreal.log_warning(str(x))
    k=unreal.AssetImportTask();k.filename=f;k.destination_path='/Game/Mesh';k.destination_name=a['name'];k.automated=True;k.replace_existing=True;k.save=False;k.options=o;AT.import_asset_tasks([k])
    m=unreal.load_asset(dst)
    if not m:unreal.log_error('no mesh '+a['name']);bad+=1;continue
    for i,s in enumerate(m.static_materials):
        n=str(s.material_slot_name).split('.')[0];mi=unreal.load_asset('/Game/Mat/MI_'+n)
        if mi:m.set_material(i,mi)
        else:unreal.log_error('slot %s on %s'%(n,a['name']));bad+=1
    unreal.UGTools.prepare_mesh(m,True,False);EAL.save_loaded_asset(m);st[f]=t
    e=m.get_bounds().box_extent*2;unreal.log('garden %s %.0f %.0f %.0f'%(a['name'],e.x,e.y,e.z))
json.dump(st,open(S,'w'));unreal.log('GARDEN DONE bad=%d'%bad)
