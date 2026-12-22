# Thimble Row (lane village). Runs inside ue_world.py's namespace: spawn, V, Ro, FL, R, unreal.
def _vm(n):
    q=('/Game/Lanes/village/' if n.startswith('SM_V_') else '/Game/Mesh/')+n
    if not unreal.EditorAssetLibrary.does_asset_exist(q):unreal.log_warning('village MISSING '+q);return None
    return unreal.load_asset(q)
def vs(n,x,y,z=0.0,yaw=0,s=1,solid=True,house=False,shadow=True,pitch=0,roll=0):
    """static dressing; z is height above the suitcase floor"""
    m=_vm(n)
    if not m:return None
    a=spawn(unreal.StaticMeshActor,x,y,FL+.3+z,yaw,pitch,roll,'Village',n);c=a.static_mesh_component;c.set_static_mesh(m);a.set_actor_scale3d(unreal.Vector(s,s,s))
    a.set_editor_property('tags',['V.Set']+(['V.House'] if house else []))
    if not solid:c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if not shadow:c.set_cast_shadow(False)
    return a
def vp(n,x,y,z=0.0,yaw=0,mass=2,stuff='wood',s=1,tags=(),pitch=0,roll=0):
    """a loose thing with weight; 'Hold' things can be swallowed and carried"""
    m=_vm(n)
    if not m:return None
    a=spawn(unreal.UGProp,x,y,FL+.3+z,yaw,pitch,roll,'Village',n);c=a.get_editor_property('mesh');c.set_static_mesh(m);a.set_actor_scale3d(unreal.Vector(s,s,s))
    for k,v in dict(mass=mass,stuff=stuff).items():a.set_editor_property(k,v)
    a.set_editor_property('tags',list(tags));a.set_actor_location(V(x,y,FL+.3+z),False,False);return a
# the suitcase: base on the tiles, lid stood up as sky and back wall
vs('SM_V_CaseBase',19,-34,-.3)
vs('SM_V_CaseLid',19,-42.05,-.3)
vs('SM_V_Boardwalk',19,-34,-.3)
# back row
vs('SM_V_LiftFrame',5.4,-37.6)
vs('SM_V_HouseMatch',8.8,-38.5,0,4,house=True)
vs('SM_V_TinHouse',13.3,-39.4,0,-6,house=True)
vs('SM_V_Teapot',20.4,-38.9,0,0,house=True)
vs('SM_V_ShardHouse',24.6,-39.4,0,3,house=True)
vs('SM_V_ClockTower',27.6,-39.2)
vs('SM_V_Bandstand',30.6,-38.7)
# work corner
vs('SM_V_CogBoard',10.6,-34.15)
vs('SM_V_WheelStand',6.2,-35.0)
vs('SM_V_LinePost',14.9,-36.9);vs('SM_V_LinePost',27.0,-36.9)
vs('SM_V_Well',16.2,-35.2)
# market
for x in(19.8,22.7,25.6):vs('SM_V_Stall',x,-34.9);vs('SM_V_Tray',x,-33.62,.065,solid=False)
# play corner and home
vs('SM_V_Drum',29.0,-35.0)
vs('SM_V_RingPole',31.0,-36.1)
vs('SM_V_JarHome',9.0,-28.2,0,180)
# front strip: low things the eye looks over
vs('SM_Teacup',14.2,-28.4,0,30,s=.72)
vs('SM_V_Puddle',14.4,-28.4,.92,0,s=.62,solid=False)
vs('SM_V_Zip',12.6,-29.75,.0,2,solid=False)
vs('SM_V_PostBox',6.2,-30.3,0,20)
vs('SM_V_BrushArch',19.0,-27.4)
vs('SM_V_CombGate',24.2,-26.95,0,-3)
vs('SM_V_Table',24.5,-28.2)
vs('SM_V_Table',11.8,-27.7,0,0,.8)
vs('SM_Candle',11.8,-27.7,.72,0,s=.24,solid=False)
vs('SM_V_Fence',28.6,-26.95,0,0)
vs('SM_V_Fence',5.6,-26.9,0,0,.8)
vs('SM_V_Dock',28.2,-28.5,.0,-8)
# the puddles are real wetness now, kept topped up by Village.cpp
# strings of flags from house to house and up to the lid
vs('SM_V_Bunting',5.0,-37.6,5.3,-4,solid=False);vs('SM_V_Bunting',15.0,-38.0,6.2,3,solid=False);vs('SM_V_Bunting',24.6,-37.4,5.4,-5,solid=False,s=.9)
vs('SM_V_Bunting',8.0,-40.6,7.6,2,solid=False,s=1.3)
# the joins: wax, pins, thread and grit where one thing meets another
for x,y,yw,s in((5.0,-40.4,10,1.2),(11.0,-40.2,200,1.0),(17.0,-37.6,80,.9),(27.0,-37.0,150,1.0),(33.0,-35.0,95,1.1),(16.0,-27.2,20,.8),(21.8,-27.3,170,.7),(5.0,-29.0,70,.9),(17.6,-40.6,0,1.3),(30.4,-40.4,30,1.2)):
    vs('SM_V_Clutter',x,y,0,yw,s,solid=False)
