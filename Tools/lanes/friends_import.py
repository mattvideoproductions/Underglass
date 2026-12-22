# Friends lane: fur, shell, wing, blur and nectar masters, then the bee, crumb and island meshes into /Game/Lanes/friends.
import unreal,os,json
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();P=unreal.MaterialProperty
exec(open(R+'Tools/ue_matlib.py').read())
D='/Game/Lanes/friends'
def vcol(m):
    v=ex(m,unreal.MaterialExpressionVertexColor);a=ex(m,unreal.MaterialExpressionAppendVector);link(v,a,'A');link(v,a,'B','A');return a
def wp(m):return ex(m,unreal.MaterialExpressionWorldPosition)
def uv(m):return ex(m,unreal.MaterialExpressionTextureCoordinate)
# dither the parts that stand between the lens and the jelly, as the leaves do
SEE='''float3 a=J.xyz-Cm; float L=length(a); a/=max(L,1); float3 r=W-Cm; float t=dot(r,a); float d=length(r-a*t); float Rr=max(J.w,40); float k=(1-smoothstep(L-Rr*2.2,L-Rr*1.1,t))*(1-smoothstep(Rr*0.9,Rr*2.0,d*1.4)); k*=step(L,1400);
float nz=frac(52.9829189*frac(dot(floor(SP)+5.588238*fmod(ResolvedView.StateFrameIndex,32),float2(0.06711056,0.00583715)))); '''
def see(m,extra,inputs):
    i={'W':wp(m),'Cm':ex(m,unreal.MaterialExpressionCameraPositionWS),'J':coll(m,mpc(),'Jelly'),'SP':custom(m,'return Parameters.SvPosition.xy;',{},2)};i.update(inputs)
    out(m,custom(m,SEE+extra,i,1,'see through'),P.MP_OPACITY_MASK)
def masked(m):
    m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED);m.set_editor_property('opacity_mask_clip_value',.5)
    try:m.set_editor_property('used_with_instanced_static_meshes',True)
    except Exception as e:unreal.log_warning(str(e))
# ---- fur: two sided hair that lets the low sun through, root dark, tips light and broken
m=mat(D+'/M_Fur');masked(m);m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE);m.set_editor_property('two_sided',True);m.set_editor_property('tangent_space_normal',True)
c=vcol(m);u=uv(m);wet=scalar(m,'Wet',0);fr=scalar(m,'Frost',0)
base=custom(m,'float t=U.y; float3 c=C.rgb*(0.72+0.56*frac(U.x*7.31))*lerp(0.42,1.18,smoothstep(0.0,0.85,t)); c=lerp(c,c*0.42,We); return lerp(c,float3(0.55,0.68,0.78),Fr*(0.25+0.6*t));',{'C':c,'U':u,'We':wet,'Fr':fr},3,'fur colour')
out(m,base,P.MP_BASE_COLOR)
out(m,custom(m,'return B*lerp(0.35,1.25,U.y)*(1-0.7*We);',{'B':base,'U':u,'We':wet},3),P.MP_SUBSURFACE_COLOR)
out(m,custom(m,'return lerp(0.68,0.22,We)+frac(U.x*13.7)*0.12;',{'We':wet,'U':u},1),P.MP_ROUGHNESS)
out(m,custom(m,'return lerp(0.22,0.6,We);',{'We':wet},1),P.MP_SPECULAR)
out(m,custom(m,'return float3(0,0,Parameters.TwoSidedSign);',{},3,'keep the body normal on both faces'),P.MP_NORMAL)
see(m,'float keep=U.y<0.62?1.0:saturate((1.0-U.y)/0.38+0.15); return (k*0.93<nz && keep>frac(nz*1.618+U.x*5.0))?1.0:0.0;',{'U':uv(m)});done(m)
# ---- shell: chitin, pollen, crumb. colour and roughness come from the vertices, grain from the surface itself
m=mat(D+'/M_Shell');masked(m)
c=vcol(m);u=uv(m);wet=scalar(m,'Wet',0);fr=scalar(m,'Frost',0);bump=scalar(m,'Bump',1);grain=scalar(m,'Grain',38)
G=NOISE+'float3 p=float3(U*Gr,3.7); '
out(m,custom(m,G+'float n=k.f(p),n2=k.n(p*3.1); float3 c=C.rgb*(0.70+0.62*n)*(0.88+0.24*n2); c=lerp(c,c*0.5,We*C.a); return lerp(c,float3(0.5,0.64,0.75),Fr*smoothstep(0.35,0.75,n2)*0.8);',{'U':u,'C':c,'We':wet,'Fr':fr,'Gr':grain},3),P.MP_BASE_COLOR)
out(m,custom(m,G+'float r=C.a+(k.f(p*1.7+9)-0.5)*0.28; r=lerp(r,0.07,We); return clamp(lerp(r,0.5,Fr*0.5),0.04,1);',{'U':u,'C':c,'We':wet,'Fr':fr,'Gr':grain},1),P.MP_ROUGHNESS)
out(m,custom(m,G+'float e=0.35; float h=k.f(p*1.6),hx=k.f(p*1.6+float3(e,0,0)),hy=k.f(p*1.6+float3(0,e,0)); return normalize(float3((h-hx)*Bm*2.2,(h-hy)*Bm*2.2,1));',{'U':u,'Bm':bump,'Gr':grain},3),P.MP_NORMAL)
out(m,scalar(m,'Spec',.5),P.MP_SPECULAR)
see(m,'return k*0.93<nz?1.0:0.0;',{});done(m)
# ---- wing: a thin smoky membrane with dark veins and a little oil colour at glancing angles
def trans(name,two=True):
    m=mat(D+'/'+name);m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT);m.set_editor_property('two_sided',two)
    m.set_editor_property('translucency_lighting_mode',unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING);return m
