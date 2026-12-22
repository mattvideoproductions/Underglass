import re,subprocess,os
R=(__import__('os').environ.get('UG_ROOT','.')+'/');S=(__import__('os').environ.get('UG_SCRATCH','_scratch')+'/v3/');os.makedirs(S,exist_ok=True)
EXE=S+'vr.exe' if os.path.exists(S+'vr.exe') else R+'Tools/voice_render/out/voice_render.exe';A=R+'Art/Export/audio/'
def dur(f):return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
def starts(log,name):
    fr=[];base=0;last=None;out={};pend=[];ref=None
    for l in open(log,encoding='utf-8',errors='ignore'):
        m=re.match(r'\[[\d.:-]+\]\[\s*(\d+)\]',l)
        if not m:continue
        f=int(m.group(1))
        if last is not None and f<last-500:base+=1000
        last=f;F=base+f
        r=re.search(r'recording .*/(\w+)\.mp4',l)
        if r:pend.append((r.group(1),F))
        if 'recording closed' in l and pend:
            E=pend[-1][1]+dur(R+'Saved/UG/'+name+'/'+pend[-1][0]+'.mp4')*60;base=round((E-f)/1000)*1000;F=base+f
        t=re.search(r'bot: ok .* at t=([\d.]+)',l)
        if t and ref is None:ref=(F,float(t.group(1)))
    return pend,ref
import sys
def wav(name):
    o=S+name+'.wav'
    if not os.path.exists(o):subprocess.run([EXE,R+'Saved/UG/'+name+'/sound.log',o,'--bank',A+'wave2_bank.bin','--float','--bed',A+'amb_glasshouse_loop.wav','.16'],check=True)
    return o
if __name__=='__main__':
    for n in ('film3',):print(n,starts(R+'Saved/UG/logs/'+n+'.log',n) if os.path.exists(R+'Saved/UG/logs/'+n+'.log') else 'nolog');wav(n)