# the chute on stilts outside the case: the loose end for the fall
_m=_vm('SM_V_Chute')
if _m:vs('SM_V_Chute',36.6,-29.4,-.3,0)
# ---- loose things
vp('SM_Thimble',14.9,-33.5,.55,-53,9,'metal',s=.22,tags=('Hold','V.Bucket'),roll=96)
vp('SM_V_Sugar',31.6,-31.5,.07,12,7,'paper',tags=('Hold','V.Parcel'))
vp('SM_V_Bead',21.0,-32.7,.08,0,.9,'wood',s=.62,tags=('Hold',))
vp('SM_V_Bead',10.6,-30.6,.08,0,.9,'wood',s=.62,tags=('Hold',))
vp('SM_V_BeadB',26.8,-29.3,.02,0,.8,'wood',s=.8,tags=('Hold',))
vp('SM_Marble',24.2,-32.6,.08,0,3,'glass',s=1.0,tags=('Hold',))
vp('SM_Marble',17.8,-28.2,.05,0,3,'glass',s=.8,tags=('Hold',))
for x,y,yw in((24.9,-29.9,0),(10.9,-28.2,40),(30.0,-31.0,80),(17.9,-37.0,10)):vp('SM_Cork',x,y,.07,yw,1.6,'wood',s=.5,tags=('Hold',))
vp('SM_V_Cap',7.6,-30.2,.08,0,.7,'metal',tags=('Hold',))
vp('SM_V_CapB',20.0,-28.0,.05,0,.5,'metal',tags=('Hold',))
vp('SM_V_CapB',29.3,-29.9,.08,0,.5,'metal',tags=('Hold',))
vp('SM_V_PencilStub',15.8,-27.4,.02,24,3,'wood',tags=('Hold',))
vp('SM_V_PencilStub',32.5,-33.4,.02,100,3,'wood',tags=('Hold',))
vp('SM_V_Bottle',22.9,-28.1,.02,0,4,'glass',s=.8,tags=('Hold',))
vp('SM_V_Die',21.6,-27.7,.02,18,26,'wood',s=.8)
vp('SM_V_Pawn',26.0,-27.9,.02,0,12,'wood',s=.8,tags=('Hold',))
vp('SM_V_Knight',17.6,-27.9,.02,150,22,'wood',s=.75)
vp('SM_V_Bookend',4.35,-33.7,.02,0,420,'metal',tags=('V.Bookend',))
# the glasshouse's own ferns and a feather grew up through the town: moved off it (they stay everywhere else)
for a in EAS.get_all_level_actors():
    if isinstance(a,unreal.UGInstances):
        m=a.get_editor_property('mesh')
        if m and m.get_name() in('SM_FernLarge','SM_BroadleafPlant'):
            old=a.get_editor_property('items');new=[t for t in old if not(300<t.translation.x<3550 and -4300<t.translation.y<-2420)]
            if len(new)<len(old):a.set_editor_property('items',new);a.set_actor_location(unreal.Vector(0,0,0),False,False);unreal.log('village cleared %d %s'%(len(old)-len(new),m.get_name()))
    elif isinstance(a,unreal.StaticMeshActor):
        c=a.static_mesh_component;m=c.static_mesh;p=a.get_actor_location()
        if m and m.get_name()=='SM_Feather' and 1100<p.x<1300 and -2800<p.y<-2600:a.set_actor_location(V(12,-22.5,FL+.1),False,False)
spawn(unreal.UGVillage,19,-34,FL+.3,f='Village',label='Village')
