# Imports the Dark Room meshes into /Game/Lanes/light and makes its materials. Safe to rerun.
import unreal,os,json
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();P=unreal.MaterialProperty
exec(open(R+'Tools/ue_matlib.py').read())
D='/Game/Lanes/light';MI={}
W=unreal.MaterialExpressionWorldPosition
def new(name,shading=None,blend=None,two=False,inst=False):
    m=mat(D+'/'+name)
    if shading:m.set_editor_property('shading_model',shading)
    if blend:m.set_editor_property('blend_mode',blend)
    m.set_editor_property('two_sided',two)
    if not blend:m.set_editor_property('used_with_nanite',True)
    if inst:m.set_editor_property('used_with_instanced_static_meshes',True)
    return m
UNLIT=unreal.MaterialShadingModel.MSM_UNLIT;ADD=unreal.BlendMode.BLEND_ADDITIVE
# the light itself: dust in a soft-edged volume
m=new('M_LT_Beam',UNLIT,ADD,True)
vc=ex(m,unreal.MaterialExpressionVertexColor);ap=ex(m,unreal.MaterialExpressionAppendVector);link(vc,ap,'A');link(vc,ap,'B','A')
c=custom(m,NOISE+'''float ring=step(1.5,U.x); float f=abs(dot(normalize(N),normalize(Cm-Wp)));
float soft=lerp(f*f*f*f,0.9,ring);
float3 q=Wp/float3(55,55,90)+float3(T*0.11,-T*0.07,-T*0.05); float d=k.f(q); float d2=k.f(Wp/float3(17,17,26)+float3(-T*0.09,T*0.13,-T*0.10)); float wisp=smoothstep(0.32,0.80,d)*(0.55+d2)*1.35+0.16;
float caus=lerp(1.0,0.65+0.9*pow(k.f(Wp/17.0+T*0.35),2.0),ring);
float nearL=saturate((length(Cm-Wp)-60)/260.0);
return V.rgb*V.a*soft*lerp(wisp,1.0,ring)*caus*nearL*lerp(G,G*1.5,ring);''',{'V':ap,'U':ex(m,unreal.MaterialExpressionTextureCoordinate),'N':ex(m,unreal.MaterialExpressionVertexNormalWS),'Wp':ex(m,W),'Cm':ex(m,unreal.MaterialExpressionCameraPositionWS),'T':ex(m,unreal.MaterialExpressionTime),'G':scalar(m,'Gain',.19)},3,'beam')
df=ex(m,unreal.MaterialExpressionDepthFade,fade_distance_default=45.0,opacity_default=1.0)
mu=ex(m,unreal.MaterialExpressionMultiply);link(c,mu,'A');link(df,mu,'B');out(m,mu,P.MP_EMISSIVE_COLOR);done(m)
def flat(name,col,inst=False,add=False,code=None,inp=None):
    m=new(name,UNLIT,ADD if add else None,add,inst)
    e=custom(m,code,inp(m),3) if code else vec(m,'C',col)
    out(m,e,P.MP_EMISSIVE_COLOR);done(m);return m
MI['lt_mote']=flat('MI_LT_Mote',(.9,.66,.4,1),inst=True,add=True)
MI['lt_sky']=flat('M_LT_Sky',(7,5.2,3,1))
MI['lt_glow']=flat('M_LT_Glow',(9,5,1.6,1))
MI['lt_flame']=flat('M_LT_Flame',None,code=NOISE+'float n=k.f(W/6.0-float3(0,0,T*4)); return lerp(float3(9,2.2,0.25),float3(14,9,3),saturate(n*1.6-0.3));',inp=lambda m:{'W':ex(m,W),'T':ex(m,unreal.MaterialExpressionTime)})
def lit(name,base,rough,metal=None,normal=None,inst=False):
    m=new(name,inst=inst)
    ins=lambda:{'W':ex(m,W),'N':ex(m,unreal.MaterialExpressionVertexNormalWS),'C':ex(m,unreal.MaterialExpressionVertexColor)}
    out(m,custom(m,NOISE+base,ins(),3),P.MP_BASE_COLOR);out(m,custom(m,NOISE+rough,ins(),1),P.MP_ROUGHNESS)
    if metal is not None:out(m,scalar(m,'Metal',metal),P.MP_METALLIC)
    if normal:out(m,custom(m,NOISE+normal,ins(),3),P.MP_NORMAL)
    done(m);return m
# old silvering: bright, foxed at random, a greasy smear where a thumb was
MI['lt_mirror']=lit('M_LT_Mirror','float fox=smoothstep(0.62,0.78,k.f(W/23.0))*smoothstep(0.45,0.7,k.f(W/70.0+4)); return lerp(float3(0.91,0.92,0.93),float3(0.22,0.14,0.07),fox);',
    'float fox=smoothstep(0.62,0.78,k.f(W/23.0)); float smear=smoothstep(0.55,0.75,k.f(W/float3(40,40,12)+9)); float dust=smoothstep(0.7,0.9,k.f(W/3.0))*0.3; return 0.025+fox*0.45+smear*0.14+dust;',metal=1.0)
MI['lt_leaf']=lit('M_LT_Leaf','float a=k.f(W/46.0),b=k.f(W/9.0),s=smoothstep(0.70,0.82,k.f(W/15.0+7)); float3 c=lerp(float3(0.035,0.12,0.018),float3(0.13,0.27,0.035),a)*(0.8+0.4*b); return lerp(c,float3(0.22,0.14,0.03),s*0.7);',
    'return 0.42+0.3*k.f(W/11.0);',normal='float a=k.n(W/6.0),b=k.n((W+float3(1.5,0,0))/6.0),c=k.n((W+float3(0,1.5,0))/6.0); return normalize(float3((a-b)*0.5,(a-c)*0.5,1));')
