"""Contact sheet of lab recordings: python view.py name [cols] -> out/name.png (side view, lambert)"""
import numpy as np,sys
from PIL import Image
name=sys.argv[1];cols=int(sys.argv[2]) if len(sys.argv)>2 else 8;b=open(f'out/{name}.bin','rb').read();nk,nt=np.frombuffer(b,'<i4',2);T=np.frombuffer(b,'<i4',nt*3,8).reshape(-1,3);X=np.frombuffer(b,'<f4',-1,8+nt*12).reshape(-1,nk,3)
idx=np.linspace(0,len(X)-1,cols*3).astype(int);W,H=300,260;sheet=Image.new('RGB',(W*cols,H*3))
for q,i in enumerate(idx):
    p=X[i];cx=(p[:,0].min()+p[:,0].max())/2;zb=0 if p[:,2].min()<200 else p[:,2].max()-230;s=1.05
    im=np.full((H,W,3),(38,42,50),np.uint8);im[H-15:]=(80,74,66);z=np.full((H,W),1e9)
    n=np.cross(p[T[:,1]]-p[T[:,0]],p[T[:,2]]-p[T[:,0]]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;c=p[T].mean(1);vis=n[:,1]<0
    u=((c[:,0]-cx)*s+W/2).astype(int);v=(H-15-(c[:,2]-zb)*s).astype(int);L=np.clip(n@np.array([-.4,-.6,.7]),0,1)
    for a in np.argsort(-c[:,1]):
        if vis[a] and 1<=u[a]<W-1 and 1<=v[a]<H-1: im[v[a]-1:v[a]+2,u[a]-1:u[a]+2]=(30+40*L[a],70+180*L[a],50+110*L[a])
    sheet.paste(Image.fromarray(im),((q%cols)*W,(q//cols)*H))
sheet.save(f'out/{name}.png')
