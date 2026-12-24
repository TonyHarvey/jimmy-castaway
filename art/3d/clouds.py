"""Clouds as real volumes: a noise-carved density field with sunlight marched through it.
Channels saved per cloud: R sunlight reaching the eye, G skylight, B light through the thin edges, A opacity; then coloured for day, sunset and moonlight.
Run: python clouds.py WIDTH HEIGHT DEPTH OUTDIR index:seed:kind ...   (heap, bank or wisp; no kind gives the older, rounder cloud)   then sky.py for the high cloud and the Milky Way."""
import numpy as np,sys
from scipy.ndimage import gaussian_filter,shift
from PIL import Image
def noise(shape,cell,rng):                      # smooth random field with no grid direction in it, spread evenly over 0..1
    q=cell/2.6; n=[int(np.ceil(s/q))+8 for s in shape]; g=gaussian_filter(rng.standard_normal(n).astype('f4'),1.15); g/=g.std()
    c=[np.arange(s,dtype='f4')/q+3 for s in shape]
    for a in range(3):                          # one axis at a time, cubic
        x=c[a]; i=x.astype(int); f=(x-i).reshape([-1 if k==a else 1 for k in range(3)]); p=[np.take(g,i+k,axis=a) for k in(-1,0,1,2)]
        g=p[1]+.5*f*(p[2]-p[0]+f*(2*p[0]-5*p[1]+4*p[2]-p[3]+f*(3*(p[1]-p[2])+p[3]-p[0])))
    return .5+.5*np.tanh(g*.85)
def cloud(seed,W,H,D,kind='cumulus'):          # axes: y (down), x, z (towards the eye)
    rng=np.random.default_rng(seed); Y,X,Z=[a.astype('f4') for a in np.ogrid[0:H,0:W,0:D]]; base=H*.80; d=np.full((H,W,D),-9.,'f4')
    # billows: a few big towers, then smaller ones budding from their skins
    P=[]; n=rng.integers(5,8)
    for t in np.sort(rng.random(n)): r=H*(.17+.19*np.sin(np.pi*np.clip(t,.08,.92))*rng.uniform(.65,1.1)); P.append((W*(.17+.66*t),base-r*rng.uniform(.45,1.0),D*rng.uniform(.45,.55),r))
    for g in range(2):
        for(x,y,z,r) in list(P)[-(n if g==0 else n*4):]:
            for _ in range(4):
                a,b=rng.uniform(0,2*np.pi),rng.uniform(-.1,1.35); q=r*rng.uniform(.38,.60); P.append((x+np.cos(a)*np.cos(b)*r*.92,y-np.sin(b)*r*.92,z+np.sin(a)*np.cos(b)*r*.55,q))
    for(x,y,z,r) in P:
        if r<4: continue
        s=np.s_[max(0,int(y-r*1.6)):int(y+r*1.6)+1,max(0,int(x-r*1.6)):int(x+r*1.6)+1,max(0,int(z-r*1.6)):int(z+r*1.6)+1]; q=1-np.sqrt((X[:,s[1]]-x)**2+(Y[s[0]]-y)**2+(Z[:,:,s[2]]-z)**2)/r; d[s]=np.maximum(d[s],q)
    f=0; amp=1; c=H*.22
    for o in range(5): v=noise(d.shape,c,rng); f=f+amp*np.abs(2*v-1) ; amp*=.56; c*=.47     # billowy noise
    f=f/2.15; d=d+(f-.40)*.80; under=np.clip((Y-base+ (noise(d.shape,H*.2,rng)-.5)*H*.10)/(H*.10),0,3); d=d-under*.55; e=np.minimum(np.minimum(np.minimum(X,W-1-X)/(W*.06),np.minimum(Y,H-1-Y)/(H*.05)),np.minimum(Z,D-1-Z)/(D*.04)); d=np.where(e<1,d-(1-e)*.8,d)
    return np.clip(d*3.4,0,1)*np.clip(d*9,0,1)
def curl(shape,rng,H,k):                        # a swirling displacement, so edges are drawn out into threads instead of ending in knobs
    return [(noise(shape,H*.34,rng)-.5)*k+(noise(shape,H*.13,rng)-.5)*k*.45 for _ in range(3)]
