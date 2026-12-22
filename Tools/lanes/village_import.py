# Thimble Row assets into /Game/Lanes/village/. Run: Tools/ue.ps1 py -A <abs path>. Safe to rerun.
import unreal,os,json,glob
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();P=unreal.MaterialProperty
L='/Game/Lanes/village';SRC=R+'Art/Export/village/'
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
STAMP=R+'Saved/UG/village_stamp.json';stamp=json.load(open(STAMP)) if os.path.exists(STAMP) else {}
def stale(f,asset):
    t=os.path.getmtime(f)
    if stamp.get(f)==t and EAL.does_asset_exist(asset):return False
    stamp[f]=t;return True
def task(f,dst,name,opt=None):
    t=unreal.AssetImportTask();t.filename=f;t.destination_path=dst;t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=False
    if opt:t.options=opt
    return t
T=[];names=[]
for f in glob.glob(SRC+'tex/*.png'):
    f=f.replace('\\','/');n=os.path.basename(f)[:-4];names.append(n)
    if stale(f,L+'/Tex/T_'+n):T.append(task(f,L+'/Tex','T_'+n))
for i in range(0,len(T),8):AT.import_asset_tasks(T[i:i+8])
for n in names:
    a=unreal.load_asset(L+'/Tex/T_'+n)
    if not a:unreal.log_error('no texture '+n);continue
    want=(unreal.TextureCompressionSettings.TC_NORMALMAP,False) if n.endswith('_N') else (unreal.TextureCompressionSettings.TC_MASKS,False) if n.endswith('_ORM') else (unreal.TextureCompressionSettings.TC_ALPHA,False) if n.endswith('_H') else (unreal.TextureCompressionSettings.TC_DEFAULT,True)
    a.set_editor_property('compression_settings',want[0]);a.set_editor_property('srgb',want[1]);EAL.save_loaded_asset(a)
# tile (metres per repeat), porous, dust
M=dict(leather=(4,.5,.55),lining=(6,.8,.35),labels=(1,.8,.3),stamps=(1,.8,.25),card=(3,1,.55),matchprint=(1,.8,.35),tin=(1,0,.3),tinplain=(1.5,0,.45),
       enamel=(1,0,.35),linen=(1.2,1,.25),gingham=(1.2,1,.25),stripe=(1.2,1,.25),wool=(1.5,1,.3),rubber=(2,0,.3),louse=(.3,.05,.25),shield=(.3,.05,.15),
       spring=(.25,.1,.2),limb=(.3,.05,.1),leaf=(1,.3,.2),sugar=(.6,.3,0),bone=(1.5,.3,.35),ricepaper=(1,1,.2),dial=(1,.2,.2),zip=(1,.4,.35))
MI={}
for n,(tile,por,dust) in M.items():
    name='MI_v_'+n;p=L+'/Mat/'+name
    m=unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name,L+'/Mat',unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m,unreal.load_asset('/Game/Mat/M_Surface'))
    for k,v in dict(BC='_BC',Nm='_N',NmD='_N',ORM='_ORM',Ht='_H').items():
        t=unreal.load_asset(L+'/Tex/T_v_'+n+v)
        if t:MEL.set_material_instance_texture_parameter_value(m,k,t)
        else:unreal.log_error('tex v_'+n+v)
    for k,v in dict(Tile=tile,Porous=por,Dust=dust,Moss=0,Relief=0,Wet=0.05,Metal=1.0 if n in('tin','tinplain','zip') else 0.0,Gain=1.0,BeadScale=7).items():MEL.set_material_instance_scalar_parameter_value(m,k,v)
    MEL.update_material_instance(m);EAL.save_loaded_asset(m);MI['v_'+n]=m
