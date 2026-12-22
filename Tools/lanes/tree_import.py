# Lemon tree textures, materials and meshes into /Game/Lanes/tree/.  powershell -File Tools/ue.ps1 py -A <abs path>
import unreal,os,json,glob
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools()
D='/Game/Lanes/tree';SRC=R+'Art/Export/tree/'
STAMP=R+'Saved/UG/tree_stamp.json';stamp=json.load(open(STAMP)) if os.path.exists(STAMP) else {}
def stale(f,asset):
    t=os.path.getmtime(f);s=stamp.get(f)!=t or not EAL.does_asset_exist(asset);stamp[f]=t;return s
def task(f,name,opt=None):
    t=unreal.AssetImportTask();t.filename=f;t.destination_path=D;t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=False
    if opt:t.options=opt
    return t
# textures
T=[];names=[]
for f in glob.glob(SRC+'tex/*.png'):
    f=f.replace('\\','/');n=os.path.basename(f)[:-4];names.append(n)
    if stale(f,D+'/T_'+n):T.append(task(f,'T_'+n))
if T:AT.import_asset_tasks(T)
for n in names:
    a=unreal.load_asset(D+'/T_'+n)
    want=(unreal.TextureCompressionSettings.TC_NORMALMAP,False) if n.endswith('_N') else (unreal.TextureCompressionSettings.TC_MASKS,False) if n.endswith('_ORM') else (unreal.TextureCompressionSettings.TC_DEFAULT,True)
    a.set_editor_property('compression_settings',want[0]);a.set_editor_property('srgb',want[1]);EAL.save_loaded_asset(a)
def tex(p):return unreal.load_asset(p)
MI={}
def inst(name,parent,maps,sc={},vc={}):
    p=D+'/MI_'+name;m=unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset('MI_'+name,D,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m,unreal.load_asset(parent))
    for k,v in maps.items():
        t=tex(v)
        if t:MEL.set_material_instance_texture_parameter_value(m,k,t)
        else:unreal.log_error('tree: no texture '+v)
    for k,v in sc.items():MEL.set_material_instance_scalar_parameter_value(m,k,v)
    MEL.update_material_instance(m);EAL.save_loaded_asset(m);MI[name]=m
def surf(name,base,**sc):
    maps=dict(BC=base+'_BC',Nm=base+'_N',NmD=base+'_N',ORM=base+'_ORM')
    if EAL.does_asset_exist(base+'_H'):maps['Ht']=base+'_H'
    k=dict(Tile=1,Relief=0,Porous=.3,Dust=.3,Moss=0,Metal=0,Gain=1);k.update(sc);inst(name,'/Game/Mat/M_Surface',maps,k)
G='/Game/Tex/T_';L=D+'/T_'
surf('tree_bark',G+'bark',Tile=3,Moss=.55,Porous=.8,Dust=.35,Gain=1.05)
surf('tree_splinter',G+'aged_wood',Tile=2,Gain=2.1,Porous=.9,Dust=.05)
surf('tree_twig',G+'aged_wood',Tile=3,Gain=.95,Porous=.9,Dust=.5,Moss=.2)
surf('tree_down',G+'twine',Tile=1,Gain=1.5,Porous=1,Dust=.3)
surf('tree_rind',L+'tree_rind',Porous=.05,Dust=.12,Gain=1.0,BeadScale=9)
surf('tree_rindg',L+'tree_rindg',Porous=.05,Dust=.2)
surf('tree_pulp',L+'tree_pulp',Porous=0,Dust=0,Wet=.95)
surf('tree_wire',L+'tree_rust',Metal=.7,Porous=.2,Dust=.3)
surf('tree_stalk',G+'bark',Tile=1,Gain=1.5,Porous=.6)
surf('tree_vine',L+'tree_vine',Porous=.4,Dust=.1,Moss=.3)
surf('tree_label',L+'tree_label',Porous=.5,Dust=.15)
surf('tree_tag',L+'tree_tag',Porous=.3,Dust=.2)
inst('flora_lemon','/Game/Mat/M_Flora',{'BC':L+'flora_lemon_BC','Nm':L+'flora_lemon_N','ORM':L+'flora_lemon_ORM','Tr':L+'flora_lemon_T'},{'Trans':.6,'Tone':.68,'Push':.55,'Wind':.6,'Dew':.3})
SHARED={'flora_ivy':'/Game/Mat/MI_flora_ivy','flora_moonflower':'/Game/Mat/MI_flora_moonflower','terracotta':'/Game/Mat/MI_terracotta','soil':'/Game/Mat/MI_soil','aged_wood':'/Game/Mat/MI_aged_wood'}
# meshes
bad=0;unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
for a in json.load(open(SRC+'manifest.json')):
    n=a['name'];f=SRC+n+'.fbx';dst=D+'/'+n;fresh=stale(f,dst)
    if fresh:
        if EAL.does_asset_exist(dst):EAL.delete_asset(dst)
        o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
        d=o.static_mesh_import_data
        for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,one_convex_hull_per_ucx=True,vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():d.set_editor_property(k,v)
        AT.import_asset_tasks([task(f,n,o)])
    m=unreal.load_asset(dst)
    if not m:unreal.log_error('tree: no mesh '+n);bad+=1;continue
    for i,s in enumerate(m.static_materials):
        k=str(s.material_slot_name).split('.')[0];mm=MI.get(k) or (unreal.load_asset(SHARED[k]) if k in SHARED else None)
        if mm:m.set_material(i,mm)
        else:unreal.log_error('tree: slot %s on %s'%(k,n));bad+=1
    if fresh:unreal.UGTools.prepare_mesh(m,n!='SM_BoughSeg',a['collision']=='complex')
    e=m.get_bounds().box_extent*2;w=[x*100 for x in a['size_m']]
    if max(e.x/w[0],e.y/w[1],e.z/w[2])>1.1 or min(e.x/w[0],e.y/w[1],e.z/w[2])<.9:unreal.log_error('tree: size %s %s %s'%(n,[e.x,e.y,e.z],w));bad+=1
    EAL.save_loaded_asset(m)
json.dump(stamp,open(STAMP,'w'));unreal.log('TREE IMPORT DONE bad=%d'%bad)
