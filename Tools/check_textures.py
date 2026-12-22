"""Gate: tileable surface sets. python Tools/check_textures.py [name ...]"""
import sys,os,re
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
root=os.path.join(os.path.dirname(__file__),'..');names=sys.argv[1:] or [m.group(1) for m in re.finditer(r'^\| (\w+) \| \d+ \|',open(os.path.join(root,'Docs/SURFACES.md')).read(),re.M)]
bad=0
def load(p): return np.asarray(Image.open(p)).astype(np.float32)
for n in names:
    d=os.path.join(root,'Art/Textures',n);err=[];info=''
    try:
        for s in('BC','N','ORM','H'):
            im=load(f'{d}/{n}_{s}.png');
            if im.shape[:2]!=(4096,4096):err.append(f'{s} size {im.shape[:2]}');continue
            a=im if im.ndim==2 else im[...,:3].mean(-1);r=a.max()-a.min()+1e-6
            for ax in(0,1):
                g=np.abs(np.diff(a,axis=ax)).mean();w=np.abs(np.take(a,0,ax)-np.take(a,-1,ax)).mean()
                if w>g*2.2+1e-3:err.append(f'{s} seam axis{ax} {w/g:.1f}x')
            if s=='BC':
                m=im[...,:3].mean()/255;sd=a.std()/255;hf=np.abs(np.diff(a,axis=1)).mean()/255;info=f'mean {m:.2f} sd {sd:.3f} fine {hf:.4f}'
                if not .03<m<.85:err.append('BC brightness');
                if sd<.02:err.append('BC flat')
                if hf<.004:err.append('BC blurry')
            if s=='N' and not(abs(im[...,0].mean()-127.5)<6 and abs(im[...,1].mean()-127.5)<6 and im[...,2].mean()>180):err.append('N not a normal map')
            if s=='ORM' and im[...,1].std()/255<.02:err.append('roughness flat')
    except Exception as e:err.append(str(e))
    print(f'{n:12s} {"PASS" if not err else "FAIL"} {info} {"; ".join(err)}');bad+=bool(err)
print('PASS' if not bad else f'FAIL ({bad})');sys.exit(bool(bad))
