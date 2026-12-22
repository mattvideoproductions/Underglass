# Builds /Game/Maps/Garden from code. Units here are game metres; Unreal axes (Blender Y is mirrored).
import unreal,random,math,json,os
from math import sin,cos,pi,radians
LES=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem);EAL=unreal.EditorAssetLibrary
p='/Game/Maps/Garden'
if EAL.does_asset_exist(p):LES.load_level(p);[EAS.destroy_actor(a) for a in EAS.get_all_level_actors() if not isinstance(a,unreal.WorldSettings)]
else:LES.new_level(p)
R=random.Random(33);ML=unreal.MathLibrary;miss=set()
def V(x,y,z):return unreal.Vector(x*100,y*100,z*100)
def Ro(yaw=0,pitch=0,roll=0):return unreal.Rotator(roll=roll,pitch=pitch,yaw=yaw)
def sm(n):
    q='/Game/Mesh/'+n
    if not EAL.does_asset_exist(q):
        if n not in miss:miss.add(n);unreal.log_warning('MISSING '+n)
        return None
    return unreal.load_asset(q)
def T(x,y,z,yaw=0,pitch=0,roll=0,s=1):
    if not isinstance(s,(tuple,list)):s=(s,s,s)
    return unreal.Transform(location=V(x,y,z),rotation=Ro(yaw,pitch,roll),scale=unreal.Vector(*s))
def folder(a,f,label=None):
    a.set_folder_path(f);
    if label:a.set_actor_label(label)
    return a
def spawn(c,x,y,z,yaw=0,pitch=0,roll=0,f='World',label=None):return folder(EAS.spawn_actor_from_class(c,V(x,y,z),Ro(yaw,pitch,roll)),f,label)
def static(n,x,y,z,yaw=0,pitch=0,roll=0,s=1,solid=True,f='Shell',tag=None,shadow=True):
    m=sm(n)
    if not m:return None
    a=spawn(unreal.StaticMeshActor,x,y,z,yaw,pitch,roll,f,n);c=a.static_mesh_component;c.set_static_mesh(m);a.set_actor_scale3d(unreal.Vector(*(s if isinstance(s,(tuple,list)) else (s,s,s))))
    if not solid:c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if not shadow:c.set_cast_shadow(False)
    if tag:c.set_editor_property('component_tags',[tag])
    return a
def many(n,items,solid=True,f='Shell',shadow=True,tag=None):
    m=sm(n)
    if not m or not items:return None
    a=spawn(unreal.UGInstances,0,0,0,f=f,label=n+'_x%d'%len(items));a.set_editor_property('mesh',m);a.set_editor_property('solid',solid);a.set_editor_property('shadow',shadow);a.set_editor_property('items',items)
    if tag:a.set_editor_property('tag',tag)
    a.rerun_construction_scripts() if hasattr(a,'rerun_construction_scripts') else a.set_actor_location(unreal.Vector(0,0,0),False,False)
    return a
def prop(n,x,y,z,yaw=0,mass=20,stuff='clay',pitch=0,roll=0,s=1,pieces='',brk=0,frost=False,fixed=False,tag=None,cls=None):
    m=sm(n)
    if not m:return None
    a=spawn(cls or unreal.UGProp,x,y,z,yaw,pitch,roll,'Loose',n);c=a.get_editor_property('mesh');c.set_static_mesh(m);a.set_actor_scale3d(unreal.Vector(s,s,s))
    for k,v in dict(mass=mass,stuff=stuff,pieces=pieces,break_speed=brk,only_frost_breaks=frost,fixed=fixed).items():a.set_editor_property(k,v)
    if tag:c.set_editor_property('component_tags',[tag])
    if n=='SM_Marble':
        prop.k=getattr(prop,'k',-1)+1;mi=unreal.load_asset('/Game/Jelly/MI_Marble_%d'%(prop.k%6))
        if mi:c.set_material(0,mi)
    a.set_actor_location(V(x,y,z),False,False);return a
def shroom(n,x,y,z,yaw=0,s=1,b=1,glow=False):
    m=sm(n)
    if not m:return
    a=spawn(unreal.Mushroom,x,y,z,yaw,f='Living',label=n);a.get_editor_property('mesh').set_static_mesh(m);a.set_actor_scale3d(unreal.Vector(s,s,s));a.set_editor_property('bounce',b);a.set_editor_property('glows',glow);return a
def leaf(x,y,z,yaw,pitch=0,s=1.5,stiff=1,grown=1.0,n='SM_BroadleafLeaf'):
    m=sm(n)
    if not m:return
    a=spawn(unreal.Leaf,x,y,z,yaw,pitch,f='Living',label='Leaf');a.get_editor_property('mesh').set_static_mesh(m);a.set_editor_property('full_scale',s);a.set_editor_property('stiff',stiff);a.set_editor_property('grown',grown);a.set_actor_scale3d(unreal.Vector(s,s,s));return a
