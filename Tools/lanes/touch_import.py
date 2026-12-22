# M_Crisp: the dead-leaf atlas on a shell that can crease, soak and freeze. Vertex colour r=crease/torn fibre, g=wet, b=variation, a=frost.
import unreal,os
R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'));EAL=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools();P=unreal.MaterialProperty
exec(open(R+'Tools/ue_matlib.py').read())
m=mat('/Game/Lanes/touch/M_Crisp')
m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE);m.set_editor_property('two_sided',True)
vc=ex(m,unreal.MaterialExpressionVertexColor);fix=ex(m,unreal.MaterialExpressionAppendVector);link(vc,fix,'A');link(vc,fix,'B','A')
def tx(n,s,k):
    e=texs(m,n,k,default='/Game/Tex/T_flora_deadleaf_'+s);return e
b=tx('BC','BC','c');n=tx('Nm','N','n');o=tx('ORM','ORM','m');t=tx('Tr','T','c');wp=ex(m,unreal.MaterialExpressionWorldPosition)
out(m,custom(m,NOISE+'''float3 c=B*(0.82+0.34*C.b); float fibre=k.f(W/3.0);
c=lerp(c,float3(0.50,0.36,0.17)*(0.7+0.6*fibre),saturate(C.r*(0.35+0.9*smoothstep(0.35,0.7,fibre))));
c=lerp(c,pow(max(c,1e-4),1.45)*0.6,C.g); c=lerp(c,float3(0.52,0.60,0.68)*(0.6+0.8*k.f(W/2.0)),C.a*0.6); return c;''',{'B':b,'C':fix,'W':wp},3,'leaf colour'),P.MP_BASE_COLOR)
out(m,custom(m,'float3 n=N; n.xy*=lerp(1.5,0.7,C.g); return normalize(n);',{'N':n,'C':fix},3),P.MP_NORMAL)
out(m,custom(m,'float r=lerp(O.g,0.9,C.r*0.5); r=lerp(r,0.14,C.g*0.85); return lerp(r,0.22,C.a);',{'O':(o,'RGB'),'C':fix},1),P.MP_ROUGHNESS)
out(m,o,P.MP_AMBIENT_OCCLUSION,'R')
out(m,custom(m,'return T*(1-0.75*C.g)*(1+0.8*C.r)*S;',{'T':t,'C':fix,'S':scalar(m,'Trans',1.0)},3),P.MP_SUBSURFACE_COLOR)
done(m);unreal.log('TOUCH IMPORT DONE')
