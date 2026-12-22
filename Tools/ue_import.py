# Imports textures and meshes, builds master materials and instances. Safe to rerun; only changed files are reimported.
import unreal,os,json,glob
R=__import__('os').environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();P=unreal.MaterialProperty
exec(open(R+'Tools/ue_matlib.py').read())
STAMP=R+'Saved/UG/import_stamp.json';stamp=json.load(open(STAMP)) if os.path.exists(STAMP) else {}
def stale(f):
    t=os.path.getmtime(f);
    if stamp.get(f)==t:return False
    stamp[f]=t;return True
def task(f,dst,name,opt=None):
    t=unreal.AssetImportTask();t.filename=f;t.destination_path=dst;t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=False
    if opt:t.options=opt
    return t
def SAVE_STAMP():json.dump(stamp,open(STAMP,'w'))
# textures
T=[];names=[]
for f in glob.glob(R+'Art/Textures/**/*.png',recursive=True):
    f=f.replace('\\','/');n=os.path.basename(f)[:-4]
    names.append(n)
    if stale(f) or not EAL.does_asset_exist('/Game/Tex/T_'+n):T.append(task(f,'/Game/Tex','T_'+n))
for i in range(0,len(T),8):AT.import_asset_tasks(T[i:i+8])
for n in names:
    a=unreal.load_asset('/Game/Tex/T_'+n)
    if not a:unreal.log_error('no texture '+n);continue
    want=(unreal.TextureCompressionSettings.TC_NORMALMAP,False) if n.endswith('_N') else (unreal.TextureCompressionSettings.TC_MASKS,False) if n.endswith('_ORM') else (unreal.TextureCompressionSettings.TC_ALPHA,False) if n.endswith('_H') else (unreal.TextureCompressionSettings.TC_DEFAULT,True)
    if a.get_editor_property('compression_settings')!=want[0] or a.get_editor_property('srgb')!=want[1]:
        a.set_editor_property('compression_settings',want[0]);a.set_editor_property('srgb',want[1])
    EAL.save_loaded_asset(a)
SAVE_STAMP();unreal.log('textures %d new of %d'%(len(T),len(names)))
masters()
TILE=dict(aged_wood=6,dark_wood=6,terracotta=4,iron_paint=4,brass=2,copper=3,steel=2,stone=6,brick=8,floor_tile=12,soil=4,moss=3,paper=3,twine=1,ceramic=4,bark=3)
MOSS=dict(aged_wood=.75,terracotta=.7,stone=1,brick=1,soil=.8,bark=.9,iron_paint=.45,floor_tile=.9,dark_wood=.2,copper=.35)
MI={}
REL={os.path.basename(j)[:-5]:json.load(open(j)).get('relief_cm',1) for j in glob.glob(R+'Art/Textures/*/*.json')}
POR=dict(brass=0,copper=.1,steel=0,ceramic=.05,iron_paint=.2,floor_tile=.45,dark_wood=.5,twine=1)
DUST=dict(moss=0,soil=.15,brass=.45,copper=.5,steel=.6,ceramic=.55,twine=.3,paper=.4)
def inst(name,parent,tex,sc={},vc={}):
    p='/Game/Mat/MI_'+name;m=unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset('MI_'+name,'/Game/Mat',unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m,unreal.load_asset(parent))
    for k,v in tex.items():
        t=unreal.load_asset('/Game/Tex/T_'+v)
        if t:MEL.set_material_instance_texture_parameter_value(m,k,t)
        else:unreal.log_error('tex '+v)
    for k,v in sc.items():MEL.set_material_instance_scalar_parameter_value(m,k,v)
    for k,v in vc.items():MEL.set_material_instance_vector_parameter_value(m,k,unreal.LinearColor(*v))
    MEL.update_material_instance(m);EAL.save_loaded_asset(m);MI[name]=m
for n,t in TILE.items():
    if n+'_BC' in names:inst(n,'/Game/Mat/M_Surface',{'BC':n+'_BC','Nm':n+'_N','NmD':n+'_N','ORM':n+'_ORM','Ht':n+'_H'},{'Tile':t,'Relief':REL.get(n,1),'Porous':POR.get(n,1.0),'Dust':DUST.get(n,.6),'Moss':MOSS.get(n,0.0),'Metal':1.0 if n in('brass','copper','steel','iron_paint') else 0.0})
