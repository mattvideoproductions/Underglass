# Gate for the audio lane. Helpers may run it, never edit it.
import json,sys,numpy as np
from scipy.io import wavfile
A=(__import__('os').environ.get('UG_ROOT','.')+'/Art/Export/audio/');M=json.load(open(A+'manifest.json'));NEED=json.load(open((__import__('os').environ.get('UG_ROOT','.')+'/Tools/audio/audio_list.json')));bad=0
have={m['name'] for m in M}
for n in NEED:
    if n not in have:print('MISSING',n);bad+=1
for m in M:
    e=[]
    try:r,x=wavfile.read(A+m['name']+'.wav')
    except Exception as z:print(m['name'],'UNREADABLE',z);bad+=1;continue
    if x.dtype!=np.int16:e.append('not 16 bit')
    x=x.astype(float)/32768;x=x if x.ndim>1 else x[:,None];d=len(x)/r;pk=20*np.log10(np.abs(x).max()+1e-9);rms=20*np.log10(np.sqrt((x**2).mean())+1e-9)
    if r!=48000:e.append('rate %d'%r)
    if pk>-0.9:e.append('peak %.1f'%pk)
    if pk<-14:e.append('too quiet %.1f'%pk)
    if abs(x.mean())>.004:e.append('dc')
    if m.get('loop'):
        k=int(.004*r);j=np.abs(x[0]-x[-1]).max();s=np.abs(np.diff(x,axis=0)).max()
        if j>max(.02,s*1.2):e.append('loop seam %.3f'%j)
        if d<8:e.append('loop short')
    else:
        if np.abs(x[:24]).max()>.12:e.append('starts with a click')
        if np.abs(x[-48:]).max()>.02:e.append('ends cut off')
        if d>14:e.append('long %.1f'%d)
    print('%-26s %6.2fs peak %6.1f rms %6.1f %s'%(m['name'],d,pk,rms,'FAIL '+', '.join(e) if e else 'ok'));bad+=bool(e)
print('RESULT','FAIL %d'%bad if bad else 'PASS',len(M));sys.exit(bad>0)
