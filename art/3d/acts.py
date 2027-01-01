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
# ---- the same movements with many more pictures, so that everybody flows from one pose to the next (sets jimmyflow, guest-<name>flow)
import re
for _l in open(os.path.join(HERE,'figure.py')).read().splitlines():
    if re.match(r'(HANDS|FACE|STANCE)=',_l): exec(_l.split('      #')[0])
LOOPS=json.load(open(os.path.join(HERE,'loops.json')))
PAIR=('la','ra','ll','rl','look'); ONE=('lean','hip','rot','dy','head','dx','hx','roll','turn','nod','lid','sway','br','shrug','hand','feet','yaw','rodv')
def whole(n,o,**x):
    """A frame with every number spelled out, so that any two can be blended. hand: 0 hangs loose, 1 everything the way the pose holds it. feet: how far the left foot turns out."""
    f=FACE.get(n,{}); still=n in STANCE; q=dict(hx=.02 if still else 1e-4,roll=-1.8 if still else 0.,turn=0.,nod=0.,lid=f.get('lid',.05),look=list(f.get('look',(10,4))),sway=0.,br=0.,shrug=0.,yaw=0.,hand=0. if n in('stand','sit','walk','run') else 1.,feet=1. if still else 0.)
    q.update({a:copy.deepcopy(b) for a,b in o.items() if b is not None}); q['rodv']=q.pop('rod',None); q.update(x); return q
def glide(keys,n,loop=False):
    """n frames through the keys [(time, frame)], without stopping at each and without overshooting any."""
    from scipy.interpolate import PchipInterpolator,CubicSpline
    rod=[o.get('rodv') for _,o in keys]; have=[r for r in rod if r is not None]; rod=[r if r is not None else have[0] if have else 0. for r in rod]
    v=lambda o,r:np.array([o[a][i] for a in PAIR for i in(0,1)]+[o[a] if a!='rodv' else r for a in ONE],float); t=np.array([k for k,_ in keys],float); Y=np.stack([v(o,r) for (_,o),r in zip(keys,rod)])
    f=CubicSpline(t,Y,bc_type='periodic') if loop else PchipInterpolator(t,Y); T=np.linspace(t[0],t[-1],n,endpoint=not loop); out=[]
    for y in f(T):
        o={a:[float(y[2*i]),float(y[2*i+1])] for i,a in enumerate(PAIR)}; o.update({a:float(y[10+i]) for i,a in enumerate(ONE)}); r=o.pop('rodv'); o['rod']=r if have and o['hand']>.35 else None; o['hx']=o['hx'] or 1e-4; out.append(o)
    return out
def as_is(o): o=dict(o); r=o.pop('rodv',None); o['rod']=r; return o
def cycle(n,N):
    if n in LOOPS: fr=LOOPS[n]['frames']; N=len(fr); return [as_is(whole(n,alive(n,i,N,f))) for i,f in enumerate(fr)]
    fr=P[n]['frames']; M=len(fr); k=[whole(n,alive(n,i,M,f)) for i,f in enumerate(fr)]; return glide([(i,k[i%M]) for i in range(M+1)],N,True)
def blend(a,b,k): a,b=dict(a),dict(b); a.setdefault('rodv',a.pop('rod',None)); b.setdefault('rodv',b.pop('rod',None)); return mix(a,b,k)
def rest(n,N=10):
    """Breathing and small shifts of weight while nothing happens; the game melts each picture into the next. The last two are the blink, eyes half and fully shut, for picture 0."""
    b=whole(n,F0(n)); seat=n in SEATED; one=n in ONELEG; out=[]; m=b['lid']
    for i in range(N):
        a=2*np.pi*i/N; o=copy.deepcopy(b); o['br']=.8-.8*np.cos(2*a); o['roll']+=(.3 if one else .7)*np.sin(a); o['hx']+=0. if seat or one else .006*np.sin(a); o['sway']=.010*np.sin(a-.9); o['turn']+=1.4*np.sin(a+.6)-1.4*np.sin(.6) if n not in HEADTURN else 0.; o['nod']+=.7*np.sin(2*a+.4)-.7*np.sin(.4) if n not in HEADTURN else 0.; free=not b['hand']; 
        if free: o['la'][1]+=.03*(np.sin(2*a-.5)+np.sin(.5)); o['ra'][1]+=.03*(np.sin(2*a-.8)+np.sin(.8))
        out.append(o)
    return [as_is(o) for o in out+[dict(copy.deepcopy(out[0]),lid=max(m,.55)),dict(copy.deepcopy(out[0]),lid=1.)]]