def ring(cx,cy,r0,r1,n):
    for i in range(n):
        a=R.uniform(0,2*pi);r=math.sqrt(R.uniform(r0*r0,r1*r1));yield cx+cos(a)*r,cy+sin(a)*r,math.degrees(a)
# ------------------------------------------------ the glasshouse
FL=-28
many('SM_BrickWallBase',[T(-88+22*i,y*58,FL,0 if y>0 else 180) for i in range(9) for y in(-1,1)]+[T(x*99,-44+22*i,FL,90) for i in range(5) for x in(-1,1)])
many('SM_BrickWall',[T(-88+22*i,y*58,-14,0 if y>0 else 180) for i in range(9) for y in(-1,1)]+[T(x*99,-44+22*i,-14,90) for i in range(5) for x in(-1,1)])
bays=[(-88+22*i,y*58,0,0,1) for i in range(9) for y in(-1,1)]+[(x*99,-44+22*i,0,90,1) for i in range(5) for x in(-1,1)]
gab=[(x*99,-44+22*i,40,90,[.2,.56,.92,.56,.2][i]) for i in range(5) for x in(-1,1)]
many('SM_GlassWallBay',[T(x,y,z,yaw,s=(1,1,k)) for x,y,z,yaw,k in bays+gab])
ok=[];br=[]
for x,y,z,yaw,k in bays+gab:
    for lx in(-6.7,0,6.7):
        for r in range(4):
            q=R.random();wx=x+(lx if yaw==0 else 0);wy=y+(lx if yaw else 0);t=T(wx,wy,z+(2.45+9.1*r)*k,yaw,s=(1,1,k))
            if q<.05:br.append(t)
            elif q>.09:ok.append(t)
sl=(58,38);L=math.hypot(*sl)
for i in range(9):
    for side in(-1,1):
        d=unreal.Vector(0,-side*sl[0]/L,sl[1]/L);rot=ML.make_rot_from_zx(d,unreal.Vector(1,0,0))
        for lx in(-6.7,0,6.7):
            for r in range(7):
                q=R.random();s0=2.5+9.3*r;t=unreal.Transform(location=V(-88+22*i+lx,side*(58-sl[0]*s0/L),40+sl[1]*s0/L+.6),rotation=rot,scale=unreal.Vector(1,1,1))
                hole=(i==1 and r in(5,6) and lx==0) # over the fountain: the way out
                if hole:continue
                if q<.07:br.append(t)
                elif q>.17:ok.append(t)
many('SM_GlassPane',ok,shadow=False,tag='Glass');many('SM_GlassPaneBroken',br,shadow=False,tag='Glass')
many('SM_RoofBay',[T(-88+22*i,29,40,0) for i in range(9)]+[T(-88+22*i,-29,40,180) for i in range(9)],solid=False)
many('SM_Column',[T(-77+22*i,y,FL) for i in range(8) for y in(-36,36)])
# the four corners, where the long walls and the end walls used to leave a slit: a brick pier, its sill and an iron post up to the eaves
many('SM_BrickWallBase',[T(x*99,y*56.8,FL,90,s=(.34,1,1)) for x in(-1,1) for y in(-1,1)]);many('SM_BrickWall',[T(x*99,y*56.8,-14,90,s=(.34,1,1)) for x in(-1,1) for y in(-1,1)])
many('SM_Column',[T(x*98.4,y*57.2,FL,s=(1.25,1.25,.83)) for x in(-1,1) for y in(-1,1)])
many('SM_FloorPatch',[T(-80+40*i,-40+40*j,FL-1.45,R.choice([0,90,180,270])) for i in range(5) for j in range(3)])
static('SM_BenchFrame',0,0,FL);static('SM_BenchTop',0,0,-1.6);static('SM_LowerShelf',0,0,-19);static('SM_PlantStand',62.5,0,-6);static('SM_PlantStandBase',62.5,0,FL);static('SM_Fountain',-62,0,FL)
many('SM_IvyClimb',[T(-90+R.uniform(8,22)*i,57 if i%2 else -57,FL+R.uniform(0,8),-90 if i%2 else 90,s=R.uniform(1.4,2.6)) for i in range(11)],solid=False,f='Living')
many('SM_IvyStrand',[T(R.uniform(-95,95),R.choice([-1,1])*R.uniform(20,50),R.uniform(46,56),R.uniform(0,360),s=R.uniform(1.3,2.6)) for i in range(34)],solid=False,f='Living')
# garden beyond the glass
for i in range(4):
    for s in(-1,1):static('SM_GardenGround',-150+110*i,s*92,FL-2,0,solid=False,f='Garden');static('SM_Hedge',-120+75*i,s*R.uniform(100,118),FL-2,R.uniform(-6,6),solid=False,f='Garden')
if not sm('SM_Hedge'):
    many('SM_BroadleafPlant',[T(R.uniform(-150,150),s*R.uniform(80,130),FL-2,R.uniform(0,360),s=R.uniform(6,12)) for i in range(16) for s in(-1,1)],solid=False,f='Garden');many('SM_FernLarge',[T(R.uniform(-150,150),s*R.uniform(75,120),FL-2,R.uniform(0,360),s=R.uniform(3,6)) for i in range(14) for s in(-1,1)],solid=False,f='Garden')
