"""The acting between and inside the poses, built from poses.json.
<pose>-in   how he gets into a held pose from standing (or sitting): anticipation, the move, a small overshoot
<pose>-act  small business while a pose is held: weight on to the other hip, then a look over at the viewer
<pose>-br   breathing, for lying down
Extra parameters on top of the game's: turn, nod (head, degrees), look (eyes, degrees), lid, sway (beard or long hair), hx (hips sideways), roll (chest), br (breath)."""
import os,json,copy
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); P=json.load(open(HERE+'/poses.json')); F0=lambda n:P[n]['frames'][0]
SEATED=('sit','drink','write','uke'); GUESTS=('nod','shrug')
def mix(a,b,k): return {q:([a[q][i]+(b[q][i]-a[q][i])*k for i in range(len(b[q]))] if isinstance(b[q],list) else b[q] if b[q] is None or a.get(q) is None else a[q]+(b[q]-a[q])*k) for q in b}
def add(o,**x):
    o=copy.deepcopy(o)
    for k,v in x.items(): o[k]=(o.get(k) or 0)+v if k in('lean','head','hip','dy') else v
    return o
def intro(n):
    a,b=F0('sit' if n in SEATED and n!='sit' else 'stand'),F0(n)
    if n=='sit':
        c=add(a,lean=.42,head=-.1); c.update(ll=[.95,-.50],rl=[.85,-.55],la=[-.5,.1],ra=[-.4,.2]); d=mix(c,b,.55); d.update(la=[-.75,-.55],ra=[-.65,-.45]); d['lean']=.12
        return [dict(c,hip=-30,lid=.3,sway=-.03),dict(d,hip=-20,lid=.5,sway=.05),dict(add(b,lean=-.09,head=.10),lid=.7,sway=-.03)]
    return [dict(mix(a,b,.24),lid=.35,sway=-.035,roll=-1.5),dict(mix(a,b,.68),lid=.45,sway=-.055,roll=1),dict(mix(a,b,1.09),sway=.035)]
HEADTURN=dict(facepalm=.12,yoga=.4,stretch=.45,bow=.35,shake=.5,phone=.6,scope=.35,lookout=.7)      # how far the head can turn before it leaves a hand behind
ONELEG=('yoga','stretch','bow')
def act(n):
    b=F0(n); s=n in SEATED; u=HEADTURN.get(n,1.); hx=0 if s or n in ONELEG else .042; r=3.5 if s else -2.2 if n in ONELEG else -4
    shift=[dict(add(b,lean=.012),hx=hx*k,roll=r*k,sway=w,turn=t) for k,w,t in((.30,-.018,-2),(.78,-.026,-4),(1.06,.014,-5))]
    L=lambda t,x,y,w,**q: dict(add(b),turn=t*u,look=[x,y],sway=w,**q)
    return shift+[L(-3,-14,2,0),L(-17,-16,2,.030,lid=.35),L(-32,-7,2,.012),L(-32,-7,2,0,lid=.42,nod=4)]
def guest(n):
    b=F0(n); a=act(n); free=n in('stand','sit','lookup','slump'); up=lambda k:dict(add(b,head=-.05*k),**(dict(la=[-.15+.35*k,.0+1.35*k],ra=[-.05+.35*k,.05+1.35*k]) if free else {}),shrug=k,turn=-14*k,lid=-.25*k,look=[-4,0])
    return a+[dict(add(b),nod=9,lid=.35,sway=.02),dict(add(b),nod=-6,lid=-.1,sway=-.015),up(.45),up(1.)]
SLIM,ROUND=.04,1.9
def poses(who):
    o={}
    if who.startswith('guest'):
        import guests
        for n in guests.POSES[who]:
            if len(P[n]['frames'])==1: o[n+'-act']=dict(P[n],frames=guest(n),mode='pick')
            if n not in('stand','walk','crouch','startled','throw'): o[n+'-in']=dict(P[n],frames=intro(n),mode='pick')
        for v in o.values(): v.pop('fps',None); v.pop('bob',None)
        return o
    for n in 'sit drink write uke fish hold lookup admire pose slump umbrella read facepalm scratch lookout yoga stretch cross point bow phone scope fist wave'.split(): o[n+'-in']=dict(P[n],frames=intro(n),mode='pick',seat=n in SEATED and n!='sit')
    for n in 'stand sit drink fish hold lookup admire slump umbrella read lookout cross phone scope pose facepalm yoga stretch point bow shake'.split(): o[n+'-act']=dict(P[n],frames=act(n),mode='pick')
    o['lie-br']=dict(P['lie'],frames=[dict(F0('lie'),br=k) for k in(1.2,2.6,4.)],mode='pick')
    for v in o.values(): v.pop('fps',None); v.pop('bob',None)
    # the skinny jab: Jimmy slim, Jimmy round, every size between, and the jab itself
    big=lambda n,g:dict(P[n],frames=[dict(alive(n,i,len(P[n]['frames']),f),girth=g) for i,f in enumerate(P[n]['frames'])])
    for n in 'stand walk dance admire pose lookup hold point'.split(): o[n+'-slim']=big(n,SLIM)
    for n in 'stand hold lie slump'.split(): o[n+'-round']=big(n,ROUND)
    o['stand-girth']=dict(P['stand'],frames=[dict(F0('stand'),girth=g) for g in(1.6,1.3,1.,.75,.50,.25)],mode='pick')
    h=F0('hold'); o['hold-jab']=dict(P['hold'],frames=[dict(add(h),ra=[.75,1.9],lid=.1,head=.14),dict(add(h,lean=-.05),ra=[1.05,2.0],lid=-.1,head=.10),dict(add(h,lean=.08),ra=[.42,1.75],lid=.95,head=.2,sway=.03),dict(add(h,lean=.10),ra=[.38,1.72],lid=.95,head=.24)],mode='progress')
    return o
def alive(n,i,N,o):
    """Weight and follow-through for the moving poses: hips swing over the standing foot, shoulders answer, the beard trails behind."""
    if N<4: return o
    f=2*np.pi*i/N; o=dict(o); A=dict(walk=(.030,3.4,.030),run=(.022,4.5,.055),dance=(0,3.,.06),dizzy=(0,2.,.07),sweep=(0,2.,.03),jacks=(0,0,.0),juggle=(0,1.5,.02),scratch=(0,0,.015),uke=(0,1.6,.018),fan=(0,0,.012),wave=(0,1.2,.02),carve=(0,.8,.01)).get(n)
    if not A: return o
    d=np.sign(o['ll'][0]-o['rl'][0]+1e-6)*min(1,abs(o['ll'][0]-o['rl'][0])/.5) if n in('walk','run') else np.sin(f)       # which leg leads
    s=np.cos(f) if n in('walk','run') else d
    o.setdefault('hx',0.); o.setdefault('roll',0.); o['hx']+=A[0]*s; o['roll']+=-A[1]*s; o['turn']=o.get('turn',0)+A[1]*.8*d; o['nod']=o.get('nod',0)+(1.6*np.cos(2*f+.6) if n in('walk','run') else 0); o['sway']=o.get('sway',0)+A[2]*np.sin(f-.9); return o