def look(n):
    """Eyes first, then the head comes round to the viewer (0 to 15); a nod (16 to 21). The game plays the first part backwards to look away again."""
    B=lambda **x:whole(n,F0(n),**x); u=HEADTURN.get(n,1.); b=B(); m=b['lid']; w=0. if n in HEADTURN else 1.
    a=glide([(0,b),(.16,B(look=[-14,2],turn=-3*u,lid=max(m,.12))),(.34,B(look=[-15,2],turn=-19*u,sway=.030*w,lid=.4)),(.52,B(look=[-7,2],turn=-32*u,sway=.004,lid=min(m,.35)))],16); e=B(look=[-7,2],turn=-32*u,lid=min(m,.35))
    return a+glide([(0,e),(.09,dict(e,nod=5*u,lid=.4)),(.20,dict(e,nod=1*u,lid=.05)),(.30,dict(e,nod=5*u,lid=.4)),(.42,e)],7)[1:]
def shrug(n):
    b=whole(n,F0(n)); g=guest(n); k=lambda o:whole(n,o,hand=b['hand']); return glide([(0,b),(.10,k(g[9])),(.22,k(g[10])),(.24,k(g[10]))],8)
FROM=dict(cast='fish',reel='fish',skim=None,throw=None,startled=None)      # what a pose is entered from, when not from standing
def into(n,N=17):
    """From standing (or sitting) into the first picture of a pose: he gathers himself, moves, and settles."""
    seat=n in SEATED; S=whole('sit' if seat else 'stand',F0('sit' if seat else 'stand')); T=cycle(n,0)[0] if n in LOOPS else whole(n,F0(n)); T=dict(T); 
    if 'rodv' not in T: T['rodv']=T.pop('rod',None)
    if n in('uke','write') : T=dict(cycle(n,24 if n=='uke' else 12)[0]); T['rodv']=None
    big=1. if n not in('hold','point','cross','read','phone') else .5; dip=dict(copy.deepcopy(blend(S,T,-.05)),lean=S['lean']+(.02 if seat else .07*big),nod=S['nod']+5*big,lid=.42,sway=-.03*big,hand=.05,rodv=T['rodv'])
    up=dict(blend(S,T,.55),lid=(T['lid']+.25)/2,sway=-.05*big); top=dict(blend(S,T,1.05),sway=.035*big,hand=T['hand'],hx=T['hx'] if T['hx']<.01 else T['hx']*1.05)
    return glide([(0,S),(.13,dip),(.30,up),(.47,top),(.59,dict(T))],N)
def turn():
    """Half a turn on the spot, from the way he stands to facing us; the game shows the rest mirrored and backwards. One foot leaves the sand."""
    S=whole('stand',F0('stand')); M=dict(copy.deepcopy(S),yaw=54.,turn=30.,hx=1e-4,roll=0.,look=[0,3],feet=0.,lid=.2,lean=.02,la=list(S['la']),ra=list(S['la']),sway=0.)
    a=dict(blend(S,M,.10),turn=-8.,look=[-15,3],lid=.35,sway=-.02); b=dict(blend(S,M,.55),turn=8.,look=[-9,3],lid=.3,ll=[.26,-.46],sway=.04,hip=S['hip']-6); c=dict(blend(S,M,.90),ll=[.10,-.20],sway=.05)
    return glide([(0,S),(.07,a),(.17,b),(.25,c),(.30,M)],10)