for n in sorted({x.rsplit('_',1)[0] for x in names if x.startswith('flora_')}):inst(n,'/Game/Mat/M_Flora',{'BC':n+'_BC','Nm':n+'_N','ORM':n+'_ORM','Tr':n+'_T'},{'Trans':1.0,'Tone':.62 if 'moonflower' in n or 'petal' in n or 'flower' in n else 1.0,'Push':{'flora_dandelion':.08,'flora_mint':.3,'flora_strawberry':.45}.get(n,1.0)})
for n in sorted({x.rsplit('_',1)[0] for x in names if x.startswith('creature_') and x.endswith('_BC')}):inst(n,'/Game/Mat/M_Surface',{k:n+v for k,v in dict(BC='_BC',Nm='_N',NmD='_N',ORM='_ORM').items()},{'Tile':1,'Moss':0,'Relief':0,'Porous':.1,'Dust':.1,'Wet':0,'Gain':1.45 if 'snail' in n else 1.35})
for n,tl,po,ds in(('bookcloth',1,.6,.4),('cork',1,.8,.3),('matchbox',1,.5,.3),('seedpacket',1,.5,.3),('seedpacketb',1,.5,.3),('wax',2,.1,.1),('watch',1,.1,.35)):
    if n+'_BC' in names:inst(n,'/Game/Mat/M_Surface',{k:n+v for k,v in dict(BC='_BC',Nm='_N',NmD='_N',ORM='_ORM',Ht='_H').items() if n+v in names},{'Tile':tl,'Relief':0,'Porous':po,'Dust':ds,'Moss':0,'Metal':0,'Gain':1.15})
if 'feather_BC' in names:inst('feather','/Game/Mat/M_Flora',{'BC':'feather_BC','Nm':'feather_N','ORM':'feather_ORM','Tr':'feather_T'},{'Trans':.7})
if 'honey_BC' in names:inst('honey','/Game/Mat/M_Flora',{'BC':'honey_BC','Nm':'honey_N','ORM':'honey_ORM','Tr':'honey_T'},{'Trans':1.6})
inst('glass','/Game/Mat/M_Glass',{});inst('glassware','/Game/Mat/M_Glass',{},{'Dirt':.34,'Rim':1.1,'Glint':1.0});inst('salt','/Game/Mat/M_Surface',{'BC':'ceramic_BC','Nm':'ceramic_N','NmD':'ceramic_N','ORM':'ceramic_ORM','Ht':'ceramic_H'},{'Tile':1,'Moss':0,'Relief':1})
# meshes
bad=0
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
for lane in os.environ.get('UGLANES','props,flora,creatures,debris,life').split(','):
    mf=R+'Art/Export/%s/manifest.json'%lane
    if not os.path.exists(mf):continue
    for a in json.load(open(mf)):
        f=R+'Art/Export/%s/%s.fbx'%(lane,a['name']);dst='/Game/Mesh/'+a['name']
        fresh=stale(f) or not EAL.does_asset_exist(dst)
        if not fresh or EAL.does_asset_exist(dst):
            q=unreal.load_asset(dst).get_bounds().box_extent.z*2/(a['size_m'][2]*100)
            if not .5<q<2:EAL.delete_asset(dst);fresh=True
        if fresh:
            o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
            d=o.static_mesh_import_data
            for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,one_convex_hull_per_ucx=True,vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():
                try:d.set_editor_property(k,v)
                except Exception as x:unreal.log_warning('%s %s'%(k,x))
            AT.import_asset_tasks([task(f,'/Game/Mesh',a['name'],o)])
        m=unreal.load_asset(dst)
        if not m:unreal.log_error('no mesh '+a['name']);bad+=1;continue
        slots=[str(s.material_slot_name) for s in m.static_materials];cl=lambda s:s.split('.')[0]
        for i,s in enumerate(slots):
            k=cl(s)
            if a['name']=='SM_SaltSpill':k='salt'
            if k=='glass' and 'Pane' not in a['name']:k='glassware'
            if k in MI:m.set_material(i,MI[k])
            else:unreal.log_error('slot %s on %s'%(s,a['name']));bad+=1
        glass=any(cl(s)=='glass' for s in slots)
        if fresh:unreal.UGTools.prepare_mesh(m,not glass,a['collision']=='complex')
        e=m.get_bounds().box_extent*2;w=[x*100 for x in a['size_m']];r=[e.x/w[0],e.y/w[1],e.z/w[2]]
        if max(r)>1.06 or min(r)<.94:unreal.log_error('size %s %s'%(a['name'],r));bad+=1
        EAL.save_loaded_asset(m);SAVE_STAMP() if fresh else None
json.dump(stamp,open(STAMP,'w'));unreal.log('IMPORT DONE bad=%d'%bad)
