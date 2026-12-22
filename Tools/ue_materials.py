# Builds the jelly materials from Shaders/*.hlsl. Safe to rerun.
import unreal
R=__import__('os').environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools()
def mat(path):
    d,n=path.rsplit('/',1)
    m=unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(n,d,unreal.Material,unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m);return m
def ex(m,c,**k):
    e=MEL.create_material_expression(m,c)
    for a,b in k.items():e.set_editor_property(a,b)
    return e
P=unreal.MaterialProperty
def scalar(m,n,v):return ex(m,unreal.MaterialExpressionScalarParameter,parameter_name=n,default_value=v)
def vec(m,n,v):return ex(m,unreal.MaterialExpressionVectorParameter,parameter_name=n,default_value=unreal.LinearColor(*v))
def custom(m,code,inputs,out,desc):
    c=ex(m,unreal.MaterialExpressionCustom,code=code,output_type=out,description=desc)
    L=[]
    for n in inputs:
        i=unreal.CustomInput();i.set_editor_property('input_name',n);L.append(i)
    c.set_editor_property('inputs',L)
    for n,(e,o) in inputs.items():
        if not MEL.connect_material_expressions(e,o,c,n):unreal.log_error('LINK FAIL '+n)
    return c
F3=unreal.CustomMaterialOutputType.CMOT_FLOAT3;F1=unreal.CustomMaterialOutputType.CMOT_FLOAT1
def jelly():
    m=mat('/Game/Jelly/M_Jelly')
    for a,b in dict(blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT,translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING,two_sided=False,screen_space_reflections=True,allow_front_layer_translucency=True,output_translucent_velocity=False,tangent_space_normal=False).items():
        try:m.set_editor_property(a,b)
        except Exception as x:unreal.log_warning('prop %s: %s'%(a,x))
    V=(0,0,0,0)
    rgb=lambda n,v:vec(m,n,v)
    wp=ex(m,unreal.MaterialExpressionWorldPosition,world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
    n=ex(m,unreal.MaterialExpressionVertexNormalWS);pp=ex(m,unreal.MaterialExpressionPixelDepth);t=ex(m,unreal.MaterialExpressionTime)
    sp=custom(m,'return Parameters.SvPosition.xy;',{},unreal.CustomMaterialOutputType.CMOT_FLOAT2,'pixel')
    ft=ex(m,unreal.MaterialExpressionTextureObjectParameter,parameter_name='Field',texture=unreal.load_asset('/Engine/EngineResources/DefaultVolumeTexture'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    dt=ex(m,unreal.MaterialExpressionTextureObjectParameter,parameter_name='Data',texture=unreal.load_asset('/Engine/EngineResources/Black'),sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    sc=ex(m,unreal.MaterialExpressionSceneColor);sd=ex(m,unreal.MaterialExpressionSceneDepth)
    # fine surface life: pores, faint ripples and a few dust flecks, in body space (vertex colour holds rest direction)
    vc=ex(m,unreal.MaterialExpressionVertexColor)
    nn=custom(m,'''float3 r=normalize(C.xyz*2-1); float3 q=r*9.0; float3 g=0; float a=0.5;
[unroll] for(int i=0;i<4;i++){ g+=a*float3(cos(q.y*1.3+q.z*0.7+i),cos(q.z*1.1+q.x*0.9+i*2.1),cos(q.x*1.2+q.y*0.8+i*4.2)); q=q.yzx*2.13+1.7; a*=0.5; }
return normalize(N+(g-N*dot(g,N))*Amt);''',{'C':(vc,''),'N':(n,''),'Amt':(scalar(m,'Ripple',0.022),'')},F3,'micro normal')
    inp={'CP':(wp,''),'N':(nn,''),'SP':(sp,''),'Time':(t,''),'Field':(ft,''),'Data':(dt,''),'FieldN':(scalar(m,'FieldN',36),''),'SCol':(sc,''),'SDep':(sd,''),'Scat':(scalar(m,'Scat',.0019),'')}
    for k,v in {'Center':V,'FieldMin':(-56,-56,-56,3.2),'FieldCell':(3.2,3.2,3.2,0),'SunDir':(0,.5,.8,0),'SunColor':(8,7,5.5,0),'Amb':(1.4,1.6,1.7,0),'AmbLow':(.45,.42,.34,0),'Sigma':(.0205,.0033,.0265,0),'Essence':V}.items():inp[k]=(vec(m,k,v),'RGBA' if False else '')
    src=open(R+'Shaders/Jelly.hlsl').read()
    for k in ['Center','FieldMin']:
        e=inp.pop(k)[0];mk=ex(m,unreal.MaterialExpressionAppendVector);MEL.connect_material_expressions(e,'',mk,'A');MEL.connect_material_expressions(e,'A',mk,'B');inp[k]=(mk,'')
    c=custom(m,src,inp,F3,'jelly')
    MEL.connect_material_property(c,'',P.MP_EMISSIVE_COLOR);MEL.connect_material_property(nn,'',P.MP_NORMAL)
    MEL.connect_material_property(vec(m,'Base',(.004,.010,.002,1)),'',P.MP_BASE_COLOR);MEL.connect_material_property(scalar(m,'Rough',.055),'',P.MP_ROUGHNESS);MEL.connect_material_property(scalar(m,'Spec',.42),'',P.MP_SPECULAR);MEL.connect_material_property(scalar(m,'Op',1),'',P.MP_OPACITY)
    MEL.recompile_material(m);EAL.save_loaded_asset(m)
def shade():
    m=mat('/Game/Jelly/M_JellyShade');m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED)
    k=custom(m,'float2 p=Parameters.SvPosition.xy; return frac(52.9829189*frac(dot(p,float2(0.06711056,0.00583715))))<D?1:0;',{'D':(scalar(m,'Density',.62),'')},F1,'dither')
    MEL.connect_material_property(k,'',P.MP_OPACITY_MASK);MEL.recompile_material(m);EAL.save_loaded_asset(m)
def arc():
    m=mat('/Game/Jelly/M_Arc');m.set_editor_property('used_with_instanced_static_meshes',True);m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_UNLIT)
    MEL.connect_material_property(vec(m,'C',(3,7,2.2,1)),'',P.MP_EMISSIVE_COLOR);MEL.recompile_material(m);EAL.save_loaded_asset(m)
def caustic():
    m=mat('/Game/Jelly/M_Caustic');m.set_editor_property('material_domain',unreal.MaterialDomain.MD_DEFERRED_DECAL);m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT)
    app=lambda e:(lambda k:(MEL.connect_material_expressions(e,'',k,'A'),MEL.connect_material_expressions(e,'A',k,'B'),k)[2])(ex(m,unreal.MaterialExpressionAppendVector))
    w=ex(m,unreal.MaterialExpressionWorldPosition);t=ex(m,unreal.MaterialExpressionTime)
    c=custom(m,"""float3 d=W-C.xyz; float a=dot(d,-S.xyz); float3 q=d+S.xyz*a; float R=C.w; float r=length(q)/R; // ball lens: light narrows to a focus 1.9 radii behind the centre
float3 u=normalize(cross(S.xyz,float3(0.01,0.02,1))),v=cross(S.xyz,u); float2 p=float2(dot(q,u),dot(q,v))/R; float ang=atan2(p.y,p.x);
float wob=0.06*sin(ang*3+T*1.3)+0.04*sin(ang*5-T*1.9)+0.03*sin(ang*8+T*2.3);
float f=max(abs(1-a/(R*1.9)),0.36)*(0.80+0.2*Flat)*(1+wob); float core=exp(-pow(r/(f*0.80),1.7)); float ringl=exp(-pow((r-f*0.86)/0.16,2))*0.35; 
float web=0.75+0.5*pow(abs(sin(p.x*7+1.5*sin(p.y*5+T)))*abs(sin(p.y*6+1.4*sin(p.x*6-T*0.8))),0.7);
float gain=min(1.0/(f*f),7.0)*0.42; float under=smoothstep(0.85,1.35,length(d.xy)/R+saturate(d.z/-R-1.15)*3); float k=smoothstep(R*0.7,R*1.7,a)*saturate(1.35-a/(R*4.2))*lerp(0.16,1,under); return SC.xyz*float3(0.15,0.44,0.10)*0.016*(core*web*web+ringl)*gain*k;""",{'W':(w,''),'C':(app(vec(m,'Center',(0,0,0,50))),''),'S':(app(vec(m,'SunDir',(0,.5,.8,0))),''),'SC':(vec(m,'SunColor',(8,7,5,0)),''),'T':(t,''),'Flat':(scalar(m,'Flat',0),'')},F3,'caustic')
    MEL.connect_material_property(c,'',P.MP_EMISSIVE_COLOR);MEL.connect_material_property(scalar(m,'Zero',1.0),'',P.MP_OPACITY);MEL.recompile_material(m);EAL.save_loaded_asset(m)
def contact():
    # the jelly is raymarched, so the ground never gets its ambient shadow: this is the analytic occlusion of a ball, tinted by what leaks through it
    m=mat('/Game/Jelly/M_Contact');m.set_editor_property('material_domain',unreal.MaterialDomain.MD_DEFERRED_DECAL);m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT)
    app=lambda e:(lambda k:(MEL.connect_material_expressions(e,'',k,'A'),MEL.connect_material_expressions(e,'A',k,'B'),k)[2])(ex(m,unreal.MaterialExpressionAppendVector))
    c=custom(m,'float3 d=C.xyz-W; float l=length(d); float R=C.w; float o=pow(saturate(dot(d/max(l,1),Up.xyz)),0.7)*pow(saturate(R/max(l,1)),1.6)*1.25; float gap=saturate(1.35-(dot(d,Up.xyz)-R)/(R*1.6)); return saturate(o*1.05)*gap*0.86;',{'W':(ex(m,unreal.MaterialExpressionWorldPosition),''),'C':(app(vec(m,'Center',(0,0,0,50))),''),'Up':(app(vec(m,'Up',(0,0,1,0))),'')},F1,'contact')
    MEL.connect_material_property(vec(m,'Tint',(.006,.020,.004,1)),'',P.MP_BASE_COLOR);MEL.connect_material_property(c,'',P.MP_OPACITY);MEL.recompile_material(m);EAL.save_loaded_asset(m)