def talk(n):
    """Hands that go with what is being said: one palm opens, then both, with the weight and the head following. Starts and ends at rest, so it can go round for as long as he talks."""
    seat=n in SEATED; b=whole(n,F0(n)); B=lambda **x:dict(copy.deepcopy(b),**x); la,ra=b['la'],b['ra']; H=0. if seat else 1.; low=[.30,1.0]
    g1=B(ra=[.50,2.05],nod=4,turn=-10,look=[-5,3],roll=b['roll']+1.5*H,hx=b['hx']-.012*H,sway=.02,lid=.1); g2=B(ra=[.92,1.42],nod=-5,turn=-17,look=[-10,2],lid=.02,sway=-.03,shrug=.15,lean=b['lean']+.04)
    g3=B(ra=[.42,2.15],la=[.40,2.00],nod=5,turn=-22,look=[-12,2],shrug=.5,lid=.0,roll=b['roll']-1.5*H,sway=.03,lean=b['lean']-.03); g4=B(ra=[1.00,1.55],la=[.95,1.38],nod=-2,turn=-14,look=[-6,3],shrug=.25,lid=.25,sway=-.03,lean=b['lean']+.05); g5=B(ra=[.38,1.70],la=[.30,1.40],nod=7,turn=-6,lid=.4,sway=.03)
    return glide([(0,b),(.32,g1),(.50,g2),(.70,dict(g1,nod=7,ra=[.60,1.85])),(.98,g3),(1.20,g4),(1.40,dict(g3,nod=8,shrug=.25)),(1.58,dict(g4,nod=1,turn=-20)),(1.84,g5),(2.10,b)],43)
def fidgets():
    """Small things Jimmy does while nothing happens. All start and end standing (or sitting) still."""
    b=whole('stand',F0('stand')); z=whole('sit',F0('sit')); B=lambda **x:dict(copy.deepcopy(b),**x); Z=lambda **x:dict(copy.deepcopy(z),**x); la,ra=b['la'],b['ra']; o={}; W=lambda n:whole(n,F0(n))
    y=B(ra=[1.30,2.35],hand=.7,nod=-14,lean=-.10,lid=1.,shrug=.5,look=[4,6],br=1.5,sway=-.05,turn=6); o['stand-yawn']=glide([(0,b),(.35,B(nod=5,lid=.55,ra=[.5,1.4],hand=.2,br=.8)),(.85,y),(1.45,dict(y,nod=-20,lean=-.14,br=3.,shrug=.8)),(1.75,dict(y,nod=-12,br=1.)),(2.15,B(nod=7,lid=.8,ra=[.4,1.2],hand=.2,shrug=0.,lean=.04,sway=.04)),(2.55,b)],52)
    p=[B(ra=[.10,1.66],la=[.06,1.58],nod=8,look=[2,14],lid=.35,turn=-6),B(ra=[.30,1.42],la=[.08,1.58],nod=7,look=[2,14],lid=.35,turn=-6,sway=.01)]; o['stand-pat']=glide([(0,b),(.40,p[0]),(.56,p[1]),(.70,p[0]),(.86,p[1]),(1.0,p[0]),(1.16,p[1]),(1.30,dict(p[0],nod=1,turn=-22,look=[-10,2],lid=.15)),(1.85,b)],38)
    L=[B(la=[.08,1.60],ra=[.12,1.64],nod=-9+6*(i%2),lean=-.10+.05*(i%2),shrug=.25+.45*(i%2),lid=.85,br=2.5*(i%2),turn=-12,sway=.03*(-1)**i,hip=b['hip']+2.5*(i%2)) for i in range(2)]; o['stand-laugh']=glide([(0,b),(.32,L[0])]+[(.32+.115*(i+1),L[(i+1)%2]) for i in range(9)]+[(1.75,B(nod=6,lid=.5,la=[.15,.7],ra=[.2,.7])),(2.05,b)],46)
    S1=B(nod=-13,lean=-.12,lid=.7,look=[4,8],shrug=.6,br=3.,sway=-.05,ra=[.5,1.3]); S2=B(nod=26,lean=.40,lid=1.,shrug=.2,sway=.09,ra=[1.0,2.3],la=[-.35,-.3],hip=b['hip']-10,ll=[.18,-.30],rl=[.14,-.28]); o['stand-sneeze']=glide([(0,b),(.45,dict(S1,nod=-7)),(.60,dict(S1,nod=-5)),(.95,S1),(1.10,S2),(1.24,dict(S2,nod=20,lean=.32)),(1.62,B(nod=3,lid=.6,lean=.03)),(1.95,b)],48)
    c=lambda k:Z(nod=6+20*k,lid=min(1.,.35+.7*k),roll=z['roll']+3*k,sway=.02*k,br=1.5*k,lean=z['lean']+.10*k); o['sit-doze']=glide([(0,z),(.7,c(.45)),(1.05,c(.35)),(1.9,c(.95)),(2.5,dict(c(1.),br=3.)),(3.1,c(1.05)),(3.22,Z(nod=-9,lid=0.,look=[-6,-2],shrug=.55,lean=z['lean']-.05,sway=-.06)),(3.55,Z(nod=-3,lid=0.,look=[-14,2],turn=-16)),(3.9,Z(lid=.1,look=[8,3],turn=4)),(4.3,z)],70)
    return o