def soft(seed,W,H,D,kind='heap'):               # heap: fair-weather cumulus with torn edges; bank: long, low and layered; wisp: a scrap being blown apart
    from scipy.ndimage import map_coordinates
    rng=np.random.default_rng(seed); Y,X,Z=np.mgrid[0:H,0:W,0:D].astype('f4'); u,v,w=X/W*2-1,(Y-H*.80)/(H*.80),Z/D*2-1; f=noise((H,W,D),H*.42,rng)
    if kind=='heap':
        cx=[(rng.uniform(-.62,.62),rng.uniform(.30,.55),rng.uniform(.35,.95)) for _ in range(6)]; top=np.max([h*np.exp(-((u-c)/r)**2*2.2) for c,r,h in cx],0)*np.clip(1.25-u*u*1.15,0,1); d=np.minimum((top+v)*1.7,(.02-v)*7+.25)-w*w*1.1+(f-.5)*.95; ero,fib=.62,.55
    elif kind=='bank':
        top=.20+.34*np.exp(-((u-rng.uniform(-.5,.5))/.34)**2)+.20*np.exp(-((u+rng.uniform(-.7,.7))/.22)**2); top=top*np.clip(1.15-u**4*1.2,0,1); d=np.minimum((top+v)*2.4,(-v)*8+.2)-w*w*.9+(f-.5)*.9; ero,fib=.60,.8
    else: d=.52-(u*u*1.0+((v+.42+.12*np.sin(u*3+seed))/.34)**2*.55+w*w*.8)+(f-.5)*1.5; ero,fib=.95,1.3
    a=0; amp=1.; c=H*.24
    for o in range(5): n=noise((H,W,D),c,rng); a=a+amp*(np.abs(2*n-1) if o<3 else n); amp*=.58; c*=.48
    a/=a.max()*.62; d=d-(a-.55)*ero; cy,cx_,cz=curl((H,W,D),rng,H,H*.16*fib); d=map_coordinates(d,[Y+cy*.6,X+cx_*1.3,Z+cz],order=1,mode='nearest')
    e=np.minimum(np.minimum(np.minimum(X,W-1-X)/(W*.09),np.minimum(Y,H-1-Y)/(H*.06)),np.minimum(Z,D-1-Z)/(D*.05)); d=np.where(e<1,d-(1-e)*.9,d); g=dict(heap=2.6,bank=2.0,wisp=1.15)[kind]
    return np.clip(d*g,0,1)**1.35*dict(heap=1.,bank=.85,wisp=.55)[kind]
def light(d,L,ext):                             # transmittance from the sun at direction L (y up, x right, z to the eye), by sweeping slices away from it
    H,W,D=d.shape; T=np.empty_like(d); cur=np.zeros((W,D),'f4'); sx,sz=L[0]/L[1],L[2]/L[1]
    for y in range(H): cur=shift(cur,(-sx,-sz),order=1,mode='constant') if y else cur; cur=cur*.9995+d[y]*ext*np.sqrt(1+sx*sx+sz*sz)*.5; T[y]=cur; cur=cur+d[y]*ext*np.sqrt(1+sx*sx+sz*sz)*.5
    return T
def render(d,L,H0):
    k=22./H0; tau=light(d,L,k); up=light(d,(0.001,1,0.001),k*.5); sun=.55*np.exp(-tau*.8)+.30*np.exp(-tau*.2)+.15*np.exp(-tau*.05); amb=np.exp(-gaussian_filter(up,2)*.55); H,W,D=d.shape; Tr=np.ones((H,W),'f4'); S=np.zeros((H,W),'f4'); A=S.copy(); B=S.copy()
    powder=1-np.exp(-gaussian_filter(d,1.2)*3.2)
    for z in range(D-1,-1,-1):
        a=1-np.exp(-d[:,:,z]*k*1.5); w=Tr*a; S+=w*sun[:,:,z]*(.55+.45*powder[:,:,z]); A+=w*amb[:,:,z]; Tr*=1-a
    al=1-Tr; e=1e-3; edge=np.exp(-d.sum(2)*k*.45); return np.stack([S/(al+e),A/(al+e),edge,al],-1)
SUN=dict(day=(-.55,.75,.45),dusk=(-.85,.30,.25),night=(.45,.80,.40))
COL=dict(day=((1.02,.99,.94),(.40,.58,.86),(.10,.10,.10),2.7,1.55),dusk=((1.15,.50,.24),(.30,.25,.50),(.50,.20,.06),2.1,1.6),night=((.33,.42,.62),(.05,.08,.18),(.08,.10,.16),1.15,1.5))     # sunlight, skylight, light through the edges, exposure, contrast
def shade(r,tod):
    s,a,e,al=[r[...,i:i+1] for i in range(4)]; C=COL[tod]; g=lambda t:np.array(t,'f4')[None,None]; s=np.clip(s*1.2,0,1.15)**C[4]
    return np.concatenate([1-np.exp(-C[3]*(g(C[0])*s+g(C[1])*(.22+.75*a)*.62+g(C[2])*e*.6)),al],-1)
if __name__=='__main__':
    W,H,D,out=*map(int,sys.argv[1:4]),sys.argv[4]
    for a in sys.argv[5:]:
        i,seed,*kind=a.split(':'); d=soft(int(seed),W,H,D,kind[0]) if kind else cloud(int(seed),W,H,D)
        for tod in SUN: Image.fromarray((np.clip(shade(render(d,SUN[tod],H),tod),0,1)*255).astype('u1'),'RGBA').save('%s/%s-cloud%s.png'%(out,tod,i))