# u root to tip, v leading to trailing edge
WING='''float2 q=U; float wob=sin(q.x*23.0)*0.006; float v=q.y+wob;
float d=9; 
d=min(d,abs(v-0.045)-0.028*(1-q.x*0.6));
d=min(d,q.x<0.72?abs(v-(0.20+0.02*sin(q.x*9))) -0.012:9);
d=min(d,q.x<0.80?abs(v-(0.30+q.x*q.x*0.16))-0.010:9);
d=min(d,(q.x>0.10&&q.x<0.86)?abs(v-(0.34+(q.x-0.1)*0.58))-0.008:9);
d=min(d,(q.x>0.14&&q.x<0.55)?abs(v-(0.40+(q.x-0.14)*1.25))-0.007:9);
d=min(d,(q.x>0.45&&v<0.62)?abs(q.x-(0.50+v*0.22))-0.006:9);
d=min(d,(q.x>0.55&&v<0.55&&v>0.2)?abs(q.x-(0.66+v*0.16))-0.005:9);
d=min(d,(q.x>0.28&&v>0.28&&v<0.66)?abs(q.x-(0.30+(v-0.3)*0.45))-0.006:9);
float vein=1-smoothstep(0.0,0.006,d); float edge=smoothstep(0.0,0.05,min(min(v,1-v),min(q.x+0.04,1-q.x))); '''
m=trans('M_Wing');u=uv(m);op=scalar(m,'Fade',1)
fres=ex(m,unreal.MaterialExpressionFresnel,exponent=2.5,base_reflect_fraction=.05)
out(m,custom(m,WING+'return lerp(float3(0.22,0.15,0.09),float3(0.035,0.018,0.008),vein);',{'U':u},3),P.MP_BASE_COLOR)
out(m,custom(m,WING+'return saturate(lerp(0.17+0.22*F+0.18*(1-q.x),0.93,vein))*lerp(0.65,1.0,edge)*Fd;',{'U':u,'F':fres,'Fd':op},1),P.MP_OPACITY)
out(m,custom(m,WING+'float t=q.x*3.0+v*5.0+F*4.0; return lerp(float3(0.5,0.5,0.5),0.5+0.5*cos(6.283*(t+float3(0,0.33,0.67))),0.3)*F*F*0.10*(1-vein)*Fd*C.rgb*0.12;',{'U':u,'F':fres,'Fd':op,'C':coll(m,mpc(),'SunCol')},3),P.MP_EMISSIVE_COLOR)
out(m,scalar(m,'Rough',.16),P.MP_ROUGHNESS);done(m)
m=trans('M_Blur');u=uv(m);op=scalar(m,'Fade',.3)
out(m,custom(m,'return float3(0.20,0.15,0.10);',{},3),P.MP_BASE_COLOR)
out(m,custom(m,'float r=U.x,a=U.y; float s=sin(a*17.0+r*9.0)*0.5+0.5; return Fd*smoothstep(0.0,0.35,r)*(1-smoothstep(0.75,1.0,r))*smoothstep(0.0,0.18,min(a,1-a))*(0.55+0.45*s+0.9*pow(abs(a-0.5)*2,6));',{'U':u,'Fd':op},1),P.MP_OPACITY)
out(m,scalar(m,'Rough',.3),P.MP_ROUGHNESS);done(m)
m=trans('M_Nectar',False);c=vec(m,'Tint',(.55,.72,.85,1));f=ex(m,unreal.MaterialExpressionFresnel,exponent=3.0,base_reflect_fraction=.06)
out(m,custom(m,'return C.rgb*0.5;',{'C':c},3),P.MP_BASE_COLOR)
out(m,custom(m,'return saturate(0.22+F*0.75);',{'F':f},1),P.MP_OPACITY)
out(m,custom(m,'float3 V=normalize(Cm-W); float3 n=normalize(N); float3 h=normalize(V+S.xyz); float caust=pow(saturate(dot(-n,S.xyz)),3.0); return SC.rgb*(C.rgb*caust*0.09+pow(saturate(dot(n,h)),300.0)*0.9);',{'C':c,'W':wp(m),'Cm':ex(m,unreal.MaterialExpressionCameraPositionWS),'N':ex(m,unreal.MaterialExpressionPixelNormalWS),'S':coll(m,mpc(),'Sun'),'SC':coll(m,mpc(),'SunCol')},3),P.MP_EMISSIVE_COLOR)
out(m,scalar(m,'Rough',.02),P.MP_ROUGHNESS);done(m)
# ---- meshes
M={k:unreal.load_asset(D+'/M_'+v) for k,v in dict(fur='Fur',shell='Shell',wing='Wing',blur='Blur',drop='Nectar').items()}
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0');bad=0
for a in json.load(open(R+'Art/Export/friends/manifest.json')):
    f=R+'Art/Export/friends/%s.fbx'%a['name'];o=unreal.FbxImportUI();o.import_mesh=True;o.import_as_skeletal=False;o.import_materials=False;o.import_textures=False;o.import_animations=False;o.mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH
    d=o.static_mesh_import_data
    for k,v in dict(combine_meshes=True,generate_lightmap_u_vs=False,auto_generate_collision=a['collision']=='convex',vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False,remove_degenerates=False,import_uniform_scale=100.0).items():
        try:d.set_editor_property(k,v)
        except Exception as x:unreal.log_warning('%s %s'%(k,x))
    t=unreal.AssetImportTask();t.filename=f;t.destination_path=D;t.destination_name=a['name'];t.automated=True;t.replace_existing=True;t.save=False;t.options=o;AT.import_asset_tasks([t])
    s=unreal.load_asset(D+'/'+a['name'])
    if not s:unreal.log_error('no mesh '+a['name']);bad+=1;continue
    for i,sl in enumerate(s.static_materials):
        k=str(sl.material_slot_name).split('.')[0]
        if k in M:s.set_material(i,M[k])
        else:unreal.log_error('slot %s on %s'%(k,a['name']));bad+=1
    e=s.get_bounds().box_extent*2;w=[x*100 for x in a['size_m']]
    if max(w)>0 and abs(max(e.x,e.y,e.z)/max(w)-1)>.06:unreal.log_error('size %s %.1f %s'%(a['name'],max(e.x,e.y,e.z),w));bad+=1
    EAL.save_loaded_asset(s)
unreal.log('FRIENDS IMPORT DONE bad=%d'%bad)
