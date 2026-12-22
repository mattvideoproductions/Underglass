# Imports the toysa lane's textures, materials and meshes into /Game/Lanes/toysa. Run before ue_world.py.
# powershell -File Tools/ue.ps1 py -A <root>/Tools/lanes/toysa_import.py
import unreal,os,json,glob
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();P=unreal.MaterialProperty
exec(open(R+'Tools/ue_matlib.py').read())
D='/Game/Lanes/toysa';SRC=R+'Art/Export/toysa/'
def task(f,dst,name,opt=None):
    t=unreal.AssetImportTask();t.filename=f;t.destination_path=dst;t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=False
    if opt:t.options=opt
    return t
# textures
files=[f.replace('\\','/') for f in glob.glob(SRC+'tex/*.png')]
AT.import_asset_tasks([task(f,D,'T_'+os.path.basename(f)[:-4]) for f in files])
for f in files:
    n=os.path.basename(f)[:-4];a=unreal.load_asset(D+'/T_'+n)
    c,s=(unreal.TextureCompressionSettings.TC_NORMALMAP,False) if n.endswith('_N') else (unreal.TextureCompressionSettings.TC_MASKS,False) if n.endswith('_ORM') else (unreal.TextureCompressionSettings.TC_MASKS,False) if n.endswith('_A') else (unreal.TextureCompressionSettings.TC_DEFAULT,True)
    a.set_editor_property('compression_settings',c);a.set_editor_property('srgb',s);EAL.save_loaded_asset(a)
def mi(name,parent,tex={},sc={}):
    p=D+'/MI_'+name;m=unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset('MI_'+name,D,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m,unreal.load_asset(parent))
    for k,v in tex.items():
        t=unreal.load_asset(v)
        if t:MEL.set_material_instance_texture_parameter_value(m,k,t)
        else:unreal.log_error('tex '+v)
    for k,v in sc.items():MEL.set_material_instance_scalar_parameter_value(m,k,v)
    MEL.update_material_instance(m);EAL.save_loaded_asset(m);return m
def surf(name,key,sc):
    base=D+'/T_'+key
    return mi(name,'/Game/Mat/M_Surface',{'BC':base+'_BC','Nm':base+'_N','NmD':base+'_N','ORM':base+'_ORM'},dict(dict(Tile=1,Relief=0,Porous=.4,Dust=.35,Moss=0,Metal=0),**sc))
M={}
M['toy_lichen']=surf('toy_lichen','toy_lichen',dict(Tile=.45,Porous=.9,Dust=.15,Gain=1.15))
for k in range(1,6):M['toy_paint%d'%k]=surf('toy_paint%d'%k,'toy_paint%d'%k,dict(Tile=.9,Porous=.15,Dust=.12,Gain=1.2))
M['toy_elytra']=surf('toy_elytra','toy_elytra',dict(Tile=.12,Porous=0,Dust=0))
M['toy_margin']=surf('toy_margin','toy_margin',dict(Tile=.12,Porous=0,Dust=0,Gain=1.2))
M['toy_pronotum']=surf('toy_pronotum','toy_pronotum',dict(Tile=.14,Porous=0,Dust=0,Gain=1.25))
M['toy_label']=surf('toy_label','toy_label',dict(Tile=1,Porous=.6,Dust=.55,Gain=1.0))
# the lit end of the beetle: pale segments that shine from inside; brightness is per instance so each blinks alone
m=mat(D+'/M_ToyLantern');m.set_editor_property('used_with_instanced_static_meshes',True)
uv=custom(m,'return U/0.1;',{'U':ex(m,unreal.MaterialExpressionTextureCoordinate)},2)
def tex(n,kind):return texs(m,n,kind,uv,D+'/T_toy_lantern_'+{'BC':'BC','Nm':'N','ORM':'ORM'}[n])
b=tex('BC','c');n=tex('Nm','n');o=tex('ORM','m')
glow=ex(m,unreal.MaterialExpressionPerInstanceCustomData,data_index=0,const_default_value=0.0)
out(m,custom(m,'return B*0.75;',{'B':b},3),P.MP_BASE_COLOR);out(m,n,P.MP_NORMAL);out(m,o,P.MP_ROUGHNESS,'G')
fr=ex(m,unreal.MaterialExpressionFresnel,exponent=2.0,base_reflect_fraction=.2)
out(m,custom(m,'return B*float3(0.62,1.0,0.12)*G*2.2*(1.0-0.55*F);',{'B':b,'G':glow,'F':fr},3),P.MP_EMISSIVE_COLOR);done(m);M['toy_lantern']=m
# wing: a smoky veined membrane
m=mat(D+'/M_ToyWing');m.set_editor_property('used_with_instanced_static_meshes',True);m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT);m.set_editor_property('two_sided',True);m.set_editor_property('translucency_lighting_mode',unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
a=texs(m,'A','m',ex(m,unreal.MaterialExpressionTextureCoordinate),D+'/T_toy_wing_A')
out(m,custom(m,'return lerp(float3(0.30,0.22,0.13),float3(0.08,0.05,0.03),A);',{'A':(a,'R')},3),P.MP_BASE_COLOR);out(m,custom(m,'return A*0.6+0.06;',{'A':(a,'R')},1),P.MP_OPACITY);out(m,scalar(m,'R',.18),P.MP_ROUGHNESS);out(m,scalar(m,'S',.9),P.MP_SPECULAR);done(m);M['toy_wing']=m
M['toy_jar']=mi('toy_jarglass','/Game/Mat/M_Glass',{},dict(Dirt=.75,Rim=1.0,Glint=.10))
for k in('terracotta','bark','twine','iron_paint','copper','aged_wood'):M[k]=unreal.load_asset('/Game/Mat/MI_'+k)
# meshes
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
bad=0
for a in json.load(open(SRC+'manifest.json')):
    name=a['name'];dst=D+'/'+name
    if EAL.does_asset_exist(dst):EAL.delete_asset(dst)
    o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
    d=o.static_mesh_import_data
    for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,one_convex_hull_per_ucx=True,vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():
        d.set_editor_property(k,v)
    AT.import_asset_tasks([task(SRC+name+'.fbx',D,name,o)])
    m=unreal.load_asset(dst)
    if not m:unreal.log_error('no mesh '+name);bad+=1;continue
    for i,s in enumerate(m.static_materials):
        k=str(s.material_slot_name).split('.')[0]
        if M.get(k):m.set_material(i,M[k])
        else:unreal.log_error('slot %s on %s'%(k,name));bad+=1
    unreal.UGTools.prepare_mesh(m,False,False)
    e=m.get_bounds().box_extent*2;w=[x*100 for x in a['size_m']]
    unreal.log('TOY %s %.0f %.0f %.0f (want %.0f %.0f %.0f)'%(name,e.x,e.y,e.z,*w))
    EAL.save_loaded_asset(m)
unreal.log('TOYSA IMPORT DONE bad=%d'%bad)
