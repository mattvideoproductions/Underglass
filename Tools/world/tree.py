# The lemon tree (Bough.cpp). Numbers here are game units (uu) unless a helper wants metres.
_U=unreal.Vector;_TD='/Game/Lanes/tree/'
def _tm(n):return unreal.load_asset(_TD+n) if EAL.does_asset_exist(_TD+n) else None
if _tm('SM_BoughSeg'):
    def _put(mesh,x,y,z,yaw=0,pitch=0,roll=0,s=1,solid=True,label=None,mat=None,shadow=True):
        a=spawn(unreal.StaticMeshActor,x/100,y/100,z/100,yaw,pitch,roll,'Tree',label);c=a.static_mesh_component;c.set_static_mesh(mesh);a.set_actor_scale3d(_U(s,s,s))
        if mat:c.set_material(0,mat)
        if not solid:c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if not shadow:c.set_cast_shadow(False)
        return a
    # trunk, pot, the label in the pot
    spine=[(3660,3010,-2050),(3625,2985,-900),(3700,3025,200),(3635,2988,1400),(3655,3000,2250),(3668,3012,2560)]
    def _axis(z):
        for (x0,y0,z0),(x1,y1,z1) in zip(spine,spine[1:]):
            if z0<=z<=z1:k=(z-z0)/(z1-z0);return x0+(x1-x0)*k,y0+(y1-y0)*k
        return spine[-1][0],spine[-1][1]
    nest=(3730,3350,2420)
    t=spawn(unreal.TreeTrunk,0,0,0,f='Tree',label='Lemon trunk')
    t.set_editor_property('spine',[_U(*p) for p in spine]);t.set_editor_property('radii',[150.,112.,102.,92.,80.,50.])
    t.set_editor_property('stubs',[_U(3650,3000,2180),_U(*nest)]);t.set_editor_property('crown',_U(3750,3300,3200));t.set_editor_property('leaves',250)
    _put(_tm('SM_LemonTub'),3650,3000,-2800,label='Lemon tub')
    _put(_tm('SM_TubLabel'),3440,2620,-2030,yaw=155,pitch=0,roll=8,label='Moved the lemon')
    _put(_tm('SM_Nest'),*nest,label='Nest')
    for n,dx,dy,yaw,s in (('SM_Thimble',60,-40,20,.55),('SM_Button',-90,30,70,.7),('SM_Feather_Small',20,90,130,.45)):
        m=sm(n)
        if m:_put(m,nest[0]+dx,nest[1]+dy,nest[2]+30,yaw,roll=70 if n=='SM_Thimble' else 0,s=s,solid=False,label='nest finding')
    # the nine limbs: (end, root height, thick, thin, sag at 25 kg, fruit). Each dips as it leaves the trunk and curls up at the end, so weight out there levels it instead of tipping it off.
    limbs=[((3060,1520,80),420,68,38,370,[.84,-.6,-.45]),
           ((1400,2780,-30),170,72,34,390,[.7,.93]),
           ((4900,1720,700),680,64,34,320,[.62,-.82]),
           ((5000,3490,1120),940,60,32,250,[.75]),
           ((3650,4550,1420),1200,60,32,250,[.5,.86]),
           ((2350,3600,1660),1460,58,32,230,[-.72]),
           ((2500,1750,1900),1720,58,32,210,[.8]),
           ((3700,1450,2250),1980,58,32,220,[-.55]),
           ((4950,3230,2900),2240,56,30,200,[.66,-.86])]
    for i,(end,zr,r0,r1,sag,fruit) in enumerate(limbs):
        ax,ay=_axis(zr);dx,dy=end[0]-ax,end[1]-ay;l=math.hypot(dx,dy);root=(ax+dx/l*12,ay+dy/l*12,zr)
        midz=(end[2]-.55*sag+(zr+end[2])/2)/2
        a=spawn(unreal.Bough,0,0,0,f='Tree',label='Limb %d'%i)
        for k,v in dict(id=i,root=_U(*root),mid=_U((root[0]+end[0])/2,(root[1]+end[1])/2,midz),end=_U(*end),r0=float(r0),r1=float(r1),sag=float(sag),leaves=140,blossoms=12,fruit=[float(f) for f in fruit],wire=i==0).items():
            a.set_editor_property(k,v)
    # two ivy strands: from limb 7 down beside the bench edge (swing to the terrace), from limb 6 over the gap by the bench
    for b,L in ((7,2150.0),(6,1850.0)):
        v=spawn(unreal.Vine,0,0,0,f='Tree',label='Ivy swing %d'%b);v.set_editor_property('bough',b);v.set_editor_property('length',L)
    # sap beads that catch the light, a web with its owner's absence, a ladybird walking the bark
    sph=unreal.load_asset('/Engine/BasicShapes/Sphere');honey=unreal.load_asset('/Game/Mat/MI_honey')
    for k in range(14):
        z=R.uniform(-600,2100) if k>4 else R.uniform(-620,-470);a_=R.uniform(3.3,5.2);ax,ay=_axis(z)
        p=_put(sph,ax+cos(a_)*104,ay+sin(a_)*104,z,s=1,solid=False,label='sap',mat=honey);p.set_actor_scale3d(_U(.065,.065,R.uniform(.08,.18)))
    w=spawn(unreal.Web,37.5,33.2,11.2,35,f='Tree',label='Web');w.set_editor_property('radius',170.0)
    for x,y,z in ((3990,2720,900),(3640,3200,1300)):a=spawn(unreal.Ladybird,x/100,y/100,z/100,R.uniform(0,360),f='Tree');a.set_editor_property('size',.42)
    # its own light: late gold through leaves
    l=spawn(unreal.PointLight,30,21,20,f='Tree',label='Lemon light');c=l.point_light_component;c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k,v in dict(intensity=7000.0,attenuation_radius=3200.0,source_radius=300.0,cast_shadows=False,light_color=unreal.Color(r=255,g=214,b=120,a=255)).items():c.set_editor_property(k,v)
    # dew along the good line: bench edge to the first limb, the terrace foot, the nest
    for x,y,z,r in ((25.5,11.6,.45,12),(27.3,12.8,.45,13),(29.0,13.8,.5,14),(30.3,14.4,1.3,15),(49.6,16.4,5.6,12),(37.0,33.2,25.0,14),(37.6,33.9,25.0,11),(36.9,34.0,25.0,16)):dew(x,y,z,r)
    dw.set_editor_property('drops',DV)
else:unreal.log_error('tree: run Tools/lanes/tree_import.py first')
