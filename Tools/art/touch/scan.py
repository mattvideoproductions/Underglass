# Writes the bot scripts that try everything on everything. usage: scan.py <list.log> <after|before>
import sys,re
names=[l.split('TL|')[1].split('|')[0] for l in open(sys.argv[1],errors='ignore') if 'TL|' in l]
mode=sys.argv[2]
exec(open(__file__.replace('scan.py','parts.py')).read())
info={l.split('TL|')[1].split('|')[0]:float(l.split('TL|')[1].split('|')[4]) for l in open(sys.argv[1],errors='ignore') if 'TL|' in l}
names=[n for n in names if not parent(n) and info[n]<2600]
# name: (standing run-up in uu, key script). Every try is made with the real keys; only the placing is a word.
def keys(t):
    return {'slow':['tap W .1','wait .2','tap W .1','wait .2','down W','wait .2','up W','wait .2'],
            'fast':['down W','wait .6','up W','wait .25'],
            'jump':['down W','wait .12','tap SpaceBar .12','wait .55','up W','wait .2'],
            'launch':['down RightMouseButton','wait .2','aim .2','tap SpaceBar .05','wait .1','up RightMouseButton','wait .8'],
            'clench':['down W','wait .1','up W','down R','wait .35','up R','wait .15'],
            'catch':['down E','down W','wait .5','up W','wait .15','up E','wait .1'],
            'puddle':['down Q','down W','wait .8','up W','up Q','wait .2']}[t]
tries=[('slow',1,0,40),('fast',1,0,260),('jump',1,0,110),('launch',1,0,300),('clench',1,0,8),('catch',1,0,60),('puddle',1,0,30),
       ('honey',1,1,90),('frost',1,2,90),('glow',1,3,90),('size06',.6,0,60),('size2',2,0,120),('size4',4,0,200)]
if mode=='before':tries=[t for t in tries if t[0] in('slow','fast','jump','clench')]
chunks=int(sys.argv[3]) if len(sys.argv)>3 else 1
for c in range(chunks):
    part=names[c::chunks]
    o=['exec r.ScreenPercentage 30','exec r.Lumen.DiffuseIndirect.Allow 0','exec r.Lumen.Reflections.Allow 0','exec r.Shadow.Virtual.Enable 0','wait 2']
    if mode=='before':o.append('touchoff')
    for name,size,ess,run in tries:
        o+=['size %s'%size,'wait %s'%(0 if size==1 else 1.5)]
        for n in part:
            o+=['touchgo %s %d'%(n,run),'essence %d 30'%ess,'wait .2']+keys(name if name in('slow','fast','jump','launch','clench','catch','puddle') else 'fast')+['touchend '+name]
        o+=['size 1','wait 1']
    o+=['probe touchms','quit']
    open('Tools/bot/touch_scan_%s%d.txt'%(mode,c),'w').write('\n'.join(o)+'\n')
print(len(names),'things',len(tries),'tries',chunks,'chunks')