# ------------------------------------------------ zone 1, the potting bench
occ=[]
def free(x,y,r):return all((x-a)**2+(y-b)**2>(r+c)**2 for a,b,c in occ) and not((x-18)**2+(y+6)**2<(2.4+r)**2)
def put(x,y,r):occ.append((x,y,r))
put(-27,1,2.2)                                                         # the player wakes here
static('SM_Saucer',-19.5,-8.5,0,20,s=1.55,f='Ground',tag='PoolDish');put(-19.5,-8.5,4.7)     # Nan's bird dish: real water in it (Pool.cpp)
for _i in range(3):prop('SM_Cork',-19.5+(-1.6,1.2,.3)[_i],-8.5+(.5,-.9,1.5)[_i],1.5,_i*70,3.2,'wood',s=.8)
prop('SM_Teacup',-31.2,-2.6,.02,205,55,'ceramic',pieces='Teacup',brk=760);put(-31.2,-2.6,2)
prop('SM_Book',-19.5,7.6,0,-14,190,'paper');prop('SM_Book',-19.1,7.9,1.5,9,180,'paper',s=.93);put(-19.5,7.6,4.6);prop('SM_Matchbox',-20.6,6.6,2.92,38,5,'paper');prop('SM_Marble',-18,8.8,2.95,0,9,'glass')
prop('SM_SeedPacket',-27.5,11.9,0,8,16,'paper',pitch=0,roll=-13);prop('SM_SeedPacket',-23.4,12.2,0,-6,16,'paper',roll=-14);put(-26,12,3.4)
prop('SM_TwineBall',-29,-10,0,130,42,'wood');put(-29,-10,2.6)
prop('SM_Trowel',-10.5,-10.8,0,164,120,'metal');put(-10.5,-10.8,4.2)
prop('SM_PotStack',-7,9.6,0,-162,300,'clay');put(-7,9.6,4.6)
static('SM_SoilHeap_A',1.5,2.5,0,12,f='Ground');static('SM_SoilHeap_B',-11.5,3.6,0,70,f='Ground');put(1.5,2.5,6)
prop('SM_PotMedium',9.6,11,0,40,120,'clay',pieces='PotMedium',brk=900);static('SM_SoilPot',9.6,11,3.9,f='Ground');put(9.6,11,3)
prop('SM_PotSmall',-14.5,-3.2,0,0,42,'clay',pieces='PotSmall',brk=620);put(-14.5,-3.2,2);prop('SM_PotSmall',-2.5,-9.8,1.35,70,42,'clay',pitch=0,roll=90,pieces='PotSmall',brk=620);put(-2.5,-9.8,2.6)
prop('SM_PotLarge',-1,12.6,0,0,320,'clay',pieces='',brk=0) if False else None
prop('SM_PotShard_A',5.2,-9.5,0,30,30,'clay');prop('SM_PotShard_B',8.3,-7.6,0,-40,34,'clay');prop('SM_PotShard_C',4.2,-12.4,0,110,28,'clay');put(6,-10,3.6)
prop('SM_Jar',-4.8,-3.6,0,0,52,'glass',pieces='Jar',brk=640,tag='Glass');put(-4.8,-3.6,2.1)
prop('SM_Crate',25.2,5.5,6.12,2,420,'wood',roll=180,fixed=True);put(25.2,5.5,8.4)
prop('SM_WateringCan',17.95,5.5,6.16,180,195,'metal',cls=unreal.Can)
prop('SM_Dibber',13.5,-12.2,.72,24,16,'wood');put(13.5,-12.2,3.6)
prop('SM_Secateurs',-26.5,-4.5,0,-68,60,'metal');put(-26.5,-4.5,3)
prop('SM_Lantern',28.4,-9.6,0,25,240,'metal');put(28.4,-9.6,4)
for i in range(5):prop('SM_Cork',-9.5+R.uniform(-2,2),-6.8+R.uniform(-1.4,1.4),.02,R.uniform(0,360),3.2,'wood')
for x,y in((-24,-1.8),(-16.5,2.2),(12.5,2.8),(23,-3.4),(-9,.6)):prop('SM_Marble',x,y,.03,0,9,'glass')
for i in range(7):prop('SM_PlantLabel',-30+i*.95,5.2+.25*i,.02,10+R.uniform(-4,4),4,'wood')     # a run of dominoes
WANT=dict(SM_Pebble_A=.8,SM_Pebble_B=.95,SM_Pebble_C=.6,SM_Pebble_D=1.1,SM_BarkChip_A=1.3,SM_BarkChip_B=1.1,SM_BarkChip_C=1.0,SM_Perlite_A=.24,SM_Perlite_B=.2,SM_SeedSunflower=.42,SM_SeedBean=.52,SM_SeedPumpkin=.62,SM_Acorn=1.05,SM_Splinter_A=1.6,SM_Splinter_B=1.3,SM_ShellSmall=2.2)
def fit(n):
    m=sm(n)
    if not m or n not in WANT:return 1
    e=m.get_bounds().box_extent;q=max(e.x,e.y,e.z)*.02;return WANT[n]/q
