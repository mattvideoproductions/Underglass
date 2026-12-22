# Friends lane: Bramblewick on the bench, the ant crew with their twig, crumbs, and the far ledge they bridge to.
def _fm(n):return unreal.load_asset('/Game/Lanes/friends/'+n)
def _tag(a,*t):a.set_editor_property('tags',[unreal.Name(q) for q in t])
# the bee: flower, water, sunny spot, nap (a real flower)
b=spawn(unreal.FriendBee,-20.0,-2.4,.3,35,f='Friends',label='Bramblewick')
b.set_editor_property('spots',[V(-21.6,-12.0,1.0),V(-20.5,-6.2,1.0),V(-19.3,7.7,4.2),V(3.0,5.4,2.6),V(-18,0,.5)])
# the crew's path runs along the near side of the bench, and a twig has come down across it
tw=prop('SM_Twig',-1.6,-7.3,.45,96,8,'wood',s=.45)
if tw:_tag(tw,'AntTwig','Hold')
for i,(x,y) in enumerate(((2.6,-5.6),(-6.8,-5.4),(4.6,-4.4))):
    m=_fm('SM_FB_Crumb'+'ABC'[i])
    if not m:continue
    c=spawn(unreal.UGProp,x,y,.1,i*70,f='Friends',label='Crumb');q=c.get_editor_property('mesh');q.set_static_mesh(m)
    c.set_editor_property('mass',1.5);c.set_editor_property('stuff','wood');_tag(c,'Crumb','Hold')
ants=spawn(unreal.FriendAnts,0,0,0,f='Friends',label='Crew')
for k,v in (('nest',V(-7.4,-7.4,.5)),('far',V(3.4,-7.4,.5)),('bridge_a',V(-5.2,-14.75,1.0)),('bridge_b',V(-5.2,-17.9,.45))):ants.set_editor_property(k,v)
# the far ledge: a saucer of honey on an old pipe, and a wider one below that catches whatever falls
static('SM_Saucer',-5.2,-20.7,-.62,0,f='Friends',s=1.05)
static('SM_PipeStraight',-5.2,-20.7,-14.4,0,90,0,s=(2.76,.4,.4),f='Friends')
static('SM_Saucer',-5.2,-17.6,-5.4,20,f='Friends',s=1.55)
a=spawn(unreal.EssenceSource,-5.2,-21.4,.55,f='Friends');a.set_editor_property('kind',unreal.Essence.HONEY)