jelly();shade();arc();caustic();contact();unreal.log('MATERIALS DONE')
exec(open(R+'Tools/ue_matlib.py').read())
def goo():
    M=mpc();W=unreal.MaterialExpressionWorldPosition
    tr=dict(blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT,translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    def pi(m,i,d=0.0):return ex(m,unreal.MaterialExpressionPerInstanceCustomData,data_index=i,const_default_value=d)
    for name,pinch in(('M_GooDrop',0),('M_GooStrand',1)):
        m=mat('/Game/Jelly/'+name);[m.set_editor_property(a,b) for a,b in tr.items()];m.set_editor_property('used_with_instanced_static_meshes',True)
        n=ex(m,unreal.MaterialExpressionVertexNormalWS);wp=ex(m,W,world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE);sc=ex(m,unreal.MaterialExpressionSceneColor);r=pi(m,0,3.0)
        c=custom(m,'''float3 V=normalize(CP); float3 n=normalize(N); float c=saturate(-dot(n,V)); float th=2*R*c;
float3 d=refract(V,n,1.0/1.36); float3 q=CP+d*max(th*1.2,1.0)+d*R*3; float4 h=mul(float4(q,1),ResolvedView.TranslatedWorldToClip); float2 uv=h.xy/max(h.w,0.01)*ResolvedView.ScreenPositionScaleBias.xy+ResolvedView.ScreenPositionScaleBias.wz;
float2 lo=ResolvedView.ViewRectMin.xy*ResolvedView.BufferSizeAndInvSize.zw+0.002,hi=(ResolvedView.ViewRectMin.xy+ResolvedView.ViewSizeAndInvSize.xy)*ResolvedView.BufferSizeAndInvSize.zw-0.002;
float3 bg=DecodeSceneColorForMaterialNode(clamp(uv,lo,hi)); float3 sg=lerp(float3(0.95,0.09,1.05),float3(0.20,0.028,0.22),saturate(R/4.0)); float3 T=exp(-sg*(th+R*0.35));
float back=pow(saturate(dot(V,L.xyz)*0.5+0.5),3.0); float3 s=C.xyz*exp(-sg*R)*(0.018+0.075*back*(0.4+c))+C.xyz*0.02*pow(saturate(-dot(n,L.xyz)),2.0)*float3(0.3,1,0.25); return bg*T+s*min(R*0.35,1.0)+SC.x*0;''',{'CP':wp,'N':n,'R':r,'L':coll(m,M,'Sun'),'C':coll(m,M,'SunCol'),'SC':sc},3)
        out(m,c,P.MP_EMISSIVE_COLOR);out(m,vec(m,'Base',(.004,.012,.002,1)),P.MP_BASE_COLOR);out(m,scalar(m,'Rough',.06),P.MP_ROUGHNESS);out(m,scalar(m,'Spec',.45),P.MP_SPECULAR);out(m,scalar(m,'Op',1),P.MP_OPACITY)
        if pinch:
            uv=ex(m,unreal.MaterialExpressionTextureCoordinate)
            out(m,custom(m,'float k=saturate(U.y); return -N*R*0.62*sin(3.14159*k)*(0.5+0.5*S);',{'U':uv,'N':n,'R':r,'S':pi(m,1)},3),P.MP_WORLD_POSITION_OFFSET)
        done(m)
    # the liquid skin: thickness and age come in the vertex colour
    m=mat('/Game/Jelly/M_Goo');[m.set_editor_property(a,b) for a,b in tr.items()]
    try:m.set_editor_property('screen_space_reflections',True)
    except Exception as x:unreal.log_warning(str(x))
    n=ex(m,unreal.MaterialExpressionVertexNormalWS);wp=ex(m,W,world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE);wa=ex(m,W);sc=ex(m,unreal.MaterialExpressionSceneColor);vc=ex(m,unreal.MaterialExpressionVertexColor)
    c=custom(m,NOISE+'''float3 V=normalize(CP); float3 n=normalize(N+0.10*float3(k.n(W/7.0)-0.5,k.n(W/7.0+9)-0.5,0)); if(dot(n,V)>0) n=normalize(n-V*(dot(n,V)+0.02)); float c=saturate(-dot(n,V)); float R=clamp(C4.r*16.0,0.4,12.0); float th=R*(0.8+1.5*c);
float3 d=refract(V,n,1.0/1.36); float3 q=CP+d*max(th*1.6,1.0); float4 h=mul(float4(q,1),ResolvedView.TranslatedWorldToClip); float2 uv=h.xy/max(h.w,0.01)*ResolvedView.ScreenPositionScaleBias.xy+ResolvedView.ScreenPositionScaleBias.wz;
float2 lo=ResolvedView.ViewRectMin.xy*ResolvedView.BufferSizeAndInvSize.zw+0.002,hi=(ResolvedView.ViewRectMin.xy+ResolvedView.ViewSizeAndInvSize.xy)*ResolvedView.BufferSizeAndInvSize.zw-0.002;
float3 bg=DecodeSceneColorForMaterialNode(clamp(uv,lo,hi)); float3 sg=float3(0.27,0.040,0.29); float3 T=exp(-sg*th);
float back=pow(saturate(dot(V,L.xyz)*0.5+0.5),3.0); float3 s=C.xyz*exp(-sg*R)*float3(0.25,0.9,0.2)*(0.010+0.05*back*(0.35+c)); float3 rf=reflect(V,n); float F=0.035+0.75*pow(1-c,4.0); float pane=smoothstep(0.50,0.62,rf.z)*(0.55+0.45*smoothstep(0.06,0.12,abs(frac(rf.x*2.6+0.3)-0.5))*smoothstep(0.06,0.12,abs(frac(rf.y*2.6+0.1)-0.5))); float hot=pow(saturate(dot(rf,L.xyz)),260.0);
float3 sky=lerp(float3(0.05,0.07,0.04),float3(0.75,0.88,0.95),saturate(rf.z*0.7+0.35)); return bg*T*(1-F)*0.96+s*saturate(R*0.22)+C.xyz*(0.030*F*sky+0.0045*pane*float3(0.85,0.95,1.0)+0.30*hot)+SC.x*0;''',{'CP':wp,'W':wa,'N':n,'C4':vc,'L':coll(m,M,'Sun'),'C':coll(m,M,'SunCol'),'SC':sc},3)
    out(m,c,P.MP_EMISSIVE_COLOR);out(m,vec(m,'Base',(.004,.012,.002,1)),P.MP_BASE_COLOR);out(m,custom(m,'return 0.045+0.22*C.g*C.g;',{'C':vc},1),P.MP_ROUGHNESS);out(m,scalar(m,'Spec',.5),P.MP_SPECULAR);out(m,scalar(m,'Op',1),P.MP_OPACITY);done(m)
    for name in('M_Water','M_Essence'):
        m=mat('/Game/Jelly/'+name);[m.set_editor_property(a,b) for a,b in tr.items()];m.set_editor_property('used_with_instanced_static_meshes',True)
        n=ex(m,unreal.MaterialExpressionVertexNormalWS);wp=ex(m,W,world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE);wa=ex(m,W);sc=ex(m,unreal.MaterialExpressionSceneColor);r=pi(m,0,30.0);tm=ex(m,unreal.MaterialExpressionTime)
        ab=vec(m,'Absorb',(.0035,.0012,.0009,0));ti=vec(m,'Tint',(.8,.95,1,0));se=scalar(m,'Self',0)
        c=custom(m,NOISE+'''float3 V=normalize(CP); float3 n=normalize(N+0.10*float3(k.n(W/14.0+T*0.6)-0.5,k.n(W/14.0+9-T*0.5)-0.5,k.n(W/14.0+5)-0.5)); float c=saturate(-dot(n,V)); float th=2*R*c;
float3 d=refract(V,n,1.0/1.33); float3 q=CP+d*max(th*1.3,1.0)+d*R*0.9; float4 h=mul(float4(q,1),ResolvedView.TranslatedWorldToClip); float2 uv=h.xy/max(h.w,0.01)*ResolvedView.ScreenPositionScaleBias.xy+ResolvedView.ScreenPositionScaleBias.wz;
float2 lo=ResolvedView.ViewRectMin.xy*ResolvedView.BufferSizeAndInvSize.zw+0.002,hi=(ResolvedView.ViewRectMin.xy+ResolvedView.ViewSizeAndInvSize.xy)*ResolvedView.BufferSizeAndInvSize.zw-0.002;
float3 bg=DecodeSceneColorForMaterialNode(clamp(uv,lo,hi)); float3 Tr=exp(-A.xyz*(th+R*0.2)); float focus=pow(saturate(dot(refract(V,n,0.75),L.xyz)),24.0)*1.4+pow(saturate(dot(V,L.xyz)*0.5+0.5),4.0)*0.05; float rim=smoothstep(0.35,0.0,c);
float F=0.03+0.97*pow(1-c,4.0); float3 rf=reflect(V,n); float pane=smoothstep(0.42,0.56,rf.z)*(0.4+0.6*smoothstep(0.05,0.12,abs(frac(rf.x*1.9+0.3)-0.5))*smoothstep(0.05,0.12,abs(frac(rf.y*1.9+0.1)-0.5))); float hot=pow(saturate(dot(rf,L.xyz)),180.0); float tw=0.75+0.25*sin(T*2.2+W.x*0.013+W.y*0.017);
float3 sky=lerp(float3(0.10,0.16,0.14),float3(0.62,0.86,1.0),saturate(rf.z*0.8+0.35)); float lowl=pow(saturate(-n.z*0.5+0.55),3.0);
return bg*Tr*(1-0.26*rim)*(1-F*0.6)+C.xyz*Tr*Ti.xyz*focus*0.22+C.xyz*tw*(0.050*F*sky+0.011*pane*float3(0.85,0.96,1.0)+0.35*hot+0.010*lowl*float3(0.35,0.80,1.0))+Ti.xyz*Self*(0.35+c)+SC.x*0;''',{'CP':wp,'W':wa,'N':n,'R':r,'L':coll(m,M,'Sun'),'C':coll(m,M,'SunCol'),'SC':sc,'A':ab,'Ti':ti,'Self':se,'T':tm},3)
        out(m,c,P.MP_EMISSIVE_COLOR);out(m,vec(m,'Base',(0,0,0,1)),P.MP_BASE_COLOR);out(m,scalar(m,'Rough',.03),P.MP_ROUGHNESS);out(m,scalar(m,'Spec',.5),P.MP_SPECULAR);out(m,scalar(m,'Op',1),P.MP_OPACITY);done(m)
    # a pool: depth colours it, waves bend what is under it, the sky and the sun sit on top, foam where it breaks or meets stone
    m=mat('/Game/Jelly/M_Pool');[m.set_editor_property(a,b) for a,b in tr.items()]
    try:m.set_editor_property('screen_space_reflections',True)
    except Exception as x:unreal.log_warning(str(x))
    n=ex(m,unreal.MaterialExpressionVertexNormalWS);wp=ex(m,W,world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE);wa=ex(m,W);sc=ex(m,unreal.MaterialExpressionSceneColor);sd=ex(m,unreal.MaterialExpressionSceneDepth);pd=ex(m,unreal.MaterialExpressionPixelDepth);tm=ex(m,unreal.MaterialExpressionTime)
    c=custom(m,NOISE+'''float3 V=normalize(CP); float3 rp=float3(k.n(float3(W.xy/34.0,T*0.7))-0.5+0.5*(k.n(float3(W.xy/13.0,T*1.3))-0.5),k.n(float3(W.yx/31.0+7,T*0.8))-0.5+0.5*(k.n(float3(W.yx/12.0+3,T*1.2))-0.5),0);
float3 n=normalize(N+0.16*rp); if(dot(n,V)>0) n=reflect(n,V); float c=saturate(-dot(n,V)); float gap=max(SD-PD,0); float th=min(gap,900);
float3 d=refract(V,n,1.0/1.33); float3 q=CP+d*clamp(th,1.0,260.0); float4 h=mul(float4(q,1),ResolvedView.TranslatedWorldToClip); float2 uv=h.xy/max(h.w,0.01)*ResolvedView.ScreenPositionScaleBias.xy+ResolvedView.ScreenPositionScaleBias.wz;
float2 lo=ResolvedView.ViewRectMin.xy*ResolvedView.BufferSizeAndInvSize.zw+0.002,hi=(ResolvedView.ViewRectMin.xy+ResolvedView.ViewSizeAndInvSize.xy)*ResolvedView.BufferSizeAndInvSize.zw-0.002;
float3 bg=DecodeSceneColorForMaterialNode(clamp(uv,lo,hi)); float3 B=W+V*th; float w1=k.n(float3(B.xy/58.0,T*0.55)),w2=k.n(float3(B.yx/47.0+11,T*0.62)); float ca=pow(saturate(1-abs(w1-w2)*5.5),4.0);
bg*=1+1.1*ca*saturate(th/60.0); float3 Tr=exp(-float3(0.0046,0.0018,0.0019)*th); float3 body=C.xyz*float3(0.0040,0.0088,0.0092)*(1-Tr.x);
float F=0.03+0.97*pow(1-c,4.0); float3 rf=reflect(V,n); rf.z=abs(rf.z); float pane=smoothstep(0.42,0.60,rf.z)*(0.45+0.55*smoothstep(0.05,0.11,abs(frac(rf.x*2.6+0.3)-0.5))*smoothstep(0.05,0.11,abs(frac(rf.y*2.6+0.1)-0.5)));
float3 sky=lerp(float3(0.16,0.12,0.08),float3(0.72,0.88,1.0),saturate(rf.z*0.9+0.2)); float hot=pow(saturate(dot(rf,L.xyz)),420.0);
float fo=k.n(float3(W.xy/9.0,T*0.5))*0.6+k.n(float3(W.xy/4.0,T*0.9))*0.4; float foam=smoothstep(0.36,0.62,fo+0.45*smoothstep(0.10,0.42,1-N.z)-0.12)*smoothstep(0.02,0.16,1-N.z)+0.55*smoothstep(26.0,3.0,gap)*smoothstep(0.32,0.6,fo); foam=saturate(foam);
float3 o=(bg*Tr+body)*(1-F)+C.xyz*(0.060*F*sky+0.010*pane*float3(0.85,0.95,1.0)*(0.3+F)+0.20*hot); return lerp(o,C.xyz*float3(0.050,0.054,0.052),foam*0.75)+SC.x*0;''',{'CP':wp,'W':wa,'N':n,'L':coll(m,M,'Sun'),'C':coll(m,M,'SunCol'),'SC':sc,'SD':sd,'PD':pd,'T':tm},3)
    out(m,c,P.MP_EMISSIVE_COLOR);out(m,vec(m,'Base',(0,0,0,1)),P.MP_BASE_COLOR);out(m,scalar(m,'Rough',.04),P.MP_ROUGHNESS);out(m,scalar(m,'Spec',.5),P.MP_SPECULAR);out(m,scalar(m,'Op',1),P.MP_OPACITY);done(m)
    # spider silk: thin, bright only where the sun runs along it
    m=mat('/Game/Jelly/M_Silk');m.set_editor_property('used_with_instanced_static_meshes',True);wp=ex(m,W,world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE);n=ex(m,unreal.MaterialExpressionVertexNormalWS)
    out(m,custom(m,'float3 V=normalize(CP); float b=pow(saturate(dot(V,L.xyz)*0.5+0.5),6.0); return C.xyz*(0.004+0.05*b);',{'CP':wp,'L':coll(m,M,'Sun'),'C':coll(m,M,'SunCol')},3),P.MP_EMISSIVE_COLOR);out(m,vec(m,'Base',(.62,.62,.60,1)),P.MP_BASE_COLOR);out(m,scalar(m,'Rough',.22),P.MP_ROUGHNESS);out(m,scalar(m,'Spec',.9),P.MP_SPECULAR);done(m)
    # wet stain
    m=mat('/Game/Jelly/M_GooStain');m.set_editor_property('material_domain',unreal.MaterialDomain.MD_DEFERRED_DECAL);m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT)
    uv=ex(m,unreal.MaterialExpressionTextureCoordinate);wp=ex(m,W);fd=ex(m,unreal.MaterialExpressionDecalLifetimeOpacity)
    k=custom(m,NOISE+'float2 p=U*2-1; float a=k.f(W/16.0)*0.75+k.f(W/5.0)*0.25; float r=length(p)+ (a-0.5)*0.9; return 1-smoothstep(0.52,0.62,r);',{'U':uv,'W':wp},1)
    out(m,custom(m,'return K*F*0.62;',{'K':k,'F':fd},1),P.MP_OPACITY);out(m,vec(m,'C',(.030,.085,.018,1)),P.MP_BASE_COLOR);out(m,scalar(m,'R',.06),P.MP_ROUGHNESS)
    out(m,custom(m,NOISE+'float e=1.2; float a=k.f(W/11.0),b=k.f((W+float3(e,0,0))/11.0),c=k.f((W+float3(0,e,0))/11.0); return normalize(float3((a-b)*1.6,(a-c)*1.6,1));',{'W':wp},3),P.MP_NORMAL);done(m)
    # dust puffs, lit through the translucency volume so they glow in the sunbeams and vanish in shade
    m=mat('/Game/Jelly/M_Dust');m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT);m.set_editor_property('translucency_lighting_mode',unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL);m.set_editor_property('used_with_instanced_static_meshes',True);m.set_editor_property('two_sided',True)
    uv=ex(m,unreal.MaterialExpressionTextureCoordinate);df=ex(m,unreal.MaterialExpressionDepthFade,fade_distance_default=22.0);
    op=custom(m,NOISE+'float2 p=U*2-1; float r=length(p); float n=k.f(float3(p*2.1+S*17,S*9+t*0.7)); float n2=k.f(float3(p*5.3-S*31,t)); float a=saturate(1-r*r)*saturate((n*1.1+n2*0.45-0.52)*2.6); return a*A*0.55;',{'U':uv,'A':pi(m,0),'S':pi(m,1),'t':pi(m,2)},1)
    mu_=ex(m,unreal.MaterialExpressionMultiply);link(op,mu_,'A');link(df,mu_,'B');out(m,mu_,P.MP_OPACITY);out(m,custom(m,'return float3(R,G,B);',{'R':pi(m,3,.4),'G':pi(m,4,.35),'B':pi(m,5,.28)},3),P.MP_BASE_COLOR);done(m)
    # motes: placed once, wrapped round the camera by the vertex shader, so 1400 of them cost nothing on the CPU
    m=mat('/Game/Jelly/M_Motes');m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_TRANSLUCENT);m.set_editor_property('translucency_lighting_mode',unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL);m.set_editor_property('used_with_instanced_static_meshes',True);m.set_editor_property('two_sided',True)
    uv=ex(m,unreal.MaterialExpressionTextureCoordinate);t=ex(m,unreal.MaterialExpressionTime);cp=ex(m,unreal.MaterialExpressionCameraPositionWS);ob=ex(m,unreal.MaterialExpressionObjectPositionWS);wp=ex(m,W,world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS);sd=pi(m,0,.5)
    out(m,custom(m,'''float3 b=W-float3((U.x-0.5),(U.y-0.5),0); // instance origin, the quad is 1 cm
float3 drift=float3(sin(T*0.13+S*40)*30+T*5,cos(T*0.11+S*70)*30+T*2,sin(T*0.17+S*90)*22-T*1.5); float3 q=b+drift; float3 rel=q-C; rel=rel-2200*floor(rel/2200+0.5); float sz=0.35+1.3*S*S*S; float3 f=normalize(rel); float3 rt=normalize(cross(f,float3(0,0,1))),u=cross(rt,f); return C+rel+(rt*(U.x-0.5)+u*(U.y-0.5))*sz*2-W;''',{'W':wp,'U':uv,'T':t,'C':cp,'S':sd},3),P.MP_WORLD_POSITION_OFFSET)
    out(m,custom(m,'float r=length(U*2-1); return smoothstep(1,0.2,r)*0.55*(0.6+0.4*sin(T*1.7+S*60));',{'U':uv,'T':t,'S':sd},1),P.MP_OPACITY);out(m,vec(m,'C',(.9,.8,.62,1)),P.MP_BASE_COLOR);done(m)
