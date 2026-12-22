# Imports the foes textures and meshes into /Game/Lanes/foes and builds their materials. Safe to rerun.
import unreal,os,json,glob
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();P=unreal.MaterialProperty
D='/Game/Lanes/foes';SRC=R+'Art/Export/foes/'
def task(f,name,opt=None):
    t=unreal.AssetImportTask();t.filename=f;t.destination_path=D;t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=False
    if opt:t.options=opt
    return t
for f in sorted(glob.glob(SRC+'tex/*.png')):
    n='T_'+os.path.basename(f)[:-4];AT.import_asset_tasks([task(f.replace('\\','/'),n)])
    a=unreal.load_asset(D+'/'+n)
    if not a:unreal.log_error('no texture '+n);continue
    want=(unreal.TextureCompressionSettings.TC_NORMALMAP,False) if n.endswith('_N') else (unreal.TextureCompressionSettings.TC_MASKS,False) if n.endswith('_ORM') else (unreal.TextureCompressionSettings.TC_DEFAULT,True)
    a.set_editor_property('compression_settings',want[0]);a.set_editor_property('srgb',want[1]);EAL.save_loaded_asset(a)
def inst(name,parent,tex,sc):
    p=D+'/MI_'+name;m=unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset('MI_'+name,D,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m,unreal.load_asset(parent))
    for k,v in tex.items():
        t=unreal.load_asset(D+'/T_'+v)
        if t:MEL.set_material_instance_texture_parameter_value(m,k,t)
        else:unreal.log_error('tex '+v)
    for k,v in sc.items():MEL.set_material_instance_scalar_parameter_value(m,k,v)
    MEL.update_material_instance(m);EAL.save_loaded_asset(m);return m
MI={}
for n,gain,dust in(('foes_spider',1.15,.08),('foes_cent',1.2,.12)):
    MI[n]=inst(n,'/Game/Mat/M_Surface',{k:n+v for k,v in dict(BC='_BC',Nm='_N',NmD='_N',ORM='_ORM').items()},{'Tile':1,'Moss':0,'Relief':0,'Porous':.1,'Dust':dust,'Wet':0,'Gain':gain})
MI['foes_fur']=inst('foes_fur','/Game/Mat/M_Flora',{'BC':'foes_fur_BC','Nm':'foes_fur_N','ORM':'foes_fur_ORM','Tr':'foes_fur_T'},{'Trans':1.5,'Tone':1.15,'Wind':0,'Push':0,'Dew':0})
# the eye: black glass with a retina tube behind it that moves, so it glints green and amber as she looks about
def ex(m,c,**k):
    e=MEL.create_material_expression(m,c)
    for a,b in k.items():e.set_editor_property(a,b)
    return e
def custom(m,code,inp,n):
    c=ex(m,unreal.MaterialExpressionCustom,code=code,output_type={1:unreal.CustomMaterialOutputType.CMOT_FLOAT1,3:unreal.CustomMaterialOutputType.CMOT_FLOAT3}[n]);L=[]
    for k in inp:
        i=unreal.CustomInput();i.set_editor_property('input_name',k);L.append(i)
    c.set_editor_property('inputs',L)
    for k,e in inp.items():
        if not MEL.connect_material_expressions(e,'',c,k):unreal.log_error('LINK '+k)
    return c
p=D+'/M_foes_eye';m=unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset('M_foes_eye',D,unreal.Material,unreal.MaterialFactoryNew());MEL.delete_all_material_expressions(m)
def local(src):
    t=ex(m,unreal.MaterialExpressionTransform,transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL);MEL.connect_material_expressions(src,'',t,'');return t
n=local(ex(m,unreal.MaterialExpressionVertexNormalWS));v=local(ex(m,unreal.MaterialExpressionCameraVectorWS))
look=ex(m,unreal.MaterialExpressionVectorParameter,parameter_name='Look',default_value=unreal.LinearColor(0,0,1,0))
code='''float3 n=normalize(N), v=normalize(V); float3 q=n-v*0.85; float3 d=normalize(float3(1.0,Lk.x,Lk.y));
float r=length(normalize(q)-d*dot(normalize(q),d)); float front=smoothstep(0.1,0.7,dot(n,float3(1,0,0)));
float disc=1-smoothstep(0.20,0.52,r); float core=1-smoothstep(0.05,0.16,r);
float3 amber=float3(0.55,0.23,0.025), green=float3(0.04,0.36,0.22); float3 c=lerp(amber,green,smoothstep(0.10,0.42,r+0.25*Lk.y));
return lerp(float3(0.004,0.003,0.002), c*disc*(1-0.75*core), front*saturate(Lk.z));'''
ret=custom(m,code,{'N':n,'V':v,'Lk':look},3)
MEL.connect_material_property(ret,'',P.MP_BASE_COLOR)
em=custom(m,'return C*0.22;',{'C':ret},3);MEL.connect_material_property(em,'',P.MP_EMISSIVE_COLOR)
def const(x,prop):
    c=ex(m,unreal.MaterialExpressionConstant,r=x);MEL.connect_material_property(c,'',prop)
const(.035,P.MP_ROUGHNESS);const(.9,P.MP_SPECULAR)
MEL.recompile_material(m);EAL.save_loaded_asset(m);MI['foes_eye']=m
# meshes
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
bad=0
for a in json.load(open(SRC+'manifest.json')):
    o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
    d=o.static_mesh_import_data
    for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,one_convex_hull_per_ucx=True,vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():
        try:d.set_editor_property(k,v)
        except Exception as x:unreal.log_warning('%s %s'%(k,x))
    dst=D+'/'+a['name']
    if EAL.does_asset_exist(dst):EAL.delete_asset(dst)
    AT.import_asset_tasks([task(SRC+a['name']+'.fbx',a['name'],o)])
    s=unreal.load_asset(dst)
    if not s:unreal.log_error('no mesh '+a['name']);bad+=1;continue
    for i,sm in enumerate(s.static_materials):
        k=str(sm.material_slot_name).split('.')[0]
        if k in MI:s.set_material(i,MI[k])
        else:unreal.log_error('slot %s on %s'%(k,a['name']));bad+=1
    unreal.UGTools.prepare_mesh(s,False,False)
    e=s.get_bounds().box_extent*2;w=[x*100 for x in a['size_m']];r=[e.x/w[0],e.y/w[1],e.z/w[2]]
    if max(r)>1.08 or min(r)<.92:unreal.log_error('size %s %s'%(a['name'],r));bad+=1
    EAL.save_loaded_asset(s)
unreal.log('FOES IMPORT DONE bad=%d'%bad)