MI['lt_vein']=lit('M_LT_Vein','return lerp(float3(0.16,0.27,0.05),float3(0.28,0.36,0.09),k.f(W/13.0));','return 0.55+0.2*k.f(W/5.0);')
MI['lt_petal']=lit('M_LT_Petal','float a=k.f(W/21.0),s=k.f(W/float3(4,4,30)); return lerp(float3(0.75,0.28,0.01),float3(0.95,0.62,0.05),a)*(0.85+0.3*s);','return 0.45+0.25*k.f(W/7.0);')
lit('M_LT_Print','float a=k.f(W/14.0),b=k.f(W/3.0); return lerp(float3(0.052,0.024,0.012),float3(0.11,0.055,0.028),a*0.8+b*0.2);','return 0.62;')
# coloured glass and sweet-wrapper film: crinkled, lights from inside when the sun is in it
m=new('M_LT_Gem',blend=unreal.BlendMode.BLEND_TRANSLUCENT,two=True)
m.set_editor_property('translucency_lighting_mode',unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
tint=vec(m,'Tint',(1,.85,.6,1));L=scalar(m,'Lit',0);wp=ex(m,W);fr=ex(m,unreal.MaterialExpressionFresnel,exponent=3.0,base_reflect_fraction=.05)
out(m,custom(m,'return T*0.55;',{'T':tint},3),P.MP_BASE_COLOR)
out(m,custom(m,NOISE+'return T*(0.03+L*(0.9+1.6*pow(k.f(W/13.0),3.0))+F*0.12);',{'T':tint,'L':L,'W':wp,'F':fr},3),P.MP_EMISSIVE_COLOR)
out(m,custom(m,'return saturate(0.34+F*0.55+L*0.2);',{'F':fr,'L':L},1),P.MP_OPACITY)
out(m,scalar(m,'Rough',.07),P.MP_ROUGHNESS);out(m,scalar(m,'Spec',.9),P.MP_SPECULAR)
out(m,custom(m,NOISE+'float a=k.n(W/8.0),b=k.n((W+float3(2,2,0))/8.0),c=k.n((W+float3(0,0,2))/8.0); return normalize(float3((a-b)*0.7,(a-c)*0.7,1));',{'W':wp},3),P.MP_NORMAL);done(m);MI['gem']=m
def mi(name,parent,tex,sc):
    p=D+'/'+name;a=unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name,D,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(a,unreal.load_asset(parent))
    for k,v in tex.items():MEL.set_material_instance_texture_parameter_value(a,k,unreal.load_asset('/Game/Tex/T_'+v))
    for k,v in sc.items():MEL.set_material_instance_scalar_parameter_value(a,k,v)
    MEL.update_material_instance(a);EAL.save_loaded_asset(a);return a
MI['lt_paint']=mi('MI_LT_Paint','/Game/Mat/M_Surface',{'BC':'iron_paint_BC','Nm':'iron_paint_N','NmD':'iron_paint_N','ORM':'iron_paint_ORM','Ht':'iron_paint_H'},{'Tile':3,'Gain':.09,'Moss':0,'Relief':0,'Metal':0,'Dust':.5})
# meshes
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
STAMP=R+'Saved/UG/light_stamp.json';stamp=json.load(open(STAMP)) if os.path.exists(STAMP) else {}
bad=0
for a in json.load(open(R+'Art/Export/light/manifest.json')):
    n=a['name'];f=R+'Art/Export/light/%s.fbx'%n;dst=D+'/'+n;fresh=not EAL.does_asset_exist(dst) or stamp.get(n)!=os.path.getmtime(f)
    if fresh:
        o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
        d=o.static_mesh_import_data
        for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=False,one_convex_hull_per_ucx=True,vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():d.set_editor_property(k,v)
        t=unreal.AssetImportTask();t.filename=f;t.destination_path=D;t.destination_name=n;t.automated=True;t.replace_existing=True;t.save=False;t.options=o;AT.import_asset_tasks([t])
    m=unreal.load_asset(dst)
    if not m:unreal.log_error('no mesh '+n);bad+=1;continue
    slots=[str(s.material_slot_name).split('.')[0] for s in m.static_materials]
    for i,s in enumerate(slots):
        mt=MI.get(s) or (unreal.load_asset('/Game/Mat/MI_'+s) if EAL.does_asset_exist('/Game/Mat/MI_'+s) else None)
        if mt:m.set_material(i,mt)
        else:unreal.log_error('slot %s on %s'%(s,n));bad+=1
    solid=not any(s in('gem','lt_mote','lt_sky','lt_flame') for s in slots)
    if fresh:unreal.UGTools.prepare_mesh(m,solid,a['collision']=='complex')
    e=m.get_bounds().box_extent*2;w=[x*100 for x in a['size_m']]
    if max(e.x/w[0],e.y/w[1],e.z/w[2])>1.07 or min(e.x/w[0],e.y/w[1],e.z/w[2])<.93:unreal.log_error('size %s %s %s'%(n,e,w));bad+=1
    EAL.save_loaded_asset(m);stamp[n]=os.path.getmtime(f)
json.dump(stamp,open(STAMP,'w'));unreal.log('LIGHT IMPORT DONE bad=%d'%bad)
