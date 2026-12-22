# Imports Art/Export/machine into /Game/Lanes/machine and dresses the slots with the shared material instances.
import unreal,os,json
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools()
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0');bad=0
# the desk's own wood: the shared aged wood blows out to straw under the lamp, so a worn mid brown of our own
MEL=unreal.MaterialEditingLibrary;dp='/Game/Lanes/machine/MI_mc_desk'
dm=unreal.load_asset(dp) if EAL.does_asset_exist(dp) else EAL.duplicate_asset('/Game/Mat/MI_aged_wood',dp)
MEL.set_material_instance_scalar_parameter_value(dm,'Gain',.2);MEL.set_material_instance_scalar_parameter_value(dm,'Dust',.35);MEL.update_material_instance(dm);EAL.save_loaded_asset(dm)
for a in json.load(open(R+'Art/Export/machine/manifest.json')):
    n=a['name'];dst='/Game/Lanes/machine/'+n
    if EAL.does_asset_exist(dst):EAL.delete_asset(dst)
    o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
    d=o.static_mesh_import_data
    for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,one_convex_hull_per_ucx=True,vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():d.set_editor_property(k,v)
    t=unreal.AssetImportTask();t.filename=R+'Art/Export/machine/%s.fbx'%n;t.destination_path='/Game/Lanes/machine';t.destination_name=n;t.automated=True;t.replace_existing=True;t.save=False;t.options=o
    AT.import_asset_tasks([t]);m=unreal.load_asset(dst)
    if not m:unreal.log_error('no mesh '+n);bad+=1;continue
    slots=[str(s.material_slot_name).split('.')[0] for s in m.static_materials]
    for i,s in enumerate(slots):
        k='glassware' if s=='glass' else s
        p='/Game/Mat/MI_'+k
        if k=='glassware' and n=='SM_MC_Marble':p='/Game/Mat/MI_copper'  # glass all but vanishes at this size: a copper ball reads from across the desk
        if k=='aged_wood' and n in('SM_MC_Desk','SM_MC_Plank'):p=dp
        if EAL.does_asset_exist(p):m.set_material(i,unreal.load_asset(p))
        else:unreal.log_error('slot %s on %s'%(s,n));bad+=1
    unreal.UGTools.prepare_mesh(m,'glass' not in slots and 'seedpacketb' not in slots,a['collision']=='complex')
    e=m.get_bounds().box_extent*2;w=[x*100 for x in a['size_m']];unreal.log('%s ext %.0f %.0f %.0f want %.0f %.0f %.0f'%(n,e.x,e.y,e.z,w[0],w[1],w[2]))
    EAL.save_loaded_asset(m)
unreal.log('MACHINE IMPORT DONE bad=%d'%bad)
