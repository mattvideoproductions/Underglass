"""Builds the jelly's simulation body and render skin. Output: Content/Data/gel.bin
sim: icosphere L3 surface (642) + interior shells, Delaunay tets. skin: Loop subdivision L5 (10242) weights over the sim surface."""
import numpy as np, sys, os, struct
from scipy.spatial import Delaunay
from scipy.sparse import csr_matrix, identity
def ico():
    t=(1+5**.5)/2
    v=np.array([[-1,t,0],[1,t,0],[-1,-t,0],[1,-t,0],[0,-1,t],[0,1,t],[0,-1,-t],[0,1,-t],[t,0,-1],[t,0,1],[-t,0,-1],[-t,0,1]],float)
    f=np.array([[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]])
    return v/np.linalg.norm(v,axis=1,keepdims=True),f
def split(nv,f):
    e={};nf=[]
    def mid(a,b):
        k=(min(a,b),max(a,b))
        if k not in e:e[k]=nv+len(e)
        return e[k]
    for a,b,c in f:
        x,y,z=mid(a,b),mid(b,c),mid(c,a); nf+= [[a,x,z],[b,y,x],[c,z,y],[x,y,z]]
    return e,np.array(nf)
def loop(nv,f):
    e,nf=split(nv,f); opp={k:[] for k in e}; nb=[set() for _ in range(nv)]
    for t in f:
        for i in range(3):
            a,b,c=t[i],t[(i+1)%3],t[(i+2)%3]; opp[(min(a,b),max(a,b))].append(c); nb[a].add(b); nb[b].add(a)
    r,c,w=[],[],[]
    for i in range(nv):
        n=len(nb[i]); b=(5/8-(3/8+np.cos(2*np.pi/n)/4)**2)/n
        r.append(i);c.append(i);w.append(1-n*b)
        for j in nb[i]: r.append(i);c.append(j);w.append(b)
    for (a,b),i in e.items():
        for j,x in ((a,3/8),(b,3/8),(opp[(a,b)][0],1/8),(opp[(a,b)][1],1/8)): r.append(i);c.append(j);w.append(x)
    return csr_matrix((w,(r,c)),shape=(nv+len(e),nv)),nf
v,f=ico()
for _ in range(3):
    e,nf=split(len(v),f); m=np.zeros((len(e),3))
    for (a,b),i in e.items(): m[i-len(v)]=v[a]+v[b]
    v=np.vstack([v,m/np.linalg.norm(m,axis=1,keepdims=True)]); f=nf
def fib(n,r,ph):
    i=np.arange(n)+.5; z=1-2*i/n; a=np.pi*(1+5**.5)*i+ph; s=np.sqrt(1-z*z); return r*np.c_[s*np.cos(a),s*np.sin(a),z]
P=np.vstack([v,fib(260,.81,.3),fib(120,.59,1.1),fib(44,.36,2.),fib(10,.14,0),[[0,0,0]]])
T=Delaunay(P+np.random.default_rng(1).normal(0,1e-5,P.shape)).simplices
vol=np.einsum('ij,ij->i',np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),P[T[:,3]]-P[T[:,0]])/6
T[vol<0]=T[vol<0][:,[0,2,1,3]]; vol=abs(vol)
el=np.max([np.linalg.norm(P[T[:,a]]-P[T[:,b]],axis=1) for a in range(4) for b in range(a)],axis=0)
keep=vol/el**3>.004; T=T[keep]; print('tets',len(T),'dropped',(~keep).sum(),'volume kept',vol[keep].sum()/(4/3*np.pi))
# greedy colouring so tets of one colour share no vertex
col=-np.ones(len(T),int); used=[set() for _ in P]
for i,t in enumerate(T):
    s=set().union(*[used[k] for k in t]); c=0
    while c in s:c+=1
    col[i]=c
    for k in t: used[k].add(c)
o=np.argsort(col,kind='stable'); T=T[o]; cnt=np.bincount(col); print('colours',len(cnt),cnt)
S=identity(len(v),format='csr'); sf=f; n=len(v)
for _ in range(2):
    M,sf=loop(n,sf); S=M@S; n=M.shape[0]
S=S.tocsr(); S.sort_indices(); print('skin',n,'tris',len(sf),'weights',S.nnz)
out=os.path.join(os.path.dirname(__file__),'..','Content','Data'); os.makedirs(out,exist_ok=True)
with open(os.path.join(out,'gel.bin'),'wb') as h:
    h.write(struct.pack('<8i',0x4C4547,len(P),len(v),len(T),len(cnt),n,len(sf),S.nnz)); h.write(struct.pack('<i',len(f)))
    for a,t in ((P,'<f4'),(T,'<i4'),(np.r_[0,np.cumsum(cnt)],'<i4'),(f,'<i4'),(sf,'<i4'),(S.indptr,'<i4'),(S.indices,'<i4'),(S.data,'<f4')): h.write(np.ascontiguousarray(a).astype(t).tobytes())
