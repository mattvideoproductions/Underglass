# Test arena: plain shapes with real scale, for checking the verbs.
import unreal
LES=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);EAL=unreal.EditorAssetLibrary
p='/Game/Maps/Lab'
if EAL.does_asset_exist(p):LES.load_level(p);[EAS.destroy_actor(a) for a in EAS.get_all_level_actors() if not isinstance(a,unreal.WorldSettings)]
else:LES.new_level(p)
import sys;sys.path.insert(0,(__import__('os').environ.get('UG_ROOT','.')+'/Tools'))
MEL=unreal.MaterialEditingLibrary;AT=unreal.AssetToolsHelpers.get_asset_tools()
def flat(n,c,r):
    q='/Game/Lab/'+n
    if EAL.does_asset_exist(q):return unreal.load_asset(q)
    m=AT.create_asset(n,'/Game/Lab',unreal.Material,unreal.MaterialFactoryNew())
    k=MEL.create_material_expression(m,unreal.MaterialExpressionCustom);i=unreal.CustomInput();i.set_editor_property('input_name','W');k.set_editor_property('inputs',[i]);k.set_editor_property('output_type',unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    k.set_editor_property('code','float3 a=abs(frac(W/100.0)-0.5); float l=min(min(max(a.x,a.y),max(a.y,a.z)),max(a.x,a.z)); float e=smoothstep(0.485,0.495,l); float3 c=float3(%f,%f,%f); float k=fmod(abs(floor(W.x/100+0.01)+floor(W.y/100+0.01)+floor(W.z/100+0.01)),2.0); return c*(0.8+0.2*k)*(1-0.45*e);'%c)
    w=MEL.create_material_expression(m,unreal.MaterialExpressionWorldPosition);MEL.connect_material_expressions(w,'',k,'W');MEL.connect_material_property(k,'',unreal.MaterialProperty.MP_BASE_COLOR)
    s=MEL.create_material_expression(m,unreal.MaterialExpressionConstant);s.set_editor_property('r',r);MEL.connect_material_property(s,'',unreal.MaterialProperty.MP_ROUGHNESS);MEL.recompile_material(m);EAL.save_loaded_asset(m);return m
W=flat('M_Warm',(.52,.36,.22),.55);G=flat('M_Grey',(.42,.42,.40),.6);B=flat('M_Blue',(.16,.28,.42),.4);O=flat('M_Orange',(.62,.22,.07),.5)
def box(x,y,z,sx,sy,sz,m=G,rot=(0,0,0),phys=0,shape='Cube',tag=None):
    a=EAS.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(x,y,z),unreal.Rotator(roll=rot[0],pitch=rot[1],yaw=rot[2]));c=a.static_mesh_component
    c.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/%s.%s'%(shape,shape)));a.set_actor_scale3d(unreal.Vector(sx/100,sy/100,sz/100));c.set_material(0,m)
    if phys:c.set_mobility(unreal.ComponentMobility.MOVABLE);c.set_simulate_physics(True);c.set_mass_override_in_kg('None',phys,True)
    if tag:c.set_editor_property('component_tags',[tag])
    return a
box(0,0,-50,12000,12000,100,W)
box(1400,0,60,120,120,120,O);box(1400,420,40,80,80,80,B)                       # wrap blocks
box(0,1500,300,900,80,600,G)                                                    # wall
box(-1500,0,430,700,700,60,B);[box(-1500+a,b,200,50,50,400,G) for a in(-320,320) for b in(-320,320)]  # roof
box(1000,-1400,120,900,400,40,G,(0,-18,0));box(1560,-1400,255,300,400,40,G)      # ramp and deck
for i in range(5):box(-500+i*160,-1500,30+i*42,160,500,60+i*84,W if i%2 else G)  # stairs
for i in range(6):box(500+(i%3)*70,900+(i//3)*70,31,60,60,60,O,(0,0,i*7),phys=6)
box(700,-600,46,90,90,90,B,phys=9,shape='Sphere')
for i in range(8):box(-700,500+i*62,65,14,46,130,O if i%2 else B,phys=4)          # dominoes
def act(c,x,y,z,r=(0,0,0)):return EAS.spawn_actor_from_class(c,unreal.Vector(x,y,z),unreal.Rotator(roll=r[0],pitch=r[1],yaw=r[2]))
s=act(unreal.DirectionalLight,0,0,2000,(0,-32,-50));L=s.light_component;L.set_mobility(unreal.ComponentMobility.MOVABLE);L.set_intensity(8);L.set_editor_property('use_temperature',True);L.set_editor_property('temperature',4700);L.set_editor_property('light_source_angle',1.2);L.set_editor_property('atmosphere_sun_light',True)
act(unreal.SkyAtmosphere,0,0,0);k=act(unreal.SkyLight,0,0,1500);k.light_component.set_mobility(unreal.ComponentMobility.MOVABLE);k.light_component.set_editor_property('real_time_capture',True)
f=act(unreal.ExponentialHeightFog,0,0,0);f.component.set_editor_property('fog_density',.004)
v=act(unreal.PostProcessVolume,0,0,0);v.set_editor_property('unbound',True);q=v.get_editor_property('settings')
for a,b in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=0.0).items():q.set_editor_property('override_'+a,True);q.set_editor_property(a,b)
v.set_editor_property('settings',q)
act(unreal.PlayerStart,0,0,70);LES.save_current_level();unreal.log('LAB DONE')