def liein(N=36):
    """From sitting on to his back, hips where they are: he leans back on his hands, goes down on his elbows, lies down and puts his arms behind his head. The last picture is the first lying one. Angles are in the world here; lay (0 to 1) tips the whole figure."""
    z=whole('sit',F0('sit')); e=whole('lie',F0('lie')); h=np.pi/2
    def k(t,lay,la,ra,ll,rl,**x): w=lay*h; f=lambda p:[p[0]-w,p[1]-w]; return (t,dict(copy.deepcopy(z),la=f(la),ra=f(ra),ll=f(ll),rl=f(rl),**x),lay)
    W=lambda p,o=0.:[p[0]+h-o,p[1]+h]; T=2*np.pi
    K=[k(0,0.,z['la'],z['ra'],z['ll'],z['rl']),
       k(.16,.03,[.05,.55],[.12,.62],[1.40,1.32],[1.31,1.27],lean=.07,nod=5,lid=.3,shrug=.1),
       k(.40,.26,[-.62,-.30],[-.56,-.26],[1.38,1.38],[1.30,1.32],nod=10,lid=.35,shrug=.35,look=[10,8]),
       k(.66,.60,[-.95,-.10],[-.88,-.05],[1.28,1.42],[1.22,1.38],nod=13,lid=.5,shrug=.3),
       k(.79,.79,[-1.18,-.95],[-1.10,-.88],[1.23,1.41],[1.23,1.40],nod=10,lid=.65,shrug=.2),
       k(.92,.93,[-1.45,-1.45],[-1.36,-1.36],[1.20,1.40],[1.25,1.41],nod=6,lid=.8,shrug=.1),
       k(1.20,1.,[e['la'][0]+h-T,e['la'][1]+h],[e['ra'][0]+h-T,e['ra'][1]+h],W(e['ll']),W(e['rl']),lid=1.)]
    for a in('hip','head','lean','roll','hx','sway','turn','dy','dx'): K[-1][1][a]=e[a]
    K[-1][1].update(nod=0.,shrug=0.,lid=1.,look=e['look'],dy=0.); K[0][1].update(dy=0.)
    from scipy.interpolate import PchipInterpolator
    L=PchipInterpolator([t for t,_,_ in K],[l for *_,l in K])(np.linspace(0,K[-1][0],N)); out=glide([(t,o) for t,o,_ in K],N)
    return [dict(o,lay=float(np.clip(l,0,1))) for o,l in zip(out,L)]
