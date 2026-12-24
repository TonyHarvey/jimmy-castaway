"""Campfire flames: a looping sheet of rolling, licking fire on a transparent ground, added to out/items as "flame". Run: python fire.py [draft.png]"""
import sys,os,json,numpy as np; from PIL import Image; from scipy.ndimage import map_coordinates,gaussian_filter
HERE=os.path.dirname(os.path.abspath(__file__)); W,H,N=230,330,24; r=np.random.default_rng(7)
def field(cx,cy,reps):                         # noise that repeats going up, so it can scroll for ever
    h=reps*cy; g=gaussian_filter(r.standard_normal((cy,cx)),(.75,.75),mode='wrap'); return g/g.std()
A,B,C,E=field(9,8,1),field(14,16,1),field(24,28,1),field(7,6,1); y,x=np.mgrid[0:H,0:W].astype('f8'); u=(x-W/2)/(W/2); v=1-y/H    # v: 0 at the logs, 1 at the top
def at(F,U,V,s): return map_coordinates(F,[(V%1)*F.shape[0],(U*.5+.5+s)%1*F.shape[1]],order=3,mode='grid-wrap')
fr=[]
for k in range(N):
    t=k/N; sway=.16*np.sin(2*np.pi*(t-v*.9))*v+.07*np.sin(2*np.pi*(2*t-v*1.7)+1)*v; q=u-sway+.10*v*at(E,u*.6,v*.5-t,.2); w=v**.85
    n=at(A,q*.8,v*.55-t,0)*.50+at(B,q*.9,v*.75-t*2,.3)*.34+at(C,q,v*1.0-t*3,.6)*.20
    tongues=np.log(np.sum([np.exp(9*hh*np.exp(-((q-c-.05*np.sin(2*np.pi*(t+c*3)))/s)**2)) for c,s,hh in((-.46,.22,.40),(-.14,.27,.86),(.20,.25,.68),(.50,.19,.34))],0))/9-.15
    d=(tongues*(1+.20*np.sin(2*np.pi*(t+q)))-v)*2.5+n*(.20+.75*w)+.10; d=np.where(v<.05,d*(v/.05)**.5,d); e=np.clip((1-np.abs(u))/.18,0,1)*np.clip((1-v)/.12,0,1); d=d*e
    a=np.clip(d*1.9,0,1); a=a*a*(3-2*a); h=np.clip(d*.42*(1-.55*v)+.10-.10*v,0,1)[...,None]
    P=[(0,(150,18,4)),(.22,(226,58,8)),(.45,(255,124,20)),(.70,(255,196,64)),(1.,(255,246,196))]; c=np.stack([np.interp(h[...,0],[p for p,_ in P],[z[i] for _,z in P]) for i in range(3)],-1)
    fr.append(Image.fromarray(np.dstack([c,a*255*(.62+.38*np.clip(d,0,1))]).astype('u1'),'RGBA'))
S=Image.new('RGBA',(W*N,H)); [S.paste(f,(i*W,0)) for i,f in enumerate(fr)]
if len(sys.argv)>1: b=Image.new('RGB',(W*8,H),(16,22,54)); [b.paste(f,(i*W,0),f) for i,f in enumerate(fr[::3])]; b.save(sys.argv[1])
else:
    O=os.path.join(HERE,'out'); S.save(O+'/items-flame.webp',quality=80,method=6); J=json.load(open(O+'/items.json')); J['flame']=dict(src='items-flame.webp',frames=N,fps=20,w=W,h=H,anchor=[W/2,H-6],scale=.2); json.dump(J,open(O+'/items.json','w')); print(os.path.getsize(O+'/items-flame.webp'))
