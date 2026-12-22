# The nicest dead leaves become ACrisp shells; the small and far ones stay ALitter.
def _near(t):
    p=t.translation
    x,y,z=p.x/100,p.y/100,p.z/100
    if z>1 and x>45:return 0                                            # terrace steps
    if abs(x)<34 and abs(y)<16 and z>-1:return 0                         # the bench
    return 1+min(math.hypot(x-10,y+25),math.hypot(x+41,y-10))/40         # floor: village edge and the way to the beetle
_rank=sorted(range(len(LV)),key=lambda i:-(LV[i].scale3d.x-_near(LV[i])*.35))
_take=set(_rank[:60])
if hasattr(unreal,'Crisp'):
    _c=spawn(unreal.Crisp,0,0,0,f='Living',label='Crisp leaves')
    _c.set_editor_property('items',[LV[i] for i in sorted(_take)])
    lit.set_editor_property('leaves',[t for i,t in enumerate(LV) if i not in _take])
