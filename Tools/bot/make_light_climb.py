# writes Tools/bot/light_climb.txt: the leaf steps of room two and, after room four, the vine up to the terrace. Keys only
import math
L=['exec r.ScreenPercentage 50','wait 4']
def walk(x,y,t=8):L.extend(['ltwalk %d %d %g'%(x,y,t),'expect ltthere 0 %g'%(t+1)])
def hop(x,y):L.extend(['down SpaceBar','wait .3','up SpaceBar','wait .1','ltwalk %d %d 1.6'%(x,y),'wait 2.2','probe ltz','ltlog'])
def start(x,y,yaw):L.extend(['ltreset','size 1','tele %d %d -2740'%(4800+x,2600+y),'view %d -20 640'%yaw,'wait 1.5'])
L.append('mark leaves')
start(2560,1880,120)
for p in((2310,2075),(2238,2093),(2163,2136),(2118,2190),(1900,2150),(2830,1930)):walk(*p,t=5)
L.append('expect steps .9 3');hop(2600,1740);hop(2330,1570);hop(2050,1545);L.extend(['cam 72 44 -22 40 -8 80 9','wait .5','shot leaves','nocam'])
L.extend(['wait 1','mark vine'])
start(1000,800,180);L.extend(['down R','wait 5.5','up R','wait .5'])
for p in((700,840),(330,860),(230,1080),(90,1110)):walk(*p)
L.append('wait .6');walk(250,1150,5);walk(480,1240,5);L.append('wait 9');walk(1000,1300);walk(1080,800);walk(900,500,6);L.extend(['wait 4','expect sunin 1 2','wait 4','cam 53 16 -16 90 8 70 9','wait 1','shot vine_wall','nocam'])
L.extend(['down R','wait 9','up R','wait .5','view -90 -20 640'])
walk(620,500);walk(525,150);walk(550,20)
for i in range(19):hop(550+200*math.cos(math.radians(90+120*i)),-400+200*math.sin(math.radians(90+120*i)))
L.extend(['cam 62 14 -5 135 10 70 16','wait .5','shot vine_top','quit'])
open(__file__.replace('make_light_climb.py','light_climb.txt'),'w').write('\n'.join(L)+'\n')