def marble():
    # a corkscrew marble: ribbons of coloured glass wound through a clear ball, seen by walking the bent ray through it
    m=mat('/Game/Jelly/M_Marble');W=unreal.MaterialExpressionWorldPosition;wp=ex(m,W);ob=ex(m,unreal.MaterialExpressionObjectPositionWS);cv=ex(m,unreal.MaterialExpressionCameraVectorWS);n=ex(m,unreal.MaterialExpressionVertexNormalWS)
    def loc(e):
        t=ex(m,unreal.MaterialExpressionTransform,transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL);link(e,t,'');return t
    sb=ex(m,unreal.MaterialExpressionSubtract);link(wp,sb,'A');link(ob,sb,'B')
    c=custom(m,'''float3 q=normalize(Q); float3 d=refract(-normalize(Vv),normalize(N),0.66); float3 col=0; float a=1; float b=max(-2*dot(q,d),0.05); [loop] for(int i=0;i<22;i++){ float3 p=q+d*b*(i+0.5)/22.0; float r=length(p.xy); float an=atan2(p.y,p.x)+3.1*p.z; float s=sin(an*2.0); float v=smoothstep(0.55,0.95,abs(s))*smoothstep(0.86,0.70,r)*smoothstep(0.02,0.2,r)*smoothstep(0.98,0.8,abs(p.z)); float3 h=s>0?A.xyz:B.xyz; h*=0.8+0.4*sin(r*38.0+an*5.0); float o=saturate(v*0.55); col+=a*o*h; a*=1-o; }
return col+a*lerp(float3(0.10,0.16,0.15),float3(0.035,0.055,0.05),saturate(b*0.5));''',{'Q':loc(sb),'Vv':loc(cv),'N':loc(n),'A':vec(m,'A',(.62,.05,.03,1)),'B':vec(m,'B',(.80,.62,.40,1))},3)
    MEL.connect_material_property(c,'',P.MP_BASE_COLOR)
    for v,p in((.05,P.MP_ROUGHNESS),(.6,P.MP_SPECULAR)):MEL.connect_material_property(scalar(m,'s%d'%int(v*100),v),'',p)
    MEL.recompile_material(m);EAL.save_loaded_asset(m)
    C=[((.62,.05,.03),(.80,.62,.40)),((.02,.12,.55),(.85,.85,.80)),((.75,.33,.02),(.30,.03,.10)),((.03,.33,.28),(.85,.70,.20)),((.30,.06,.42),(.70,.82,.85)),((.80,.72,.10),(.04,.16,.30))]
    for i,(a,b) in enumerate(C):
        pth='/Game/Jelly/MI_Marble_%d'%i;mi=unreal.load_asset(pth) if EAL.does_asset_exist(pth) else AT.create_asset('MI_Marble_%d'%i,'/Game/Jelly',unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi,m);MEL.set_material_instance_vector_parameter_value(mi,'A',unreal.LinearColor(*a,1));MEL.set_material_instance_vector_parameter_value(mi,'B',unreal.LinearColor(*b,1));EAL.save_loaded_asset(mi)
goo();unreal.log('GOO DONE');marble();unreal.log('MARBLE DONE')
