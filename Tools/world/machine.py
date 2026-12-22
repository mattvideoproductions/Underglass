# Machine A: the old school desk, the plank up from the bench, and the machine that builds itself at run time.
def _mc(n,x,y,z,yaw=0,label=None):
    m=unreal.load_asset('/Game/Lanes/machine/'+n)
    a=spawn(unreal.StaticMeshActor,x,y,z,yaw,f='Machine',label=label or n);a.static_mesh_component.set_static_mesh(m);return a
_mc('SM_MC_Desk',-6,32.5,-4)
_mc('SM_MC_Plank',9,14.9,0)
spawn(unreal.Machine,0,33,-4,f='Machine',label='Machine A')
_l=spawn(unreal.PointLight,-8,28,4,f='Machine',label='Desk lamp').light_component
for k,v in dict(intensity=1400.0,attenuation_radius=2600.0,use_temperature=True,temperature=3200.0,cast_shadows=False,source_radius=90.0).items():_l.set_editor_property(k,v)