# the only thing that shines: lamp glass and window panes, with a mottled, sooty flame behind them
p=L+'/Mat/M_VGlow'
g=unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset('M_VGlow',L+'/Mat',unreal.Material,unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(g)
def ex(c,**k):
    e=MEL.create_material_expression(g,c)
    for a,b in k.items():e.set_editor_property(a,b)
    return e
def custom(code,inp,out):
    c=ex(unreal.MaterialExpressionCustom,code=code,output_type=out);I=[]
    for k in inp:
        i=unreal.CustomInput();i.set_editor_property('input_name',k);I.append(i)
    c.set_editor_property('inputs',I)
    for k,e in inp.items():MEL.connect_material_expressions(e,'',c,k)
    return c
F3=unreal.CustomMaterialOutputType.CMOT_FLOAT3;F1=unreal.CustomMaterialOutputType.CMOT_FLOAT1
wp=ex(unreal.MaterialExpressionWorldPosition);tm=ex(unreal.MaterialExpressionTime);gl=ex(unreal.MaterialExpressionScalarParameter,parameter_name='Glow',default_value=0.0);uv=ex(unreal.MaterialExpressionTextureCoordinate)
NZ='float a=sin(W.x*0.31+W.z*0.17)*sin(W.y*0.23-W.z*0.29)*0.5+0.5; float b=sin(W.x*0.071+W.y*0.053+W.z*0.089)*0.5+0.5; '
em=custom(NZ+'float fl=0.90+0.06*sin(T*9.0+W.x*0.05)+0.04*sin(T*23.0+W.y*0.07); return float3(1.0,0.50,0.15)*(0.015+G*14.0*fl)*(0.55+0.45*a*b);',{'W':wp,'T':tm,'G':gl},F3)
MEL.connect_material_property(em,'',P.MP_EMISSIVE_COLOR)
MEL.connect_material_property(custom(NZ+'return lerp(float3(0.10,0.055,0.02),float3(0.30,0.17,0.06),a*b);',{'W':wp},F3),'',P.MP_BASE_COLOR)
MEL.connect_material_property(custom(NZ+'return 0.12+0.35*b*a;',{'W':wp},F1),'',P.MP_ROUGHNESS)
MEL.recompile_material(g);EAL.save_loaded_asset(g);MI['v_glow']=g
for n in('aged_wood','dark_wood','terracotta','iron_paint','brass','copper','steel','stone','soil','paper','twine','ceramic','cork','wax','glassware','moss','bark'):
    a=unreal.load_asset('/Game/Mat/MI_'+n)
    if a:MI[n]=a
    else:unreal.log_error('no MI_'+n)
MOVES=('Louse','Shield','Spring','Grub','Ravel','Antenna','Leg','BeadCap','Broom','Sack','FishRod','Hand','Cog','Tread','Cloth','LiftPlate','RopeSeg','Handle','Bulb','Ring','MusicDrum','Brush','Sugar','Cap','PencilStub','Bottle','Bead','Die','Pawn','Knight','Bookend','Shutter','WaterWheel','Bell','Top','WantString')
bad=0
for a in json.load(open(SRC+'manifest.json')):
    n=a['name'];f=SRC+n+'.fbx';dst=L+'/'+n
    fresh=stale(f,dst)
    if fresh:
        o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
        d=o.static_mesh_import_data
        for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,one_convex_hull_per_ucx=True,vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():
            d.set_editor_property(k,v)
        AT.import_asset_tasks([task(f,L,n,o)])
    m=unreal.load_asset(dst)
    if not m:unreal.log_error('no mesh '+n);bad+=1;continue
    slots=[str(s.material_slot_name).split('.')[0] for s in m.static_materials]
    for i,s in enumerate(slots):
        if s in MI:m.set_material(i,MI[s])
        else:unreal.log_error('slot %s on %s'%(s,n));bad+=1
    if fresh:
        nan=not any(n[5:].startswith(k) for k in MOVES) and 'glassware' not in slots and 'v_glow' not in slots
        unreal.UGTools.prepare_mesh(m,nan,a['collision']=='complex')
    e=m.get_bounds().box_extent*2;w=[x*100 for x in a['size_m']];r=[e.x/w[0],e.y/w[1],e.z/w[2]]
    if max(r)>1.08 or min(r)<.92:unreal.log_error('size %s %s'%(n,r));bad+=1
    EAL.save_loaded_asset(m)
json.dump(stamp,open(STAMP,'w'));unreal.log('VILLAGE IMPORT DONE bad=%d n=%d'%(bad,len(json.load(open(SRC+'manifest.json')))))
