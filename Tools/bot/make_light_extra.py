# writes Tools/bot/light_extra.txt: the second ways (rooms two and four), and the two toys that solve nothing. Keys only
L=['exec r.ScreenPercentage 50','wait 4']
def walk(x,y,t=8):L.extend(['ltwalk %d %d %g'%(x,y,t),'expect ltthere 0 %g'%(t+1)])
def start(x,y,yaw,pitch=-20,size=1):L.extend(['ltreset','size %g'%size,'tele %d %d -2740'%(4800+x,2600+y),'view %d %d 640'%(yaw,pitch),'wait 1.5'])
def look():L.extend(['probe ltz','ltlog'])
# room two, second way: aim high and fling yourself through the doorway the leaves lead to
for n,pitch in enumerate((24,24,24)):
    L.append('mark sling%d'%n);start(2030,2100,-90,pitch)
    L.extend(['down RightMouseButton','wait .5','tap SpaceBar','wait .1','up RightMouseButton','wait 3','expect ltz 600 1']);look();walk(2030,1200,4);L.append('wait 1');look()
# room four, second way: knock the cork out of the other chink, then stand big beside its coin
L.append('mark cork');start(1000,600,180,-20,2.4);walk(190,600,6);L.extend(['wait .5','tap SpaceBar','wait 1','expect cork 1 2','expect jam 0 1'])
for n,(x,y) in enumerate(((600,290),(625,330),(590,260),(570,330))):
    walk(x,y,4);L.extend(['wait 2','probe wax','ltlog'])
L.extend(['expect wax 1 2','shot wax2'])
# pegs, the rule bridge and the spool
L.extend(['ltlog'])
L.append('mark shelf');start(120,2540,0)
for x,y in((305,2690),(545,2695),(785,2695)):L.extend(['down SpaceBar','wait .3','up SpaceBar','wait .1','ltwalk %d %d 1.6'%(x,y),'wait 2.2']);look()
for x in(1000,1100,1250):walk(x,2700,3);L.extend(['wait .6']);look()
L.extend(['cam 62 49 -22 90 -6 70 8','wait .5','shot bridge'])
walk(1480,2700,4);look();L.extend(['cam 63 50 -22 90 -4 60 4','wait .5','shot secret','nocam'])
L.append('mark spool');start(2150,900,-90);walk(2150,680,4);L.extend(['wait .4','down SpaceBar','wait .3','up SpaceBar','wait .1','ltwalk 2150 450 1.4','wait 2']);look();L.extend(['cam 68 36 -21 130 -12 80 7','wait .5','shot spool_ride'])
open(__file__.replace('make_light_extra.py','light_extra.txt'),'w').write('\n'.join(L+['quit'])+'\n')
