# The toysa lane: the pot chimes on the second terrace step and the firefly jar on the lower shelf.
CH=(55.0,-11.8,5.2)
# nothing loose may stand where the pots swing
for a in EAS.get_all_level_actors():
    l=a.get_actor_location()
    if isinstance(a,unreal.UGProp) and abs(l.x-CH[0]*100)<230 and abs(l.y-CH[1]*100)<560 and abs(l.z-CH[2]*100)<250:EAS.destroy_actor(a)
# nothing taller than the player stands between him and either toy (moss cushions and tufts are scattered by the lead's code)
def sweep(x0,x1,y0,y1,z0,z1):
    n=0
    for a in EAS.get_all_level_actors():
        if not isinstance(a,unreal.UGInstances):continue
        m=a.get_editor_property('mesh')
        if not m or not any(k in m.get_name() for k in('Moss','Grass','Fern','Clover','Broadleaf','Root')):continue
        it=list(a.get_editor_property('items'))
        keep=[t for t in it if not(x0<t.translation.x<x1 and y0<t.translation.y<y1 and z0<t.translation.z<z1)]
        if len(keep)<len(it):n+=len(it)-len(keep);a.set_editor_property('items',keep);a.set_actor_location(unreal.Vector(0,0,0),False,False)
    unreal.log('toysa swept %d'%n)
sweep(5190,5760,-1600,-740,440,600)
sweep(-2000,-1150,-60,660,-1900,-1650)
spawn(unreal.Chimes,*CH,f='Play',label='Chimes')
# three blooms shut tight behind the chimes; the tune opens them
for i,(x,y,s,yaw) in enumerate(((58.1,-14.3,.5,150),(58.5,-11.6,.62,180),(58.0,-9.0,.45,215))):
    fl=EAS.spawn_actor_from_class(unreal.Flower,V(x,y,5.2),Ro(yaw));folder(fl,'Play','Chime bloom %d'%i);fl.set_actor_scale3d(unreal.Vector(s,s,s));fl.set_editor_property('open',.04)
for x,y,n,s in((54.6,-16.1,'SM_Pebble_A',.7),(55.3,-16.3,'SM_Pebble_B',.55),(54.8,-7.5,'SM_Pebble_C',.8),(55.4,-7.3,'SM_Pebble_A',.5)):static(n,x,y,5.18,R.uniform(0,360),s=s*fit(n),solid=False,f='Play')
# loose small things by the chimes, to be swallowed and fired at them
for x,y in((53.2,-13.6),(53.0,-10.4)):prop('SM_Marble',x,y,5.25,0,9,'glass',tag='Hold')
prop('SM_Button',53.4,-8.9,5.25,40,3,'ceramic',tag='Hold')
for x,y,z,s in((56.4,-15.4,5.15,.55),(56.9,-8.3,5.15,.45)):shroom('SM_MushroomCluster',x,y,z,R.uniform(0,360),s)
# ---------------- the jar, neck toward open shelf (-x), in the dark under the bench
JX,JY=-9.0,3.0
for a in EAS.get_all_level_actors():
    l=a.get_actor_location()
    if not isinstance(a,(unreal.WorldSettings,)) and a.get_class().get_name() in('UGProp','Mushroom','Woodlouse') and -1900<l.z<-1500 and -1750<l.x<-850 and abs(l.y-JY*100)<260:EAS.destroy_actor(a)
spawn(unreal.Fireflies,JX,JY,-18.0,0,f='Play',label='Firefly jar')
for x,y,n,s in((-9.6,4.25,'SM_Pebble_B',.9),(-11.0,1.72,'SM_Pebble_A',.8),(-9.3,1.7,'SM_Pebble_C',.6)):static(n,x,y,-18.02,R.uniform(0,360),s=s*fit(n),solid=False,f='Play')
for x,y,n in((-8.0,4.6,'SM_MossCushionA'),(-9.0,1.4,'SM_CloverSingle')):static(n,x,y,-18.05,R.uniform(0,360),s=.55,solid=False,f='Play')
# foxfire a few hops off, for them to come down on
for x,y,s in((-15.5,7.5,1.3),(-18.0,-4.5,1.0),(-5.0,8.5,1.1)):shroom('SM_MushroomCluster',x,y,-18.0,R.uniform(0,360),s,1,True)