for n,k,rr,ms in(('SM_Pebble_A',14,.5,6),('SM_Pebble_B',10,.5,7),('SM_Pebble_C',14,.4,4),('SM_BarkChip_A',7,.7,3),('SM_BarkChip_B',7,.7,3),('SM_Perlite_A',26,.2,.5),('SM_SeedSunflower',16,.3,.8),('SM_SeedBean',7,.6,2.4),('SM_SeedPumpkin',7,.6,1.6),('SM_Acorn',3,1,9),('SM_HexNut',3,.7,12),('SM_Screw',3,1,8),('SM_Nail',3,1.6,8),('SM_Button',3,.9,4),('SM_ShellSmall',3,1.3,5),('SM_Splinter_A',5,.8,2),('SM_Match',3,1.8,1.6)):
    for i in range(k):
        for t in range(12):
            x,y=R.uniform(-32,16) if i%3 else R.uniform(16,32),R.uniform(-14,14)
            if free(x,y,rr):prop(n,x,y,.04,R.uniform(0,360),ms,'metal' if n in('SM_HexNut','SM_Screw','SM_Nail') else 'wood',s=fit(n)*(R.uniform(.8,1.2) if n in WANT else 1));break
for x,y,s in((6.6,5.4,1.25),(-1.6,6.4,1.0),(4.8,-1.2,1.1)):shroom('SM_MushroomCluster',x,y,.55,R.uniform(0,360),s)
for x,y,s in((-10,5.2,1.15),(-13.6,1.6,.8),(8.8,.6,1.5),(13.8,8.6,1.7)):shroom('SM_MushroomSingle',x,y,.25,R.uniform(0,360),s,1.05)
static('SM_BroadleafPlant',9.6,11,4.4,30,solid=False,f='Living',s=.8)
fl=EAS.spawn_actor_from_class(unreal.Flower,V(2.6,5.6,1.6),Ro(-120));folder(fl,'Living','Moonflower bench')
G={k:[] for k in('SM_MossCushionA','SM_MossCushionB','SM_CloverPatch','SM_CloverSingle','SM_GrassTuftA','SM_GrassTuftB','SM_GrassTuftC','SM_FernSmall','SM_FernFiddlehead')}
def grow(k,x,y,z,s0,s1):G[k].append(T(x,y,z,R.uniform(0,360),R.uniform(-5,5),R.uniform(-5,5),R.uniform(s0,s1)))
for x,y,a in ring(1.5,2.5,2,8.5,46):grow(R.choice(['SM_MossCushionA','SM_MossCushionB','SM_CloverPatch','SM_CloverSingle','SM_CloverSingle','SM_GrassTuftC']),x,y,.35*max(0,1-math.hypot(x-1.5,y-2.5)/8)*3,.45,1.05)
for i in range(60):                                                                                 # life grows in the seams and at the back edge
    x=R.uniform(-32,32);y=R.choice([-14.4,14.3,-8.4,-1.7,1.7,8.4])+R.uniform(-.25,.25)
    if free(x,y,.8):grow(R.choice(['SM_MossCushionA','SM_MossCushionA','SM_CloverSingle','SM_GrassTuftC']),x,y,-.06,.3,.75)
for x,y in((-31,13.4),(-13,13.2),(14.5,13.6),(31,13.5),(-31.5,-13.5)):grow('SM_FernSmall',x,y,0,.7,1.1);grow('SM_FernFiddlehead',x+2.2,y-.6,0,.6,.9)
for k,v in G.items():many(k,v,solid=False,f='Living')
many('SM_IvyStrand',[T(-33+6.6*i,-15.2 if i%2 else 15.2,.15,-90 if i%2 else 90,s=R.uniform(.8,1.3)) for i in range(11)],solid=False,f='Living')
for x,y,yaw,pt,s in((11.8,10.2,-60,4,1.5),(8.2,8.9,-120,2,1.3),(31.5,-2,0,-4,2.1),(-32,3,180,-5,1.6)):leaf(x,y,3.2 if x<12 and x>0 else .3,yaw,pt,s)
CLIMB=13.5
for i in range(3):leaf(33.2+3.7*i,-3+R.uniform(-1.4,1.4)+i*.6,-2.6-.5*i,(12,-8,4)[i],6,2.0,1.6,0.0)      # grown by the flood: the bridge
static('SM_Twig',-6,-12.6,.1,8,f='Ground');static('SM_Twig',13,4.2,.1,100,s=.8,f='Ground')
# ------------------------------------------------ zone 2, the fern terrace
steps=[(-.4,48.5),(5.2,55.5),(10.8,62.5),(16.4,69.5),(22,76.5)]
F={k:[] for k in('SM_FernLarge','SM_FernMedium','SM_FernSmall','SM_FernFiddlehead','SM_MossCushionA','SM_MossCushionB','SM_CloverPatch','SM_GrassTuftA','SM_GrassTuftB','SM_IvyStrand','SM_IvyStrandShort')}
for i,(z,x) in enumerate(steps):
    for k in range(5):
        y=-18+9*k+R.uniform(-1.5,1.5)
        if i==2 and abs(y)<8:continue
        q=R.random();off=k>=3 or i in(0,3) and k==2;real=(prop,static,F)
        if off:prop=static=lambda*a,**b:None;F={n:[] for n in F}
        if q<.45:prop('SM_PotMedium',x+R.uniform(-.6,.6),y,z,R.uniform(0,360),130,'clay',pieces='PotMedium',brk=950);static('SM_SoilPot',x,y,z+3.9,f='Ground',solid=False);F['SM_FernMedium' if q<.25 else 'SM_FernLarge'].append(T(x,y,z+4.2,R.uniform(0,360),s=R.uniform(.7,1)))
        elif q<.75:prop('SM_PotSmall',x+R.uniform(-1,1),y,z,R.uniform(0,360),42,'clay',pieces='PotSmall',brk=640)
        prop,static,F=real
    for k in range(9):F[R.choice(['SM_MossCushionA','SM_MossCushionB','SM_CloverPatch','SM_FernSmall','SM_GrassTuftA'])].append(T(x+R.choice([-3.1,3.1])+R.uniform(-.3,.3),R.uniform(-19,19),z-.05,R.uniform(0,360),s=R.uniform(.4,.85)))
    for k in range(7):F['SM_IvyStrandShort'].append(T(x-3.5,R.uniform(-19,19),z+.1,180,s=R.uniform(.7,1.1)))
