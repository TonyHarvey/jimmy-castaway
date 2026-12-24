"""Clothes cut from the body in a neutral pose, then draped: the garment follows the bones into the pose and settles under gravity on the real body shape.
A small position-based cloth solver in numpy. The same vertices are used in every pose, so weave, print and folds stay put between frames."""
import numpy as np, bpy
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from sdf import *
class Pts(SDF):
    """The modeller's shapes evaluated at loose points instead of on a grid: the distance from cloth to body."""
    def __init__(s,p): s.g=[p[:,0],p[:,1],p[:,2]]; s.d=np.full(len(p),1.,np.float32); s.c=np.zeros((len(p),3),np.float32)
    def _box(s,lo,hi,pad): return slice(None),s.g
    def field(s,f,col=None,k=.01,op='add'): s._mix(slice(None),f(*s.g),col,k,op); return s
def dist(body,p,e=.004):
    n=len(p); q=np.concatenate([p]+[p+e*np.eye(3)[i] for i in range(3)]); S=Pts(q); body(S); d=S.d.reshape(4,n); g=(d[1:]-d[0]).T/e; return d[0],g/(np.linalg.norm(g,axis=1)[:,None]+1e-9)
def push(body,p,gap,most=.03):
    """Move points that are in the body, or closer to it than gap, out to the gap."""
    gap=np.broadcast_to(gap,len(p)); S=Pts(p); body(S); i=np.where(S.d<gap)[0]
    if len(i): dd,n=dist(body,p[i]); p=p.copy(); p[i]+=n*np.clip(gap[i]-dd,0,most)[:,None]
    return p,i
def clip(v,f,s):
    """Cut a triangle mesh along s=0 and keep s<0."""
    v=list(map(np.asarray,v)); s=list(s); new={}; out=[]
    def mid(a,b):
        k=(min(a,b),max(a,b))
        if k not in new: t=s[a]/(s[a]-s[b]); t=min(max(t,.02),.98); new[k]=len(v); v.append(v[a]+(v[b]-v[a])*t); s.append(0.)
        return new[k]
    for a,b,c in f.tolist():
        i=[s[a]<0,s[b]<0,s[c]<0]; n=sum(i)
        if n==3: out.append((a,b,c))
        elif n:
            while not(i[0]!=i[1] and i[0]!=i[2]): a,b,c=b,c,a; i=i[1:]+i[:1]
            p,q=mid(a,b),mid(a,c)
            if n==1: out.append((a,p,q))
            else: out+=[(p,b,c),(p,c,q)]
    v=np.array(v); f=np.array(out); u,inv=np.unique(f,return_inverse=True); return v[u],inv.reshape(-1,3)
def biggest(v,f):
    from scipy.sparse.csgraph import connected_components
    n=len(v); A=csr_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),(n,n)); _,l=connected_components(A,False); k=np.bincount(l).argmax(); f=f[l[f[:,0]]==k]; u,inv=np.unique(f,return_inverse=True); return v[u],inv.reshape(-1,3)
def edges(f):
    e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); o=np.concatenate([f[:,2],f[:,0],f[:,1]]); k=np.lexsort((e[:,1],e[:,0])); e,o=e[k],o[k]; same=(e[1:]==e[:-1]).all(1); i=np.where(same)[0]
    first=np.r_[True,~same]; uni=e[first]; cnt=np.diff(np.r_[np.where(first)[0],len(e)]); return uni,np.c_[o[i],o[i+1]],np.unique(uni[cnt==1])
def slerp(a,b,t):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); w=np.arccos(np.clip(a@b,-1,1)); 
    if w<1e-4: return b
    if w>3.1: a=unit(a+V(0,-.05,0)); w=np.arccos(np.clip(a@b,-1,1))
    return (np.sin((1-t)*w)*a+np.sin(t*w)*b)/np.sin(w)
def unit(v): return v/np.linalg.norm(v)
def turn(a,b):
    """Smallest rotation that takes direction a to direction b."""
    a,b=unit(a),unit(b); c=np.cross(a,b); s=np.linalg.norm(c); 
    return np.eye(3) if s<1e-7 else rot(c/s,np.degrees(np.arctan2(s,a@b)))
