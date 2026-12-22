"""cam(name, target_uu, azimuth_deg, elevation_deg, distance_uu, fov) -> bot lines that frame the target."""
import math
def cam(name,t,az,el,d,fov=30,shot=True):
    a,e=math.radians(az),math.radians(el)
    p=(t[0]+math.cos(a)*math.cos(e)*d,t[1]+math.sin(a)*math.cos(e)*d,t[2]+math.sin(e)*d)
    s='cam %.3f %.3f %.3f %.1f %.1f %d %.3f\n'%(p[0]/100,p[1]/100,p[2]/100,az+180,-el,fov,d/100)
    return s+('wait .25\nshot %s\n'%name if shot else '')
