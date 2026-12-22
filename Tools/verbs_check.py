# Pass/fail table for the verbs, read from the game's own log.
import csv,sys
R=list(csv.DictReader(open((__import__('os').environ.get('UG_ROOT','.')+'/Saved/UG/verbs/log.csv'))));S={}
for r in R:S.setdefault(r['mark'],[]).append({k:(float(v) if k!='mark' else v) for k,v in r.items()})
bad=0
def row(n,v,lo,hi):
    global bad;ok=lo<=v<=hi;bad+=not ok;print('%-40s %9.2f [%8.2f,%8.2f] %s'%(n,v,lo,hi,'PASS' if ok else 'FAIL'))
g=lambda m,k,f:f(x[k] for x in S[m]);last=lambda m,k:S[m][-1][k];sp=lambda x:(x['vx']**2+x['vy']**2+x['vz']**2)**.5
row('rest: speed',sp(S['rest'][-1]),0,6);row('rest: height',last('rest','h'),62,92)
row('roll: top speed',g('roll','vx',max),700,900);t0=S['roll'][0]['t'];row('roll: time to 600',next((x['t']-t0 for x in S['roll'] if x['vx']>600),99),.2,1.2)
row('coast: distance',last('coast','x')-S['coast'][0]['x'],60,900)
row('jump: rise',g('jump','z',max)-S['jump'][0]['z'],190,320);row('jump: lands again',last('jump','touch'),20,642)
row('props: jelly keeps going',last('props','x'),500,3000)
row('climb: height gained',g('climb','z',max)-S['climb'][0]['z'],250,700);row('wallrest: does not drop like a stone',S['wallrest'][0]['z']-last('wallrest','z'),-50,330)
row('hang: still up at end',last('hang','z'),300,420);row('hang: anchors',last('hang','anch'),20,642);row('drop: falls when released',last('drop','z'),0,90)
row('puddle: flat',g('puddle','h',min),5,36);row('puddle: volume',last('puddle','vol'),.88,1.12);row('reform: height',last('reform','h'),60,95)
row('launch: rise',g('launch','z',max)-S['launch'][0]['z'],380,1700)
al=[x for r in S.values() for x in r];row('all: volume low',min(x['vol'] for x in al),.7,1.1);row('all: volume high',max(x['vol'] for x in al),.9,1.25);row('all: solve+contact+skin ms avg',sum(x['solve']+x['contact']+x['skin'] for x in al)/len(al),0,6);row('all: worst ms',max(x['solve']+x['contact']+x['skin'] for x in al),0,16)
print('PASS' if not bad else 'FAIL (%d)'%bad);sys.exit(bad>0)