for k,v in F.items():many(k,v,solid=False,f='Living')
cl=prop('SM_Cloche',62.5,0,10.8,0,260,'glass',pieces='Cloche',brk=480,frost=True,fixed=True,tag='Glass')
mf=EAS.spawn_actor_from_class(unreal.Flower,V(62.5,0,10.8),Ro(90));folder(mf,'Living','Moonflower bell');mf.set_editor_property('open',.05);mf.set_editor_property('wakes_with_glow',False)
for x,y,z,s in((63,-8.6,10.8,1.9),(68.8,-6.4,16.4,2.1),(56,5.6,5.2,1.8),(75.6,1.2,22,2.2)):shroom('SM_MushroomSingle',x,y,z,R.uniform(0,360),s,1.1)
for z,x in steps[1:4]:
    for y in(-13,13):
        a=(x-3.2,y+R.uniform(-2,2),z-.4,180+R.uniform(-25,25),8,1.5)
        if y<0:leaf(*a)
for (z0,x0),(z1,x1) in zip(steps,steps[1:]):static('SM_Book',x1-5.25,CLIMB,z0+2.95,0,62,0,f='Play')          # Nan's books, leaned shelf to shelf: the way up
for y,w in((-2.4,88),(5.0,92)):static('SM_Book',72.8,y,16.4+2.5,w,0,90,f='Play')          # two more on edge behind the mint: a frosted jelly is slippery and would roll out of the back
# ------------------------------------------------ zone 3, the underworks
U={k:[] for k in('SM_RootKnot','SM_Root','SM_MossCushionA','SM_MossCushionB','SM_FernSmall','SM_IvyStrand')}
for i in range(9):static('SM_Root',R.uniform(-28,28),R.uniform(-13,13),R.choice([-18,FL]),R.uniform(0,360),f='Underworks',s=R.uniform(.7,1.2))
for i in range(5):static('SM_RootKnot',-24+12*i+R.uniform(-3,3),R.uniform(-9,9),FL,R.uniform(0,360),f='Underworks')
for i in range(26):
    x,y=R.uniform(-29,29),R.uniform(-12,12);z=R.choice([-18,-18,FL]);shroom(R.choice(['SM_MushroomCluster','SM_MushroomSingle','SM_MushroomSingle']),x,y,z,R.uniform(0,360),R.uniform(.7,1.9),1,True)
for i in range(70):U[R.choice(['SM_MossCushionA','SM_MossCushionB','SM_FernSmall'])].append(T(R.uniform(-32,32),R.uniform(-15,15),R.choice([-18,FL,FL]),R.uniform(0,360),s=R.uniform(.4,1)))
for k,v in U.items():many(k,v,solid=False,f='Underworks')
# hangs under the shelf bearers, clear of the legs, and comes down to the floor on its own riser
PY,PZ=9.9,-22.6
for i in range(6):static('SM_PipeStraight',-28.4+10*i,PY,PZ,0,f='Underworks')
static('SM_PipeTee',-39.8,PY,PZ,0,f='Underworks');static('SM_Valve',-35.1,PY,PZ+.04,0,f='Underworks');w=prop('SM_ValveWheel',-35.1,PY,PZ+3.22,20,14,'metal',fixed=True)
static('SM_PipeStraight',-39.8+.86,PY,FL+2.72,0,90,0,s=(.55,1,1),f='Underworks')
prop('SM_PotLarge',-14,-3,FL,0,330,'clay');prop('SM_Brick',6,6,FL,20,70,'clay');prop('SM_Brick',9.5,7.2,FL,75,70,'clay');prop('SM_Brick',7.4,6.5,FL+1.17,48,70,'clay');prop('SM_FloorTile',-6,8,FL,15,40,'clay')
# the real garden outside: lawn, trees, Nan's cottage, Wren's bike, hills (Tools/art/garden)
import json as _j,os as _o
_g=(__import__('os').environ.get('UG_ROOT','.')+'/Art/Export/garden/layout.json')
if _o.path.exists(_g):
    for e in _j.load(open(_g)):static(e['mesh'],e['x'],e['y'],e['z'],e['yaw'],s=e['scale'],solid=False,f='Garden')