def flow(who):
    B=lambda n,**x:whole(n,F0(n),**x); K=lambda n,i:whole(n,intro(n)[i],hand=0.); o={}; S=B('stand'); jim=not who.startswith('guest')
    def put(name,frames,**k): o[name]=dict(P[name.split('-')[0]],frames=frames); [o[name].pop(a,None) for a in('fps','mode','bob')]; o[name].update(mode='pick',**k)
    if jim: held='stand sit drink fish hold lookup admire slump umbrella read lookout cross phone scope pose facepalm yoga stretch point bow shake hiccup'.split(); moving='run uke write wave reel dizzy crouch scratch jacks fist squat dance carve sweep juggle sword clap fan'.split(); prog='cast throw skim startled'.split()
    else:
        import ast; src=open(os.path.join(HERE,'guests.py')).read(); mine=re.search(who[6:]+r"='([a-z ]+)'",src[src.index('POSES='):]).group(1).split(); held=[n for n in mine if len(P[n]['frames'])==1]; moving=[n for n in mine if n in('wave','crouch','fist')]; prog=[n for n in mine if n in('throw','startled')]
    for n in held:
        put(n+'-rest',rest(n))
        if n!='hiccup': put(n+'-look',look(n))
        if not jim: put(n+'-shrug',shrug(n))
        if n not in('stand','sit'): put(n+'-in',into(n),small=1)
    NF=dict(uke=24,write=12,wave=18); FP=dict(uke=48.,write=38.,wave=40.1)
    for n in moving:
        put(n,cycle(n,NF.get(n,0)),rate=round(LOOPS[n]['fps'],3) if n in LOOPS else FP[n])
        if n not in('reel','run'): put(n+'-in',into(n),small=1)
    for n in prog: put(n,cycle(n,0)); o[n]['mode']='progress'
    walk=cycle('walk',36); put('walk',walk,rate=51.567); W=lambda i:dict(walk[i],rodv=None); mid=W(18)
    d=copy.deepcopy(S); d.update(lean=-.05,sway=.05,nod=-3,lid=.3); put('walk-stop',glide([(0,mid),(.09,blend(W(21),S,.45)),(.24,d),(.42,S)],14)); a=dict(copy.deepcopy(S),lean=.05,nod=3,hx=.045,roll=-3.6,lid=.3); put('walk-go',glide([(0,S),(.16,a),(.27,blend(a,W(2),.6)),(.34,W(3))],11))
    if 'sit' in held:
        k=[K('sit',i) for i in range(3)]; Z=B('sit'); pre=dict(copy.deepcopy(S),lean=.14,nod=6,lid=.35,ll=[.30,-.16],rl=[.26,-.18],hip=-40,feet=.5)
        put('sit-in',glide([(0,S),(.18,pre),(.42,dict(k[0],feet=.2)),(.60,dict(k[1],feet=0.)),(.76,dict(k[2],feet=0.)),(.95,Z)],29))
    put('stand-turn',turn()); [put(n+'-talk',talk(n),rate=20.) for n in('stand','sit') if n in held]
    if jim:
        [put(n,f) for n,f in fidgets().items()]; put('sit-lie',liein())
        run=cycle('run',24); put('run-in',glide([(0,S),(.14,dict(copy.deepcopy(S),lean=.16,nod=-2,hip=-40,ll=[.3,-.3],rl=[.1,-.35],lid=.1)),(.30,dict(run[0],rodv=None))],10),small=1)
        big=lambda n,g,N:[dict(f,girth=g) for f in cycle(n,N)]; put('walk-slim',big('walk',SLIM,36),rate=51.567); put('dance-slim',big('dance',SLIM,0),rate=round(LOOPS['dance']['fps'],3)); put('stand-girth',[dict(as_is(whole('stand',F0('stand'))),girth=float(g)) for g in np.linspace(1.75,.12,16)])
        put('lie-rest',[dict(F0('lie'),br=float(2-2*np.cos(2*np.pi*i/16))) for i in range(9)])      # breathing in and then, backwards, out
    return o
