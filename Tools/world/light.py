# The Dark Room: an old cold frame on the floor behind the terrace. Runs inside ue_world.py's namespace.
LX,LY=48,26                                  # its south-west corner; everything below is in metres from there
def lt_mesh(n):
    q='/Game/Lanes/light/'+n
    if not EAL.does_asset_exist(q):unreal.log_warning('MISSING '+n);return None
    return unreal.load_asset(q)
def lt_static(n,x=0,y=0,z=0,yaw=0,s=1,tags=(),solid=True,ctag=None):
    m=lt_mesh(n)
    if not m:return None
    a=spawn(unreal.StaticMeshActor,LX+x,LY+y,FL+z,yaw,f='DarkRoom',label=n);c=a.static_mesh_component;c.set_static_mesh(m);a.set_actor_scale3d(unreal.Vector(s,s,s))
    if not solid:c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if tags:a.set_editor_property('tags',list(tags))
    if ctag:c.set_editor_property('component_tags',[ctag])
    return a
def lt_prop(mesh,x,y,z,mass,stuff,tags,yaw=0,s=1,pitch=0,roll=0):
    m=mesh if isinstance(mesh,unreal.StaticMesh) else (lt_mesh(mesh) if mesh.startswith('SM_LT') else sm(mesh))
    if not m:return
    a=spawn(unreal.UGProp,LX+x,LY+y,FL+z,yaw,pitch,roll,'DarkRoom',m.get_name());a.get_editor_property('mesh').set_static_mesh(m);a.set_actor_scale3d(unreal.Vector(s,s,s))
    for k,v in dict(mass=mass,stuff=stuff,pieces='',break_speed=0,fixed=False).items():a.set_editor_property(k,v)
    a.set_editor_property('tags',list(tags));a.set_actor_location(V(LX+x,LY+y,FL+z),False,False);return a
lt_static('SM_LT_Frame');lt_static('SM_LT_Lid',tags=('LtLid',),ctag='Glass')
beam=spawn(unreal.Beam,LX,LY,FL,f='DarkRoom',label='Beam')
# her junk, loose: seed husks that pop in the light, sweet wrappers that colour you if you carry them, things that just roll
for x,y in((31.6,7.2),(32.1,6.3),(31.2,5.9),(31.8,8.4),(22.6,2.4),(23.2,3.1)):lt_prop('SM_SeedPumpkin',x,y,.1,1.6,'wood',('Husk','Hold'),R.uniform(0,360),fit('SM_SeedPumpkin'))
lt_prop('SM_LT_Wrapper',27,24.8,.02,1.2,'tin',('Hold','GelRed'),40,.55)
lt_prop('SM_LT_Wrapper',20.5,11.6,.02,1.2,'tin',('Hold','GelBlue'),-70,.55)
for x,y in((12.6,24.6),(13.4,25.1),(2.4,16.0),(29.5,26.2),(15.6,2.2)):lt_prop('SM_Marble',x,y,.3,9,'glass',('Hold',))
for x,y in((3.2,25.8),(4.1,26.3),(32.4,26.4),(25.4,17.2)):lt_prop('SM_Cork',x,y,.05,3.2,'wood',('Hold',),R.uniform(0,360))
for x,y in((9.5,26.2),(19.2,25.6),(2.2,3.6)):lt_prop('SM_Button',x,y,.1,4,'wood',('Hold',),R.uniform(0,360))
# dressing, out of every path
def lt_thing(n,x,y,z,yaw=0,s=1,pitch=0,roll=0,solid=True):
    return static(n,LX+x,LY+y,FL+z,yaw,pitch,roll,s,solid,f='DarkRoom')
lt_thing('SM_Spectacles',3.4,24.2,0,35,.55)
lt_thing('SM_TwineBall',14.8,26.0,0,-20,.8);lt_thing('SM_TwineBall',32.2,25.6,0,75,.6)
lt_thing('SM_Matchbox',1.6,1.5,0,24,1.2);lt_thing('SM_Thimble',32.4,1.8,0,10,.7)
lt_thing('SM_SeedPacket',31.8,19.0,0,-64,.8,roll=-12);lt_thing('SM_SeedPacketB',.9,3.6,0,92,.8,roll=-10)
for x,y,s in((33,15.2,1.3),(16.2,27,1.0),(.9,12.9,1.1),(33.2,27.1,1.5),(18,.9,.9)):
    static('SM_MossCushionA',LX+x,LY+y,FL,R.uniform(0,360),s=s,solid=False,f='DarkRoom')
for i in range(70):
    x,y=R.uniform(.8,33.2),R.uniform(.8,27.2)
    static(R.choice(('SM_Perlite_A','SM_Perlite_B','SM_BarkChip_C','SM_Pebble_C')),LX+x,LY+y,FL+.02,R.uniform(0,360),s=R.uniform(.12,.3),solid=False,f='DarkRoom')
# the way in: a dry leaf and a trail of dew to the lit doorway
for i in range(7):dew(LX-2.6+i*.55,LY+19.6+math.sin(i*1.3)*.4,FL+.12,11)
for x,y in((24.5,22.0),(21.5,16.8),(30.5,12.0),(5.5,7.5),(11,11.5)):dew(LX+x,LY+y,FL+.12,12)
dw.set_editor_property('drops',DV)
# the frame stands on swept ground: whatever the floor scatter put inside it goes
def lt_in(p):return (LX-1.5)*100<p.x<(LX+35.5)*100 and (LY-7.5)*100<p.y<(LY+29.5)*100 and p.z<(FL+8)*100
_cut=0
for a in list(EAS.get_all_level_actors()):
    if str(a.get_folder_path())=='DarkRoom' or str(a.get_folder_path()) in('Light','Play'):continue
    if isinstance(a,unreal.UGInstances):
        m=a.get_editor_property('mesh');n=m.get_name() if m else ''
        if n.startswith(('SM_FloorPatch','SM_Column','SM_BrickWall','SM_Glass')):continue
        it=a.get_editor_property('items');keep=[t for t in it if not lt_in(t.translation)]
        if len(keep)<len(it):
            _cut+=len(it)-len(keep);unreal.log('dark room: %d x %s cleared'%(len(it)-len(keep),n));a.set_editor_property('items',keep);a.set_actor_location(unreal.Vector(0,0,0),False,False)
    elif lt_in(a.get_actor_location()):
        unreal.log('dark room: removed %s %s'%(a.get_class().get_name(),a.get_actor_label()));EAS.destroy_actor(a);_cut+=1
unreal.log('dark room cleared %d'%_cut)
# her eyes adjust: a little more exposure inside the frame only
ppv=spawn(unreal.PostProcessVolume,LX+17,LY+14,FL+5,f='DarkRoom',label='DarkRoomEyes');ppv.set_actor_scale3d(unreal.Vector(17,14,5));ppv.set_editor_property('priority',2.0);ppv.set_editor_property('blend_radius',300.0)
q=ppv.get_editor_property('settings')
for a,b in dict(auto_exposure_min_brightness=.09,auto_exposure_max_brightness=1.1,auto_exposure_bias=.9,local_exposure_shadow_contrast_scale=.6,bloom_intensity=.8).items():q.set_editor_property('override_'+a,True);q.set_editor_property(a,b)
ppv.set_editor_property('settings',q)
