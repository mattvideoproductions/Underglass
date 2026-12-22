# Material graph helpers and the world master materials.
def mat(path):
    d,n=path.rsplit('/',1)
    m=unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(n,d,unreal.Material,unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m);return m
def ex(m,c,**k):
    e=MEL.create_material_expression(m,c)
    for a,b in k.items():e.set_editor_property(a,b)
    return e
def link(a,b,n,o=''):
    if not MEL.connect_material_expressions(a,o,b,n):unreal.log_error('LINK %s'%n)
def scalar(m,n,v):return ex(m,unreal.MaterialExpressionScalarParameter,parameter_name=n,default_value=v)
def vec(m,n,v):return ex(m,unreal.MaterialExpressionVectorParameter,parameter_name=n,default_value=unreal.LinearColor(*v))
F=[None,unreal.CustomMaterialOutputType.CMOT_FLOAT1,unreal.CustomMaterialOutputType.CMOT_FLOAT2,unreal.CustomMaterialOutputType.CMOT_FLOAT3,unreal.CustomMaterialOutputType.CMOT_FLOAT4]
def custom(m,code,inp,n,desc=''):
    c=ex(m,unreal.MaterialExpressionCustom,code=code,output_type=F[n],description=desc);L=[]
    for k in inp:
        i=unreal.CustomInput();i.set_editor_property('input_name',k);L.append(i)
    c.set_editor_property('inputs',L)
    for k,e in inp.items():
        e,o=e if isinstance(e,tuple) else (e,'');link(e,c,k,o)
    return c
