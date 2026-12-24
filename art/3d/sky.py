"""High thin cloud (cirrus) for each time of day, and the Milky Way. Run: python sky.py OUTDIR"""
import numpy as np,sys
from scipy.ndimage import gaussian_filter,map_coordinates
from PIL import Image
def fbm(h,w,cell,rng,oct=6,ax=(1,1),g=.55):
    o=0; a=1; t=0
    for _ in range(oct):
        cy,cx=max(1.2,cell*ax[0]),max(1.2,cell*ax[1]); n=rng.standard_normal((int(h/cy)+8,int(w/cx)+8)); y,x=np.mgrid[0:h,0:w]; v=map_coordinates(gaussian_filter(n,.8),[y/cy+3,x/cx+3],order=3); o=o+a*v/v.std(); t+=a*a; a*=g; cell/=2
    return o/np.sqrt(t)
def cirrus(seed,h=340,w=1100):                 # ice cloud: fine threads combed out by the wind, curling at one end
    r=np.random.default_rng(seed); y,x=np.mgrid[0:h,0:w].astype('f8'); wx,wy=fbm(h,w,260,r,3),fbm(h,w,260,r,3); u=x+wx*46; v=y+wy*34+.00022*(x-w*.3)**2*np.sign(r.random()-.5)+x*.10
    big=fbm(h,w,190,r,4,(.6,1.5)); n=r.standard_normal((400,60)); fine=0
    for k,(cy,cx,a) in enumerate(((13,210,1),(6,130,.8),(3,80,.55))): t=gaussian_filter(np.random.default_rng(seed*9+k).standard_normal((int(3*h/cy)+30,int(2*w/cx)+30)),.7); fine=fine+a*map_coordinates(t/t.std(),[(v+h)/cy+4,(u+w*.3)/cx+4],order=3,mode='reflect')
    d=np.clip(big*.55+fine*.33-.10,0,None); e=np.clip(np.minimum(np.minimum(x,w-x)/(w*.26),np.minimum(y,h-y)/(h*.36)),0,1); e=e*e*(3-2*e); return 1-np.exp(-d*e*.85)
def milky(h=620,w=1100):
    r=np.random.default_rng(5); y,x=np.mgrid[0:h,0:w].astype('f8'); a=-.42; cx,cy=x-w/2,y-h*.46; s=(cx*np.cos(a)+cy*np.sin(a))/w; t=(-cx*np.sin(a)+cy*np.cos(a))/h+.03*fbm(h,w,240,r,3)
    core=np.exp(-(s-.05)**2/.05); g=np.exp(-(t/(.13+.05*core))**2)*(.42+.75*core); g*=np.clip(1+.38*fbm(h,w,110,r,6),.1,3); dust=1/(1+np.exp(-(fbm(h,w,150,r,6,(.6,1.3))*.9+1.5*np.exp(-((t-.012)/.045)**2)-1.05)*3)); g*=1-.80*dust*np.exp(-(t/.12)**2)
    e=np.clip(np.minimum(np.minimum(x,w-x)/(w*.12),np.minimum(y,h-y)/(h*.12)),0,1); al=np.clip(g*e*e*(3-2*e)*.42,0,1); c=np.array((.62,.70,1.))*(1-core[...,None]*.75)+np.array((1.,.80,.66))*core[...,None]*.75; return np.concatenate([c,al[...,None]],-1)
def moon(n=260):
    r=np.random.default_rng(12); y,x=np.mgrid[-1.06:1.06:n*1j,-1.06:1.06:n*1j]; d=np.hypot(x,y); z=np.sqrt(np.clip(1-d*d,0,1)); H=.5*fbm(n,n,26,r,5)
    sea=np.zeros((n,n))                          # the grey seas, roughly where ours has them
    for a,b,q in((-.38,-.42,.30),(.12,-.45,.20),(.36,-.22,.24),(.56,.02,.17),(-.52,.02,.36),(-.20,.36,.20),(.72,-.32,.11)): sea=np.maximum(sea,1/(1+np.exp((np.hypot(x-a,y-b)/q-1+.24*H)*5)))
    h=np.zeros((n,n)); ray=np.zeros((n,n))
    for i in range(150):
        a,b=r.uniform(-1,1,2); q=.010+.06*r.random()**6; e=np.hypot(x-a,y-b)/q; h+=q*(np.where(e<1,.9*(e*e-1),0)+.45*np.exp(-((e-1.05)/.22)**2))
    e=np.hypot(x+.10,y-.72); th=np.arctan2(y-.72,x+.10); ray=np.exp(-e/.30)*(.5+.5*np.cos(th*11+2*np.sin(th*3)))**3+np.exp(-(e/.05)**2)
    gy_,gx_=np.gradient(h+.004*H); c=.80+.05*H-.30*sea+.26*ray+(gx_*.6+gy_*.8)*6.5; c*=.60+.40*z**.45; al=np.clip((1-d)*n/2.12+.5,0,1); return np.concatenate([np.clip(c,0,1)[...,None]*(1.02,.99,.90),al[...,None]],-1)
def save(a,f): Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1'),'RGBA').save(f)
if __name__=='__main__':
    O=sys.argv[1]; COL=dict(day=(1,1,1,.62),dusk=(1,.60,.52,.72),night=(.42,.50,.74,.30))
    for i,seed in enumerate((3,8)):
        a=cirrus(seed)
        for t,(r,g,b,k) in COL.items(): save(np.concatenate([np.ones(a.shape+(3,))*(r,g,b),(a*k)[...,None]],-1),'%s/%s-cirrus%d.png'%(O,t,i))
    save(milky(),O+'/night-milky.png'); m=moon(); [save(m,O+'/%s-moon.png'%t) for t in('night','dusk')]