# floor garden and the way to the fountain
D={k:[] for k in('SM_FernLarge','SM_GrassTuftA','SM_GrassTuftB','SM_MossCushionB','SM_BroadleafPlant','SM_CloverPatch')}
for i in range(190):
    x,y=R.uniform(-96,96),R.uniform(-55,55)
    if abs(x)<34 and abs(y)<16 or abs(x-62)<20 and abs(y)<22:continue
    k=R.choice(list(D));
    if (x+62)**2+y*y<16**2:continue
    D[k].append(T(x,y,FL-.05,R.uniform(0,360),s=R.uniform(.8,2.0)*(1.4 if abs(y)>35 else .8)))
for k,v in D.items():many(k,v,solid=False,f='Living')
# dead leaves everywhere, simulated
lit=spawn(unreal.Litter,0,0,0,f='Living',label='Litter');LV=[]
for i in range(230):
    zone=R.random();x,y,z=(R.uniform(-32,32),R.uniform(-14.5,14.5),.12) if zone<.45 else (R.uniform(-60,40),R.uniform(-22,22),FL+.12) if zone<.8 else (lambda s:(s[1]+R.uniform(-3,3),R.uniform(-19,19),s[0]+.12))(R.choice(steps))
    LV.append(T(x,y,z,R.uniform(0,360),R.uniform(-9,9),R.uniform(-9,9),R.uniform(.55,1.05)))
lit.set_editor_property('leaves',LV)
# dew: on the bench by the armful, then as a trail that shows the way
dw=spawn(unreal.Dew,0,0,0,f='Play',label='Dew');DV=[]
def dew(x,y,z,r=12):DV.append(unreal.Vector4(x*100,y*100,z*100,r))
for i in range(74):
    for t in range(9):
        x,y=R.uniform(-31,31),R.uniform(-13.5,13.5)
        if free(x,y,.4) or (x-1.5)**2+(y-2.5)**2<49:dew(x,y,4,R.uniform(8,16));break
for i in range(10):dew(-24+i*1.4,1+math.sin(i*.8)*1.6,1,11)
for z,x in steps:
    for i in range(9):dew(x+R.uniform(-3,3),R.uniform(-18,18),z+4,R.uniform(9,16))
for i in range(44):dew(R.uniform(-29,29),R.uniform(-12,12),R.choice([-16,-26]),R.uniform(9,16))
for i in range(34):dew(R.uniform(-55,-34),R.uniform(-12,12),-26,R.uniform(9,16))
for x,y in((46.4,-2.6),(47,-1),(47.2,.8),(47.2,2.6),(47.2,4.4),(47.3,6.2),(47.4,8),(47.6,9.8),(47.8,11.6),(48.2,13.3)):dew(x,y,2.5,13)     # over the bridge, along the shelf, to the books
for (z0,x0),(z1,x1) in zip(steps[:3],steps[1:4]):
    for u in(-1.4,0,1.4):dew(x1-6.1+u*.8,CLIMB,z0+5.2+1.5*u,13)
    dew(x1-1.5,CLIMB,z1+2,14)
for y in(11,8.5,6,3.5):dew(68.2,y,18,12)
dw.set_editor_property('drops',DV)
for k,x,y,z in((unreal.Essence.HONEY,22.4,12.4,.42),(unreal.Essence.HONEY,-12,-12.4,.42),(unreal.Essence.FROST,69.2,0,16.85),(unreal.Essence.FROST,55.5,2,5.65),(unreal.Essence.FROST,76.5,-8,22.45),(unreal.Essence.GLOW,-6,0,-17.55),(unreal.Essence.GLOW,20,5,-27.5),(unreal.Essence.GLOW,-22,-6,-27.5)):
    a=spawn(unreal.EssenceSource,x,y,z,f='Play');a.set_editor_property('kind',k)