def texs(m,n,kind,uv=None,default=None):
    S=unreal.MaterialSamplerType
    d={'c':('/Engine/EngineResources/DefaultTexture',S.SAMPLERTYPE_COLOR),'n':('/Engine/EngineMaterials/DefaultNormal',S.SAMPLERTYPE_NORMAL),'m':('/Game/Tex/T_stone_ORM',S.SAMPLERTYPE_MASKS),'h':('/Game/Tex/T_stone_H',S.SAMPLERTYPE_ALPHA)}[kind]
    e=ex(m,unreal.MaterialExpressionTextureSampleParameter2D,parameter_name=n,texture=unreal.load_asset(default or d[0]),sampler_type=d[1],sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    if uv:link(uv,e,'UVs')
    return e
def out(m,e,p,o=''):
    if not MEL.connect_material_property(e,o,p):unreal.log_error('OUT %s'%p)
def done(m):
    MEL.recompile_material(m);EAL.save_loaded_asset(m)
NOISE='''struct Fn{ float h(float3 p){p=frac(p*0.3183099+0.1);p*=17.0;return frac(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n(float3 x){float3 i=floor(x),f=frac(x);f=f*f*(3-2*f);return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);}
float f(float3 p){return n(p)*0.5+n(p*2.03+7)*0.25+n(p*4.1+3)*0.15+n(p*8.3)*0.1;} }; Fn k;
'''
def mpc():
    p='/Game/Mat/MPC_World'
    if not EAL.does_asset_exist(p):AT.create_asset('MPC_World','/Game/Mat',unreal.MaterialParameterCollection,unreal.MaterialParameterCollectionFactoryNew())
    c=unreal.load_asset(p);V=[]
    have={str(v.get_editor_property('parameter_name')) for v in c.get_editor_property('vector_parameters')}
    need=['Jelly']+['Trail%d'%i for i in range(6)]+['Life','Sun','SunCol']
    if not all(n in have for n in need):
        for n in need:
            v=unreal.CollectionVectorParameter();v.set_editor_property('parameter_name',n);v.set_editor_property('default_value',unreal.LinearColor(0,0,-99999,0));V.append(v)
        c.set_editor_property('vector_parameters',V);EAL.save_loaded_asset(c)
    return c
def coll(m,c,n):return ex(m,unreal.MaterialExpressionCollectionParameter,collection=c,parameter_name=n)
def wettex():
    t=unreal.UGTools.wet_texture();EAL.save_loaded_asset(t,False);return t
def wetcol(m,wp):
    uvw=custom(m,'return (W-float3(-9900,-5800,-2900))/float3(19800,11600,6400);',{'W':wp},3,'wet field uvw')
    e=ex(m,unreal.MaterialExpressionTextureSampleParameterVolume,parameter_name='WetField',texture=wettex(),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR);link(uvw,e,'UVs');return e
# Beads of water standing on things that do not soak: returns xy slope and z coverage.
BEAD='''float2 h2(float2 p){p=float2(dot(p,float2(127.1,311.7)),dot(p,float2(269.5,183.3)));return frac(sin(p)*43758.5453);}
float3 bead(float2 u,float amt){float3 r=0;[unroll]for(int o=0;o<2;o++){float2 q=u*(o?2.7:1.0),i=floor(q);[unroll]for(int a=-1;a<=1;a++)[unroll]for(int b=-1;b<=1;b++){float2 g=i+float2(a,b),k=h2(g+o*37);float2 c=g+0.25+0.5*k;float R=(0.10+0.32*k.x*k.y)*smoothstep(k.y*0.8,k.y*0.8+0.25,amt);float2 d=q-c;float l=length(d);if(l<R){float e=l/R;r=float3(d/max(l,1e-4)*e*1.5,1);}}}return r;} }; Bd bd;
'''
BEAD='struct Bd{ '+BEAD
SEE='''float3 a=J.xyz-Cm; float L=length(a); a/=max(L,1); float3 r=W-Cm; float t=dot(r,a); float d=length(r-a*t); float R=max(J.w,40); float k=(1-smoothstep(L-R*1.7,L-R*1.3,t))*(1-smoothstep(R*1.55,R*1.85,d*lerp(1.35,1.0,saturate(t/L)))); k=max(k,1-smoothstep(L*0.18,L*0.42,length(r))); k*=step(L,3200); float n=frac(52.9829189*frac(dot(floor(SP)+5.588238*fmod(ResolvedView.StateFrameIndex,32),float2(0.06711056,0.00583715)))); return k<=n*0.985+0.01?1.0:0.0;'''
def masters():
    M=mpc();W=unreal.MaterialExpressionWorldPosition
    m=mat('/Game/Mat/M_Surface');wp=ex(m,W);uv0=ex(m,unreal.MaterialExpressionTextureCoordinate);vc=ex(m,unreal.MaterialExpressionVertexColor);nw=ex(m,unreal.MaterialExpressionVertexNormalWS);tl=scalar(m,'Tile',4);tm=ex(m,unreal.MaterialExpressionTime)
    for u in('used_with_nanite','used_with_instanced_static_meshes'):
        try:m.set_editor_property(u,True)
        except Exception as x:unreal.log_warning(str(x))
    uv=custom(m,'return U/T;',{'U':uv0,'T':tl},2);uvd=custom(m,'float2 q=U/T; return float2(q.x*0.8-q.y*0.6,q.x*0.6+q.y*0.8)*6.3+0.37;',{'U':uv0,'T':tl},2);mu=custom(m,'float3 a=abs(N); return (a.z>0.6?W.xy:(a.x>a.y?W.yz:W.xz))/300.0;',{'W':wp,'N':nw},2)
    b1=texs(m,'BC','c',uv);n1=texs(m,'Nm','n',uv);nd=texs(m,'NmD','n',uvd);o1=texs(m,'ORM','m',uv);h1=texs(m,'Ht','h',uv);mb=texs(m,'MossBC','c',mu,'/Game/Tex/T_moss_BC');mn=texs(m,'MossN','n',mu,'/Game/Tex/T_moss_N');mo=texs(m,'MossORM','m',mu,'/Game/Tex/T_moss_ORM')
    fix=ex(m,unreal.MaterialExpressionAppendVector);link(vc,fix,'A');link(vc,fix,'B','A');wf=wetcol(m,wp);metal=scalar(m,'Metal',0);H=(h1,'R')
    mk=custom(m,NOISE+'float n=k.f(W/170.0),n2=k.f(W/28.0); float up=saturate(N.z*0.7+0.35); float a=C.a*0.9+C.g*0.35*up; a*=Moss*lerp(0.75,1.35,L.x); return smoothstep(0.42,0.62,a*(0.45+1.05*n)+0.22*(n2-0.5)+0.10*(O-0.5));',{'W':wp,'N':nw,'C':fix,'Moss':scalar(m,'Moss',.5),'L':coll(m,M,'Life'),'O':(o1,'G')},1,'moss mask')
    # x damp, y standing water, z dust film, w beads
    wt=custom(m,NOISE+'''float up=saturate(N.z); float side=1-abs(N.z); float w=F.r+Base*0.55*smoothstep(0.42,0.7,k.f(W/300.0+3))*saturate(C.g+0.3);
float br=k.f(W/37.0)-0.5, st=k.f(float3(W.xy/11.0,W.z/160.0))-0.5; float e=w+w*(1-w)*2.2*lerp(br,st,side); float damp=smoothstep(0.05,0.42,e);
float pool=smoothstep(0.0,0.10,(e-0.38)*1.7-(Ht-0.12)*0.95)*smoothstep(0.75,0.95,N.z)*step(0.02,w);
float dust=smoothstep(0.45,0.95,N.z)*smoothstep(0.30,0.62,k.f(W/140.0+9)+0.25*(1-Ht))*(1-smoothstep(0.15,0.7,F.g+br*0.35))*(1-damp)*Dust; return float4(damp,pool,dust,w);''',{'W':wp,'N':nw,'F':(wf,'RGB'),'C':fix,'Ht':H,'Base':scalar(m,'Wet',.25),'Dust':scalar(m,'Dust',.6)},4,'water and dust')
    out(m,custom(m,NOISE+'''float mac=k.f(W/420.0),mid=k.f(W/75.0); float3 c=B*(0.78+0.40*mac)*(0.90+0.20*C.b)*(0.90+0.20*mid); c=lerp(c,c*float3(1.06,1.0,0.93),C.b);
float wear=C.r*smoothstep(0.35,0.75,k.f(W/22.0)+C.r*0.35); c=lerp(c,Metal>0.5?c*1.25:lerp(c*1.35,dot(c,0.33).xxx*1.4,0.35),wear*0.65);
float dirt=saturate(C.g*(0.55+0.7*k.f(W/60.0))); c=lerp(c,c*float3(0.36,0.30,0.22),dirt*0.85); c=lerp(c,float3(0.34,0.29,0.22),Wt.z*0.55);
float por=(1-Metal)*saturate(Por); float3 dk=pow(max(c,1e-4),1.0+0.55*por)*lerp(1.0,0.62,por); c=lerp(c,dk,Wt.x); c*=(1-0.22*Wt.y)*Gain; return lerp(c,MB*(0.75+0.5*k.f(W/90.0))*lerp(1,0.6,Wt.x),Mk*(1-Wt.y*0.6));''',{'W':wp,'B':b1,'C':fix,'MB':mb,'Mk':mk,'Metal':metal,'Wt':wt,'Por':scalar(m,'Porous',1),'Gain':scalar(m,'Gain',1)},3,'colour'),P.MP_BASE_COLOR)
    bd=custom(m,BEAD+'return bd.bead(U*Sc,saturate(Wt.w*1.5)*(1-Por))*(1-Wt.y);',{'U':uv0,'Wt':wt,'Por':scalar(m,'Porous',1),'Sc':scalar(m,'BeadScale',7)},3,'beads')
    cp=ex(m,unreal.MaterialExpressionPixelDepth)
    out(m,custom(m,NOISE+'''float f=saturate(1-D/1400.0)*0.7; float3 n=normalize(float3(A.xy+Dn.xy*f,A.z)); n=normalize(lerp(n,B,M)); n=normalize(lerp(n,float3(0,0,1),Wt.z*0.45));
float a=k.n(float3(W.xy/16.0,T*0.7)),b=k.n(float3(W.xy/16.0+float2(0.35,0),T*0.7)),c=k.n(float3(W.xy/16.0+float2(0,0.35),T*0.7)); n=normalize(lerp(n,normalize(float3((a-b)*0.16,(a-c)*0.16,1)),Wt.y*0.96)); n.xy+=Bd.xy*0.75*Bd.z; return normalize(n);''',{'A':n1,'Dn':nd,'B':mn,'M':mk,'Wt':wt,'W':wp,'T':tm,'D':cp,'Bd':bd},3,'normal'),P.MP_NORMAL)
    out(m,custom(m,NOISE+'float r=O.g; r=lerp(r,0.85,C.g*0.5); r+=(k.f(W/130.0)-0.5)*0.22+(k.f(W/9.0)-0.5)*0.08; r=lerp(r,0.95,Wt.z*0.7); r=lerp(r,MO.g,M); r=lerp(r,max(0.12,r*0.42),Wt.x); r=lerp(r,0.035,max(Wt.y,Bd.z)); return clamp(r,0.03,1);',{'O':o1,'MO':mo,'M':mk,'C':fix,'W':wp,'Wt':wt,'Bd':bd},1),P.MP_ROUGHNESS)
    out(m,custom(m,'return O.b*(1-M)*(1-saturate(C.g*0.8))*(1-Wt.z*0.6)*(1-Wt.y);',{'O':o1,'M':mk,'C':fix,'Wt':wt},1),P.MP_METALLIC)
    out(m,custom(m,'return lerp(1,lerp(O.r,MO.r,M),0.6)*(1-0.35*C.g);',{'O':o1,'MO':mo,'M':mk,'C':fix},1),P.MP_AMBIENT_OCCLUSION)
    # real relief on every Nanite surface; fades to nothing on modelled edges so seams stay shut; moss and water raise it
    ds=custom(m,'float h=(H-0.5)*Rel; h=lerp(h,(MO.r-0.35)*7.0,M); h=lerp(h,max(h,(0.12-0.5)*Rel),Wt.y); return saturate(0.5+h*(1-saturate(C.r*1.6))/20.0);',{'H':H,'Rel':scalar(m,'Relief',2),'MO':mo,'M':mk,'C':fix,'Wt':wt},1,'relief')
    if not unreal.UGTools.displace(m,ds,20.0,0.5):unreal.log_error('no displacement')
    done(m)
    # the same surface with a soft opening between lens and jelly; the game swaps it onto whatever stands in the way
    cp_='/Game/Mat/M_SurfaceCut'
    if EAL.does_asset_exist(cp_):EAL.delete_asset(cp_)
    m=EAL.duplicate_asset('/Game/Mat/M_Surface',cp_);m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED);m.set_editor_property('opacity_mask_clip_value',.5)
    try:
        sr=ex(m,unreal.MaterialExpressionShadowReplace)
    except Exception as x:sr=None;unreal.log_warning(str(x))
    mk_=custom(m,SEE,{'W':ex(m,W),'Cm':ex(m,unreal.MaterialExpressionCameraPositionWS),'J':coll(m,M,'Jelly'),'SP':custom(m,'return Parameters.SvPosition.xy;',{},2)},1,'see through')
    if sr:link(mk_,sr,'Default');link(ex(m,unreal.MaterialExpressionConstant,r=1.0),sr,'Shadow');out(m,sr,P.MP_OPACITY_MASK)
    else:out(m,mk_,P.MP_OPACITY_MASK)
    done(m);unreal.log('CUT DONE')
    # living leaves
    m=mat('/Game/Mat/M_Flora');m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE);m.set_editor_property('two_sided',True)
    for u in('used_with_nanite','used_with_instanced_static_meshes'):
        try:m.set_editor_property(u,True)
        except Exception as x:unreal.log_warning(str(x))
    vc=ex(m,unreal.MaterialExpressionVertexColor);fix=ex(m,unreal.MaterialExpressionAppendVector);link(vc,fix,'A');link(vc,fix,'B','A')
    b=texs(m,'BC','c');n=texs(m,'Nm','n');o=texs(m,'ORM','m');t=texs(m,'Tr','c')
    out(m,custom(m,'float3 c=B*(0.86+0.28*C.b); float g=dot(c,0.33); c=lerp(c,lerp(g.xxx*float3(1.5,1.1,0.55),c,0.45),saturate(C.a*lerp(1.35,0.55,L.x))); return c*(1-0.35*C.g)*Tone;',{'Tone':scalar(m,'Tone',1.0),'B':b,'C':fix,'L':coll(m,M,'Life')},3),P.MP_BASE_COLOR)
    wpf=ex(m,W);wf=wetcol(m,wpf);bd=custom(m,BEAD+'return bd.bead(U*9.0,saturate(F.r*1.6+Dew*(0.35+0.65*C.b)));',{'U':ex(m,unreal.MaterialExpressionTextureCoordinate),'F':(wf,'RGB'),'C':fix,'Dew':scalar(m,'Dew',.22)},3,'beads')
    out(m,custom(m,'float3 n=N; n.xy+=Bd.xy*0.8*Bd.z; return normalize(n);',{'N':n,'Bd':bd},3),P.MP_NORMAL);out(m,custom(m,'return lerp(lerp(R,R*0.45,saturate(F.r*2.0)),0.03,Bd.z);',{'R':(o,'G'),'F':(wf,'RGB'),'Bd':bd},1),P.MP_ROUGHNESS)
    out(m,o,P.MP_AMBIENT_OCCLUSION,'R')
    gl=ex(m,unreal.MaterialExpressionScalarParameter,parameter_name='Glow',use_custom_primitive_data=True,primitive_data_index=4)
    out(m,custom(m,'return T*G*float3(0.35,2.6,1.5)*(1-0.7*C.r);',{'T':t,'G':gl,'C':fix},3),P.MP_EMISSIVE_COLOR)
    out(m,custom(m,'return T*lerp(1.0,0.35,C.r)*(1-0.6*C.a)*S;',{'T':t,'C':fix,'S':scalar(m,'Trans',1)},3),P.MP_SUBSURFACE_COLOR)
    inp={'W':ex(m,W,world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),'U1':ex(m,unreal.MaterialExpressionTextureCoordinate,coordinate_index=1),'T':ex(m,unreal.MaterialExpressionTime),'J':None,'Bx':ex(m,unreal.MaterialExpressionScalarParameter,parameter_name='BendX',use_custom_primitive_data=True,primitive_data_index=0),'By':ex(m,unreal.MaterialExpressionScalarParameter,parameter_name='BendY',use_custom_primitive_data=True,primitive_data_index=1),'Bz':ex(m,unreal.MaterialExpressionScalarParameter,parameter_name='BendZ',use_custom_primitive_data=True,primitive_data_index=2),'Wind':scalar(m,'Wind',1.0)}
    ap=lambda e:e  # a collection vector already arrives as float4
    inp['Pu']=scalar(m,'Push',1.0) if 'scalar' in globals() else ex(m,unreal.MaterialExpressionScalarParameter,parameter_name='Push',default_value=1.0)
    inp['J']=ap(coll(m,M,'Jelly'));inp['Root']=ex(m,unreal.MaterialExpressionScalarParameter,parameter_name='Root',use_custom_primitive_data=True,primitive_data_index=3);inp['Sq']=ex(m,unreal.MaterialExpressionScalarParameter,parameter_name='Squash',use_custom_primitive_data=True,primitive_data_index=5);inp['Ob']=ex(m,unreal.MaterialExpressionObjectPositionWS)
    for i in range(6):inp['P%d'%i]=ap(coll(m,M,'Trail%d'%i))
    w=custom(m,'''float s=saturate(U1.x); float ph=U1.y*6.283; float3 o=0;
float gust=0.5+0.5*sin(T*0.37+W.x*0.0011+W.y*0.0007); o+=Wind*pow(s,1.7)*(1.2+3.5*gust)*float3(sin(T*1.3+ph+W.y*0.004),cos(T*1.1+ph*1.7+W.x*0.004),0.5*sin(T*1.9+ph));
float4 Q[7]={J,P0,P1,P2,P3,P4,P5}; float3 push=0;
[unroll] for(int i=0;i<7;i++){ float R=abs(Q[i].w); float3 d=W-Q[i].xyz; float l=length(d*float3(1,1,0.8)); float k=saturate(1.0-(l-R*0.55)/(R*1.15+1.0)); k=k*k*(3-2*k)*sign(Q[i].w); float3 dir=normalize(float3(d.xy,min(d.z,0.0)*0.6-R*0.25)+0.001); push+=dir*k*R*0.95; }
o+=push*smoothstep(0.02,0.55,s)*Pu;
float3 B=float3(Bx,By,Bz); o+=B*pow(s,1.6); o.z+=Root*(1-pow(s,1.25)); o.xy+=(W.xy-Ob.xy)*Sq*0.55*smoothstep(0.35,1.0,s); return o;''',inp,3,'bend')
    out(m,w,P.MP_WORLD_POSITION_OFFSET)
    m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED);m.set_editor_property('opacity_mask_clip_value',.5)
    out(m,custom(m,SEE,{'W':ex(m,W),'Cm':ex(m,unreal.MaterialExpressionCameraPositionWS),'J':coll(m,M,'Jelly'),'SP':custom(m,'return Parameters.SvPosition.xy;',{},2)},1,'see through'),P.MP_OPACITY_MASK);done(m)
    # old glass
    m=mat('/Game/Mat/M_Glass');[m.set_editor_property(u,True) for u in('used_with_instanced_static_meshes',)];m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT);m.set_editor_property('translucency_lighting_mode',unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING);m.set_editor_property('two_sided',True)
    wp=ex(m,W);vc=ex(m,unreal.MaterialExpressionVertexColor);fr=ex(m,unreal.MaterialExpressionFresnel,exponent=4.0,base_reflect_fraction=.04)
    fix=ex(m,unreal.MaterialExpressionAppendVector);link(vc,fix,'A');link(vc,fix,'B','A')
    d=custom(m,NOISE+"""float a=k.f(W/float3(130,130,260)),b=k.f(W/17.0),s=k.f(float3(W.xy/9.0,W.z/260.0)); float edge=saturate(C.g*1.6+C.a); float film=smoothstep(0.40,0.72,a)*0.30+0.05; float specks=smoothstep(0.62,0.80,b)*0.22; float run=smoothstep(0.55,0.75,s)*0.16; float alg=edge*smoothstep(0.35,0.7,k.f(W/45.0)+edge*0.3); return float4(saturate(film+specks+run)*D,alg*D,b,1);""",{'W':wp,'C':fix,'D':scalar(m,'Dirt',.8)},4)
    out(m,custom(m,'return lerp(float3(0.34,0.31,0.24),float3(0.05,0.09,0.02),saturate(D.y*1.4))*saturate(D.x+D.y+0.03);',{'D':d},3),P.MP_BASE_COLOR);out(m,custom(m,'return saturate(0.045+D.x*0.75+D.y*0.8+F*0.55*Rim);',{'D':d,'F':fr,'Rim':scalar(m,'Rim',1)},1),P.MP_OPACITY);out(m,custom(m,'return saturate(0.04+D.x*0.7+D.y*0.8);',{'D':d},1),P.MP_ROUGHNESS);out(m,scalar(m,'Spec',.5),P.MP_SPECULAR)
    out(m,custom(m,'float3 V=normalize(W-Cm); float f=saturate(dot(V,L.xyz)); return F*Rim*float3(0.42,0.56,0.52)*0.55+(D.x*0.9+0.03)*(1-D.y)*(C.xyz*(0.035*pow(f,2.0)+0.30*pow(f,14.0))+float3(0.20,0.27,0.34)*0.8);',{'W':wp,'Cm':ex(m,unreal.MaterialExpressionCameraPositionWS),'L':coll(m,mpc(),'Sun'),'C':coll(m,mpc(),'SunCol'),'D':d,'F':fr,'Rim':scalar(m,'Glint',0)},3),P.MP_EMISSIVE_COLOR)
    out(m,custom(m,NOISE+'float a=k.n(W/90.0),b=k.n((W+float3(4,4,0))/90.0),c=k.n((W+float3(0,0,4))/90.0); float2 w=float2(a-b,a-c)*0.55; return normalize(float3(w,1));',{'W':wp},3),P.MP_NORMAL);done(m)