class Garment:
    """cut(v,B) -> signed value, negative where there is cloth; B is the neutral skeleton."""
    def __init__(s,body,B,cut,off=.018,res=.0125,box=((-.75,-.45,-.62),(.75,.45,.80)),ease=(.02,.03),pin=None,gap=.0045):
        G=SDF(*box,res); body(G,B); d=G.d-off; v,f,_,_=marching_cubes(d.astype(np.float32),0); v=v*res+G.lo; f=f[:,::-1]
        for _ in range(12):                                     # even the triangles out, staying on the surface
            e,_,_=edges(f); n=len(v); A=csr_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)); w=A.dot(v)/np.asarray(A.sum(1)); dd,g=dist(lambda S:body(S,B),w); v=w-g*(dd-off)[:,None]
        v,f=clip(v,f,cut(v)); s.v0,s.f=biggest(v,f); s.B=B; s.body=body; s.off=off; s.gap=gap(s.v0) if callable(gap) else gap
        s.e,s.b,s.rim=edges(s.f); v=s.v0; s.W=s.weights(v); d=v[s.e[:,1]]-v[s.e[:,0]]; s.L=np.linalg.norm(d,axis=1); s.Lb=np.linalg.norm(v[s.b[:,1]]-v[s.b[:,0]],axis=1)
        up=np.abs(d[:,2])/(s.L+1e-9); s.L=s.L*(1+ease[1]*up+ease[0]*(1-up)); s.pin=np.zeros(len(v)) if pin is None else pin(v); s.nr=np.linalg.norm(v[s.rim][:,None]-0,axis=2)[:,0]
        s.hem=cKDTree(v[s.rim]).query(v)[0]; C=np.r_[s.e,s.b]; n=len(v); m=len(C); i=np.arange(m)
        s.C=C; s.deg=np.bincount(C.ravel(),minlength=n).astype(float); s.S=csr_matrix((np.r_[np.ones(m),-np.ones(m)],(np.r_[C[:,0],C[:,1]],np.r_[i,i])),(n,m)); s.R=np.r_[s.L,s.Lb]
    def weights(s,v):
        """Which bone each point follows, blended across the joints."""
        B=s.B; D=[]
        for n,(a,b) in B['bones'].items():
            ba=b-a; h=np.clip((v-a)@ba/(ba@ba),0,1); d=np.linalg.norm(v-a-h[:,None]*ba,axis=1)
            D.append(d-(.13 if n=='trunk' else 0)+(.05 if n[:2] in('ua','th') and False else 0))
        D=np.stack(D,1); D-=D.min(1)[:,None]; w=np.exp(-(D/.030)); w/=w.sum(1)[:,None]; return w
    def carry(s,K):
        out=np.zeros_like(s.v0)
        for i,(n,(a,b)) in enumerate(K['bones'].items()):
            a0,b0=s.B['bones'][n]; R=K['RL']@s.B['RL'].T; R=turn(R@(b0-a0),b-a)@R if n!='trunk' else R; out+=s.W[:,i:i+1]*((s.v0-a0)@R.T+a)
        return out
    def drape(s,path,grav=V(0,0,-1),settle=60,bend=.05,g=.00022):
        """path(t) gives the skeleton on the way from neutral (0) to the pose (1)."""
        x=s.v0.copy(); vel=np.zeros_like(x); last=s.carry(path(0.)); T=np.r_[np.linspace(.1,1,10),np.ones(settle)]; K=None; m=len(s.L); fixed=s.pin>.99
        for k,t in enumerate(T):
            if t<1 or K is None or k==9: K=path(t); now=s.carry(K); x=x+now-last; last=now
            old=x.copy(); vel*=.90; x=x+vel+grav*g; home=now
            for it in range(8):
                d=x[s.C[:,1]]-x[s.C[:,0]]; l=np.linalg.norm(d,axis=1)+1e-9; st=l-s.R; w=np.where(st>0,.5,.22); w[m:]=np.where(st[m:]>0,.02,bend); x=x+1.7*s.S.dot(d*(st/l*w)[:,None])/s.deg[:,None]; x=x+(home-x)*s.pin[:,None]*.6
            x,i=push(lambda S:s.body(S,K),x,s.gap); vel=np.clip(x-old,-.01,.01); vel[i]*=.35
            if t<1: vel*=.3
        return push(lambda S:s.body(S,K),x,s.gap,1.)[0]
    def mesh(s,x,name,mat,col,thick=.007):
        o=mkmesh(name,x,s.f,mat,col,attrs=dict(hem=s.hem)); a=o.data.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',s.v0.astype(np.float32).ravel())
        m=o.modifiers.new('s','SUBSURF'); m.levels=m.render_levels=1; m=o.modifiers.new('t','SOLIDIFY'); m.thickness=thick; m.offset=-.2; return o