for x,y,z in((-6,-4,0),(12,-9,0),(-15,-11,0),(26,0,0),(-38,-9,FL),(-36,16,FL),(-2,3,-18),(14,-5,-18),(-20,4,-18),(62,-12,10.8),(55,14,5.2)):a=spawn(unreal.Woodlouse,x,y,z+.03,R.uniform(0,360),f='Animals');a.set_editor_property('size',R.uniform(.62,1.0))
b=spawn(unreal.Beetle,-41,-9,FL+.02,70,f='Animals');b.set_editor_property('arena',2700)
pi_=spawn(unreal.Standpipe,-43.5,17,FL,0,f='Play',label='Standpipe')
sn=spawn(unreal.Snail,-6,-1.6,.03,0,f='Animals');sn.set_editor_property('path',[V(-2,-5.2,0),V(9,-4.2,0),V(13,0.5,0),V(9.5,-2.2,0),V(-6,-1.6,0),V(-12,-6.5,0)])
# small life
def plant(n,x,y,z,yaw=0,s=1,kind='',cls=None):
    m=sm(n)
    if not m:return
    a=spawn(cls or unreal.Plant,x,y,z,yaw,f='Living',label=n);a.get_editor_property('mesh').set_static_mesh(m);a.set_editor_property('kind',kind);a.set_actor_scale3d(unreal.Vector(s,s,s));return a
for x,y,z,s in((-21.6,-12.4,-.05,1),(54.5,-16.5,5.15,1.15),(-30,21,FL,1.3),(30,22,FL,1.2)):plant('SM_DandelionStalk',x,y,z,R.uniform(0,360),s,'',unreal.SeedClock)
for x,y,z,s in((70.4,-.6,16.35,.8),(57.4,3.4,5.15,.75),(74.8,-9.4,21.95,.8),(-30.4,9.6,0,.62),(53.6,1.0,5.15,.6)):plant('SM_MintSprig',x,y,z,R.uniform(0,360),s,'mint')
for x,y,z in((30.6,-13.7,0),(-15.2,13.6,0),(56.6,17.4,5.15),(-28,22.5,FL),(24,20.5,FL)):plant('SM_SeedPodStalk',x,y,z,R.uniform(0,360),1.0,'pod')
plant('SM_StrawberryPlant',21.3,-12.0,0,40,.85,'berry');plant('SM_StrawberryPlant',-34,27,FL,140,1.2,'berry')
for n,x,y,z,s in(('SM_StrawberryBitten',17.0,-12.9,1.0,.62),('SM_Strawberry',18.4,-9.8,1.0,.6),('SM_StrawberryUnripe',23.4,-9.0,.9,.5)):prop(n,x,y,z,R.uniform(0,360),22,'wood',roll=88,s=s)
a=spawn(unreal.Ants,0,0,0,f='Animals',label='Ants bench');a.set_editor_property('path',[V(*p) for p in((16.6,-12.2,0),(10,-13.6,0),(3,-12.9,0),(-6,-13.6,0),(-14,-12.6,0),(-17.6,-14.7,0))]);a.set_editor_property('count',40)
a=spawn(unreal.Ants,0,0,0,f='Animals',label='Ants shelf');a.set_editor_property('path',[V(*p) for p in((-26,-9,-18),(-12,-6,-18),(4,-8,-18),(18,-3,-18),(27,-9,-18))]);a.set_editor_property('count',44)
for x,y,z,yw,r in((-24.5,-3,-12.5,8,4.0),(-9.6,-14.6,-12.4,96,3.4)):
    w=spawn(unreal.Web,x,y,z,yw,f='Living',label='Web');w.set_editor_property('radius',r*100);q=spawn(unreal.Spider,x,y,z,yw,f='Animals');q.set_editor_property('web',w);q.set_editor_property('size',.38)
for x,y,z in((8,-6,.1),(-24,6,.1),(24,-7,.1),(66,8,10.9),(56,-6,5.3)):a=spawn(unreal.Ladybird,x,y,z,R.uniform(0,360),f='Animals');a.set_editor_property('size',R.uniform(.38,.5))
for x,y,z in((-6,0,-15),(14,3,-15),(-22,-5,-24.5)):a=spawn(unreal.Moth,x,y,z,R.uniform(0,360),f='Animals');a.set_editor_property('size',.62)
a=spawn(unreal.Worm,1.5,2.5,2.2,0,f='Animals');a.set_editor_property('size',.72);a=spawn(unreal.Worm,-11.5,3.6,1.1,0,f='Animals');a.set_editor_property('size',.5);a.set_editor_property('range',210)
for x,y,z,s in((-14,12.3,0,.72),(76.5,-14.5,21.95,.95)):a=spawn(unreal.Sundew,x,y,z,R.uniform(0,360),f='Living');a.set_actor_scale3d(unreal.Vector(s,s,s))
static('SM_Honeycomb',28,13.0,0,4,s=.8,f='Ground');static('SM_Honeycomb',-13.6,-12.6,0,200,s=.3,f='Ground');static('SM_SoilPotLarge',-14,-3,FL+5.3,f='Ground')
for x,y,z,s in((-23.6,-9.4,0,.62),(12.6,-1.2,0,.8),(58,-9,5.2,.9),(-40,-19,FL,1.6)):shroom('SM_PuffballMushroom',x,y,z,R.uniform(0,360),s,.8)
for x,y,z,s in((-25.1,-8.6,0,.6),(13.9,-.4,0,.7)):shroom('SM_PuffballSmall',x,y,z,R.uniform(0,360),s,.7)
# things people left
a=spawn(unreal.Watch,15.5,3.5,-17.95,35,f='Things',label='Watch')
static('SM_Spectacles',-22,-33,FL+.05,60,f='Things',tag='Glass');static('SM_Candle',-21,8.6,-18,0,f='Things');prop('SM_Thimble',-25.5,8.8,1.75,20,38,'metal',roll=90,s=.85)
static('SM_Key',64.4,-13.2,10.86,35,f='Things');static('SM_PocketWatch',22,-27,FL+.05,200,s=.7,f='Things')
static('SM_PaperBoat',-47,-21,FL+.05,-30,f='Things');static('SM_Feather',58.5,15.5,10.9,200,s=.75,f='Things');static('SM_Feather_Small',-9.5,-8.2,.08,-35,s=.7,f='Things');static('SM_Feather',12,-27,FL+.1,70,f='Things')
static('SM_CicadaShell',74.2,9.5,22,60,s=.8,f='Things');static('SM_WoodlouseShed',-13.5,-9.6,-18,40,f='Things')
SY=unreal.SystemLibrary;W0=unreal.EditorLevelLibrary.get_editor_world()
for n,x,y,z in(('SM_Chrysalis',-10,-13.2,-10),('SM_ChrysalisOpen',11,12.8,-10),('SM_Chrysalis',62.5,-11,6)):
    h=SY.line_trace_single(W0,V(x,y,z),V(x,y,z+14),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],unreal.DrawDebugTrace.NONE,True)
    t=h.to_tuple() if h else None
    if t and t[0]:q=t[5];static(n,q.x/100,q.y/100,q.z/100-.02,R.uniform(0,360),s=.8,f='Things')
    else:unreal.log_warning('no ceiling for %s'%n)
