"""Write a capture script: each row = name tx ty tz azimuth elevation distance fov [wait]. The camera sits at that angle from the target and looks at it."""
import sys,math
out=['wait 5']
for l in open(sys.argv[1]):
    p=l.split('#')[0].split()
    if not p:continue
    if len(p)<8:out.append(l.strip());continue
    n=p[0];tx,ty,tz,az,el,d,f=map(float,p[1:8]);a,e=math.radians(az),math.radians(el)
    out+=['cam %.2f %.2f %.2f %.1f %.1f %.0f %.2f'%(tx+d*math.cos(a)*math.cos(e),ty+d*math.sin(a)*math.cos(e),tz+d*math.sin(e),az+180,-el,f,d),'wait '+(p[8] if len(p)>8 else '1.6'),'shot '+n]
open(sys.argv[2],'w').write('\n'.join(out+['quit',''])) 
