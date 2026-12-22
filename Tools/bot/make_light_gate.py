# writes Tools/bot/light_try.txt and light_gate.txt. tele / ltreset / ltshade only set the scene; every result is caused by keys
# (ltwalk presses the real W A S D, braking included). Spots are in frame coordinates.
import sys
L=[]
def walk(x,y,t=8):L.extend(['ltwalk %d %d %g'%(x,y,t),'expect ltthere 0 %g'%(t+1)])
def start(x,y,yaw,size=1):L.extend(['ltreset','size %g'%size,'tele %d %d -2740'%(4800+x,2600+y),'view %d -20 640'%yaw,'wait 1.5'])
def r1():start(350,2000,0);walk(720,2100);L.append('wait 1.5')
def r2():
    start(2560,1880,120);walk(2310,2075)
    for p in((2238,2093),(2163,2136),(2107,2203),(2118,2190)):walk(*p,t=4)
    L.append('wait .5');walk(1900,2150,5);L.append('wait 1.5')
def r3():
    start(2750,1150,-38)
    for p in((3131,775),(2983,410),(2665,178)):walk(*p);L.append('wait 1.5')
def r4():
    start(1000,800,180);L.extend(['down R','wait 5.5','up R','wait .5'])
    walk(700,840);walk(330,860);walk(230,1080);walk(90,1110,5);L.append('wait .6');walk(250,1150,5);walk(480,1240,5);L.append('wait 9');walk(1000,1300);walk(1080,800);walk(900,500,6)
    L.append('wait 4')
E1={1:['expect candle 1 2','expect door1 1 3'],2:['expect bud 1 2','expect steps .9 3'],3:['expect eyer 1 .5','expect eyeg 1 .5','expect eyeb 1 .5','expect door2 1 3'],4:['expect jam 1 .5','expect wax 1 4','expect sunin 1 1']}
ROOM={1:r1,2:r2,3:r3,4:r4};PIC={1:(49,53,-22,-42,-20,80),2:(81,53,-20,-142,-24,85),3:(66,39,-20,-42,-24,85),4:(64,27.5,-21,145,-16,85)}
def head():L.clear();L.extend(['exec r.ScreenPercentage 50','wait 4'])
def write(n):open(__file__.replace('make_light_gate.py',n),'w').write('\n'.join(L+['quit'])+'\n')
head()
for i in(1,2,3,4):L.append('mark r%d'%i);ROOM[i]();L.extend(E1[i]);L.extend(['ltlog','cam %g %g %g %g %g %g 14'%PIC[i],'wait 1','shot r%d'%i,'nocam'])
write('light_try.txt')
head()
for i in(1,2,3,4):
    for k in range(1,6):L.append('mark r%d_%d'%(i,k));ROOM[i]();L.extend(E1[i])
# a blocked beam does nothing, in every room
for i,blocked in((1,['expect nocandle 1']),(2,['expect nobud 1']),(3,['expect noeyes 1']),(4,['expect nowax 1'])):
    L.extend(['mark blocked%d'%i,'ltshade %d'%(i-1)]);ROOM[i]();L.extend(['wait 2']+blocked)
L.extend(['ltshade','ltlog']);write('light_gate.txt')