sn=spawn(unreal.Snail,57,15,5.23,-90,f='Animals');sn.set_editor_property('path',[V(56.5,-16,5.2),V(57,16,5.2)])
spawn(unreal.Story,0,0,0,f='Play',label='Story')
# ------------------------------------------------ light
s=spawn(unreal.DirectionalLight,0,0,60,-38,-25,f='Light',label='Sun');Lc=s.light_component;Lc.set_mobility(unreal.ComponentMobility.MOVABLE)
for k,v in dict(intensity=8.8,use_temperature=True,temperature=4900,light_source_angle=.9,atmosphere_sun_light=True,volumetric_scattering_intensity=1.6,cast_shadows=True,indirect_lighting_intensity=1.5).items():Lc.set_editor_property(k,v)
spawn(unreal.SkyAtmosphere,0,0,0,f='Light');k=spawn(unreal.SkyLight,0,0,30,f='Light');k.light_component.set_mobility(unreal.ComponentMobility.MOVABLE);k.light_component.set_editor_property('real_time_capture',True);k.light_component.set_editor_property('intensity',4.3)
try:spawn(unreal.VolumetricCloud,0,0,0,f='Light')
except Exception as e:unreal.log_warning(str(e))
f=spawn(unreal.ExponentialHeightFog,0,0,FL,f='Light');c=f.component
for k,v in dict(fog_density=.012,fog_height_falloff=.02,enable_volumetric_fog=True,volumetric_fog_scattering_distribution=.72,volumetric_fog_extinction_scale=1.0,volumetric_fog_distance=9000.0,start_distance=0).items():
    try:c.set_editor_property(k,v)
    except Exception as e:unreal.log_warning('%s %s'%(k,e))
v=spawn(unreal.PostProcessVolume,0,0,0,f='Light');v.set_editor_property('unbound',True);q=v.get_editor_property('settings')
for a,b in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM,auto_exposure_min_brightness=.35,auto_exposure_max_brightness=3.2,auto_exposure_bias=.75,auto_exposure_speed_up=1.6,auto_exposure_speed_down=1.0,lumen_scene_detail=2.0,lumen_scene_lighting_quality=1.5,lumen_final_gather_quality=1.5,bloom_intensity=.55,local_exposure_shadow_contrast_scale=.72,local_exposure_highlight_contrast_scale=.88,vignette_intensity=.30,film_grain_intensity=.12,scene_fringe_intensity=.18,motion_blur_amount=.35).items():
    try:q.set_editor_property('override_'+a,True);q.set_editor_property(a,b)
    except Exception as e:unreal.log_warning('%s %s'%(a,e))
v.set_editor_property('settings',q)
spawn(unreal.PlayerStart,-27,1,.75,0,f='World')
# every feature places its own things from its own file, using the helpers above
import glob,os as _os
for _f in sorted(glob.glob(_os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'))+'Tools/world/*.py')):
    try:exec(compile(open(_f,encoding='utf-8').read(),_f,'exec'));unreal.log('world part ok '+_os.path.basename(_f))
    except Exception as e:unreal.log_error('world part FAILED %s: %r'%(_os.path.basename(_f),e))
LES.save_current_level();unreal.log('WORLD DONE actors=%d missing=%s'%(len(EAS.get_all_level_actors()),sorted(miss)))
