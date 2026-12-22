# Docs/TOUCH_TABLE.md from the scan logs. usage: table.py <list.log> <before.log> <after.log>...
import sys,re,collections
info={}
for l in open(sys.argv[1],errors='ignore'):
    if 'TL|' in l:
        n,c,cls,stuff,path,solid,mat,at,size=l.split('TL|')[1].strip().split('|')
        info[n]=dict(n=int(c),cls=cls,stuff=stuff,path=float(path),solid=solid=='1',mat=mat)
def load(files):
    R=collections.defaultdict(dict)
    for f in files:
        for l in open(f,errors='ignore'):
            if 'TR|' in l:
                n,t,reach,mv,turn,scale,says,hid,wet=l.split('TR|')[1].strip().split('|')
                R[n][t]=(int(reach),float(mv),float(turn),float(scale),int(says),int(hid),float(wet))
    return R
before=load([sys.argv[2]]);after=load(sys.argv[3:])
SHADER=re.compile('Grass|Fern|Clover|Ivy|Broadleaf|Moss|Dandelion|Mint|Strawberry')
def cell(r):
    reach,mv,turn,scale,says,hid,wet=r
    if mv>3 or turn>3 or scale>.02 or hid:return 'A'
    if says>0:return 'w'
    return 'D' if reach else '-'
exec(open(__file__.replace('table.py','parts.py')).read())
def verdict(n,R):
    n=parent(n) if parent(n) in info else n
    c=[cell(r) for r in R.get(n,{}).values()]
    shader='flora' in info[n]['mat'] and SHADER.search(n)
    if 'A' in c or shader:return 'alive*' if 'A' not in c else 'alive'
    if 'w' in c:return 'weak'
    if 'D' in c:return 'dead'
    return 'unreached'
COLS=['slow','fast','jump','launch','clench','catch','puddle','honey','frost','glow','size06','size2','size4']
near=[n for n in info if info[n]['path']<=400]
def share(R):
    v=[verdict(n,R) for n in near];ev=[x for x in v if x!='unreached'];d=sum(x=='dead' for x in ev)
    return d,len(ev),100*d/max(1,len(ev)),len(v)-len(ev)
o=['# TOUCH TABLE: everything in the level against everything a player tries','',
'Made by `Tools/art/touch/scan.py` + `table.py` from real key presses in the game (the placing is a word, the try is not).','',
'- **A** the thing itself moved, turned, deformed or broke (measured on its transform, visibility or surface data)',
'- **w** it only answered with its own material sound',
'- **D** the jelly reached it and it did nothing of its own (only the jelly\'s trail)',
'- **-** this try never got to it (blocked, too high, or the run fell short)',
'- verdict **alive\\*** : bends in the shader when the jelly is near (M_Flora push), which the probe cannot measure','',
'%d kinds of mesh in the level, all listed. One instance of each is tried: the one nearest the main path. A piece of an animal or plant shares the row result of the whole it belongs to; meshes over 2600 uu from the path (roof, outer hedge) are not tried.'%len(info),'']
for label,R in(('Before (old behaviour only)',before),('After',after)):
    d,t,p,u=share(R);o.append('%s: **%d of %d dead within 400 uu of the path (%.0f %%)**, %d there never reached.'%(label,d,t,p,u))
o+=['','| Mesh | count | class | uu from path | before | after | '+' | '.join(COLS)+' |','|'+'---|'*(6+len(COLS))]
for n in sorted(info,key=lambda n:info[n]['path']):
    i=info[n];r=after.get(parent(n) or n,{})
    o.append('| %s | %d | %s | %d | %s | %s | '%(n.replace('SM_',''),i['n'],i['cls'],i['path'],verdict(n,before),verdict(n,after))+' | '.join(cell(r[c]) if c in r else ' ' for c in COLS)+' |')
open('Docs/TOUCH_TABLE.md','w').write('\n'.join(o)+'\n')
for l,R in(('before',before),('after',after)):print(l,'dead %d/%d = %.0f%% unreached %d'%share(R))
print('dead after:',[n for n in near if verdict(n,after)=='dead']);print('unreached:',[n for n in near if verdict(n,after)=='unreached'])
